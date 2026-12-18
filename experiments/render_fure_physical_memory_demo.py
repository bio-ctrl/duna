"""Offline post-processor for the recorded Seed 401 split-screen video.

This module only reads an existing MP4/JSON artifact and adds presentation
overlays. It does not import or execute any simulator, controller, robot SDK,
or hardware interface. Every rendered frame is explicitly simulation-only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1920
HEIGHT = 1080
FPS_DEFAULT = 20
SIMULATION_ONLY = True
ACTUATION_AUTHORIZED = False
BANNER = (
    "FURE ROBOTICS — PHYSICAL MEMORY ENGINE | "
    "HARDWARE-AGNOSTIC TACTILE SAFETY (SIMULATION + OFFLINE BENCHMARK)"
)
LEFT_TITLE = "WITHOUT FURE — Fixed Baseline / No Physical Memory"
RIGHT_TITLE = "WITH FURE — Versioned Physical Memory + Fail-Closed Safety"
TICKER = (
    "PME v0.4: 4 vs 12 probes [-66.7%] | 1.587% vs 5.284% error | "
    "Offline Schema Transfer Benchmark: Panda → SO-101 → UR5e "
    "[Synthetic / Offline; not physical transfer evidence]"
)
DARK = (8, 15, 27)
WHITE = (244, 248, 252)
MUTED = (174, 188, 204)
CYAN = (72, 205, 220)
GREEN = (82, 205, 145)
AMBER = (245, 185, 75)
RED = (238, 100, 100)


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in paths:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _validate_source(metrics: dict[str, Any]) -> None:
    if metrics.get("scenario", {}).get("seed") != 401:
        raise ValueError("input metrics must describe the recorded Seed 401 trial")
    video = metrics.get("video", {})
    if (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
        raise ValueError("source video metadata must be 1920x1080")
    for panel in ("baseline", "fure"):
        record = metrics.get(panel)
        if not isinstance(record, dict) or record.get("actuation_authorized") is not False:
            raise ValueError(f"{panel} must explicitly set actuation_authorized=False")
    boundary = " ".join(metrics.get("evidence_boundary", [] )).lower()
    if "simulation" not in boundary or "physical robot" not in boundary:
        raise ValueError("source metrics must disclose simulation-only provenance")


def _state_sequence(metrics: dict[str, Any]) -> list[str]:
    states = metrics.get("fure", {}).get("memory_status_transitions", [])
    normalized = [str(state).upper() for state in states]
    if not normalized:
        normalized = ["CURRENT"]
    # Keep this as a sequence summary; source JSON does not provide event times.
    return normalized


def compose_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
    states: list[str],
    baseline_slip_mm: float,
    fure_slip_mm: float,
) -> np.ndarray:
    """Add truthful editorial overlays to one previously rendered RGB frame."""
    array = np.asarray(source)
    if array.shape != (HEIGHT, WIDTH, 3) or array.dtype != np.uint8:
        raise ValueError("source frame must be uint8 RGB with shape (1080, 1920, 3)")
    image = Image.fromarray(array, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(image)

    # The source footage remains visible; only its existing header/footer bands
    # are covered by new editorial labels.
    draw.rectangle((0, 0, WIDTH, 72), fill=DARK + (255,))
    draw.text((30, 18), BANNER, font=_font(25, True), fill=WHITE)

    draw.rectangle((0, 72, WIDTH // 2, 132), fill=(17, 29, 45, 255))
    draw.rectangle((WIDTH // 2, 72, WIDTH, 132), fill=(17, 29, 45, 255))
    draw.text((24, 88), LEFT_TITLE, font=_font(22, True), fill=WHITE)
    draw.text((984, 88), RIGHT_TITLE, font=_font(22, True), fill=WHITE)

    draw.rounded_rectangle((26, 142, 330, 190), radius=12, fill=(80, 28, 32, 238))
    draw.text((42, 154), "NO MEMORY / BLIND REUSE", font=_font(18, True), fill=RED)
    draw.rounded_rectangle((970, 142, 1330, 190), radius=12, fill=(18, 64, 51, 238))
    draw.text((988, 154), "ACTUATION LOCK: FALSE", font=_font(18, True), fill=GREEN)

    # Slip values are final measured values from the original run JSON, not
    # fabricated per-frame live counters.
    draw.text(
        (30, 202),
        f"RECORDED FINAL SLIP: {baseline_slip_mm:.2f} mm",
        font=_font(20, True),
        fill=AMBER,
    )
    draw.text(
        (984, 202),
        f"RECORDED FINAL SLIP: {fure_slip_mm:.2f} mm",
        font=_font(20, True),
        fill=GREEN,
    )
    draw.text(
        (30, 234),
        "CONTACT-WRENCH PROXY: SIMULATOR-DERIVED; NOT CALIBRATED SENSOR DATA",
        font=_font(14, True),
        fill=AMBER,
    )
    draw.text(
        (984, 234),
        "CONTACT-WRENCH PROXY: OFFLINE DISPLAY ONLY",
        font=_font(14, True),
        fill=CYAN,
    )

    # State sequence is presented as an ordered summary because the source
    # metrics preserve transition labels but not per-transition timestamps.
    slot = min(len(states) - 1, (frame_index * len(states)) // max(total_frames, 1))
    current = states[slot]
    labels = ["v1 CURRENT", "ANOMALY: STALE", "v2 CURRENT"]
    draw.rounded_rectangle((984, 270, 1435, 324), radius=10, fill=(14, 37, 55, 238))
    draw.text((1000, 285), f"MEMORY SEQUENCE: {current}", font=_font(19, True), fill=CYAN)
    draw.text((984, 332), " → ".join(labels), font=_font(17, True), fill=WHITE)

    draw.rectangle((0, HEIGHT - 104, WIDTH, HEIGHT), fill=DARK + (255,))
    draw.text((26, HEIGHT - 91), TICKER, font=_font(17, True), fill=WHITE)
    draw.text(
        (26, HEIGHT - 56),
        "MuJoCo / robosuite Simulation  |  simulation_only=True  |  "
        "actuation_authorized=False  |  Seed 401 illustrative calibration trial",
        font=_font(17),
        fill=GREEN,
    )
    draw.text(
        (26, HEIGHT - 28),
        "Not physical validation • not a certified safety function • "
        "cross-arm ticker is synthetic/offline schema scope only",
        font=_font(14),
        fill=MUTED,
    )
    return np.asarray(image.convert("RGB"), dtype=np.uint8)


def render(
    input_mp4: Path,
    input_json: Path,
    output_mp4: Path,
    output_json: Path,
) -> dict[str, Any]:
    metrics = json.loads(input_json.read_text(encoding="utf-8"))
    _validate_source(metrics)
    states = _state_sequence(metrics)
    baseline_slip = float(metrics["baseline"]["post_perturbation_slip_mm"])
    fure_slip = float(metrics["fure"]["post_perturbation_slip_mm"])

    reader = imageio.get_reader(str(input_mp4))
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(
        str(output_mp4), fps=int(metrics["video"].get("fps", FPS_DEFAULT)),
        codec="libx264", quality=8, pixelformat="yuv420p",
        macro_block_size=1, ffmpeg_log_level="error",
    )
    frame_count = 0
    frame_safety: list[dict[str, Any]] = []
    try:
        count = int(reader.count_frames())
        for index, frame in enumerate(reader):
            composed = compose_frame(
                frame, frame_index=index, total_frames=count, states=states,
                baseline_slip_mm=baseline_slip, fure_slip_mm=fure_slip,
            )
            writer.append_data(composed)
            frame_safety.append({
                "frame": index,
                "simulation_only": SIMULATION_ONLY,
                "actuation_authorized": ACTUATION_AUTHORIZED,
            })
            frame_count += 1
    finally:
        writer.close()
        reader.close()

    if frame_count == 0:
        raise ValueError("source video contains no frames")
    with output_mp4.open("rb") as stream:
        if b"ftyp" not in stream.read(64):
            raise RuntimeError("rendered output is not a valid MP4 container")

    result = {
        "artifact": output_mp4.name,
        "source_artifact": input_mp4.name,
        "video": {
            "width": WIDTH, "height": HEIGHT,
            "fps": int(metrics["video"].get("fps", FPS_DEFAULT)),
            "frames": frame_count, "codec": "H.264 / libx264",
        },
        "scenario": metrics["scenario"],
        "recorded_results": {
            "baseline_slip_mm": baseline_slip,
            "fure_slip_mm": fure_slip,
            "memory_status_transitions": states,
        },
        "cross_embodiment_ticker": {
            "label": "Offline Schema Transfer Benchmark",
            "embodiments": ["Panda", "SO-101", "UR5e"],
            "evidence_type": "synthetic/offline schema scope; not physical transfer evidence",
        },
        "simulation_only": SIMULATION_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "frame_safety": frame_safety,
        "evidence_boundary": metrics["evidence_boundary"] + [
            "This upgraded MP4 is a post-processed replay of a previously rendered simulation artifact.",
            "Displayed slip values are recorded final run metrics, not invented per-frame live counters.",
            "Cross-embodiment ticker is an offline schema-scope disclosure, not a physical transfer result.",
            "Every HUD frame sets simulation_only=True and actuation_authorized=False.",
        ],
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-mp4", type=Path, required=True)
    parser.add_argument("--input-json", type=Path, required=True)
    parser.add_argument("--output-mp4", type=Path, default=Path("artifacts/fure_physical_memory_os_demo.mp4"))
    parser.add_argument("--output-json", type=Path, default=Path("artifacts/fure_physical_memory_os_demo.json"))
    args = parser.parse_args()
    result = render(args.input_mp4, args.input_json, args.output_mp4, args.output_json)
    print(json.dumps({k: v for k, v in result.items() if k != "frame_safety"}, indent=2))
    print(f"MP4: {args.output_mp4}")
    print(f"JSON: {args.output_json}")


if __name__ == "__main__":
    main()
