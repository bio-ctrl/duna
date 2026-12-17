"""Simulation-only recovery state machine for METIS.

This module detects anomalies, invalidates stale physical memory, requests a
bounded simulated probe, and returns a replan recommendation. It deliberately
does not contain actuator APIs and never authorizes physical actuation.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from collections.abc import Callable
from typing import Mapping

from metis.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor


class RecoveryState(str, Enum):
    READY = "READY"
    PROBE_REQUESTED = "PROBE_REQUESTED"
    READY_FOR_REPLAN = "READY_FOR_REPLAN"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"


@dataclass(frozen=True)
class RecoveryEvent:
    object_id: str
    parameter: str
    predicted_value: float
    observed_value: float
    predicted_std: float
    observation_std: float
    slip_detected: bool = False
    contact_spike_detected: bool = False
    source: str = "simulation"


@dataclass(frozen=True)
class ProbeRequest:
    object_id: str
    parameter: str
    reason: str
    effort_fraction: float
    duration_s: float
    attempts_allowed: int
    attempt_number: int = 1
    source: str = "simulation"


@dataclass(frozen=True)
class ProbeMeasurement:
    value: float
    standard_deviation: float
    unit: str
    evidence_episode_id: str
    conditions: Mapping[str, str | float | int | bool]
    safety_envelope_clear: bool
    source: str = "simulation"


@dataclass(frozen=True)
class RecoveryDecision:
    state: RecoveryState
    reason: str
    memory_status: MemoryStatus | None
    probe_request: ProbeRequest | None = None
    replan_required: bool = False
    actuation_authorized: bool = False


class SimulationRecoveryLoop:
    """Fail-closed recovery planner that accepts simulation evidence only.

    The effort fraction and duration below are simulated probe parameters,
    not hardware safety settings. Hardware execution is intentionally
    unavailable in this prototype.
    """

    def __init__(
        self,
        memory: PhysicalMemoryStore,
        *,
        threshold_sigma: float = 3.0,
        target_relative_uncertainty: float = 0.05,
        simulated_probe_effort_fraction: float = 0.05,
        simulated_probe_duration_s: float = 0.5,
        max_probe_attempts: int = 1,
        execution_mode: str = "simulation",
    ) -> None:
        if execution_mode != "simulation":
            raise ValueError(
                "physical-hardware execution is disabled; use simulation mode "
                "and a separately reviewed hardware safety system"
            )
        if not 0 < target_relative_uncertainty < 1:
            raise ValueError("target_relative_uncertainty must be between zero and one")
        if not 0 < simulated_probe_effort_fraction <= 0.1:
            raise ValueError("simulated probe effort fraction must be in (0, 0.1]")
        if simulated_probe_duration_s <= 0 or max_probe_attempts < 1:
            raise ValueError("probe duration and attempts must be positive")

        self.memory = memory
        self.monitor = ResidualChangeMonitor(threshold_sigma=threshold_sigma)
        self.target_relative_uncertainty = float(target_relative_uncertainty)
        self.probe_effort_fraction = float(simulated_probe_effort_fraction)
        self.probe_duration_s = float(simulated_probe_duration_s)
        self.max_probe_attempts = int(max_probe_attempts)
        self.state = RecoveryState.READY
        self._pending: ProbeRequest | None = None
        self._attempts = 0

    def observe(self, event: RecoveryEvent) -> RecoveryDecision:
        """Assess a simulation event and request recovery evidence if needed."""
        if event.source != "simulation":
            self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
            return RecoveryDecision(
                state=self.state,
                reason="non-simulation event rejected by simulation-only recovery loop",
                memory_status=None,
            )

        record = self.memory.latest(event.object_id, event.parameter)
        if record is None:
            self.state = RecoveryState.INSUFFICIENT_EVIDENCE
            return RecoveryDecision(
                state=self.state,
                reason="no prior physical estimate exists for this object and parameter",
                memory_status=None,
            )

        assessment = self.monitor.assess(
            predicted_value=event.predicted_value,
            observed_value=event.observed_value,
            predicted_std=event.predicted_std,
            observation_std=event.observation_std,
        )
        reasons: list[str] = []
        if event.slip_detected:
            reasons.append("slip detected")
        if event.contact_spike_detected:
            reasons.append("contact spike detected")
        if assessment.stale:
            reasons.append(
                f"normalized prediction residual {assessment.normalized_residual:.3f} "
                f"exceeded {assessment.threshold_sigma:.3f} sigma"
            )

        if not reasons:
            self.state = RecoveryState.READY
            return RecoveryDecision(
                state=self.state,
                reason="no recovery trigger; existing estimate remains current",
                memory_status=record.status,
            )

        self.memory.set_latest_status(
            event.object_id, event.parameter, MemoryStatus.STALE
        )
        self.memory.save()
        self._attempts = 0
        self._pending = ProbeRequest(
            object_id=event.object_id,
            parameter=event.parameter,
            reason="; ".join(reasons),
            effort_fraction=self.probe_effort_fraction,
            duration_s=self.probe_duration_s,
            attempts_allowed=self.max_probe_attempts,
            attempt_number=1,
        )
        self.state = RecoveryState.PROBE_REQUESTED
        return RecoveryDecision(
            state=self.state,
            reason=self._pending.reason,
            memory_status=MemoryStatus.STALE,
            probe_request=self._pending,
        )

    def accept_probe(self, measurement: ProbeMeasurement) -> RecoveryDecision:
        """Accept simulation evidence and either update memory or fail closed."""
        if self.state is not RecoveryState.PROBE_REQUESTED or self._pending is None:
            raise RuntimeError("no simulated recovery probe is pending")
        if measurement.source != "simulation":
            self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
            return RecoveryDecision(
                state=self.state,
                reason="non-simulation probe result rejected",
                memory_status=MemoryStatus.STALE,
            )

        self._attempts += 1
        if not measurement.safety_envelope_clear:
            self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
            self._pending = None
            return RecoveryDecision(
                state=self.state,
                reason="simulator safety envelope did not clear; no estimate accepted",
                memory_status=MemoryStatus.STALE,
            )

        if (
            not math.isfinite(measurement.value)
            or not math.isfinite(measurement.standard_deviation)
            or measurement.standard_deviation < 0
            or not measurement.unit.strip()
            or not measurement.evidence_episode_id.strip()
        ):
            self.state = RecoveryState.INSUFFICIENT_EVIDENCE
            self._pending = None
            return RecoveryDecision(
                state=self.state,
                reason="probe returned invalid or incomplete evidence",
                memory_status=MemoryStatus.STALE,
            )

        previous = self.memory.latest(
            self._pending.object_id, self._pending.parameter
        )
        if previous is not None and previous.status is MemoryStatus.INSUFFICIENT_EVIDENCE:
            previous_var = max(previous.standard_deviation**2, 1e-24)
            measurement_var = max(measurement.standard_deviation**2, 1e-24)
            previous_weight = 1.0 / previous_var
            measurement_weight = 1.0 / measurement_var
            estimate = (
                previous_weight * previous.value
                + measurement_weight * measurement.value
            ) / (previous_weight + measurement_weight)
            estimate_std = math.sqrt(1.0 / (previous_weight + measurement_weight))
            evidence_ids = list(previous.evidence_episode_ids) + [
                measurement.evidence_episode_id
            ]
        else:
            estimate = float(measurement.value)
            estimate_std = float(measurement.standard_deviation)
            evidence_ids = [measurement.evidence_episode_id]

        relative_uncertainty = estimate_std / max(abs(estimate), 1e-12)
        status = (
            MemoryStatus.CURRENT
            if relative_uncertainty <= self.target_relative_uncertainty
            else MemoryStatus.INSUFFICIENT_EVIDENCE
        )
        self.memory.add_estimate(
            object_id=self._pending.object_id,
            parameter=self._pending.parameter,
            value=estimate,
            unit=measurement.unit,
            standard_deviation=estimate_std,
            conditions=dict(measurement.conditions),
            evidence_episode_ids=evidence_ids,
            status=status,
        )
        self.memory.save()

        if status is MemoryStatus.CURRENT:
            self._pending = None
            self.state = RecoveryState.READY_FOR_REPLAN
            return RecoveryDecision(
                state=self.state,
                reason=(
                    "new physical estimate accepted; downstream planner may "
                    "recompute a candidate plan under its independent constraints"
                ),
                memory_status=status,
                replan_required=True,
                actuation_authorized=False,
            )

        if self._attempts < self.max_probe_attempts:
            self.state = RecoveryState.PROBE_REQUESTED
            self._pending = ProbeRequest(
                object_id=self._pending.object_id,
                parameter=self._pending.parameter,
                reason=(
                    f"probe uncertainty {relative_uncertainty:.4f} exceeds "
                    f"target {self.target_relative_uncertainty:.4f}; "
                    "requesting another bounded simulation probe"
                ),
                effort_fraction=self.probe_effort_fraction,
                duration_s=self.probe_duration_s,
                attempts_allowed=self.max_probe_attempts,
                attempt_number=self._attempts + 1,
            )
            return RecoveryDecision(
                state=self.state,
                reason=self._pending.reason,
                memory_status=MemoryStatus.INSUFFICIENT_EVIDENCE,
                probe_request=self._pending,
                actuation_authorized=False,
            )

        self._pending = None
        self.state = RecoveryState.INSUFFICIENT_EVIDENCE
        return RecoveryDecision(
            state=self.state,
            reason=(
                f"relative uncertainty {relative_uncertainty:.4f} exceeds "
                f"target {self.target_relative_uncertainty:.4f} after "
                f"{self._attempts} probe attempts; retain hold state"
            ),
            memory_status=status,
            actuation_authorized=False,
        )

    def recover(
        self,
        event: RecoveryEvent,
        probe_provider: Callable[[ProbeRequest], ProbeMeasurement],
    ) -> RecoveryDecision:
        """Run the complete anomaly-to-replan loop using a simulator callback.

        The callback must advance a simulation and return simulated evidence.
        This method does not issue actuator commands and rejects non-simulation
        measurements through the normal acceptance path.
        """
        decision = self.observe(event)
        while decision.state is RecoveryState.PROBE_REQUESTED:
            request = decision.probe_request or self._pending
            if request is None:
                self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
                return RecoveryDecision(
                    state=self.state,
                    reason="recovery state requested a probe but no request was available",
                    memory_status=MemoryStatus.STALE,
                )
            try:
                measurement = probe_provider(request)
            except Exception as exc:
                self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
                self._pending = None
                return RecoveryDecision(
                    state=self.state,
                    reason=f"simulated probe provider failed: {type(exc).__name__}",
                    memory_status=MemoryStatus.STALE,
                )
            if not isinstance(measurement, ProbeMeasurement):
                self.state = RecoveryState.HUMAN_REVIEW_REQUIRED
                self._pending = None
                return RecoveryDecision(
                    state=self.state,
                    reason="probe provider returned an unsupported result type",
                    memory_status=MemoryStatus.STALE,
                )
            decision = self.accept_probe(measurement)
        return decision

    @property
    def pending_probe(self) -> ProbeRequest | None:
        return self._pending
