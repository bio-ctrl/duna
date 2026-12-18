import pytest
import numpy as np

from fure.benchmarks.manipulation_showdown import (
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
        "recovery_steps": 10 if method == "Duna" else 0,
        "recovery_latency_s": 0.5 if method == "Duna" else 0.0,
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
        _row("Panda", "Duna", 11),
    ])


def test_matched_initial_conditions_reject_mismatched_cube_pose():
    baseline = _row("Panda", "Baseline", 11)
    metis = _row("Panda", "Duna", 11)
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
        _row("Panda", "Duna", 11, success=True),
        _row("Panda", "Duna", 23, success=True),
    ]
    summary = summarize_trials(rows)
    baseline = next(item for item in summary if item["robot"] == "Panda" and item["method"] == "Baseline")
    metis = next(item for item in summary if item["robot"] == "Panda" and item["method"] == "Duna")
    assert baseline["trials"] == 2
    assert baseline["successful_trials"] == 1
    assert baseline["task_success_rate"] == pytest.approx(0.5)
    assert metis["task_success_rate"] == pytest.approx(1.0)
    assert baseline["mean_slip_distance_m"] == pytest.approx(0.01)
    assert baseline["mean_peak_cube_contact_force_n"] == pytest.approx(3.1)
    assert metis["mean_recovery_steps"] == pytest.approx(10.0)

def test_eef_target_converts_gripper_site_target_through_live_offset():
    from fure.benchmarks.manipulation_showdown import eef_target_for_gripper_site

    target = eef_target_for_gripper_site(
        [0.4, -0.1, 0.8],
        [0.03, 0.0, 0.02],
    )
    assert target.tolist() == pytest.approx([0.37, -0.1, 0.78])


def test_gripper_friction_proxy_uses_contact_wrench_ratio():
    from fure.benchmarks.manipulation_showdown import gripper_friction_proxy

    assert gripper_friction_proxy(10.0, 0.8) == pytest.approx(0.08)


def test_gripper_friction_proxy_rejects_no_normal_contact():
    from fure.benchmarks.manipulation_showdown import gripper_friction_proxy

    with pytest.raises(ValueError, match="normal force"):
        gripper_friction_proxy(0.0, 0.8)


def test_gripper_frame_offset_uses_the_named_grip_site_world_position():
    from types import SimpleNamespace
    import numpy as np

    from fure.adapters.robosuite import gripper_grasp_site_offset

    model = SimpleNamespace(
        nsite=1,
        site=lambda index: SimpleNamespace(name="robot0_right_grip_site"),
    )
    data = SimpleNamespace(site_xpos=np.asarray([[0.43, -0.1, 0.82]]))
    env = SimpleNamespace(
        sim=SimpleNamespace(
            model=SimpleNamespace(_model=model),
            data=SimpleNamespace(_data=data),
        )
    )
    name, offset = gripper_grasp_site_offset(env, [0.4, -0.1, 0.8])
    assert name == "robot0_right_grip_site"
    assert offset.tolist() == pytest.approx([0.03, 0.0, 0.02])

def test_eef_target_converts_pad_center_target_through_live_geometry_offset():
    from fure.benchmarks.manipulation_showdown import eef_target_for_gripper_pad_center

    target = eef_target_for_gripper_pad_center(
        [0.4, -0.1, 0.8],
        [0.0, 0.0, 0.015],
    )
    assert target.tolist() == pytest.approx([0.4, -0.1, 0.785])


def test_gripper_pad_center_offset_uses_mean_live_collision_geom_centers():
    from types import SimpleNamespace
    import numpy as np

    from fure.adapters.robosuite import gripper_fingerpad_center_offset

    names = [
        "gripper0_right_finger1_pad_collision",
        "gripper0_right_finger2_pad_collision",
    ]
    model = SimpleNamespace(
        ngeom=2,
        geom=lambda index: SimpleNamespace(name=names[index]),
    )
    data = SimpleNamespace(
        geom_xpos=np.asarray([
            [0.40, -0.03, 0.785],
            [0.40, 0.03, 0.785],
        ])
    )
    env = SimpleNamespace(
        sim=SimpleNamespace(
            model=SimpleNamespace(_model=model),
            data=SimpleNamespace(_data=data),
        )
    )
    found_names, offset = gripper_fingerpad_center_offset(env, [0.4, 0.0, 0.8])
    assert found_names == tuple(names)
    assert offset.tolist() == pytest.approx([0.0, 0.0, -0.015])

def test_fingerpad_alignment_delta_maps_vertical_opening_axis_to_horizontal():
    from types import SimpleNamespace
    import numpy as np

    from fure.adapters.robosuite import gripper_fingerpad_alignment_delta

    names = [
        "gripper0_right_left_fingerpad_collision",
        "gripper0_right_right_fingerpad_collision",
    ]
    model = SimpleNamespace(
        ngeom=2,
        geom=lambda index: SimpleNamespace(name=names[index]),
    )
    # Opening axis is vertical; pad-pair extension is horizontal.
    data = SimpleNamespace(
        geom_xpos=np.asarray([
            [0.44, 0.0, 0.04],
            [0.44, 0.0, -0.04],
        ]),
        geom_xmat=np.asarray([
            [[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]],
            [[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]],
        ]),
    )
    model.geom_size = np.asarray([[0.01, 0.001, 0.01675], [0.01, 0.001, 0.01675]])
    env = SimpleNamespace(
        sim=SimpleNamespace(
            model=SimpleNamespace(_model=model),
            data=SimpleNamespace(_data=data),
        )
    )
    delta = gripper_fingerpad_alignment_delta(env, [0.4, 0.0, 0.0])
    assert np.linalg.norm(delta) > 1.0


def test_fingerpad_alignment_delta_returns_zero_for_already_aligned_geometry():
    from types import SimpleNamespace
    import numpy as np

    from fure.adapters.robosuite import gripper_fingerpad_alignment_delta

    names = [
        "gripper0_right_left_fingerpad_collision",
        "gripper0_right_right_fingerpad_collision",
    ]
    model = SimpleNamespace(
        ngeom=2,
        geom=lambda index: SimpleNamespace(name=names[index]),
    )
    data = SimpleNamespace(
        geom_xpos=np.asarray([
            [0.4, -0.03, -0.02],
            [0.4, 0.03, -0.02],
        ]),
        geom_xmat=np.asarray([np.eye(3), np.eye(3)]),
    )
    model.geom_size = np.asarray([[0.01, 0.001, 0.01675], [0.01, 0.001, 0.01675]])
    env = SimpleNamespace(
        sim=SimpleNamespace(
            model=SimpleNamespace(_model=model),
            data=SimpleNamespace(_data=data),
        )
    )
    delta = gripper_fingerpad_alignment_delta(env, [0.4, 0.0, 0.0])
    assert np.linalg.norm(delta) == pytest.approx(0.0, abs=1e-7)




def test_higher_contact_friction_utilization_strictly_reduces_lift_fraction():
    from fure.benchmarks.manipulation_showdown import (
        utilization_adjusted_lift_fraction,
    )

    baseline_fraction = utilization_adjusted_lift_fraction(0.20, 0.20)
    higher_utilization_fraction = utilization_adjusted_lift_fraction(0.20, 0.80)

    assert baseline_fraction == pytest.approx(1.0)
    assert higher_utilization_fraction == pytest.approx(0.5)
    assert higher_utilization_fraction < baseline_fraction


def test_utilization_scaling_rejects_invalid_or_nonfinite_evidence():
    from fure.benchmarks.manipulation_showdown import (
        utilization_adjusted_lift_fraction,
    )

    with pytest.raises(ValueError, match="pre-intervention"):
        utilization_adjusted_lift_fraction(0.0, 0.2)
    with pytest.raises(ValueError, match="updated utilization"):
        utilization_adjusted_lift_fraction(0.2, float("nan"))



def test_contact_ratio_change_trigger_is_symmetric_for_increase_and_decrease():
    from fure.benchmarks.manipulation_showdown import contact_ratio_change_is_spike

    assert contact_ratio_change_is_spike(0.068244, 0.08)
    assert contact_ratio_change_is_spike(0.500799, 0.08)
    assert not contact_ratio_change_is_spike(0.08, 0.085)


def test_contact_ratio_change_trigger_rejects_invalid_values():
    from fure.benchmarks.manipulation_showdown import contact_ratio_change_is_spike

    assert contact_ratio_change_is_spike(0.1, 0.0)
    assert not contact_ratio_change_is_spike(0.0, 0.0)
    with pytest.raises(ValueError, match="observed contact ratio"):
        contact_ratio_change_is_spike(0.1, float("nan"))


def test_normalized_action_slew_limits_upward_and_downward_changes():
    from fure.benchmarks.manipulation_showdown import slew_limit_normalized_action

    assert slew_limit_normalized_action(0.0, 0.28) == pytest.approx(0.04)
    assert slew_limit_normalized_action(0.20, 0.0) == pytest.approx(0.16)
    assert slew_limit_normalized_action(0.20, 0.22) == pytest.approx(0.22)


def test_normalized_action_slew_rejects_nonfinite_values():
    from fure.benchmarks.manipulation_showdown import slew_limit_normalized_action

    with pytest.raises(ValueError, match="actions must be finite"):
        slew_limit_normalized_action(0.0, float("nan"))



def test_coulomb_grip_margin_and_upward_acceleration_boundary_match_first_principles():
    from fure.benchmarks.manipulation_showdown import (
        coulomb_grip_margin_ratio,
        upward_acceleration_boundary_m_s2,
    )

    margin = coulomb_grip_margin_ratio(0.15, 0.12, 22.3)
    boundary = upward_acceleration_boundary_m_s2(0.15, 0.12, 22.3)

    assert margin == pytest.approx(1.82, rel=0.01)
    assert boundary == pytest.approx(8.03, abs=0.03)


def test_coulomb_grip_helpers_reject_nonphysical_inputs():
    from fure.benchmarks.manipulation_showdown import (
        coulomb_grip_margin_ratio,
        upward_acceleration_boundary_m_s2,
    )

    with pytest.raises(ValueError, match="mass/gravity"):
        coulomb_grip_margin_ratio(0.0, 0.12, 22.3)
    with pytest.raises(ValueError, match="finite"):
        upward_acceleration_boundary_m_s2(0.15, 0.12, float("nan"))


def test_geometry_derived_top_down_frame_preserves_unoriented_axis_signs():
    from fure.adapters.robosuite import geometry_derived_top_down_pad_frame

    current_opening = np.array([0.0, -1.0, 0.0])
    current_extension = np.array([0.0, 0.0, 1.0])
    current_y = np.cross(current_extension, current_opening)
    current_frame = np.column_stack((current_opening, current_y, current_extension))

    plan = geometry_derived_top_down_pad_frame(
        current_opening_axis_world=current_opening,
        current_extension_axis_world=current_extension,
        current_pad_frame_rotation_world=current_frame,
        cube_rotation_world=np.eye(3),
        table_normal_world=[0.0, 0.0, 1.0],
    )

    assert plan["selected_cube_local_axis_index"] == 1
    assert plan["opening_axis_sign_dot"] == pytest.approx(1.0)
    assert plan["extension_axis_sign_dot"] == pytest.approx(1.0)
    assert plan["current_to_target_pad_rotation_angle_rad"] == pytest.approx(0.0, abs=1e-7)
    assert np.asarray(plan["target_opening_axis_world"]) == pytest.approx(current_opening)
    assert np.asarray(plan["target_extension_axis_world"]) == pytest.approx(current_extension)


def test_geometry_derived_top_down_frame_uses_cube_axis_and_table_normal():
    from fure.adapters.robosuite import geometry_derived_top_down_pad_frame

    current_opening = np.array([0.0, -1.0, 0.0])
    current_extension = np.array([0.0, 0.0, 1.0])
    current_frame = np.column_stack((
        current_opening,
        np.cross(current_extension, current_opening),
        current_extension,
    ))
    angle = np.deg2rad(6.0)
    cube_rotation = np.array([
        [np.cos(angle), -np.sin(angle), 0.0],
        [np.sin(angle), np.cos(angle), 0.0],
        [0.0, 0.0, 1.0],
    ])
    table_normal = np.array([0.0, 0.0, 1.0])

    plan = geometry_derived_top_down_pad_frame(
        current_opening_axis_world=current_opening,
        current_extension_axis_world=current_extension,
        current_pad_frame_rotation_world=current_frame,
        cube_rotation_world=cube_rotation,
        table_normal_world=table_normal,
    )

    target = np.asarray(plan["target_pad_frame_rotation_world"])
    assert plan["selected_cube_local_axis_index"] == 1
    assert plan["cube_axis_alignment_abs_dot"] > 0.99
    assert plan["current_to_target_pad_rotation_angle_rad"] < np.deg2rad(10.0)
    assert np.allclose(target.T @ target, np.eye(3), atol=1e-7)
    assert np.linalg.det(target) == pytest.approx(1.0, abs=1e-7)
    assert np.dot(plan["target_extension_axis_world"], table_normal) == pytest.approx(1.0)
    assert np.dot(plan["target_opening_axis_world"], current_opening) > 0.99


def test_geometry_derived_top_down_frame_rejects_degenerate_cube_plane_axes():
    from fure.adapters.robosuite import geometry_derived_top_down_pad_frame

    current_opening = np.array([1.0, 0.0, 0.0])
    current_extension = np.array([0.0, 0.0, 1.0])
    current_frame = np.column_stack((
        current_opening,
        np.cross(current_extension, current_opening),
        current_extension,
    ))
    with pytest.raises(RuntimeError, match="no cube collision axis"):
        geometry_derived_top_down_pad_frame(
            current_opening_axis_world=current_opening,
            current_extension_axis_world=current_extension,
            current_pad_frame_rotation_world=current_frame,
            cube_rotation_world=np.eye(3),
            table_normal_world=[1.0, 0.0, 0.0],
        )

