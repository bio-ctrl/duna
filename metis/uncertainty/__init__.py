"""Uncertainty utilities for physical parameter estimates."""

from metis.types import PhysicalEstimate


def is_estimate_usable(
    estimate: PhysicalEstimate,
    *,
    max_relative_std: float,
) -> bool:
    """Conservative utility gate; returns False when uncertainty is unavailable."""
    if max_relative_std < 0:
        raise ValueError("max_relative_std must be non-negative")
    if estimate.standard_deviation is None or estimate.value == 0:
        return False
    return abs(estimate.standard_deviation / estimate.value) <= max_relative_std
