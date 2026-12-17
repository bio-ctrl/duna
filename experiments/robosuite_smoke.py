"""CI smoke test for two robosuite arms and contact-rich tasks.

This verifies simulator availability and observation/contact access only. It
does not establish a successful pick, lift, stack, slip recovery, or hardware
transfer.
"""
from __future__ import annotations

import json

import numpy as np

from metis.adapters.robosuite import make_robosuite_manipulation_env


def main() -> None:
    results = []
    scenarios = [
        ("Panda", "Lift", (1.0, 0.005, 0.0001)),
        ("UR5e", "Lift", (1.0, 0.005, 0.0001)),
        ("Panda", "Stack", (1.0, 0.005, 0.0001)),
        ("UR5e", "Stack", (0.05, 0.005, 0.0001)),
    ]

    for robot, task, table_friction in scenarios:
        adapter = make_robosuite_manipulation_env(
            robot=robot,
            task=task,
            table_friction=table_friction,
        )
        try:
            observation = adapter.reset()
            if not observation.values:
                raise RuntimeError(f"{robot}/{task} reset had no numeric observations")

            initial_contacts = int(adapter.env.sim.data.ncon)
            low, high = adapter.env.action_spec
            action = np.clip(np.zeros_like(low, dtype=float), low, high)
            next_observation, reward, done, _ = adapter.step(action)
            final_contacts = int(adapter.env.sim.data.ncon)

            if not next_observation.values or not np.isfinite(reward):
                raise RuntimeError(f"{robot}/{task} produced invalid simulation output")

            results.append({
                "robot": robot,
                "task": task,
                "table_friction": list(table_friction),
                "reset_numeric_fields": len(observation.values),
                "step_numeric_fields": len(next_observation.values),
                "initial_contact_count": initial_contacts,
                "final_contact_count": final_contacts,
                "reward_finite": bool(np.isfinite(reward)),
                "done": done,
                "simulation_only": True,
            })
        finally:
            adapter.env.close()

    print(json.dumps({
        "status": "PASS",
        "robosuite_version": __import__("robosuite").__version__,
        "scenarios": results,
        "coverage": {
            "robot_embodiments": sorted({row["robot"] for row in results}),
            "manipulation_tasks": sorted({row["task"] for row in results}),
            "friction_profiles": len({tuple(row["table_friction"]) for row in results}),
        },
        "claim_boundary": (
            "Environment/reset/step smoke only; no successful manipulation, "
            "physical robot, or sim-to-real result is asserted."
        ),
    }, indent=2))


if __name__ == "__main__":
    main()
