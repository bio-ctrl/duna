import pytest

from metis.contact.friction import (
    FrictionParameters,
    FrictionRegime,
    StickSlipContact,
)


def _model():
    return StickSlipContact(FrictionParameters(
        mass_kg=1.0,
        normal_force_n=9.81,
        static_coefficient=0.4,
        kinetic_coefficient=0.3,
        viscous_coefficient_ns_m=0.02,
    ))


def test_static_friction_holds_below_breakaway_threshold():
    model = _model()
    state = model.step(applied_force_n=2.0, dt_s=0.01)
    assert state.regime is FrictionRegime.STICKING
    assert state.velocity_m_s == 0.0
    assert state.position_m == 0.0
    assert state.friction_force_n == pytest.approx(-2.0)


def test_breakaway_force_transitions_to_sliding():
    model = _model()
    state = model.step(applied_force_n=5.0, dt_s=0.01)
    assert state.regime is FrictionRegime.SLIDING
    assert state.velocity_m_s > 0
    assert state.position_m > 0


def test_sliding_body_can_recapture_stiction_when_load_falls():
    model = _model()
    model.step(applied_force_n=5.0, dt_s=0.01)
    state = model.step(applied_force_n=0.5, dt_s=0.01)
    assert state.regime is FrictionRegime.STICKING
    assert state.velocity_m_s == 0.0


def test_friction_parameters_reject_kinetic_greater_than_static():
    with pytest.raises(ValueError, match="kinetic friction"):
        FrictionParameters(
            mass_kg=1.0,
            normal_force_n=9.81,
            static_coefficient=0.2,
            kinetic_coefficient=0.3,
        )


def test_invalid_time_step_is_rejected():
    with pytest.raises(ValueError, match="dt_s"):
        _model().step(applied_force_n=1.0, dt_s=0.0)
