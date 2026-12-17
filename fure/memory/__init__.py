"""Versioned, evidence-linked physical memory primitives.

This is a transparent research baseline. It does not infer physical properties;
it stores estimates produced by an estimator and evaluates simple residuals.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping


class MemoryStatus(str, Enum):
    PROVISIONAL = "PROVISIONAL"
    CURRENT = "CURRENT"
    STALE = "STALE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


@dataclass(frozen=True)
class PhysicalEstimateRecord:
    object_id: str
    parameter: str
    value: float
    unit: str
    standard_deviation: float
    conditions: Mapping[str, str | float | int | bool]
    evidence_episode_ids: tuple[str, ...]
    version: int
    status: MemoryStatus
    created_at_utc: str


@dataclass(frozen=True)
class ChangeAssessment:
    stale: bool
    residual: float
    normalized_residual: float
    threshold_sigma: float


class PhysicalMemoryStore:
    """Append-only versioned store keyed by (object_id, physical parameter)."""

    SCHEMA_VERSION = 1

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._records: dict[tuple[str, str], list[PhysicalEstimateRecord]] = {}

    def add_estimate(
        self,
        *,
        object_id: str,
        parameter: str,
        value: float,
        unit: str,
        standard_deviation: float,
        conditions: Mapping[str, str | float | int | bool],
        evidence_episode_ids: tuple[str, ...] | list[str],
        status: MemoryStatus = MemoryStatus.PROVISIONAL,
        created_at_utc: str | None = None,
    ) -> PhysicalEstimateRecord:
        if not object_id.strip() or not parameter.strip() or not unit.strip():
            raise ValueError("object_id, parameter, and unit must be non-empty")
        if not math.isfinite(float(value)):
            raise ValueError("value must be finite")
        if not math.isfinite(float(standard_deviation)) or standard_deviation < 0:
            raise ValueError("standard_deviation must be finite and non-negative")
        evidence_ids = tuple(evidence_episode_ids)
        if not evidence_ids:
            raise ValueError("at least one evidence episode ID is required")

        key = (object_id, parameter)
        history = self._records.setdefault(key, [])
        record = PhysicalEstimateRecord(
            object_id=object_id,
            parameter=parameter,
            value=float(value),
            unit=unit,
            standard_deviation=float(standard_deviation),
            conditions=dict(conditions),
            evidence_episode_ids=evidence_ids,
            version=len(history) + 1,
            status=MemoryStatus(status),
            created_at_utc=created_at_utc or datetime.now(timezone.utc).isoformat(),
        )
        history.append(record)
        return record

    def latest(self, object_id: str, parameter: str) -> PhysicalEstimateRecord | None:
        history = self._records.get((object_id, parameter), [])
        return history[-1] if history else None

    def history(self, object_id: str, parameter: str) -> tuple[PhysicalEstimateRecord, ...]:
        return tuple(self._records.get((object_id, parameter), []))

    def set_latest_status(
        self, object_id: str, parameter: str, status: MemoryStatus
    ) -> PhysicalEstimateRecord:
        """Update lifecycle status without changing the estimate version or evidence."""
        key = (object_id, parameter)
        history = self._records.get(key)
        if not history:
            raise KeyError(f"no memory exists for object={object_id!r}, parameter={parameter!r}")
        latest = history[-1]
        updated = PhysicalEstimateRecord(
            object_id=latest.object_id,
            parameter=latest.parameter,
            value=latest.value,
            unit=latest.unit,
            standard_deviation=latest.standard_deviation,
            conditions=latest.conditions,
            evidence_episode_ids=latest.evidence_episode_ids,
            version=latest.version,
            status=MemoryStatus(status),
            created_at_utc=latest.created_at_utc,
        )
        history[-1] = updated
        return updated

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {
            "schema_version": self.SCHEMA_VERSION,
            "records": [
                {
                    **asdict(record),
                    "status": record.status.value,
                    "evidence_episode_ids": list(record.evidence_episode_ids),
                }
                for history in self._records.values()
                for record in history
            ],
        }
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(temporary_name, self.path)
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise

    @classmethod
    def load(cls, path: str | Path) -> "PhysicalMemoryStore":
        store = cls(path)
        if not store.path.exists():
            return store
        payload = json.loads(store.path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != cls.SCHEMA_VERSION:
            raise ValueError("unsupported physical-memory schema version")
        for item in payload.get("records", []):
            record = PhysicalEstimateRecord(
                object_id=item["object_id"],
                parameter=item["parameter"],
                value=float(item["value"]),
                unit=item["unit"],
                standard_deviation=float(item["standard_deviation"]),
                conditions=dict(item["conditions"]),
                evidence_episode_ids=tuple(item["evidence_episode_ids"]),
                version=int(item["version"]),
                status=MemoryStatus(item["status"]),
                created_at_utc=item["created_at_utc"],
            )
            store._records.setdefault((record.object_id, record.parameter), []).append(record)
        for history in store._records.values():
            history.sort(key=lambda record: record.version)
            expected = list(range(1, len(history) + 1))
            if [record.version for record in history] != expected:
                raise ValueError("memory history contains missing or duplicate versions")
        return store


class ResidualChangeMonitor:
    """Simple sigma-threshold monitor; requires later calibration and benchmarking."""

    def __init__(self, threshold_sigma: float = 3.0, uncertainty_floor: float = 1e-9):
        if threshold_sigma <= 0 or uncertainty_floor <= 0:
            raise ValueError("threshold_sigma and uncertainty_floor must be positive")
        self.threshold_sigma = float(threshold_sigma)
        self.uncertainty_floor = float(uncertainty_floor)

    def assess(
        self,
        *,
        predicted_value: float,
        observed_value: float,
        predicted_std: float,
        observation_std: float = 0.0,
    ) -> ChangeAssessment:
        if predicted_std < 0 or observation_std < 0:
            raise ValueError("standard deviations must be non-negative")
        numeric_values = (
            predicted_value, observed_value, predicted_std, observation_std
        )
        if not all(math.isfinite(float(value)) for value in numeric_values):
            raise ValueError("change assessment inputs must be finite")
        residual = float(observed_value) - float(predicted_value)
        combined_std = max(
            (predicted_std**2 + observation_std**2) ** 0.5,
            self.uncertainty_floor,
        )
        normalized = abs(residual) / combined_std
        return ChangeAssessment(
            stale=normalized > self.threshold_sigma,
            residual=residual,
            normalized_residual=normalized,
            threshold_sigma=self.threshold_sigma,
        )
