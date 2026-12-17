"""Physical parameter inference interfaces.

The initial repository intentionally defines interfaces before claiming a
validated inference method. Implementations must be benchmarked against
simulator ground truth and documented baselines.
"""

from metis.types import Observation, PhysicalEstimate


def estimate_mass_from_known_force(
    applied_force_n: float,
    measured_acceleration_m_s2: float,
) -> PhysicalEstimate:
    """Return a simple Newtonian mass estimate for controlled, known-force data.

    This is a transparent system-identification baseline, not a novel learned
    METIS model. It is valid only when force and acceleration are measured in
    a consistent frame and the net force assumptions are satisfied.
    """
    if applied_force_n <= 0:
        raise ValueError("applied_force_n must be positive")
    if measured_acceleration_m_s2 <= 0:
        raise ValueError("measured_acceleration_m_s2 must be positive")
    mass_kg = applied_force_n / measured_acceleration_m_s2
    return PhysicalEstimate(
        parameter="mass",
        value=mass_kg,
        unit="kg",
        source="known_force_acceleration_baseline",
        notes="Assumes applied force equals net force along measured axis.",
    )


def estimate_from_observations(
    observations: list[Observation],
) -> list[PhysicalEstimate]:
    """Placeholder for future multimodal inference; deliberately not implemented."""
    if not observations:
        raise ValueError("at least one observation is required")
    raise NotImplementedError(
        "Multimodal physical inference is a research milestone, not implemented yet."
    )
