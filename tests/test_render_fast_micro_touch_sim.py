from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.render_fast_micro_touch_sim import (  # noqa: E402
    FPS,
    OBJECTS,
    SCENE_FRAMES,
    TOTAL_FRAMES,
    OFFLINE_ANALYSIS_ONLY,
    build_manifest,
    compose_frame,
)


@pytest.mark.parametrize("width,height", [(1920, 1080), (1080, 1920)])
def test_composition_has_expected_dimensions_and_rgb(width: int, height: int) -> None:
    frame = compose_frame(width, height, 0)
    assert frame.shape == (height, width, 3)
    assert frame.dtype == np.uint8


def test_four_objects_are_present_in_consecutive_45_frame_scenes() -> None:
    manifest = build_manifest()
    assert len(OBJECTS) == 4
    assert FPS == 30
    assert SCENE_FRAMES == 45
    assert TOTAL_FRAMES == 180
    assert manifest["duration_seconds"] == 6
    assert [row["object_id"] for row in manifest["frame_safety"][::45]] == [
        item["id"] for item in OBJECTS
    ]


def test_manifest_and_every_frame_are_fail_closed() -> None:
    manifest = build_manifest()
    assert manifest["concept_visualization"] is True
    assert manifest["simulation_only"] is True
    assert OFFLINE_ANALYSIS_ONLY is True
    assert manifest["offline_analysis_only"] is True
    assert manifest["actuation_authorized"] is False
    assert manifest["physics_simulation_executed"] is False
    assert manifest["mujoco_executed"] is False
    assert manifest["robosuite_executed"] is False
    assert manifest["robot_control_executed"] is False
    assert manifest["measured_contact_forces"] is None
    assert manifest["measured_slip_values"] is None
    assert len(manifest["frame_safety"]) == TOTAL_FRAMES
    for frame in manifest["frame_safety"]:
        assert frame["concept_visualization"] is True
        assert frame["simulation_only"] is True
        assert frame["offline_analysis_only"] is True
        assert frame["actuation_authorized"] is False
        assert frame["static_articulated_arm_visual"] is True
        assert frame["robot_arm_motion_executed"] is False
        assert frame["gripper_motion_executed"] is False
        assert frame["object_interaction_executed"] is False
        assert frame["measured_contact_force_n"] is None
        assert frame["measured_slip_mm"] is None
        assert frame["robot_control_executed"] is False


def test_all_object_parameters_are_explicitly_illustrative() -> None:
    objects = build_manifest()["objects"]
    assert len(objects) == 4
    assert all(item["values_are_illustrative"] for item in objects)
    assert all(item["measured"] is False for item in objects)
    assert objects[0]["parameters"]["force_limit_n"] == 0.60
    assert objects[1]["parameters"]["friction_coefficient"] == 0.09
    assert objects[2]["parameters"]["mass_kg"] == 0.010
    assert objects[3]["parameters"]["mass_kg"] == 0.180
    assert objects[3]["parameters"]["relative_mass_vs_capsule"] == 18


def test_historical_receipts_are_separate_and_not_upgraded_to_validation() -> None:
    receipts = build_manifest()["separate_historical_receipts"]
    assert receipts["seed_401"]["baseline_slip_mm"] == 3.1345
    assert receipts["seed_401"]["fure_slip_mm"] == 0.6707
    assert receipts["seed_401"]["aggregate_calibration_gate_passed"] is False
    assert receipts["pme_v0_4"]["mean_probe_episodes_per_four_sessions"] == {
        "memory": 4, "cold_start": 12
    }


def test_visualizer_has_no_robot_simulator_or_control_imports() -> None:
    source = (ROOT / "experiments" / "render_fast_micro_touch_sim.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert "mujoco" not in imports
    assert "robosuite" not in imports
    assert "lerobot" not in imports


def test_invalid_frame_indices_and_dimensions_are_rejected() -> None:
    with pytest.raises(ValueError):
        compose_frame(800, 800, 0)
    with pytest.raises(ValueError):
        compose_frame(1920, 1080, TOTAL_FRAMES)



def test_manifest_describes_static_two_link_arm_and_open_parallel_claw():
    contract = build_manifest()["arm_visual_contract"]
    assert contract["links"] == 2
    assert contract["joints"] == ["shoulder", "elbow", "wrist"]
    assert contract["wrist_housing"] is True
    assert contract["gripper"] == "open_parallel_two_finger"
    assert contract["pose"] == "static_reference"
    assert contract["arm_motion"] is False
    assert contract["gripper_motion"] is False
    assert contract["object_contact"] is False


def test_renderer_uses_static_arm_art_and_no_animated_finger_helper():
    source = (ROOT / "experiments" / "render_fast_micro_touch_sim.py").read_text(encoding="utf-8")
    assert "def _articulated_arm_art(" in source
    assert "_articulated_arm_art(draw, cx, art_top, arm_scale, arm_accent)" in source
    assert "_decorative_finger_rims" not in source
    assert "np.sin(phase" not in source
    assert "arm and claw artwork stay fixed" in source
