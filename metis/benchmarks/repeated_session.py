"""Repeated-session MuJoCo benchmark for METIS physical memory.

This is a controlled one-dimensional, gravity-free, contact-free simulation.
It tests mass-memory reuse and a simple residual gate; it is not a robot-arm,
vision, friction, or sim-to-real experiment.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from statistics import mean, median

import mujoco
import numpy as np

from metis.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor


@dataclass(frozen=True)
class ProbeResult:
    estimated_mass_kg: float
    mass_std_kg: float
    acceleration_m_s2: float
    samples: int


def simulate_mass_probe(
    mass_kg: float,
    *,
    seed: int,
    position_noise_std_m: float = 1e-5,
    force_n: float = 0.30,
    timestep_s: float = 0.002,
    duration_s: float = 0.25,
) -> ProbeResult:
    """Apply a known constant force to a free MuJoCo body and infer its mass."""
    if mass_kg <= 0 or force_n <= 0 or timestep_s <= 0 or duration_s <= 0:
        raise ValueError("mass, force, timestep, and duration must be positive")
    if position_noise_std_m < 0:
        raise ValueError("position_noise_std_m must be non-negative")

    xml = f"""
    <mujoco model="metis_mass_probe">
      <option timestep="{timestep_s}" gravity="0 0 0" integrator="RK4"/>
      <worldbody>
        <body name="object" pos="0 0 0">
          <freejoint name="object_free"/>
          <geom name="object_geom" type="box" size="0.05 0.05 0.05"
                mass="{mass_kg}" contype="0" conaffinity="0"/>
        </body>
      </worldbody>
    </mujoco>
    """
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "object")
    if body_id < 0:
        raise RuntimeError("MuJoCo failed to create the probe body")

    step_count = int(round(duration_s / timestep_s))
    times = np.arange(step_count + 1, dtype=float) * timestep_s
    positions = np.empty(step_count + 1, dtype=float)
    positions[0] = data.xpos[body_id, 0]

    applied_wrench = np.array([force_n, 0.0, 0.0, 0.0, 0.0, 0.0])
    for index in range(1, step_count + 1):
        data.xfrc_applied[body_id, :] = applied_wrench
        mujoco.mj_step(model, data)
        positions[index] = data.xpos[body_id, 0]

    rng = np.random.default_rng(seed)
    measured_positions = positions + rng.normal(
        0.0, position_noise_std_m, size=positions.shape
    )
    centered_time = times - times.mean()
    design = np.column_stack(
        [centered_time**2, centered_time, np.ones_like(centered_time)]
    )
    coefficients, _, rank, _ = np.linalg.lstsq(design, measured_positions, rcond=None)
    acceleration = float(2.0 * coefficients[0])
    if rank != 3 or not np.isfinite(acceleration) or acceleration <= 0:
        raise RuntimeError("invalid acceleration estimate; probe is not identifiable")

    # Propagate the known injected Gaussian position-noise variance through
    # the quadratic least-squares fit and m=F/a. In hardware this noise model
    # would need calibration rather than being read from simulator settings.
    coefficient_covariance = (position_noise_std_m**2) * np.linalg.inv(design.T @ design)
    acceleration_std = 2.0 * float(np.sqrt(max(coefficient_covariance[0, 0], 0.0)))
    mass_estimate = float(force_n / acceleration)
    mass_std = abs(force_n / (acceleration**2)) * acceleration_std
    return ProbeResult(
        estimated_mass_kg=mass_estimate,
        mass_std_kg=float(mass_std),
        acceleration_m_s2=acceleration,
        samples=len(times),
    )


def _probe_mean(
    true_mass_kg: float,
    *,
    seed: int,
    count: int,
    noise_std_m: float,
) -> list[ProbeResult]:
    return [
        simulate_mass_probe(
            true_mass_kg,
            seed=seed + offset,
            position_noise_std_m=noise_std_m,
        )
        for offset in range(count)
    ]


def _combine_probe_estimates(probes: list[ProbeResult]) -> tuple[float, float]:
    """Return the mean estimate and propagated standard error of that mean."""
    if not probes:
        raise ValueError("at least one probe is required")
    estimate = mean(probe.estimated_mass_kg for probe in probes)
    standard_error = float(
        np.sqrt(sum(probe.mass_std_kg**2 for probe in probes)) / len(probes)
    )
    return float(estimate), standard_error


def _relative_error_percent(estimate: float, truth: float) -> float:
    return abs(estimate - truth) / truth * 100.0


def run_benchmark(
    *,
    trials: int = 30,
    seed: int = 20261217,
    noise_std_m: float = 1e-5,
    change_threshold_sigma: float = 3.0,
) -> dict:
    """Compare cold-start, blind-memory, and validated memory over four sessions."""
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if change_threshold_sigma <= 0:
        raise ValueError("change_threshold_sigma must be positive")

    initial_mass = 15.0
    changed_mass = 22.5  # Deliberate +50% change at the same object identity.
    session_truths = [initial_mass, initial_mass, changed_mass, changed_mass]
    session_names = ["A_initial", "B_unchanged", "C_changed", "D_unchanged_after_update"]
    monitor = ResidualChangeMonitor(threshold_sigma=change_threshold_sigma)

    errors = {
        "cold_start": [[] for _ in session_truths],
        "blind_memory": [[] for _ in session_truths],
        "metis_memory": [[] for _ in session_truths],
    }
    costs = {name: [] for name in errors}
    false_stale = 0
    unchanged_opportunities = 0
    detected_changes = 0
    changed_opportunities = 0
    detection_residuals: list[float] = []
    normalized_residuals: list[float] = []
    insufficient_evidence_count = 0
    validation_probe_counts = {name: [] for name in session_names[1:]}
    max_validation_probes = 5
    target_relative_uncertainty = 0.05

    for trial in range(trials):
        trial_seed = seed + trial * 100_000

        # Baseline 1: estimate from scratch in every session, using 3 probes.
        cold_trial_cost = 0
        for session_index, truth in enumerate(session_truths):
            probe_results = _probe_mean(
                truth,
                seed=trial_seed + session_index * 1_000,
                count=3,
                noise_std_m=noise_std_m,
            )
            estimate = mean(p.estimated_mass_kg for p in probe_results)
            errors["cold_start"][session_index].append(
                _relative_error_percent(estimate, truth)
            )
            cold_trial_cost += 3
        costs["cold_start"].append(cold_trial_cost)

        # Baseline 2: retain the first estimate forever and never validate it.
        initial_probes = _probe_mean(
            initial_mass,
            seed=trial_seed + 20_000,
            count=3,
            noise_std_m=noise_std_m,
        )
        blind_estimate = mean(p.estimated_mass_kg for p in initial_probes)
        costs["blind_memory"].append(3)
        for session_index, truth in enumerate(session_truths):
            errors["blind_memory"][session_index].append(
                _relative_error_percent(blind_estimate, truth)
            )

        # METIS: initialize memory; validate with one probe on later sessions.
        memory_path = Path(f"/tmp/metis-memory-benchmark-{trial_seed}.json")
        store = PhysicalMemoryStore(memory_path)
        initial_results = _probe_mean(
            initial_mass,
            seed=trial_seed + 30_000,
            count=3,
            noise_std_m=noise_std_m,
        )
        metis_estimate, metis_standard_error = _combine_probe_estimates(initial_results)
        record = store.add_estimate(
            object_id="object-001",
            parameter="mass",
            value=metis_estimate,
            unit="kg",
            standard_deviation=metis_standard_error,
            conditions={"simulator": "MuJoCo", "gravity": "zero", "contact": "disabled"},
            evidence_episode_ids=[f"{trial_seed}-A-{i}" for i in range(3)],
            status=MemoryStatus.CURRENT,
        )
        store.save()
        store = PhysicalMemoryStore.load(memory_path)
        record = store.latest("object-001", "mass")
        assert record is not None
        metis_trial_cost = 3
        errors["metis_memory"][0].append(
            _relative_error_percent(metis_estimate, initial_mass)
        )

        for session_index in range(1, len(session_truths)):
            # Reload persisted memory at each session boundary.
            store = PhysicalMemoryStore.load(memory_path)
            record = store.latest("object-001", "mass")
            if record is None:
                raise RuntimeError("persisted METIS memory unexpectedly missing")
            truth = session_truths[session_index]

            # Validation is sequential. High observation uncertainty triggers
            # more probes rather than a premature CURRENT classification.
            validation_probes: list[ProbeResult] = []
            assessment = None
            validation_estimate = record.value
            validation_standard_error = record.standard_deviation
            confirmed_current = False

            for validation_index in range(max_validation_probes):
                probe = simulate_mass_probe(
                    truth,
                    seed=trial_seed + 30_000 + session_index * 1_000 + validation_index,
                    position_noise_std_m=noise_std_m,
                )
                validation_probes.append(probe)
                validation_estimate, validation_standard_error = _combine_probe_estimates(
                    validation_probes
                )
                assessment = monitor.assess(
                    predicted_value=record.value,
                    observed_value=validation_estimate,
                    predicted_std=record.standard_deviation,
                    observation_std=validation_standard_error,
                )
                if assessment.stale:
                    break
                relative_validation_uncertainty = validation_standard_error / max(
                    abs(validation_estimate), 1e-12
                )
                if relative_validation_uncertainty <= target_relative_uncertainty:
                    confirmed_current = True
                    break

            if assessment is None:
                raise RuntimeError("validation did not produce an assessment")

            relative_shift = abs(validation_estimate - record.value) / max(
                abs(record.value), 1e-12
            )
            changed = assessment.stale
            normalized_residuals.append(assessment.normalized_residual)
            detection_residuals.append(relative_shift * 100.0)
            validation_probe_counts[session_names[session_index]].append(
                len(validation_probes)
            )

            if session_index in (1, 3):
                unchanged_opportunities += 1
                false_stale += int(changed)
            else:
                changed_opportunities += 1
                detected_changes += int(changed)

            if changed:
                store.set_latest_status("object-001", "mass", MemoryStatus.STALE)
                # Keep validation evidence and gather enough observations for
                # a three-probe refreshed estimate.
                extra_count = max(0, 3 - len(validation_probes))
                if extra_count:
                    extra = _probe_mean(
                        truth,
                        seed=trial_seed + 40_000 + session_index * 1_000,
                        count=extra_count,
                        noise_std_m=noise_std_m,
                    )
                    validation_probes.extend(extra)
                metis_estimate, metis_standard_error = _combine_probe_estimates(
                    validation_probes
                )
                record = store.add_estimate(
                    object_id="object-001",
                    parameter="mass",
                    value=metis_estimate,
                    unit="kg",
                    standard_deviation=metis_standard_error,
                    conditions={"simulator": "MuJoCo", "gravity": "zero", "contact": "disabled"},
                    evidence_episode_ids=[
                        f"{trial_seed}-{session_index}-{i}"
                        for i in range(len(validation_probes))
                    ],
                    status=MemoryStatus.CURRENT,
                )
                store.save()
                metis_trial_cost += len(validation_probes)
            elif confirmed_current:
                store.set_latest_status("object-001", "mass", MemoryStatus.CURRENT)
                store.save()
                metis_trial_cost += len(validation_probes)
            else:
                # Do not silently reuse a model when five probes still cannot
                # establish adequate precision or detect a change.
                store.set_latest_status(
                    "object-001", "mass", MemoryStatus.INSUFFICIENT_EVIDENCE
                )
                store.save()
                insufficient_evidence_count += 1
                metis_trial_cost += len(validation_probes)

            errors["metis_memory"][session_index].append(
                _relative_error_percent(record.value, truth)
            )
        costs["metis_memory"].append(metis_trial_cost)
        try:
            memory_path.unlink()
        except FileNotFoundError:
            pass

    summary = {}
    for baseline, session_errors in errors.items():
        flattened = [value for group in session_errors for value in group]
        summary[baseline] = {
            "mean_probe_interactions_per_four_sessions": float(mean(costs[baseline])),
            "median_abs_relative_error_percent_by_session": {
                session_names[index]: float(median(values))
                for index, values in enumerate(session_errors)
            },
            "mean_abs_relative_error_percent_all_sessions": float(mean(flattened)),
            "sessions_with_error_at_or_below_5_percent": int(
                sum(value <= 5.0 for value in flattened)
            ),
            "total_session_observations": len(flattened),
        }

    return {
        "benchmark": "METIS repeated-session physical-memory baseline v0.3",
        "seed": seed,
        "trials": trials,
        "session_truth_masses_kg": dict(zip(session_names, session_truths)),
        "configuration": {
            "simulator": f"MuJoCo {mujoco.__version__}",
            "model": "one free rigid body; 1D constant force; gravity=0; contacts disabled",
            "force_n": 0.30,
            "timestep_s": 0.002,
            "probe_duration_s": 0.25,
            "position_noise_std_m": noise_std_m,
            "cold_start_probes_per_session": 3,
            "initial_memory_probes": 3,
            "validation_probes_per_reuse_session": 1,
            "change_threshold_sigma": change_threshold_sigma,
            "max_validation_probes_per_reuse_session": max_validation_probes,
            "target_relative_validation_uncertainty": target_relative_uncertainty,
            "uncertainty_method": "propagated known injected Gaussian position-noise variance through quadratic OLS covariance and m=F/a",
            "changed_mass_fraction": 0.50,
        },
        "change_monitor": {
            "false_stale_rate": false_stale / max(unchanged_opportunities, 1),
            "false_stale_count": false_stale,
            "unchanged_session_opportunities": unchanged_opportunities,
            "change_detection_recall": detected_changes / max(changed_opportunities, 1),
            "detected_changes": detected_changes,
            "changed_session_opportunities": changed_opportunities,
            "median_validation_shift_percent": float(median(detection_residuals)),
            "median_normalized_residual": float(median(normalized_residuals)),
            "insufficient_evidence_sessions": insufficient_evidence_count,
            "mean_validation_probes_by_session": {
                name: float(mean(values)) for name, values in validation_probe_counts.items()
            },
        },
        "baselines": summary,
        "interpretation_limits": [
            "Simulation only; no physical robot, camera, tactile sensor, or sim-to-real transfer.",
            "Gravity-free and contact-free single-body dynamics.",
            "Known applied force; mass is the only changing physical parameter.",
            "The residual monitor uses the known injected Gaussian position-noise level for uncertainty propagation; real sensors would require independent noise calibration.",
            "Interaction counts are simulated probe episodes, not robot cycles, wall-clock latency, or monetary savings.",
            "The benchmark tests a narrow repeated-session hypothesis and does not establish novelty.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--noise-std-m", type=float, default=1e-5)
    parser.add_argument("--output", type=Path, default=Path("artifacts/repeated_session.json"))
    args = parser.parse_args()

    results = run_benchmark(
        trials=args.trials,
        seed=args.seed,
        noise_std_m=args.noise_std_m,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
