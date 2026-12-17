"""Adaptive repeated-session MuJoCo benchmark for METIS physical memory.

The experiment is intentionally limited to a single free body with known
constant force, zero gravity, and contacts disabled. The adaptive design
selects an observation window from a calibrated simulation noise level and a
declared upper mass envelope; it does not use simulator ground truth to choose
the observation duration.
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
    duration_s: float


def simulate_mass_probe(
    mass_kg: float,
    *,
    seed: int,
    position_noise_std_m: float = 1e-5,
    force_n: float = 0.30,
    timestep_s: float = 0.002,
    duration_s: float = 0.25,
) -> ProbeResult:
    """Apply known constant force to a free MuJoCo body and infer its mass."""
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

    coefficient_covariance = (position_noise_std_m**2) * np.linalg.inv(design.T @ design)
    acceleration_std = 2.0 * float(np.sqrt(max(coefficient_covariance[0, 0], 0.0)))
    estimate = float(force_n / acceleration)
    estimate_std = abs(force_n / (acceleration**2)) * acceleration_std
    return ProbeResult(
        estimated_mass_kg=estimate,
        mass_std_kg=float(estimate_std),
        acceleration_m_s2=acceleration,
        samples=len(times),
        duration_s=float(duration_s),
    )


def predicted_relative_mass_std(
    *,
    mass_kg: float,
    position_noise_std_m: float,
    force_n: float = 0.30,
    timestep_s: float = 0.002,
    duration_s: float,
) -> float:
    """Predict relative mass standard deviation from the OLS noise model."""
    if mass_kg <= 0 or force_n <= 0 or timestep_s <= 0 or duration_s <= 0:
        raise ValueError("mass, force, timestep, and duration must be positive")
    if position_noise_std_m < 0:
        raise ValueError("position_noise_std_m must be non-negative")
    steps = int(round(duration_s / timestep_s))
    times = np.arange(steps + 1, dtype=float) * timestep_s
    centered = times - times.mean()
    design = np.column_stack([centered**2, centered, np.ones_like(centered)])
    covariance = (position_noise_std_m**2) * np.linalg.inv(design.T @ design)
    acceleration_std = 2.0 * float(np.sqrt(max(covariance[0, 0], 0.0)))
    nominal_acceleration = force_n / mass_kg
    return float(acceleration_std / nominal_acceleration)


def select_probe_duration(
    *,
    calibrated_position_noise_std_m: float,
    mass_upper_bound_kg: float,
    target_relative_uncertainty: float = 0.05,
    candidate_durations_s: tuple[float, ...] = (0.25, 0.5, 0.75, 1.0),
    force_n: float = 0.30,
    timestep_s: float = 0.002,
) -> float:
    """Choose the shortest observation window meeting the uncertainty target.

    The mass upper bound is a declared operating-envelope parameter, not
    simulator ground truth. The noise standard deviation must come from a
    calibrated observation model. Failure to meet the target raises explicitly.
    """
    if not 0 < target_relative_uncertainty < 1:
        raise ValueError("target_relative_uncertainty must be between zero and one")
    if not candidate_durations_s:
        raise ValueError("at least one candidate duration is required")
    for duration in sorted(candidate_durations_s):
        relative_std = predicted_relative_mass_std(
            mass_kg=mass_upper_bound_kg,
            position_noise_std_m=calibrated_position_noise_std_m,
            force_n=force_n,
            timestep_s=timestep_s,
            duration_s=duration,
        )
        if relative_std <= target_relative_uncertainty:
            return float(duration)
    raise ValueError(
        "no candidate probe duration meets the declared uncertainty target; "
        "retain INSUFFICIENT_EVIDENCE and revise the experiment envelope"
    )


def _probe_mean(
    true_mass_kg: float,
    *,
    seed: int,
    count: int,
    noise_std_m: float,
    duration_s: float = 0.25,
) -> list[ProbeResult]:
    return [
        simulate_mass_probe(
            true_mass_kg,
            seed=seed + offset,
            position_noise_std_m=noise_std_m,
            duration_s=duration_s,
        )
        for offset in range(count)
    ]


def _combine_probe_estimates(probes: list[ProbeResult]) -> tuple[float, float]:
    """Combine independent estimates by inverse-variance weighting."""
    if not probes:
        raise ValueError("at least one probe is required")
    variances = np.array([max(probe.mass_std_kg**2, 1e-24) for probe in probes])
    weights = 1.0 / variances
    estimates = np.array([probe.estimated_mass_kg for probe in probes])
    combined = float(np.sum(weights * estimates) / np.sum(weights))
    combined_std = float(np.sqrt(1.0 / np.sum(weights)))
    return combined, combined_std


def _combine_prior_and_probe(
    prior_value: float,
    prior_std: float,
    probe: ProbeResult,
) -> tuple[float, float]:
    prior_var = max(prior_std**2, 1e-24)
    probe_var = max(probe.mass_std_kg**2, 1e-24)
    prior_weight, probe_weight = 1.0 / prior_var, 1.0 / probe_var
    value = (prior_weight * prior_value + probe_weight * probe.estimated_mass_kg) / (
        prior_weight + probe_weight
    )
    return float(value), float(np.sqrt(1.0 / (prior_weight + probe_weight)))


def _relative_error_percent(estimate: float, truth: float) -> float:
    return abs(estimate - truth) / truth * 100.0


def run_benchmark(
    *,
    trials: int = 30,
    seed: int = 20261217,
    noise_std_m: float = 1e-5,
    change_threshold_sigma: float = 3.0,
    mass_upper_bound_kg: float = 25.0,
    target_relative_uncertainty: float = 0.05,
) -> dict:
    """Compare cold-start, blind memory, and adaptive PME over four sessions."""
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if change_threshold_sigma <= 0:
        raise ValueError("change_threshold_sigma must be positive")

    initial_mass, changed_mass = 15.0, 22.5
    truths = [initial_mass, initial_mass, changed_mass, changed_mass]
    names = ["A_initial", "B_unchanged", "C_changed", "D_unchanged_after_update"]
    monitor = ResidualChangeMonitor(threshold_sigma=change_threshold_sigma)
    adaptive_duration = select_probe_duration(
        calibrated_position_noise_std_m=noise_std_m,
        mass_upper_bound_kg=mass_upper_bound_kg,
        target_relative_uncertainty=target_relative_uncertainty,
    )

    errors = {key: [[] for _ in truths] for key in ("cold_start", "blind_memory", "metis_memory")}
    probe_episodes = {key: [] for key in errors}
    probe_seconds = {key: [] for key in errors}
    stale_events = unchanged_checks = detected_changes = changed_checks = 0
    validation_residuals: list[float] = []

    for trial in range(trials):
        trial_seed = seed + trial * 100_000

        # Baseline A: three short independent experiments every session.
        cold_errors = []
        for session_index, truth in enumerate(truths):
            probes = _probe_mean(
                truth,
                seed=trial_seed + session_index * 1_000,
                count=3,
                noise_std_m=noise_std_m,
                duration_s=0.25,
            )
            estimate, _ = _combine_probe_estimates(probes)
            errors["cold_start"][session_index].append(_relative_error_percent(estimate, truth))
            cold_errors.extend(probes)
        probe_episodes["cold_start"].append(12)
        probe_seconds["cold_start"].append(sum(probe.duration_s for probe in cold_errors))

        # METIS starts with one experiment designed for the calibrated noise
        # and declared operating envelope. Blind memory shares this same seed
        # estimate but never validates it.
        memory_path = Path(f"/tmp/metis-pme-v04-{trial_seed}.json")
        store = PhysicalMemoryStore(memory_path)
        initial_probe = simulate_mass_probe(
            initial_mass,
            seed=trial_seed + 20_000,
            position_noise_std_m=noise_std_m,
            duration_s=adaptive_duration,
        )
        store.add_estimate(
            object_id="object-001",
            parameter="mass",
            value=initial_probe.estimated_mass_kg,
            unit="kg",
            standard_deviation=initial_probe.mass_std_kg,
            conditions={
                "simulator": f"MuJoCo {mujoco.__version__}",
                "gravity": "zero",
                "contact": "disabled",
                "probe_duration_s": adaptive_duration,
                "position_noise_std_m": noise_std_m,
            },
            evidence_episode_ids=[f"{trial_seed}-A-0"],
            status=MemoryStatus.CURRENT,
        )
        store.save()
        store = PhysicalMemoryStore.load(memory_path)
        record = store.latest("object-001", "mass")
        if record is None:
            raise RuntimeError("initial METIS physical memory did not persist")

        errors["metis_memory"][0].append(
            _relative_error_percent(record.value, initial_mass)
        )
        probe_episodes["metis_memory"].append(1)
        probe_seconds["metis_memory"].append(adaptive_duration)

        # Blind-memory baseline never checks whether the old estimate is stale.
        for session_index, truth in enumerate(truths):
            errors["blind_memory"][session_index].append(
                _relative_error_percent(record.value, truth)
            )
        probe_episodes["blind_memory"].append(1)
        probe_seconds["blind_memory"].append(adaptive_duration)

        metis_probe_count = 1
        metis_probe_time = adaptive_duration

        for session_index in range(1, len(truths)):
            store = PhysicalMemoryStore.load(memory_path)
            record = store.latest("object-001", "mass")
            if record is None:
                raise RuntimeError("persisted METIS memory unexpectedly missing")
            validation = simulate_mass_probe(
                truths[session_index],
                seed=trial_seed + 30_000 + session_index * 1_000,
                position_noise_std_m=noise_std_m,
                duration_s=adaptive_duration,
            )
            assessment = monitor.assess(
                predicted_value=record.value,
                observed_value=validation.estimated_mass_kg,
                predicted_std=record.standard_deviation,
                observation_std=validation.mass_std_kg,
            )
            validation_residuals.append(assessment.normalized_residual)

            if session_index in (1, 3):
                unchanged_checks += 1
                stale_events += int(assessment.stale)
            else:
                changed_checks += 1
                detected_changes += int(assessment.stale)

            if assessment.stale:
                store.set_latest_status("object-001", "mass", MemoryStatus.STALE)
                # The validation experiment is the low-energy re-identification
                # evidence; do not discard it and repeat an identical short probe.
                updated_value = validation.estimated_mass_kg
                updated_std = validation.mass_std_kg
                evidence_ids = (f"{trial_seed}-{session_index}-validation",)
            else:
                updated_value, updated_std = _combine_prior_and_probe(
                    record.value, record.standard_deviation, validation
                )
                evidence_ids = record.evidence_episode_ids + (
                    f"{trial_seed}-{session_index}-validation",
                )

            relative_uncertainty = updated_std / max(abs(updated_value), 1e-12)
            updated_status = (
                MemoryStatus.CURRENT
                if relative_uncertainty <= target_relative_uncertainty
                else MemoryStatus.INSUFFICIENT_EVIDENCE
            )
            store.add_estimate(
                object_id="object-001",
                parameter="mass",
                value=updated_value,
                unit="kg",
                standard_deviation=updated_std,
                conditions={
                    "simulator": f"MuJoCo {mujoco.__version__}",
                    "gravity": "zero",
                    "contact": "disabled",
                    "probe_duration_s": adaptive_duration,
                    "position_noise_std_m": noise_std_m,
                },
                evidence_episode_ids=evidence_ids,
                status=updated_status,
            )
            store.save()
            record = store.latest("object-001", "mass")
            if record is None:
                raise RuntimeError("updated METIS physical memory did not persist")
            errors["metis_memory"][session_index].append(
                _relative_error_percent(record.value, truths[session_index])
            )
            metis_probe_count += 1
            metis_probe_time += adaptive_duration

        probe_episodes["metis_memory"].append(metis_probe_count)
        probe_seconds["metis_memory"].append(metis_probe_time)
        try:
            memory_path.unlink()
        except FileNotFoundError:
            pass

    summaries = {}
    for baseline, session_errors in errors.items():
        flat = [value for group in session_errors for value in group]
        summaries[baseline] = {
            "mean_probe_episodes_per_four_sessions": float(mean(probe_episodes[baseline])),
            "mean_probe_seconds_per_four_sessions": float(mean(probe_seconds[baseline])),
            "mean_absolute_relative_error_percent": float(mean(flat)),
            "median_absolute_relative_error_percent_by_session": {
                names[index]: float(median(values))
                for index, values in enumerate(session_errors)
            },
            "session_observations_with_error_at_or_below_5_percent": int(
                sum(value <= 5.0 for value in flat)
            ),
            "total_session_observations": len(flat),
        }

    return {
        "benchmark": "METIS PME v0.4 adaptive repeated-session benchmark",
        "seed": seed,
        "trials": trials,
        "session_truth_masses_kg": dict(zip(names, truths)),
        "configuration": {
            "simulator": f"MuJoCo {mujoco.__version__}",
            "model": "one free rigid body; one-dimensional constant force; gravity=0; contacts disabled",
            "force_n": 0.30,
            "timestep_s": 0.002,
            "cold_start_probe_duration_s": 0.25,
            "adaptive_probe_duration_s": adaptive_duration,
            "position_noise_std_m": noise_std_m,
            "mass_upper_bound_kg": mass_upper_bound_kg,
            "target_relative_uncertainty": target_relative_uncertainty,
            "change_threshold_sigma": change_threshold_sigma,
            "uncertainty_method": "OLS coefficient covariance from calibrated Gaussian position-noise model, propagated through m=F/a",
        },
        "change_monitor": {
            "false_stale_events": stale_events,
            "unchanged_session_checks": unchanged_checks,
            "false_stale_rate": stale_events / max(unchanged_checks, 1),
            "detected_changes": detected_changes,
            "changed_session_checks": changed_checks,
            "change_detection_recall": detected_changes / max(changed_checks, 1),
            "median_normalized_residual": float(median(validation_residuals)),
        },
        "baselines": summaries,
        "interpretation_limits": [
            "Simulation only; no physical arm, gripper, camera, tactile sensor, or sim-to-real transfer.",
            "Gravity-free and contact-free single-body dynamics.",
            "Known applied force and calibrated injected Gaussian noise; mass is the only changed physical property.",
            "Probe duration is longer at higher noise. Both simulated probe episodes and total probe seconds are reported; episode counts alone do not imply time savings.",
            "The mass upper bound is a declared experiment envelope, not simulator ground truth.",
            "Thirty trials per noise level do not establish production false-positive or false-negative rates.",
            "No friction, stiction, multi-contact, or hardware latency result is established.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--noise-std-m", type=float, default=1e-5)
    parser.add_argument("--output", type=Path, default=Path("artifacts/pme_v04_results.json"))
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
