from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.render_cyberpunk_multi_object_film import (  # noqa: E402
    TOTAL_FRAMES,
    build_manifest,
    compose_frame,
)


@pytest.mark.parametrize("width,height", [(1920, 1080), (1080, 1920)])
def test_frame_has_requested_rgb_shape_and_obsidian_background(width, height):
    frame = compose_frame(width, height, 0)
    assert frame.shape == (height, width, 3)
    assert frame.dtype == np.uint8
    assert tuple(frame[20, 20]) == (5, 7, 13)


def test_three_scenarios_fill_nine_seconds_at_twenty_fps():
    manifest = build_manifest()
    assert manifest["fps"] == 20
    assert manifest["duration_seconds"] == 9
    assert manifest["total_frames"] == TOTAL_FRAMES == 180
    assert [row["scenario_id"] for row in manifest["frame_safety"][::60]] == [
        "fragile_bio_target",
        "slick_low_friction_cylinder",
        "unexpected_four_x_payload",
    ]


def test_all_root_and_frame_safety_flags_are_fail_closed():
    manifest = build_manifest()
    assert manifest["simulation_only"] is True
    assert manifest["offline_analysis_only"] is True
    assert manifest["actuation_authorized"] is False
    assert manifest["physics_simulation_executed"] is False
    assert manifest["measured_multi_object_telemetry"] is None
    assert len(manifest["frame_safety"]) == 180
    for row in manifest["frame_safety"]:
        assert row["simulation_only"] is True
        assert row["offline_analysis_only"] is True
        assert row["actuation_authorized"] is False
        assert row["measured_multi_object_telemetry"] is False


def test_concept_parameters_are_not_misreported_as_measurements():
    manifest = build_manifest()
    assert all(row["values_are_illustrative"] is True for row in manifest["scenario_parameters"])
    assert all(row["measured"] is False for row in manifest["scenario_parameters"])
    receipts = manifest["separate_historical_receipts"]
    assert receipts["seed_401"]["baseline_slip_mm"] == 3.1345
    assert receipts["seed_401"]["fure_slip_mm"] == 0.6707
    assert receipts["seed_401"]["aggregate_calibration_gate_passed"] is False
    assert receipts["pme_v0_4"]["mean_probe_episodes_per_four_sessions"] == {
        "metis_memory": 4, "cold_start": 12
    }


def test_visualizer_has_no_simulator_or_robot_execution_imports():
    source = (ROOT / "experiments" / "render_cyberpunk_multi_object_film.py").read_text(encoding="utf-8")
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


def test_unsupported_size_and_frame_index_are_rejected():
    with pytest.raises(ValueError):
        compose_frame(640, 640, 0)
    with pytest.raises(ValueError):
        compose_frame(1920, 1080, TOTAL_FRAMES)
