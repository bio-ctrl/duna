from __future__ import annotations

import csv

from fure.cli import (
    actuation_authorized,
    main,
    offline_analysis_only,
    simulation_only,
)


def test_cli_safety_constants_are_fail_closed() -> None:
    assert simulation_only is True
    assert offline_analysis_only is True
    assert actuation_authorized is False


def test_benchmark_displays_archived_results_without_rerunning_simulation(capsys) -> None:
    assert main(["--benchmark"]) == 0
    output = capsys.readouterr().out
    assert "ARCHIVED REPEATED-SESSION SIMULATION REPORT" in output
    assert "does not launch MuJoCo" in output
    assert "4 vs 12 episodes (-66.7%)" in output
    assert "1.587% vs 5.284%" in output
    assert "physical robot measurements" in output
    assert "offline_analysis_only=True" in output
    assert "actuation_authorized=False" in output


def test_cross_arm_runs_only_local_synthetic_csv_fixture_suite(capsys) -> None:
    assert main(["--cross-arm"]) == 0
    output = capsys.readouterr().out
    assert "SYNTHETIC OFFLINE CSV FIXTURES" in output
    assert "franka_panda" in output
    assert "lerobot_so101" in output
    assert "ur5e" in output
    assert "v1 STALE -> v2 CURRENT" in output
    assert "INSUFFICIENT_EVIDENCE" in output
    assert "not physical transfer validation" in output
    assert "offline_analysis_only=True" in output
    assert "actuation_authorized=False" in output


def test_analyze_csv_reads_a_local_recorded_file(tmp_path, capsys) -> None:
    source = tmp_path / "recorded.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "timestamp_s", "fx", "fy", "fz", "ee_x", "ee_y", "ee_z",
            "object_id", "contact_active",
        ])
        for index in range(9):
            writer.writerow([
                index * 0.1, 0.0, 0.0, 1.0, index * 0.001, 0.0, 0.2,
                "lab-object-1", "true",
            ])

    assert main(["--analyze-csv", str(source)]) == 0
    output = capsys.readouterr().out
    assert "FURE OFFLINE TELEMETRY SUMMARY" in output
    assert "lab-object-1" in output
    assert "offline_analysis_only=True" in output
    assert "actuation_authorized=False" in output


def test_analyze_csv_returns_error_for_missing_file(tmp_path, capsys) -> None:
    missing = tmp_path / "does-not-exist.csv"
    assert main(["--analyze-csv", str(missing)]) == 2
    assert "CSV file not found" in capsys.readouterr().err
