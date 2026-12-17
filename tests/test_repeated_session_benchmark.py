import pytest

from metis.benchmarks.repeated_session import (
    predicted_relative_mass_std,
    run_benchmark,
    select_probe_duration,
    simulate_mass_probe,
)


def test_mujoco_mass_probe_recovers_known_mass_and_reports_duration():
    result = simulate_mass_probe(2.0, seed=7, position_noise_std_m=0.0)
    assert abs(result.estimated_mass_kg - 2.0) < 1e-6
    assert result.samples > 10
    assert result.mass_std_kg == 0.0
    assert result.duration_s == pytest.approx(0.25)


def test_adaptive_duration_selects_longer_window_for_high_noise():
    low = select_probe_duration(
        calibrated_position_noise_std_m=1e-5,
        mass_upper_bound_kg=25.0,
    )
    high = select_probe_duration(
        calibrated_position_noise_std_m=5e-5,
        mass_upper_bound_kg=25.0,
    )
    assert low == pytest.approx(0.25)
    assert high == pytest.approx(0.5)
    assert predicted_relative_mass_std(
        mass_kg=25.0,
        position_noise_std_m=5e-5,
        duration_s=0.5,
    ) <= 0.05


def test_selector_fails_closed_when_no_duration_meets_precision():
    with pytest.raises(ValueError, match="no candidate"):
        select_probe_duration(
            calibrated_position_noise_std_m=1e-2,
            mass_upper_bound_kg=25.0,
            candidate_durations_s=(0.25, 0.5),
        )


def test_repeated_session_benchmark_is_deterministic_and_adaptive():
    first = run_benchmark(trials=3, seed=123, noise_std_m=5e-5)
    second = run_benchmark(trials=3, seed=123, noise_std_m=5e-5)
    assert first == second
    assert first["configuration"]["adaptive_probe_duration_s"] == pytest.approx(0.5)
    assert first["baselines"]["metis_memory"]["mean_probe_episodes_per_four_sessions"] == 4
    assert first["baselines"]["metis_memory"]["mean_probe_seconds_per_four_sessions"] < first["baselines"]["cold_start"]["mean_probe_seconds_per_four_sessions"]
    assert first["change_monitor"]["change_detection_recall"] == 1.0
