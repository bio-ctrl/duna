import numpy as np
import pytest

from metis.adapters.robosuite import (
    flatten_numeric_observation,
    observation_from_robosuite,
)


def test_robosuite_observation_conversion_flattens_numeric_values():
    values = flatten_numeric_observation({
        "robot0_eef_pos": np.array([0.1, 0.2, 0.3]),
        "robot0_gripper_qpos": [0.0, 1.0],
        "instruction": "pick up the cube",
        "nested": {"force": 2.5},
        "invalid": [float("nan"), float("inf")],
    })
    assert values["robot0_eef_pos[0]"] == pytest.approx(0.1)
    assert values["robot0_eef_pos[2]"] == pytest.approx(0.3)
    assert values["robot0_gripper_qpos[1]"] == pytest.approx(1.0)
    assert values["nested.force"] == pytest.approx(2.5)
    assert "instruction" not in values
    assert "invalid[0]" not in values


def test_robosuite_observation_requires_numeric_data():
    with pytest.raises(ValueError, match="numeric"):
        observation_from_robosuite(
            {"instruction": "do a task"},
            timestamp_s=1.0,
        )


def test_robosuite_observation_records_source_and_time():
    result = observation_from_robosuite(
        {"robot0_eef_pos": [0.0, 0.1, 0.2]},
        timestamp_s=3.5,
    )
    assert result.timestamp_s == 3.5
    assert result.source == "robosuite"
    assert result.values["robot0_eef_pos[1]"] == pytest.approx(0.1)



class FakeRobosuiteEnv:
    def __init__(self, five_tuple=False):
        self.five_tuple = five_tuple
        self.steps = 0

    def reset(self):
        obs = {"robot0_eef_pos": [0.0, 0.1, 0.2]}
        return (obs, {}) if self.five_tuple else obs

    def step(self, action):
        self.steps += 1
        obs = {"robot0_eef_pos": [0.1 * self.steps, 0.1, 0.2]}
        if self.five_tuple:
            return obs, 1.0, self.steps >= 2, False, {"action": action}
        return obs, 1.0, self.steps >= 2, {"action": action}


def test_robosuite_env_adapter_supports_four_tuple_api():
    from metis.adapters.robosuite import RobosuiteEnvAdapter

    adapter = RobosuiteEnvAdapter(FakeRobosuiteEnv(), control_timestep_s=0.02)
    initial = adapter.reset()
    next_obs, reward, done, info = adapter.step([0.0])
    assert initial.timestamp_s == 0.0
    assert next_obs.timestamp_s == pytest.approx(0.02)
    assert reward == 1.0
    assert not done
    assert info["action"] == [0.0]


def test_robosuite_env_adapter_supports_gymnasium_five_tuple_api():
    from metis.adapters.robosuite import RobosuiteEnvAdapter

    adapter = RobosuiteEnvAdapter(FakeRobosuiteEnv(five_tuple=True))
    adapter.reset()
    _, _, done, _ = adapter.step([0.0])
    assert not done
    _, _, done, _ = adapter.step([0.0])
    assert done



def test_robosuite_task_factory_rejects_unknown_task_before_import():
    from metis.adapters.robosuite import make_robosuite_manipulation_env

    with pytest.raises(ValueError, match="Lift, Stack"):
        make_robosuite_manipulation_env(task="UnknownTask")


def test_robosuite_task_factory_rejects_invalid_friction_profile_before_import():
    from metis.adapters.robosuite import make_robosuite_manipulation_env

    with pytest.raises(ValueError, match="three non-negative"):
        make_robosuite_manipulation_env(table_friction=(1.0, -0.1, 0.0))
