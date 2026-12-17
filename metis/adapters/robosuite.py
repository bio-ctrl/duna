"""Optional robosuite observation adapter.

The conversion utility is intentionally independent of the robosuite import so
METIS's core package remains lightweight and the adapter can be unit-tested
without installing a simulator environment.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from metis.types import Observation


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


def observation_from_robosuite(
    observation: Mapping[str, Any],
    *,
    timestamp_s: float,
    source: str = "robosuite",
) -> Observation:
    """Convert a robosuite observation dictionary into a METIS Observation.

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
            "robosuite is optional; install METIS with "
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
