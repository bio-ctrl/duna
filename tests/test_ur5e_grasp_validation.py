from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = str(Path(__file__).resolve().parents[1])
if REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, REPOSITORY_ROOT)

from experiments.robosuite_manipulation_showdown import (  # noqa: E402
    run_ur5e_grasp_validation,
)


def _fake_ur5e_trial(method: str, seed: int) -> dict:
    method_name = "Fure" if method == "Duna" else method
    return {
        "robot": "UR5e",
        "gripper": "Robotiq85",
        "method": method_name,
        "seed": int(seed),
        "grasp_acquired": True,
        "both_fingerpads_contacting_cube": True,
        "robosuite_grasp_predicate": True,
        "initial_cube_position_m": [0.1, 0.2, 0.8],
        "initial_grip_site_position_m": [0.4, 0.0, 0.9],
        "simulation_only": True,
        "actuation_authorized": False,
    }


def test_ur5e_grasp_validation_pairs_baseline_and_fure_without_authorizing_actuation(
    monkeypatch,
) -> None:
    import experiments.robosuite_manipulation_showdown as showdown

    monkeypatch.setattr(showdown, "run_ur5e_grasp_trial", _fake_ur5e_trial)
    result = run_ur5e_grasp_validation((11, 23))

    assert len(result["trials"]) == 4
    assert result["configuration"]["methods"].keys() == {"Baseline", "Fure"}
    assert all(row["robot"] == "UR5e" for row in result["trials"])
    assert all(row["grasp_acquired"] for row in result["trials"])
    assert all(row["both_fingerpads_contacting_cube"] for row in result["trials"])
    assert all(row["robosuite_grasp_predicate"] for row in result["trials"])
    assert all(row["actuation_authorized"] is False for row in result["trials"])
    assert result["actuation_authorized"] is False
    assert [row["method"] for row in result["trials"]] == [
        "Baseline", "Fure", "Baseline", "Fure"
    ]


def test_ur5e_grasp_validation_rejects_empty_or_duplicate_seed_sets() -> None:
    with pytest.raises(ValueError, match="non-empty and unique"):
        run_ur5e_grasp_validation(())
    with pytest.raises(ValueError, match="non-empty and unique"):
        run_ur5e_grasp_validation((11, 11))


def test_ur5e_grasp_validation_fails_on_unmatched_controller_reset_pose(
    monkeypatch,
) -> None:
    import experiments.robosuite_manipulation_showdown as showdown

    def mismatched_trial(method: str, seed: int) -> dict:
        row = _fake_ur5e_trial(method, seed)
        if method == "Fure":
            row["initial_grip_site_position_m"] = [0.41, 0.0, 0.9]
        return row

    monkeypatch.setattr(showdown, "run_ur5e_grasp_trial", mismatched_trial)
    with pytest.raises(AssertionError, match="unmatched UR5e grip_site"):
        run_ur5e_grasp_validation((11,))
