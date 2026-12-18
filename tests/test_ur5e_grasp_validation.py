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



def test_ur5e_position_delta_uses_desired_goal_while_closing():
    import numpy as np

    from experiments.robosuite_manipulation_showdown import (
        _ur5e_position_delta_for_gripper_command,
    )

    target = np.array([0.5, -0.1, 0.9])
    achieved = np.array([0.3, -0.2, 0.8])
    desired = np.array([0.45, -0.15, 0.85])

    delta, update_mode = _ur5e_position_delta_for_gripper_command(
        target,
        achieved,
        desired,
        gripper_command=1.0,
    )

    assert update_mode == "desired"
    assert delta == pytest.approx([0.05, 0.05, 0.05])


def test_ur5e_position_delta_uses_achieved_pose_while_opening_or_idle():
    import numpy as np

    from experiments.robosuite_manipulation_showdown import (
        _ur5e_position_delta_for_gripper_command,
    )

    target = np.array([0.5, -0.1, 0.9])
    achieved = np.array([0.3, -0.2, 0.8])
    desired = np.array([0.45, -0.15, 0.85])

    for gripper_command in (-1.0, 0.0):
        delta, update_mode = _ur5e_position_delta_for_gripper_command(
            target,
            achieved,
            desired,
            gripper_command=gripper_command,
        )
        assert update_mode == "achieved"
        assert delta == pytest.approx([0.2, 0.1, 0.1])


def test_ur5e_position_delta_falls_back_to_achieved_when_no_desired_goal_exists():
    from experiments.robosuite_manipulation_showdown import (
        _ur5e_position_delta_for_gripper_command,
    )

    delta, update_mode = _ur5e_position_delta_for_gripper_command(
        [0.5, -0.1, 0.9],
        [0.3, -0.2, 0.8],
        None,
        gripper_command=1.0,
    )

    assert update_mode == "achieved"
    assert delta == pytest.approx([0.2, 0.1, 0.1])


def test_ur5e_position_delta_rejects_nonfinite_pose_data():
    from experiments.robosuite_manipulation_showdown import (
        _ur5e_position_delta_for_gripper_command,
    )

    with pytest.raises(ValueError, match="finite 3D"):
        _ur5e_position_delta_for_gripper_command(
            [0.5, 0.0, 0.9],
            [0.3, 0.0, 0.8],
            [float("nan"), 0.0, 0.8],
            gripper_command=1.0,
        )



def test_ur5e_robotiq85_close_polarity_and_live_composite_action_slice():
    from types import SimpleNamespace

    import numpy as np

    from experiments.robosuite_manipulation_showdown import (
        GRIPPER_CLOSE_COMMAND,
        GRIPPER_OPEN_COMMAND,
        _ur5e_gripper_action_slice,
    )

    # robosuite 1.5.2 Robotiq85Gripper.format_action documents -1=open,
    # +1=closed; the composite controller forwards its right_gripper slice.
    assert GRIPPER_CLOSE_COMMAND == pytest.approx(1.0)
    assert GRIPPER_OPEN_COMMAND == pytest.approx(-1.0)
    env = SimpleNamespace(robots=[SimpleNamespace(
        composite_controller=SimpleNamespace(
            _action_split_indexes={"right_gripper": (6, 7)}
        )
    )])
    action = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, GRIPPER_CLOSE_COMMAND])
    assert _ur5e_gripper_action_slice(env, action) == pytest.approx([1.0])
    action[-1] = GRIPPER_OPEN_COMMAND
    assert _ur5e_gripper_action_slice(env, action) == pytest.approx([-1.0])


def test_geometry_derived_grasp_waypoints_clear_table_and_center_pads_on_opposing_faces():
    import numpy as np

    from fure.adapters.robosuite import geometry_derived_grasp_waypoints

    result = geometry_derived_grasp_waypoints(
        cube_center_world=[0.0, 0.0, 0.82],
        cube_rotation_world=np.eye(3),
        cube_half_sizes_local=[0.02, 0.02, 0.02],
        table_surface_point_world=[0.0, 0.0, 0.80],
        table_normal_world=[0.0, 0.0, 1.0],
        opening_axis_world=[0.0, 1.0, 0.0],
        left_pad_rotation_world=np.eye(3),
        left_pad_half_sizes_local=[0.005, 0.005, 0.025],
        right_pad_rotation_world=np.eye(3),
        right_pad_half_sizes_local=[0.005, 0.005, 0.025],
        clearance_m=0.002,
    )

    assert result["cube_bottom_gap_m"] == pytest.approx(0.0)
    assert result["descend_pad_midpoint_world"] == pytest.approx([0.0, 0.0, 0.827])
    assert result["approach_pad_midpoint_world"] == pytest.approx([0.0, 0.0, 0.867])
    assert result["target_left_pad_center_world"] == pytest.approx([0.0, -0.025, 0.827])
    assert result["target_right_pad_center_world"] == pytest.approx([0.0, 0.025, 0.827])
    assert result["target_pad_center_separation_m"] == pytest.approx(0.05)
    assert result["descend_pad_midpoint_world"][2] - 0.025 > 0.80
    assert result["simulation_only"] is True
    assert result["actuation_authorized"] is False


def test_geometry_derived_grasp_waypoints_reject_cube_below_support_plane():
    import numpy as np

    from fure.adapters.robosuite import geometry_derived_grasp_waypoints

    with pytest.raises(ValueError, match="penetrates"):
        geometry_derived_grasp_waypoints(
            cube_center_world=[0.0, 0.0, 0.805],
            cube_rotation_world=np.eye(3),
            cube_half_sizes_local=[0.02, 0.02, 0.02],
            table_surface_point_world=[0.0, 0.0, 0.80],
            table_normal_world=[0.0, 0.0, 1.0],
            opening_axis_world=[0.0, 1.0, 0.0],
            left_pad_rotation_world=np.eye(3),
            left_pad_half_sizes_local=[0.005, 0.005, 0.025],
            right_pad_rotation_world=np.eye(3),
            right_pad_half_sizes_local=[0.005, 0.005, 0.025],
        )
