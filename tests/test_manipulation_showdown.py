import pytest

from metis.benchmarks.manipulation_showdown import (
    relative_slip_distance,
    summarize_trials,
    validate_matched_initial_conditions,
)


def _row(robot, method, seed, success=True):
    return {
        "robot": robot,
        "method": method,
        "seed": seed,
        "task_success": success,
        "grasp_acquired": True,
        "perturbation_applied": True,
        "slip_distance_m": 0.01,
        "object_displacement_m": 0.15,
        "peak_contact_force_n": 4.2,
        "peak_cube_contact_force_n": 3.1,
        "recovery_steps": 10 if method == "METIS" else 0,
        "recovery_latency_s": 0.5 if method == "METIS" else 0.0,
        "total_simulation_steps": 100,
        "initial_cube_position_m": [0.0, 0.0, 0.82],
        "initial_eef_position_m": [0.1, 0.0, 0.95],
    }


def test_relative_slip_is_zero_when_grasp_transform_is_unchanged():
    assert relative_slip_distance([0.0, 0.0, -0.1], [0.2, 0.1, 0.8], [0.2, 0.1, 0.9]) == pytest.approx(0.0)


def test_relative_slip_measures_object_to_eef_drift():
    value = relative_slip_distance([0.0, 0.0, -0.1], [0.2, 0.1, 0.81], [0.2, 0.1, 0.9])
    assert value == pytest.approx(0.01)


def test_matched_initial_conditions_accept_same_robot_seed_pair():
    validate_matched_initial_conditions([
        _row("Panda", "Baseline", 11),
        _row("Panda", "METIS", 11),
    ])


def test_matched_initial_conditions_reject_mismatched_cube_pose():
    baseline = _row("Panda", "Baseline", 11)
    metis = _row("Panda", "METIS", 11)
    metis["initial_cube_position_m"] = [0.01, 0.0, 0.82]
    with pytest.raises(AssertionError, match="unmatched initial_cube_position_m"):
        validate_matched_initial_conditions([baseline, metis])


def test_matched_initial_conditions_reject_missing_controller_result():
    with pytest.raises(AssertionError, match="missing paired controller"):
        validate_matched_initial_conditions([_row("UR5e", "Baseline", 23)])


def test_aggregate_summary_keeps_failed_trials_in_denominator():
    rows = [
        _row("Panda", "Baseline", 11, success=True),
        _row("Panda", "Baseline", 23, success=False),
        _row("Panda", "METIS", 11, success=True),
        _row("Panda", "METIS", 23, success=True),
    ]
    summary = summarize_trials(rows)
    baseline = next(item for item in summary if item["robot"] == "Panda" and item["method"] == "Baseline")
    metis = next(item for item in summary if item["robot"] == "Panda" and item["method"] == "METIS")
    assert baseline["trials"] == 2
    assert baseline["successful_trials"] == 1
    assert baseline["task_success_rate"] == pytest.approx(0.5)
    assert metis["task_success_rate"] == pytest.approx(1.0)
    assert baseline["mean_slip_distance_m"] == pytest.approx(0.01)
    assert baseline["mean_peak_cube_contact_force_n"] == pytest.approx(3.1)
    assert metis["mean_recovery_steps"] == pytest.approx(10.0)
