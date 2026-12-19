from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.render_gentle_touch_showdown import (  # noqa: E402
    ACTUATION_AUTHORIZED,
    FPS,
    OFFLINE_ANALYSIS_ONLY,
    SIMULATION_ONLY,
    build_manifest,
    compose_frame,
)


def test_composed_frames_are_rgb_black_canvas_at_requested_size() -> None:
    frame = compose_frame(640, 640, frame_index=0, total_frames=4)
    assert frame.shape == (640, 640, 3)
    assert frame.dtype == np.uint8
    assert tuple(frame[0, 0]) == (0, 0, 0)


def test_frame_timeline_switches_between_two_concept_scenarios() -> None:
    first = compose_frame(640, 640, frame_index=0, total_frames=4)
    second = compose_frame(640, 640, frame_index=2, total_frames=4)
    assert not np.array_equal(first, second)


def test_invalid_frame_requests_fail_closed() -> None:
    with pytest.raises(ValueError):
        compose_frame(640, 640, frame_index=4, total_frames=4)
    with pytest.raises(ValueError):
        compose_frame(200, 200, frame_index=0, total_frames=4)


def test_manifest_contains_all_required_safety_flags_per_frame() -> None:
    manifest = build_manifest(
        4,
        {
            "16x9": {"file": "landscape.mp4", "width": 1920, "height": 1080, "fps": FPS, "frames": 4},
            "9x16": {"file": "portrait.mp4", "width": 1080, "height": 1920, "fps": FPS, "frames": 4},
        },
    )
    assert manifest["simulation_only"] is True
    assert manifest["offline_analysis_only"] is True
    assert manifest["actuation_authorized"] is False
    assert manifest["physics_simulation_executed"] is False
    assert manifest["telemetry"]["measured"] is False
    assert manifest["telemetry"]["values"] is None
    assert len(manifest["frame_safety"]) == 4
    assert all(frame["simulation_only"] is True for frame in manifest["frame_safety"])
    assert all(frame["offline_analysis_only"] is True for frame in manifest["frame_safety"])
    assert all(frame["actuation_authorized"] is False for frame in manifest["frame_safety"])
    assert SIMULATION_ONLY is True
    assert OFFLINE_ANALYSIS_ONLY is True
    assert ACTUATION_AUTHORIZED is False


def test_renderer_has_no_simulator_or_robot_control_imports() -> None:
    source = (ROOT / "experiments" / "render_gentle_touch_showdown.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert "mujoco" not in imports
    assert "robosuite" not in imports
    assert "roboticstoolbox" not in imports


def test_manifest_rejects_empty_frame_timeline() -> None:
    with pytest.raises(ValueError):
        build_manifest(0, {})
