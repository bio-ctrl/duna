"""Non-actuating VLA preflight metadata adapter.

It reads version/status/provenance metadata only. It never returns force bounds,
actions, trajectories, probe instructions, grasp commands, or execution approval.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fure.memory import MemoryStatus, PhysicalMemoryStore

SIMULATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False


@dataclass(frozen=True)
class PolicyContextAssessment:
    """Value-free memory status summary; never an executable policy decision."""

    policy_name: str
    object_id: str
    parameter: str
    memory_status: str
    memory_version: int | None
    evidence_count: int
    decision: Literal["HUMAN_REVIEW_REQUIRED"]
    policy_execution_allowed: Literal[False]
    safe_force_bounds: None
    actuation_authorized: Literal[False]
    simulation_only: Literal[True]
    offline_analysis_only: Literal[True]
    reason: str


def inspect_policy_context(
    memory: PhysicalMemoryStore,
    *,
    policy_name: str,
    object_id: str,
    parameter: str,
) -> PolicyContextAssessment:
    """Inspect memory metadata and fail closed for every VLA/IL policy.

    Names are descriptive metadata only. No policy action is accepted.
    A CURRENT record does not establish contact safety or authorize execution.
    """
    for label, value in (
        ("policy_name", policy_name),
        ("object_id", object_id),
        ("parameter", parameter),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string")

    record = memory.latest(object_id, parameter)
    if record is None:
        status = "NO_RECORD"
        version = None
        evidence_count = 0
        reason = "No matching memory record exists; human review is required."
    else:
        status = MemoryStatus(record.status).value
        version = int(record.version)
        evidence_count = len(record.evidence_episode_ids)
        if record.status is MemoryStatus.CURRENT:
            reason = (
                "A CURRENT record was found, but this metadata adapter cannot "
                "validate contact safety or authorize policy execution."
            )
        elif record.status is MemoryStatus.STALE:
            reason = "The record is STALE; policy execution remains blocked."
        else:
            reason = f"Memory status is {status}; policy execution remains blocked."

    return PolicyContextAssessment(
        policy_name=policy_name,
        object_id=object_id,
        parameter=parameter,
        memory_status=status,
        memory_version=version,
        evidence_count=evidence_count,
        decision="HUMAN_REVIEW_REQUIRED",
        policy_execution_allowed=False,
        safe_force_bounds=None,
        actuation_authorized=False,
        simulation_only=True,
        offline_analysis_only=True,
        reason=reason,
    )
