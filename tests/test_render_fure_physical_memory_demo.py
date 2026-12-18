from __future__ import annotations

import json
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image

REPOSITORY_ROOT = str(Path(__file__).resolve().parents[1])
if REPOSITORY_ROOT not in sys.path:
    sys.path.insert(0, REPOSITORY_ROOT)

from experiments.render_fure_physical_memory_demo import (
    ACTUATION_AUTHORIZED,
    LANDSCAPE_SIZE,
    OFFLINE_ANALYSIS_ONLY,
    PORTRAIT_SIZE,
    SIMULATION_ONLY,
    _cinematic_grade_recorded_frame,
    _state_sequence,
    _validate_source,
    compose_landscape_frame,
    compose_portrait_frame,
    render,
)


def _metrics() -> dict:
    return {
        "video": {"width": 1920, "height": 1080, "fps": 20},
        "scenario": {"seed": 401, "environment": "robosuite Lift", "robot": "Panda"},
        "baseline": {
            "post_perturbation_slip_mm": 3.1345,
            "actuation_authorized": False,
        },
        "fure": {
            "post_perturbation_slip_mm": 0.6707,
            "memory_status_transitions": ["CURRENT", "STALE", "CURRENT"],
            "actuation_authorized": False,
        },
        "evidence_boundary": [
            "All rendering is MuJoCo / robosuite simulation; no physical robot is connected."
        ],
    }


def test_cinematic_grade_darkens_edges_and_separates_feeds() -> None:
    source = np.full((180, 320, 3), 150, dtype=np.uint8)
    baseline = _cinematic_grade_recorded_frame(source, variant="baseline")
    fure = _cinematic_grade_recorded_frame(source, variant="fure")

    assert baseline.shape == source.shape
    assert fure.shape == source.shape
    assert baseline.dtype == np.uint8
    assert fure.dtype == np.uint8
    assert int(baseline[0, 0].mean()) < int(baseline[90, 160].mean())
    assert not np.array_equal(baseline, fure)
    assert baseline[90, 160, 2] > baseline[90, 160, 0]


def test_composers_produce_minimalist_exact_aspect_ratios() -> None:
    source = np.zeros((1080, 1920, 3), dtype=np.uint8)
    source[:, :960] = (150, 160, 170)
    source[:, 960:] = (110, 150, 160)

    wide = compose_landscape_frame(source, frame_index=1, total_frames=3)
    tall = compose_portrait_frame(source, frame_index=1, total_frames=3)

    assert wide.shape == (LANDSCAPE_SIZE[1], LANDSCAPE_SIZE[0], 3)
    assert tall.shape == (PORTRAIT_SIZE[1], PORTRAIT_SIZE[0], 3)
    assert wide.dtype == np.uint8 and tall.dtype == np.uint8
    assert tuple(wide[0, 0]) == (0, 0, 0)
    assert tuple(tall[0, 0]) == (0, 0, 0)
    assert SIMULATION_ONLY is True
    assert OFFLINE_ANALYSIS_ONLY is True
    assert ACTUATION_AUTHORIZED is False


def test_source_validation_fails_closed_and_limits_evidence() -> None:
    metrics = _metrics()
    _validate_source(metrics)
    assert _state_sequence(metrics) == ["CURRENT", "STALE", "CURRENT"]

    unsafe = _metrics()
    unsafe["fure"]["actuation_authorized"] = True
    try:
        _validate_source(unsafe)
    except ValueError:
        pass
    else:
        raise AssertionError("actuation_authorized=True must fail closed")

    unverified = _metrics()
    unverified["baseline"]["post_perturbation_slip_mm"] = 99.0
    try:
        _validate_source(unverified)
    except ValueError:
        pass
    else:
        raise AssertionError("unverified Seed 401 measurements must be rejected")


def test_dual_mp4_gif_render_dimensions_and_per_frame_safety(tmp_path: Path) -> None:
    source_mp4 = tmp_path / "source.mp4"
    source_json = tmp_path / "source.json"
    output_wide = tmp_path / "fure_physical_memory_os_demo_16x9.mp4"
    output_tall = tmp_path / "fure_physical_memory_os_demo_9x16.mp4"
    output_json = tmp_path / "fure_physical_memory_os_demo.json"
    output_gif = tmp_path / "fure_physical_memory_os_demo_preview.gif"

    frames = []
    for value in (20, 45, 70):
        frame = np.empty((1080, 1920, 3), dtype=np.uint8)
        frame[:, :960] = (value, value + 10, value + 20)
        frame[:, 960:] = (value + 20, value + 35, value + 40)
        frames.append(frame)

    writer = imageio.get_writer(
        str(source_mp4), fps=20, codec="libx264", macro_block_size=1,
        ffmpeg_log_level="error",
    )
    try:
        for frame in frames:
            writer.append_data(frame)
    finally:
        writer.close()
    source_json.write_text(json.dumps(_metrics()), encoding="utf-8")

    result = render(
        source_mp4, source_json, output_wide, output_tall, output_json, output_gif
    )
    assert output_wide.is_file() and output_wide.stat().st_size > 512
    assert output_tall.is_file() and output_tall.stat().st_size > 512
    assert output_gif.is_file() and 0 < output_gif.stat().st_size < 5_000_000
    assert b"ftyp" in output_wide.read_bytes()[:64]
    assert b"ftyp" in output_tall.read_bytes()[:64]

    expected = {
        output_wide: (1080, 1920, 3),
        output_tall: (1920, 1080, 3),
    }
    for path, shape in expected.items():
        reader = imageio.get_reader(str(path))
        try:
            assert reader.count_frames() == len(frames)
            assert reader.get_data(0).shape == shape
            assert int(reader.get_meta_data()["fps"]) == 20
        finally:
            reader.close()

    saved = json.loads(output_json.read_text(encoding="utf-8"))
    assert result["simulation_only"] is True
    assert result["offline_analysis_only"] is True
    assert result["actuation_authorized"] is False
    assert saved["simulation_only"] is True
    assert saved["offline_analysis_only"] is True
    assert saved["actuation_authorized"] is False
    assert saved["render_style"].startswith("minimalist black-box")
    assert saved["recorded_results"]["baseline_slip_mm"] == 3.1345
    assert saved["recorded_results"]["fure_slip_mm"] == 0.6707
    assert saved["recorded_results"]["memory_status_transitions"] == [
        "CURRENT", "STALE", "CURRENT"
    ]
    assert saved["pme_v04_benchmark"]["probe_episodes_fure"] == 4
    assert saved["pme_v04_benchmark"]["probe_episodes_baseline"] == 12
    assert saved["cross_embodiment"]["offline_schema_benchmark"] == [
        "Panda", "SO-101", "UR5e"
    ]

    assert saved["preview_gif"]["width"] == 480
    assert saved["preview_gif"]["height"] == 270
    assert saved["preview_gif"]["size_bytes"] < 5_000_000
    with Image.open(output_gif) as preview:
        assert preview.format == "GIF"
        assert preview.size == (480, 270)
        assert preview.n_frames == saved["preview_gif"]["frames"]

    assert len(saved["frame_safety"]) == len(frames)
    assert len(saved["preview_gif_frame_safety"]) == saved["preview_gif"]["frames"]
    for records in (saved["frame_safety"], saved["preview_gif_frame_safety"]):
        assert all(row["simulation_only"] is True for row in records)
        assert all(row["offline_analysis_only"] is True for row in records)
        assert all(row["actuation_authorized"] is False for row in records)
