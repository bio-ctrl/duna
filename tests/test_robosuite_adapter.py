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
