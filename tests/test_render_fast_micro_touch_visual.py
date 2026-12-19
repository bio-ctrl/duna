from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.render_fast_micro_touch_visual import (
    ACTUATION_AUTHORIZED,
    FPS,
    FRAMES_PER_SCENE,
    OBJECTS,
    OFFLINE_ANALYSIS_ONLY,
    OFFLINE_VISUALIZATION_ONLY,
    SIMULATION_ONLY,
    build_manifest,
    compose_frame,
)


def _videos() -> dict[str, dict[str, object]]:
    frames = len(OBJECTS) * FRAMES_PER_SCENE
    return {
        "16x9": {"file": "landscape.mp4", "width": 1920, "height": 1080, "fps": FPS, "frames": frames},
        "9x16": {"file": "portrait.mp4", "width": 1080, "height": 1920, "fps": FPS, "frames": frames},
    }


def test_four_distinct_objects_and_30fps_timeline() -> None:
    assert len(OBJECTS) == 4
    assert len({obj["id"] for obj in OBJECTS}) == 4
    assert {obj["shape"] for obj in OBJECTS} == {"sphere", "vial", "capsule", "cube"}
    assert FPS == 30
    assert FRAMES_PER_SCENE == 60


def test_frame_is_rgb_black_canvas_at_requested_size() -> None:
    frame = compose_frame(640, 640, 0, 240)
    assert frame.shape == (640, 640, 3)
    assert frame.dtype == np.uint8
    assert tuple(frame[0, 0]) == (0, 0, 0)


def test_each_object_scene_has_distinct_visual_content() -> None:
    samples = [compose_frame(640, 640, i*FRAMES_PER_SCENE, 240) for i in range(4)]
    assert all(not np.array_equal(samples[0], sample) for sample in samples[1:])


def test_invalid_frame_requests_fail_closed() -> None:
    with pytest.raises(ValueError):
        compose_frame(640, 640, 240, 240)
    with pytest.raises(ValueError):
        compose_frame(640, 640, 0, 120)
    with pytest.raises(ValueError):
        compose_frame(200, 200, 0, 240)


def test_root_and_per_frame_safety_flags_are_locked() -> None:
    manifest = build_manifest(_videos())
    assert manifest["simulation_only"] is True
    assert manifest["offline_visualization_only"] is True
    assert manifest["offline_analysis_only"] is True
    assert manifest["actuation_authorized"] is False
    assert manifest["physics_simulation_executed"] is False
    assert manifest["mujoco_executed"] is False
    assert manifest["robosuite_executed"] is False
    assert manifest["robot_model_loaded"] is False
    assert manifest["robot_control_executed"] is False
    assert manifest["measured_telemetry"] is False
    assert manifest["contact_force_n"] is None
    assert manifest["slip_value"] is None
    assert len(manifest["frame_safety"]) == 240
    for record in manifest["frame_safety"]:
        assert record["simulation_only"] is True
        assert record["offline_visualization_only"] is True
        assert record["offline_analysis_only"] is True
        assert record["actuation_authorized"] is False
        assert record["measured_telemetry"] is False
    assert SIMULATION_ONLY and OFFLINE_VISUALIZATION_ONLY and OFFLINE_ANALYSIS_ONLY
    assert ACTUATION_AUTHORIZED is False


def test_renderer_has_no_physics_or_robot_sdk_imports() -> None:
    source = (ROOT/"experiments"/"render_fast_micro_touch_visual.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert imports.isdisjoint({"mujoco", "robosuite", "roboticstoolbox", "franka_interface", "urx", "panda_py"})


def test_manifest_is_json_safe_and_reports_no_measurements() -> None:
    encoded = json.dumps(build_manifest(_videos()), allow_nan=False)
    assert '"measured_telemetry": false' in encoded
    assert '"contact_force_n": null' in encoded
    assert '"slip_value": null' in encoded
