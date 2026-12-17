import pytest

from metis.memory import MemoryStatus, PhysicalMemoryStore
from metis.recovery.loop import (
    ProbeMeasurement,
    RecoveryEvent,
    RecoveryState,
    SimulationRecoveryLoop,
)


def _store_with_mass(tmp_path):
    store = PhysicalMemoryStore(tmp_path / "memory.json")
    store.add_estimate(
        object_id="object-1",
        parameter="mass",
        value=1.0,
        unit="kg",
        standard_deviation=0.02,
        conditions={"simulator": "test"},
        evidence_episode_ids=["episode-initial"],
        status=MemoryStatus.CURRENT,
    )
    store.save()
    return store


def test_large_residual_marks_memory_stale_and_requests_bounded_sim_probe(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)

    decision = loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ))

    assert decision.state is RecoveryState.PROBE_REQUESTED
    assert decision.memory_status is MemoryStatus.STALE
    assert decision.probe_request is not None
    assert decision.probe_request.effort_fraction == pytest.approx(0.05)
    assert decision.probe_request.duration_s == pytest.approx(0.5)
    assert decision.actuation_authorized is False
    assert store.latest("object-1", "mass").status is MemoryStatus.STALE


@pytest.mark.parametrize("slip,contact_spike", [(True, False), (False, True), (True, True)])
def test_slip_or_contact_spike_triggers_stale_memory(tmp_path, slip, contact_spike):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)
    decision = loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.0,
        predicted_std=0.02,
        observation_std=0.02,
        slip_detected=slip,
        contact_spike_detected=contact_spike,
    ))
    assert decision.state is RecoveryState.PROBE_REQUESTED
    assert store.latest("object-1", "mass").status is MemoryStatus.STALE


def test_valid_probe_creates_new_current_version_and_replan_recommendation(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)
    loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ))
    result = loop.accept_probe(ProbeMeasurement(
        value=1.48,
        standard_deviation=0.03,
        unit="kg",
        evidence_episode_id="recovery-episode-1",
        conditions={"simulator": "test", "probe": "low-energy"},
        safety_envelope_clear=True,
    ))
    history = store.history("object-1", "mass")
    assert result.state is RecoveryState.READY_FOR_REPLAN
    assert result.replan_required
    assert not result.actuation_authorized
    assert history[0].status is MemoryStatus.STALE
    assert history[1].status is MemoryStatus.CURRENT
    assert history[1].evidence_episode_ids == ("recovery-episode-1",)


def test_unsafe_probe_result_fails_closed_without_creating_new_estimate(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)
    loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ))
    result = loop.accept_probe(ProbeMeasurement(
        value=1.48,
        standard_deviation=0.03,
        unit="kg",
        evidence_episode_id="unsafe-episode",
        conditions={"simulator": "test"},
        safety_envelope_clear=False,
    ))
    assert result.state is RecoveryState.HUMAN_REVIEW_REQUIRED
    assert len(store.history("object-1", "mass")) == 1
    assert store.latest("object-1", "mass").status is MemoryStatus.STALE


def test_imprecise_probe_is_recorded_but_not_cleared_as_current(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store, target_relative_uncertainty=0.05)
    loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ))
    result = loop.accept_probe(ProbeMeasurement(
        value=1.5,
        standard_deviation=0.2,
        unit="kg",
        evidence_episode_id="low-confidence-episode",
        conditions={"simulator": "test"},
        safety_envelope_clear=True,
    ))
    assert result.state is RecoveryState.INSUFFICIENT_EVIDENCE
    assert not result.replan_required
    assert not result.actuation_authorized
    assert store.latest("object-1", "mass").status is MemoryStatus.INSUFFICIENT_EVIDENCE


def test_hardware_mode_is_rejected_by_prototype(tmp_path):
    store = _store_with_mass(tmp_path)
    with pytest.raises(ValueError, match="hardware execution is disabled"):
        SimulationRecoveryLoop(store, execution_mode="hardware")


def test_non_simulation_event_is_rejected(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)
    result = loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
        source="hardware",
    ))
    assert result.state is RecoveryState.HUMAN_REVIEW_REQUIRED
    assert store.latest("object-1", "mass").status is MemoryStatus.CURRENT



def test_recovery_requests_second_probe_when_first_is_too_uncertain(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store, max_probe_attempts=2)
    loop.observe(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ))

    first = loop.accept_probe(ProbeMeasurement(
        value=1.5,
        standard_deviation=0.2,
        unit="kg",
        evidence_episode_id="recovery-uncertain",
        conditions={"simulator": "test"},
        safety_envelope_clear=True,
    ))
    assert first.state is RecoveryState.PROBE_REQUESTED
    assert first.probe_request is not None
    assert first.probe_request.attempt_number == 2
    assert store.latest("object-1", "mass").status is MemoryStatus.INSUFFICIENT_EVIDENCE

    second = loop.accept_probe(ProbeMeasurement(
        value=1.48,
        standard_deviation=0.03,
        unit="kg",
        evidence_episode_id="recovery-confirmation",
        conditions={"simulator": "test"},
        safety_envelope_clear=True,
    ))
    assert second.state is RecoveryState.READY_FOR_REPLAN
    assert second.replan_required
    assert store.latest("object-1", "mass").status is MemoryStatus.CURRENT
    assert len(store.latest("object-1", "mass").evidence_episode_ids) == 2



def test_recover_runs_simulated_probe_provider_end_to_end(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)
    calls = []

    def simulator_probe(request):
        calls.append(request)
        return ProbeMeasurement(
            value=1.47,
            standard_deviation=0.03,
            unit="kg",
            evidence_episode_id=f"auto-recovery-{len(calls)}",
            conditions={
                "simulator": "test",
                "effort_fraction": request.effort_fraction,
                "duration_s": request.duration_s,
            },
            safety_envelope_clear=True,
            source="simulation",
        )

    decision = loop.recover(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ), simulator_probe)

    assert len(calls) == 1
    assert calls[0].effort_fraction == pytest.approx(0.05)
    assert calls[0].source == "simulation"
    assert decision.state is RecoveryState.READY_FOR_REPLAN
    assert decision.replan_required
    assert not decision.actuation_authorized
    assert store.history("object-1", "mass")[0].status is MemoryStatus.STALE
    assert store.latest("object-1", "mass").status is MemoryStatus.CURRENT


def test_recover_automatically_retries_uncertain_simulated_probe(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store, max_probe_attempts=2)
    calls = []

    def simulator_probe(request):
        calls.append(request)
        uncertainty = 0.2 if request.attempt_number == 1 else 0.03
        return ProbeMeasurement(
            value=1.5 if request.attempt_number == 1 else 1.48,
            standard_deviation=uncertainty,
            unit="kg",
            evidence_episode_id=f"auto-retry-{request.attempt_number}",
            conditions={"simulator": "test"},
            safety_envelope_clear=True,
            source="simulation",
        )

    decision = loop.recover(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ), simulator_probe)

    assert [request.attempt_number for request in calls] == [1, 2]
    assert decision.state is RecoveryState.READY_FOR_REPLAN
    assert store.latest("object-1", "mass").status is MemoryStatus.CURRENT
    assert len(store.latest("object-1", "mass").evidence_episode_ids) == 2


def test_recover_fails_closed_when_simulator_probe_provider_raises(tmp_path):
    store = _store_with_mass(tmp_path)
    loop = SimulationRecoveryLoop(store)

    def broken_provider(_request):
        raise RuntimeError("simulator failed")

    decision = loop.recover(RecoveryEvent(
        object_id="object-1",
        parameter="mass",
        predicted_value=1.0,
        observed_value=1.5,
        predicted_std=0.02,
        observation_std=0.02,
    ), broken_provider)

    assert decision.state is RecoveryState.HUMAN_REVIEW_REQUIRED
    assert store.latest("object-1", "mass").status is MemoryStatus.STALE
    assert not decision.actuation_authorized
