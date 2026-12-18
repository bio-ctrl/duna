"""Render a minimalist cinematic reveal from an existing Seed 401 recording.

This is offline media post-processing only. It does not import or execute a
simulator, controller, robot SDK, driver, or hardware interface.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 20
SOURCE_WIDTH = 1920
SOURCE_HEIGHT = 1080
LANDSCAPE_SIZE = (1920, 1080)
PORTRAIT_SIZE = (1080, 1920)
PREVIEW_GIF_SIZE = (480, 270)
PREVIEW_GIF_MAX_BYTES = 5_000_000
PREVIEW_SAMPLE_EVERY = 6
PREVIEW_FRAME_DURATION_MS = 300

SIMULATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False

BASELINE_SLIP_MM = 3.1345
FURE_SLIP_MM = 0.6707
SLIP_REDUCTION_PCT = (1.0 - FURE_SLIP_MM / BASELINE_SLIP_MM) * 100.0
PME_V04_PROBES = (4, 12)
PME_V04_HIGH_NOISE_ERROR_PCT = (1.587, 5.284)

BLACK = "#000000"
WHITE = "#F5F7FA"
SILVER = "#A6ADB7"
MUTED = "#656D78"
HAIRLINE = "#25282D"
CRIMSON = "#EF4444"
ICE_BLUE = "#38BDF8"
AMBER = "#F59E0B"
EMERALD = "#10B981"

STATE_LABELS = ("CURRENT", "STALE", "CURRENT")
STATE_COLORS = (ICE_BLUE, AMBER, EMERALD)


def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    try:
        return ImageFont.truetype(path, size=size)
    except OSError:
        return ImageFont.load_default()


def _text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    size: int,
    color: str = WHITE,
    bold: bool = False,
) -> None:
    draw.text(xy, value, font=_font(size, bold), fill=_rgb(color))


def _tracked(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    size: int,
    color: str = WHITE,
    spacing: int = 3,
    bold: bool = False,
) -> None:
    font = _font(size, bold)
    x, y = xy
    for char in value:
        draw.text((x, y), char, font=font, fill=_rgb(color))
        x += int(draw.textlength(char, font=font)) + spacing


def _fit_cover(source: np.ndarray, size: tuple[int, int]) -> Image.Image:
    image = Image.fromarray(source, mode="RGB")
    target_w, target_h = size
    scale = max(target_w / image.width, target_h / image.height)
    resized = image.resize(
        (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
        Image.Resampling.LANCZOS,
    )
    left = (resized.width - target_w) // 2
    top = (resized.height - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _cinematic_grade_recorded_frame(
    source: np.ndarray,
    *,
    variant: str = "fure",
) -> np.ndarray:
    """Apply a high-contrast S-curve and vignette to existing RGB pixels."""
    if source.dtype != np.uint8 or source.ndim != 3 or source.shape[2] != 3:
        raise ValueError("cinematic grade expects uint8 RGB pixels")
    pixels = source.astype(np.float32) / 255.0
    # Filmic S-curve: compressed highlights, deeper mid-tone separation.
    pixels = np.clip((pixels - 0.5) * 1.32 + 0.5, 0.0, 1.0)
    luminance = (
        0.2126 * pixels[:, :, 0]
        + 0.7152 * pixels[:, :, 1]
        + 0.0722 * pixels[:, :, 2]
    )
    if variant == "baseline":
        pixels = luminance[:, :, None] * np.array([0.86, 0.91, 1.02], dtype=np.float32)
        pixels = np.clip(pixels, 0.0, 1.0)
    elif variant == "fure":
        pixels[:, :, 0] *= 0.96
        pixels[:, :, 1] *= 1.015
        pixels[:, :, 2] *= 1.045
    else:
        raise ValueError("variant must be 'baseline' or 'fure'")

    height, width = source.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = (xx - (width - 1) / 2) / max(width / 2, 1.0)
    ny = (yy - (height - 1) / 2) / max(height / 2, 1.0)
    radius = np.sqrt(nx * nx + ny * ny)
    vignette = np.clip(1.0 - 0.68 * np.maximum(radius - 0.18, 0.0) ** 1.55, 0.18, 1.0)
    pixels *= vignette[:, :, None]
    return np.clip(pixels * 255.0, 0, 255).astype(np.uint8)


def _feed_pair(source: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if source.shape != (SOURCE_HEIGHT, SOURCE_WIDTH, 3) or source.dtype != np.uint8:
        raise ValueError("source frame must be uint8 RGB with shape (1080, 1920, 3)")
    # The archived source is a side-by-side Seed 401 comparison recording.
    midpoint = SOURCE_WIDTH // 2
    left = source[:, :midpoint, :]
    right = source[:, midpoint:, :]
    return (
        _cinematic_grade_recorded_frame(left, variant="baseline"),
        _cinematic_grade_recorded_frame(right, variant="fure"),
    )


def _state_slot(frame_index: int, total_frames: int) -> int:
    # Ordered editorial progression only: source transitions have no timestamps.
    return min(2, (frame_index * 3) // max(total_frames, 1))


def _draw_indicator(
    draw: ImageDraw.ImageDraw,
    center: tuple[int, int],
    color: str,
    radius: int = 8,
) -> None:
    x, y = center
    draw.ellipse(
        (x - radius - 5, y - radius - 5, x + radius + 5, y + radius + 5),
        outline=_rgb(color),
        width=2,
    )
    draw.ellipse(
        (x - radius, y - radius, x + radius, y + radius),
        fill=_rgb(color),
    )


def _draw_feed(
    canvas: Image.Image,
    frame: np.ndarray,
    *,
    box: tuple[int, int, int, int],
    label: str,
    indicator: str,
    indicator_color: str,
) -> None:
    x, y, width, height = box
    feed = _fit_cover(frame, (width, height))
    canvas.paste(feed, (x, y))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x, y, x + width, y + height), outline=_rgb(HAIRLINE), width=1)
    _tracked(draw, (x + 18, y + 15), label, 13, SILVER, spacing=2, bold=True)
    _draw_indicator(draw, (x + width - 28, y + 26), indicator_color, radius=6)
    _text(draw, (x + 18, y + height - 34), indicator, 11, SILVER, True)


def _draw_landscape_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    left, right = _feed_pair(source)
    canvas = Image.new("RGB", LANDSCAPE_SIZE, _rgb(BLACK))
    draw = ImageDraw.Draw(canvas)

    _tracked(draw, (84, 48), "FURE", 30, WHITE, spacing=7, bold=True)
    draw.line((198, 47, 198, 84), fill=_rgb(HAIRLINE), width=1)
    _tracked(draw, (226, 58), "PHYSICAL MEMORY ENGINE", 19, WHITE, spacing=4)
    _text(
        draw, (84, 104),
        "MUJOCO SIMULATION BENCHMARK  ·  ACTUATION LOCKED (FALSE)",
        12, MUTED, True,
    )

    feed_y, feed_h, feed_w, gap = 140, 760, 700, 60
    left_x = 230
    right_x = left_x + feed_w + gap
    _draw_feed(
        canvas, left, box=(left_x, feed_y, feed_w, feed_h),
        label="WITHOUT FURE", indicator="BLIND POLICY", indicator_color=CRIMSON,
    )
    _draw_feed(
        canvas, right, box=(right_x, feed_y, feed_w, feed_h),
        label="WITH FURE", indicator=STATE_LABELS[_state_slot(frame_index, total_frames)],
        indicator_color=STATE_COLORS[_state_slot(frame_index, total_frames)],
    )

    draw = ImageDraw.Draw(canvas)
    _text(draw, (left_x, 916), "3.13 mm", 58, WHITE, True)
    _tracked(draw, (left_x + 4, 982), "BLIND POLICY SLIP", 11, SILVER, spacing=3, bold=True)
    _text(draw, (right_x, 916), "0.67 mm", 58, WHITE, True)
    _tracked(draw, (right_x + 4, 982), "-78.6% SLIP  ·  CURRENT → STALE → CURRENT", 10, SILVER, spacing=1, bold=True)

    draw.line((84, 1010, 1836, 1010), fill=_rgb(HAIRLINE), width=1)
    footer = (
        "PME v0.4: 4 vs 12 Probes (-66.7%)   ·   "
        "High-Noise Error: 1.59% vs 5.28%   ·   "
        "Panda → SO-101 → UR5e (Offline Schema)"
    )
    _text(draw, (84, 1018), footer, 12, SILVER, True)
    _text(
        draw, (84, 1042),
        "simulation_only=True  |  actuation_authorized=False  |  "
        "RECORDED SIMULATION · NO PHYSICAL HARDWARE VALIDATION",
        12, MUTED, True,
    )
    _text(
        draw, (84, 1062),
        "State cue is an editorial sequence; source transition timestamps are unavailable.",
        10, MUTED,
    )
    return np.asarray(canvas, dtype=np.uint8)


def _draw_portrait_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    left, right = _feed_pair(source)
    canvas = Image.new("RGB", PORTRAIT_SIZE, _rgb(BLACK))
    draw = ImageDraw.Draw(canvas)

    _tracked(draw, (58, 52), "FURE", 36, WHITE, spacing=8, bold=True)
    draw.line((220, 51, 220, 94), fill=_rgb(HAIRLINE), width=1)
    _tracked(draw, (250, 66), "PHYSICAL MEMORY ENGINE", 20, WHITE, spacing=3)
    _text(
        draw, (58, 119),
        "MUJOCO SIMULATION BENCHMARK  ·  ACTUATION LOCKED (FALSE)",
        13, MUTED, True,
    )

    feed_w, feed_h = 460, 520
    left_x, right_x = 60, 560
    top_y = 190
    _draw_feed(
        canvas, left, box=(left_x, top_y, feed_w, feed_h),
        label="WITHOUT FURE", indicator="BLIND POLICY", indicator_color=CRIMSON,
    )
    _draw_feed(
        canvas, right, box=(right_x, top_y, feed_w, feed_h),
        label="WITH FURE",
        indicator=STATE_LABELS[_state_slot(frame_index, total_frames)],
        indicator_color=STATE_COLORS[_state_slot(frame_index, total_frames)],
    )

    draw = ImageDraw.Draw(canvas)
    _text(draw, (60, 744), "3.13 mm", 66, WHITE, True)
    _tracked(draw, (64, 820), "BLIND POLICY SLIP", 12, SILVER, spacing=3, bold=True)
    _text(draw, (560, 744), "0.67 mm", 66, WHITE, True)
    _tracked(draw, (564, 820), "-78.6% SLIP", 12, SILVER, spacing=3, bold=True)
    _tracked(draw, (560, 850), "CURRENT → STALE → CURRENT", 10, SILVER, spacing=1, bold=True)

    draw.line((58, 910, 1022, 910), fill=_rgb(HAIRLINE), width=1)
    _text(draw, (58, 944), "PME v0.4  ·  4 vs 12 PROBES (-66.7%)", 16, SILVER, True)
    _text(draw, (58, 980), "HIGH-NOISE ERROR  ·  1.59% vs 5.28%", 16, SILVER, True)
    _text(draw, (58, 1016), "PANDA → SO-101 → UR5e  ·  OFFLINE SCHEMA", 16, SILVER, True)
    draw.line((58, 1070, 1022, 1070), fill=_rgb(HAIRLINE), width=1)
    _text(
        draw, (58, 1100),
        "simulation_only=True  |  actuation_authorized=False",
        15, MUTED, True,
    )
    _text(
        draw, (58, 1138),
        "RECORDED SIMULATION · NO PHYSICAL HARDWARE VALIDATION",
        13, MUTED, True,
    )
    _text(
        draw, (58, 1172),
        "One illustrative Seed 401 trial; aggregate calibration gate did not pass.",
        12, MUTED,
    )
    _text(
        draw, (58, 1204),
        "State cue is editorial only; transition timestamps are unavailable.",
        12, MUTED,
    )
    _text(
        draw, (58, 1280),
        "FURE ROBOTICS  /  PHYSICAL MEMORY ENGINE  /  OFFLINE REPLAY",
        12, MUTED, True,
    )
    return np.asarray(canvas, dtype=np.uint8)


def compose_landscape_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    return _draw_landscape_frame(
        source, frame_index=frame_index, total_frames=total_frames
    )


def compose_portrait_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    return _draw_portrait_frame(
        source, frame_index=frame_index, total_frames=total_frames
    )


def _validate_source(metrics: dict[str, Any]) -> None:
    if metrics.get("scenario", {}).get("seed") != 401:
        raise ValueError("input metrics must describe the recorded Seed 401 trial")
    video = metrics.get("video", {})
    if (video.get("width"), video.get("height")) != (SOURCE_WIDTH, SOURCE_HEIGHT):
        raise ValueError("source video metadata must be 1920x1080")
    for panel in ("baseline", "fure"):
        record = metrics.get(panel)
        if not isinstance(record, dict) or record.get("actuation_authorized") is not False:
            raise ValueError(f"{panel} must explicitly set actuation_authorized=False")
    baseline = float(metrics["baseline"]["post_perturbation_slip_mm"])
    fure = float(metrics["fure"]["post_perturbation_slip_mm"])
    if round(baseline, 4) != BASELINE_SLIP_MM:
        raise ValueError("Seed 401 baseline slip does not match the verified 3.1345 mm value")
    if round(fure, 4) != FURE_SLIP_MM:
        raise ValueError("Seed 401 Fure slip does not match the verified 0.6707 mm value")
    boundary = " ".join(metrics.get("evidence_boundary", [])).lower()
    if "simulation" not in boundary or "physical robot" not in boundary:
        raise ValueError("source metrics must disclose simulation-only provenance")


def _state_sequence(metrics: dict[str, Any]) -> list[str]:
    states = [
        str(item).upper()
        for item in metrics.get("fure", {}).get("memory_status_transitions", [])
    ]
    expected = ["CURRENT", "STALE", "CURRENT"]
    if states[:3] != expected:
        raise ValueError("Seed 401 memory sequence must be CURRENT -> STALE -> CURRENT")
    return expected


def render(
    input_mp4: Path,
    input_json: Path,
    output_16x9: Path,
    output_9x16: Path,
    output_json: Path,
    output_preview_gif: Path | None = None,
) -> dict[str, Any]:
    metrics = json.loads(input_json.read_text(encoding="utf-8"))
    _validate_source(metrics)
    states = _state_sequence(metrics)
    output_16x9.parent.mkdir(parents=True, exist_ok=True)
    output_9x16.parent.mkdir(parents=True, exist_ok=True)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_preview_gif = output_preview_gif or output_json.with_name(
        "fure_physical_memory_os_demo_preview.gif"
    )
    output_preview_gif.parent.mkdir(parents=True, exist_ok=True)

    reader = imageio.get_reader(str(input_mp4))
    writer_wide = imageio.get_writer(
        str(output_16x9), fps=FPS, codec="libx264", quality=8,
        pixelformat="yuv420p", macro_block_size=1, ffmpeg_log_level="error",
    )
    writer_tall = imageio.get_writer(
        str(output_9x16), fps=FPS, codec="libx264", quality=8,
        pixelformat="yuv420p", macro_block_size=1, ffmpeg_log_level="error",
    )
    frame_safety: list[dict[str, Any]] = []
    preview_frames: list[Image.Image] = []
    preview_frame_safety: list[dict[str, Any]] = []
    frame_count = 0
    try:
        total_frames = int(reader.count_frames())
        for index, frame in enumerate(reader):
            wide = compose_landscape_frame(
                frame, frame_index=index, total_frames=total_frames
            )
            tall = compose_portrait_frame(
                frame, frame_index=index, total_frames=total_frames
            )
            writer_wide.append_data(wide)
            writer_tall.append_data(tall)
            frame_safety.append({
                "frame": index,
                "simulation_only": SIMULATION_ONLY,
                "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                "actuation_authorized": ACTUATION_AUTHORIZED,
            })
            if index % PREVIEW_SAMPLE_EVERY == 0 or index == total_frames - 1:
                preview = Image.fromarray(wide, mode="RGB").resize(
                    PREVIEW_GIF_SIZE, Image.Resampling.LANCZOS
                )
                preview_frames.append(preview)
                preview_frame_safety.append({
                    "frame": index,
                    "simulation_only": SIMULATION_ONLY,
                    "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                    "actuation_authorized": ACTUATION_AUTHORIZED,
                })
            frame_count += 1
    finally:
        reader.close()
        writer_wide.close()
        writer_tall.close()

    if frame_count == 0:
        raise RuntimeError("source video contains no frames")
    for output in (output_16x9, output_9x16):
        with output.open("rb") as stream:
            if b"ftyp" not in stream.read(64):
                raise RuntimeError(f"rendered output is not a valid MP4: {output}")

    palette_frames = [
        frame.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
        for frame in preview_frames
    ]
    palette_frames[0].save(
        output_preview_gif,
        save_all=True,
        append_images=palette_frames[1:],
        duration=PREVIEW_FRAME_DURATION_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    preview_size = output_preview_gif.stat().st_size
    if preview_size >= PREVIEW_GIF_MAX_BYTES:
        raise RuntimeError(f"preview GIF exceeds 5 MB: {preview_size} bytes")

    result = {
        "render_style": "minimalist black-box hardware reveal; recorded pixels only",
        "source_artifact": input_mp4.name,
        "source_layout": "recorded side-by-side Seed 401 comparison; left/right halves retained",
        "videos": {
            "16x9": {
                "artifact": output_16x9.name,
                "width": LANDSCAPE_SIZE[0],
                "height": LANDSCAPE_SIZE[1],
                "fps": FPS,
                "frames": frame_count,
                "codec": "H.264 / libx264",
                "simulation_only": SIMULATION_ONLY,
                "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                "actuation_authorized": ACTUATION_AUTHORIZED,
            },
            "9x16": {
                "artifact": output_9x16.name,
                "width": PORTRAIT_SIZE[0],
                "height": PORTRAIT_SIZE[1],
                "fps": FPS,
                "frames": frame_count,
                "codec": "H.264 / libx264",
                "simulation_only": SIMULATION_ONLY,
                "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                "actuation_authorized": ACTUATION_AUTHORIZED,
            },
        },
        "preview_gif": {
            "artifact": output_preview_gif.name,
            "width": PREVIEW_GIF_SIZE[0],
            "height": PREVIEW_GIF_SIZE[1],
            "frames": len(preview_frames),
            "duration_ms_per_frame": PREVIEW_FRAME_DURATION_MS,
            "size_bytes": preview_size,
            "max_size_bytes": PREVIEW_GIF_MAX_BYTES,
            "loop": True,
            "simulation_only": SIMULATION_ONLY,
            "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
            "actuation_authorized": ACTUATION_AUTHORIZED,
        },
        "scenario": metrics["scenario"],
        "recorded_results": {
            "baseline_slip_mm": BASELINE_SLIP_MM,
            "fure_slip_mm": FURE_SLIP_MM,
            "slip_reduction_percent": round(SLIP_REDUCTION_PCT, 1),
            "memory_status_transitions": states,
        },
        "pme_v04_benchmark": {
            "probe_episodes_fure": PME_V04_PROBES[0],
            "probe_episodes_baseline": PME_V04_PROBES[1],
            "probe_reduction_percent": 66.7,
            "high_noise_error_percent_fure": PME_V04_HIGH_NOISE_ERROR_PCT[0],
            "high_noise_error_percent_baseline": PME_V04_HIGH_NOISE_ERROR_PCT[1],
            "scope": "separate repeated-session PME v0.4 benchmark",
        },
        "cross_embodiment": {
            "offline_schema_benchmark": ["Panda", "SO-101", "UR5e"],
            "evidence_type": "offline schema benchmark only; not physical transfer evidence",
        },
        "simulation_only": SIMULATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "frame_safety": frame_safety,
        "preview_gif_frame_safety": preview_frame_safety,
        "evidence_boundary": list(metrics["evidence_boundary"]) + [
            "Both exports are post-processed replays of one previously rendered Seed 401 simulation artifact.",
            "Seed 401 is one illustrative calibration trial; the aggregate calibration gate did not pass.",
            "Slip values are recorded final-run metrics, not per-frame live counters.",
            "PME v0.4 probe and high-noise error figures are a separate repeated-session benchmark.",
            "Panda -> SO-101 -> UR5e denotes an offline schema benchmark, not physical transfer.",
            "The two source viewports are crops of the archived side-by-side recording; no new robot behavior was generated.",
            "Cinematic S-curve, vignette, and color treatments are post-processing of existing RGB frames.",
            "The right-feed state indicator follows the ordered CURRENT -> STALE -> CURRENT labels editorially; transition timestamps are unavailable.",
            "All video and GIF frames set simulation_only=True, offline_analysis_only=True, and actuation_authorized=False.",
        ],
    }
    output_json.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-mp4", type=Path, required=True)
    parser.add_argument("--input-json", type=Path, required=True)
    parser.add_argument(
        "--output-16x9", type=Path,
        default=Path("artifacts/fure_physical_memory_os_demo_16x9.mp4"),
    )
    parser.add_argument(
        "--output-9x16", type=Path,
        default=Path("artifacts/fure_physical_memory_os_demo_9x16.mp4"),
    )
    parser.add_argument(
        "--output-json", type=Path,
        default=Path("artifacts/fure_physical_memory_os_demo.json"),
    )
    parser.add_argument(
        "--output-preview-gif", type=Path,
        default=Path("artifacts/fure_physical_memory_os_demo_preview.gif"),
    )
    args = parser.parse_args()
    result = render(
        args.input_mp4, args.input_json,
        args.output_16x9, args.output_9x16, args.output_json,
        args.output_preview_gif,
    )
    print(json.dumps(result, indent=2))
    print(f"16:9 MP4: {args.output_16x9}")
    print(f"9:16 MP4: {args.output_9x16}")
    print(f"Preview GIF: {args.output_preview_gif}")
    print(f"JSON: {args.output_json}")


if __name__ == "__main__":
    main()
