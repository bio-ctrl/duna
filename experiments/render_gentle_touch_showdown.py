"""Render a pitch-black Gentle Touch *concept film* from synthetic visual states.

Safety and evidence boundary:
- This is an offline 2-D media compositor, not a MuJoCo/robosuite simulation.
- It contains no robot model, manipulation policy, force controller, probing logic,
  sensor stream, physical telemetry, simulator import, or hardware interface.
- Every visual state and timeline is illustrative and must not be presented as
  measured performance or as evidence of validated No Crush / No Drop behavior.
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
LANDSCAPE_SIZE = (1920, 1080)
PORTRAIT_SIZE = (1080, 1920)

SIMULATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False

BLACK = "#000000"
WHITE = "#F5F7FA"
SILVER = "#A6ADB7"
MUTED = "#69727E"
HAIRLINE = "#292D33"
CRIMSON = "#E5484D"
ICE_BLUE = "#69C7F5"
AMBER = "#E9A23B"
EMERALD = "#27C58B"


def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    try:
        return ImageFont.truetype(path, size=max(10, size))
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


def _draw_indicator(
    draw: ImageDraw.ImageDraw,
    center: tuple[int, int],
    radius: int,
    color: str,
    intact: bool,
) -> None:
    cx, cy = center
    width = max(3, radius // 18)
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        outline=_rgb(color),
        width=width,
    )
    draw.ellipse(
        (cx - radius // 2, cy - radius // 2, cx + radius // 2, cy + radius // 2),
        outline=_rgb(HAIRLINE if intact else CRIMSON),
        width=max(2, width // 2),
    )
    if not intact:
        # A simple graphic fracture motif, not a physical damage model.
        draw.line(
            (cx - radius // 3, cy - radius // 2, cx, cy - radius // 8,
             cx - radius // 8, cy + radius // 5, cx + radius // 3, cy + radius // 2),
            fill=_rgb(CRIMSON),
            width=max(2, width),
        )


def _draw_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    *,
    variant: str,
    scenario_index: int,
    progress: float,
) -> None:
    x0, y0, x1, y1 = box
    width = x1 - x0
    height = y1 - y0
    is_fure = variant == "fure"
    accent = EMERALD if is_fure else CRIMSON
    title = "WITH FURE" if is_fure else "WITHOUT FURE"
    subtitle = "ADAPTATION CONCEPT" if is_fure else "FIXED RESPONSE CONCEPT"

    draw.rounded_rectangle(
        box,
        radius=max(12, width // 40),
        outline=_rgb(HAIRLINE),
        width=max(2, width // 500),
        fill=_rgb(BLACK),
    )
    _tracked(
        draw,
        (x0 + width // 18, y0 + height // 24),
        title,
        max(18, width // 26),
        WHITE,
        spacing=max(1, width // 500),
        bold=True,
    )
    _text(
        draw,
        (x0 + width // 18, y0 + height // 11),
        subtitle,
        max(12, width // 58),
        SILVER,
    )
    draw.line(
        (x0 + width // 18, y0 + height // 7, x1 - width // 18, y0 + height // 7),
        fill=_rgb(HAIRLINE),
        width=max(1, width // 700),
    )

    center_x = (x0 + x1) // 2
    center_y = y0 + int(height * 0.48)
    radius = max(26, min(width, height) // 8)

    if scenario_index == 0:
        # Abstract fragile-target graphic: a ring and a conceptual load rail.
        # It is deliberately not a robot gripper, a contact model, or a force plot.
        overloaded = (not is_fure) and progress >= 0.68
        safe_concept = is_fure
        _draw_indicator(
            draw,
            (center_x, center_y),
            radius,
            EMERALD if safe_concept else CRIMSON if overloaded else ICE_BLUE,
            intact=not overloaded,
        )
        rail_y = y0 + int(height * 0.72)
        rail_x0 = x0 + width // 8
        rail_x1 = x1 - width // 8
        draw.rounded_rectangle(
            (rail_x0, rail_y, rail_x1, rail_y + max(10, height // 45)),
            radius=max(4, height // 120),
            fill=_rgb(HAIRLINE),
        )
        fill_fraction = 0.34 if is_fure else 0.92
        fill_x1 = rail_x0 + int((rail_x1 - rail_x0) * fill_fraction)
        draw.rounded_rectangle(
            (rail_x0, rail_y, fill_x1, rail_y + max(10, height // 45)),
            radius=max(4, height // 120),
            fill=_rgb(EMERALD if is_fure else CRIMSON),
        )
        _text(
            draw,
            (rail_x0, rail_y + height // 22),
            "ILLUSTRATIVE LOAD INDEX · NOT A MEASUREMENT",
            max(10, width // 82),
            MUTED,
        )
        if overloaded:
            status = "THRESHOLD EXCEEDED · CONCEPT"
            status_color = CRIMSON
        elif is_fure:
            status = "GENTLE HOLD · CONCEPT"
            status_color = EMERALD
        else:
            status = "FIXED HIGH RESPONSE · CONCEPT"
            status_color = SILVER
    else:
        # Abstract payload/state transition. No mass/friction values or
        # controller response are computed; movement is purely editorial.
        if is_fure:
            if progress < 0.34:
                status = "MEMORY STATE · CURRENT"
                status_color = ICE_BLUE
            elif progress < 0.68:
                status = "STATE MISMATCH · STALE"
                status_color = AMBER
            else:
                status = "STABLE STATE · CONCEPT"
                status_color = EMERALD
            object_offset = 0 if progress < 0.55 else -int(radius * 0.18)
            _draw_indicator(
                draw,
                (center_x, center_y + object_offset),
                radius,
                status_color,
                intact=True,
            )
            # A simple baseline rule implies a settled visual composition,
            # not a physical set-down or an executable control sequence.
            ground_y = center_y + int(radius * 1.8)
            draw.line(
                (center_x - radius * 1.6, ground_y, center_x + radius * 1.6, ground_y),
                fill=_rgb(HAIRLINE),
                width=max(2, radius // 16),
            )
        else:
            dropped = progress >= 0.55
            object_y = center_y + (int(radius * 1.7 * max(0.0, (progress - 0.45) / 0.55)) if dropped else 0)
            _draw_indicator(
                draw,
                (center_x, object_y),
                radius,
                CRIMSON if dropped else SILVER,
                intact=True,
            )
            status = "SLIP / DROP · CONCEPT" if dropped else "FIXED HOLD · CONCEPT"
            status_color = CRIMSON if dropped else SILVER

    status_y = y0 + int(height * 0.88)
    draw.ellipse(
        (
            x0 + width // 18,
            status_y + 2,
            x0 + width // 18 + max(8, width // 75),
            status_y + 2 + max(8, width // 75),
        ),
        fill=_rgb(status_color),
    )
    _text(
        draw,
        (x0 + width // 18 + max(18, width // 55), status_y - 3),
        status,
        max(11, width // 58),
        status_color,
        bold=True,
    )


def compose_frame(
    width: int,
    height: int,
    frame_index: int,
    total_frames: int,
) -> np.ndarray:
    """Compose one synthetic concept-film frame at the requested dimensions."""
    if width < 320 or height < 320:
        raise ValueError("frame dimensions must be at least 320x320")
    if total_frames < 2 or not 0 <= frame_index < total_frames:
        raise ValueError("frame index must be within a timeline of at least two frames")

    image = Image.new("RGB", (width, height), _rgb(BLACK))
    draw = ImageDraw.Draw(image)
    half = total_frames // 2
    scenario_index = 0 if frame_index < half else 1
    local_index = frame_index if scenario_index == 0 else frame_index - half
    local_total = half if scenario_index == 0 else total_frames - half
    progress = local_index / max(1, local_total - 1)

    compact = width < height
    margin = max(36, width // 22)
    if compact:
        header_y = max(48, height // 30)
        _tracked(draw, (margin, header_y), "FURE / GENTLE TOUCH", max(22, width // 22), WHITE, 2, True)
        _text(draw, (margin, header_y + height // 22), "NO CRUSH + NO DROP", max(18, width // 31), SILVER)
        _text(
            draw,
            (margin, header_y + height // 14),
            "ILLUSTRATIVE CONCEPT FILM · NOT A PHYSICS SIMULATION",
            max(10, width // 78),
            MUTED,
        )
        top = height // 5
        bottom = height - height // 10
        gap = max(24, height // 50)
        panel_h = (bottom - top - gap) // 2
        left_box = (margin, top, width - margin, top + panel_h)
        right_box = (margin, top + panel_h + gap, width - margin, bottom)
        footer_y = height - height // 16
    else:
        _tracked(draw, (margin, 58), "FURE / GENTLE TOUCH", 40, WHITE, 4, True)
        _text(draw, (margin, 122), "NO CRUSH + NO DROP", 22, SILVER)
        _text(
            draw,
            (margin, 164),
            "ILLUSTRATIVE CONCEPT FILM · NOT A PHYSICS SIMULATION",
            14,
            MUTED,
        )
        top = 250
        bottom = height - 130
        gap = 42
        panel_w = (width - 2 * margin - gap) // 2
        left_box = (margin, top, margin + panel_w, bottom)
        right_box = (margin + panel_w + gap, top, width - margin, bottom)
        footer_y = height - 74

    scenario_title = (
        "01 / FRAGILE TARGET · CONCEPTUAL THRESHOLD"
        if scenario_index == 0
        else "02 / LOAD + SURFACE SHIFT · CONCEPTUAL STATE CHANGE"
    )
    _tracked(
        draw,
        (margin, top - max(42, width // 34)),
        scenario_title,
        max(13, width // (50 if compact else 95)),
        SILVER,
        spacing=1,
    )

    _draw_panel(
        draw,
        left_box,
        variant="baseline",
        scenario_index=scenario_index,
        progress=progress,
    )
    _draw_panel(
        draw,
        right_box,
        variant="fure",
        scenario_index=scenario_index,
        progress=progress,
    )

    draw.line((margin, footer_y - 16, width - margin, footer_y - 16), fill=_rgb(HAIRLINE), width=1)
    _text(
        draw,
        (margin, footer_y),
        "SYNTHETIC VISUAL STATES ONLY · NO PHYSICS ENGINE · NO ROBOT CONTROL",
        max(10, width // 105),
        MUTED,
    )
    _text(
        draw,
        (width - margin - max(150, width // 4), footer_y),
        "SIMULATION_ONLY=TRUE  /  ACTUATION_AUTHORIZED=FALSE",
        max(9, width // 120),
        SILVER,
    )
    return np.asarray(image, dtype=np.uint8)


def build_manifest(
    frame_count: int,
    videos: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if frame_count <= 0:
        raise ValueError("frame_count must be positive")
    frame_safety = [
        {
            "frame_index": index,
            "scenario": "fragile_target_concept" if index < frame_count // 2 else "load_surface_shift_concept",
            "visual_telemetry": "synthetic_illustrative_state_only",
            "measured": False,
            "simulation_only": SIMULATION_ONLY,
            "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
            "actuation_authorized": ACTUATION_AUTHORIZED,
        }
        for index in range(frame_count)
    ]
    return {
        "artifact_kind": "offline_illustrative_concept_film",
        "title": "Fure Gentle Touch — No Crush + No Drop",
        "fps": FPS,
        "physics_simulation_executed": False,
        "mujoco_executed": False,
        "robosuite_executed": False,
        "robot_model_loaded": False,
        "robot_control_executed": False,
        "telemetry": {
            "measured": False,
            "source": "synthetic visual timeline",
            "values": None,
            "units": None,
            "notice": (
                "No physics engine, robot model, sensor stream, force/mass/friction "
                "measurement, or manipulation controller was used. Visual states "
                "are illustrative only and do not establish No Crush or No Drop performance."
            ),
        },
        "simulation_only": SIMULATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "videos": videos,
        "frame_safety": frame_safety,
    }


def render_video(path: Path, size: tuple[int, int], frame_count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    width, height = size
    writer = imageio.get_writer(
        str(path),
        fps=FPS,
        codec="libx264",
        quality=8,
        pixelformat="yuv420p",
        macro_block_size=1,
        ffmpeg_log_level="error",
    )
    try:
        for frame_index in range(frame_count):
            writer.append_data(compose_frame(width, height, frame_index, frame_count))
    finally:
        writer.close()


def render(output_dir: Path, frames_per_scenario: int = 60) -> dict[str, Path]:
    if frames_per_scenario < 2:
        raise ValueError("frames_per_scenario must be at least 2")
    output_dir.mkdir(parents=True, exist_ok=True)
    frame_count = frames_per_scenario * 2
    landscape = output_dir / "fure_gentle_touch_showdown_16x9.mp4"
    portrait = output_dir / "fure_gentle_touch_showdown_9x16.mp4"

    render_video(landscape, LANDSCAPE_SIZE, frame_count)
    render_video(portrait, PORTRAIT_SIZE, frame_count)

    videos = {
        "16x9": {
            "file": landscape.name,
            "width": LANDSCAPE_SIZE[0],
            "height": LANDSCAPE_SIZE[1],
            "fps": FPS,
            "frames": frame_count,
        },
        "9x16": {
            "file": portrait.name,
            "width": PORTRAIT_SIZE[0],
            "height": PORTRAIT_SIZE[1],
            "fps": FPS,
            "frames": frame_count,
        },
    }
    manifest_path = output_dir / "fure_gentle_touch_showdown.json"
    manifest_path.write_text(
        json.dumps(build_manifest(frame_count, videos), indent=2) + "\n",
        encoding="utf-8",
    )
    return {"16x9": landscape, "9x16": portrait, "json": manifest_path}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    parser.add_argument("--frames-per-scenario", type=int, default=60)
    args = parser.parse_args()
    outputs = render(args.output_dir, frames_per_scenario=args.frames_per_scenario)
    for label, path in outputs.items():
        print(f"{label}: {path} ({path.stat().st_size} bytes)")
    print(
        "Evidence boundary: illustrative synthetic media only; "
        "no MuJoCo/robosuite simulation or robot control was executed."
    )


if __name__ == "__main__":
    main()
