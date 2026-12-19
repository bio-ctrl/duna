"""Render a 9-second multi-object CONCEPT VISUALIZATION.

Offline 2-D compositing only: no MuJoCo/robosuite, robot model, grasp policy,
force control, probe, robot SDK, driver, or actuation is executed. Scenario
numbers are illustrative inputs, not measured telemetry.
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
TOTAL_FRAMES = 180
LANDSCAPE_SIZE = (1920, 1080)
PORTRAIT_SIZE = (1080, 1920)

SIMULATION_ONLY = True
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False

BG = "#05070D"
PANEL = "#090E18"
GRID = "#101D2E"
WHITE = "#F4F8FF"
SILVER = "#AAB6C8"
MUTED = "#62718A"
CYAN = "#32D9F2"
AMBER = "#FFB547"
EMERALD = "#39E6A4"
CRIMSON = "#FF405F"
VIOLET = "#A78BFA"

SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "id": "fragile_bio_target",
        "title": "01 / FRAGILE BIO-TARGET",
        "subtitle": "GRAPE · SOFT SHELL · ILLUSTRATIVE SCENARIO",
        "object": "grape",
        "blind_value": "1.85 N",
        "fure_value": "0.32 N",
        "parameter": "0.45 N crush limit · illustrative input",
    },
    {
        "id": "slick_low_friction_cylinder",
        "title": "02 / SLICK LOW-FRICTION CYLINDER",
        "subtitle": "CYLINDER · μ = 0.08 · ILLUSTRATIVE SCENARIO",
        "object": "cylinder",
        "blind_value": "FIXED HOLD",
        "fure_value": "CURRENT → STALE → v2 CURRENT",
        "parameter": "μ = 0.08 · illustrative input",
    },
    {
        "id": "unexpected_four_x_payload",
        "title": "03 / UNEXPECTED 4× PAYLOAD SHIFT",
        "subtitle": "0.05 kg → 0.20 kg · ILLUSTRATIVE SCENARIO",
        "object": "payload",
        "blind_value": "FIXED RESPONSE",
        "fure_value": "BOUNDED PROBE → v3 CURRENT",
        "parameter": "4× mass change · illustrative values",
    },
)

SEED401_RECEIPT = {
    "benchmark": "Seed 401 recorded simulation trial",
    "baseline_slip_mm": 3.1345,
    "fure_slip_mm": 0.6707,
    "aggregate_calibration_gate_passed": False,
    "trial_scope": "single illustrative calibration trial",
}
PME_V04_RECEIPT = {
    "benchmark": "METIS PME v0.4 repeated-session benchmark",
    "mean_probe_episodes_per_four_sessions": {
        "metis_memory": 4,
        "cold_start": 12,
    },
    "trials_per_noise_level": 30,
    "noise_levels_m": [1e-5, 5e-5],
}


def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    try:
        return ImageFont.truetype(path, size=max(10, size))
    except OSError:
        return ImageFont.load_default()


def _text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str,
          size: int, color: str = WHITE, bold: bool = False) -> None:
    draw.text(xy, value, font=_font(size, bold), fill=_rgb(color))


def _tracked(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str,
             size: int, color: str = WHITE, spacing: int = 2) -> None:
    font = _font(size, True)
    x, y = xy
    for char in value:
        draw.text((x, y), char, font=font, fill=_rgb(color))
        x += int(draw.textlength(char, font=font)) + spacing


def _background(draw: ImageDraw.ImageDraw, width: int, height: int) -> None:
    for x in range(0, width, max(40, width // 34)):
        draw.line((x, 0, x, height), fill=_rgb(GRID), width=1)
    for y in range(0, height, max(40, height // 34)):
        draw.line((0, y, width, y), fill=_rgb(GRID), width=1)


def _draw_object(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int,
                 scale: int, side: str, progress: float) -> None:
    fure = side == "fure"
    if kind == "grape":
        color = VIOLET if fure else "#922845"
        offsets = [(-.34, -.1), (0, -.27), (.34, -.1), (-.18, .22), (.18, .22), (0, .52)]
        for ox, oy in offsets:
            r = int(scale * .22)
            x, y = cx + int(scale*ox), cy + int(scale*oy)
            draw.ellipse((x-r, y-r, x+r, y+r), fill=_rgb(color), outline=_rgb("#E1C7FF"), width=2)
        draw.polygon(
            [(cx, cy-int(scale*.53)), (cx+int(scale*.3), cy-int(scale*.82)),
             (cx+int(scale*.57), cy-int(scale*.7)), (cx+int(scale*.18), cy-int(scale*.4))],
            fill=_rgb(EMERALD),
        )
    elif kind == "cylinder":
        hw, hh = int(scale*.34), int(scale*.68)
        draw.rounded_rectangle((cx-hw, cy-hh, cx+hw, cy+hh),
                               radius=max(10, hw//2),
                               fill=_rgb("#197C99" if fure else "#704256"),
                               outline=_rgb(CYAN if fure else CRIMSON), width=4)
        for frac in (-.48, 0, .48):
            yy = cy + int(hh*frac)
            draw.arc((cx-hw, yy-12, cx+hw, yy+12), 0, 360, fill=_rgb("#DDFBFF"), width=3)
        if not fure and progress > .42:
            draw.line((cx+hw+16, cy-hh//2, cx+hw+38, cy+hh//2), fill=_rgb(CRIMSON), width=6)
    else:
        size = int(scale*.78)
        top = [(cx-size//2, cy-size//2), (cx, cy-size//2-int(size*.2)),
               (cx+size//2, cy-size//2), (cx, cy-size//2+int(size*.2))]
        left = [(cx-size//2, cy-size//2), (cx, cy-size//2+int(size*.2)),
                (cx, cy+size//2), (cx-size//2, cy+size//2-int(size*.2))]
        right = [(cx, cy-size//2+int(size*.2)), (cx+size//2, cy-size//2),
                 (cx+size//2, cy+size//2-int(size*.2)), (cx, cy+size//2)]
        draw.polygon(top, fill=_rgb("#DDFBFF"), outline=_rgb(CYAN))
        draw.polygon(left, fill=_rgb(EMERALD if fure else "#8B5264"), outline=_rgb(CYAN))
        draw.polygon(right, fill=_rgb("#1C536D" if fure else "#5D3445"), outline=_rgb(CYAN))
        if fure and progress > .65:
            draw.line((cx, cy+size//2+16, cx, cy+size//2+64), fill=_rgb(EMERALD), width=5)


def _status(scene: int, side: str, progress: float) -> tuple[str, str]:
    fure = side == "fure"
    if scene == 0:
        return ("GENTLE TOUCH · SAFE · CONCEPT", EMERALD) if fure else ("CRUSH LIMIT EXCEEDED · CONCEPT", CRIMSON)
    if scene == 1:
        if not fure:
            return "SLIP DETECTED · CONCEPT", CRIMSON
        if progress < .28:
            return "MEMORY v1 · CURRENT", CYAN
        if progress < .66:
            return "CONTACT RESIDUAL · STALE", AMBER
        return "MEMORY v2 · CURRENT", EMERALD
    if not fure:
        return ("FIXED HOLD · CONCEPT", SILVER) if progress < .5 else ("DROP · CONCEPT", CRIMSON)
    if progress < .34:
        return "LOAD SHIFT · REVIEW CONCEPT", AMBER
    if progress < .67:
        return "BOUNDED MICRO-PROBE · CONCEPT", CYAN
    return "v3 CURRENT · GENTLE SET-DOWN CONCEPT", EMERALD


def _panel(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int],
           scene: int, side: str, progress: float) -> None:
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    fure = side == "fure"
    accent = CYAN if fure else CRIMSON
    title = "FURE / PHYSICAL MEMORY" if fure else "BLIND POLICY"
    value = SCENARIOS[scene]["fure_value" if fure else "blind_value"]
    status, status_color = _status(scene, side, progress)
    draw.rounded_rectangle(box, radius=max(14, w//42), fill=_rgb(PANEL),
                           outline=_rgb(accent), width=3)
    _tracked(draw, (x0+w//18, y0+h//16), title, max(14, w//48), WHITE, 2)
    draw.line((x0+w//18, y0+h//8, x1-w//18, y0+h//8), fill=_rgb(GRID), width=2)
    cx, cy = (x0+x1)//2, y0+int(h*.43)
    scale = max(90, min(int(w*.25), int(h*.52)))
    _draw_object(draw, SCENARIOS[scene]["object"], cx, cy, scale, side, progress)
    metric_y = y0+int(h*.7)
    _text(draw, (x0+w//18, metric_y), value, max(21, w//24), accent, True)
    _text(draw, (x0+w//18, metric_y+max(31, h//14)),
          SCENARIOS[scene]["parameter"], max(10, w//82), MUTED)
    dot = max(8, w//100)
    status_y = y1-max(42, h//9)
    draw.ellipse((x0+w//18, status_y+3, x0+w//18+dot, status_y+3+dot),
                 fill=_rgb(status_color))
    _text(draw, (x0+w//18+dot+12, status_y), status, max(10, w//76), status_color, True)


def _receipts(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], compact: bool) -> None:
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    draw.rounded_rectangle(box, radius=14, outline=_rgb(GRID), fill=_rgb("#070A11"), width=2)
    if compact:
        _tracked(draw, (x0+18, y0+12), "SEPARATE HISTORICAL RECEIPTS", max(12, w//70), SILVER, 1)
        _text(draw, (x0+18, y0+h//4), "SEED 401 · 3.13 mm → 0.67 mm", max(16, w//48), CYAN, True)
        _text(draw, (x0+18, y0+h//4+32), "One illustrative trial; aggregate gate did NOT pass.", max(9, w//100), MUTED)
        _text(draw, (x0+18, y0+h//2+14), "PME v0.4 · 4 MEMORY vs 12 COLD-START", max(14, w//57), EMERALD, True)
        _text(draw, (x0+18, y1-30), "Average probe episodes per four sessions; separate historical benchmark.", max(9, w//100), MUTED)
    else:
        _tracked(draw, (x0+22, y0+12), "SEPARATE HISTORICAL BENCHMARK RECEIPTS", 14, SILVER, 2)
        mid = (x0+x1)//2
        draw.line((mid, y0+42, mid, y1-15), fill=_rgb(GRID), width=1)
        _text(draw, (x0+22, y0+52), "SEED 401 · RECORDED SIM", 13, MUTED)
        _text(draw, (x0+22, y0+86), "3.13 mm → 0.67 mm", 26, CYAN, True)
        _text(draw, (x0+22, y0+127), "One illustrative trial; aggregate gate did NOT pass.", 11, MUTED)
        _text(draw, (mid+22, y0+52), "PME v0.4 · PROBE EPISODES / 4 SESSIONS", 13, MUTED)
        _text(draw, (mid+22, y0+86), "4 MEMORY vs 12 COLD-START", 24, EMERALD, True)
        _text(draw, (mid+22, y0+127), "Historical METIS repeated-session benchmark.", 11, MUTED)


def compose_frame(width: int, height: int, frame_index: int) -> np.ndarray:
    if (width, height) not in (LANDSCAPE_SIZE, PORTRAIT_SIZE):
        raise ValueError("unsupported output dimensions")
    if not 0 <= frame_index < TOTAL_FRAMES:
        raise ValueError("frame_index must be within 0..179")
    scene = frame_index // 60
    progress = (frame_index % 60) / 59.0
    compact = width < height
    image = Image.new("RGB", (width, height), _rgb(BG))
    draw = ImageDraw.Draw(image)
    _background(draw, width, height)
    margin = 54 if compact else 72

    if not compact:
        _tracked(draw, (margin, 35), "FURE", 32, WHITE, 7)
        _tracked(draw, (margin+160, 49), "MULTI-OBJECT GENTLE INTUITION", 22, CYAN, 3)
        _text(draw, (margin, 98), "CONCEPT VISUALIZATION / NOT A PHYSICS OR HARDWARE VALIDATION", 14, MUTED)
        _tracked(draw, (margin, 166), SCENARIOS[scene]["title"], 22, SILVER, 2)
        _text(draw, (margin, 202), SCENARIOS[scene]["subtitle"], 13, MUTED)
        panel_top, panel_bottom, gap = 270, 745, 34
        panel_w = (width-2*margin-gap)//2
        left = (margin, panel_top, margin+panel_w, panel_bottom)
        right = (margin+panel_w+gap, panel_top, width-margin, panel_bottom)
        receipt_box, footer_y = (margin, 785, width-margin, 990), 1017
    else:
        _tracked(draw, (margin, 40), "FURE / MULTI-OBJECT", 26, WHITE, 3)
        _text(draw, (margin, 87), "GENTLE INTUITION", 18, CYAN, True)
        _text(draw, (margin, 125), "CONCEPT VISUALIZATION · NOT PHYSICS VALIDATION", 11, MUTED)
        _tracked(draw, (margin, 190), SCENARIOS[scene]["title"], 19, SILVER, 1)
        _text(draw, (margin, 224), SCENARIOS[scene]["subtitle"], 11, MUTED)
        panel_top, panel_h, gap = 285, 405, 28
        left = (margin, panel_top, width-margin, panel_top+panel_h)
        right = (margin, panel_top+panel_h+gap, width-margin, panel_top+2*panel_h+gap)
        receipt_box, footer_y = (margin, 1165, width-margin, 1700), 1768

    _panel(draw, left, scene, "blind", progress)
    _panel(draw, right, scene, "fure", progress)
    _receipts(draw, receipt_box, compact)
    draw.line((margin, footer_y-14, width-margin, footer_y-14), fill=_rgb(GRID), width=1)
    _text(draw, (margin, footer_y),
          "SIMULATION_ONLY=TRUE · OFFLINE_ANALYSIS_ONLY=TRUE · ACTUATION_AUTHORIZED=FALSE",
          10 if compact else 12, SILVER, True)
    _text(draw, (margin, footer_y+22),
          "Scenario parameters are illustrative; historical benchmark receipts are separate.",
          9 if compact else 11, MUTED)
    return np.asarray(image, dtype=np.uint8)


def build_manifest() -> dict[str, Any]:
    frames = [
        {
            "frame_index": i,
            "timestamp_seconds": i/FPS,
            "scenario_id": SCENARIOS[i//60]["id"],
            "visualization_type": "illustrative_concept_state",
            "measured_multi_object_telemetry": False,
            "simulation_only": SIMULATION_ONLY,
            "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
            "actuation_authorized": ACTUATION_AUTHORIZED,
        }
        for i in range(TOTAL_FRAMES)
    ]
    return {
        "artifact_kind": "concept_visualization",
        "label": "CONCEPT VISUALIZATION",
        "title": "Fure — Multi-Object Gentle Intuition",
        "fps": FPS,
        "duration_seconds": 9,
        "total_frames": TOTAL_FRAMES,
        "physics_simulation_executed": False,
        "mujoco_executed": False,
        "robosuite_executed": False,
        "robot_model_loaded": False,
        "robot_control_executed": False,
        "simulation_only": SIMULATION_ONLY,
        "offline_analysis_only": OFFLINE_ANALYSIS_ONLY,
        "actuation_authorized": ACTUATION_AUTHORIZED,
        "scenario_parameters": [
            {"scenario_id": s["id"], "parameter": s["parameter"],
             "values_are_illustrative": True, "measured": False}
            for s in SCENARIOS
        ],
        "measured_multi_object_telemetry": None,
        "separate_historical_receipts": {
            "seed_401": SEED401_RECEIPT,
            "pme_v0_4": PME_V04_RECEIPT,
        },
        "videos": {
            "16x9": {"file": "fure_cyberpunk_multi_object_16x9.mp4",
                     "width": 1920, "height": 1080, "fps": FPS, "frames": TOTAL_FRAMES},
            "9x16": {"file": "fure_cyberpunk_multi_object_9x16.mp4",
                     "width": 1080, "height": 1920, "fps": FPS, "frames": TOTAL_FRAMES},
        },
        "frame_safety": frames,
        "evidence_boundary": [
            "Three stylized scenarios; no physics simulation was run.",
            "Force, friction, and mass values are illustrative inputs, not measured telemetry.",
            "Seed 401 and PME v0.4 are separate historical research receipts.",
            "No robot policy, force controller, probe, SDK, driver, or hardware interface was executed.",
            "No any-arm compatibility or contact-safety claim is established by this film.",
        ],
    }


def _write_video(path: Path, size: tuple[int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(str(path), fps=FPS, codec="libx264",
                                quality=8, pixelformat="yuv420p",
                                macro_block_size=1, ffmpeg_log_level="error")
    try:
        for index in range(TOTAL_FRAMES):
            writer.append_data(compose_frame(size[0], size[1], index))
    finally:
        writer.close()


def render(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "16x9": output_dir / "fure_cyberpunk_multi_object_16x9.mp4",
        "9x16": output_dir / "fure_cyberpunk_multi_object_9x16.mp4",
        "json": output_dir / "fure_cyberpunk_multi_object.json",
    }
    _write_video(paths["16x9"], LANDSCAPE_SIZE)
    _write_video(paths["9x16"], PORTRAIT_SIZE)
    paths["json"].write_text(json.dumps(build_manifest(), indent=2)+"\n", encoding="utf-8")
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
