"""Paired, simulation-only robosuite Lift comparison for Duna Robotics.

The experiment gives Baseline and Duna the same seeded initial conditions.
After a simulator-confirmed grasp, both receive a 4x payload-mass change and
a low-friction cube-surface intervention. Duna monitors object-to-EEF slip
and finger-pad contact-wrench ratios, then uses a bounded simulated contact
probe to update a friction proxy before adapting its lift trajectory.

The force-ratio estimate is a simulation contact residual, not a calibrated
material coefficient or a physical force/torque sensor measurement. No
physical robot driver or hardware actuation path exists in this experiment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from duna.adapters.robosuite import (
    gripper_fingerpad_center_offset,
    gripper_fingerpad_alignment_delta,
    gripper_grasp_site_offset,
)
from duna.memory import MemoryStatus, PhysicalMemoryStore
from duna.benchmarks.manipulation_showdown import (
    relative_slip_distance,
    summarize_trials,
    validate_matched_initial_conditions,
    eef_target_for_gripper_site,
    eef_target_for_gripper_pad_center,
    gripper_friction_proxy,
)
from duna.recovery.loop import (
    ProbeMeasurement,
    RecoveryEvent,
    RecoveryState,
    SimulationRecoveryLoop,
)

ROBOTS = ("Panda", "UR5e")
METHODS = ("Baseline", "METIS")
DEFAULT_SEEDS = (11, 23, 37)
MASS_MULTIPLIER = 4.0
PROBE_EFFORT_FRACTION = 0.05
PROBE_DURATION_S = 0.10
FRICTION_AFTER = 0.08
SLIP_TRIGGER_M = 0.003
BASELINE_LIFT_ACTION_FRACTION = 1.0
MIN_METIS_LIFT_ACTION_FRACTION = 0.25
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




def _set_cube_surface_friction(env: Any, sliding_friction: float) -> float:
    """Apply a controlled friction intervention to all cube contact geoms."""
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
    model.geom_friction[geom_ids, 0] = float(sliding_friction)
    env.sim.forward()
    return float(np.mean(original))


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


def _make_env(robot: str, seed: int) -> Any:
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
        has_offscreen_renderer=False,
        use_camera_obs=False,
        use_object_obs=True,
        reward_shaping=True,
        control_freq=20,
        horizon=500,
        seed=int(seed),
        hard_reset=True,
    )


def run_trial(robot: str, method: str, seed: int) -> dict[str, Any]:
    """Run one seeded, closed-loop grasp / perturb / lift trial."""
    import robosuite

    env = _make_env(robot, seed)
    observation: dict[str, Any] | None = None
    total_steps = 0
    peak_contact_force = 0.0
    peak_cube_contact_force = 0.0
    max_slip = 0.0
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
    memory_status_after = "NOT_USED"
    mass_before: float | None = None
    mass_after: float | None = None
    friction_before: float | None = None
    friction_after: float | None = None
    friction_perturbation_applied = False
    friction_proxy_before: float | None = None
    friction_proxy_at_event: float | None = None
    friction_estimate_after: float | None = None
    perturbation_applied = False
    grasp_acquired = False
    lift_completed = False
    failure_reason: str | None = None

    def step(action: np.ndarray) -> None:
        nonlocal observation, total_steps, peak_contact_force, peak_cube_contact_force
        result = env.step(action)
        observation = result[0]
        total_steps += 1
        all_peak, cube_peak = _contact_force_peaks(env, int(env.cube_body_id))
        peak_contact_force = max(peak_contact_force, all_peak)
        peak_cube_contact_force = max(peak_cube_contact_force, cube_peak)

    try:
        observation = env.reset()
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

        if grasp_acquired:
            # Both controllers begin from the same conservative default
            # trajectory; Duna changes it only after valid residual evidence.
            lift_action_fraction = BASELINE_LIFT_ACTION_FRACTION
            body_id = int(env.cube_body_id)
            friction_proxy_before = _gripper_cube_friction_proxy(env, body_id)
            mass_before = float(env.sim.model.body_mass[body_id])
            inertia_before = np.asarray(env.sim.model.body_inertia[body_id], dtype=float).copy()
            mass_after = mass_before * MASS_MULTIPLIER
            # Controlled simulator intervention: scale the cube body's mass
            # and inertia together so geometry and center of mass are unchanged.
            env.sim.model.body_mass[body_id] = mass_after
            env.sim.model.body_inertia[body_id] = inertia_before * MASS_MULTIPLIER
            env.sim.forward()
            perturbation_applied = True

            friction_before = _set_cube_surface_friction(env, FRICTION_AFTER)
            friction_after = FRICTION_AFTER
            friction_perturbation_applied = True

            # Both methods receive the same low-speed diagnostic lift. A
            # physical slip residual is measured before their policies diverge.
            def update_slip() -> None:
                nonlocal max_slip
                object_now = np.asarray(observation["cube_pos"], dtype=float)
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                max_slip = max(
                    max_slip,
                    relative_slip_distance(grasp_relative, object_now, eef_now),
                )

            _, current_pad_offset = gripper_fingerpad_center_offset(
                env, observation["robot0_eef_pos"]
            )
            diagnostic_pad_start = (
                np.asarray(observation["robot0_eef_pos"], dtype=float) + current_pad_offset
            )
            diagnostic_lift_target = diagnostic_pad_start + np.array([0.0, 0.0, 0.02])
            for _ in range(12):
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                current_pad_center = eef_now + live_pad_offset
                if float(np.linalg.norm(diagnostic_lift_target - current_pad_center)) <= 0.002:
                    break
                step(_position_action(
                    env, observation, diagnostic_lift_target,
                    gripper_command=GRIPPER_CLOSE_COMMAND,
                    max_action_fraction=0.35,
                ))
                update_slip()

            friction_proxy_at_event = _gripper_cube_friction_proxy(env, body_id)

            if method == "METIS" and friction_proxy_before is None:
                recovery_state = RecoveryState.INSUFFICIENT_EVIDENCE.value
                memory_status_after = MemoryStatus.STALE.value
                failure_reason = (
                    "Duna recovery failed closed: no pre-intervention finger-pad "
                    "contact-wrench ratio was available to initialize comparable memory"
                )
            elif method == "METIS":
                memory_path = Path(".duna_tmp") / f"memory_{robot}_{seed}.json"
                memory = PhysicalMemoryStore(memory_path)
                object_id = f"lift-cube-{robot}-{seed}"
                memory.add_estimate(
                    object_id=object_id,
                    parameter="contact_friction_utilization",
                    value=max(float(friction_proxy_before), 1e-6),
                    unit="dimensionless",
                    standard_deviation=max(float(friction_proxy_before) * 0.05, 0.01),
                    conditions={
                        "robot": robot,
                        "simulator": "robosuite",
                        "prior_source": "pre-intervention finger-pad/cube contact-wrench ratio",
                    },
                    evidence_episode_ids=[f"seed-{seed}-pre-perturbation"],
                    status=MemoryStatus.CURRENT,
                )
                memory.save()
                loop = SimulationRecoveryLoop(
                    memory,
                    target_relative_uncertainty=0.35,
                    simulated_probe_effort_fraction=PROBE_EFFORT_FRACTION,
                    simulated_probe_duration_s=PROBE_DURATION_S,
                    max_probe_attempts=1,
                    execution_mode="simulation",
                )
                event = RecoveryEvent(
                    object_id=object_id,
                    parameter="contact_friction_utilization",
                    predicted_value=max(float(friction_proxy_before), 1e-6),
                    observed_value=(
                        float(friction_proxy_at_event)
                        if friction_proxy_at_event is not None
                        else max(float(friction_proxy_before), 1e-6)
                    ),
                    predicted_std=max(float(friction_proxy_before) * 0.05, 0.01),
                    observation_std=(
                        max(abs(float(friction_proxy_at_event)) * 0.15, 0.01)
                        if friction_proxy_at_event is not None else 0.05
                    ),
                    slip_detected=max_slip >= SLIP_TRIGGER_M,
                    source="simulation",
                )

                def contact_residual_probe(request: Any) -> ProbeMeasurement:
                    nonlocal recovery_steps, recovery_probe_calls
                    recovery_probe_calls += 1
                    samples: list[float] = []
                    probe_steps = max(1, int(round(request.duration_s * 20)))
                    for probe_index in range(probe_steps):
                        eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                        _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                        current_pad_center = eef_now + live_pad_offset
                        probe_target = current_pad_center + np.array(
                            [0.0, 0.0, 0.0015 * (probe_index + 1)]
                        )
                        step(_position_action(
                            env, observation, probe_target,
                            gripper_command=GRIPPER_CLOSE_COMMAND,
                            max_action_fraction=PROBE_EFFORT_FRACTION,
                        ))
                        recovery_steps += 1
                        update_slip()
                        residual = _gripper_cube_friction_proxy(env, body_id)
                        if residual is not None and np.isfinite(residual):
                            samples.append(float(residual))
                    if samples:
                        estimate = float(np.median(samples))
                        estimate_std = max(float(np.std(samples)), 0.01)
                    else:
                        # No continuing finger-pad contact is insufficient
                        # evidence; do not substitute MuJoCo model ground truth.
                        estimate = 0.0
                        estimate_std = 1.0
                    return ProbeMeasurement(
                        value=estimate,
                        standard_deviation=estimate_std,
                        unit="dimensionless",
                        evidence_episode_id=f"contact-residual-probe-{robot}-{seed}",
                        conditions={
                            "robot": robot,
                            "probe": "bounded 1.5 mm simulated lift increments",
                            "measurement_source": "finger-pad/cube MuJoCo contact-wrench ratio",
                            "sample_count": len(samples),
                        },
                        safety_envelope_clear=True,
                        source="simulation",
                    )

                recovery_decision = loop.recover(event, contact_residual_probe)
                recovery_state = recovery_decision.state.value
                memory_record = memory.latest(object_id, "contact_friction_utilization")
                memory_status_after = memory_record.status.value if memory_record else "MISSING"
                friction_estimate_after = memory_record.value if memory_record else None
                recovery_latency_s = recovery_steps / 20.0
                if recovery_decision.state is RecoveryState.READY_FOR_REPLAN:
                    if friction_estimate_after is None or friction_proxy_before is None:
                        failure_reason = "Duna recovery did not provide an updated contact-friction-utilization estimate"
                    else:
                        ratio = max(friction_estimate_after, 1e-6) / max(friction_proxy_before, 1e-6)
                        lift_action_fraction = float(np.clip(
                            np.sqrt(ratio),
                            MIN_METIS_LIFT_ACTION_FRACTION,
                            BASELINE_LIFT_ACTION_FRACTION,
                        ))
                elif recovery_decision.state is RecoveryState.READY:
                    memory_status_after = MemoryStatus.CURRENT.value
                    friction_estimate_after = float(friction_proxy_before)
                else:
                    failure_reason = (
                        "Duna contact-residual recovery did not establish CURRENT memory: "
                        + recovery_decision.reason
                    )

            if method == "Baseline" or recovery_state in {
                RecoveryState.READY.value,
                RecoveryState.READY_FOR_REPLAN.value,
            }:
                eef_start = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
                _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_start)
                lift_start = eef_start + live_pad_offset
                lift_target = lift_start + np.array([0.0, 0.0, LIFT_HEIGHT_M - 0.02])
                action_fraction = lift_action_fraction
                for _ in range(100):
                    eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                    _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                    current_pad_center = eef_now + live_pad_offset
                    if float(np.linalg.norm(lift_target - current_pad_center)) <= 0.008:
                        break
                    step(_position_action(
                        env,
                        observation,
                        lift_target,
                        gripper_command=GRIPPER_CLOSE_COMMAND,
                        max_action_fraction=action_fraction,
                    ))
                    update_slip()
                # Hold the terminal pose long enough to distinguish a stable
                # lift from a transient crossing of the task's height threshold.
                eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
                _, live_pad_offset = gripper_fingerpad_center_offset(env, eef_now)
                hold_pose = eef_now + live_pad_offset
                for _ in range(10):
                    step(_position_action(
                        env, observation, hold_pose,
                        gripper_command=GRIPPER_CLOSE_COMMAND, max_action_fraction=0.25
                    ))
                    update_slip()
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
            "mass_before_kg": mass_before,
            "mass_after_kg": mass_after,
            "mass_estimate_after_kg": None,
            "friction_before": friction_before,
            "friction_after": friction_after,
            "friction_perturbation_applied": friction_perturbation_applied,
            "contact_friction_utilization_before": friction_proxy_before,
            "contact_friction_utilization_at_event": friction_proxy_at_event,
            "contact_friction_utilization_estimate_after": friction_estimate_after,
            "probe_measurement_source": (
                "MuJoCo finger-pad/cube contact-wrench ratio proxy"
                if method == "METIS" and recovery_probe_calls else "NOT_USED"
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


def run_benchmark(trials_per_case: int = 3) -> dict[str, Any]:
    if trials_per_case < 1:
        raise ValueError("trials_per_case must be at least one")
    seeds = list(DEFAULT_SEEDS[:trials_per_case])
    if trials_per_case > len(seeds):
        seeds.extend(range(100, 100 + trials_per_case - len(seeds)))

    rows: list[dict[str, Any]] = []
    for robot in ROBOTS:
        for seed in seeds:
            # Each method receives a fresh env with the same explicit seed.
            for method in METHODS:
                rows.append(run_trial(robot, method, seed))

    validate_matched_initial_conditions(rows)
    return {
        "benchmark": "Duna Robotics robosuite closed-loop Lift showdown",
        "schema_version": 1,
        "configuration": {
            "robosuite_environment": "Lift",
            "robots": list(ROBOTS),
            "methods": {
                "Baseline": "same gripper-site closed-loop grasp and diagnostic lift; fixed fast lift with no recovery",
                "METIS": (
                    "same initial approach and diagnostic lift; contact-residual/slip-triggered "
                    "SimulationRecoveryLoop; bounded 0.10 s contact-wrench probe; "
                    "downstream lift scaling uses the updated friction proxy"
                ),
            },
            "trials_per_robot_method": len(seeds),
            "seeds": seeds,
            "control_frequency_hz": 20,
            "mass_multiplier": MASS_MULTIPLIER,
            "cube_sliding_friction_after_shift": FRICTION_AFTER,
            "friction_probe_duration_s": PROBE_DURATION_S,
            "slip_trigger_threshold_m": SLIP_TRIGGER_M,
            "lift_height_m": LIFT_HEIGHT_M,
            "baseline_lift_action_fraction": BASELINE_LIFT_ACTION_FRACTION,
            "metis_min_lift_action_fraction": MIN_METIS_LIFT_ACTION_FRACTION,
            "gripper_action_convention": "open=-1.0, close=+1.0",
            "probe_duration_s": PROBE_DURATION_S,
            "probe_effort_fraction": PROBE_EFFORT_FRACTION,
            "slip_definition": (
                "maximum norm of (cube_position - eef_position) minus its captured "
                "post-grasp reference vector, measured during lift and terminal hold"
            ),
            "object_displacement_definition": (
                "Euclidean distance between final and reset cube center positions"
            ),
            "peak_contact_force_definition": (
                "maximum norm of the first three components of MuJoCo contactForce "
                "over all contact pairs and all simulation steps in the trial"
            ),
            "peak_cube_contact_force_definition": (
                "maximum norm of MuJoCo contactForce over contact pairs involving "
                "the cube body; reported separately from all-scene contacts"
            ),
            "controller_input_ref_frame": "world; matches Cartesian deltas generated by the benchmark",
            "recovery_latency_definition": (
                "simulation steps consumed by bounded probe divided by 20 Hz; "
                "not wall-clock latency"
            ),
            "initial_condition_matching": "separate fresh environments, same robot and explicit seed; positions compared at atol=1e-8 m",
            "shared_pre_policy_diagnostic": "both methods perform the same 20 mm low-speed lift after the matched payload/friction intervention",
            "gripper_target_frame": "live midpoint of finger-pad collision geoms with UR5e-only world-axis alignment from live opening and extension vectors",
        },
        "trials": rows,
        "aggregates": summarize_trials(rows),
        "interpretation_limits": [
            "This is a robosuite / MuJoCo simulation experiment only; no physical arm is connected.",
            "The mass change is an explicit MuJoCo model intervention applied only after the simulator grasp predicate succeeds.",
            "The payload and cube sliding-friction changes are explicit MuJoCo model interventions applied only after the simulator grasp predicate succeeds.",
            "Cartesian grasp, probe, and lift targets use the live midpoint of the finger-pad collision geoms; the gripper grip_site is retained as a separate actuation-reference diagnostic.",
            "UR5e receives a bounded pre-grasp orientation alignment computed from live finger-pad geometry. The same correction is applied to Baseline and METIS, with up to 40 small OSC increments and its residual logged; this correction remains under evaluation.",
            "The METIS prior and re-probe estimate the same tangential/normal finger-pad contact-wrench utilization ratio, measured before and after the intervention. This is not the cube's material friction coefficient, nor a calibrated physical force/torque sensor measurement.",
            "METIS's downstream action scaling is a slower simulated Cartesian trajectory based on the contact proxy; it is not a verified safety controller or physical grasp-force adaptation.",
            "Contact forces are MuJoCo contact-pair forces, not calibrated physical force/torque sensor measurements.",
            "Slip is estimated from object-to-end-effector relative-pose drift; it is not tactile slip classification.",
            "A task success is the robosuite Lift task height predicate after a 10-step terminal hold; no reward-only success inference is used.",
            "All failed grasps and failed lifts remain in the denominator and are included in per-trial output.",
            "This run uses the combined payload plus low-friction perturbation requested as an alternative to a fragile-object damage regime; deformable-object crushing and calibrated gripper-force limits are not modeled.",
            "No sim-to-real transfer, safety certification, or unattended hardware operation is claimed.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials-per-case", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("artifacts/manipulation_showdown.json"))
    args = parser.parse_args()

    result = run_benchmark(args.trials_per_case)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "COMPLETED",
        "output": str(args.output),
        "trial_count": len(result["trials"]),
        "aggregates": result["aggregates"],
        "all_initial_conditions_matched": True,
        "limitations": result["interpretation_limits"],
    }, indent=2))
    # A failed task is a measured outcome, not a software-test failure. This
    # command exits successfully when the experiment executed and logged it.


if __name__ == "__main__":
    main()
