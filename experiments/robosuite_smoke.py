"""CI smoke test for the optional robosuite Lift simulator adapter."""
from __future__ import annotations

import json

import numpy as np

from metis.adapters.robosuite import make_robosuite_lift_env


def main() -> None:
    adapter = make_robosuite_lift_env(robot="Panda")
    try:
        observation = adapter.reset()
        if not observation.values:
            raise RuntimeError("robosuite reset produced no numeric observations")

        low, high = adapter.env.action_spec
        action = np.zeros_like(low, dtype=float)
        action = np.clip(action, low, high)
        next_observation, reward, done, _ = adapter.step(action)
        if not next_observation.values or not np.isfinite(reward):
            raise RuntimeError("robosuite step produced invalid output")

        print(json.dumps({
            "status": "PASS",
            "robosuite_version": __import__("robosuite").__version__,
            "robot": "Panda",
            "task": "Lift",
            "reset_numeric_fields": len(observation.values),
            "step_numeric_fields": len(next_observation.values),
            "reward_finite": bool(np.isfinite(reward)),
            "done": done,
            "simulation_only": True,
        }, indent=2))
    finally:
        adapter.env.close()


if __name__ == "__main__":
    main()
