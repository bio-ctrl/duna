"""Optional robosuite observation adapter.

The conversion utility is intentionally independent of the robosuite import so
Duna's core package remains lightweight and the adapter can be unit-tested
without installing a simulator environment.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from fure.types import Observation


def flatten_numeric_observation(
    observation: Mapping[str, Any],
    *,
    prefix: str = "",
) -> dict[str, float]:
    """Flatten nested numeric observation data into stable scalar keys."""
    flattened: dict[str, float] = {}

    def visit(key: str, value: Any) -> None:
        if isinstance(value, Mapping):
            for child_key, child_value in sorted(value.items(), key=lambda item: str(item[0])):
                child = f"{key}.{child_key}" if key else str(child_key)
                visit(child, child_value)
            return

        try:
            array = np.asarray(value)
        except (TypeError, ValueError):
            return
        if array.dtype.kind not in "fiu" or array.size == 0:
            return
        for index, scalar in enumerate(array.reshape(-1)):
            number = float(scalar)
            if not np.isfinite(number):
                continue
            scalar_key = key if array.ndim == 0 else f"{key}[{index}]"
            flattened[scalar_key] = number

    for name, value in sorted(observation.items(), key=lambda item: str(item[0])):
        key = f"{prefix}.{name}" if prefix else str(name)
        visit(key, value)
    return flattened


def gripper_grasp_site_offset(env: Any, eef_position: Any) -> tuple[str, np.ndarray]:
    """Return the world-frame offset from arm EEF to the gripper grasp site.

    robosuite robots and attached grippers can define distinct EEF and
    jaw-center sites. Grasp targets should be expressed at the gripper site
    and converted back to the arm EEF frame using this live simulator pose.
    """
    eef = np.asarray(eef_position, dtype=float)
    if eef.shape != (3,) or not np.all(np.isfinite(eef)):
        raise ValueError("eef_position must be a finite three-dimensional vector")

    try:
        model = env.sim.model._model
        data = env.sim.data._data
        candidates = [
            (index, str(model.site(index).name))
            for index in range(int(model.nsite))
            if str(model.site(index).name).lower().endswith("grip_site")
        ]
    except (AttributeError, TypeError, ValueError) as exc:
        raise RuntimeError("could not inspect the robosuite gripper grip_site") from exc

    if len(candidates) > 1:
        right_arm = [item for item in candidates if "right" in item[1].lower()]
        if len(right_arm) == 1:
            candidates = right_arm
    if len(candidates) != 1:
        names = [name for _, name in candidates]
        raise RuntimeError(f"expected one gripper grip_site, found {len(candidates)}: {names}")

    site_id, site_name = candidates[0]
    site_position = np.asarray(data.site_xpos[site_id], dtype=float)
    if site_position.shape != (3,) or not np.all(np.isfinite(site_position)):
        raise RuntimeError(f"gripper site {site_name!r} has invalid world position")
    return site_name, site_position - eef


def gripper_fingerpad_center_offset(
    env: Any,
    eef_position: Any,
) -> tuple[tuple[str, ...], np.ndarray]:
    """Return the live world-frame offset from arm EEF to finger-pad midpoint.

    The gripper grip_site is an actuation reference, not necessarily the
    center of the collision surfaces that contact an object. This helper
    measures the current world positions of finger-pad collision geoms and
    uses their midpoint as the grasp target reference.
    """
    eef = np.asarray(eef_position, dtype=float)
    if eef.shape != (3,) or not np.all(np.isfinite(eef)):
        raise ValueError("eef_position must be a finite three-dimensional vector")

    try:
        model = env.sim.model._model
        data = env.sim.data._data
        candidates = [
            (index, str(model.geom(index).name))
            for index in range(int(model.ngeom))
            if (
                "finger" in str(model.geom(index).name).lower()
                and "pad" in str(model.geom(index).name).lower()
                and "collision" in str(model.geom(index).name).lower()
            )
        ]
    except (AttributeError, TypeError, ValueError) as exc:
        raise RuntimeError("could not inspect robosuite finger-pad collision geoms") from exc

    if len(candidates) < 2:
        raise RuntimeError(
            f"expected at least two finger-pad collision geoms, found {len(candidates)}"
        )

    names = tuple(name for _, name in candidates)
    positions = np.asarray(
        [data.geom_xpos[index] for index, _ in candidates],
        dtype=float,
    )
    if positions.ndim != 2 or positions.shape[1] != 3 or not np.all(np.isfinite(positions)):
        raise RuntimeError("finger-pad collision geometry has invalid world positions")
    midpoint = np.mean(positions, axis=0)
    return names, midpoint - eef


def _rotation_angle(rotation: np.ndarray) -> float:
    """Return the geodesic angle of a proper 3x3 rotation matrix."""
    matrix = np.asarray(rotation, dtype=float)
    if matrix.shape != (3, 3) or not np.all(np.isfinite(matrix)):
        raise ValueError("rotation must be a finite 3x3 matrix")
    cosine = float(np.clip((np.trace(matrix) - 1.0) * 0.5, -1.0, 1.0))
    return float(np.arccos(cosine))


def gripper_fingerpad_frame_diagnostics(
    env: Any,
    eef_position: Any | None = None,
) -> dict[str, Any]:
    """Measure live gripper-site, hand-body and finger-pad frames.

    Returns world-frame transforms and an orthonormal pad frame built from the
    measured left/right pad centers and each pad geom's longest local axis.
    This is geometry telemetry only; it does not command or authorize motion.
    """
    model = env.sim.model._model
    data = env.sim.data._data

    sites = [
        (index, str(model.site(index).name))
        for index in range(int(model.nsite))
        if str(model.site(index).name).lower().endswith("grip_site")
    ]
    if len(sites) > 1:
        right_sites = [item for item in sites if "right" in item[1].lower()]
        if len(right_sites) == 1:
            sites = right_sites
    if len(sites) != 1:
        raise RuntimeError(
            f"expected one gripper grip_site, found {[name for _, name in sites]}"
        )
    grip_site_id, grip_site_name = sites[0]
    grip_position = np.asarray(data.site_xpos[grip_site_id], dtype=float)
    grip_rotation = np.asarray(data.site_xmat[grip_site_id], dtype=float).reshape(3, 3)

    eef = grip_position.copy() if eef_position is None else np.asarray(eef_position, dtype=float)
    if eef.shape != (3,) or not np.all(np.isfinite(eef)):
        raise ValueError("eef_position must be a finite three-dimensional vector")

    body_candidates = [
        (index, str(model.body(index).name))
        for index in range(int(model.nbody))
        if str(model.body(index).name).lower().endswith("right_hand")
    ]
    if len(body_candidates) != 1:
        raise RuntimeError(
            f"expected one right_hand body, found {[name for _, name in body_candidates]}"
        )
    hand_body_id, hand_body_name = body_candidates[0]
    hand_rotation = np.asarray(data.xmat[hand_body_id], dtype=float).reshape(3, 3)
    hand_position = np.asarray(data.xpos[hand_body_id], dtype=float)

    pads = [
        (index, str(model.geom(index).name))
        for index in range(int(model.ngeom))
        if (
            "finger" in str(model.geom(index).name).lower()
            and "pad" in str(model.geom(index).name).lower()
            and "collision" in str(model.geom(index).name).lower()
        )
    ]
    left = next(
        (
            item for item in pads
            if "left_fingerpad" in item[1].lower()
            or "finger1_pad" in item[1].lower()
        ),
        None,
    )
    right = next(
        (
            item for item in pads
            if "right_fingerpad" in item[1].lower()
            or "finger2_pad" in item[1].lower()
        ),
        None,
    )
    if left is None or right is None:
        raise RuntimeError(
            f"could not identify left/right fingerpad collision geoms: "
            f"{[name for _, name in pads]}"
        )

    left_position = np.asarray(data.geom_xpos[left[0]], dtype=float)
    right_position = np.asarray(data.geom_xpos[right[0]], dtype=float)
    left_rotation = np.asarray(data.geom_xmat[left[0]], dtype=float).reshape(3, 3)
    right_rotation = np.asarray(data.geom_xmat[right[0]], dtype=float).reshape(3, 3)
    left_size = np.asarray(model.geom_size[left[0]], dtype=float)
    right_size = np.asarray(model.geom_size[right[0]], dtype=float)
    left_long_axis = int(np.argmax(left_size))
    right_long_axis = int(np.argmax(right_size))
    if left_long_axis != right_long_axis:
        raise RuntimeError("left/right finger-pad collision boxes use different long axes")

    opening = right_position - left_position
    opening_norm = float(np.linalg.norm(opening))
    if opening_norm <= 1e-8:
        raise RuntimeError("finger-pad centers do not define a stable opening axis")
    opening = opening / opening_norm

    extension_left = left_rotation[:, left_long_axis]
    extension_right = right_rotation[:, right_long_axis]
    if float(np.dot(extension_left, extension_right)) < 0.0:
        extension_right = -extension_right
    extension = extension_left + extension_right
    extension_norm = float(np.linalg.norm(extension))
    if extension_norm <= 1e-8:
        raise RuntimeError("finger-pad geoms do not define a stable extension axis")
    extension = extension / extension_norm

    midpoint = 0.5 * (left_position + right_position)
    midpoint_from_eef = midpoint - eef
    if float(np.linalg.norm(midpoint_from_eef)) > 1e-8:
        if float(np.dot(extension, midpoint_from_eef)) < 0.0:
            extension = -extension
    extension = extension - float(np.dot(extension, opening)) * opening
    extension_norm = float(np.linalg.norm(extension))
    if extension_norm <= 1e-8:
        raise RuntimeError("finger-pad opening and extension axes are degenerate")
    extension = extension / extension_norm

    pad_y = np.cross(extension, opening)
    pad_y_norm = float(np.linalg.norm(pad_y))
    if pad_y_norm <= 1e-8:
        raise RuntimeError("finger-pad frame is degenerate")
    pad_y = pad_y / pad_y_norm
    pad_frame = np.column_stack((opening, pad_y, extension))

    hand_to_grip = hand_rotation.T @ grip_rotation
    return {
        "grip_site_name": grip_site_name,
        "grip_site_position_world": grip_position.copy(),
        "grip_site_rotation_world": grip_rotation.copy(),
        "hand_body_name": hand_body_name,
        "hand_body_position_world": hand_position.copy(),
        "hand_body_rotation_world": hand_rotation.copy(),
        "hand_to_grip_rotation": hand_to_grip,
        "hand_to_grip_rotation_angle_rad": _rotation_angle(hand_to_grip),
        "eef_to_grip_position_world": grip_position - eef,
        "left_fingerpad_name": left[1],
        "right_fingerpad_name": right[1],
        "left_fingerpad_position_world": left_position.copy(),
        "right_fingerpad_position_world": right_position.copy(),
        "left_fingerpad_rotation_world": left_rotation.copy(),
        "right_fingerpad_rotation_world": right_rotation.copy(),
        "left_fingerpad_size_local": left_size.copy(),
        "right_fingerpad_size_local": right_size.copy(),
        "fingerpad_long_local_axis_index": left_long_axis,
        "fingerpad_opening_axis_world": opening.copy(),
        "fingerpad_extension_axis_world": extension.copy(),
        "fingerpad_frame_rotation_world": pad_frame.copy(),
        "grip_to_fingerpad_frame_rotation": grip_rotation.T @ pad_frame,
        "grip_to_left_pad_rotation": grip_rotation.T @ left_rotation,
        "grip_to_right_pad_rotation": grip_rotation.T @ right_rotation,
        "fingerpad_midpoint_world": midpoint.copy(),
    }



def _unit_vector(value: Any, label: str) -> np.ndarray:
    vector = np.asarray(value, dtype=float)
    if vector.shape != (3,) or not np.all(np.isfinite(vector)):
        raise ValueError(f"{label} must be a finite 3D vector")
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-8:
        raise ValueError(f"{label} must be nonzero")
    return vector / norm


def rotation_to_axis_angle_vector(rotation: Any) -> np.ndarray:
    """Convert a proper world-frame rotation matrix to an axis-angle vector."""
    matrix = np.asarray(rotation, dtype=float)
    if matrix.shape != (3, 3) or not np.all(np.isfinite(matrix)):
        raise ValueError("rotation must be a finite 3x3 matrix")
    if not np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-5):
        raise ValueError("rotation matrix must be orthonormal")
    if not np.isclose(np.linalg.det(matrix), 1.0, atol=1e-5):
        raise ValueError("rotation matrix must have determinant +1")
    cosine = float(np.clip((np.trace(matrix) - 1.0) * 0.5, -1.0, 1.0))
    angle = float(np.arccos(cosine))
    if angle <= 1e-8:
        return np.zeros(3, dtype=float)
    if np.pi - angle <= 1e-5:
        eigenvalues, eigenvectors = np.linalg.eig(matrix)
        axis_index = int(np.argmin(np.abs(eigenvalues - 1.0)))
        axis = np.real(eigenvectors[:, axis_index])
        axis_norm = float(np.linalg.norm(axis))
        if axis_norm <= 1e-8:
            raise RuntimeError("could not resolve near-180-degree rotation axis")
        axis /= axis_norm
        return axis * angle
    axis = np.array([
        matrix[2, 1] - matrix[1, 2],
        matrix[0, 2] - matrix[2, 0],
        matrix[1, 0] - matrix[0, 1],
    ]) / (2.0 * np.sin(angle))
    return axis * angle


def geometry_derived_top_down_pad_frame(
    *,
    current_opening_axis_world: Any,
    current_extension_axis_world: Any,
    current_pad_frame_rotation_world: Any,
    cube_rotation_world: Any,
    table_normal_world: Any,
) -> dict[str, Any]:
    """Build a top-down pad frame from the live cube and support-plane geometry.

    The cube's horizontal collision axes and the support-plane normal are
    geometrical *axes*, not signed directions. Their signs are selected to
    minimize rotation from the current pad frame, avoiding artificial
    180-degree flips for symmetric finger-pad geometry.
    """
    opening_current = _unit_vector(current_opening_axis_world, "current opening axis")
    extension_current = _unit_vector(current_extension_axis_world, "current extension axis")
    current_frame = np.asarray(current_pad_frame_rotation_world, dtype=float)
    cube_rotation = np.asarray(cube_rotation_world, dtype=float)
    if current_frame.shape != (3, 3) or cube_rotation.shape != (3, 3):
        raise ValueError("pad frame and cube rotation must be 3x3 matrices")
    if not np.all(np.isfinite(current_frame)) or not np.all(np.isfinite(cube_rotation)):
        raise ValueError("pad frame and cube rotation must be finite")
    table_normal = _unit_vector(table_normal_world, "table normal")

    projected_axes: list[tuple[float, int, np.ndarray]] = []
    for axis_index in range(3):
        axis = cube_rotation[:, axis_index]
        projected = axis - float(np.dot(axis, table_normal)) * table_normal
        norm = float(np.linalg.norm(projected))
        if norm <= 1e-8:
            continue
        projected /= norm
        projected_axes.append((abs(float(np.dot(projected, opening_current))), axis_index, projected))
    if not projected_axes:
        raise RuntimeError("cube collision geometry has no axis in the support plane")
    opening_score, cube_axis_index, opening_target = max(
        projected_axes, key=lambda item: item[0]
    )
    if opening_score <= 1e-6:
        raise RuntimeError(
            "no cube collision axis in the support plane aligns with the finger opening axis"
        )
    if float(np.dot(opening_target, opening_current)) < 0.0:
        opening_target = -opening_target

    extension_target = table_normal.copy()
    if float(np.dot(extension_target, extension_current)) < 0.0:
        extension_target = -extension_target

    extension_target -= float(np.dot(extension_target, opening_target)) * opening_target
    extension_target = _unit_vector(extension_target, "projected table-normal axis")
    pad_y = _unit_vector(np.cross(extension_target, opening_target), "pad-frame y axis")
    target_frame = np.column_stack((opening_target, pad_y, extension_target))

    delta_rotation = target_frame @ current_frame.T
    correction = rotation_to_axis_angle_vector(delta_rotation)
    return {
        "target_pad_frame_rotation_world": target_frame,
        "target_opening_axis_world": opening_target,
        "target_extension_axis_world": extension_target,
        "selected_cube_local_axis_index": int(cube_axis_index),
        "cube_axis_alignment_abs_dot": float(opening_score),
        "opening_axis_sign_dot": float(np.dot(opening_target, opening_current)),
        "extension_axis_sign_dot": float(np.dot(extension_target, extension_current)),
        "current_to_target_pad_rotation_world": delta_rotation,
        "current_to_target_pad_rotation_vector_world": correction,
        "current_to_target_pad_rotation_angle_rad": float(np.linalg.norm(correction)),
    }


def geometry_derived_grasp_waypoints(
    *,
    cube_center_world: Any,
    cube_rotation_world: Any,
    cube_half_sizes_local: Any,
    table_surface_point_world: Any,
    table_normal_world: Any,
    opening_axis_world: Any,
    left_pad_rotation_world: Any,
    left_pad_half_sizes_local: Any,
    right_pad_rotation_world: Any,
    right_pad_half_sizes_local: Any,
    clearance_m: float = 0.002,
) -> dict[str, Any]:
    """Derive collision-clear approach and opposing-face pad-center targets.

    The descent center is computed from the live support plane and projected
    collision-box extents. The left/right targets place each pad-box center
    outside its corresponding cube face by that pad's projected half-extent.
    This is geometry planning only; it does not command or authorize motion.
    """
    cube_center = np.asarray(cube_center_world, dtype=float)
    cube_rotation = np.asarray(cube_rotation_world, dtype=float)
    cube_size = np.asarray(cube_half_sizes_local, dtype=float)
    table_point = np.asarray(table_surface_point_world, dtype=float)
    normal = _unit_vector(table_normal_world, "table normal")
    opening_raw = _unit_vector(opening_axis_world, "fingerpad opening axis")
    left_rotation = np.asarray(left_pad_rotation_world, dtype=float)
    left_size = np.asarray(left_pad_half_sizes_local, dtype=float)
    right_rotation = np.asarray(right_pad_rotation_world, dtype=float)
    right_size = np.asarray(right_pad_half_sizes_local, dtype=float)
    if (
        cube_center.shape != (3,)
        or table_point.shape != (3,)
        or cube_rotation.shape != (3, 3)
        or left_rotation.shape != (3, 3)
        or right_rotation.shape != (3, 3)
        or cube_size.shape != (3,)
        or left_size.shape != (3,)
        or right_size.shape != (3,)
        or not all(np.all(np.isfinite(value)) for value in (
            cube_center, table_point, cube_rotation, cube_size,
            left_rotation, left_size, right_rotation, right_size,
        ))
        or np.any(cube_size < 0)
        or np.any(left_size < 0)
        or np.any(right_size < 0)
        or not np.isfinite(clearance_m)
        or clearance_m < 0
    ):
        raise ValueError("grasp waypoint geometry must be finite, dimensionally valid, and non-negative")

    opening = opening_raw - float(np.dot(opening_raw, normal)) * normal
    opening = _unit_vector(opening, "opening axis projected into support plane")

    def projected_half_extent(rotation: np.ndarray, half_sizes: np.ndarray, axis: np.ndarray) -> float:
        return float(sum(
            abs(float(np.dot(rotation[:, index], axis))) * float(half_sizes[index])
            for index in range(3)
        ))

    cube_half_normal = projected_half_extent(cube_rotation, cube_size, normal)
    cube_half_opening = projected_half_extent(cube_rotation, cube_size, opening)
    left_half_normal = projected_half_extent(left_rotation, left_size, normal)
    right_half_normal = projected_half_extent(right_rotation, right_size, normal)
    pad_half_normal = max(left_half_normal, right_half_normal)
    left_half_opening = projected_half_extent(left_rotation, left_size, opening)
    right_half_opening = projected_half_extent(right_rotation, right_size, opening)

    cube_bottom_gap = float(np.dot(cube_center - table_point, normal) - cube_half_normal)
    if cube_bottom_gap < -0.01:
        raise ValueError("cube collision geometry penetrates the measured table surface")

    # Keep the lowest point of either pad collision box above the support
    # plane. This avoids using an assumed world-Z offset or pad-local axis.
    support_gap = max(0.0, cube_bottom_gap)
    descend_center = table_point + normal * (support_gap + pad_half_normal + clearance_m)
    approach_center = table_point + normal * (
        support_gap + 2.0 * cube_half_normal + pad_half_normal + clearance_m
    )
    left_center = descend_center - opening * (cube_half_opening + left_half_opening)
    right_center = descend_center + opening * (cube_half_opening + right_half_opening)

    return {
        "table_surface_point_world": table_point.copy(),
        "support_normal_world": normal.copy(),
        "cube_bottom_gap_m": cube_bottom_gap,
        "cube_half_extent_along_support_normal_m": cube_half_normal,
        "cube_half_extent_along_opening_axis_m": cube_half_opening,
        "left_pad_half_extent_along_support_normal_m": left_half_normal,
        "right_pad_half_extent_along_support_normal_m": right_half_normal,
        "left_pad_half_extent_along_opening_axis_m": left_half_opening,
        "right_pad_half_extent_along_opening_axis_m": right_half_opening,
        "pad_support_clearance_m": float(clearance_m),
        "approach_pad_midpoint_world": approach_center,
        "descend_pad_midpoint_world": descend_center,
        "target_left_pad_center_world": left_center,
        "target_right_pad_center_world": right_center,
        "target_pad_center_separation_m": float(np.linalg.norm(right_center - left_center)),
        "simulation_only": True,
        "actuation_authorized": False,
    }


def gripper_top_down_alignment_plan(
    env: Any,
    cube_body_id: int,
) -> dict[str, Any]:
    """Derive a top-down Robotiq pad pose from live table and cube collision geometry.

    No robot-specific quaternion, axis sign, or fixed world-axis correction is
    hardcoded. The returned target orientation is expressed for the OSC
    controller's live grip_site reference frame.
    """
    diagnostics = gripper_fingerpad_frame_diagnostics(env)
    model = env.sim.model._model
    data = env.sim.data._data

    gravity = _unit_vector(model.opt.gravity, "MuJoCo gravity vector")
    up_world = -gravity

    table_candidates = []
    for geom_id in range(int(model.ngeom)):
        name = str(model.geom(geom_id).name).lower()
        if "table" not in name or "collision" not in name:
            continue
        size = np.asarray(model.geom_size[geom_id], dtype=float)
        rotation = np.asarray(data.geom_xmat[geom_id], dtype=float).reshape(3, 3)
        thickness_axis = int(np.argmin(size))
        normal = rotation[:, thickness_axis]
        score = abs(float(np.dot(normal, up_world)))
        table_candidates.append((score, geom_id, name, normal, rotation, size))
    if not table_candidates:
        raise RuntimeError("no table collision geom was available for support-plane estimation")
    _, table_geom_id, table_geom_name, normal, table_rotation, table_size = max(
        table_candidates, key=lambda item: item[0]
    )
    support_normal = _unit_vector(normal, "table collision normal")
    if float(np.dot(support_normal, up_world)) < 0.0:
        support_normal = -support_normal

    cube_geoms = []
    for geom_id in range(int(model.ngeom)):
        if int(model.geom_bodyid[geom_id]) != int(cube_body_id):
            continue
        name = str(model.geom(geom_id).name)
        if "vis" in name.lower():
            continue
        cube_geoms.append((
            geom_id,
            name,
            np.asarray(data.geom_xmat[geom_id], dtype=float).reshape(3, 3),
            np.asarray(data.geom_xpos[geom_id], dtype=float),
            np.asarray(model.geom_size[geom_id], dtype=float),
        ))
    if not cube_geoms:
        raise RuntimeError("cube body has no non-visual collision geom for grasp planning")
    cube_geom_id, cube_geom_name, cube_rotation, cube_position, cube_size = cube_geoms[0]

    frame_plan = geometry_derived_top_down_pad_frame(
        current_opening_axis_world=diagnostics["fingerpad_opening_axis_world"],
        current_extension_axis_world=diagnostics["fingerpad_extension_axis_world"],
        current_pad_frame_rotation_world=diagnostics["fingerpad_frame_rotation_world"],
        cube_rotation_world=cube_rotation,
        table_normal_world=support_normal,
    )
    grip_rotation = np.asarray(diagnostics["grip_site_rotation_world"], dtype=float)
    grip_to_pad = np.asarray(
        diagnostics["grip_to_fingerpad_frame_rotation"], dtype=float
    )
    target_grip_rotation = (
        np.asarray(frame_plan["target_pad_frame_rotation_world"], dtype=float)
        @ grip_to_pad.T
    )
    grip_rotation_delta = target_grip_rotation @ grip_rotation.T
    grip_rotation_vector = rotation_to_axis_angle_vector(grip_rotation_delta)

    # Project the box half-extents onto the measured support normal.
    cube_half_extent_along_normal = float(sum(
        abs(float(np.dot(cube_rotation[:, index], support_normal))) * float(cube_size[index])
        for index in range(3)
    ))
    pad_long_half_extent = float(
        np.asarray(diagnostics["left_fingerpad_size_local"], dtype=float)[
            int(diagnostics["fingerpad_long_local_axis_index"])
        ]
    )
    pad_small_half_extent = float(
        np.min(np.asarray(diagnostics["left_fingerpad_size_local"], dtype=float))
    )

    table_thickness_axis = int(np.argmin(table_size))
    table_surface_point = (
        np.asarray(data.geom_xpos[table_geom_id], dtype=float)
        + support_normal * float(table_size[table_thickness_axis])
    )
    waypoint_plan = geometry_derived_grasp_waypoints(
        cube_center_world=cube_position,
        cube_rotation_world=cube_rotation,
        cube_half_sizes_local=cube_size,
        table_surface_point_world=table_surface_point,
        table_normal_world=support_normal,
        opening_axis_world=frame_plan["target_opening_axis_world"],
        left_pad_rotation_world=diagnostics["left_fingerpad_rotation_world"],
        left_pad_half_sizes_local=diagnostics["left_fingerpad_size_local"],
        right_pad_rotation_world=diagnostics["right_fingerpad_rotation_world"],
        right_pad_half_sizes_local=diagnostics["right_fingerpad_size_local"],
    )

    return {
        **diagnostics,
        **frame_plan,
        "table_geom_name": str(model.geom(table_geom_id).name),
        "table_geom_position_world": np.asarray(data.geom_xpos[table_geom_id], dtype=float),
        "table_geom_rotation_world": table_rotation,
        "table_geom_size_local": table_size,
        "support_normal_world": support_normal,
        "cube_geom_id": int(cube_geom_id),
        "cube_geom_name": cube_geom_name,
        "cube_geom_position_world": cube_position,
        "cube_geom_rotation_world": cube_rotation,
        "cube_geom_size_local": cube_size,
        "cube_half_extent_along_support_normal_m": cube_half_extent_along_normal,
        "pad_long_half_extent_m": pad_long_half_extent,
        "pad_small_half_extent_m": pad_small_half_extent,
        **waypoint_plan,
        "target_grip_site_rotation_world": target_grip_rotation,
        "current_to_target_grip_rotation_world": grip_rotation_delta,
        "current_to_target_grip_rotation_vector_world": grip_rotation_vector,
        "current_to_target_grip_rotation_angle_rad": float(np.linalg.norm(grip_rotation_vector)),
        "simulation_only": True,
        "actuation_authorized": False,
    }

def gripper_fingerpad_alignment_delta(
    env: Any,
    eef_position: Any,
    *,
    desired_opening_axis: Any = (0.0, 1.0, 0.0),
    desired_extension_axis: Any = (0.0, 0.0, -1.0),
) -> np.ndarray:
    """Compute a world-frame axis-angle correction from live finger-pad geometry.

    The opening axis is the line joining the left/right (or finger1/finger2)
    pad collision centers. The extension axis runs from the arm EEF reference
    toward the pad-pair midpoint. A proper orthonormal frame is constructed
    from those measured directions and aligned to the requested world frame.
    The returned vector is a world-frame rotation increment for OSC_POSE.
    """
    eef = np.asarray(eef_position, dtype=float)
    opening_target = np.asarray(desired_opening_axis, dtype=float)
    extension_target = np.asarray(desired_extension_axis, dtype=float)
    if (
        eef.shape != (3,)
        or opening_target.shape != (3,)
        or extension_target.shape != (3,)
        or not np.all(np.isfinite(eef))
        or not np.all(np.isfinite(opening_target))
        or not np.all(np.isfinite(extension_target))
    ):
        raise ValueError("EEF and desired axes must be finite three-dimensional vectors")

    model = env.sim.model._model
    data = env.sim.data._data
    candidates = [
        (index, str(model.geom(index).name))
        for index in range(int(model.ngeom))
        if (
            "finger" in str(model.geom(index).name).lower()
            and "pad" in str(model.geom(index).name).lower()
            and "collision" in str(model.geom(index).name).lower()
        )
    ]
    left = next(
        (
            item for item in candidates
            if "left_fingerpad" in item[1].lower()
            or "finger1_pad" in item[1].lower()
        ),
        None,
    )
    right = next(
        (
            item for item in candidates
            if "right_fingerpad" in item[1].lower()
            or "finger2_pad" in item[1].lower()
        ),
        None,
    )
    if left is None or right is None:
        raise RuntimeError("could not identify both left and right finger-pad collision geoms")

    left_position = np.asarray(data.geom_xpos[left[0]], dtype=float)
    right_position = np.asarray(data.geom_xpos[right[0]], dtype=float)
    midpoint = 0.5 * (left_position + right_position)
    opening = right_position - left_position

    # Use the long local axis of each pad collision box for finger extension.
    # The Robotiq85 pad collision box is longest along local Z; using the EEF
    # to midpoint vector alone can become collinear with the opening axis.
    left_size = np.asarray(model.geom_size[left[0]], dtype=float)
    right_size = np.asarray(model.geom_size[right[0]], dtype=float)
    left_rotation = np.asarray(data.geom_xmat[left[0]], dtype=float).reshape(3, 3)
    right_rotation = np.asarray(data.geom_xmat[right[0]], dtype=float).reshape(3, 3)
    left_long_axis = int(np.argmax(left_size))
    right_long_axis = int(np.argmax(right_size))
    if left_long_axis != right_long_axis:
        raise RuntimeError("left and right finger-pad long axes do not match")
    extension_left = left_rotation[:, left_long_axis]
    extension_right = right_rotation[:, right_long_axis]
    if float(np.dot(extension_left, extension_right)) < 0.0:
        extension_right = -extension_right
    extension = extension_left + extension_right
    extension_norm = float(np.linalg.norm(extension))
    if extension_norm <= 1e-8:
        raise RuntimeError("finger-pad geometry does not define a stable extension axis")
    extension = extension / extension_norm

    # Resolve the sign using the measured pad midpoint relative to the EEF.
    midpoint_from_eef = midpoint - eef
    if float(np.linalg.norm(midpoint_from_eef)) > 1e-8:
        if float(np.dot(extension, midpoint_from_eef)) < 0.0:
            extension = -extension

    opening_norm = float(np.linalg.norm(opening))
    if opening_norm <= 1e-8:
        raise RuntimeError("finger-pad geometry does not define a stable opening axis")
    opening = opening / opening_norm
    extension = extension - float(np.dot(extension, opening)) * opening
    extension_norm = float(np.linalg.norm(extension))
    if extension_norm <= 1e-8:
        raise RuntimeError("finger-pad opening and extension axes are degenerate")
    extension = extension / extension_norm

    opening_target_norm = float(np.linalg.norm(opening_target))
    extension_target_norm = float(np.linalg.norm(extension_target))
    if opening_target_norm <= 1e-8 or extension_target_norm <= 1e-8:
        raise ValueError("desired axes must be nonzero")
    opening_target = opening_target / opening_target_norm
    extension_target = extension_target / extension_target_norm
    extension_target = (
        extension_target
        - float(np.dot(extension_target, opening_target)) * opening_target
    )
    extension_target_norm = float(np.linalg.norm(extension_target))
    if extension_target_norm <= 1e-8:
        raise ValueError("desired opening and extension axes must not be parallel")
    extension_target = extension_target / extension_target_norm

    current_y = np.cross(extension, opening)
    target_y = np.cross(extension_target, opening_target)
    current_frame = np.column_stack((opening, current_y, extension))
    target_frame = np.column_stack((opening_target, target_y, extension_target))
    rotation_delta = target_frame @ current_frame.T

    cosine = float(np.clip((np.trace(rotation_delta) - 1.0) * 0.5, -1.0, 1.0))
    angle = float(np.arccos(cosine))
    if angle <= 1e-8:
        return np.zeros(3, dtype=float)
    if np.pi - angle <= 1e-5:
        eigenvalues, eigenvectors = np.linalg.eig(rotation_delta)
        axis_index = int(np.argmin(np.abs(eigenvalues - 1.0)))
        axis = np.real(eigenvectors[:, axis_index])
        axis_norm = float(np.linalg.norm(axis))
        if axis_norm <= 1e-8:
            raise RuntimeError("could not resolve 180-degree finger-pad alignment axis")
        axis = axis / axis_norm
    else:
        axis = np.array([
            rotation_delta[2, 1] - rotation_delta[1, 2],
            rotation_delta[0, 2] - rotation_delta[2, 0],
            rotation_delta[1, 0] - rotation_delta[0, 1],
        ]) / (2.0 * np.sin(angle))
    return axis * angle


def observation_from_robosuite(
    observation: Mapping[str, Any],
    *,
    timestamp_s: float,
    source: str = "robosuite",
) -> Observation:
    """Convert a robosuite observation dictionary into a Duna Observation.

    This function consumes an observation returned by robosuite; it does not
    create an environment or issue robot actions.
    """
    if timestamp_s < 0:
        raise ValueError("timestamp_s must be non-negative")
    values = flatten_numeric_observation(observation)
    if not values:
        raise ValueError("observation contains no finite numeric values")
    return Observation(timestamp_s=timestamp_s, values=values, source=source)



class RobosuiteEnvAdapter:
    """Small simulator adapter around an existing robosuite environment.

    Actions are forwarded only to the supplied robosuite simulation object.
    This class is not a real-hardware driver or a safety controller.
    """

    def __init__(self, env: Any, *, control_timestep_s: float = 0.05):
        if control_timestep_s <= 0:
            raise ValueError("control_timestep_s must be positive")
        self.env = env
        self.control_timestep_s = float(control_timestep_s)
        self.elapsed_steps = 0

    def reset(self) -> Observation:
        result = self.env.reset()
        # Support robosuite's observation-only reset and Gymnasium-style
        # (observation, info) reset signatures.
        observation = result[0] if isinstance(result, tuple) and len(result) == 2 else result
        if not isinstance(observation, Mapping):
            raise TypeError("robosuite reset must return an observation mapping")
        self.elapsed_steps = 0
        return observation_from_robosuite(observation, timestamp_s=0.0)

    def step(self, action: Any) -> tuple[Observation, float, bool, dict[str, Any]]:
        result = self.env.step(action)
        if not isinstance(result, tuple):
            raise TypeError("robosuite step must return a tuple")
        if len(result) == 4:
            observation, reward, done, info = result
        elif len(result) == 5:
            observation, reward, terminated, truncated, info = result
            done = bool(terminated) or bool(truncated)
        else:
            raise ValueError("unsupported environment step return signature")
        if not isinstance(observation, Mapping):
            raise TypeError("robosuite step observation must be a mapping")
        if not isinstance(info, Mapping):
            info = {"raw_info": info}
        self.elapsed_steps += 1
        timestamp = self.elapsed_steps * self.control_timestep_s
        return (
            observation_from_robosuite(observation, timestamp_s=timestamp),
            float(reward),
            bool(done),
            dict(info),
        )


def make_robosuite_manipulation_env(
    *,
    task: str = "Lift",
    robot: str = "Panda",
    control_timestep_s: float = 0.05,
    table_friction: tuple[float, float, float] = (1.0, 0.005, 0.0001),
) -> RobosuiteEnvAdapter:
    """Create a headless Lift or Stack manipulation simulation.

    The friction tuple is MuJoCo's sliding / torsional / rolling contact
    parameters for the table. It does not define independent static and
    kinetic friction coefficients; stick-slip behaviour arises from the
    contact solver's friction constraints.
    """
    if task not in {"Lift", "Stack"}:
        raise ValueError("task must be one of: Lift, Stack")
    if len(table_friction) != 3 or any(value < 0 for value in table_friction):
        raise ValueError("table_friction must contain three non-negative values")
    try:
        import robosuite
    except ImportError as exc:
        raise RuntimeError(
            "robosuite is optional; install Duna with "
            "pip install -e '.[robotics]' to enable this environment."
        ) from exc

    env = robosuite.make(
        env_name=task,
        robots=robot,
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        table_friction=table_friction,
    )
    return RobosuiteEnvAdapter(env, control_timestep_s=control_timestep_s)


def make_robosuite_lift_env(
    *,
    robot: str = "Panda",
    control_timestep_s: float = 0.05,
    table_friction: tuple[float, float, float] = (1.0, 0.005, 0.0001),
) -> RobosuiteEnvAdapter:
    """Backward-compatible Lift factory."""
    return make_robosuite_manipulation_env(
        task="Lift",
        robot=robot,
        control_timestep_s=control_timestep_s,
        table_friction=table_friction,
    )
