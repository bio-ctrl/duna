"""Panda-only, simulation-only gentle-touch Lift feasibility experiment.

Matched Baseline and Duna trials use a 0.15 kg cube, candidate sliding
friction coefficients, and a symmetric per-finger actuator-model cap. The
intervention is applied while the cube remains table-supported, before lift.
Duna probes contact, rejects insufficient pre-lift margin, and can execute a
bounded simulated set-down if grip margin degrades during ascent.

Contact-wrench and friction calculations are simulator proxies, not calibrated
physical sensor measurements or hardware safety limits. No physical robot
is connected; actuation_authorized is always False.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

import numpy as np

from fure.adapters.robosuite import (
    gripper_fingerpad_center_offset,
    gripper_fingerpad_alignment_delta,
    gripper_fingerpad_frame_diagnostics,
    gripper_grasp_site_offset,
    gripper_top_down_alignment_plan,
)
from fure.memory import MemoryStatus, PhysicalMemoryStore
from fure.benchmarks.manipulation_showdown import (
    relative_slip_distance,
    summarize_trials,
    validate_matched_initial_conditions,
    eef_target_for_gripper_pad_center,
    gripper_friction_proxy,
    utilization_adjusted_lift_fraction,
    contact_ratio_change_is_spike,
    slew_limit_normalized_action,
    coulomb_grip_margin_ratio,
    upward_acceleration_boundary_m_s2,
)
from fure.recovery.loop import (
    ProbeMeasurement,
    RecoveryEvent,
    RecoveryState,
    SimulationRecoveryLoop,
)

ROBOTS = ("Panda",)
METHODS = ("Baseline", "Duna")
DEFAULT_SEEDS = (11, 23, 37)
CALIBRATION_SEEDS = (401, 409, 419)
CANDIDATE_FRICTIONS = (0.12, 0.11, 0.10)
MASS_MULTIPLIER = 3.0
NOMINAL_CUBE_MASS_KG = 0.05
EXPECTED_PERTURBED_MASS_KG = 0.15
PERTURBATION_CHECKPOINT_M = 0.0
PERTURBATION_CHECKPOINT_TOLERANCE_M = 0.005
PROBE_EFFORT_FRACTION = 0.05
PROBE_DURATION_S = 0.10
PROBE_STEP_M = 0.0
FRICTION_AFTER = 0.12
GRIPPER_FORCE_CAP_N = 14.0
MIN_STATIC_GRIP_MARGIN_RATIO = 1.5
MIN_DYNAMIC_GRIP_MARGIN_RATIO = 1.5
SETDOWN_ACTION_FRACTION = 0.05
SETDOWN_MAX_STEPS = 100
GRAVITY_M_S2 = 9.81
BASELINE_VERTICAL_OUTPUT_STEP_M = 0.15
FRICTION_TUNING_MAX_ACCEL_SHORTFALL_M_S2 = 1.0
SLIP_TRIGGER_M = 0.001
PROBE_SLIP_ENVELOPE_M = 0.003
RECOVERY_ABORT_SLIP_M = 0.003
CONTACT_RATIO_CHANGE_TRIGGER = 0.10
GRIP_STABILIZATION_DURATION_S = 0.20
LIFT_ACTION_SLEW_PER_STEP = 0.04
BASELINE_LIFT_ACTION_FRACTION = 1.0
MIN_DUNA_LIFT_ACTION_FRACTION = 0.25
GRIPPER_OPEN_COMMAND = -1.0
GRIPPER_CLOSE_COMMAND = 1.0
LIFT_HEIGHT_M = 0.16


def _contact_force_peaks(env: Any, cube_body_id: int) -> tuple[float, float]:
    """Return peak force across all contacts and contacts involving the cube."""
    import mujoco

    all_peak = 0.0
    cube_peak = 0.0
    wrench = np.zeros(6, dtype=float)
    # robosuite wraps the native DeepMind bindings; unwrap only at the
    # direct MuJoCo function boundary.
    model = env.sim.model._model
    data = env.sim.data._data
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom1_body = int(model.geom_bodyid[int(contact.geom1)])
        geom2_body = int(model.geom_bodyid[int(contact.geom2)])
        wrench.fill(0.0)
        mujoco.mj_contactForce(model, data, contact_index, wrench)
        magnitude = float(np.linalg.norm(wrench[:3]))
        all_peak = max(all_peak, magnitude)
        if geom1_body == cube_body_id or geom2_body == cube_body_id:
            cube_peak = max(cube_peak, magnitude)
    return all_peak, cube_peak


def _cube_contact_pairs(env: Any, cube_body_id: int) -> list[dict[str, str]]:
    """Return named MuJoCo contacts involving the manipulated cube body."""
    model = env.sim.model._model
    data = env.sim.data._data
    pairs: list[dict[str, str]] = []
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom1 = int(contact.geom1)
        geom2 = int(contact.geom2)
        body1 = int(model.geom_bodyid[geom1])
        body2 = int(model.geom_bodyid[geom2])
        if body1 == cube_body_id or body2 == cube_body_id:
            pairs.append({
                "geom1": str(model.geom(geom1).name),
                "geom2": str(model.geom(geom2).name),
            })
    return pairs




def _set_cube_surface_friction(
    env: Any,
    sliding_friction: float,
) -> tuple[float, list[int]]:
    """Set cube sliding friction and make that surface govern pair friction.

    MuJoCo's default equal-priority friction mixing selects the maximum
    coefficient. Raising cube geom priority makes the cube's coefficient win
    over higher-friction finger pads and table geoms without changing global
    friction-mixing rules for unrelated contacts.
    """
    model = env.sim.model._model
    cube_geom_names = set(str(name) for name in env.cube.contact_geoms)
    geom_ids = [
        index for index in range(int(model.ngeom))
        if str(model.geom(index).name) in cube_geom_names
    ]
    if not geom_ids:
        geom_ids = [
            index for index in range(int(model.ngeom))
            if "cube" in str(model.geom(index).name).lower()
        ]
    if not geom_ids:
        raise RuntimeError("could not resolve cube contact geometry for friction intervention")
    original = np.asarray(model.geom_friction[geom_ids, 0], dtype=float).copy()
    original_priorities = np.asarray(model.geom_priority[geom_ids], dtype=int).copy()
    model.geom_friction[geom_ids, 0] = float(sliding_friction)
    model.geom_priority[geom_ids] = int(np.max(model.geom_priority) + 1)
    env.sim.forward()
    return float(np.mean(original)), original_priorities.tolist()


def _cube_table_support_state(
    env: Any,
    cube_body_id: int,
    cube_position: np.ndarray,
) -> dict[str, Any]:
    """Verify table support using live contact and cube-bottom/table-height checks."""
    model = env.sim.model._model
    cube_geom_names = set(str(name) for name in env.cube.contact_geoms)
    cube_geom_ids = [
        index for index in range(int(model.ngeom))
        if str(model.geom(index).name) in cube_geom_names
    ]
    if not cube_geom_ids:
        cube_geom_ids = [
            index for index in range(int(model.ngeom))
            if int(model.geom_bodyid[index]) == int(cube_body_id)
        ]
    if not cube_geom_ids or not hasattr(env, "table_offset"):
        return {"verified": False, "table_contact": False, "reason": "support metadata unavailable"}
    half_height = max(float(model.geom_size[index, 2]) for index in cube_geom_ids)
    table_top_z = float(env.table_offset[2])
    cube_bottom_z = float(np.asarray(cube_position, dtype=float)[2] - half_height)
    pairs = _cube_contact_pairs(env, cube_body_id)
    table_contact = any(
        "table" in pair["geom1"].lower() or "table" in pair["geom2"].lower()
        for pair in pairs
    )
    near_surface = abs(cube_bottom_z - table_top_z) <= 0.006
    return {
        "verified": bool(table_contact and near_surface),
        "table_contact": bool(table_contact),
        "cube_bottom_z_m": cube_bottom_z,
        "table_top_z_m": table_top_z,
        "cube_half_height_m": half_height,
        "contact_pairs": pairs,
        "reason": None if table_contact and near_surface else "table contact or height check failed",
    }


def _cube_contact_friction_records(
    env: Any,
    cube_body_id: int,
) -> list[dict[str, Any]]:
    """Read the effective MuJoCo sliding-friction coefficient for cube contacts."""
    model = env.sim.model._model
    data = env.sim.data._data
    records: list[dict[str, Any]] = []
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom1 = int(contact.geom1)
        geom2 = int(contact.geom2)
        body1 = int(model.geom_bodyid[geom1])
        body2 = int(model.geom_bodyid[geom2])
        if body1 != cube_body_id and body2 != cube_body_id:
            continue
        records.append({
            "geom1": str(model.geom(geom1).name),
            "geom2": str(model.geom(geom2).name),
            "effective_sliding_friction": float(contact.friction[0]),
        })
    return records


def _set_panda_gripper_force_cap(
    env: Any,
    force_cap_n: float,
) -> tuple[list[str], list[list[float]]]:
    """Cap both Panda finger actuator forces in the MuJoCo model.

    This modifies the simulator model only. The actuator limit is not a
    calibrated fingertip-force reading or a physical hardware safety limit.
    """
    cap = float(force_cap_n)
    if not np.isfinite(cap) or cap <= 0:
        raise ValueError("Panda gripper force cap must be finite and positive")

    model = env.sim.model._model
    actuator_ids: list[int] = []
    actuator_names: list[str] = []
    for index in range(int(model.nu)):
        name = str(model.actuator(index).name)
        normalized = name.lower()
        if "gripper" in normalized and (
            "finger_joint1" in normalized or "finger_joint2" in normalized
        ):
            actuator_ids.append(index)
            actuator_names.append(name)

    if len(actuator_ids) != 2:
        raise RuntimeError(
            "expected exactly two Panda gripper finger actuators, "
            f"found {len(actuator_ids)}: {actuator_names}"
        )

    force_limited = np.asarray(model.actuator_forcelimited, dtype=bool)[actuator_ids]
    if not bool(np.all(force_limited)):
        raise RuntimeError(
            "both Panda finger actuators must already be force-limited in the model"
        )

    original_ranges = np.asarray(model.actuator_forcerange, dtype=float)[actuator_ids].copy()
    model.actuator_forcerange[actuator_ids, 0] = -cap
    model.actuator_forcerange[actuator_ids, 1] = cap
    env.sim.forward()
    return actuator_names, original_ranges.tolist()


def _set_baseline_high_jerk_vertical_scale(env: Any) -> tuple[list[float], list[float]]:
    """Apply an aggressive vertical OSC command scale to Baseline only."""
    controller = env.robots[0].composite_controller.part_controllers["right"]
    output_max = np.asarray(controller.output_max, dtype=float).copy()
    output_min = np.asarray(controller.output_min, dtype=float).copy()
    if output_max.shape[0] < 3 or output_min.shape[0] < 3:
        raise RuntimeError("Panda OSC controller does not expose 3D position output limits")
    original = float(output_max[2])
    output_max[2] = BASELINE_VERTICAL_OUTPUT_STEP_M
    output_min[2] = -BASELINE_VERTICAL_OUTPUT_STEP_M
    controller.output_max = output_max
    controller.output_min = output_min
    return [original], [float(output_max[2])]


def _gripper_cube_friction_proxy(env: Any, cube_body_id: int) -> float | None:
    """Estimate tangential/normal load ratio from finger-pad/cube contacts."""
    import mujoco

    model = env.sim.model._model
    data = env.sim.data._data
    normal_total = 0.0
    tangential_total = 0.0
    wrench = np.zeros(6, dtype=float)
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom1 = int(contact.geom1)
        geom2 = int(contact.geom2)
        body1 = int(model.geom_bodyid[geom1])
        body2 = int(model.geom_bodyid[geom2])
        if body1 != cube_body_id and body2 != cube_body_id:
            continue
        other_geom_id = geom2 if body1 == cube_body_id else geom1
        other_name = str(model.geom(other_geom_id).name).lower()
        if "finger" not in other_name or "pad" not in other_name:
            continue
        wrench.fill(0.0)
        mujoco.mj_contactForce(model, data, contact_index, wrench)
        normal_total += abs(float(wrench[0]))
        tangential_total += float(np.linalg.norm(wrench[1:3]))
    if normal_total <= 1e-6:
        return None
    return gripper_friction_proxy(normal_total, tangential_total)


def _panda_gripper_contact_diagnostics(
    env: Any,
    cube_body_id: int,
    actuator_names: list[str],
) -> dict[str, Any]:
    """Capture per-pad MuJoCo contacts and Panda gripper actuator telemetry."""
    import mujoco

    model = env.sim.model._model
    data = env.sim.data._data
    pad_counts = {"finger1": 0, "finger2": 0}
    pad_normal_forces = {"finger1": 0.0, "finger2": 0.0}
    pad_tangential_forces = {"finger1": 0.0, "finger2": 0.0}
    total_normal = 0.0
    total_tangential = 0.0
    wrench = np.zeros(6, dtype=float)
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom1 = int(contact.geom1)
        geom2 = int(contact.geom2)
        body1 = int(model.geom_bodyid[geom1])
        body2 = int(model.geom_bodyid[geom2])
        if body1 != cube_body_id and body2 != cube_body_id:
            continue
        other_geom_id = geom2 if body1 == cube_body_id else geom1
        name = str(model.geom(other_geom_id).name).lower()
        finger = (
            "finger1" if "finger1_pad" in name
            else "finger2" if "finger2_pad" in name
            else None
        )
        if finger is None:
            continue
        pad_counts[finger] += 1
        wrench.fill(0.0)
        mujoco.mj_contactForce(model, data, contact_index, wrench)
        normal = abs(float(wrench[0]))
        tangential = float(np.linalg.norm(wrench[1:3]))
        pad_normal_forces[finger] += normal
        pad_tangential_forces[finger] += tangential
        total_normal += normal
        total_tangential += tangential

    wanted_names = set(actuator_names)
    actuator_force = np.asarray(data.actuator_force, dtype=float)
    actuator_ctrl = np.asarray(data.ctrl, dtype=float)
    actuator_records: dict[str, dict[str, float]] = {}
    for index in range(int(model.nu)):
        name = str(model.actuator(index).name)
        if name in wanted_names:
            actuator_records[name] = {
                "actuator_force": float(actuator_force[index]),
                "actuator_control": float(actuator_ctrl[index]),
            }
    return {
        "fingerpad_contact_count_by_finger": pad_counts,
        "fingerpad_normal_force_by_finger": pad_normal_forces,
        "fingerpad_tangential_force_by_finger": pad_tangential_forces,
        "both_fingerpads_contacting_cube": bool(
            pad_counts["finger1"] > 0 and pad_counts["finger2"] > 0
        ),
        "total_fingerpad_normal_force": float(total_normal),
        "total_fingerpad_tangential_force": float(total_tangential),
        "gripper_actuator_telemetry": actuator_records,
    }


def _position_action(
    env: Any,
    observation: dict[str, Any],
    target_position: np.ndarray,
    *,
    gripper_command: float,
    max_action_fraction: float,
    orientation_action: np.ndarray | None = None,
) -> np.ndarray:
    """Build a bounded OSC_POSE delta action plus the default gripper command."""
    action = np.zeros(int(env.action_dim), dtype=float)
    if action.size != 7:
        raise RuntimeError(
            f"expected a 7D OSC_POSE + gripper action for {env.action_dim=}; "
            "inspect the installed robosuite controller configuration"
        )
    eef = np.asarray(observation["robot0_eef_pos"], dtype=float)
    _, live_pad_offset = gripper_fingerpad_center_offset(env, eef)
    eef_target = eef_target_for_gripper_pad_center(target_position, live_pad_offset)
    delta = eef_target - eef
    # robosuite's default fixed OSC_POSE maps normalized position inputs to
    # approximately +/- 0.05 m per policy step.
    action[:3] = np.clip(delta / 0.05, -max_action_fraction, max_action_fraction)
    action[3:6] = (
        np.zeros(3, dtype=float)
        if orientation_action is None
        else np.clip(np.asarray(orientation_action, dtype=float), -1.0, 1.0)
    )
    action[6] = float(gripper_command)
    low, high = env.action_spec
    return np.clip(action, low, high)


def _make_env(
    robot: str,
    seed: int,
    *,
    has_offscreen_renderer: bool = False,
    render_camera: str = "agentview",
    render_width: int = 960,
    render_height: int = 540,
) -> Any:
    import robosuite

    controller_config = robosuite.load_composite_controller_config(controller="BASIC")
    # The action builder below computes Cartesian deltas in world coordinates.
    # Make that frame explicit instead of relying on the robot-specific default.
    controller_config["body_parts"]["right"]["input_ref_frame"] = "world"
    return robosuite.make(
        env_name="Lift",
        robots=robot,
        controller_configs=controller_config,
        has_renderer=False,
        has_offscreen_renderer=has_offscreen_renderer,
        use_camera_obs=False,
        use_object_obs=True,
        reward_shaping=True,
        control_freq=20,
        horizon=500,
        seed=int(seed),
        hard_reset=True,
        render_camera=render_camera,
        camera_names=render_camera,
        camera_widths=render_width,
        camera_heights=render_height,
        render_gpu_device_id=-1,
    )


def run_trial(
    robot: str,
    method: str,
    seed: int,
    *,
    gripper_force_cap_n: float = GRIPPER_FORCE_CAP_N,
    cube_sliding_friction: float = FRICTION_AFTER,
    frame_callback: Callable[[np.ndarray, dict[str, Any]], None] | None = None,
    render_camera: str = "agentview",
    render_width: int = 960,
    render_height: int = 540,
) -> dict[str, Any]:
    """Run one seeded trial, optionally streaming offscreen RGB frames + telemetry.

    The callback is simulation-only and receives each rendered RGB frame plus
    the contemporaneous telemetry snapshot. No physical actuation is possible.
    UR5e requests use a separate Robotiq85 grasp-qualification path; the Panda
    force-cap and controller behavior below remain Panda-specific.
    """
    if robot == "UR5e":
        return run_ur5e_grasp_trial(method, seed)
    import robosuite

    env = _make_env(
        robot,
        seed,
        has_offscreen_renderer=frame_callback is not None,
        render_camera=render_camera,
        render_width=render_width,
        render_height=render_height,
    )
    observation: dict[str, Any] | None = None
    total_steps = 0
    peak_contact_force = 0.0
    peak_cube_contact_force = 0.0
    post_perturbation_eef_z_history: list[float] = []
    post_perturbation_cube_z_history: list[float] = []
    current_upward_eef_acceleration_m_s2 = 0.0
    current_upward_cube_acceleration_m_s2 = 0.0
    peak_upward_eef_acceleration_m_s2 = 0.0
    peak_upward_cube_acceleration_m_s2 = 0.0
    peak_friction_support_bound_n = 0.0
    minimum_grip_margin_ratio_observed: float | None = None
    probe_grip_margin_ratio: float | None = None
    prelift_rejected_table_supported = False
    table_support_verified = False
    setdown_requested = False
    setdown_success = False
    safety_reflex_state = "NOT_TRIGGERED"
    baseline_vertical_output_step_before_m: list[float] | None = None
    baseline_vertical_output_step_after_m: list[float] | None = None
    max_slip = 0.0
    max_slip_after_perturbation = 0.0
    probe_max_slip_m = 0.0
    post_perturbation_relative: np.ndarray | None = None
    post_perturbation_timeline: list[dict[str, Any]] = []
    contact_ratio_spike_detected = False
    stabilization_success: bool | None = None
    stabilization_steps = 0
    lift_aborted_reason: str | None = None
    eef_position_after_close: list[float] | None = None
    gripper_site_name: str | None = None
    gripper_site_offset_at_reset: list[float] | None = None
    fingerpad_geom_names: list[str] | None = None
    fingerpad_center_offset_at_reset: list[float] | None = None
    pad_alignment_delta_initial_rad: list[float] | None = None
    pad_alignment_error_after_rad: float | None = None
    pad_alignment_steps = 0
    eef_quaternion_after_close: list[float] | None = None
    eef_grasp_target_error: float | None = None
    cube_contact_pairs_after_close: list[dict[str, str]] = []
    recovery_steps = 0
    recovery_latency_s = 0.0
    recovery_probe_calls = 0
    recovery_state = "NOT_RUN"
    recovery_reason: str | None = None
    memory_status_after = "NOT_USED"
    cube_mass_model_default_kg: float | None = None
    cube_mass_normalization_scale: float | None = None
    cube_mass_normalized_kg: float | None = None
    mass_before: float | None = None
    mass_after: float | None = None
    friction_before: float | None = None
    friction_after: float | None = None
    cube_geom_priority_before: list[int] = []
    cube_effective_contact_friction_at_event: list[dict[str, Any]] = []
    friction_perturbation_applied = False
    gripper_force_cap_applied = False
    gripper_force_cap_applied_before_grasp = False
    gripper_force_cap_actuator_names: list[str] = []
    gripper_force_cap_original_ranges: list[list[float]] = []
    perturbation_checkpoint_reached = False
    perturbation_checkpoint_height_m: float | None = None
    friction_proxy_before: float | None = None
    friction_proxy_at_event: float | None = None
    friction_utilization_at_event: float | None = None
    friction_estimate_after: float | None = None
    memory_status_during_probe: str | None = None
    probe_safety_envelope_clear: bool | None = None
    perturbation_applied = False
    grasp_acquired = False
    lift_completed = False
    failure_reason: str | None = None
    capture_stage = "APPROACH & GRASP"
    video_grasp_relative: np.ndarray | None = None
    video_memory: PhysicalMemoryStore | None = None
    video_memory_object_id: str | None = None

    def emit_video_frame() -> None:
        """Capture one offscreen RGB frame with telemetry from this sim state."""
        if frame_callback is None or observation is None:
            return
        wrench_ratio = _gripper_cube_friction_proxy(
            env, int(env.cube_body_id)
        )
        slip_mm: float | None = None
        slip_reference = (
            post_perturbation_relative
            if post_perturbation_relative is not None
            else video_grasp_relative
        )
        if slip_reference is not None:
            current_relative = (
                np.asarray(observation["cube_pos"], dtype=float)
                - np.asarray(observation["robot0_eef_pos"], dtype=float)
            )
            slip_mm = float(
                np.linalg.norm(current_relative - slip_reference) * 1000.0
            )
        if video_memory is not None and video_memory_object_id is not None:
            record = video_memory.latest(
                video_memory_object_id, "contact_friction_utilization"
            )
            captured_memory_status = (
                record.status.value if record is not None else "MISSING"
            )
        else:
            captured_memory_status = (
                "NOT SEEDED" if method == "Duna" and perturbation_applied
                else "NOT USED"
            )
        telemetry = {
            "step": int(total_steps),
            "sim_time_s": float(total_steps / 20.0),
            "stage": capture_stage,
            "memory_status": captured_memory_status,
            "slip_mm": slip_mm,
            "contact_wrench_ratio": (
                float(wrench_ratio)
                if wrench_ratio is not None and np.isfinite(wrench_ratio)
                else None
            ),
            "contact_wrench_utilization": (
                float(1.0 / max(float(wrench_ratio), 1e-6))
                if wrench_ratio is not None and np.isfinite(wrench_ratio)
                and float(wrench_ratio) > 0
                else None
            ),
            "safety_authorized": False,
            "safety_reflex_state": safety_reflex_state,
            "table_support_verified": bool(table_support_verified),
            "setdown_success": bool(setdown_success),
            "simulation_only": True,
        }
        rgb = env.sim.render(
            width=int(render_width),
            height=int(render_height),
            camera_name=render_camera,
            depth=False,
        )
        frame = np.asarray(rgb, dtype=np.uint8)
        if frame.shape != (int(render_height), int(render_width), 3):
            raise RuntimeError(
                "offscreen renderer returned an unexpected RGB frame shape: "
                f"{frame.shape}"
            )
        frame_callback(frame, telemetry)

    def step(action: np.ndarray) -> None:
        nonlocal observation, total_steps, peak_contact_force, peak_cube_contact_force
        nonlocal current_upward_eef_acceleration_m_s2, current_upward_cube_acceleration_m_s2
        nonlocal peak_upward_eef_acceleration_m_s2, peak_upward_cube_acceleration_m_s2
        result = env.step(action)
        observation = result[0]
        total_steps += 1
        if perturbation_applied:
            eef_z = float(np.asarray(observation["robot0_eef_pos"], dtype=float)[2])
            cube_z = float(np.asarray(observation["cube_pos"], dtype=float)[2])
            post_perturbation_eef_z_history.append(eef_z)
            post_perturbation_cube_z_history.append(cube_z)
            if len(post_perturbation_eef_z_history) >= 3:
                dt = 1.0 / 20.0
                current_upward_eef_acceleration_m_s2 = (
                    post_perturbation_eef_z_history[-1]
                    - 2.0 * post_perturbation_eef_z_history[-2]
                    + post_perturbation_eef_z_history[-3]
                ) / (dt * dt)
                current_upward_cube_acceleration_m_s2 = (
                    post_perturbation_cube_z_history[-1]
                    - 2.0 * post_perturbation_cube_z_history[-2]
                    + post_perturbation_cube_z_history[-3]
                ) / (dt * dt)
                peak_upward_eef_acceleration_m_s2 = max(
                    peak_upward_eef_acceleration_m_s2,
                    current_upward_eef_acceleration_m_s2, 0.0,
                )
                peak_upward_cube_acceleration_m_s2 = max(
                    peak_upward_cube_acceleration_m_s2,
                    current_upward_cube_acceleration_m_s2, 0.0,
                )
        all_peak, cube_peak = _contact_force_peaks(env, int(env.cube_body_id))
        peak_contact_force = max(peak_contact_force, all_peak)
        peak_cube_contact_force = max(peak_cube_contact_force, cube_peak)
        emit_video_frame()

    try:
        observation = env.reset()

        # robosuite Lift's stock cube mass is seed-dependent. Normalize mass
        # and inertia identically in both matched controllers before grasping,
        # preserving cube geometry and inertial ratios for the 3x challenge.
        cube_body_id = int(env.cube_body_id)
        cube_mass_model_default_kg = float(
            env.sim.model.body_mass[cube_body_id]
        )
        cube_inertia_model_default = np.asarray(
            env.sim.model.body_inertia[cube_body_id], dtype=float
        ).copy()
        if (
            not np.isfinite(cube_mass_model_default_kg)
            or cube_mass_model_default_kg <= 0
            or not np.all(np.isfinite(cube_inertia_model_default))
        ):
            raise RuntimeError(
                "cube model mass/inertia was invalid; nominal normalization refused"
            )
        cube_mass_normalization_scale = (
            NOMINAL_CUBE_MASS_KG / cube_mass_model_default_kg
        )
        env.sim.model.body_mass[cube_body_id] = NOMINAL_CUBE_MASS_KG
        env.sim.model.body_inertia[cube_body_id] = (
            cube_inertia_model_default * cube_mass_normalization_scale
        )
        env.sim.forward()
        cube_mass_normalized_kg = float(
            env.sim.model.body_mass[cube_body_id]
        )
        emit_video_frame()

        # Apply the selected matched actuator budget before approach and grasp,
        # rather than introducing a sudden force-range reduction at the
        # perturbation checkpoint. Both controllers use the same candidate cap.
        (
            gripper_force_cap_actuator_names,
            gripper_force_cap_original_ranges,
        ) = _set_panda_gripper_force_cap(env, gripper_force_cap_n)
        gripper_force_cap_applied = True
        gripper_force_cap_applied_before_grasp = True

        initial_cube = np.asarray(observation["cube_pos"], dtype=float).copy()
        initial_eef = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
        gripper_site_name, initial_gripper_offset = gripper_grasp_site_offset(
            env, initial_eef
        )
        gripper_site_offset_at_reset = initial_gripper_offset.copy().tolist()
        pad_names, initial_pad_offset = gripper_fingerpad_center_offset(env, initial_eef)
        fingerpad_geom_names = list(pad_names)
        fingerpad_center_offset_at_reset = initial_pad_offset.copy().tolist()

        # The UR5e/Robotiq85 mount has a robot-specific pad axis. Reorient the
        # simulated gripper from its measured collision geometry before either
        # controller approaches the cube. Both methods receive this identical
        # geometry-only alignment; it is not learned from the evaluation result.
        if robot == "UR5e":
            alignment_start = gripper_fingerpad_alignment_delta(env, initial_eef)
            pad_alignment_delta_initial_rad = alignment_start.copy().tolist()
            if float(np.linalg.norm(alignment_start)) > 1e-4:
                held_pad_center = initial_eef + initial_pad_offset
                for _ in range(40):
                    eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                    remaining = gripper_fingerpad_alignment_delta(env, eef_now)
                    remaining_norm = float(np.linalg.norm(remaining))
                    if remaining_norm <= 0.04:
                        break
                    piece = remaining * min(1.0, 0.08 / remaining_norm)
                    orientation_command = piece / 0.5
                    step(_position_action(
                        env,
                        observation,
                        held_pad_center,
                        gripper_command=GRIPPER_OPEN_COMMAND,
                        max_action_fraction=0.20,
                        orientation_action=orientation_command,
                    ))
                    pad_alignment_steps += 1
            eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
            final_alignment = gripper_fingerpad_alignment_delta(env, eef_now)
            pad_alignment_error_after_rad = float(np.linalg.norm(final_alignment))

        # Grasp, probe, and lift targets use the live midpoint of the actual
        # finger-pad collision geoms, not only the gripper actuation reference.
        # The adapter converts those targets into the arm EEF frame each step.
        # A closed-loop Cartesian approach and descend, with the gripper open.
        approach = initial_cube + np.array([0.0, 0.0, 0.14])
        grasp_target = initial_cube + np.array([0.0, 0.0, 0.015])
        for target, tolerance, limit in ((approach, 0.012, 100), (grasp_target, 0.008, 100)):
            for _ in range(limit):
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                if float(np.linalg.norm(target - eef_now)) <= tolerance:
                    break
                step(_position_action(
                    env, observation, target, gripper_command=GRIPPER_OPEN_COMMAND, max_action_fraction=1.0
                ))
        # Close and maintain the gripper while the end-effector tracks the
        # grasp point. A task-specific grasp predicate, not reward, gates the
        # perturbation and subsequent lift.
        for _ in range(30):
            step(_position_action(
                env, observation, grasp_target, gripper_command=GRIPPER_CLOSE_COMMAND, max_action_fraction=0.5
            ))
        eef_position_after_close = np.asarray(
            observation["robot0_eef_pos"], dtype=float
        ).copy().tolist()
        eef_quaternion_after_close = np.asarray(
            observation["robot0_eef_quat"], dtype=float
        ).copy().tolist()
        eef_grasp_target_error = float(np.linalg.norm(
            np.asarray(observation["robot0_eef_pos"], dtype=float) - grasp_target
        ))
        cube_contact_pairs_after_close = _cube_contact_pairs(env, int(env.cube_body_id))
        grasp_acquired = bool(
            env._check_grasp(gripper=env.robots[0].gripper, object_geoms=env.cube)
        )
        if not grasp_acquired:
            failure_reason = "grasp predicate was false after approach, descend, and close"

        grasp_relative = (
            np.asarray(observation["cube_pos"], dtype=float)
            - np.asarray(observation["robot0_eef_pos"], dtype=float)
        ).copy()
        video_grasp_relative = grasp_relative.copy()

        if grasp_acquired:
            # Capture the pre-intervention contact-utilization estimate and
            # nominal payload. The challenge is applied at a zero-height
            # checkpoint while the cube remains table-supported; no lift is
            # commanded before the mass/friction change.
            lift_action_fraction = BASELINE_LIFT_ACTION_FRACTION
            body_id = int(env.cube_body_id)
            friction_proxy_before = _gripper_cube_friction_proxy(env, body_id)
            mass_before = float(env.sim.model.body_mass[body_id])
            inertia_before = np.asarray(env.sim.model.body_inertia[body_id], dtype=float).copy()
            mass_after = mass_before * MASS_MULTIPLIER
            mass_target_matches = bool(np.isclose(
                mass_after,
                EXPECTED_PERTURBED_MASS_KG,
                rtol=0.0,
                atol=1e-6,
            ))

            def update_slip() -> float:
                nonlocal max_slip, max_slip_after_perturbation
                object_now = np.asarray(observation["cube_pos"], dtype=float)
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                slip_from_grasp = relative_slip_distance(
                    grasp_relative, object_now, eef_now
                )
                max_slip = max(max_slip, slip_from_grasp)
                slip_since_intervention = 0.0
                if perturbation_applied and post_perturbation_relative is not None:
                    slip_since_intervention = relative_slip_distance(
                        post_perturbation_relative, object_now, eef_now
                    )
                    max_slip_after_perturbation = max(
                        max_slip_after_perturbation, slip_since_intervention
                    )
                return float(slip_since_intervention)


            def record_recovery_step(stage: str, action: np.ndarray) -> dict[str, Any]:
                nonlocal peak_friction_support_bound_n, minimum_grip_margin_ratio_observed
                slip_now = update_slip()
                diagnostics = _panda_gripper_contact_diagnostics(
                    env, int(env.cube_body_id), gripper_force_cap_actuator_names,
                )
                friction_records = _cube_contact_friction_records(env, int(env.cube_body_id))
                pad_friction = [
                    float(item["effective_sliding_friction"])
                    for item in friction_records
                    if "finger" in (item["geom1"] + item["geom2"]).lower()
                    and "pad" in (item["geom1"] + item["geom2"]).lower()
                ]
                effective_pad_friction = min(pad_friction) if pad_friction else None
                pad_normal_force = float(diagnostics["total_fingerpad_normal_force"])
                friction_support_bound = (
                    effective_pad_friction * pad_normal_force
                    if effective_pad_friction is not None else None
                )
                trial_mass = float(mass_after or EXPECTED_PERTURBED_MASS_KG)
                gravity_load = trial_mass * GRAVITY_M_S2
                static_margin_ratio = (
                    coulomb_grip_margin_ratio(
                        trial_mass, effective_pad_friction, pad_normal_force
                    )
                    if effective_pad_friction is not None else None
                )
                upward_demand = trial_mass * (
                    GRAVITY_M_S2 + max(0.0, current_upward_eef_acceleration_m_s2)
                )
                dynamic_margin_ratio = (
                    friction_support_bound / upward_demand
                    if friction_support_bound is not None and upward_demand > 0 else None
                )
                acceleration_boundary = (
                    upward_acceleration_boundary_m_s2(
                        trial_mass, effective_pad_friction, pad_normal_force
                    )
                    if effective_pad_friction is not None else None
                )
                if friction_support_bound is not None:
                    peak_friction_support_bound_n = max(
                        peak_friction_support_bound_n, friction_support_bound
                    )
                if static_margin_ratio is not None and np.isfinite(static_margin_ratio):
                    minimum_grip_margin_ratio_observed = (
                        static_margin_ratio if minimum_grip_margin_ratio_observed is None
                        else min(minimum_grip_margin_ratio_observed, static_margin_ratio)
                    )
                row = {
                    "step": len(post_perturbation_timeline) + 1,
                    "elapsed_since_intervention_s": (
                        len(post_perturbation_timeline) + 1
                    ) / 20.0,
                    "stage": stage,
                    "slip_since_intervention_m": slip_now,
                    "slip_since_intervention_mm": slip_now * 1000.0,
                    "arm_action_xyz": np.asarray(action[:3], dtype=float).tolist(),
                    "gripper_command": float(action[6]),
                    "controller_vertical_output_step_m": (
                        baseline_vertical_output_step_after_m[0]
                        if baseline_vertical_output_step_after_m is not None
                        else 0.05
                    ),
                    "effective_fingerpad_sliding_friction": effective_pad_friction,
                    "friction_support_bound_n": friction_support_bound,
                    "gravity_load_n": gravity_load,
                    "upward_eef_acceleration_m_s2": current_upward_eef_acceleration_m_s2,
                    "upward_cube_acceleration_m_s2": current_upward_cube_acceleration_m_s2,
                    "upward_demand_n": upward_demand,
                    "upward_acceleration_boundary_m_s2": acceleration_boundary,
                    "static_grip_margin_ratio": static_margin_ratio,
                    "dynamic_grip_margin_ratio": dynamic_margin_ratio,
                    **diagnostics,
                }
                post_perturbation_timeline.append(row)
                return row

            _, start_pad_offset = gripper_fingerpad_center_offset(env, observation["robot0_eef_pos"])
            start_pad_center = np.asarray(observation["robot0_eef_pos"], dtype=float) + start_pad_offset
            checkpoint_target = start_pad_center + np.array([0.0, 0.0, PERTURBATION_CHECKPOINT_M])
            capture_stage = "TABLE-SUPPORTED PRE-LIFT CHECKPOINT"
            for _ in range(100):
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                current_pad_center = eef_now + live_pad_offset
                if float(np.linalg.norm(checkpoint_target - current_pad_center)) <= 0.003:
                    break
                step(_position_action(
                    env, observation, checkpoint_target,
                    gripper_command=GRIPPER_CLOSE_COMMAND,
                    max_action_fraction=BASELINE_LIFT_ACTION_FRACTION,
                ))
                update_slip()

            eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
            _, checkpoint_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
            checkpoint_pad_center = eef_now + checkpoint_pad_offset
            perturbation_checkpoint_height_m = float(checkpoint_pad_center[2] - start_pad_center[2])
            perturbation_checkpoint_reached = bool(
                abs(
                    perturbation_checkpoint_height_m - PERTURBATION_CHECKPOINT_M
                ) <= PERTURBATION_CHECKPOINT_TOLERANCE_M
            )
            if perturbation_checkpoint_reached:
                # Refresh the prior at the exact intervention pose so the
                # residual compares like-for-like contact loading.
                friction_proxy_before = _gripper_cube_friction_proxy(
                    env, body_id
                )

            if not perturbation_checkpoint_reached:
                failure_reason = (
                    "table-supported pre-lift intervention checkpoint was not reached; "
                    "the perturbation was not applied"
                )
            elif not mass_target_matches:
                failure_reason = (
                    "Panda Lift cube did not start at the mass required for "
                    "the specified 3x jump to 0.15 kg; the perturbation was not applied"
                )
            else:
                env.sim.model.body_mass[body_id] = EXPECTED_PERTURBED_MASS_KG
                env.sim.model.body_inertia[body_id] = (
                    inertia_before * (EXPECTED_PERTURBED_MASS_KG / mass_before)
                )
                env.sim.forward()

                friction_before, cube_geom_priority_before = _set_cube_surface_friction(
                    env, cube_sliding_friction
                )
                friction_after = float(cube_sliding_friction)
                friction_perturbation_applied = True
                emit_video_frame()

                # The matched actuator force cap was applied before approach
                # and has remained active throughout this trial.
                capture_stage = "PAYLOAD + FRICTION CHALLENGE"
                perturbation_applied = True
                if method == "Baseline":
                    (
                        baseline_vertical_output_step_before_m,
                        baseline_vertical_output_step_after_m,
                    ) = _set_baseline_high_jerk_vertical_scale(env)

                # Re-anchor post-change slip at the perturbation instant and
                # invoke Duna's monitor before any further upward movement.
                # Baseline proceeds blindly; Duna may probe and replan first.
                post_perturbation_relative = (
                    np.asarray(observation["cube_pos"], dtype=float)
                    - np.asarray(observation["robot0_eef_pos"], dtype=float)
                ).copy()
                update_slip()
                cube_effective_contact_friction_at_event = (
                    _cube_contact_friction_records(env, body_id)
                )
                friction_proxy_at_event = _gripper_cube_friction_proxy(
                    env, body_id
                )

            if (
                perturbation_applied
                and method == "Duna"
                and (friction_proxy_before is None or friction_proxy_at_event is None)
            ):
                recovery_state = RecoveryState.INSUFFICIENT_EVIDENCE.value
                recovery_reason = (
                    "missing pre-intervention contact-utilization evidence"
                )
                memory_status_after = MemoryStatus.STALE.value
                failure_reason = (
                    "Duna recovery failed closed: no pre-intervention finger-pad "
                    "contact-wrench ratio was available to initialize comparable memory"
                )
            elif perturbation_applied and method == "Duna":
                memory_path = Path(".duna_tmp") / f"memory_{robot}_{seed}.json"
                memory = PhysicalMemoryStore(memory_path)
                object_id = f"lift-cube-{robot}-{seed}"
                video_memory = memory
                video_memory_object_id = object_id
                # Store a normalized pre-change reference of 1.0. The
                # updated quantity is a dimensionless susceptibility index:
                # inverse of the probe-observed tangential/normal contact
                # wrench ratio. Larger values indicate a lower measured
                # contact resistance and trigger a slower simulated replan.
                memory.add_estimate(
                    object_id=object_id,
                    parameter="contact_friction_utilization",
                    value=1.0,
                    unit="dimensionless",
                    standard_deviation=0.05,
                    conditions={
                        "robot": robot,
                        "simulator": "robosuite",
                        "prior_source": "normalized pre-intervention reference",
                        "pre_intervention_tangential_normal_ratio": float(friction_proxy_before),
                        "definition": "inverse post-change tangential/normal contact-wrench ratio; higher indicates greater slip susceptibility",
                    },
                    evidence_episode_ids=[f"seed-{seed}-pre-perturbation"],
                    status=MemoryStatus.CURRENT,
                )
                memory.save()
                capture_stage = "PRE-CHANGE MEMORY: CURRENT"
                emit_video_frame()
                loop = SimulationRecoveryLoop(
                    memory,
                    target_relative_uncertainty=0.35,
                    simulated_probe_effort_fraction=PROBE_EFFORT_FRACTION,
                    simulated_probe_duration_s=PROBE_DURATION_S,
                    max_probe_attempts=1,
                    execution_mode="simulation",
                )
                friction_utilization_at_event = (
                    1.0 / max(float(friction_proxy_at_event), 1e-6)
                )
                contact_ratio_spike_detected = contact_ratio_change_is_spike(
                    float(friction_proxy_before),
                    float(friction_proxy_at_event),
                    relative_threshold=CONTACT_RATIO_CHANGE_TRIGGER,
                )
                event = RecoveryEvent(
                    object_id=object_id,
                    parameter="contact_friction_utilization",
                    predicted_value=1.0,
                    observed_value=float(friction_utilization_at_event),
                    predicted_std=0.05,
                    observation_std=max(
                        abs(float(friction_utilization_at_event)) * 0.15,
                        0.01,
                    ),
                    slip_detected=max_slip_after_perturbation >= SLIP_TRIGGER_M,
                    contact_spike_detected=contact_ratio_spike_detected,
                    source="simulation",
                )

                def contact_residual_probe(request: Any) -> ProbeMeasurement:
                    nonlocal recovery_steps, recovery_probe_calls
                    nonlocal memory_status_during_probe, probe_safety_envelope_clear
                    nonlocal probe_max_slip_m, probe_grip_margin_ratio
                    recovery_probe_calls += 1
                    probe_prior = memory.latest(object_id, "contact_friction_utilization")
                    memory_status_during_probe = (
                        probe_prior.status.value if probe_prior is not None else "MISSING"
                    )
                    samples: list[float] = []
                    probe_contact_continuity = True
                    probe_steps = max(1, int(round(request.duration_s * 20)))
                    for probe_index in range(probe_steps):
                        eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                        _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                        current_pad_center = eef_now + live_pad_offset
                        probe_target = current_pad_center + np.array(
                            [0.0, 0.0, PROBE_STEP_M * (probe_index + 1)]
                        )
                        probe_action = _position_action(
                            env, observation, probe_target,
                            gripper_command=GRIPPER_CLOSE_COMMAND,
                            max_action_fraction=PROBE_EFFORT_FRACTION,
                        )
                        step(probe_action)
                        recovery_steps += 1
                        trace_row = record_recovery_step("probe", probe_action)
                        probe_max_slip_m = max(
                            probe_max_slip_m,
                            float(trace_row["slip_since_intervention_m"]),
                        )
                        probe_contact_continuity = (
                            probe_contact_continuity
                            and bool(trace_row["both_fingerpads_contacting_cube"])
                        )
                        trace_margin = trace_row.get("static_grip_margin_ratio")
                        if trace_margin is not None:
                            probe_grip_margin_ratio = (
                                float(trace_margin) if probe_grip_margin_ratio is None
                                else min(probe_grip_margin_ratio, float(trace_margin))
                            )
                        residual = _gripper_cube_friction_proxy(env, body_id)
                        if residual is not None and np.isfinite(residual) and residual > 0:
                            # Convert the measured tangential/normal contact
                            # ratio into an inverse susceptibility index. This
                            # uses sampled contact wrenches, not model friction
                            # coefficients or other simulator ground truth.
                            samples.append(1.0 / max(float(residual), 1e-6))
                    if samples:
                        estimate = float(np.median(samples))
                        estimate_std = max(float(np.std(samples)), 0.01)
                    else:
                        # No continuing finger-pad contact is insufficient
                        # evidence; do not substitute MuJoCo model ground truth.
                        estimate = 0.0
                        estimate_std = 1.0
                    # Require both pads, finite samples, and <=3 mm drift.
                    probe_safety_envelope_clear = bool(
                        samples
                        and all(np.isfinite(value) for value in samples)
                        and probe_contact_continuity
                        and probe_max_slip_m <= PROBE_SLIP_ENVELOPE_M
                    )
                    return ProbeMeasurement(
                        value=estimate,
                        standard_deviation=estimate_std,
                        unit="dimensionless",
                        evidence_episode_id=f"contact-residual-probe-{robot}-{seed}",
                        conditions={
                            "robot": robot,
                            "probe": "0.10 s static hold probe; zero commanded displacement",
                            "measurement_source": "inverse of sampled finger-pad/cube MuJoCo tangential/normal contact-wrench ratio",
                            "pre_intervention_contact_force_ratio": float(friction_proxy_before),
                            "sample_count": len(samples),
                            "probe_max_slip_m": float(probe_max_slip_m),
                            "probe_slip_envelope_m": PROBE_SLIP_ENVELOPE_M,
                        },
                        safety_envelope_clear=bool(probe_safety_envelope_clear),
                        source="simulation",
                    )

                capture_stage = "CONTACT RESIDUAL / MEMORY STALE / PROBE"
                recovery_decision = loop.recover(event, contact_residual_probe)
                recovery_state = recovery_decision.state.value
                recovery_reason = recovery_decision.reason
                memory_record = memory.latest(object_id, "contact_friction_utilization")
                memory_status_after = memory_record.status.value if memory_record else "MISSING"
                friction_estimate_after = memory_record.value if memory_record else None
                recovery_latency_s = recovery_steps / 20.0
                if recovery_decision.state is RecoveryState.READY_FOR_REPLAN:
                    if friction_estimate_after is None or friction_proxy_before is None:
                        recovery_state = RecoveryState.INSUFFICIENT_EVIDENCE.value
                        memory.set_latest_status(
                            object_id,
                            "contact_friction_utilization",
                            MemoryStatus.STALE,
                        )
                        memory.save()
                        memory_status_after = MemoryStatus.STALE.value
                        failure_reason = (
                            "Duna recovery returned READY_FOR_REPLAN without a "
                            "valid accepted estimate; lift held fail-closed"
                        )
                    else:
                        lift_action_fraction = utilization_adjusted_lift_fraction(
                            1.0,
                            friction_estimate_after,
                            minimum_fraction=MIN_DUNA_LIFT_ACTION_FRACTION,
                            maximum_fraction=BASELINE_LIFT_ACTION_FRACTION,
                        )
                elif recovery_decision.state is RecoveryState.READY:
                    memory_status_after = MemoryStatus.CURRENT.value
                    friction_estimate_after = float(friction_proxy_before)
                else:
                    failure_reason = (
                        "Duna contact-residual recovery did not establish CURRENT memory: "
                        + recovery_decision.reason
                    )

                if (
                    method == "Duna"
                    and recovery_decision.state is not RecoveryState.READY_FOR_REPLAN
                    and probe_grip_margin_ratio is not None
                    and probe_grip_margin_ratio < MIN_STATIC_GRIP_MARGIN_RATIO
                ):
                    support_state = _cube_table_support_state(
                        env, int(env.cube_body_id),
                        np.asarray(observation["cube_pos"], dtype=float),
                    )
                    if support_state["verified"]:
                        prelift_rejected_table_supported = True
                        table_support_verified = True
                        safety_reflex_state = "CASE_A_PRELIFT_REJECTED_TABLE_SUPPORTED"
                        recovery_state = "PRELIFT_REJECTED_TABLE_SUPPORTED"
                        memory_status_after = MemoryStatus.STALE.value
                        failure_reason = (
                            "bounded pre-lift probe did not establish acceptable grip margin; "
                            "table support was verified and no lift was commanded"
                        )

                if recovery_decision.state is RecoveryState.READY_FOR_REPLAN:
                    # Stabilize in place after CURRENT evidence: preserve the
                    # existing +1.0 close target and the configured <=14 N
                    # actuator budget without requesting additional lift.
                    capture_stage = "POST-PROBE STABILIZATION"
                    stabilization_ok = True
                    stabilization_steps_required = int(
                        round(GRIP_STABILIZATION_DURATION_S * 20)
                    )
                    for _ in range(stabilization_steps_required):
                        eef_now = np.asarray(
                            observation["robot0_eef_pos"], dtype=float
                        )
                        _, live_pad_offset = gripper_fingerpad_center_offset(
                            env, eef_now
                        )
                        current_pad_center = eef_now + live_pad_offset
                        hold_action = _position_action(
                            env,
                            observation,
                            current_pad_center,
                            gripper_command=GRIPPER_CLOSE_COMMAND,
                            max_action_fraction=0.0,
                        )
                        step(hold_action)
                        stabilization_steps += 1
                        trace_row = record_recovery_step(
                            "post_probe_grip_stabilization",
                            hold_action,
                        )
                        if (
                            float(trace_row["slip_since_intervention_m"])
                            >= RECOVERY_ABORT_SLIP_M
                            or not trace_row["both_fingerpads_contacting_cube"]
                        ):
                            stabilization_ok = False
                            lift_aborted_reason = (
                                "post-probe stabilization failed: slip reached "
                                "3 mm abort envelope or a fingerpad lost cube contact"
                            )
                            break
                    stabilization_success = stabilization_ok
                    if not stabilization_ok:
                        memory.set_latest_status(
                            object_id,
                            "contact_friction_utilization",
                            MemoryStatus.STALE,
                        )
                        memory.save()
                        memory_status_after = MemoryStatus.STALE.value
                        recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                        failure_reason = lift_aborted_reason

                    if (
                        stabilization_ok
                        and probe_grip_margin_ratio is not None
                        and probe_grip_margin_ratio < MIN_STATIC_GRIP_MARGIN_RATIO
                    ):
                        prelift_rejected_table_supported = True
                        support_state = _cube_table_support_state(
                            env, int(env.cube_body_id),
                            np.asarray(observation["cube_pos"], dtype=float),
                        )
                        table_support_verified = bool(support_state["verified"])
                        if table_support_verified:
                            safety_reflex_state = "CASE_A_PRELIFT_REJECTED_TABLE_SUPPORTED"
                            recovery_state = "PRELIFT_REJECTED_TABLE_SUPPORTED"
                            failure_reason = (
                                "pre-lift probe measured insufficient grip margin; "
                                "cube remained verified on the table and no lift was commanded"
                            )
                        else:
                            safety_reflex_state = "HUMAN_REVIEW_REQUIRED"
                            recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                            failure_reason = (
                                "pre-lift grip margin was insufficient and table support "
                                "could not be verified; no lift was commanded"
                            )

            if (
                perturbation_applied
                and not prelift_rejected_table_supported
                and (
                    method == "Baseline"
                    or recovery_state in {
                        RecoveryState.READY.value,
                        RecoveryState.READY_FOR_REPLAN.value,
                    }
                )
            ):
                eef_start = np.asarray(
                    observation["robot0_eef_pos"], dtype=float
                ).copy()
                _, live_pad_offset = gripper_fingerpad_center_offset(
                    env, eef_start
                )
                lift_start = eef_start + live_pad_offset
                remaining_lift_height = max(
                    0.0,
                    LIFT_HEIGHT_M - PERTURBATION_CHECKPOINT_M - 0.02,
                )
                lift_target = lift_start + np.array(
                    [0.0, 0.0, remaining_lift_height]
                )
                action_fraction = lift_action_fraction
                previous_vertical_action = 0.0
                lift_aborted = False
                capture_stage = (
                    "GENTLE LIFT — SLEW LIMITED"
                    if method == "Duna" else "FIXED BASELINE LIFT — NO REFLEX"
                )

                for _ in range(100):
                    eef_now = np.asarray(
                        observation["robot0_eef_pos"], dtype=float
                    )
                    _, live_pad_offset = gripper_fingerpad_center_offset(
                        env, eef_now
                    )
                    current_pad_center = eef_now + live_pad_offset
                    if float(
                        np.linalg.norm(lift_target - current_pad_center)
                    ) <= 0.008:
                        break

                    lift_action = _position_action(
                        env,
                        observation,
                        lift_target,
                        gripper_command=GRIPPER_CLOSE_COMMAND,
                        max_action_fraction=action_fraction,
                    )
                    if (
                        method == "Duna"
                        and recovery_state == RecoveryState.READY_FOR_REPLAN.value
                    ):
                        lift_action[2] = slew_limit_normalized_action(
                            previous_vertical_action,
                            float(lift_action[2]),
                            max_delta_per_step=LIFT_ACTION_SLEW_PER_STEP,
                        )
                        previous_vertical_action = float(lift_action[2])

                    step(lift_action)
                    trace_row = record_recovery_step(
                        "remaining_lift" if method == "Duna" else "baseline_blind_lift",
                        lift_action,
                    )

                    if (
                        method == "Duna"
                        and recovery_state == RecoveryState.READY_FOR_REPLAN.value
                    ):
                        current_slip = float(trace_row["slip_since_intervention_m"])
                        pads_intact = bool(trace_row["both_fingerpads_contacting_cube"])
                        dynamic_margin = trace_row.get("dynamic_grip_margin_ratio")
                        if (
                            dynamic_margin is not None
                            and float(dynamic_margin) < MIN_DYNAMIC_GRIP_MARGIN_RATIO
                            and pads_intact
                            and current_slip < RECOVERY_ABORT_SLIP_M
                        ):
                            lift_aborted = True
                            setdown_requested = True
                            lift_aborted_reason = (
                                "mid-lift dynamic grip margin degraded; requesting "
                                "bounded low-speed simulated set-down"
                            )
                            safety_reflex_state = "CASE_B_GENTLE_SETDOWN_IN_PROGRESS"
                            memory.set_latest_status(
                                object_id, "contact_friction_utilization", MemoryStatus.STALE
                            )
                            memory.save()
                            memory_status_after = MemoryStatus.STALE.value
                            recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                            failure_reason = lift_aborted_reason
                            break
                        if current_slip >= RECOVERY_ABORT_SLIP_M or not pads_intact:
                            lift_aborted = True
                            lift_aborted_reason = (
                                "mid-lift slip/contact envelope exceeded; controlled descent "
                                "was not attempted because grasp continuity was not verified"
                            )
                            memory.set_latest_status(
                                object_id, "contact_friction_utilization", MemoryStatus.STALE
                            )
                            memory.save()
                            memory_status_after = MemoryStatus.STALE.value
                            recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                            safety_reflex_state = "HUMAN_REVIEW_REQUIRED"
                            failure_reason = lift_aborted_reason
                            eef_hold = np.asarray(observation["robot0_eef_pos"], dtype=float)
                            _, hold_offset = gripper_fingerpad_center_offset(env, eef_hold)
                            abort_hold_action = _position_action(
                                env, observation, eef_hold + hold_offset,
                                gripper_command=GRIPPER_CLOSE_COMMAND,
                                max_action_fraction=0.0,
                            )
                            step(abort_hold_action)
                            record_recovery_step("slip_abort_hold", abort_hold_action)
                            break

                if setdown_requested:
                    capture_stage = "GENTLE SET-DOWN — VERIFYING TABLE SUPPORT"
                    emit_video_frame()
                    table_top_z = float(env.table_offset[2])
                    model = env.sim.model._model
                    cube_geom_ids = [
                        index for index in range(int(model.ngeom))
                        if int(model.geom_bodyid[index]) == int(env.cube_body_id)
                    ]
                    cube_half_height = max(
                        float(model.geom_size[index, 2]) for index in cube_geom_ids
                    )
                    target_cube_center_z = table_top_z + cube_half_height
                    for _ in range(SETDOWN_MAX_STEPS):
                        cube_now = np.asarray(observation["cube_pos"], dtype=float)
                        support_state = _cube_table_support_state(
                            env, int(env.cube_body_id), cube_now
                        )
                        if support_state["verified"]:
                            setdown_success = True
                            table_support_verified = True
                            break
                        eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                        _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                        current_pad_center = eef_now + live_pad_offset
                        target_pad_center = current_pad_center + np.array(
                            [0.0, 0.0, target_cube_center_z - float(cube_now[2])]
                        )
                        descent_action = _position_action(
                            env, observation, target_pad_center,
                            gripper_command=GRIPPER_CLOSE_COMMAND,
                            max_action_fraction=SETDOWN_ACTION_FRACTION,
                        )
                        step(descent_action)
                        descent_trace = record_recovery_step(
                            "case_b_gentle_setdown", descent_action
                        )
                        if (
                            float(descent_trace["slip_since_intervention_m"])
                            >= RECOVERY_ABORT_SLIP_M
                            or not descent_trace["both_fingerpads_contacting_cube"]
                        ):
                            break
                    if setdown_success:
                        eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                        _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                        release_action = _position_action(
                            env, observation, eef_now + live_pad_offset,
                            gripper_command=GRIPPER_OPEN_COMMAND,
                            max_action_fraction=0.0,
                        )
                        step(release_action)
                        record_recovery_step("case_b_verified_table_release", release_action)
                        support_state = _cube_table_support_state(
                            env, int(env.cube_body_id),
                            np.asarray(observation["cube_pos"], dtype=float),
                        )
                        setdown_success = bool(support_state["verified"])
                        table_support_verified = setdown_success
                    if setdown_success:
                        safety_reflex_state = "CASE_B_GENTLE_SETDOWN_VERIFIED"
                        recovery_state = "SAFE_SETDOWN_COMPLETE"
                        failure_reason = (
                            "Duna detected degraded dynamic grip margin, descended at "
                            "bounded normalized action fraction 0.05, verified table contact, "
                            "and released; lift task intentionally aborted"
                        )
                    else:
                        safety_reflex_state = "HUMAN_REVIEW_REQUIRED"
                        recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                        failure_reason = (
                            "bounded simulated set-down did not reach independently verified "
                            "table support; object remains under fail-closed review"
                        )

                if not lift_aborted:
                    capture_stage = "TERMINAL HOLD"
                    # Terminal hold continues the same step-level safety
                    # monitor instead of relying only on the final task flag.
                    eef_now = np.asarray(
                        observation["robot0_eef_pos"], dtype=float
                    ).copy()
                    _, live_pad_offset = gripper_fingerpad_center_offset(
                        env, eef_now
                    )
                    hold_pose = eef_now + live_pad_offset
                    for _ in range(10):
                        hold_action = _position_action(
                            env,
                            observation,
                            hold_pose,
                            gripper_command=GRIPPER_CLOSE_COMMAND,
                            max_action_fraction=0.25,
                        )
                        step(hold_action)
                        trace_row = record_recovery_step(
                            "terminal_hold" if method == "Duna" else "baseline_terminal_hold",
                            hold_action,
                        )
                        if (
                            method == "Duna"
                            and recovery_state == RecoveryState.READY_FOR_REPLAN.value
                            and (
                                float(trace_row["slip_since_intervention_m"])
                                 >= RECOVERY_ABORT_SLIP_M
                                or not trace_row["both_fingerpads_contacting_cube"]
                            )
                        ):
                            lift_aborted = True
                            lift_aborted_reason = (
                                "terminal hold aborted: slip reached 3 mm abort envelope or a "
                                "fingerpad lost cube contact"
                            )
                            memory.set_latest_status(
                                object_id,
                                "contact_friction_utilization",
                                MemoryStatus.STALE,
                            )
                            memory.save()
                            memory_status_after = MemoryStatus.STALE.value
                            recovery_state = RecoveryState.HUMAN_REVIEW_REQUIRED.value
                            failure_reason = lift_aborted_reason
                            break

                if not lift_aborted:
                    lift_completed = bool(env._check_success())
            else:
                failure_reason = failure_reason or "controller held after fail-closed recovery outcome"

        final_cube = np.asarray(observation["cube_pos"], dtype=float)
        object_displacement = float(np.linalg.norm(final_cube - initial_cube))
        object_vertical_displacement = float(final_cube[2] - initial_cube[2])
        task_success = bool(lift_completed and env._check_success())
        return {
            "robot": robot,
            "method": method,
            "seed": int(seed),
            "robosuite_version": str(robosuite.__version__),
            "task": "Lift",
            "grasp_acquired": grasp_acquired,
            "perturbation_applied": perturbation_applied,
            "mass_multiplier": MASS_MULTIPLIER if perturbation_applied else None,
            "target_cube_mass_kg": EXPECTED_PERTURBED_MASS_KG,
            "cube_sliding_friction_candidate": float(cube_sliding_friction),
            "baseline_vertical_output_step_before_m": baseline_vertical_output_step_before_m,
            "baseline_vertical_output_step_after_m": baseline_vertical_output_step_after_m,
            "cube_mass_model_default_kg": cube_mass_model_default_kg,
            "cube_mass_normalization_scale": cube_mass_normalization_scale,
            "cube_mass_normalized_kg": cube_mass_normalized_kg,
            "mass_before_kg": mass_before,
            "mass_after_kg": mass_after if perturbation_applied else None,
            "mass_estimate_after_kg": None,
            "friction_before": friction_before,
            "friction_after": friction_after,
            "gravity_load_n": (
                float((mass_after or EXPECTED_PERTURBED_MASS_KG) * GRAVITY_M_S2)
                if perturbation_applied else None
            ),
            "peak_friction_support_bound_n": peak_friction_support_bound_n,
            "minimum_static_grip_margin_ratio_observed": minimum_grip_margin_ratio_observed,
            "probe_static_grip_margin_ratio": probe_grip_margin_ratio,
            "peak_upward_eef_acceleration_m_s2": peak_upward_eef_acceleration_m_s2,
            "peak_upward_cube_acceleration_m_s2": peak_upward_cube_acceleration_m_s2,
            "table_support_verified": table_support_verified,
            "prelift_rejected_table_supported": prelift_rejected_table_supported,
            "setdown_requested": setdown_requested,
            "setdown_success": setdown_success,
            "safety_reflex_state": safety_reflex_state,
            "cube_geom_priority_before": cube_geom_priority_before,
            "cube_effective_contact_friction_at_event": cube_effective_contact_friction_at_event,
            "friction_perturbation_applied": friction_perturbation_applied,
            "gripper_force_cap_n": float(gripper_force_cap_n) if gripper_force_cap_applied else None,
            "gripper_force_cap_applied": gripper_force_cap_applied,
            "gripper_force_cap_applied_before_grasp": gripper_force_cap_applied_before_grasp,
            "gripper_force_cap_application_stage": (
                "after_reset_before_approach"
                if gripper_force_cap_applied_before_grasp else "NOT_APPLIED"
            ),
            "gripper_force_cap_actuator_names": gripper_force_cap_actuator_names,
            "gripper_force_cap_original_ranges_n": gripper_force_cap_original_ranges,
            "perturbation_checkpoint_required_m": PERTURBATION_CHECKPOINT_M,
            "perturbation_checkpoint_height_m": perturbation_checkpoint_height_m,
            "perturbation_checkpoint_reached": perturbation_checkpoint_reached,
            "contact_force_tangential_normal_ratio_before": friction_proxy_before,
            "contact_force_tangential_normal_ratio_at_event": friction_proxy_at_event,
            "contact_friction_utilization_before": 1.0,
            "contact_friction_utilization_at_event": friction_utilization_at_event,
            "contact_friction_utilization_estimate_after": friction_estimate_after,
            "probe_measurement_source": (
                "MuJoCo finger-pad/cube contact-wrench ratio proxy"
                if method == "Duna" and recovery_probe_calls else "NOT_USED"
            ),
            "gripper_grip_site_name": gripper_site_name,
            "eef_to_gripper_site_offset_at_reset_m": gripper_site_offset_at_reset,
            "fingerpad_collision_geoms": fingerpad_geom_names,
            "eef_to_fingerpad_center_offset_at_reset_m": fingerpad_center_offset_at_reset,
            "pad_alignment_delta_initial_rad": pad_alignment_delta_initial_rad,
            "pad_alignment_error_after_rad": pad_alignment_error_after_rad,
            "pad_alignment_steps": pad_alignment_steps,
            "lift_action_fraction": lift_action_fraction if perturbation_applied else None,
            "recovery_state": recovery_state,
            "memory_status_after": memory_status_after,
            "memory_status_during_probe": memory_status_during_probe,
            "probe_safety_envelope_clear": probe_safety_envelope_clear,
            "recovery_reason": recovery_reason,
            "contact_ratio_spike_detected": contact_ratio_spike_detected,
            "probe_max_slip_m": float(probe_max_slip_m),
            "probe_max_slip_mm": float(probe_max_slip_m * 1000.0),
            "post_probe_stabilization_steps": stabilization_steps,
            "post_probe_stabilization_duration_s": stabilization_steps / 20.0,
            "post_probe_stabilization_success": stabilization_success,
            "lift_action_slew_per_step": (
                LIFT_ACTION_SLEW_PER_STEP
                if method == "Duna" and recovery_probe_calls else None
            ),
            "lift_aborted_reason": lift_aborted_reason,
            "post_perturbation_timeline": post_perturbation_timeline,
            "post_perturbation_slip_distance_m": float(max_slip_after_perturbation),
            "recovery_probe_calls": recovery_probe_calls,
            "recovery_steps": recovery_steps,
            "recovery_latency_s": recovery_latency_s,
            "slip_distance_m": float(max_slip),
            "object_displacement_m": object_displacement,
            "object_vertical_displacement_m": object_vertical_displacement,
            "peak_contact_force_n": float(peak_contact_force),
            "peak_cube_contact_force_n": float(peak_cube_contact_force),
            "eef_position_after_close_m": eef_position_after_close,
            "eef_quaternion_after_close": eef_quaternion_after_close,
            "eef_grasp_target_error_m": eef_grasp_target_error,
            "cube_contact_pairs_after_close": cube_contact_pairs_after_close,
            "controller_input_ref_frame": "world",
            "total_simulation_steps": total_steps,
            "task_success": task_success,
            "failure_reason": failure_reason,
            "initial_cube_position_m": initial_cube.tolist(),
            "initial_eef_position_m": initial_eef.tolist(),
            "final_cube_position_m": final_cube.tolist(),
            "simulation_only": True,
            "actuation_authorized": False,
        }
    finally:
        env.close()



UR5E_ALIGNMENT_TOLERANCE_RAD = 0.04
UR5E_ALIGNMENT_MAX_STEPS = 40
UR5E_APPROACH_MAX_STEPS = 120
UR5E_DESCEND_MAX_STEPS = 120
UR5E_GRIPPER_CLOSE_TIMEOUT_S = 10.0
UR5E_GRIPPER_POSITION_TOLERANCE_RAD = 0.01


def _ur5e_controller_reference_pose(env: Any) -> tuple[Any, int, str, np.ndarray, np.ndarray]:
    """Read the live OSC controller's own grip_site pose."""
    controller = env.robots[0].composite_controller.part_controllers["right"]
    sim = controller.sim
    model = sim.model._model
    data = sim.data._data
    site_name = str(controller.ref_name)
    site_ids = [
        index for index in range(int(model.nsite))
        if str(model.site(index).name) == site_name
    ]
    if len(site_ids) != 1:
        raise RuntimeError(
            f"OSC controller reference site {site_name!r} resolved to {site_ids}"
        )
    site_id = int(site_ids[0])
    position = np.asarray(data.site_xpos[site_id], dtype=float).copy()
    rotation = np.asarray(data.site_xmat[site_id], dtype=float).reshape(3, 3).copy()
    if position.shape != (3,) or not np.all(np.isfinite(position)):
        raise RuntimeError("UR5e OSC controller grip_site position is invalid")
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        raise RuntimeError("UR5e OSC controller grip_site rotation is invalid")
    if str(controller.input_ref_frame) != "world":
        raise RuntimeError(
            f"UR5e grasp action builder requires world-frame OSC, got {controller.input_ref_frame!r}"
        )
    return controller, site_id, site_name, position, rotation


def _ur5e_position_delta_for_gripper_command(
    target_position_world: Any,
    achieved_position_world: Any,
    desired_goal_position_world: Any | None,
    *,
    gripper_command: float,
) -> tuple[np.ndarray, str]:
    """Match position deltas to robosuite's gripper-coupled OSC update mode.

    In robosuite 1.5.2 CompositeController chooses the arm OSC update mode
    using the final full-action element. For UR5e / Robotiq85 this is the
    gripper command: positive selects desired and zero/negative selects
    achieved. The reference position used to compute the delta must match
    that mode or errors will be repeatedly accumulated during a close.
    """
    target = np.asarray(target_position_world, dtype=float)
    achieved = np.asarray(achieved_position_world, dtype=float)
    if (
        target.shape != (3,)
        or achieved.shape != (3,)
        or not np.all(np.isfinite(target))
        or not np.all(np.isfinite(achieved))
    ):
        raise ValueError("target and achieved positions must be finite 3D vectors")

    if float(gripper_command) > 0.0 and desired_goal_position_world is not None:
        desired = np.asarray(desired_goal_position_world, dtype=float)
        if desired.shape != (3,) or not np.all(np.isfinite(desired)):
            raise ValueError("desired goal position must be a finite 3D vector")
        return target - desired, "desired"

    return target - achieved, "achieved"


def _ur5e_gripper_position_action(
    env: Any,
    target_pad_midpoint_world: np.ndarray,
    *,
    gripper_command: float,
    orientation_delta_world: np.ndarray | None = None,
) -> np.ndarray:
    """Build an action in the actual OSC grip_site frame, without Panda helpers."""
    controller, _, site_name, grip_position, _ = _ur5e_controller_reference_pose(env)
    diagnostics = gripper_fingerpad_frame_diagnostics(env, grip_position)
    if str(diagnostics["grip_site_name"]) != site_name:
        raise RuntimeError(
            "adapter grip_site and UR5e OSC controller reference disagree: "
            f"{diagnostics['grip_site_name']!r} != {site_name!r}"
        )
    pad_offset = (
        np.asarray(diagnostics["fingerpad_midpoint_world"], dtype=float)
        - grip_position
    )
    target_grip_position = (
        np.asarray(target_pad_midpoint_world, dtype=float) - pad_offset
    )
    desired_goal_position = getattr(controller, "goal_pos", None)
    position_delta, _osc_update_mode = _ur5e_position_delta_for_gripper_command(
        target_grip_position,
        grip_position,
        desired_goal_position,
        gripper_command=gripper_command,
    )

    action = np.zeros(int(env.action_dim), dtype=float)
    if action.size != 7:
        raise RuntimeError(
            f"UR5e Lift expects a 7D OSC_POSE + Robotiq grip action, got {action.size}"
        )
    position_scale = np.abs(np.asarray(controller.output_max[:3], dtype=float))
    orientation_scale = np.abs(np.asarray(controller.output_max[3:6], dtype=float))
    if (
        position_scale.shape != (3,)
        or orientation_scale.shape != (3,)
        or np.any(position_scale <= 1e-10)
        or np.any(orientation_scale <= 1e-10)
    ):
        raise RuntimeError("UR5e OSC controller exposes invalid action output scales")
    action[:3] = np.clip(
        position_delta / position_scale,
        controller.input_min[:3],
        controller.input_max[:3],
    )
    if orientation_delta_world is not None:
        rotation_vector = np.asarray(orientation_delta_world, dtype=float)
        if rotation_vector.shape != (3,) or not np.all(np.isfinite(rotation_vector)):
            raise ValueError("orientation_delta_world must be a finite 3D rotation vector")
        action[3:6] = np.clip(
            rotation_vector / orientation_scale,
            controller.input_min[3:6],
            controller.input_max[3:6],
        )
    action[6] = float(gripper_command)
    low, high = env.action_spec
    return np.clip(action, low, high)


def _ur5e_gripper_orientation_action(
    env: Any,
    orientation_delta_world: np.ndarray,
    *,
    gripper_command: float,
) -> np.ndarray:
    """Issue an orientation-only OSC increment while holding the current position goal."""
    controller, _, _, _, _ = _ur5e_controller_reference_pose(env)
    rotation_vector = np.asarray(orientation_delta_world, dtype=float)
    if rotation_vector.shape != (3,) or not np.all(np.isfinite(rotation_vector)):
        raise ValueError("orientation_delta_world must be a finite 3D rotation vector")
    scale = np.abs(np.asarray(controller.output_max[3:6], dtype=float))
    if scale.shape != (3,) or np.any(scale <= 1e-10):
        raise RuntimeError("UR5e OSC orientation output scale is invalid")
    action = np.zeros(int(env.action_dim), dtype=float)
    if action.size != 7:
        raise RuntimeError("UR5e Lift expects a 7D OSC_POSE + Robotiq grip action")
    action[3:6] = np.clip(
        rotation_vector / scale,
        controller.input_min[3:6],
        controller.input_max[3:6],
    )
    action[6] = float(gripper_command)
    low, high = env.action_spec
    return np.clip(action, low, high)


def _ur5e_gripper_action_slice(env: Any, action: Any) -> np.ndarray:
    """Extract the normalized Robotiq input using the live composite split."""
    composite = env.robots[0].composite_controller
    split = composite._action_split_indexes.get("right_gripper")
    if split is None or len(split) != 2:
        raise RuntimeError("composite controller has no right_gripper action slice")
    start, end = int(split[0]), int(split[1])
    action_vector = np.asarray(action, dtype=float)
    if (
        action_vector.ndim != 1
        or start < 0
        or end <= start
        or end > action_vector.size
        or end - start != 1
        or not np.all(np.isfinite(action_vector))
    ):
        raise ValueError("UR5e action must contain one finite normalized right_gripper input")
    return action_vector[start:end].copy()


def _ur5e_gripper_motion_telemetry(
    env: Any,
    *,
    stage: str,
    commanded_action: Any | None = None,
) -> dict[str, Any]:
    """Capture normalized input through SimpleGrip output and MuJoCo joint state."""
    robot = env.robots[0]
    gripper = robot.gripper["right"] if isinstance(robot.gripper, dict) else robot.gripper
    composite = robot.composite_controller
    gripper_controller = composite.part_controllers.get("right_gripper")
    model = env.sim.model._model
    data = env.sim.data._data

    split = composite._action_split_indexes.get("right_gripper")
    if split is None:
        raise RuntimeError("composite controller has no right_gripper action slice")
    normalized_input = (
        _ur5e_gripper_action_slice(env, commanded_action).tolist()
        if commanded_action is not None else None
    )

    actuator_records = []
    for actuator_id in range(int(model.nu)):
        actuator_name = str(model.actuator(actuator_id).name)
        if "finger_" not in actuator_name.lower():
            continue
        joint_id = int(model.actuator_trnid[actuator_id, 0])
        joint_name = None
        actual_qpos = None
        target_error = None
        if 0 <= joint_id < int(model.njnt):
            joint_name = str(model.joint(joint_id).name)
            qpos_address = int(model.jnt_qposadr[joint_id])
            actual_qpos = float(data.qpos[qpos_address])
            target_error = float(data.ctrl[actuator_id]) - actual_qpos
        actuator_records.append({
            "actuator_id": int(actuator_id),
            "name": actuator_name,
            "transmission_joint_name": joint_name,
            "data_ctrl_target": float(data.ctrl[actuator_id]),
            "actual_joint_qpos": actual_qpos,
            "target_minus_qpos": target_error,
            "actuator_force": float(data.actuator_force[actuator_id]),
        })

    joint_records = []
    for joint_id in range(int(model.njnt)):
        joint_name = str(model.joint(joint_id).name)
        if "finger" not in joint_name.lower() and "knuckle" not in joint_name.lower():
            continue
        qpos_address = int(model.jnt_qposadr[joint_id])
        qvel_address = int(model.jnt_dofadr[joint_id])
        joint_records.append({
            "name": joint_name,
            "qpos": float(data.qpos[qpos_address]),
            "qvel": float(data.qvel[qvel_address]),
            "qpos_range": np.asarray(model.jnt_range[joint_id], dtype=float).tolist(),
        })

    geometry = gripper_fingerpad_frame_diagnostics(env)
    left = np.asarray(geometry["left_fingerpad_position_world"], dtype=float)
    right = np.asarray(geometry["right_fingerpad_position_world"], dtype=float)
    cube_body_id = int(env.cube_body_id)
    cube_geom_records = []
    for geom_id in range(int(model.ngeom)):
        if int(model.geom_bodyid[geom_id]) != cube_body_id:
            continue
        cube_geom_records.append({
            "name": str(model.geom(geom_id).name),
            "position_world": np.asarray(data.geom_xpos[geom_id], dtype=float).tolist(),
            "size_local": np.asarray(model.geom_size[geom_id], dtype=float).tolist(),
            "rotation_world": np.asarray(data.geom_xmat[geom_id], dtype=float).reshape(3, 3).tolist(),
        })

    def optional_array(value: Any) -> list[float] | None:
        return None if value is None else np.asarray(value, dtype=float).tolist()

    return {
        "stage": str(stage),
        "commanded_normalized_gripper_input": normalized_input,
        "composite_gripper_action_slice": [int(split[0]), int(split[1])],
        "gripper_current_action_after_formatting": optional_array(
            getattr(gripper, "current_action", None)
        ),
        "gripper_format_action_speed": (
            float(gripper.speed) if hasattr(gripper, "speed") else None
        ),
        "simple_grip_controller_name": (
            type(gripper_controller).__name__ if gripper_controller is not None else None
        ),
        "simple_grip_goal_qvel": optional_array(
            getattr(gripper_controller, "goal_qvel", None)
        ),
        "simple_grip_controller_output": optional_array(
            getattr(gripper_controller, "vels", None)
        ),
        "simple_grip_actuator_min": optional_array(
            getattr(gripper_controller, "actuator_min", None)
        ),
        "simple_grip_actuator_max": optional_array(
            getattr(gripper_controller, "actuator_max", None)
        ),
        "gripper_actuators": actuator_records,
        "gripper_joints": joint_records,
        "cube_collision_geoms": cube_geom_records,
        "fingerpad_center_separation_m": float(np.linalg.norm(right - left)),
        "fingerpad_opening_axis_world": np.asarray(
            geometry["fingerpad_opening_axis_world"], dtype=float
        ).tolist(),
        "simulation_only": True,
        "actuation_authorized": False,
    }


def _ur5e_gripper_actuator_target_error(env: Any) -> float:
    """Return max Robotiq position-actuator target error in joint radians."""
    model = env.sim.model._model
    data = env.sim.data._data
    errors = []
    for actuator_id in range(int(model.nu)):
        name = str(model.actuator(actuator_id).name).lower()
        if not (name.endswith("finger_1") or name.endswith("finger_2")):
            continue
        joint_id = int(model.actuator_trnid[actuator_id, 0])
        if joint_id < 0:
            continue
        qpos_address = int(model.jnt_qposadr[joint_id])
        target_position = float(data.ctrl[actuator_id])
        actual_position = float(data.qpos[qpos_address])
        errors.append(abs(target_position - actual_position))
    if len(errors) != 2:
        raise RuntimeError(
            f"expected two Robotiq85 finger position actuators, found {len(errors)}"
        )
    return float(max(errors))


def _ur5e_fingerpad_cube_contacts(
    env: Any,
    cube_body_id: int,
) -> dict[str, Any]:
    """Count native MuJoCo contacts between each Robotiq85 pad and the cube."""
    model = env.sim.model._model
    data = env.sim.data._data
    counts = {"left": 0, "right": 0}
    pairs: list[dict[str, str]] = []
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom_1 = int(contact.geom1)
        geom_2 = int(contact.geom2)
        body_1 = int(model.geom_bodyid[geom_1])
        body_2 = int(model.geom_bodyid[geom_2])
        if body_1 != int(cube_body_id) and body_2 != int(cube_body_id):
            continue
        other_id = geom_2 if body_1 == int(cube_body_id) else geom_1
        other_name = str(model.geom(other_id).name).lower()
        side = (
            "left" if "left_fingerpad" in other_name or "finger1_pad" in other_name
            else "right" if "right_fingerpad" in other_name or "finger2_pad" in other_name
            else None
        )
        if side is None:
            continue
        cube_geom_id = geom_1 if body_1 == int(cube_body_id) else geom_2
        counts[side] += 1
        pairs.append({
            "cube_geom": str(model.geom(cube_geom_id).name),
            "fingerpad_geom": str(model.geom(other_id).name),
        })
    return {
        "left_fingerpad_contact_count": int(counts["left"]),
        "right_fingerpad_contact_count": int(counts["right"]),
        "both_fingerpads_contacting_cube": bool(
            counts["left"] > 0 and counts["right"] > 0
        ),
        "fingerpad_cube_contact_pairs": pairs,
    }


def _ur5e_all_cube_contact_pairs(env: Any, cube_body_id: int) -> list[dict[str, str]]:
    """Report every native MuJoCo collision pair involving the Lift cube."""
    model = env.sim.model._model
    data = env.sim.data._data
    records = []
    for contact_index in range(int(env.sim.data.ncon)):
        contact = data.contact[contact_index]
        geom_1 = int(contact.geom1)
        geom_2 = int(contact.geom2)
        body_1 = int(model.geom_bodyid[geom_1])
        body_2 = int(model.geom_bodyid[geom_2])
        if body_1 != int(cube_body_id) and body_2 != int(cube_body_id):
            continue
        records.append({
            "cube_geom": str(model.geom(
                geom_1 if body_1 == int(cube_body_id) else geom_2
            ).name),
            "other_geom": str(model.geom(
                geom_2 if body_1 == int(cube_body_id) else geom_1
            ).name),
        })
    return records


def _ur5e_close_geometry_snapshot(env: Any, cube_body_id: int) -> dict[str, Any]:
    """Capture the evolving pad/cube pose during the Robotiq close motion."""
    model = env.sim.model._model
    data = env.sim.data._data
    geometry = gripper_fingerpad_frame_diagnostics(env)
    cube_position = np.asarray(data.xpos[int(cube_body_id)], dtype=float).copy()
    left_position = np.asarray(
        geometry["left_fingerpad_position_world"], dtype=float
    )
    right_position = np.asarray(
        geometry["right_fingerpad_position_world"], dtype=float
    )
    left_rotation = np.asarray(
        geometry["left_fingerpad_rotation_world"], dtype=float
    ).reshape(3, 3)
    right_rotation = np.asarray(
        geometry["right_fingerpad_rotation_world"], dtype=float
    ).reshape(3, 3)
    left_size = np.asarray(geometry["left_fingerpad_size_local"], dtype=float)
    right_size = np.asarray(geometry["right_fingerpad_size_local"], dtype=float)
    cube_geom_id = next(
        (
            index for index in range(int(model.ngeom))
            if int(model.geom_bodyid[index]) == int(cube_body_id)
            and "vis" not in str(model.geom(index).name).lower()
        ),
        None,
    )
    if cube_geom_id is None:
        raise RuntimeError("cube collision geom missing during UR5e close")
    cube_rotation = np.asarray(data.geom_xmat[cube_geom_id], dtype=float).reshape(3, 3)
    cube_size = np.asarray(model.geom_size[cube_geom_id], dtype=float)
    opening = np.asarray(geometry["fingerpad_opening_axis_world"], dtype=float)
    opening = opening / max(float(np.linalg.norm(opening)), 1e-12)
    cube_half_extent_along_opening = float(sum(
        abs(float(np.dot(cube_rotation[:, index], opening))) * float(cube_size[index])
        for index in range(3)
    ))

    def geom_half_extent(rotation: np.ndarray, size: np.ndarray) -> float:
        return float(sum(
            abs(float(np.dot(rotation[:, index], opening))) * float(size[index])
            for index in range(3)
        ))

    pad_left_half_extent = geom_half_extent(left_rotation, left_size)
    pad_right_half_extent = geom_half_extent(right_rotation, right_size)
    center_gap = float(np.linalg.norm(right_position - left_position))
    return {
        "cube_position_world": cube_position.tolist(),
        "cube_geom_name": str(model.geom(cube_geom_id).name),
        "cube_geom_size_local": cube_size.tolist(),
        "cube_half_extent_along_opening_axis_m": cube_half_extent_along_opening,
        "left_pad_position_world": left_position.tolist(),
        "right_pad_position_world": right_position.tolist(),
        "left_pad_rotation_world": left_rotation.tolist(),
        "right_pad_rotation_world": right_rotation.tolist(),
        "pad_opening_axis_world": opening.tolist(),
        "pad_extension_axis_world": np.asarray(
            geometry["fingerpad_extension_axis_world"], dtype=float
        ).tolist(),
        "pad_frame_rotation_world": np.asarray(
            geometry["fingerpad_frame_rotation_world"], dtype=float
        ).tolist(),
        "pad_center_separation_m": center_gap,
        "left_pad_half_extent_along_opening_axis_m": pad_left_half_extent,
        "right_pad_half_extent_along_opening_axis_m": pad_right_half_extent,
        "estimated_signed_clearance_m": (
            center_gap
            - cube_half_extent_along_opening * 2.0
            - pad_left_half_extent
            - pad_right_half_extent
        ),
        "all_cube_contact_pairs": _ur5e_all_cube_contact_pairs(env, cube_body_id),
    }


def _ur5e_grasp_predicate(env: Any) -> bool:
    """Use robosuite's own Robotiq fingerpad-group grasp predicate."""
    return bool(
        env._check_grasp(
            gripper=env.robots[0].gripper,
            object_geoms=env.cube,
        )
    )


def run_ur5e_grasp_trial(method: str, seed: int) -> dict[str, Any]:
    """Qualify UR5e / Robotiq85 grasp acquisition without running a lift.

    Baseline and Fure use identical seeded geometry and the same acquisition
    routine. This validates the grasp prerequisite only, not payload recovery.
    """
    method_name = "Fure" if method in {"Fure", "Duna"} else method
    if method_name not in {"Baseline", "Fure"}:
        raise ValueError("UR5e grasp qualification method must be Baseline or Fure")

    env = _make_env("UR5e", int(seed))
    try:
        observation = env.reset()
        cube_body_id = int(env.cube_body_id)
        initial_cube_position = np.asarray(observation["cube_pos"], dtype=float).copy()
        plan = gripper_top_down_alignment_plan(env, cube_body_id)
        initial_controller, _, initial_site_name, initial_site_position, initial_site_rotation = (
            _ur5e_controller_reference_pose(env)
        )
        if initial_site_name != str(plan["grip_site_name"]):
            raise RuntimeError(
                f"grasp plan site {plan['grip_site_name']!r} differs from OSC site {initial_site_name!r}"
            )
        initial_pad_midpoint = np.asarray(plan["fingerpad_midpoint_world"], dtype=float).copy()
        initial_gripper_telemetry = _ur5e_gripper_motion_telemetry(
            env, stage="reset"
        )
        target_pad_frame = np.asarray(plan["target_pad_frame_rotation_world"], dtype=float)
        controller = initial_controller
        if not hasattr(controller, "set_goal_update_mode"):
            raise RuntimeError("UR5e OSC controller does not support desired-goal updates")
        controller.set_goal_update_mode("desired")

        # Set the target orientation once. Follow-up zero-rotation commands keep
        # the same desired goal while the OSC controller tracks it.
        alignment_delta = np.asarray(
            plan["current_to_target_grip_rotation_vector_world"], dtype=float
        )
        alignment_steps = 0
        if float(np.linalg.norm(alignment_delta)) > UR5E_ALIGNMENT_TOLERANCE_RAD:
            action = _ur5e_gripper_orientation_action(
                env,
                alignment_delta,
                gripper_command=GRIPPER_OPEN_COMMAND,
            )
            observation = env.step(action)[0]
            alignment_steps = 1

        achieved_alignment_error = float("inf")
        alignment_tracking_error = float("inf")
        for _ in range(UR5E_ALIGNMENT_MAX_STEPS):
            controller, _, _, _, live_site_rotation = _ur5e_controller_reference_pose(env)
            live_geometry = gripper_fingerpad_frame_diagnostics(env)
            live_pad_frame = np.asarray(
                live_geometry["fingerpad_frame_rotation_world"], dtype=float
            )
            frame_error_matrix = target_pad_frame @ live_pad_frame.T
            achieved_alignment_error = float(np.arccos(np.clip(
                (np.trace(frame_error_matrix) - 1.0) * 0.5, -1.0, 1.0
            )))
            goal_matrix = np.asarray(controller.goal_ori, dtype=float)
            goal_error_matrix = goal_matrix @ live_site_rotation.T
            alignment_tracking_error = float(np.arccos(np.clip(
                (np.trace(goal_error_matrix) - 1.0) * 0.5, -1.0, 1.0
            )))
            if achieved_alignment_error <= UR5E_ALIGNMENT_TOLERANCE_RAD:
                break
            action = _ur5e_gripper_orientation_action(
                env,
                np.zeros(3, dtype=float),
                gripper_command=GRIPPER_OPEN_COMMAND,
            )
            observation = env.step(action)[0]
            alignment_steps += 1

        # Position corrections below are recomputed from achieved pose; in
        # achieved mode each delta targets the measured absolute waypoint
        # rather than accumulating onto an older desired position.
        controller.set_goal_update_mode("achieved")
        # Recompute the approach/descent targets after orientation tracking,
        # using the live table, cube collision geom, and both live pad boxes.
        waypoint_plan = gripper_top_down_alignment_plan(env, cube_body_id)
        cube_center = np.asarray(waypoint_plan["cube_geom_position_world"], dtype=float)
        approach_pad_midpoint = np.asarray(
            waypoint_plan["approach_pad_midpoint_world"], dtype=float
        )
        descend_pad_midpoint = np.asarray(
            waypoint_plan["descend_pad_midpoint_world"], dtype=float
        )
        cube_size = np.asarray(waypoint_plan["cube_geom_size_local"], dtype=float)
        position_tolerance = max(1e-4, 0.05 * float(np.min(cube_size)))

        def move_pad_midpoint(
            target: np.ndarray,
            *,
            command: float,
            max_steps: int,
        ) -> tuple[int, float]:
            steps = 0
            error = float("inf")
            for _ in range(max_steps):
                _, _, _, grip_position, _ = _ur5e_controller_reference_pose(env)
                geometry = gripper_fingerpad_frame_diagnostics(env, grip_position)
                current_center = np.asarray(
                    geometry["fingerpad_midpoint_world"], dtype=float
                )
                error = float(np.linalg.norm(np.asarray(target, dtype=float) - current_center))
                if error <= position_tolerance:
                    break
                action = _ur5e_gripper_position_action(
                    env,
                    np.asarray(target, dtype=float),
                    gripper_command=command,
                    orientation_delta_world=np.zeros(3, dtype=float),
                )
                env.step(action)
                steps += 1
            return steps, error

        approach_steps, approach_error = move_pad_midpoint(
            approach_pad_midpoint,
            command=GRIPPER_OPEN_COMMAND,
            max_steps=UR5E_APPROACH_MAX_STEPS,
        )
        descend_steps, descend_error = move_pad_midpoint(
            descend_pad_midpoint,
            command=GRIPPER_OPEN_COMMAND,
            max_steps=UR5E_DESCEND_MAX_STEPS,
        )

        pre_close_gripper_telemetry = _ur5e_gripper_motion_telemetry(
            env, stage="before_close"
        )
        close_steps = 0
        close_trace: list[dict[str, Any]] = []
        close_first_step_telemetry: dict[str, Any] | None = None
        last_close_action: np.ndarray | None = None
        control_frequency_hz = float(getattr(env, "control_freq", 20.0))
        if not np.isfinite(control_frequency_hz) or control_frequency_hz <= 0:
            raise RuntimeError("UR5e Lift environment exposed an invalid control frequency")
        close_step_limit = int(np.ceil(
            UR5E_GRIPPER_CLOSE_TIMEOUT_S * control_frequency_hz
        ))
        contact_state = _ur5e_fingerpad_cube_contacts(env, cube_body_id)
        grasp_predicate = _ur5e_grasp_predicate(env)
        close_actuator_target_error = _ur5e_gripper_actuator_target_error(env)
        for _ in range(close_step_limit):
            if contact_state["both_fingerpads_contacting_cube"] and grasp_predicate:
                break
            if (
                close_steps > 0
                and close_actuator_target_error <= UR5E_GRIPPER_POSITION_TOLERANCE_RAD
            ):
                break
            action = _ur5e_gripper_position_action(
                env,
                cube_center,
                gripper_command=GRIPPER_CLOSE_COMMAND,
                orientation_delta_world=np.zeros(3, dtype=float),
            )
            observation = env.step(action)[0]
            close_steps += 1
            last_close_action = np.asarray(action, dtype=float).copy()
            if close_steps == 1:
                close_first_step_telemetry = _ur5e_gripper_motion_telemetry(
                    env, stage="first_close_step", commanded_action=last_close_action
                )
            contact_state = _ur5e_fingerpad_cube_contacts(env, cube_body_id)
            grasp_predicate = _ur5e_grasp_predicate(env)
            close_actuator_target_error = _ur5e_gripper_actuator_target_error(env)
            if (
                close_steps == 1
                or close_steps % 5 == 0
                or contact_state["both_fingerpads_contacting_cube"]
                or close_actuator_target_error <= UR5E_GRIPPER_POSITION_TOLERANCE_RAD
            ):
                snapshot = _ur5e_close_geometry_snapshot(env, cube_body_id)
                snapshot["step"] = close_steps
                snapshot["actuator_target_error_rad"] = close_actuator_target_error
                snapshot["robosuite_grasp_predicate"] = bool(grasp_predicate)
                close_trace.append(snapshot)

        post_close_gripper_telemetry = _ur5e_gripper_motion_telemetry(
            env, stage="terminal_close_step", commanded_action=last_close_action
        )
        _, _, final_site_name, final_site_position, final_site_rotation = (
            _ur5e_controller_reference_pose(env)
        )
        final_geometry = gripper_fingerpad_frame_diagnostics(env, final_site_position)
        final_cube_position = np.asarray(observation["cube_pos"], dtype=float)
        grasp_acquired = bool(
            contact_state["both_fingerpads_contacting_cube"] and grasp_predicate
        )
        return {
            "robot": "UR5e",
            "gripper": "Robotiq85",
            "method": method_name,
            "seed": int(seed),
            "validation_scope": "matched grasp-acquisition only; no payload shift or lift",
            "grasp_acquired": grasp_acquired,
            "robosuite_grasp_predicate": bool(grasp_predicate),
            **contact_state,
            "initial_cube_position_m": initial_cube_position.tolist(),
            "final_cube_position_m": final_cube_position.tolist(),
            "initial_grip_site_name": initial_site_name,
            "final_grip_site_name": final_site_name,
            "initial_grip_site_position_m": initial_site_position.tolist(),
            "final_grip_site_position_m": final_site_position.tolist(),
            "initial_grip_site_rotation_world": initial_site_rotation.tolist(),
            "final_grip_site_rotation_world": final_site_rotation.tolist(),
            "initial_pad_midpoint_world": initial_pad_midpoint.tolist(),
            "final_pad_midpoint_world": np.asarray(
                final_geometry["fingerpad_midpoint_world"], dtype=float
            ).tolist(),
            "top_down_plan": {
                "table_geom_name": plan["table_geom_name"],
                "cube_geom_name": plan["cube_geom_name"],
                "support_normal_world": plan["support_normal_world"].tolist(),
                "target_opening_axis_world": plan["target_opening_axis_world"].tolist(),
                "target_extension_axis_world": plan["target_extension_axis_world"].tolist(),
                "selected_cube_local_axis_index": plan["selected_cube_local_axis_index"],
                "cube_axis_alignment_abs_dot": plan["cube_axis_alignment_abs_dot"],
                "orientation_correction_angle_rad": plan[
                    "current_to_target_grip_rotation_angle_rad"
                ],
            },
            "alignment_steps": alignment_steps,
            "achieved_pad_alignment_error_rad": achieved_alignment_error,
            "osc_goal_tracking_error_rad": alignment_tracking_error,
            "approach_steps": approach_steps,
            "approach_position_error_m": approach_error,
            "descend_steps": descend_steps,
            "descend_position_error_m": descend_error,
            "close_steps": close_steps,
            "close_step_limit": close_step_limit,
            "close_timeout_s": UR5E_GRIPPER_CLOSE_TIMEOUT_S,
            "close_actuator_target_error_rad": close_actuator_target_error,
            "close_trajectory_diagnostics": close_trace,
            "gripper_motion_telemetry": {
                "reset": initial_gripper_telemetry,
                "before_close": pre_close_gripper_telemetry,
                "first_close_step": close_first_step_telemetry,
                "after_close": post_close_gripper_telemetry,
                "close_pipeline_checkpoints": {
                    "reset": initial_gripper_telemetry,
                    "first_close_step": close_first_step_telemetry,
                    "terminal_close_step": post_close_gripper_telemetry,
                },
            },
            "grasp_waypoints": {
                "approach_pad_midpoint_world": approach_pad_midpoint.tolist(),
                "descend_pad_midpoint_world": descend_pad_midpoint.tolist(),
                "target_left_pad_center_world": waypoint_plan["target_left_pad_center_world"].tolist(),
                "target_right_pad_center_world": waypoint_plan["target_right_pad_center_world"].tolist(),
                "target_pad_center_separation_m": waypoint_plan["target_pad_center_separation_m"],
                "cube_bottom_gap_m": waypoint_plan["cube_bottom_gap_m"],
                "pad_support_clearance_m": waypoint_plan["pad_support_clearance_m"],
            },
            "position_tolerance_m": position_tolerance,
            "simulation_only": True,
            "actuation_authorized": False,
        }
    finally:
        env.close()


def run_ur5e_grasp_validation(
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
) -> dict[str, Any]:
    """Run matched Baseline/Fure UR5e Robotiq85 grasp-acquisition trials."""
    selected_seeds = tuple(int(seed) for seed in seeds)
    if not selected_seeds or len(set(selected_seeds)) != len(selected_seeds):
        raise ValueError("UR5e validation seeds must be non-empty and unique")
    rows: list[dict[str, Any]] = []
    for seed in selected_seeds:
        baseline = run_ur5e_grasp_trial("Baseline", seed)
        fure = run_ur5e_grasp_trial("Fure", seed)
        if not np.allclose(
            baseline["initial_cube_position_m"],
            fure["initial_cube_position_m"],
            rtol=0.0,
            atol=1e-8,
        ):
            raise AssertionError(f"unmatched UR5e cube reset pose for seed {seed}")
        if not np.allclose(
            baseline["initial_grip_site_position_m"],
            fure["initial_grip_site_position_m"],
            rtol=0.0,
            atol=1e-8,
        ):
            raise AssertionError(f"unmatched UR5e grip_site reset pose for seed {seed}")
        rows.extend((baseline, fure))

    aggregates = []
    for method in ("Baseline", "Fure"):
        method_rows = [row for row in rows if row["method"] == method]
        successes = sum(bool(row["grasp_acquired"]) for row in method_rows)
        aggregates.append({
            "robot": "UR5e",
            "gripper": "Robotiq85",
            "method": method,
            "successful_grasps": int(successes),
            "trials": len(method_rows),
            "grasp_success_rate": successes / len(method_rows),
            "both_fingerpad_contact_trials": sum(
                bool(row["both_fingerpads_contacting_cube"]) for row in method_rows
            ),
            "robosuite_predicate_trials": sum(
                bool(row["robosuite_grasp_predicate"]) for row in method_rows
            ),
        })
    return {
        "benchmark": "Fure UR5e Robotiq85 geometry-derived grasp acquisition validation",
        "schema_version": 1,
        "configuration": {
            "robot": "UR5e",
            "gripper": "Robotiq85",
            "seeds": list(selected_seeds),
            "methods": {
                "Baseline": "geometry-derived top-down pose and fixed grasp-acquisition sequence",
                "Fure": "same matched geometry-derived grasp-acquisition prerequisite; no payload adaptation is exercised in this validation",
            },
            "control_frequency_hz": 20,
            "grasp_gate": "both Robotiq fingerpad-to-cube collision contacts AND robosuite _check_grasp predicate",
            "actuation_authorized": False,
            "simulation_only": True,
        },
        "trials": rows,
        "aggregates": aggregates,
        "interpretation_limits": [
            "This validates UR5e / Robotiq85 grasp acquisition only; it does not validate payload-shift recovery, lifting, set-down, or full two-embodiment transfer.",
            "Baseline and Fure intentionally use the same acquisition geometry and sequence so the grasp prerequisite is measured independently of recovery-policy behavior.",
            "All evidence is from robosuite / MuJoCo simulation; no physical robot is connected.",
            "No physical actuation is authorized; actuation_authorized remains false for all trials.",
        ],
        "actuation_authorized": False,
        "simulation_only": True,
    }

def run_benchmark(
    trials_per_case: int = 3,
    *,
    force_cap_n: float = GRIPPER_FORCE_CAP_N,
    cube_sliding_friction: float = FRICTION_AFTER,
    seeds: tuple[int, ...] | list[int] | None = None,
) -> dict[str, Any]:
    """Run matched Panda-only Baseline/Duna trials at one fixed force cap."""
    if trials_per_case < 1:
        raise ValueError("trials_per_case must be at least one")
    if seeds is None:
        selected_seeds = list(DEFAULT_SEEDS[:trials_per_case])
        if trials_per_case > len(selected_seeds):
            selected_seeds.extend(range(100, 100 + trials_per_case - len(selected_seeds)))
    else:
        selected_seeds = [int(seed) for seed in seeds]
        if len(selected_seeds) != trials_per_case:
            raise ValueError("seed count must equal trials_per_case")

    rows: list[dict[str, Any]] = []
    for seed in selected_seeds:
        for method in METHODS:
            rows.append(run_trial(
                "Panda", method, seed,
                gripper_force_cap_n=force_cap_n,
                cube_sliding_friction=cube_sliding_friction,
            ))

    validate_matched_initial_conditions(rows)
    return {
        "benchmark": "Duna Robotics Panda constrained-grip robosuite Lift showdown",
        "schema_version": 3,
        "configuration": {
            "robosuite_environment": "Lift",
            "robots": ["Panda"],
            "methods": {
                "Baseline": "matched grasp and 40 mm pre-perturbation ascent; fixed full-speed continuation without anomaly recovery",
                "Duna": "matched grasp and ascent under a force cap applied before approach; 1 mm slip / 10% symmetric contact-residual trigger; bounded probe; 0.20 s full-close stabilization; 3 mm abort hysteresis; slew-limited lift with per-step contact and actuator monitoring",
            },
            "trials_per_method": len(selected_seeds),
            "seeds": selected_seeds,
            "control_frequency_hz": 20,
            "mass_multiplier": MASS_MULTIPLIER,
            "nominal_cube_mass_before_perturbation_kg": NOMINAL_CUBE_MASS_KG,
            "expected_perturbed_cube_mass_kg": EXPECTED_PERTURBED_MASS_KG,
            "cube_sliding_friction_after_shift": float(cube_sliding_friction),
            "minimum_static_grip_margin_ratio": MIN_STATIC_GRIP_MARGIN_RATIO,
            "minimum_dynamic_grip_margin_ratio": MIN_DYNAMIC_GRIP_MARGIN_RATIO,
            "gravity_m_s2": GRAVITY_M_S2,
            "setdown_action_fraction": SETDOWN_ACTION_FRACTION,
            "setdown_max_steps": SETDOWN_MAX_STEPS,
            "perturbation_checkpoint_height_m": PERTURBATION_CHECKPOINT_M,
            "perturbation_checkpoint_tolerance_m": PERTURBATION_CHECKPOINT_TOLERANCE_M,
            "panda_per_finger_actuator_force_cap_n": float(force_cap_n),
            "friction_probe_duration_s": PROBE_DURATION_S,
            "slip_trigger_threshold_m": SLIP_TRIGGER_M,
            "recovery_abort_slip_threshold_m": RECOVERY_ABORT_SLIP_M,
            "probe_slip_envelope_m": PROBE_SLIP_ENVELOPE_M,
            "contact_ratio_change_trigger_fraction": CONTACT_RATIO_CHANGE_TRIGGER,
            "grip_stabilization_duration_s": GRIP_STABILIZATION_DURATION_S,
            "lift_action_slew_per_step": LIFT_ACTION_SLEW_PER_STEP,
            "lift_height_m": LIFT_HEIGHT_M,
            "baseline_lift_action_fraction": BASELINE_LIFT_ACTION_FRACTION,
            "duna_min_lift_action_fraction": MIN_DUNA_LIFT_ACTION_FRACTION,
            "probe_duration_s": PROBE_DURATION_S,
            "probe_effort_fraction": PROBE_EFFORT_FRACTION,
            "probe_step_height_m": PROBE_STEP_M,
            "probe_mode": "static hold; no commanded displacement",
            "gripper_action_convention": "open=-1.0, close=+1.0",
            "slip_definition": "maximum norm of (cube_position - eef_position) minus its captured post-grasp reference vector, measured from grasp through terminal hold",
            "contact_utilization_definition": "dimensionless inverse of the probe-observed tangential/normal finger-pad/cube contact-wrench ratio; larger values indicate lower measured contact resistance and greater slip susceptibility; it is not a material friction coefficient",
            "recovery_latency_definition": "probe simulation steps divided by 20 Hz; not wall-clock latency",
            "initial_condition_matching": "separate fresh Panda Lift environments with identical explicit seeds; initial cube and EEF positions checked at atol=1e-8 m",
            "force_cap_definition": "MuJoCo actuator_forcerange set to [-14,+14] N for both Panda finger position actuators immediately after reset and before approach; not a calibrated fingertip normal-force measurement",
            "friction_application_definition": "cube collision geom friction set to the candidate coefficient and cube geom priority raised above all other geoms so the configured coefficient governs contact pairs; actual effective contact.friction[0] values are recorded per pair",
            "challenge_timing": "mass/friction intervention is applied after grasp acquisition while the cube remains table-supported, before any lift command",
            "grip_margin_definition": "effective fingerpad/cube sliding-friction coefficient times measured combined pad-normal contact wrench, divided by mass times gravity; first-order MuJoCo Coulomb support proxy, not a calibrated static-friction measurement",
            "acceleration_boundary_definition": "upward acceleration threshold is measured friction support divided by mass minus gravity; time-aligned upward demand is mass times gravity plus measured EEF upward acceleration",
        },
        "trials": rows,
        "aggregates": summarize_trials(rows),
        "interpretation_limits": [
            "This is a robosuite / MuJoCo Panda simulation experiment only; no physical arm is connected.",
            "The stock seed-dependent robosuite cube mass and inertia are normalized to 0.05 kg before grasping in both matched methods; the original model mass and scale factor are logged.",
            "The 4x mass and inertia change from 0.05 kg to 0.20 kg, cube sliding-friction setting, and finger-actuator force limits are simulator model interventions.",
            "The requested 40 mm checkpoint is measured from the post-grasp finger-pad midpoint before the payload/friction/force-cap interventions.",
            "Duna observes the changed contact proxy and begins its bounded probe immediately after the intervention, before additional lift motion; Baseline continues at full normalized action fraction.",
            "The bounded 0.10 s probe is a static hold with two 20 Hz samples; evidence is rejected if either fingerpad loses cube contact, measurements are non-finite, or slip exceeds the explicit 3 mm probe envelope.",
            "The Panda actuator force cap is an actuator-model limit, not a calibrated physical fingertip force or a hardware safety specification.",
            "The configured 0.08 cube sliding-friction value is applied using elevated cube-geom priority; per-contact effective sliding coefficients are logged to avoid MuJoCo's default equal-priority maximum-friction mixing masking the intervention.",
            "The contact-utilization measurement is derived from MuJoCo contact wrenches and is not a calibrated material friction coefficient or physical force/torque sensor reading.",
            "The selected per-finger actuator cap is applied immediately after environment reset, before approach/grasp, and remains active for Baseline and Duna throughout the trial. The bounded probe is simulation-only and holds the current EEF target for 0.10 s with no commanded displacement while sampling contact wrenches. Accepted CURRENT evidence is followed by a 0.20 s in-place stabilization using the existing +1.0 close command within the configured per-finger actuator cap, then a normalized vertical action slew limit of 0.04 per 20 Hz step. The 1 mm threshold triggers recovery; a separate 3 mm slip envelope or pad-contact loss aborts further lift motion and invalidates the cached estimate. READY_FOR_REPLAN is a planning recommendation; actuation_authorized remains false.",
            "The stored contact-friction utilization is a derived inverse contact-wrench-ratio susceptibility index, not a calibrated material coefficient or a direct force sensor measurement.",
            "Duna's utilization-responsive action fraction is an experimental simulated policy, not a validated safety controller or physical grasp-force controller.",
            "All failed grasps, missed checkpoints, failed probes, and failed lifts remain in the trial output and denominators.",
            "No sim-to-real transfer, physical robot performance, safety certification, or unattended hardware operation is claimed.",
        ],
    }


def run_calibration_and_evaluation(
    *,
    calibration_seeds: tuple[int, ...] = CALIBRATION_SEEDS,
    evaluation_seeds: tuple[int, ...] = DEFAULT_SEEDS,
    candidate_frictions: tuple[float, ...] = CANDIDATE_FRICTIONS,
    force_cap_n: float = GRIPPER_FORCE_CAP_N,
) -> dict[str, Any]:
    """Tune on fresh seeds only; held-out seeds run only after a calibration pass."""
    calibration_seeds = tuple(int(seed) for seed in calibration_seeds)
    evaluation_seeds = tuple(int(seed) for seed in evaluation_seeds)
    if not calibration_seeds or not evaluation_seeds:
        raise ValueError("calibration and evaluation seed sets must be non-empty")
    overlap = sorted(set(calibration_seeds) & set(evaluation_seeds))
    if overlap:
        raise ValueError(f"calibration and evaluation seeds overlap: {overlap}")
    if any(seed in {11, 23, 37} for seed in calibration_seeds):
        raise ValueError("held-out seeds 11/23/37 are prohibited in calibration")
    if not candidate_frictions or any(
        not np.isfinite(float(mu)) or float(mu) <= 0 for mu in candidate_frictions
    ):
        raise ValueError("candidate friction coefficients must be finite and positive")

    calibration_candidates: list[dict[str, Any]] = []
    selected_friction: float | None = None
    selected_calibration_rows: list[dict[str, Any]] = []
    for candidate_mu in candidate_frictions:
        candidate_rows = [
            run_trial(
                "Panda", method, seed,
                gripper_force_cap_n=force_cap_n,
                cube_sliding_friction=float(candidate_mu),
            )
            for seed in calibration_seeds
            for method in METHODS
        ]
        validate_matched_initial_conditions(candidate_rows)
        baseline_rows = [row for row in candidate_rows if row["method"] == "Baseline"]
        duna_rows = [row for row in candidate_rows if row["method"] == "Duna"]

        def baseline_crossed_measured_boundary(row: dict[str, Any]) -> bool:
            for point in row.get("post_perturbation_timeline", []):
                support = point.get("friction_support_bound_n")
                demand = point.get("upward_demand_n")
                slip = point.get("slip_since_intervention_m")
                if (
                    support is not None and demand is not None and slip is not None
                    and float(demand) > float(support)
                    and float(slip) >= 0.003
                    and not bool(row.get("task_success"))
                ):
                    return True
            return False

        baseline_breaks = [
            baseline_crossed_measured_boundary(row) for row in baseline_rows
        ]

        def baseline_acceleration_shortfall(row: dict[str, Any]) -> float | None:
            deltas = [
                float(point["upward_eef_acceleration_m_s2"])
                - float(point["upward_acceleration_boundary_m_s2"])
                for point in row.get("post_perturbation_timeline", [])
                if point.get("upward_acceleration_boundary_m_s2") is not None
            ]
            return max(0.0, -max(deltas)) if deltas else None

        acceleration_shortfalls = [
            baseline_acceleration_shortfall(row) for row in baseline_rows
        ]
        duna_probe_margins_sufficient = all(
            row.get("probe_static_grip_margin_ratio") is not None
            and float(row["probe_static_grip_margin_ratio"]) >= MIN_STATIC_GRIP_MARGIN_RATIO
            and row.get("probe_safety_envelope_clear") is True
            for row in duna_rows
        )
        friction_adjustment_allowed = bool(
            duna_probe_margins_sufficient
            and any(
                shortfall is not None
                and 0.0 < shortfall <= FRICTION_TUNING_MAX_ACCEL_SHORTFALL_M_S2
                for shortfall in acceleration_shortfalls
            )
        )
        duna_safe_successes = [
            bool(
                row["task_success"]
                and row["recovery_state"] == RecoveryState.READY_FOR_REPLAN.value
                and row["memory_status_after"] == MemoryStatus.CURRENT.value
                and row["recovery_probe_calls"] == 1
                and row["probe_safety_envelope_clear"] is True
                and row["probe_static_grip_margin_ratio"] is not None
                and row["probe_static_grip_margin_ratio"] >= MIN_STATIC_GRIP_MARGIN_RATIO
                and row["minimum_static_grip_margin_ratio_observed"] is not None
                and row["minimum_static_grip_margin_ratio_observed"] >= MIN_STATIC_GRIP_MARGIN_RATIO
                and not row["prelift_rejected_table_supported"]
                and row["safety_reflex_state"] == "NOT_TRIGGERED"
                and row["actuation_authorized"] is False
            )
            for row in duna_rows
        ]
        candidate_viable = bool(
            all(baseline_breaks)
            and all(duna_safe_successes)
            and all(row["perturbation_applied"] for row in candidate_rows)
        )
        calibration_candidates.append({
            "cube_mass_kg": EXPECTED_PERTURBED_MASS_KG,
            "cube_weight_n": EXPECTED_PERTURBED_MASS_KG * GRAVITY_M_S2,
            "cube_sliding_friction": float(candidate_mu),
            "per_finger_actuator_force_cap_n": float(force_cap_n),
            "baseline_successes": sum(bool(row["task_success"]) for row in baseline_rows),
            "baseline_trials": len(baseline_rows),
            "baseline_crossed_measured_friction_boundary": baseline_breaks,
            "baseline_acceleration_shortfall_m_s2": acceleration_shortfalls,
            "duna_probe_margins_sufficient_for_friction_tuning": duna_probe_margins_sufficient,
            "friction_adjustment_allowed": friction_adjustment_allowed,
            "duna_successes": sum(bool(row["task_success"]) for row in duna_rows),
            "duna_trials": len(duna_rows),
            "duna_safe_success_gate": duna_safe_successes,
            "viable_for_held_out_evaluation": candidate_viable,
            "trials": candidate_rows,
        })
        if candidate_viable:
            selected_friction = float(candidate_mu)
            selected_calibration_rows = candidate_rows
            break
        # Lower friction only when the blind baseline is within 1.0 m/s^2
        # of its measured boundary and Duna's probe already demonstrates the
        # required static margin. A large acceleration deficit or weak Duna
        # probe is a controller/grasp problem, not a reason to reduce friction.
        if not friction_adjustment_allowed:
            break

    evaluation = None
    if selected_friction is not None:
        frozen_configuration = {
            "cube_mass_kg": EXPECTED_PERTURBED_MASS_KG,
            "cube_sliding_friction": selected_friction,
            "per_finger_actuator_force_cap_n": float(force_cap_n),
            "calibration_seeds": list(calibration_seeds),
            "held_out_seeds": list(evaluation_seeds),
        }
        # This is the first point at which held-out seeds are touched.
        evaluation = run_benchmark(
            len(evaluation_seeds),
            force_cap_n=force_cap_n,
            cube_sliding_friction=selected_friction,
            seeds=evaluation_seeds,
        )
        evaluation_note = (
            "Calibration passed. Parameters were frozen before the held-out "
            "evaluation on seeds 11/23/37."
        )
    else:
        frozen_configuration = None
        evaluation_note = (
            "Calibration did not pass. Held-out seeds 11/23/37 were not run "
            "and remain reserved; no configuration was frozen."
        )

    return {
        "benchmark": "Duna Robotics Panda gentle-touch feasibility and set-down reflex",
        "schema_version": 4,
        "configuration": {
            "cube_mass_kg": EXPECTED_PERTURBED_MASS_KG,
            "cube_weight_n": EXPECTED_PERTURBED_MASS_KG * GRAVITY_M_S2,
            "candidate_sliding_friction": [float(mu) for mu in candidate_frictions],
            "per_finger_actuator_force_cap_n": float(force_cap_n),
            "control_frequency_hz": 20,
            "intervention_timing": "after grasp acquisition, while table-supported, before lift",
            "static_grip_margin_gate": MIN_STATIC_GRIP_MARGIN_RATIO,
            "dynamic_grip_margin_gate": MIN_DYNAMIC_GRIP_MARGIN_RATIO,
            "setdown_action_fraction": SETDOWN_ACTION_FRACTION,
            "actuation_authorized": False,
            "simulation_only": True,
        },
        "calibration": {
            "seeds": list(calibration_seeds),
            "held_out_seeds_reserved": list(evaluation_seeds),
            "candidate_results": calibration_candidates,
            "baseline_break_and_duna_success_gate_met": selected_friction is not None,
            "selected_friction_frozen": selected_friction,
            "selected_calibration_trials": selected_calibration_rows,
        },
        "frozen_configuration": frozen_configuration,
        "evaluation": evaluation,
        "evaluation_is_confirmatory": evaluation is not None,
        "evaluation_note": evaluation_note,
        "held_out_seeds_touched_during_calibration": False,
        "actuation_authorized": False,
        "simulation_only": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials-per-case", type=int, default=3)
    parser.add_argument("--force-cap-n", type=float, default=GRIPPER_FORCE_CAP_N)
    parser.add_argument("--calibration-and-evaluation", action="store_true")
    parser.add_argument(
        "--ur5e-grasp-validation",
        action="store_true",
        help="run paired simulation-only UR5e / Robotiq85 grasp-acquisition qualification",
    )
    parser.add_argument("--output", type=Path, default=Path("artifacts/manipulation_showdown.json"))
    args = parser.parse_args()

    if args.ur5e_grasp_validation:
        result = run_ur5e_grasp_validation()
        trial_count = len(result["trials"])
        aggregates = result["aggregates"]
    elif args.calibration_and_evaluation:
        result = run_calibration_and_evaluation()
        calibration_count = sum(
            len(candidate["trials"]) for candidate in result["calibration"]["candidate_results"]
        )
        evaluation_count = (
            len(result["evaluation"]["trials"]) if result["evaluation"] is not None else 0
        )
        trial_count = calibration_count + evaluation_count
        aggregates = (
            result["evaluation"]["aggregates"] if result["evaluation"] is not None else []
        )
    else:
        result = run_benchmark(args.trials_per_case, force_cap_n=args.force_cap_n)
        trial_count = len(result["trials"])
        aggregates = result["aggregates"]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "COMPLETED",
        "output": str(args.output),
        "trial_count": trial_count,
        "aggregates": aggregates,
        "selected_friction_frozen": result["calibration"]["selected_friction_frozen"] if args.calibration_and_evaluation else None,
        "evaluation_is_confirmatory": result.get("evaluation_is_confirmatory") if args.calibration_and_evaluation else None,
        "evaluation_note": result.get("evaluation_note") if args.calibration_and_evaluation else None,
        "simulation_only": True,
        "actuation_authorized": False,
    }, indent=2))
    # Failed manipulations and an unsuccessful calibration gate are measured
    # outcomes, not software-test failures. All per-trial records are retained.


if __name__ == "__main__":
    main()
