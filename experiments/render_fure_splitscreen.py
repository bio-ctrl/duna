"""Render a matched-seed Panda Lift split-screen demo for Fure Robotics.

This is a simulation-only visualization. It never connects to a physical robot,
and the captured telemetry always reports actuation_authorized=False.
"""
from __future__ import annotations

import argparse
import json
import math
import tempfile
from pathlib import Path
import sys
from typing import Any, Iterable

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Expose the sibling experiment module for both direct CLI execution and
# pytest imports through the repository's implicit experiments namespace.
_EXPERIMENTS_DIR = str(Path(__file__).resolve().parent)
if _EXPERIMENTS_DIR not in sys.path:
    sys.path.insert(0, _EXPERIMENTS_DIR)
from robosuite_manipulation_showdown import run_trial

VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
PANEL_WIDTH = VIDEO_WIDTH // 2
CAMERA_WIDTH = 960
CAMERA_HEIGHT = 540
FPS = 20
DEFAULT_SEED = 401
LEFT_LABEL = "WITHOUT FURE — Fixed Baseline (No Reflex)"
RIGHT_LABEL = "WITH FURE — Gentle Reflex"

DARK = (9, 16, 28)
PANEL = (18, 29, 45)
PANEL_LIGHT = (27, 43, 63)
WHITE = (242, 247, 252)
MUTED = (165, 180, 198)
CYAN = (72, 205, 220)
GREEN = (82, 205, 145)
AMBER = (245, 185, 75)
RED = (238, 100, 100)


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        )
        if bold
        else (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        )
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _safe_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _short_stage(value: str) -> str:
    labels = {
        "APPROACH & GRASP": "GRASP",
        "TABLE-SUPPORTED PRE-LIFT CHECKPOINT": "PRE-LIFT CHECK",
        "PAYLOAD + FRICTION CHALLENGE": "PAYLOAD SHIFT",
        "PRE-CHANGE MEMORY: CURRENT": "MEMORY SEEDED",
        "CONTACT RESIDUAL / MEMORY STALE / PROBE": "RESIDUAL PROBE",
        "POST-PROBE STABILIZATION": "STABILIZE",
        "GENTLE LIFT — SLEW LIMITED": "GENTLE LIFT",
        "FIXED BASELINE LIFT — NO REFLEX": "FIXED LIFT",
        "GENTLE SET-DOWN — VERIFYING TABLE SUPPORT": "GENTLE SET-DOWN",
        "TERMINAL HOLD": "TERMINAL HOLD",
    }
    return labels.get(value, value[:22].upper())


def extract_events(telemetry: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Derive timeline markers from actual captured stage and memory changes."""
    events: list[dict[str, Any]] = []
    previous_stage: str | None = None
    previous_memory: str | None = None

    for sample in telemetry:
        stage = str(sample.get("stage", "SIMULATION"))
        memory = str(sample.get("memory_status", "UNKNOWN"))
        if stage != previous_stage:
            events.append(
                {
                    "step": int(sample.get("step", 0)),
                    "time_s": float(sample.get("sim_time_s", 0.0)),
                    "label": _short_stage(stage),
                    "kind": "stage",
                }
            )
            previous_stage = stage
        if memory != previous_memory and memory not in {"NOT USED", "NOT SEEDED"}:
            events.append(
                {
                    "step": int(sample.get("step", 0)),
                    "time_s": float(sample.get("sim_time_s", 0.0)),
                    "label": f"MEMORY {memory}",
                    "kind": "memory",
                }
            )
            previous_memory = memory
        elif memory != previous_memory:
            previous_memory = memory

    return events


def _draw_hud(
    image: Image.Image,
    panel_x: int,
    image_y: int,
    panel_width: int,
    camera_height: int,
    telemetry: dict[str, Any],
) -> None:
    """Draw a translucent telemetry strip over the lower camera image."""
    scale = max(0.5, panel_width / 960.0)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    strip_h = int(126 * scale)
    x0 = panel_x + int(16 * scale)
    y0 = image_y + camera_height - strip_h - int(14 * scale)
    x1 = panel_x + panel_width - int(16 * scale)
    draw.rounded_rectangle(
        (x0, y0, x1, y0 + strip_h),
        radius=int(14 * scale),
        fill=(5, 12, 22, 226),
        outline=(105, 132, 158, 180),
        width=max(1, int(1 * scale)),
    )

    col_gap = int(10 * scale)
    inner_x = x0 + int(16 * scale)
    inner_w = (x1 - x0 - int(32 * scale) - col_gap * 3) // 4
    labels = [
        ("MEMORY", str(telemetry.get("memory_status", "UNKNOWN")), CYAN),
        (
            "MEASURED SLIP",
            (
                f"{_safe_float(telemetry.get('slip_mm')):.3f} mm"
                if _safe_float(telemetry.get("slip_mm")) is not None
                else "N/A"
            ),
            AMBER,
        ),
        (
            "CONTACT WRENCH",
            (
                f"T/N {_safe_float(telemetry.get('contact_wrench_ratio')):.3f}"
                if _safe_float(telemetry.get("contact_wrench_ratio")) is not None
                else "T/N N/A"
            ),
            CYAN,
        ),
        (
            "AUTHORIZATION",
            "FALSE — SIM ONLY",
            GREEN,
        ),
    ]
    label_font = _font(max(10, int(13 * scale)), bold=True)
    value_font = _font(max(12, int(17 * scale)), bold=True)
    note_font = _font(max(9, int(11 * scale)))
    for index, (heading, value, accent) in enumerate(labels):
        x = inner_x + index * (inner_w + col_gap)
        draw.text(
            (x, y0 + int(17 * scale)),
            heading,
            font=label_font,
            fill=MUTED,
        )
        draw.text(
            (x, y0 + int(43 * scale)),
            value[:22],
            font=value_font,
            fill=accent,
        )
        if heading == "CONTACT WRENCH":
            util = _safe_float(telemetry.get("contact_wrench_utilization"))
            util_text = f"index 1/(T/N): {util:.3f}" if util is not None else "index: N/A"
            draw.text(
                (x, y0 + int(78 * scale)),
                util_text,
                font=note_font,
                fill=WHITE,
            )
        elif heading == "MEMORY":
            stage = _short_stage(str(telemetry.get("stage", "")))
            draw.text(
                (x, y0 + int(78 * scale)),
                stage[:22],
                font=note_font,
                fill=WHITE,
            )
        elif heading == "AUTHORIZATION":
            draw.text(
                (x, y0 + int(78 * scale)),
                "No hardware actuation",
                font=note_font,
                fill=WHITE,
            )
        else:
            draw.text(
                (x, y0 + int(78 * scale)),
                f"sim step {int(telemetry.get('step', 0)):04d}",
                font=note_font,
                fill=WHITE,
            )

    image.alpha_composite(overlay)


def _draw_timeline_row(
    draw: ImageDraw.ImageDraw,
    *,
    x: int,
    y: int,
    width: int,
    height: int,
    label: str,
    events: list[dict[str, Any]],
    progress: float,
    max_time_s: float,
    font_size: int,
) -> None:
    label_font = _font(font_size, bold=True)
    event_font = _font(max(9, font_size - 3))
    draw.text((x, y), label, font=label_font, fill=WHITE)
    line_y = y + int(height * 0.60)
    line_x0 = x
    line_x1 = x + width
    draw.line((line_x0, line_y, line_x1, line_y), fill=(81, 103, 128), width=3)

    for event in events:
        ratio = (
            min(1.0, max(0.0, float(event.get("time_s", 0.0)) / max_time_s))
            if max_time_s > 0
            else 0.0
        )
        marker_x = int(line_x0 + ratio * width)
        color = CYAN if event.get("kind") == "memory" else AMBER
        draw.ellipse(
            (marker_x - 5, line_y - 5, marker_x + 5, line_y + 5),
            fill=color,
            outline=WHITE,
            width=1,
        )

    progress_x = int(line_x0 + min(1.0, max(0.0, progress)) * width)
    draw.line((line_x0, line_y, progress_x, line_y), fill=GREEN, width=5)


def compose_split_frame(
    left_frame: np.ndarray,
    right_frame: np.ndarray,
    left_telemetry: dict[str, Any],
    right_telemetry: dict[str, Any],
    *,
    frame_index: int = 0,
    total_frames: int = 1,
    left_events: list[dict[str, Any]] | None = None,
    right_events: list[dict[str, Any]] | None = None,
    output_width: int = VIDEO_WIDTH,
    output_height: int = VIDEO_HEIGHT,
) -> np.ndarray:
    """Compose a full split-screen frame with live HUD and dual event timelines."""
    if output_width < 640 or output_height < 360:
        raise ValueError("output dimensions must be at least 640x360")
    for name, frame in (("left", left_frame), ("right", right_frame)):
        array = np.asarray(frame)
        if array.ndim != 3 or array.shape[2] != 3:
            raise ValueError(f"{name} camera frame must be an HxWx3 RGB array")
        if array.dtype != np.uint8:
            raise ValueError(f"{name} camera frame must use uint8 RGB pixels")

    canvas = Image.new("RGBA", (output_width, output_height), DARK + (255,))
    draw = ImageDraw.Draw(canvas)
    half = output_width // 2
    header_h = int(output_height * 0.075)
    title_h = int(output_height * 0.045)
    camera_h = int(output_height * 0.50)
    camera_y = header_h + title_h
    timeline_y = camera_y + camera_h + int(output_height * 0.018)
    timeline_h = int(output_height * 0.22)
    footer_y = timeline_y + timeline_h
    scale = output_width / VIDEO_WIDTH

    draw.rectangle((0, 0, output_width, header_h), fill=(8, 15, 27, 255))
    title_font = _font(max(17, int(29 * scale)), bold=True)
    subtitle_font = _font(max(9, int(13 * scale)))
    draw.text(
        (int(28 * scale), int(11 * scale)),
        "FURE ROBOTICS  /  PANDA LIFT",
        font=title_font,
        fill=WHITE,
    )
    draw.text(
        (int(28 * scale), int(47 * scale)),
        f"MATCHED SEED 401  •  {FPS} HZ  •  SIMULATION REPLAY  •  FRAME {frame_index + 1}/{total_frames}",
        font=subtitle_font,
        fill=MUTED,
    )

    labels = (LEFT_LABEL, RIGHT_LABEL)
    telemetry_rows = (left_telemetry, right_telemetry)
    frames = (left_frame, right_frame)
    for index in range(2):
        x = index * half
        draw.rectangle(
            (x, header_h, x + half, camera_y),
            fill=PANEL,
        )
        label_font = _font(max(11, int(17 * scale)), bold=True)
        draw.text(
            (x + int(18 * scale), header_h + int(10 * scale)),
            labels[index],
            font=label_font,
            fill=WHITE,
        )
        stage = _short_stage(str(telemetry_rows[index].get("stage", "")))
        draw.text(
            (x + int(18 * scale), header_h + int(32 * scale)),
            stage,
            font=subtitle_font,
            fill=CYAN if index else AMBER,
        )
        panel_image = Image.fromarray(frames[index], mode="RGB").resize(
            (half, camera_h),
            Image.Resampling.LANCZOS,
        ).convert("RGBA")
        canvas.alpha_composite(panel_image, (x, camera_y))
        _draw_hud(
            canvas,
            x,
            camera_y,
            half,
            camera_h,
            telemetry_rows[index],
        )

    draw = ImageDraw.Draw(canvas)
    draw.line((half, header_h, half, camera_y + camera_h), fill=(72, 91, 113), width=max(1, int(2 * scale)))
    draw.rectangle(
        (0, timeline_y, output_width, timeline_y + timeline_h),
        fill=PANEL,
    )
    section_font = _font(max(12, int(18 * scale)), bold=True)
    draw.text(
        (int(28 * scale), timeline_y + int(12 * scale)),
        "EVENT TIMELINE  /  SYNCHRONIZED BY SIMULATION STEP",
        font=section_font,
        fill=WHITE,
    )

    left_events = left_events if left_events is not None else extract_events([])
    right_events = right_events if right_events is not None else extract_events([])
    max_time = max(
        float(left_telemetry.get("sim_time_s", 0.0)),
        float(right_telemetry.get("sim_time_s", 0.0)),
        1.0,
    )
    left_progress = (frame_index + 1) / max(total_frames, 1)
    right_progress = left_progress
    row_h = int(64 * scale)
    _draw_timeline_row(
        draw,
        x=int(32 * scale),
        y=timeline_y + int(49 * scale),
        width=output_width - int(64 * scale),
        height=row_h,
        label="WITHOUT FURE",
        events=left_events,
        progress=left_progress,
        max_time_s=max_time,
        font_size=max(10, int(13 * scale)),
    )
    _draw_timeline_row(
        draw,
        x=int(32 * scale),
        y=timeline_y + int(116 * scale),
        width=output_width - int(64 * scale),
        height=row_h,
        label="WITH FURE",
        events=right_events,
        progress=right_progress,
        max_time_s=max_time,
        font_size=max(10, int(13 * scale)),
    )

    draw.rectangle((0, footer_y, output_width, output_height), fill=(7, 13, 23, 255))
    footer_font = _font(max(9, int(13 * scale)))
    footer_bold = _font(max(10, int(14 * scale)), bold=True)
    footer_line = (
        "SEED 401  |  0.05 → 0.15 kg PAYLOAD  |  CUBE μ = 0.12  |  "
        "14 N PER-FINGER ACTUATOR-MODEL CAP  |  20 Hz"
    )
    draw.text(
        (int(28 * scale), footer_y + int(17 * scale)),
        footer_line,
        font=footer_bold,
        fill=WHITE,
    )
    draw.text(
        (int(28 * scale), footer_y + int(48 * scale)),
        "SIMULATION ONLY • actuation_authorized=False • MuJoCo contact-wrench proxy, not calibrated physical sensors.",
        font=footer_font,
        fill=GREEN,
    )
    draw.text(
        (int(28 * scale), footer_y + int(73 * scale)),
        "Seed 401 is an illustrative calibration trial; the overall calibration gate did not pass.",
        font=footer_font,
        fill=MUTED,
    )
    return np.asarray(canvas.convert("RGB"), dtype=np.uint8)


def write_mp4(
    frames: Iterable[np.ndarray],
    output_path: str | Path,
    *,
    fps: int = FPS,
) -> Path:
    """Write RGB frames to an H.264 MP4 using ImageIO's FFmpeg backend."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    writer = imageio.get_writer(
        str(output),
        fps=int(fps),
        codec="libx264",
        quality=8,
        pixelformat="yuv420p",
        macro_block_size=1,
        ffmpeg_log_level="error",
    )
    try:
        for frame in frames:
            image = np.asarray(frame)
            if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
                raise ValueError("MP4 frames must be uint8 HxWx3 RGB arrays")
            writer.append_data(image)
            count += 1
    finally:
        writer.close()
    if count == 0:
        raise ValueError("refusing to export an empty MP4")
    if not output.is_file() or output.stat().st_size < 512:
        raise RuntimeError(f"MP4 export did not produce a valid artifact: {output}")
    with output.open("rb") as stream:
        if b"ftyp" not in stream.read(64):
            raise RuntimeError(f"output does not contain an MP4 ftyp header: {output}")
    return output


def _capture_trial(
    method: str,
    seed: int,
    output_path: Path,
    *,
    camera: str,
    camera_width: int,
    camera_height: int,
    fps: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    samples: list[dict[str, Any]] = []
    writer = imageio.get_writer(
        str(output_path),
        fps=int(fps),
        codec="libx264",
        quality=8,
        pixelformat="yuv420p",
        macro_block_size=1,
        ffmpeg_log_level="error",
    )

    def callback(frame: np.ndarray, telemetry: dict[str, Any]) -> None:
        writer.append_data(frame)
        samples.append(dict(telemetry))

    try:
        result = run_trial(
            "Panda",
            method,
            int(seed),
            frame_callback=callback,
            render_camera=camera,
            render_width=camera_width,
            render_height=camera_height,
        )
    finally:
        writer.close()

    if not samples:
        raise RuntimeError(f"{method} trial returned no offscreen camera frames")
    if not output_path.is_file() or output_path.stat().st_size < 512:
        raise RuntimeError(f"{method} intermediate video was not written")
    return result, samples


def render_seed_demo(
    output_path: str | Path,
    *,
    seed: int = DEFAULT_SEED,
    fps: int = FPS,
    camera: str = "agentview",
    camera_width: int = CAMERA_WIDTH,
    camera_height: int = CAMERA_HEIGHT,
) -> dict[str, Any]:
    """Run both matched trials and export a synchronized 1920x1080 split-screen."""
    if seed != DEFAULT_SEED:
        raise ValueError("the approved outreach artifact is fixed to matched seed 401")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    metrics_path = output.with_suffix(".json")

    with tempfile.TemporaryDirectory(prefix="fure-splitscreen-") as temp_dir:
        temp = Path(temp_dir)
        baseline_video = temp / "baseline.mp4"
        fure_video = temp / "fure.mp4"

        baseline_result, baseline_samples = _capture_trial(
            "Baseline",
            seed,
            baseline_video,
            camera=camera,
            camera_width=camera_width,
            camera_height=camera_height,
            fps=fps,
        )
        fure_result, fure_samples = _capture_trial(
            "Duna",
            seed,
            fure_video,
            camera=camera,
            camera_width=camera_width,
            camera_height=camera_height,
            fps=fps,
        )

        baseline_reader = imageio.get_reader(str(baseline_video))
        fure_reader = imageio.get_reader(str(fure_video))
        frame_total = max(len(baseline_samples), len(fure_samples))
        baseline_events = extract_events(baseline_samples)
        fure_events = extract_events(fure_samples)

        def composed_frames() -> Iterable[np.ndarray]:
            for frame_index in range(frame_total):
                left_index = min(frame_index, len(baseline_samples) - 1)
                right_index = min(frame_index, len(fure_samples) - 1)
                left_frame = baseline_reader.get_data(left_index)
                right_frame = fure_reader.get_data(right_index)
                left_state = baseline_samples[left_index]
                right_state = fure_samples[right_index]
                yield compose_split_frame(
                    left_frame,
                    right_frame,
                    left_state,
                    right_state,
                    frame_index=frame_index,
                    total_frames=frame_total,
                    left_events=baseline_events,
                    right_events=fure_events,
                )

        try:
            write_mp4(composed_frames(), output, fps=fps)
        finally:
            baseline_reader.close()
            fure_reader.close()

    memory_transitions = []
    previous_status = None
    for sample in fure_samples:
        state = str(sample.get("memory_status", "UNKNOWN"))
        if state != previous_status:
            if state in {"CURRENT", "STALE", "INSUFFICIENT_EVIDENCE"}:
                memory_transitions.append(state)
            previous_status = state

    result = {
        "artifact": output.name,
        "video": {
            "width": VIDEO_WIDTH,
            "height": VIDEO_HEIGHT,
            "fps": int(fps),
            "frames": frame_total,
            "duration_s": frame_total / float(fps),
            "codec": "H.264 / libx264",
            "camera": camera,
        },
        "scenario": {
            "environment": "robosuite Lift",
            "robot": "Panda",
            "seed": int(seed),
            "nominal_cube_mass_kg": 0.05,
            "perturbed_cube_mass_kg": 0.15,
            "mass_multiplier": 3.0,
            "cube_sliding_friction": 0.12,
            "per_finger_actuator_model_cap_n": 14.0,
            "control_frequency_hz": 20,
            "classification": "illustrative calibration trial; not confirmatory evaluation",
        },
        "baseline": {
            "label": LEFT_LABEL,
            "task_success": bool(baseline_result["task_success"]),
            "post_perturbation_slip_mm": float(
                baseline_result["post_perturbation_slip_distance_m"] * 1000.0
            ),
            "memory_status": "NOT USED",
            "actuation_authorized": False,
            "captured_frames": len(baseline_samples),
        },
        "fure": {
            "label": RIGHT_LABEL,
            "task_success": bool(fure_result["task_success"]),
            "post_perturbation_slip_mm": float(
                fure_result["post_perturbation_slip_distance_m"] * 1000.0
            ),
            "memory_status_transitions": memory_transitions,
            "probe_static_grip_margin_ratio": fure_result.get(
                "probe_static_grip_margin_ratio"
            ),
            "lift_action_fraction": fure_result.get("lift_action_fraction"),
            "lift_action_slew_per_step": fure_result.get("lift_action_slew_per_step"),
            "prelift_rejected_table_supported": bool(
                fure_result["prelift_rejected_table_supported"]
            ),
            "setdown_success": bool(fure_result["setdown_success"]),
            "actuation_authorized": False,
            "captured_frames": len(fure_samples),
        },
        "evidence_boundary": [
            "Seed 401 is one illustrative calibration trial, not a confirmatory evaluation.",
            "The complete calibration gate did not pass; held-out seeds 11, 23, and 37 remain unrun.",
            "All rendering and actions are in robosuite / MuJoCo simulation; no physical robot is connected.",
            "Contact-wrench values are simulator-derived proxies, not calibrated physical sensor readings.",
            "actuation_authorized is false for both panels.",
        ],
    }
    metrics_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--fps", type=int, default=FPS)
    parser.add_argument("--camera", default="agentview")
    parser.add_argument("--output", type=Path, default=Path("artifacts/fure_seed401_splitscreen.mp4"))
    args = parser.parse_args()

    summary = render_seed_demo(
        args.output,
        seed=args.seed,
        fps=args.fps,
        camera=args.camera,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"MP4: {args.output}")
    print(f"METRICS: {args.output.with_suffix('.json')}")


if __name__ == "__main__":
    main()
