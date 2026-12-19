"""Render a four-object, 30 fps concept film; this is not a robot simulation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 30
SCENE_SECONDS = 2
FRAMES_PER_SCENE = FPS * SCENE_SECONDS
OBJECTS: tuple[dict[str, str], ...] = (
    {"id": "micro_sphere", "name": "MICRO-SPHERE", "subtitle": "GRAPE PROXY", "shape": "sphere", "accent": "#B34D70"},
    {"id": "mini_vial", "name": "MINI VIAL", "subtitle": "SLICK CYLINDER PROXY", "shape": "vial", "accent": "#6BC5D8"},
    {"id": "hollow_capsule", "name": "HOLLOW CAPSULE", "subtitle": "DELICATE SHELL PROXY", "shape": "capsule", "accent": "#C5B8F4"},
    {"id": "micro_cube", "name": "MICRO-CUBE", "subtitle": "WEIGHTED CUBE PROXY", "shape": "cube", "accent": "#D2A65B"},
)
SIMULATION_ONLY = True
OFFLINE_VISUALIZATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False
BLACK = "#000000"
PANEL = "#080B10"
WHITE = "#F5F7FA"
SILVER = "#A6ADB7"
MUTED = "#68717D"
HAIRLINE = "#242B34"
GREEN = "#3ED6A3"
RED = "#F06468"
AMBER = "#E9B45D"


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, max(9, size))
    except OSError:
        return ImageFont.load_default()


def _text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, size: int, fill: str = WHITE, bold: bool = False) -> None:
    draw.text(xy, value, font=_font(size, bold), fill=fill)


def _tracked(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, size: int, fill: str = WHITE) -> None:
    font = _font(size, True)
    x, y = xy
    for char in value:
        draw.text((x, y), char, font=font, fill=fill)
        x += int(draw.textlength(char, font=font)) + 2


def _draw_proxy(draw: ImageDraw.ImageDraw, kind: str, center: tuple[int, int], radius: int, accent: str) -> None:
    """Draw a symbolic geometry icon; no physical model or state is computed."""
    cx, cy = center
    width = max(3, radius // 20)
    if kind == "sphere":
        draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill="#6F2C48", outline=accent, width=width)
        draw.ellipse((cx-radius//2, cy-radius//2, cx-radius//5, cy-radius//5), fill="#E8A4BA")
    elif kind == "vial":
        bw, bh = int(radius*1.2), int(radius*1.8)
        draw.rounded_rectangle((cx-bw, cy-bh//2, cx+bw, cy+bh), radius=max(8, radius//4), fill="#142B35", outline=accent, width=width)
        nw = int(radius*0.45)
        draw.rectangle((cx-nw, cy-bh//2-radius//2, cx+nw, cy-bh//2+4), fill="#142B35", outline=accent, width=max(2, width//2))
        draw.line((cx-bw//2, cy-bh//3, cx-bw//2, cy+bh//2), fill="#A8E4EE", width=max(2, width//2))
    elif kind == "capsule":
        w, h = int(radius*2.3), int(radius*1.05)
        draw.rounded_rectangle((cx-w//2, cy-h//2, cx+w//2, cy+h//2), radius=h//2, fill="#27243D", outline=accent, width=width)
        draw.line((cx, cy-h//2+3, cx, cy+h//2-3), fill=accent, width=width)
    elif kind == "cube":
        s = int(radius*1.5)
        front = [(cx-s, cy-s//2), (cx, cy-s), (cx+s, cy-s//2), (cx, cy)]
        side = [(cx, cy), (cx+s, cy-s//2), (cx+s, cy+s), (cx, cy+s*1.5)]
        left = [(cx-s, cy-s//2), (cx, cy), (cx, cy+s*1.5), (cx-s, cy+s)]
        draw.polygon(left, fill="#51402B", outline=accent)
        draw.polygon(side, fill="#6D542F", outline=accent)
        draw.polygon(front, fill="#987342", outline=accent)
        draw.line(front + [front[0]], fill=accent, width=width)
    else:
        raise ValueError(f"unsupported object proxy: {kind}")


def _evidence_panel(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    pad = max(18, w//14)
    draw.rounded_rectangle(box, radius=max(12, w//28), fill=PANEL, outline=HAIRLINE, width=2)
    _tracked(draw, (x0+pad, y0+pad), "EVIDENCE GATES", max(14, w//22), SILVER)
    rows = (
        ("PHYSICS ENGINE", "NOT EXECUTED", RED),
        ("ROBOT MODEL", "NOT LOADED", RED),
        ("FORCE TELEMETRY", "NONE / UNMEASURED", AMBER),
        ("SLIP TELEMETRY", "NONE / UNMEASURED", AMBER),
        ("ACTUATION", "DISABLED", GREEN),
    )
    step = max(28, (h-3*pad)//(len(rows)+1))
    y = y0 + pad + max(34, h//12)
    for label, value, color in rows:
        _text(draw, (x0+pad, y), label, max(9, w//30), MUTED, True)
        _text(draw, (x0+pad, y+max(18, h//22)), value, max(9, w//30), color, True)
        y += step
    _text(draw, (x0+pad, y1-pad-max(15, h//15)), "VISUALIZATION ONLY · NOT A ROBOT TEST", max(8, w//39), SILVER)


def compose_frame(width: int, height: int, frame_index: int, total_frames: int) -> np.ndarray:
    """Compose one synthetic frame; all transitions are editorial cuts."""
    expected = len(OBJECTS) * FRAMES_PER_SCENE
    if width < 320 or height < 320:
        raise ValueError("frame dimensions must be at least 320x320")
    if total_frames != expected:
        raise ValueError(f"total_frames must equal {expected}")
    if not 0 <= frame_index < total_frames:
        raise ValueError("frame_index is outside the four-scene timeline")
    scene = frame_index // FRAMES_PER_SCENE
    local = frame_index % FRAMES_PER_SCENE
    item = OBJECTS[scene]
    progress = local / (FRAMES_PER_SCENE-1)
    image = Image.new("RGB", (width, height), BLACK)
    draw = ImageDraw.Draw(image)
    margin = max(28, width//22)
    compact = height > width

    if compact:
        _tracked(draw, (margin, height//28), "FURE / MICRO OBJECT REVIEW", max(18, width//23))
        _text(draw, (margin, height//14), "FOUR SMALL-OBJECT VISUAL STUDIES", max(11, width//42), SILVER)
        _text(draw, (margin, height//10), "30 FPS EDITORIAL PLAYBACK · 4 × 2s SCENES", max(9, width//55), MUTED)
        hero = (margin, height//5, width-margin, int(height*.56))
        evidence = (margin, int(height*.60), width-margin, int(height*.88))
        title_y, footer_y = int(height*.14), int(height*.93)
    else:
        _tracked(draw, (margin, 52), "FURE / MICRO OBJECT REVIEW", 35)
        _text(draw, (margin, 105), "FOUR SMALL-OBJECT VISUAL STUDIES", 19, SILVER)
        _text(draw, (margin, 145), "30 FPS EDITORIAL PLAYBACK · 4 × 2s SCENES", 13, MUTED)
        hero = (margin, 235, int(width*.64), height-120)
        evidence = (int(width*.68), 235, width-margin, height-120)
        title_y, footer_y = 182, height-70

    _tracked(draw, (hero[0], title_y), f"SCENE 0{scene+1} / 04", max(13, width//(48 if compact else 88)), SILVER)
    x0, y0, x1, y1 = hero
    draw.rounded_rectangle(hero, radius=max(15, width//45), fill=PANEL, outline=HAIRLINE, width=2)
    cx, cy = (x0+x1)//2, (y0+y1)//2-max(8, (y1-y0)//20)
    radius = max(40, min(x1-x0, y1-y0)//5)
    _draw_proxy(draw, item["shape"], (cx, cy), radius, item["accent"])

    # Timeline fill indicates video edit progress only, not physical movement.
    bx0, bx1 = x0+max(20, (x1-x0)//12), x1-max(20, (x1-x0)//12)
    by = y1-max(28, (y1-y0)//24)
    draw.rounded_rectangle((bx0, by, bx1, by+8), radius=4, fill=HAIRLINE)
    draw.rounded_rectangle((bx0, by, bx0+int((bx1-bx0)*progress), by+8), radius=4, fill=item["accent"])
    _text(draw, (x0+max(22, (x1-x0)//12), y1-max(100, (y1-y0)//5)), item["name"], max(17, width//(28 if compact else 56)), WHITE, True)
    _text(draw, (x0+max(22, (x1-x0)//12), y1-max(70, (y1-y0)//9)), item["subtitle"], max(10, width//(47 if compact else 90)), SILVER)

    _evidence_panel(draw, evidence)
    draw.line((margin, footer_y-15, width-margin, footer_y-15), fill=HAIRLINE, width=1)
    _text(draw, (margin, footer_y), "SYNTHETIC GRAPHICS ONLY · NO MUJOCO · NO ROBOT CONTROL · NO ACTUATION", max(9, width//105), MUTED)
    return np.asarray(image, dtype=np.uint8)


def build_manifest(videos: dict[str, dict[str, Any]]) -> dict[str, Any]:
    count = len(OBJECTS) * FRAMES_PER_SCENE
    return {
        "artifact_kind": "offline_visualization_only",
        "title": "Fure Fast Micro-Touch — Four Small-Object Visual Studies",
        "fps": FPS,
        "scene_seconds": SCENE_SECONDS,
        "objects": [dict(obj) for obj in OBJECTS],
        "simulation_only": SIMULATION_ONLY,
        "offline_visualization_only": OFFLINE_VISUALIZATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "physics_simulation_executed": False,
        "mujoco_executed": False,
        "robosuite_executed": False,
        "robot_model_loaded": False,
        "robot_control_executed": False,
        "measured_telemetry": False,
        "contact_force_n": None,
        "slip_value": None,
        "telemetry_notice": "No physics engine, robot model, contact dynamics, controller, sensor stream, force/slip measurement, or hardware interface was executed. All visuals are synthetic; no manipulation performance is claimed.",
        "videos": videos,
        "frame_safety": [
            {
                "frame_index": i,
                "scene_id": OBJECTS[i//FRAMES_PER_SCENE]["id"],
                "simulation_only": SIMULATION_ONLY,
                "offline_visualization_only": OFFLINE_VISUALIZATION_ONLY,
                "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
                "actuation_authorized": ACTUATION_AUTHORIZED,
                "measured_telemetry": False,
            }
            for i in range(count)
        ],
    }


def _write_video(path: Path, size: tuple[int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    width, height = size
    count = len(OBJECTS) * FRAMES_PER_SCENE
    writer = imageio.get_writer(str(path), fps=FPS, codec="libx264", quality=8, pixelformat="yuv420p", macro_block_size=1, ffmpeg_log_level="error")
    try:
        for index in range(count):
            writer.append_data(compose_frame(width, height, index, count))
    finally:
        writer.close()


def render(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    landscape = output_dir/"fure_fast_micro_touch_16x9.mp4"
    portrait = output_dir/"fure_fast_micro_touch_9x16.mp4"
    _write_video(landscape, (1920, 1080))
    _write_video(portrait, (1080, 1920))
    frames = len(OBJECTS)*FRAMES_PER_SCENE
    meta = {
        "16x9": {"file": landscape.name, "width": 1920, "height": 1080, "fps": FPS, "frames": frames},
        "9x16": {"file": portrait.name, "width": 1080, "height": 1920, "fps": FPS, "frames": frames},
    }
    manifest = output_dir/"fure_fast_micro_touch.json"
    manifest.write_text(json.dumps(build_manifest(meta), indent=2)+"\n", encoding="utf-8")
    return {"16x9": landscape, "9x16": portrait, "json": manifest}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    for label, path in render(args.output_dir).items():
        print(f"{label}: {path} ({path.stat().st_size} bytes)")
    print("Evidence boundary: synthetic visual content only; no MuJoCo/robosuite physics or robot control ran.")


if __name__ == "__main__":
    main()
