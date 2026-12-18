from __future__ import annotations

import json
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np

# The pytest console entry point may omit the repository root from sys.path.
REPOSITORY_ROOT = str(Path(__file__).resolve().parents[1])
if REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, REPOSITORY_ROOT)

from experiments.render_fure_physical_memory_demo import (
    BANNER,
    LEFT_TITLE,
    RIGHT_TITLE,
    compose_frame,
    render,
)


def _metrics() -> dict:
    return {
        "video": {"width": 1920, "height": 1080, "fps": 2},
        "scenario": {"seed": 401, "environment": "robosuite Lift", "robot": "Panda"},
        "baseline": {"post_perturbation_slip_mm": 3.1345, "actuation_authorized": False},
        "fure": {
            "post_perturbation_slip_mm": 0.6707,
            "memory_status_transitions": ["CURRENT", "STALE", "CURRENT"],
            "actuation_authorized": False,
        },
        "evidence_boundary": [
            "All rendering is MuJoCo / robosuite simulation; no physical robot is connected."
        ],
    }


def test_frame_dimensions_and_hud_safety_flags() -> None:
    source = np.zeros((1080, 1920, 3), dtype=np.uint8)
    frame = compose_frame(
        source,
        frame_index=1,
        total_frames=3,
        states=["CURRENT", "STALE", "CURRENT"],
        baseline_slip_mm=3.1345,
        fure_slip_mm=0.6707,
    )
    assert frame.shape == (1080, 1920, 3)
    assert frame.dtype == np.uint8
    assert "SIMULATION + OFFLINE BENCHMARK" in BANNER
    assert LEFT_TITLE.startswith("WITHOUT FURE")
    assert RIGHT_TITLE.startswith("WITH FURE")


def test_state_sequence_and_source_validation() -> None:
    from experiments.render_fure_physical_memory_demo import _state_sequence, _validate_source

    metrics = _metrics()
    _validate_source(metrics)
    assert _state_sequence(metrics) == ["CURRENT", "STALE", "CURRENT"]
    metrics["fure"]["actuation_authorized"] = True
    try:
        _validate_source(metrics)
    except ValueError:
        pass
    else:
        raise AssertionError("actuation_authorized=True must fail closed")


def test_offline_mp4_render_and_json_flags(tmp_path) -> None:
    source_mp4 = tmp_path / "source.mp4"
    source_json = tmp_path / "source.json"
    output_mp4 = tmp_path / "fure_physical_memory_os_demo.mp4"
    output_json = tmp_path / "fure_physical_memory_os_demo.json"
    frames = [np.full((1080, 1920, 3), value, dtype=np.uint8) for value in (20, 45)]
    writer = imageio.get_writer(str(source_mp4), fps=2, codec="libx264", macro_block_size=1)
    try:
        for frame in frames:
            writer.append_data(frame)
    finally:
        writer.close()
    source_json.write_text(json.dumps(_metrics()), encoding="utf-8")

    result = render(source_mp4, source_json, output_mp4, output_json)
    assert output_mp4.is_file() and output_mp4.stat().st_size > 512
    assert b"ftyp" in output_mp4.read_bytes()[:64]
    reader = imageio.get_reader(str(output_mp4))
    try:
        assert reader.get_data(0).shape == (1080, 1920, 3)
    finally:
        reader.close()

    saved = json.loads(output_json.read_text(encoding="utf-8"))
    assert result["simulation_only"] is True
    assert result["actuation_authorized"] is False
    assert all(item["simulation_only"] is True for item in saved["frame_safety"])
    assert all(item["actuation_authorized"] is False for item in saved["frame_safety"])
