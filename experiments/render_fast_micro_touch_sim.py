"""Render a four-object, 30 fps studio CONCEPT VISUALIZATION.

This is deterministic 2-D motion graphics. It does not execute MuJoCo,
robosuite, a robot model, robot control, physical contact, or actuation.
All scenario parameters are illustrative concept values.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 30
SCENE_FRAMES = 45
TOTAL_FRAMES = SCENE_FRAMES * 4
LANDSCAPE = (1920, 1080)
PORTRAIT = (1080, 1920)
BG = "#000000"
CYAN = "#8BE8FF"
WHITE = "#F4F8FF"
MUTED = "#8B96A8"
RED = "#FF526C"
GREEN = "#8EF5C4"
AMBER = "#FFC56B"
SIMULATION_ONLY = True
CONCEPT_VISUALIZATION = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False

OBJECTS: tuple[dict[str, Any], ...] = (
    {
        "id": "micro_sphere_grape_egg_proxy",
        "title": "01 — MICRO-SPHERE",
        "subtitle": "GRAPE / EGG PROXY",
        "annotation": "r 14 mm · 0.015 kg · 0.60 N ceiling",
        "illustrative_values": {"radius_mm": 14, "mass_kg": 0.015, "force_limit_n": 0.60},
        "shape": "sphere",
    },
    {
        "id": "mini_glass_vial",
        "title": "02 — MINI GLASS VIAL",
        "subtitle": "SLICK CYLINDER CONCEPT",
        "annotation": "r 12 mm · 0.040 kg · μ 0.09",
        "illustrative_values": {"radius_mm": 12, "mass_kg": 0.040, "friction_coefficient": 0.09},
        "shape": "vial",
    },
    {
        "id": "hollow_capsule",
        "title": "03 — HOLLOW CAPSULE",
        "subtitle": "DELICATE SHELL CONCEPT",
        "annotation": "18 mm · 0.010 kg · low-stiffness concept",
        "illustrative_values": {"size_mm": 18, "mass_kg": 0.010, "stiffness": "illustrative_low"},
        "shape": "capsule",
    },
    {
        "id": "weighted_micro_cube",
        "title": "04 — WEIGHTED MICRO-CUBE",
        "subtitle": "MASS-SHIFT CONCEPT",
        "annotation": "20 mm · 0.180 kg · 18× capsule mass",
        "illustrative_values": {"size_mm": 20, "mass_kg": 0.180, "relative_mass_vs_capsule": 18},
        "shape": "cube",
    },
)

SEED401 = {
    "baseline_slip_mm": 3.1345,
    "fure_slip_mm": 0.6707,
    "aggregate_calibration_gate_passed": False,
    "scope": "one separate historical illustrative calibration trial",
}
PME_V04 = {
    "mean_probe_episodes_per_four_sessions": {"memory": 4, "cold_start": 12},
    "scope": "separate historical METIS PME v0.4 benchmark",
}


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size=max(10, size))
    except OSError:
        return ImageFont.load_default()


def _rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, size: int, color: str = WHITE, bold: bool = False) -> None:
    draw.text(xy, value, font=_font(size, bold), fill=_rgb(color))


def _spotlight(size: tuple[int, int]) -> Image.Image:
    width, height = size
    mask = Image.new("L", size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((width * 0.12, -height * 0.65, width * 0.88, height * 1.0), fill=125)
    mask = mask.filter(ImageFilter.GaussianBlur(max(24, width // 24)))
    glow = Image.new("RGB", size, (22, 34, 48))
    black = Image.new("RGB", size, (0, 0, 0))
    return Image.composite(glow, black, mask)


def _object_art(draw: ImageDraw.ImageDraw, shape: str, cx: int, cy: int, radius: int, variant: int) -> None:
    edge = _rgb(CYAN)
    if shape == "sphere":
        draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=(100, 37, 72), outline=edge, width=5)
        draw.ellipse((cx-radius//2, cy-radius//2, cx-radius//5, cy-radius//5), fill=(255, 210, 226))
        draw.arc((cx-radius, cy-radius, cx+radius, cy+radius), 210, 315, fill=(255, 255, 255), width=4)
        draw.line((cx, cy-radius+4, cx+radius//3, cy-radius-radius//3), fill=_rgb(GREEN), width=5)
    elif shape == "vial":
        w, h = int(radius * 0.76), int(radius * 2.45)
        draw.rounded_rectangle((cx-w, cy-h, cx+w, cy+h), radius=w//2, fill=(25, 79, 103), outline=edge, width=5)
        draw.rectangle((cx-w+7, cy+int(h*.18), cx+w-7, cy+h-8), fill=(74, 177, 202))
        draw.rounded_rectangle((cx-w//2, cy-h-22, cx+w//2, cy-h+8), radius=7, fill=(170, 190, 205), outline=WHITE, width=3)
        draw.line((cx-w//2, cy-h+32, cx-w//2, cy+h-20), fill=(224, 249, 255), width=4)
    elif shape == "capsule":
        w, h = int(radius * 1.08), int(radius * 2.1)
        draw.rounded_rectangle((cx-w, cy-h, cx+w, cy+h), radius=w, fill=(200, 218, 224), outline=WHITE, width=5)
        draw.rectangle((cx-w+5, cy, cx+w-5, cy+h-8), fill=(107, 180, 196))
        draw.line((cx-w+8, cy, cx+w-8, cy), fill=(56, 102, 121), width=4)
        draw.arc((cx-w, cy-h, cx+w, cy+h), 220, 310, fill=WHITE, width=4)
    else:
        s = int(radius * 1.55)
        top = [(cx-s, cy-s), (cx, cy-s-int(s*.42)), (cx+s, cy-s), (cx, cy-s+int(s*.42))]
        left = [(cx-s, cy-s), (cx, cy-s+int(s*.42)), (cx, cy+s), (cx-s, cy+s-int(s*.42))]
        right = [(cx, cy-s+int(s*.42)), (cx+s, cy-s), (cx+s, cy+s-int(s*.42)), (cx, cy+s)]
        draw.polygon(left, fill=(53, 112, 139), outline=edge)
        draw.polygon(right, fill=(24, 63, 82), outline=edge)
        draw.polygon(top, fill=(183, 215, 224), outline=WHITE)
        draw.line((cx-s//2, cy-s//2, cx-s//2, cy+s//2), fill=(232, 250, 255), width=4)


def _articulated_arm_art(
    draw: ImageDraw.ImageDraw,
    center_x: int,
    top_y: int,
    scale: int,
    accent: str,
) -> None:
    """Draw a static two-link arm, wrist housing, and open parallel claw.

    This is fixed-position editorial artwork only: it contains no joint
    coordinates over time, gripper command, contact event, or object motion.
    The claw remains visibly separated from the target object.
    """
    shoulder = (center_x - int(scale * 1.45), top_y + int(scale * 0.25))
    elbow = (center_x - int(scale * 0.25), top_y + int(scale * 1.0))
    wrist = (center_x + int(scale * 0.48), top_y + int(scale * 1.8))

    for start, end in ((shoulder, elbow), (elbow, wrist)):
        draw.line((start, end), fill=(20, 29, 41), width=max(30, int(scale * 0.48)))
        draw.line((start, end), fill=(91, 111, 131), width=max(22, int(scale * 0.35)))
        draw.line((start, end), fill=(190, 204, 216), width=max(3, int(scale * 0.055)))
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        highlight_start = (start[0] + int(dx * 0.12), start[1] + int(dy * 0.12))
        highlight_end = (start[0] + int(dx * 0.78), start[1] + int(dy * 0.78))
        draw.line((highlight_start, highlight_end), fill=(232, 241, 247), width=2)

    joint_radius = max(15, int(scale * 0.28))
    for point in (shoulder, elbow):
        x, y = point
        draw.ellipse((x-joint_radius, y-joint_radius, x+joint_radius, y+joint_radius),
                     fill=(13, 20, 30), outline=(220, 232, 240), width=4)
        inner = int(joint_radius * 0.62)
        draw.ellipse((x-inner, y-inner, x+inner, y+inner),
                     fill=(74, 95, 115), outline=(148, 171, 188), width=3)
        core = max(4, inner // 3)
        draw.ellipse((x-core, y-core, x+core, y+core),
                     fill=(20, 35, 48), outline=(230, 239, 245), width=2)

    wx, wy = wrist
    housing = (
        wx - int(scale * 0.38),
        wy - int(scale * 0.25),
        wx + int(scale * 0.38),
        wy + int(scale * 0.25),
    )
    draw.rounded_rectangle(housing, radius=max(8, scale // 8),
                           fill=(66, 87, 107), outline=(224, 234, 242), width=3)
    draw.line((housing[0]+8, housing[1]+7, housing[2]-8, housing[1]+7),
              fill=(240, 246, 250), width=3)
    ring_radius = max(13, int(scale * 0.24))
    ax = _rgb(accent)
    draw.ellipse((wx-ring_radius, wy-ring_radius, wx+ring_radius, wy+ring_radius),
                 outline=ax, width=4)
    draw.ellipse((wx-ring_radius+7, wy-ring_radius+7, wx+ring_radius-7, wy+ring_radius-7),
                 outline=(185, 202, 214), width=2)

    palm_top = wy + int(scale * 0.20)
    palm_bottom = wy + int(scale * 0.48)
    palm_half = int(scale * 0.31)
    draw.rounded_rectangle((wx-palm_half, palm_top, wx+palm_half, palm_bottom),
                           radius=7, fill=(80, 101, 120), outline=(225, 235, 243), width=3)

    finger_offset = max(12, int(scale * 0.18))
    finger_start = palm_bottom - 2
    finger_end = wy + int(scale * 1.04)
    finger_width = max(8, int(scale * 0.12))
    for fx in (wx-finger_offset, wx+finger_offset):
        draw.rounded_rectangle((fx-finger_width//2, finger_start,
                                fx+finger_width//2, finger_end),
                               radius=finger_width//2, fill=(179, 193, 205),
                               outline=(238, 244, 248), width=2)
        draw.line((fx-finger_width//4, finger_start+5,
                   fx-finger_width//4, finger_end-5),
                  fill=(248, 251, 253), width=2)
        draw.rounded_rectangle((fx-finger_width//2-1, finger_end-5,
                                fx+finger_width//2+1, finger_end+4),
                               radius=3, fill=(87, 108, 127), outline=(219, 229, 237), width=2)


def _scene_status(scene: int, progress: float, with_memory: bool) -> tuple[str, str]:
    if not with_memory:
        return ("WITHOUT FURE / STATIC REFERENCE ARM", RED)
    if scene == 0:
        return ("MEMORY LABEL: CURRENT / CONCEPT", GREEN)
    if scene == 1:
        return ("CURRENT → STALE → CURRENT / STORYBOARD", AMBER if progress < .65 else GREEN)
    if scene == 2:
        return ("HUMAN REVIEW REQUIRED / CONCEPT", AMBER)
    return ("MASS-CHANGE STORYBOARD / NO ACTUATION", GREEN)


def compose_frame(width: int, height: int, frame_index: int) -> np.ndarray:
    if (width, height) not in (LANDSCAPE, PORTRAIT):
        raise ValueError("unsupported output dimensions")
    if not 0 <= frame_index < TOTAL_FRAMES:
        raise ValueError("frame_index outside rendered timeline")
    scene = frame_index // SCENE_FRAMES
    progress = (frame_index % SCENE_FRAMES) / (SCENE_FRAMES - 1)
    portrait = height > width
    image = _spotlight((width, height))
    draw = ImageDraw.Draw(image)
    margin = 46 if portrait else 72
    obj = OBJECTS[scene]

    _text(draw, (margin, 36), "F U R E", 30 if not portrait else 27, WHITE, True)
    _text(draw, (margin, 82), "GENTLE INTUITION / STUDIO CONCEPT FILM", 14 if not portrait else 12, CYAN, True)
    _text(draw, (margin, 112), "CONCEPT VISUALIZATION · NOT A PHYSICS OR HARDWARE VALIDATION", 11, MUTED)
    _text(draw, (margin, 165 if not portrait else 178), obj["title"], 27 if not portrait else 23, WHITE, True)
    _text(draw, (margin, 205 if not portrait else 214), obj["subtitle"], 15 if not portrait else 13, MUTED)

    if portrait:
        panel_h = 445
        top_a, top_b = 275, 275 + panel_h + 28
        panel_w = width - margin * 2
        receipt_top = 1265
        footer_y = 1792
    else:
        panel_w = (width - margin * 2 - 34) // 2
        panel_h = 475
        top_a = top_b = 280
        receipt_top = 790
        footer_y = 1015

    for panel_index, (label, x, y, memory) in enumerate((
        ("WITHOUT FURE / FIXED-GAIN CONCEPT", margin, top_a, False),
        ("WITH FURE / MEMORY-AWARE CONCEPT", margin if portrait else margin + panel_w + 34, top_b, True),
    )):
        w = panel_w
        color = RED if not memory else CYAN
        draw.rounded_rectangle((x, y, x+w, y+panel_h), radius=18,
                               fill=(4, 8, 13), outline=_rgb(color), width=3)
        _text(draw, (x+22, y+20), label, 15 if not portrait else 13, color, True)
        draw.line((x+22, y+57, x+w-22, y+57), fill=(36, 49, 64), width=2)
        cx = x + w//2
        radius = min(w//9, panel_h//5)
        arm_scale = max(58, min(w//10, panel_h//6))
        art_top = y + 82
        arm_accent = (
            RED if not memory else
            AMBER if scene == 1 and progress < .65 else
            GREEN if memory else CYAN
        )
        _articulated_arm_art(draw, cx, art_top, arm_scale, arm_accent)
        object_cx = cx + int(arm_scale * .48)
        object_cy = y + panel_h - int(panel_h * .20)
        _object_art(draw, obj["shape"], object_cx, object_cy, int(radius*.58), scene)
        # Lifecycle/progress bars are editorial UI only; arm and claw artwork stay fixed.
        sweep_x = x + 22 + int((w-44) * progress)
        draw.line((sweep_x, y+panel_h-78, min(x+w-22, sweep_x+int(w*.12)), y+panel_h-78),
                  fill=_rgb(color), width=4)
        status, status_color = _scene_status(scene, progress, memory)
        _text(draw, (x+22, y+panel_h-54), status, 11 if not portrait else 10, status_color, True)

    if portrait:
        _text(draw, (margin, receipt_top), "SEPARATE HISTORICAL RECEIPTS", 13, MUTED, True)
        _text(draw, (margin, receipt_top+38), "SEED 401  ·  3.13 mm → 0.67 mm", 20, CYAN, True)
        _text(draw, (margin, receipt_top+72), "One illustrative trial; aggregate calibration gate did NOT pass.", 10, MUTED)
        _text(draw, (margin, receipt_top+135), "PME v0.4  ·  4 MEMORY vs 12 COLD-START", 18, GREEN, True)
        _text(draw, (margin, receipt_top+169), "Average probe episodes per four sessions; separate benchmark.", 10, MUTED)
        _text(draw, (margin, receipt_top+240), obj["annotation"], 12, WHITE, True)
    else:
        _text(draw, (margin, receipt_top), "SEED 401 · 3.13 mm → 0.67 mm", 16, CYAN, True)
        _text(draw, (margin, receipt_top+28), "One illustrative trial; aggregate gate did NOT pass.", 10, MUTED)
        _text(draw, (width//2+22, receipt_top), "PME v0.4 · 4 MEMORY vs 12 COLD-START", 15, GREEN, True)
        _text(draw, (width//2+22, receipt_top+28), "Separate historical repeated-session benchmark.", 10, MUTED)
        _text(draw, (margin, receipt_top+82), obj["annotation"], 13, WHITE, True)

    draw.line((margin, footer_y-20, width-margin, footer_y-20), fill=(34, 46, 60), width=1)
    _text(draw, (margin, footer_y), "CONCEPT_VISUALIZATION=TRUE  ·  SIMULATION_ONLY=TRUE  ·  ACTUATION_AUTHORIZED=FALSE",
          10 if portrait else 12, WHITE, True)
    _text(draw, (margin, footer_y+24), "Illustrative values only. No physics engine, robot model, controller, or hardware executed.",
          9 if portrait else 10, MUTED)
    return np.asarray(image, dtype=np.uint8)


def build_manifest() -> dict[str, Any]:
    frames = [{
        "frame_index": i,
        "timestamp_seconds": i / FPS,
        "object_id": OBJECTS[i // SCENE_FRAMES]["id"],
        "concept_visualization": True,
        "simulation_only": True,
        "offline_analysis_only": True,
        "actuation_authorized": False,
        "static_articulated_arm_visual": True,
        "arm_visual_contract": {
            "links": 2,
            "joints": ["shoulder", "elbow", "wrist"],
            "wrist_housing": True,
            "gripper": "open_parallel_two_finger",
            "pose": "static_reference",
            "arm_motion": False,
            "gripper_motion": False,
            "object_contact": False,
        },
        "robot_arm_motion_executed": False,
        "gripper_motion_executed": False,
        "object_interaction_executed": False,
        "measured_contact_force_n": None,
        "measured_slip_mm": None,
        "robot_control_executed": False,
    } for i in range(TOTAL_FRAMES)]
    return {
        "artifact_kind": "concept_visualization",
        "concept_visualization": CONCEPT_VISUALIZATION,
        "simulation_only": SIMULATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "static_articulated_arm_visual": True,
        "arm_visual_contract": {
            "links": 2,
            "joints": ["shoulder", "elbow", "wrist"],
            "wrist_housing": True,
            "gripper": "open_parallel_two_finger",
            "pose": "static_reference",
            "arm_motion": False,
            "gripper_motion": False,
            "object_contact": False,
        },
        "robot_arm_motion_executed": False,
        "gripper_motion_executed": False,
        "object_interaction_executed": False,
        "fps": FPS,
        "duration_seconds": TOTAL_FRAMES / FPS,
        "total_frames": TOTAL_FRAMES,
        "physics_simulation_executed": False,
        "mujoco_executed": False,
        "robosuite_executed": False,
        "robot_model_loaded": False,
        "robot_control_executed": False,
        "measured_contact_forces": None,
        "measured_slip_values": None,
        "objects": [{
            "id": item["id"],
            "title": item["title"],
            "annotation": item["annotation"],
            "parameters": item["illustrative_values"],
            "values_are_illustrative": True,
            "measured": False,
        } for item in OBJECTS],
        "separate_historical_receipts": {"seed_401": SEED401, "pme_v0_4": PME_V04},
        "videos": {
            "16x9": {"file": "fure_fast_micro_touch_16x9.mp4", "width": 1920, "height": 1080, "fps": FPS},
            "9x16": {"file": "fure_fast_micro_touch_9x16.mp4", "width": 1080, "height": 1920, "fps": FPS},
        },
        "frame_safety": frames,
        "evidence_boundary": [
            "The four sequences are 2-D editorial concept graphics with a fixed two-link arm, wrist housing, and open parallel claw; they are not physical manipulation or MuJoCo/robosuite simulations.",
            "The articulated arm and open claw remain in one static reference pose. The visual has no approach, close, lift, perturbation, drop, adaptive-grasp, or set-down motion.",
            "Only editorial status labels and highlight colors vary across frames; these do not represent sensor input or a robot control response.",
            "All dimensions, masses, friction and force annotations are illustrative concept values.",
            "The CURRENT/STALE labels are a storyboard, not measured memory-engine transitions.",
            "Seed 401 and PME v0.4 are separate historical receipts and do not validate these four scenes.",
            "No physical hardware validation or contact-force/slip measurement is claimed.",
        ],
    }


def _render_video(path: Path, dimensions: tuple[int, int]) -> None:
    writer = imageio.get_writer(str(path), fps=FPS, codec="libx264",
                                quality=8, pixelformat="yuv420p",
                                macro_block_size=1, ffmpeg_log_level="error")
    try:
        for index in range(TOTAL_FRAMES):
            writer.append_data(compose_frame(*dimensions, index))
    finally:
        writer.close()


def render(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "landscape": output_dir / "fure_fast_micro_touch_16x9.mp4",
        "portrait": output_dir / "fure_fast_micro_touch_9x16.mp4",
        "manifest": output_dir / "fure_fast_micro_touch.json",
    }
    _render_video(paths["landscape"], LANDSCAPE)
    _render_video(paths["portrait"], PORTRAIT)
    paths["manifest"].write_text(json.dumps(build_manifest(), indent=2) + "\n", encoding="utf-8")
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    for label, path in render(args.output_dir).items():
        print(f"{label}: {path} ({path.stat().st_size} bytes)")
    print("CONCEPT VISUALIZATION only; no simulator or robot control was executed.")


if __name__ == "__main__":
    main()
