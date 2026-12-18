"""Render a dark 3-column Fure Ops HUD from an existing Seed 401 video.

Media-only post-processing: this module reads a previously rendered MP4 and
its JSON metrics. It does not import or execute a simulator, controller,
robot SDK, driver, or hardware interface. Outputs are simulation-only.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

FPS = 20
SOURCE_WIDTH = 1920
SOURCE_HEIGHT = 1080
LANDSCAPE_SIZE = (1920, 1080)
PORTRAIT_SIZE = (1080, 1920)

SIMULATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False
PREVIEW_GIF_SIZE = (480, 270)
PREVIEW_GIF_MAX_BYTES = 5_000_000
PREVIEW_SAMPLE_EVERY = 6
PREVIEW_FRAME_DURATION_MS = 300

BASELINE_SLIP_MM = 3.1345
FURE_SLIP_MM = 0.6707
SLIP_REDUCTION_PCT = (1.0 - FURE_SLIP_MM / BASELINE_SLIP_MM) * 100.0
PME_V04_PROBES = (4, 12)
PME_V04_HIGH_NOISE_ERROR_PCT = (1.587, 5.284)

BG = "#080C14"
TOPBAR = "#0B0F19"
PANEL = "#131A2A"
PANEL_ALT = "#192337"
BORDER = "#283449"
WHITE = "#F3F6FC"
MUTED = "#98A7BC"
SUBTLE = "#68788F"
RED = "#EF4444"
GREEN = "#10B981"
CYAN = "#5BD6E6"
AMBER = "#F5B84B"

BRAND = "FURE ROBOTICS // PHYSICAL MEMORY ENGINE v0.4"
SCHEMA_PILL = "SCHEMA TARGETS: PANDA | SO-101 | UR5e | HUMANOID*"
SAFETY_BADGE = "ACTUATION: FAIL-CLOSED [FALSE] | SIM-ONLY"
PIPELINE = (
    "GENTLE CONTACT SENSE",
    "RESIDUAL INVALIDATION (STALE)",
    "BOUNDED PROBE & UPDATE",
)
STATE_LABELS = ("v1 CURRENT", "ANOMALY: STALE", "v2 CURRENT")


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


def _rounded(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str,
    radius: int = 16,
    outline: str | None = None,
    width: int = 1,
) -> None:
    draw.rounded_rectangle(
        box,
        radius=radius,
        fill=_rgb(fill),
        outline=_rgb(outline) if outline else None,
        width=width,
    )


def _label(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    size: int,
    color: str = WHITE,
    bold: bool = False,
) -> None:
    draw.text(xy, text, font=_font(size, bold), fill=_rgb(color))


def _fit_video(source: np.ndarray, size: tuple[int, int]) -> Image.Image:
    frame = Image.fromarray(source, mode="RGB")
    target_w, target_h = size
    scale = min(target_w / frame.width, target_h / frame.height)
    resized = frame.resize(
        (max(1, int(frame.width * scale)), max(1, int(frame.height * scale))),
        Image.Resampling.LANCZOS,
    )
    canvas = Image.new("RGB", size, _rgb("#05070C"))
    canvas.paste(
        resized,
        ((target_w - resized.width) // 2, (target_h - resized.height) // 2),
    )
    return canvas


def _cinematic_grade_recorded_frame(source: np.ndarray) -> np.ndarray:
    """Apply an editorial grade to existing recorded pixels only."""
    image = Image.fromarray(source, mode="RGB")
    image = ImageEnhance.Contrast(image).enhance(1.10)
    image = ImageEnhance.Color(image).enhance(0.92)
    wash = Image.new("RGB", image.size, _rgb("#1E293B"))
    image = Image.blend(image, wash, 0.055)
    return np.asarray(image, dtype=np.uint8)


def _draw_schematic_sparkline(
    draw: ImageDraw.ImageDraw,
    *,
    x: int,
    y: int,
    width: int,
    height: int,
    frame_index: int,
    total_frames: int,
    color: str,
) -> None:
    """Animate a cursor over a schematic; never imply measured residual data."""
    count = 28
    points = []
    for index in range(count):
        phase = index / (count - 1)
        signal = (
            0.48
            + 0.18 * math.sin(phase * math.pi * 4.0)
            + 0.08 * math.sin(phase * math.pi * 11.0)
        )
        points.append((x + int(phase * width), y + int((1.0 - signal) * height)))
    draw.line(points, fill=_rgb(color), width=2)
    cursor_phase = (frame_index % max(total_frames, 1)) / max(total_frames - 1, 1)
    cursor_x = x + int(cursor_phase * width)
    draw.line((cursor_x, y - 3, cursor_x, y + height + 3), fill=_rgb(WHITE), width=1)
    draw.ellipse(
        (cursor_x - 4, y + height // 2 - 4, cursor_x + 4, y + height // 2 + 4),
        fill=_rgb(color), outline=_rgb(WHITE), width=1,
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
        raise ValueError(
            "Seed 401 baseline slip does not round to the verified four-decimal "
            f"value {BASELINE_SLIP_MM:.4f} mm (source={baseline:.12f} mm)"
        )
    if round(fure, 4) != FURE_SLIP_MM:
        raise ValueError(
            "Seed 401 Fure slip does not round to the verified four-decimal "
            f"value {FURE_SLIP_MM:.4f} mm (source={fure:.12f} mm)"
        )
    boundary = " ".join(metrics.get("evidence_boundary", [])).lower()
    if "simulation" not in boundary or "physical robot" not in boundary:
        raise ValueError("source metrics must disclose simulation-only provenance")


def _state_sequence(metrics: dict[str, Any]) -> list[str]:
    states = [str(item).upper() for item in metrics.get("fure", {}).get(
        "memory_status_transitions", []
    )]
    expected = ["CURRENT", "STALE", "CURRENT"]
    if states[:3] != expected:
        raise ValueError("Seed 401 memory sequence must be CURRENT -> STALE -> CURRENT")
    return expected


def _state_slot(frame_index: int, total_frames: int) -> int:
    # The source JSON contains ordered transition labels but no event timestamps.
    # This is an editorial sequence animation, not event-time synchronization.
    return min(2, (frame_index * 3) // max(total_frames, 1))


def _draw_landscape_header(draw: ImageDraw.ImageDraw) -> None:
    draw.rectangle((0, 0, 1920, 104), fill=_rgb(TOPBAR))
    _label(draw, (30, 13), BRAND, 27, WHITE, True)
    _rounded(draw, (640, 19, 1390, 62), PANEL_ALT, 12, BORDER)
    _label(draw, (660, 31), SCHEMA_PILL, 16, CYAN, True)
    _rounded(draw, (1410, 19, 1890, 62), "#10372D", 12, "#1B7058")
    _label(draw, (1427, 31), SAFETY_BADGE, 15, GREEN, True)
    _label(
        draw, (32, 74),
        "GENTLE, ADAPTIVE TACTILE INTUITION  /  OFFLINE REPLAY  /  NO PHYSICAL HARDWARE VALIDATION",
        14, MUTED, True,
    )


def _draw_landscape_video(
    canvas: Image.Image,
    source: np.ndarray,
    baseline_slip: float,
    fure_slip: float,
) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 28, 120, 650, 874
    _rounded(draw, (x, y, x + w, y + h), PANEL, 18, BORDER)
    _label(draw, (x + 22, y + 20), "01  /  RECORDED SIMULATION", 17, CYAN, True)
    _label(draw, (x + 22, y + 52), "Seed 401 · MuJoCo / robosuite · Panda Lift", 15, MUTED)
    _rounded(draw, (x + 18, y + 92, x + w - 18, y + 462), "#05070C", 10, BORDER)
    video = _fit_video(source, (w - 44, 330))
    canvas.paste(video, (x + 22, y + 112))
    draw = ImageDraw.Draw(canvas)
    _label(draw, (x + 22, y + 475), "SPLIT-SCREEN REPLAY", 13, SUBTLE, True)

    gap = 12
    card_w = (w - 44 - gap) // 2
    card_y = y + 510
    _rounded(draw, (x + 18, card_y, x + 18 + card_w, card_y + 132), "#2A171D", 12, "#69313A")
    _label(draw, (x + 32, card_y + 16), "WITHOUT FURE", 16, RED, True)
    _label(draw, (x + 32, card_y + 42), "Blind Policy", 14, MUTED)
    _label(draw, (x + 32, card_y + 78), f"{baseline_slip:.4f} mm", 25, WHITE, True)
    _label(draw, (x + 32, card_y + 108), "RECORDED FINAL SLIP", 10, "#F6A0A0", True)

    right_x = x + 18 + card_w + gap
    _rounded(draw, (right_x, card_y, right_x + card_w, card_y + 132), "#102A24", 12, "#236C55")
    _label(draw, (right_x + 14, card_y + 16), "WITH FURE", 16, GREEN, True)
    _label(draw, (right_x + 14, card_y + 42), "Gentle Adaptive Memory", 13, MUTED)
    _label(draw, (right_x + 14, card_y + 78), f"{fure_slip:.4f} mm", 25, WHITE, True)
    _label(draw, (right_x + 14, card_y + 108), f"-{SLIP_REDUCTION_PCT:.1f}% VS BASELINE", 10, GREEN, True)

    _label(draw, (x + 22, y + 672), "SOURCE DISCLOSURE", 12, AMBER, True)
    _label(draw, (x + 22, y + 698), "One illustrative calibration trial; aggregate gate did not pass.", 12, MUTED)
    _label(draw, (x + 22, y + 721), "Slip figures are recorded final metrics, not live counters.", 12, MUTED)
    _label(draw, (x + 22, y + 754), "Contact-wrench values are simulator proxies, not calibrated sensor data.", 11, MUTED)


def _draw_bar(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    width: int,
    fraction: float,
    color: str,
) -> None:
    _rounded(draw, (x, y, x + width, y + 11), "#273348", 6)
    fill_width = max(3, int(width * min(max(fraction, 0.0), 1.0)))
    _rounded(draw, (x, y, x + fill_width, y + 11), color, 6)


def _draw_landscape_telemetry(
    canvas: Image.Image,
    *,
    frame_index: int,
    total_frames: int,
) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 696, 120, 590, 874
    _rounded(draw, (x, y, x + w, y + h), PANEL, 18, BORDER)
    _label(draw, (x + 22, y + 20), "02  /  STRUCTURED TELEMETRY", 17, CYAN, True)
    _label(draw, (x + 22, y + 52), "VERIFIED RECORDED RESULTS + PME v0.4 BENCHMARK", 12, MUTED, True)
    _label(draw, (x + 22, y + 70), "RESIDUAL CUE*  /  SCHEMATIC ONLY", 9, SUBTLE, True)
    _draw_schematic_sparkline(
        draw, x=x + 410, y=y + 64, width=145, height=19,
        frame_index=frame_index, total_frames=total_frames, color=CYAN,
    )

    rows = [
        (y + 92, "MEMORY_STATE", "v1 CURRENT  →  ANOMALY: STALE  →  v2 CURRENT"),
        (y + 238, "BASELINE_SLIP (RECORDED)", "3.1345 mm"),
        (y + 356, "FURE_SLIP (RECORDED)", f"0.6707 mm   /   -{SLIP_REDUCTION_PCT:.1f}%"),
        (y + 474, "PROBE_EFFICIENCY (PME v0.4)", "4 vs 12 episodes   /   -66.7%"),
        (y + 592, "HIGH_NOISE_ERROR (PME v0.4)", "1.587% vs 5.284%"),
        (y + 710, "ACTUATION_GATE", "LOCKED  [FALSE]"),
    ]
    row_height = 106
    for idx, (row_y, key, value) in enumerate(rows):
        _rounded(draw, (x + 16, row_y, x + w - 16, row_y + row_height), PANEL_ALT, 11)
        _label(draw, (x + 32, row_y + 13), key, 12, SUBTLE, True)
        value_color = GREEN if idx in (2, 3, 4, 5) else (RED if idx == 1 else WHITE)
        value_size = 17 if idx != 0 else 14
        _label(draw, (x + 32, row_y + 38), value, value_size, value_color, True)
        if idx == 1:
            _draw_bar(draw, x + 32, row_y + 78, w - 96, 1.0, RED)
        elif idx == 2:
            _draw_bar(draw, x + 32, row_y + 78, w - 96, FURE_SLIP_MM / BASELINE_SLIP_MM, GREEN)

    _label(draw, (x + 22, y + 832), "Slip = Seed 401 simulation • PME metrics = repeated-session benchmark", 10, MUTED)


def _draw_pipeline_landscape(
    canvas: Image.Image,
    active_slot: int,
) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 1304, 120, 588, 874
    _rounded(draw, (x, y, x + w, y + h), PANEL, 18, BORDER)
    _label(draw, (x + 22, y + 20), "03  /  STATE + EMBODIMENT PIPELINE", 17, CYAN, True)
    _label(draw, (x + 22, y + 52), "ORDERED STATE SUMMARY · NOT EVENT-TIMESTAMPED", 11, MUTED, True)

    node_x = x + 22
    node_w = w - 44
    node_y = [y + 92, y + 192, y + 292]
    node_colors = [CYAN, AMBER, GREEN]
    for idx, (ny, title, color) in enumerate(zip(node_y, PIPELINE, node_colors)):
        active = idx == active_slot
        fill = "#173B48" if active and idx == 0 else (
            "#40341D" if active and idx == 1 else (
                "#143B30" if active else PANEL_ALT
            )
        )
        _rounded(draw, (node_x, ny, node_x + node_w, ny + 72), fill, 12, color if active else BORDER, 2 if active else 1)
        _label(draw, (node_x + 16, ny + 12), f"[{idx + 1}]  {title}", 15, color if active else WHITE, True)
        _label(draw, (node_x + 16, ny + 43), STATE_LABELS[idx], 11, color if active else MUTED, True)
        if idx < 2:
            draw.line((x + w // 2, ny + 72, x + w // 2, ny + 98), fill=_rgb(BORDER), width=3)

    _label(draw, (x + 22, y + 394), "UNIVERSAL MEMORY SCHEMA · OFFLINE BENCHMARK SCOPE", 12, CYAN, True)
    _rounded(draw, (x + 20, y + 424, x + w - 20, y + 480), "#102638", 10, "#28536D")
    _label(draw, (x + 34, y + 442), "FURE CANONICAL PHYSICAL MEMORY SCHEMA", 15, WHITE, True)
    _label(draw, (x + 22, y + 498), "BENCHMARKED SYNTHETIC FIXTURE PATH", 10, SUBTLE, True)

    entries = [
        ("FRANKA PANDA", "OFFLINE FIXTURE", GREEN),
        ("LEROBOT SO-101", "OFFLINE FIXTURE", GREEN),
        ("UR5e", "OFFLINE FIXTURE", GREEN),
        ("HUMANOIDS", "TARGET ONLY · UNVERIFIED", AMBER),
    ]
    entry_y = y + 528
    for idx, (name, status, color) in enumerate(entries):
        col = idx % 2
        row = idx // 2
        ex = x + 22 + col * 270
        ey = entry_y + row * 70
        _rounded(draw, (ex, ey, ex + 254, ey + 56), PANEL_ALT, 10, BORDER)
        _label(draw, (ex + 12, ey + 8), name, 12, WHITE, True)
        _label(draw, (ex + 12, ey + 31), status, 9, color, True)

    _label(draw, (x + 22, y + 684), "Panda → SO-101 → UR5e: synthetic/offline schema benchmark.", 10, MUTED)
    _label(draw, (x + 22, y + 706), "No physical transfer or humanoid compatibility is validated.", 10, MUTED)
    _label(draw, (x + 22, y + 744), "Sequence lighting is editorial; source has no event timestamps.", 10, AMBER)


def compose_landscape_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    if source.shape != (SOURCE_HEIGHT, SOURCE_WIDTH, 3) or source.dtype != np.uint8:
        raise ValueError("source frame must be uint8 RGB with shape (1080, 1920, 3)")
    canvas = Image.new("RGB", LANDSCAPE_SIZE, _rgb(BG))
    draw = ImageDraw.Draw(canvas)
    _draw_landscape_header(draw)
    graded_source = _cinematic_grade_recorded_frame(source)
    _draw_landscape_video(canvas, graded_source, BASELINE_SLIP_MM, FURE_SLIP_MM)
    _draw_landscape_telemetry(
        canvas, frame_index=frame_index, total_frames=total_frames
    )
    _draw_pipeline_landscape(canvas, _state_slot(frame_index, total_frames))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 1010, 1920, 1080), fill=_rgb(TOPBAR))
    _label(draw, (30, 1022), "simulation_only=True  |  offline_analysis_only=True  |  actuation_authorized=False", 15, GREEN, True)
    _label(draw, (1110, 1024), "* HUMANOID = FUTURE TARGET ONLY · NOT VALIDATED", 12, AMBER, True)
    return np.asarray(canvas, dtype=np.uint8)


def _draw_portrait_header(draw: ImageDraw.ImageDraw) -> None:
    draw.rectangle((0, 0, 1080, 172), fill=_rgb(TOPBAR))
    _label(draw, (34, 18), "FURE ROBOTICS", 25, WHITE, True)
    _label(draw, (34, 51), "PHYSICAL MEMORY ENGINE v0.4", 19, CYAN, True)
    _rounded(draw, (34, 88, 1046, 124), PANEL_ALT, 10, BORDER)
    _label(draw, (52, 98), SCHEMA_PILL, 15, CYAN, True)
    _rounded(draw, (34, 132, 1046, 162), "#10372D", 9, "#1B7058")
    _label(draw, (52, 139), SAFETY_BADGE, 14, GREEN, True)


def _draw_portrait_video(
    canvas: Image.Image,
    source: np.ndarray,
) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 28, 184, 1024, 602
    _rounded(draw, (x, y, x + w, y + h), PANEL, 17, BORDER)
    _label(draw, (x + 20, y + 15), "01  /  RECORDED SEED 401 SIMULATION", 16, CYAN, True)
    _label(draw, (x + 20, y + 42), "WITHOUT FURE · Blind Policy     |     WITH FURE · Gentle Adaptive Memory", 12, MUTED, True)
    video = _fit_video(source, (950, 534))
    canvas.paste(video, (x + 37, y + 66))


def _draw_portrait_telemetry(
    canvas: Image.Image,
    *,
    frame_index: int,
    total_frames: int,
) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 28, 800, 1024, 492
    _rounded(draw, (x, y, x + w, y + h), PANEL, 17, BORDER)
    _label(draw, (x + 20, y + 16), "02  /  STRUCTURED TELEMETRY", 16, CYAN, True)
    _label(draw, (x + 20, y + 36), "RESIDUAL CUE*  /  SCHEMATIC ONLY", 9, SUBTLE, True)
    _draw_schematic_sparkline(
        draw, x=x + 750, y=y + 30, width=240, height=20,
        frame_index=frame_index, total_frames=total_frames, color=CYAN,
    )

    data = [
        ("MEMORY_STATE", "v1 CURRENT  →  ANOMALY: STALE  →  v2 CURRENT", CYAN),
        ("BASELINE_SLIP (RECORDED)", "3.1345 mm", RED),
        ("FURE_SLIP (RECORDED)", f"0.6707 mm   /   -{SLIP_REDUCTION_PCT:.1f}%", GREEN),
        ("PROBE_EFFICIENCY (PME v0.4)", "4 vs 12 episodes   /   -66.7%", GREEN),
        ("HIGH_NOISE_ERROR (PME v0.4)", "1.587% vs 5.284%", GREEN),
        ("ACTUATION_GATE", "LOCKED  [FALSE]", GREEN),
    ]
    row_y = y + 54
    row_h = 67
    for idx, (key, value, color) in enumerate(data):
        ry = row_y + idx * 69
        _rounded(draw, (x + 16, ry, x + w - 16, ry + row_h - 4), PANEL_ALT, 9)
        _label(draw, (x + 30, ry + 7), key, 10, SUBTLE, True)
        _label(draw, (x + 30, ry + 29), value, 17 if idx != 0 else 14, color, True)
        if idx == 1:
            _draw_bar(draw, x + 720, ry + 51, 250, 1.0, RED)
        elif idx == 2:
            _draw_bar(
                draw, x + 720, ry + 51, 250,
                FURE_SLIP_MM / BASELINE_SLIP_MM, GREEN,
            )


def _draw_portrait_pipeline(canvas: Image.Image, active_slot: int) -> None:
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = 28, 1306, 1024, 550
    _rounded(draw, (x, y, x + w, y + h), PANEL, 17, BORDER)
    _label(draw, (x + 20, y + 15), "03  /  STATE-MACHINE + UNIVERSAL SCHEMA", 16, CYAN, True)
    _label(draw, (x + 20, y + 42), "SEQUENCE VISUALIZATION ONLY · NOT EVENT-TIMESTAMPED", 10, MUTED, True)

    gap = 12
    node_w = 314
    for idx, title in enumerate(PIPELINE):
        nx = x + 20 + idx * (node_w + gap)
        active = idx == active_slot
        color = (CYAN, AMBER, GREEN)[idx]
        fill = ("#173B48", "#40341D", "#143B30")[idx] if active else PANEL_ALT
        _rounded(draw, (nx, y + 74, nx + node_w, y + 178), fill, 11, color if active else BORDER, 2 if active else 1)
        _label(draw, (nx + 12, y + 88), f"[{idx + 1}]  {title}", 12, color if active else WHITE, True)
        _label(draw, (nx + 12, y + 129), STATE_LABELS[idx], 12, color if active else MUTED, True)

    _label(draw, (x + 20, y + 199), "CANONICAL PHYSICAL MEMORY SCHEMA", 12, CYAN, True)
    _rounded(draw, (x + 20, y + 226, x + w - 20, y + 272), "#102638", 9, "#28536D")
    _label(draw, (x + 38, y + 240), "OFFLINE SCHEMA BENCHMARK  ·  PANDA → SO-101 → UR5e", 16, WHITE, True)

    items = [
        ("FRANKA PANDA", "SYNTHETIC FIXTURE", GREEN),
        ("LEROBOT SO-101", "SYNTHETIC FIXTURE", GREEN),
        ("UR5e", "SYNTHETIC FIXTURE", GREEN),
        ("HUMANOIDS", "TARGET ONLY · UNVERIFIED", AMBER),
    ]
    cell_w = 476
    for idx, (name, status, color) in enumerate(items):
        col = idx % 2
        row = idx // 2
        ex = x + 20 + col * (cell_w + 12)
        ey = y + 292 + row * 68
        _rounded(draw, (ex, ey, ex + cell_w, ey + 56), PANEL_ALT, 9, BORDER)
        _label(draw, (ex + 12, ey + 8), name, 12, WHITE, True)
        _label(draw, (ex + 12, ey + 31), status, 10, color, True)

    _label(draw, (x + 20, y + 438), "Synthetic/offline schema fixtures only; no physical transfer evidence.", 11, MUTED)
    _label(draw, (x + 20, y + 462), "Humanoid support is an unvalidated future target.", 11, AMBER)


def compose_portrait_frame(
    source: np.ndarray,
    *,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    if source.shape != (SOURCE_HEIGHT, SOURCE_WIDTH, 3) or source.dtype != np.uint8:
        raise ValueError("source frame must be uint8 RGB with shape (1080, 1920, 3)")
    canvas = Image.new("RGB", PORTRAIT_SIZE, _rgb(BG))
    draw = ImageDraw.Draw(canvas)
    _draw_portrait_header(draw)
    graded_source = _cinematic_grade_recorded_frame(source)
    _draw_portrait_video(canvas, graded_source)
    _draw_portrait_telemetry(
        canvas, frame_index=frame_index, total_frames=total_frames
    )
    _draw_portrait_pipeline(canvas, _state_slot(frame_index, total_frames))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 1870, 1080, 1920), fill=_rgb(TOPBAR))
    _label(draw, (28, 1881), "simulation_only=True  |  offline_analysis_only=True  |  actuation_authorized=False", 13, GREEN, True)
    return np.asarray(canvas, dtype=np.uint8)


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
    fps = FPS
    baseline_slip = float(metrics["baseline"]["post_perturbation_slip_mm"])
    fure_slip = float(metrics["fure"]["post_perturbation_slip_mm"])

    output_16x9.parent.mkdir(parents=True, exist_ok=True)
    output_9x16.parent.mkdir(parents=True, exist_ok=True)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_preview_gif = output_preview_gif or output_json.with_name(
        "fure_physical_memory_os_demo_preview.gif"
    )
    output_preview_gif.parent.mkdir(parents=True, exist_ok=True)
    reader = imageio.get_reader(str(input_mp4))
    writer_wide = imageio.get_writer(
        str(output_16x9), fps=fps, codec="libx264", quality=8,
        pixelformat="yuv420p", macro_block_size=1, ffmpeg_log_level="error",
    )
    writer_tall = imageio.get_writer(
        str(output_9x16), fps=fps, codec="libx264", quality=8,
        pixelformat="yuv420p", macro_block_size=1, ffmpeg_log_level="error",
    )

    frame_count = 0
    frame_safety: list[dict[str, Any]] = []
    preview_frames: list[Image.Image] = []
    preview_frame_safety: list[dict[str, Any]] = []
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
                    "frame": len(preview_frames) - 1,
                    "source_frame": index,
                    "simulation_only": SIMULATION_ONLY,
                    "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                    "actuation_authorized": ACTUATION_AUTHORIZED,
                })
            frame_count += 1
    finally:
        writer_wide.close()
        writer_tall.close()
        reader.close()

    if frame_count == 0:
        raise ValueError("source video contains no frames")
    for output in (output_16x9, output_9x16):
        with output.open("rb") as stream:
            if b"ftyp" not in stream.read(64):
                raise RuntimeError(f"rendered output is not a valid MP4: {output}")

    if not preview_frames:
        raise RuntimeError("no preview frames were collected")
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
    preview_size_bytes = output_preview_gif.stat().st_size
    if preview_size_bytes >= PREVIEW_GIF_MAX_BYTES:
        raise RuntimeError(
            f"preview GIF exceeds the 5 MB budget: {preview_size_bytes} bytes"
        )

    result = {
        "source_artifact": input_mp4.name,
        "videos": {
            "16x9": {
                "artifact": output_16x9.name,
                "width": LANDSCAPE_SIZE[0],
                "height": LANDSCAPE_SIZE[1],
                "fps": fps,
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
                "fps": fps,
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
            "size_bytes": preview_size_bytes,
            "max_size_bytes": PREVIEW_GIF_MAX_BYTES,
            "loop": True,
            "simulation_only": SIMULATION_ONLY,
            "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
            "actuation_authorized": ACTUATION_AUTHORIZED,
        },
        "scenario": metrics["scenario"],
        "recorded_results": {
            "baseline_slip_mm": baseline_slip,
            "fure_slip_mm": fure_slip,
            "slip_reduction_percent": round(SLIP_REDUCTION_PCT, 1),
            "memory_status_transitions": states,
        },
        "pme_v04_benchmark": {
            "probe_episodes_fure": PME_V04_PROBES[0],
            "probe_episodes_baseline": PME_V04_PROBES[1],
            "probe_reduction_percent": 66.7,
            "high_noise_error_percent_fure": PME_V04_HIGH_NOISE_ERROR_PCT[0],
            "high_noise_error_percent_baseline": PME_V04_HIGH_NOISE_ERROR_PCT[1],
            "scope": "repeated-session PME v0.4 benchmark; not Seed 401 metrics",
        },
        "cross_embodiment": {
            "offline_schema_benchmark": ["Panda", "SO-101", "UR5e"],
            "evidence_type": "synthetic/offline schema fixtures; not physical transfer evidence",
            "humanoid_status": "future target only; not validated",
        },
        "simulation_only": SIMULATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "frame_safety": frame_safety,
        "preview_gif_frame_safety": preview_frame_safety,
        "evidence_boundary": list(metrics["evidence_boundary"]) + [
            "Both videos are post-processed replays of one previously rendered Seed 401 simulation artifact.",
            "Seed 401 is one illustrative calibration trial; the aggregate calibration gate did not pass.",
            "The slip values are recorded final run metrics, not per-frame live counters.",
            "PME v0.4 probe and high-noise error figures are a separate repeated-session benchmark.",
            "Cross-embodiment values refer only to synthetic/offline schema fixtures, not physical transfer.",
            "Humanoid is a future schema target only; compatibility is not validated.",
            "All video and GIF output frames set simulation_only=True, offline_analysis_only=True, and actuation_authorized=False.",
            "Cinematic color treatment is post-processing of existing RGB frames; no MuJoCo scene, floor, lighting, camera, geometry, or robot state was modified.",
            "Animated residual sparkline is a schematic cursor cue, not measured residual telemetry.",
            "State-node lighting is an editorial sequence visualization; transition timestamps are not present.",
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
