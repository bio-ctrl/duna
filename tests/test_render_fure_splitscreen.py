from __future__ import annotations

import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np

# pytest's console entry point may add tests/ but not the repository root.
# Add the root explicitly so experiments resolves as a namespace package.
REPOSITORY_ROOT = str(Path(__file__).resolve().parents[1])
if REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, REPOSITORY_ROOT)

from experiments.render_fure_splitscreen import (
    compose_split_frame,
    extract_events,
    write_mp4,
)


def _sample(memory: str, stage: str, step: int) -> dict:
    return {
        "step": step,
        "sim_time_s": step / 20.0,
        "stage": stage,
        "memory_status": memory,
        "slip_mm": 0.65,
        "contact_wrench_ratio": 0.12,
        "contact_wrench_utilization": 1 / 0.12,
        "safety_authorized": False,
        "simulation_only": True,
    }


def test_hud_composition_produces_requested_split_frame() -> None:
    left = np.full((90, 160, 3), 35, dtype=np.uint8)
    right = np.full((90, 160, 3), 80, dtype=np.uint8)
    composed = compose_split_frame(
        left,
        right,
        _sample("NOT USED", "FIXED BASELINE LIFT — NO REFLEX", 20),
        _sample("CURRENT", "GENTLE LIFT — SLEW LIMITED", 20),
        frame_index=2,
        total_frames=8,
        output_width=640,
        output_height=360,
    )

    assert composed.shape == (360, 640, 3)
    assert composed.dtype == np.uint8
    assert np.unique(composed.reshape(-1, 3), axis=0).shape[0] > 3


def test_event_timeline_records_memory_state_transitions() -> None:
    samples = [
        _sample("CURRENT", "PRE-CHANGE MEMORY: CURRENT", 10),
        _sample("STALE", "CONTACT RESIDUAL / MEMORY STALE / PROBE", 11),
        _sample("CURRENT", "POST-PROBE STABILIZATION", 13),
    ]
    events = extract_events(samples)
    memory_events = [event["label"] for event in events if event["kind"] == "memory"]

    assert memory_events == ["MEMORY CURRENT", "MEMORY STALE", "MEMORY CURRENT"]


def test_mp4_export_writes_readable_artifact(tmp_path) -> None:
    first = np.zeros((64, 64, 3), dtype=np.uint8)
    second = np.full((64, 64, 3), 180, dtype=np.uint8)
    output = write_mp4([first, second], tmp_path / "test.mp4", fps=5)

    assert output.is_file()
    assert output.stat().st_size > 512
    with output.open("rb") as stream:
        assert b"ftyp" in stream.read(64)

    reader = imageio.get_reader(str(output))
    try:
        decoded = reader.get_data(0)
    finally:
        reader.close()
    assert decoded.shape == (64, 64, 3)
