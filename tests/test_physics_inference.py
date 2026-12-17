import pytest
from metis.physics_inference import estimate_mass_from_known_force


def test_known_force_acceleration_mass_estimate():
    estimate = estimate_mass_from_known_force(10.0, 2.0)
    assert estimate.parameter == "mass"
    assert estimate.value == pytest.approx(5.0)
    assert estimate.unit == "kg"


@pytest.mark.parametrize("force, acceleration", [(0.0, 1.0), (-1.0, 1.0), (1.0, 0.0), (1.0, -1.0)])
def test_invalid_inputs_are_rejected(force, acceleration):
    with pytest.raises(ValueError):
        estimate_mass_from_known_force(force, acceleration)
