"""Shared metric and paired-trial helpers for robosuite manipulation benchmarks."""
from __future__ import annotations

from typing import Any, Iterable

import numpy as np

ROBOTS = ("Panda",)
METHODS = ("Baseline", "Duna")



def coulomb_grip_margin_ratio(
    mass_kg: float,
    sliding_friction: float,
    total_normal_force_n: float,
    *,
    gravity_m_s2: float = 9.81,
) -> float:
    """Return mu*N/(m*g), a first-order simulated Coulomb sticking-margin proxy."""
    mass = float(mass_kg)
    friction = float(sliding_friction)
    normal = float(total_normal_force_n)
    gravity = float(gravity_m_s2)
    if not all(np.isfinite(value) for value in (mass, friction, normal, gravity)):
        raise ValueError("grip-margin inputs must be finite")
    if mass <= 0 or friction < 0 or normal < 0 or gravity <= 0:
        raise ValueError("mass/gravity must be positive and friction/normal non-negative")
    return float((friction * normal) / (mass * gravity))


def upward_acceleration_boundary_m_s2(
    mass_kg: float,
    sliding_friction: float,
    total_normal_force_n: float,
    *,
    gravity_m_s2: float = 9.81,
) -> float:
    """Return mu*N/m-g, the first-order upward-acceleration breakaway boundary."""
    mass = float(mass_kg)
    friction = float(sliding_friction)
    normal = float(total_normal_force_n)
    gravity = float(gravity_m_s2)
    if not all(np.isfinite(value) for value in (mass, friction, normal, gravity)):
        raise ValueError("acceleration-boundary inputs must be finite")
    if mass <= 0 or friction < 0 or normal < 0 or gravity <= 0:
        raise ValueError("mass/gravity must be positive and friction/normal non-negative")
    return float((friction * normal / mass) - gravity)

def relative_slip_distance(
    grasp_relative_position: Iterable[float],
    object_position: Iterable[float],
    eef_position: Iterable[float],
) -> float:
    """Return object-to-EFF relative drift from the captured grasp transform."""
    reference = np.asarray(grasp_relative_position, dtype=float)
    current = np.asarray(object_position, dtype=float) - np.asarray(eef_position, dtype=float)
    if reference.shape != (3,) or current.shape != (3,):
        raise ValueError("grasp and pose positions must be three-dimensional")
    if not np.all(np.isfinite(reference)) or not np.all(np.isfinite(current)):
        raise ValueError("pose inputs must be finite")
    return float(np.linalg.norm(current - reference))


def validate_matched_initial_conditions(rows: list[dict[str, Any]], atol: float = 1e-8) -> None:
    """Require Baseline and Duna rows to start at the same pose per robot/seed."""
    grouped: dict[tuple[str, int], dict[str, dict[str, Any]]] = {}
    for row in rows:
        key = (str(row["robot"]), int(row["seed"]))
        grouped.setdefault(key, {})[str(row["method"])] = row
    for key, pair in grouped.items():
        if set(pair) != set(METHODS):
            raise AssertionError(f"missing paired controller result for {key}: {sorted(pair)}")
        for field in ("initial_cube_position_m", "initial_eef_position_m"):
            left = np.asarray(pair["Baseline"][field], dtype=float)
            right = np.asarray(pair["Duna"][field], dtype=float)
            if left.shape != (3,) or right.shape != (3,) or not np.allclose(left, right, atol=atol, rtol=0):
                raise AssertionError(f"unmatched {field} for robot/seed {key}")


def summarize_trials(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate measured trial metrics without hiding failed trials."""
    summary: list[dict[str, Any]] = []
    for robot in ROBOTS:
        for method in METHODS:
            selected = [r for r in rows if r["robot"] == robot and r["method"] == method]
            if not selected:
                continue
            count = len(selected)
            successful = sum(bool(r["task_success"]) for r in selected)

            def mean(field: str) -> float | None:
                values = [float(r[field]) for r in selected if r.get(field) is not None]
                return float(np.mean(values)) if values else None

            summary.append({
                "robot": robot,
                "method": method,
                "trials": count,
                "successful_trials": successful,
                "task_success_rate": successful / count,
                "mean_slip_distance_m": mean("slip_distance_m"),
                "mean_object_displacement_m": mean("object_displacement_m"),
                "mean_peak_contact_force_n": mean("peak_contact_force_n"),
                "mean_peak_cube_contact_force_n": mean("peak_cube_contact_force_n"),
                "mean_recovery_steps": mean("recovery_steps"),
                "mean_recovery_latency_s": mean("recovery_latency_s"),
                "mean_total_simulation_steps": mean("total_simulation_steps"),
                "grasp_acquisition_rate": sum(bool(r["grasp_acquired"]) for r in selected) / count,
                "perturbation_application_rate": sum(bool(r["perturbation_applied"]) for r in selected) / count,
            })
    return summary

def eef_target_for_gripper_site(
    gripper_site_target: Iterable[float],
    eef_to_gripper_site_offset: Iterable[float],
) -> np.ndarray:
    """Convert a world-frame gripper-site target into an arm-EEF target."""
    target = np.asarray(gripper_site_target, dtype=float)
    offset = np.asarray(eef_to_gripper_site_offset, dtype=float)
    if target.shape != (3,) or offset.shape != (3,):
        raise ValueError("gripper target and site offset must be three-dimensional")
    if not np.all(np.isfinite(target)) or not np.all(np.isfinite(offset)):
        raise ValueError("gripper target and site offset must be finite")
    return target - offset


def gripper_friction_proxy(normal_force_n: float, tangential_force_n: float) -> float:
    """Return tangential / normal contact-force ratio.

    This is a friction-utilization proxy during incipient or sliding contact,
    not a calibrated material coefficient.
    """
    normal = float(normal_force_n)
    tangential = float(tangential_force_n)
    if not np.isfinite(normal) or not np.isfinite(tangential):
        raise ValueError("contact forces must be finite")
    if normal <= 0 or tangential < 0:
        raise ValueError("normal force must be positive and tangential force non-negative")
    return tangential / normal


def contact_ratio_change_is_spike(
    prior_ratio: float,
    observed_ratio: float,
    *,
    relative_threshold: float = 0.10,
) -> bool:
    """Detect symmetric relative changes in a positive contact-wrench ratio."""
    prior = float(prior_ratio)
    observed = float(observed_ratio)
    threshold = float(relative_threshold)
    if not np.isfinite(prior) or prior < 0:
        raise ValueError("prior contact ratio must be finite and non-negative")
    if not np.isfinite(observed) or observed < 0:
        raise ValueError("observed contact ratio must be finite and non-negative")
    if not np.isfinite(threshold) or not 0 < threshold < 1:
        raise ValueError("relative threshold must be finite and between zero and one")
    if prior == 0.0 and observed == 0.0:
        return False
    epsilon = 1e-6
    return bool(
        abs(np.log(max(observed, epsilon) / max(prior, epsilon)))
        >= np.log1p(threshold)
    )


def slew_limit_normalized_action(
    previous_action: float,
    requested_action: float,
    *,
    max_delta_per_step: float = 0.04,
) -> float:
    """Limit normalized action change per step; this is not SI acceleration."""
    previous = float(previous_action)
    requested = float(requested_action)
    maximum_delta = float(max_delta_per_step)
    if not np.isfinite(previous) or not np.isfinite(requested):
        raise ValueError("normalized actions must be finite")
    if not np.isfinite(maximum_delta) or maximum_delta <= 0:
        raise ValueError("maximum action delta must be finite and positive")
    return float(previous + np.clip(requested - previous, -maximum_delta, maximum_delta))


def utilization_adjusted_lift_fraction(
    friction_proxy_before: float,
    friction_estimate_after: float,
    *,
    minimum_fraction: float = 0.25,
    maximum_fraction: float = 1.0,
) -> float:
    """Reduce lift speed as measured contact-friction utilization increases.

    The ratio is a dimensionless policy input, not a force or friction
    coefficient. The returned value is only a simulation action fraction.
    """
    before = float(friction_proxy_before)
    after = float(friction_estimate_after)
    minimum = float(minimum_fraction)
    maximum = float(maximum_fraction)
    if not np.isfinite(before) or before <= 0:
        raise ValueError("pre-intervention utilization must be finite and positive")
    if not np.isfinite(after) or after < 0:
        raise ValueError("updated utilization must be finite and non-negative")
    if not (0 < minimum <= maximum <= 1):
        raise ValueError("lift fractions must satisfy 0 < minimum <= maximum <= 1")
    ratio = before / max(after, 1e-6)
    return float(np.clip(np.sqrt(ratio), minimum, maximum))

def eef_target_for_gripper_pad_center(
    pad_center_target: Iterable[float],
    eef_to_pad_center_offset: Iterable[float],
) -> np.ndarray:
    """Convert a desired finger-pad midpoint into an arm-EEF target."""
    target = np.asarray(pad_center_target, dtype=float)
    offset = np.asarray(eef_to_pad_center_offset, dtype=float)
    if target.shape != (3,) or offset.shape != (3,):
        raise ValueError("pad-center target and EEF offset must be three-dimensional")
    if not np.all(np.isfinite(target)) or not np.all(np.isfinite(offset)):
        raise ValueError("pad-center target and EEF offset must be finite")
    return target - offset

