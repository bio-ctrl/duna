from metis.benchmarks.repeated_session import run_benchmark, simulate_mass_probe


def test_mujoco_mass_probe_recovers_known_mass():
    result = simulate_mass_probe(2.0, seed=7, position_noise_std_m=0.0)
    assert abs(result.estimated_mass_kg - 2.0) < 1e-6
    assert result.samples > 10
    assert result.mass_std_kg == 0.0
    noisy = simulate_mass_probe(2.0, seed=7, position_noise_std_m=1e-6)
    assert noisy.mass_std_kg > 0.0


def test_repeated_session_benchmark_is_deterministic_and_reports_comparisons():
    first = run_benchmark(trials=3, seed=123, noise_std_m=1e-6)
    second = run_benchmark(trials=3, seed=123, noise_std_m=1e-6)
    assert first == second
    assert set(first["baselines"]) == {"cold_start", "blind_memory", "metis_memory"}
    assert first["change_monitor"]["change_detection_recall"] == 1.0
    assert first["baselines"]["metis_memory"]["mean_probe_interactions_per_four_sessions"] < first["baselines"]["cold_start"]["mean_probe_interactions_per_four_sessions"]
