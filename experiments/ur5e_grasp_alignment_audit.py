"""Audit UR5e / Robotiq85 reset frames and OSC orientation tracking.

This reproduces the existing geometry-alignment loop in robosuite/MuJoCo.
It is simulation-only, records frame matrices and controller tracking data,
and never connects to or authorizes a physical robot.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.spatial.transform import Rotation

_EXPERIMENTS_DIR = str(Path(__file__).resolve().parent)
if _EXPERIMENTS_DIR not in sys.path:
    sys.path.insert(0, _EXPERIMENTS_DIR)

from robosuite_manipulation_showdown import (  # noqa: E402
    GRIPPER_OPEN_COMMAND,
    _make_env,
    _position_action,
)
from fure.adapters.robosuite import (  # noqa: E402
    _rotation_angle,
    gripper_fingerpad_alignment_delta,
    gripper_fingerpad_center_offset,
    gripper_fingerpad_frame_diagnostics,
)


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value


def _quat_matrix_xyzw(quaternion: Any) -> np.ndarray:
    value = np.asarray(quaternion, dtype=float)
    if value.shape != (4,) or not np.all(np.isfinite(value)):
        raise ValueError("expected finite xyzw quaternion from robosuite observation")
    return Rotation.from_quat(value).as_matrix()


def _orientation_error(target: np.ndarray, actual: np.ndarray) -> float:
    return _rotation_angle(np.asarray(target, dtype=float) @ np.asarray(actual, dtype=float).T)


def _site_id_by_name(env: Any, name: str) -> int:
    model = env.sim.model._model
    matches = [
        index for index in range(int(model.nsite))
        if str(model.site(index).name) == name
    ]
    if len(matches) != 1:
        raise RuntimeError(f"expected exactly one site named {name!r}; found {matches}")
    return matches[0]


def _run_one(seed: int, *, max_alignment_steps: int = 40) -> dict[str, Any]:
    env = _make_env("UR5e", int(seed))
    try:
        observation = env.reset()
        if "robot0_eef_quat_site" not in observation:
            raise RuntimeError(
                "robosuite observation is missing robot0_eef_quat_site; "
                "refusing to use the inconsistent robot0_eef_quat body field"
            )

        reset_eef_position = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
        reset_eef_quat_body = np.asarray(observation["robot0_eef_quat"], dtype=float).copy()
        reset_eef_quat_site = np.asarray(observation["robot0_eef_quat_site"], dtype=float).copy()
        eef_position = reset_eef_position.copy()
        geometry = gripper_fingerpad_frame_diagnostics(env, eef_position)
        grip_site_name = str(geometry["grip_site_name"])
        grip_site_id = _site_id_by_name(env, grip_site_name)

        site_rotation_direct = np.asarray(
            env.sim.data._data.site_xmat[grip_site_id], dtype=float
        ).reshape(3, 3)
        site_rotation_from_observation = _quat_matrix_xyzw(
            observation["robot0_eef_quat_site"]
        )
        body_rotation_from_observation = _quat_matrix_xyzw(
            observation["robot0_eef_quat"]
        )
        hand_rotation = np.asarray(geometry["hand_body_rotation_world"], dtype=float)

        # The composite OSC part controller owns the definitive simulation
        # reference. Read its own site matrix so quaternion, model-geom, and
        # controller telemetry are compared in the same MuJoCo data context.
        controller = env.robots[0].composite_controller.part_controllers["right"]
        controller_model = controller.sim.model._model
        controller_data = controller.sim.data._data
        controller_site_matches = [
            index for index in range(int(controller_model.nsite))
            if str(controller_model.site(index).name) == str(controller.ref_name)
        ]
        if len(controller_site_matches) != 1:
            raise RuntimeError(
                f"expected one OSC reference site {controller.ref_name!r}; "
                f"found {controller_site_matches}"
            )
        controller_site_id = int(controller_site_matches[0])
        controller_site_rotation = np.asarray(
            controller_data.site_xmat[controller_site_id], dtype=float
        ).reshape(3, 3)
        controller_site_position = np.asarray(
            controller_data.site_xpos[controller_site_id], dtype=float
        )

        robot_sim = env.robots[0].sim
        robot_model = robot_sim.model._model
        robot_data = robot_sim.data._data
        robot_eef_site_id = int(env.robots[0].eef_site_id["right"])
        robot_eef_site_name = str(robot_model.site(robot_eef_site_id).name)
        robot_eef_site_rotation = np.asarray(
            robot_data.site_xmat[robot_eef_site_id], dtype=float
        ).reshape(3, 3)
        robot_eef_site_position = np.asarray(
            robot_data.site_xpos[robot_eef_site_id], dtype=float
        )

        model = env.sim.model._model
        data = env.sim.data._data
        cube_body_id = int(env.cube_body_id)
        cube_geom_ids = [
            index for index in range(int(model.ngeom))
            if int(model.geom_bodyid[index]) == cube_body_id
        ]
        cube_geom_records = [
            {
                "name": str(model.geom(index).name),
                "position_world": np.asarray(data.geom_xpos[index], dtype=float).copy(),
                "rotation_world": np.asarray(data.geom_xmat[index], dtype=float).reshape(3, 3).copy(),
                "size_local": np.asarray(model.geom_size[index], dtype=float).copy(),
            }
            for index in cube_geom_ids
        ]
        table_geom_ids = [
            index for index in range(int(model.ngeom))
            if "table" in str(model.geom(index).name).lower()
            and "collision" in str(model.geom(index).name).lower()
        ]
        table_geom_records = [
            {
                "name": str(model.geom(index).name),
                "position_world": np.asarray(data.geom_xpos[index], dtype=float).copy(),
                "rotation_world": np.asarray(data.geom_xmat[index], dtype=float).reshape(3, 3).copy(),
                "normal_world": np.asarray(data.geom_xmat[index], dtype=float).reshape(3, 3)[:, 2].copy(),
                "size_local": np.asarray(model.geom_size[index], dtype=float).copy(),
            }
            for index in table_geom_ids
        ]

        # The controller tracks its ref_name site, not the legacy EEF-body
        # quaternion. Inspect the actual controller reference and scaling.
        controller = env.robots[0].composite_controller.part_controllers["right"]
        if str(controller.ref_name) != grip_site_name:
            raise RuntimeError(
                f"OSC ref_name {controller.ref_name!r} differs from measured "
                f"grip_site {grip_site_name!r}"
            )
        if controller.input_ref_frame != "world":
            raise RuntimeError(
                f"audit expected world-frame OSC input, got {controller.input_ref_frame!r}"
            )

        initial_alignment = gripper_fingerpad_alignment_delta(env, eef_position)
        initial_alignment_norm = float(np.linalg.norm(initial_alignment))
        initial_pad_midpoint = np.asarray(
            geometry["fingerpad_midpoint_world"], dtype=float
        ).copy()
        initial_site_rotation = site_rotation_direct.copy()
        _, pad_offset = gripper_fingerpad_center_offset(env, eef_position)
        held_pad_center = eef_position + pad_offset

        output_scale = np.asarray(controller.output_max[3:6], dtype=float)
        output_min = np.asarray(controller.output_min[3:6], dtype=float)
        input_min = np.asarray(controller.input_min[3:6], dtype=float)
        input_max = np.asarray(controller.input_max[3:6], dtype=float)
        if output_scale.shape != (3,) or np.any(np.abs(output_scale) <= 1e-10):
            raise RuntimeError(f"invalid OSC orientation output scale: {output_scale}")

        tracking_rows: list[dict[str, Any]] = []
        max_normalized_input = 0.0
        clipped_command_count = 0
        for index in range(int(max_alignment_steps)):
            eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
            remaining = gripper_fingerpad_alignment_delta(env, eef_now)
            remaining_norm = float(np.linalg.norm(remaining))
            if remaining_norm <= 0.04:
                break

            piece = remaining * min(1.0, 0.08 / remaining_norm)
            normalized_command = piece / output_scale
            max_normalized_input = max(
                max_normalized_input,
                float(np.max(np.abs(normalized_command))),
            )
            if np.any(normalized_command < input_min) or np.any(normalized_command > input_max):
                clipped_command_count += 1

            action = _position_action(
                env,
                observation,
                held_pad_center,
                gripper_command=GRIPPER_OPEN_COMMAND,
                max_action_fraction=0.20,
                orientation_action=normalized_command,
            )
            observation = env.step(action)[0]

            controller = env.robots[0].composite_controller.part_controllers["right"]
            actual_site_rotation = np.asarray(
                env.sim.data._data.site_xmat[grip_site_id], dtype=float
            ).reshape(3, 3)
            goal_rotation = np.asarray(controller.goal_ori, dtype=float)
            updated_eef_position = np.asarray(observation["robot0_eef_pos"], dtype=float)
            updated_geometry = gripper_fingerpad_frame_diagnostics(
                env, updated_eef_position
            )
            current_remaining = float(np.linalg.norm(
                gripper_fingerpad_alignment_delta(env, updated_eef_position)
            ))
            tracking_rows.append({
                "alignment_step": index + 1,
                "requested_world_rotation_increment_rad": piece.copy(),
                "normalized_osc_orientation_command": normalized_command.copy(),
                "normalized_command_max_abs": float(np.max(np.abs(normalized_command))),
                "orientation_goal_tracking_error_rad": _orientation_error(
                    goal_rotation, actual_site_rotation
                ),
                "remaining_pad_frame_alignment_error_rad": current_remaining,
                "actual_grip_site_rotation_world": actual_site_rotation.copy(),
                "actual_fingerpad_frame_rotation_world": updated_geometry[
                    "fingerpad_frame_rotation_world"
                ],
                "fingerpad_midpoint_position_error_m": float(np.linalg.norm(
                    np.asarray(updated_geometry["fingerpad_midpoint_world"])
                    - initial_pad_midpoint
                )),
                "actuation_authorized": False,
            })

        final_position = np.asarray(observation["robot0_eef_pos"], dtype=float)
        final_geometry = gripper_fingerpad_frame_diagnostics(env, final_position)
        final_site_rotation = np.asarray(
            env.sim.data._data.site_xmat[grip_site_id], dtype=float
        ).reshape(3, 3)
        final_controller = env.robots[0].composite_controller.part_controllers["right"]
        final_goal_rotation = np.asarray(final_controller.goal_ori, dtype=float)

        return _jsonable({
            "seed": int(seed),
            "robot": "UR5e",
            "gripper": "Robotiq85",
            "simulation_only": True,
            "actuation_authorized": False,
            "reset_geometry": {
                **geometry,
                "robot0_eef_pos_world": reset_eef_position,
                "robot0_eef_quat_body_xyzw": reset_eef_quat_body,
                "robot0_eef_quat_site_xyzw": reset_eef_quat_site,
                "controller_reference_site_id": controller_site_id,
                "controller_reference_site_position_world": controller_site_position,
                "controller_reference_site_rotation_world": controller_site_rotation,
                "robot_eef_site_id": robot_eef_site_id,
                "robot_eef_site_name": robot_eef_site_name,
                "robot_eef_site_position_world": robot_eef_site_position,
                "robot_eef_site_rotation_world": robot_eef_site_rotation,
                "robot0_eef_quat_site_vs_robot_eef_site_matrix_error_rad": _orientation_error(
                    robot_eef_site_rotation, site_rotation_from_observation
                ),
                "robot_eef_site_vs_osc_reference_rotation_difference_rad": _orientation_error(
                    robot_eef_site_rotation, controller_site_rotation
                ),
                "robot_eef_site_vs_osc_reference_position_difference_m": float(np.linalg.norm(
                    robot_eef_site_position - controller_site_position
                )),
                "robot0_eef_pos_vs_robot_eef_site_position_error_m": float(np.linalg.norm(
                    np.asarray(reset_eef_position) - robot_eef_site_position
                )),
                "robot0_eef_quat_site_vs_osc_reference_matrix_error_rad": _orientation_error(
                    controller_site_rotation, site_rotation_from_observation
                ),
                "adapter_grip_site_vs_osc_reference_matrix_error_rad": _orientation_error(
                    controller_site_rotation, site_rotation_direct
                ),
                "robot0_eef_pos_vs_osc_reference_position_error_m": float(np.linalg.norm(
                    np.asarray(reset_eef_position) - controller_site_position
                )),
                "eef_body_quat_vs_hand_body_matrix_error_rad": _orientation_error(
                    hand_rotation, body_rotation_from_observation
                ),
                "eef_body_vs_grip_site_orientation_difference_rad": _orientation_error(
                    hand_rotation, site_rotation_direct
                ),
                "cube_collision_geoms": cube_geom_records,
                "table_collision_geoms": table_geom_records,
                "left_pad_relative_to_grip_rotation": geometry[
                    "grip_to_left_pad_rotation"
                ],
                "right_pad_relative_to_grip_rotation": geometry[
                    "grip_to_right_pad_rotation"
                ],
                "pad_frame_relative_to_grip_rotation": geometry[
                    "grip_to_fingerpad_frame_rotation"
                ],
            },
            "osc": {
                "controller_reference_site": str(final_controller.ref_name),
                "input_reference_frame": str(final_controller.input_ref_frame),
                "orientation_kp": np.asarray(final_controller.kp[3:6], dtype=float),
                "orientation_kd": np.asarray(final_controller.kd[3:6], dtype=float),
                "orientation_output_max_rad_per_normalized_input": output_scale,
                "orientation_output_min_rad_per_normalized_input": output_min,
                "orientation_input_min": input_min,
                "orientation_input_max": input_max,
                "max_normalized_orientation_command_abs": max_normalized_input,
                "orientation_commands_clipped_by_input_bounds": clipped_command_count,
                "requested_initial_alignment_angle_rad": initial_alignment_norm,
                "final_remaining_pad_alignment_error_rad": float(np.linalg.norm(
                    gripper_fingerpad_alignment_delta(env, final_position)
                )),
                "final_osc_goal_tracking_error_rad": _orientation_error(
                    final_goal_rotation, final_site_rotation
                ),
                "actual_grip_site_rotation_change_rad": _orientation_error(
                    initial_site_rotation, final_site_rotation
                ),
                "alignment_steps_executed": len(tracking_rows),
                "step_trace": tracking_rows,
            },
        })
    finally:
        env.close()


def run_audit(seeds: tuple[int, ...]) -> dict[str, Any]:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be a non-empty tuple of unique integers")
    rows = [_run_one(int(seed)) for seed in seeds]
    return {
        "schema_version": 1,
        "audit": "UR5e Robotiq85 reset geometry and OSC tracking",
        "seeds": list(seeds),
        "robot": "UR5e",
        "gripper": "Robotiq85",
        "simulation_only": True,
        "actuation_authorized": False,
        "trials": rows,
        "interpretation": [
            "robot0_eef_quat_site is the OSC-controlled grip-site orientation; robot0_eef_quat is the EEF body orientation in robosuite 1.5.x.",
            "All pad, grip-site, and hand-body rotation matrices are simulator world-frame matrices.",
            "The alignment loop records both command scaling/saturation and achieved OSC site tracking.",
            "No physical robot was connected and no physical actuation was authorized.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 23, 37])
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/ur5e_grasp_alignment_audit.json"),
    )
    args = parser.parse_args()
    result = run_audit(tuple(args.seeds))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "COMPLETED",
        "output": str(args.output),
        "seeds": result["seeds"],
        "alignment_errors_rad": [
            row["osc"]["final_remaining_pad_alignment_error_rad"]
            for row in result["trials"]
        ],
        "osc_goal_tracking_errors_rad": [
            row["osc"]["final_osc_goal_tracking_error_rad"]
            for row in result["trials"]
        ],
        "simulation_only": True,
        "actuation_authorized": False,
    }, indent=2))


if __name__ == "__main__":
    main()
