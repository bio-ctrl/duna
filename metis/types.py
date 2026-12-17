"""Shared typed structures for the METIS prototype."""

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class PhysicalEstimate:
    """Estimate of a physical parameter with an explicit uncertainty field."""

    parameter: str
    value: float
    unit: str
    standard_deviation: float | None = None
    source: str = "unspecified"
    notes: str = ""


@dataclass(frozen=True)
class Observation:
    """One timestamped observation from a simulated or physical system."""

    timestamp_s: float
    values: Mapping[str, float]
    source: str
