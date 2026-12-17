"""Paired, simulation-only robosuite Lift comparison for METIS.

The experiment runs the same seeded Lift initial condition for a fixed-step
baseline and a SimulationRecoveryLoop-enabled METIS policy. A payload-mass
perturbation is applied only after a grasp is confirmed. The METIS recovery
probe is deliberately labelled oracle-backed: it reads the perturbed MuJoCo
body mass with a declared uncertainty model. This isolates recovery-loop and
downstream policy orchestration; it is NOT a sensor-based mass estimator.

No physical robot driver or hardware actuation path exists in this experiment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from metis.memory import MemoryStatus, PhysicalMemoryStore
from metis.benchmarks.manipulation_showdown import (
    relative_slip_distance,
    summarize_trials,
    validate_matched_initial_conditions,
)
from metis.recovery.loop import (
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
PROBE_DURATION_S = 0.5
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


def _position_action(
    env: Any,
    observation: dict[str, Any],
    target_position: np.ndarray,
    *,
    gripper_command: float,
    max_action_fraction: float,
) -> np.ndarray:
    """Build a bounded OSC_POSE delta action plus the default gripper command."""
    action = np.zeros(int(env.action_dim), dtype=float)
    if action.size != 7:
        raise RuntimeError(
            f"expected a 7D OSC_POSE + gripper action for {env.action_dim=}; "
            "inspect the installed robosuite controller configuration"
        )
    eef = np.asarray(observation["robot0_eef_pos"], dtype=float)
    delta = np.asarray(target_position, dtype=float) - eef
    # robosuite's default fixed OSC_POSE maps normalized position inputs to
    # approximately +/- 0.05 m per policy step.
    action[:3] = np.clip(delta / 0.05, -max_action_fraction, max_action_fraction)
    action[3:6] = 0.0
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
    mass_estimate_after: float | None = None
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
            body_id = int(env.cube_body_id)
            mass_before = float(env.sim.model.body_mass[body_id])
            inertia_before = np.asarray(env.sim.model.body_inertia[body_id], dtype=float).copy()
            mass_after = mass_before * MASS_MULTIPLIER
            # Controlled simulator intervention: scale the cube body's mass
            # and inertia together so geometry and center of mass are unchanged.
            env.sim.model.body_mass[body_id] = mass_after
            env.sim.model.body_inertia[body_id] = inertia_before * MASS_MULTIPLIER
            env.sim.forward()
            perturbation_applied = True

            if method == "METIS":
                memory_path = Path(".metis_tmp") / f"memory_{robot}_{seed}.json"
                memory = PhysicalMemoryStore(memory_path)
                object_id = f"lift-cube-{robot}-{seed}"
                memory.add_estimate(
                    object_id=object_id,
                    parameter="mass",
                    value=mass_before,
                    unit="kg",
                    standard_deviation=max(mass_before * 0.02, 1e-6),
                    conditions={"robot": robot, "simulator": "robosuite"},
                    evidence_episode_ids=[f"seed-{seed}-pre-perturbation"],
                    status=MemoryStatus.CURRENT,
                )
                memory.save()
                loop = SimulationRecoveryLoop(
                    memory,
                    target_relative_uncertainty=0.05,
                    simulated_probe_effort_fraction=PROBE_EFFORT_FRACTION,
                    simulated_probe_duration_s=PROBE_DURATION_S,
                    max_probe_attempts=1,
                    execution_mode="simulation",
                )
                event = RecoveryEvent(
                    object_id=object_id,
                    parameter="mass",
                    predicted_value=mass_before,
                    observed_value=mass_after,
                    predicted_std=max(mass_before * 0.02, 1e-6),
                    observation_std=max(mass_after * 0.02, 1e-6),
                    source="simulation",
                )

                def oracle_backed_probe(request: Any) -> ProbeMeasurement:
                    nonlocal observation, total_steps, peak_contact_force
                    nonlocal recovery_steps, recovery_probe_calls
                    recovery_probe_calls += 1
                    hold_steps = max(1, int(round(request.duration_s * 20)))
                    # The bounded re-probe advances the simulator while
                    # holding the already-grasped object; it does not command
                    # any hardware or create a real-world safety parameter.
                    for _ in range(hold_steps):
                        hold = np.zeros(int(env.action_dim), dtype=float)
                        hold[-1] = GRIPPER_CLOSE_COMMAND
                        step(hold)
                        recovery_steps += 1
                    measured_mass = float(env.sim.model.body_mass[body_id])
                    return ProbeMeasurement(
                        value=measured_mass,
                        standard_deviation=max(measured_mass * 0.01, 1e-6),
                        unit="kg",
                        evidence_episode_id=f"oracle-probe-{robot}-{seed}",
                        conditions={
                            "robot": robot,
                            "probe": "bounded simulator hold",
                            "measurement_source": "MuJoCo model oracle",
                        },
                        safety_envelope_clear=True,
                        source="simulation",
                    )

                recovery_decision = loop.recover(event, oracle_backed_probe)
                recovery_state = recovery_decision.state.value
                memory_record = memory.latest(object_id, "mass")
                memory_status_after = memory_record.status.value if memory_record else "MISSING"
                mass_estimate_after = memory_record.value if memory_record else None
                recovery_latency_s = recovery_steps / 20.0
                if recovery_decision.state is not RecoveryState.READY_FOR_REPLAN:
                    failure_reason = (
                        "METIS recovery did not establish CURRENT memory: "
                        + recovery_decision.reason
                    )

            # Downstream policy response: baseline keeps its fixed, fast
            # normalized delta; METIS uses a slower trajectory after its
            # recovery loop returns READY_FOR_REPLAN.
            lift_action_fraction = BASELINE_LIFT_ACTION_FRACTION
            if method == "METIS" and recovery_state == RecoveryState.READY_FOR_REPLAN.value:
                if mass_before is None or mass_estimate_after is None or mass_estimate_after <= 0:
                    failure_reason = "METIS recovery did not provide a valid updated mass estimate"
                else:
                    mass_ratio = mass_estimate_after / mass_before
                    lift_action_fraction = float(np.clip(
                        BASELINE_LIFT_ACTION_FRACTION / mass_ratio,
                        MIN_METIS_LIFT_ACTION_FRACTION,
                        BASELINE_LIFT_ACTION_FRACTION,
                    ))

            if method == "Baseline" or recovery_state == RecoveryState.READY_FOR_REPLAN.value:
                lift_start = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
                lift_target = lift_start + np.array([0.0, 0.0, LIFT_HEIGHT_M])
                action_fraction = lift_action_fraction
                for _ in range(100):
                    eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                    if float(np.linalg.norm(lift_target - eef_now)) <= 0.008:
                        break
                    step(_position_action(
                        env,
                        observation,
                        lift_target,
                        gripper_command=GRIPPER_CLOSE_COMMAND,
                        max_action_fraction=action_fraction,
                    ))
                    object_now = np.asarray(observation["cube_pos"], dtype=float)
                    eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                    max_slip = max(
                        max_slip,
                        relative_slip_distance(grasp_relative, object_now, eef_now),
                    )
                # Hold the terminal pose long enough to distinguish a stable
                # lift from a transient crossing of the task's height threshold.
                hold_pose = np.asarray(observation["robot0_eef_pos"], dtype=float).copy()
                for _ in range(10):
                    step(_position_action(
                        env, observation, hold_pose,
                        gripper_command=GRIPPER_CLOSE_COMMAND, max_action_fraction=0.25
                    ))
                    object_now = np.asarray(observation["cube_pos"], dtype=float)
                    eef_now = np.asarray(observation["robot0_eef_pos"], dtype=float)
                    max_slip = max(
                        max_slip,
                        relative_slip_distance(grasp_relative, object_now, eef_now),
                    )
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
            "mass_estimate_after_kg": mass_estimate_after,
            "probe_measurement_source": (
                "MuJoCo model oracle with 1% declared standard deviation"
                if method == "METIS" and perturbation_applied else "NOT_USED"
            ),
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
        "benchmark": "METIS robosuite closed-loop Lift showdown",
        "schema_version": 1,
        "configuration": {
            "robosuite_environment": "Lift",
            "robots": list(ROBOTS),
            "methods": {
                "Baseline": "closed-loop Cartesian grasp; fixed fast lift trajectory; no anomaly recovery",
                "METIS": (
                    "same grasp; SimulationRecoveryLoop on scripted payload change; "
                    "bounded 0.5 s hold probe; downstream lift delta scales inversely "
                    "with updated mass ratio after CURRENT memory"
                ),
            },
            "trials_per_robot_method": len(seeds),
            "seeds": seeds,
            "control_frequency_hz": 20,
            "mass_multiplier": MASS_MULTIPLIER,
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
        },
        "trials": rows,
        "aggregates": summarize_trials(rows),
        "interpretation_limits": [
            "This is a robosuite / MuJoCo simulation experiment only; no physical arm is connected.",
            "The mass change is an explicit MuJoCo model intervention applied only after the simulator grasp predicate succeeds.",
            "The METIS re-probe reads the MuJoCo body-mass model value with an assumed 1% standard deviation. It is an oracle-backed software orchestration test, not sensor-based mass inference.",
            "METIS's downstream action scaling is a slower simulated Cartesian trajectory; it is not a verified safety controller or physical grasp-force adaptation.",
            "Contact forces are MuJoCo contact-pair forces, not calibrated physical force/torque sensor measurements.",
            "Slip is estimated from object-to-end-effector relative-pose drift; it is not tactile slip classification.",
            "A task success is the robosuite Lift task height predicate after a 10-step terminal hold; no reward-only success inference is used.",
            "All failed grasps and failed lifts remain in the denominator and are included in per-trial output.",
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
