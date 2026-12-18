"""Deterministic cross-embodiment benchmark using local, recorded-format CSV fixtures.

The fixtures in experiments/data/cross_arm are synthetic test records. They
exercise offline normalization and memory-transfer logic; they are not
measurements from physical Panda, UR5e, or SO-101 hardware.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Any

from fure.adapters.offline_telemetry_ingest import (
    OfflineTelemetryFrame,
    load_offline_frames,
)
from fure.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor

offline_analysis_only = True
actuation_authorized = False
DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data" / "cross_arm"
MIN_CONTACT_SAMPLES = 5
MAX_NORMAL_FORCE_STD_N = 0.75
MAX_FRICTION_PROXY_STD = 0.08
RESIDUAL_THRESHOLD_SIGMA = 3.0


def _contact_metrics(
    frames: tuple[OfflineTelemetryFrame, ...],
) -> dict[str, float | int]:
    contact = [frame for frame in frames if frame.contact_active]
    if len(contact) < MIN_CONTACT_SAMPLES:
        raise ValueError(
            f"insufficient contact samples: {len(contact)} < {MIN_CONTACT_SAMPLES}"
        )
    normal = [frame.normal_force_n for frame in contact]
    ratios = [
        frame.tangential_force_n / frame.normal_force_n
        for frame in contact if frame.normal_force_n > 0
    ]
    if len(ratios) < MIN_CONTACT_SAMPLES:
        raise ValueError("insufficient positive-normal-force samples for friction proxy")
    return {
        "sample_count": len(contact),
        "normal_force_mean_n": statistics.fmean(normal),
        "normal_force_std_n": statistics.stdev(normal) if len(normal) > 1 else 0.0,
        "friction_proxy_mean": statistics.fmean(ratios),
        "friction_proxy_std": statistics.stdev(ratios) if len(ratios) > 1 else 0.0,
    }


def _metric_payload(metrics: dict[str, float | int]) -> dict[str, float | int]:
    return {
        key: round(value, 8) if isinstance(value, float) else value
        for key, value in metrics.items()
    }


def run_benchmark(
    data_dir: str | Path = DEFAULT_DATA_DIR, *, high_noise: bool = False
) -> dict[str, Any]:
    """Run three recorded-format sessions without a robot or network interface."""
    if offline_analysis_only is not True or actuation_authorized is not False:
        raise RuntimeError("offline benchmark safety constants were modified")
    root = Path(data_dir)
    session_a_path = root / "session_a_franka_panda.csv"
    session_b_path = root / "session_b_lerobot_so101.csv"
    session_c_path = root / (
        "session_c_ur5e_high_noise.csv" if high_noise
        else "session_c_ur5e_shifted.csv"
    )

    session_a = load_offline_frames(session_a_path, "franka_panda")
    session_b = load_offline_frames(session_b_path, "lerobot_so101")
    session_c = load_offline_frames(session_c_path, "ur5e")
    for label, frames in (("A", session_a), ("B", session_b), ("C", session_c)):
        if any(
            frame.offline_analysis_only is not True
            or frame.actuation_authorized is not False
            for frame in frames
        ):
            raise RuntimeError(f"session {label} violated the offline safety invariant")

    metrics_a = _contact_metrics(session_a)
    metrics_b = _contact_metrics(session_b)
    metrics_c = _contact_metrics(session_c)
    parameter_specs = (
        ("normal_force_n", "N", "normal_force_mean_n", "normal_force_std_n", 0.05),
        (
            "friction_proxy", "ratio", "friction_proxy_mean",
            "friction_proxy_std", 0.005,
        ),
    )
    monitor = ResidualChangeMonitor(threshold_sigma=RESIDUAL_THRESHOLD_SIGMA)

    with tempfile.TemporaryDirectory(prefix="fure-cross-arm-memory-") as temp_dir:
        store = PhysicalMemoryStore(Path(temp_dir) / "memory.json")
        records_v1 = {}
        for parameter, unit, mean_key, std_key, floor in parameter_specs:
            records_v1[parameter] = store.add_estimate(
                object_id="object_alpha",
                parameter=parameter,
                value=float(metrics_a[mean_key]),
                unit=unit,
                standard_deviation=max(float(metrics_a[std_key]), floor),
                conditions={
                    "source_embodiment": "franka_panda",
                    "source_session": "A",
                    "fixture_kind": "synthetic_offline_fixture",
                },
                evidence_episode_ids=["session-A-franka-panda"],
                status=MemoryStatus.CURRENT,
                created_at_utc="2026-12-18T00:00:00+00:00",
            )

        # Session B checks transfer without updating or replacing v1.
        session_b_residuals: dict[str, float] = {}
        session_b_stale_count = 0
        for parameter, unit, mean_key, std_key, floor in parameter_specs:
            prior = records_v1[parameter]
            assessment = monitor.assess(
                predicted_value=prior.value,
                observed_value=float(metrics_b[mean_key]),
                predicted_std=prior.standard_deviation,
                # Compare aggregate means using the declared instrument floor;
                # empirical spread is evaluated separately as an evidence bound.
                observation_std=floor,
            )
            session_b_residuals[parameter] = assessment.normalized_residual
            if assessment.stale:
                session_b_stale_count += 1

        # Session C tests a physical change. The previous version is first
        # marked STALE; new evidence is accepted only when sample/noise bounds
        # pass. Otherwise the version remains fail-closed.
        session_c_residuals: dict[str, float] = {}
        change_detected = False
        for parameter, unit, mean_key, std_key, floor in parameter_specs:
            prior = records_v1[parameter]
            assessment = monitor.assess(
                predicted_value=prior.value,
                observed_value=float(metrics_c[mean_key]),
                predicted_std=prior.standard_deviation,
                # High sample noise must not hide a mean shift: residual detection
                # uses the declared noise floor while sample spread gates refresh.
                observation_std=floor,
            )
            session_c_residuals[parameter] = assessment.normalized_residual
            change_detected = change_detected or assessment.stale

        if change_detected:
            for parameter, *_ in parameter_specs:
                store.set_latest_status(
                    "object_alpha", parameter, MemoryStatus.STALE
                )

        evidence_bounded = (
            int(metrics_c["sample_count"]) >= MIN_CONTACT_SAMPLES
            and float(metrics_c["normal_force_std_n"]) <= MAX_NORMAL_FORCE_STD_N
            and float(metrics_c["friction_proxy_std"]) <= MAX_FRICTION_PROXY_STD
        )
        appended_v2 = False
        if change_detected and evidence_bounded:
            for parameter, unit, mean_key, std_key, floor in parameter_specs:
                store.add_estimate(
                    object_id="object_alpha",
                    parameter=parameter,
                    value=float(metrics_c[mean_key]),
                    unit=unit,
                    standard_deviation=max(float(metrics_c[std_key]), floor),
                    conditions={
                        "source_embodiment": "ur5e",
                        "source_session": "C",
                        "refreshed_after_residual": True,
                        "fixture_kind": "synthetic_offline_fixture",
                    },
                    evidence_episode_ids=["session-C-ur5e-shifted"],
                    status=MemoryStatus.CURRENT,
                    created_at_utc="2026-12-18T00:02:00+00:00",
                )
            appended_v2 = True
            final_status = MemoryStatus.CURRENT.value
            c_memory_event = "v1 STALE -> v2 CURRENT"
        elif change_detected:
            for parameter, *_ in parameter_specs:
                store.set_latest_status(
                    "object_alpha", parameter, MemoryStatus.INSUFFICIENT_EVIDENCE
                )
            final_status = MemoryStatus.INSUFFICIENT_EVIDENCE.value
            c_memory_event = "v1 STALE -> INSUFFICIENT_EVIDENCE"
        else:
            final_status = MemoryStatus.CURRENT.value
            c_memory_event = "no material change detected"

        history = {}
        for parameter, *_ in parameter_specs:
            history[parameter] = [
                {
                    "version": record.version,
                    "value": round(record.value, 8),
                    "unit": record.unit,
                    "status": record.status.value,
                    "evidence_episode_ids": list(record.evidence_episode_ids),
                }
                for record in store.history("object_alpha", parameter)
            ]

        session_data = {
            "A": {
                "embodiment": "franka_panda",
                "samples": len(session_a),
                "metrics": _metric_payload(metrics_a),
                "memory_version": "v1",
                "memory_status": "CURRENT",
                "offline_analysis_only": True,
                "actuation_authorized": False,
            },
            "B": {
                "embodiment": "lerobot_so101",
                "samples": len(session_b),
                "metrics": _metric_payload(metrics_b),
                "reused_memory_version": "v1",
                "residual_sigma": {
                    key: round(value, 8)
                    for key, value in session_b_residuals.items()
                },
                "false_stale_alarm_count": session_b_stale_count,
                "memory_status": "CURRENT" if session_b_stale_count == 0 else "HUMAN_REVIEW_REQUIRED",
                "offline_analysis_only": True,
                "actuation_authorized": False,
            },
            "C": {
                "embodiment": "ur5e",
                "samples": len(session_c),
                "fixture": session_c_path.name,
                "metrics": _metric_payload(metrics_c),
                "residual_sigma": {
                    key: round(value, 8)
                    for key, value in session_c_residuals.items()
                },
                "change_detected": change_detected,
                "v1_status_after_residual": (
                    "STALE" if change_detected else "CURRENT"
                ),
                "bounded_evidence_accepted": evidence_bounded,
                "appended_memory_version": "v2" if appended_v2 else None,
                "memory_event": c_memory_event,
                "final_memory_status": final_status,
                "flags": (
                    [] if appended_v2
                    else ["INSUFFICIENT_EVIDENCE", "HUMAN_REVIEW_REQUIRED"]
                    if change_detected else ["NO_CHANGE_FLAG"]
                ),
                "offline_analysis_only": True,
                "actuation_authorized": False,
            },
        }
        result = {
            "benchmark": "Fure cross-arm offline transfer v1",
            "fixture_provenance": (
                "Synthetic deterministic CSV fixtures using the documented Fure "
                "export profiles; not physical robot recordings."
            ),
            "object_id": "object_alpha",
            "threshold_sigma": RESIDUAL_THRESHOLD_SIGMA,
            "evidence_bounds": {
                "minimum_contact_samples": MIN_CONTACT_SAMPLES,
                "maximum_normal_force_std_n": MAX_NORMAL_FORCE_STD_N,
                "maximum_friction_proxy_std": MAX_FRICTION_PROXY_STD,
            },
            "sessions": session_data,
            "memory_history": history,
            "expected_path": (
                "A Panda v1 CURRENT -> B SO-101 reuses v1 with zero false-stale "
                "alarms -> C UR5e shift marks v1 STALE and refreshes v2 CURRENT"
            ),
            "offline_analysis_only": True,
            "actuation_authorized": False,
            "physical_hardware_validation": False,
            "simulation_or_offline_only": True,
        }
    return result


def render_summary(result: dict[str, Any]) -> str:
    headers = ("SESSION", "EMBODIMENT", "NORMAL MEAN", "FRICTION PROXY", "MEMORY EVENT", "STATUS")
    rows = []
    for key in ("A", "B", "C"):
        item = result["sessions"][key]
        metrics = item["metrics"]
        if key == "A":
            event = "establish v1"
        elif key == "B":
            event = f"reuse v1 ({item['false_stale_alarm_count']} false stale)"
        else:
            event = item["memory_event"]
        rows.append((
            key, item["embodiment"],
            f"{metrics['normal_force_mean_n']:.3f} N",
            f"{metrics['friction_proxy_mean']:.3f}",
            event,
            (
                item["final_memory_status"]
                if "final_memory_status" in item else item["memory_status"]
            ),
        ))
    widths = [max(len(headers[i]), *(len(row[i]) for row in rows)) for i in range(len(headers))]
    separator = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    def line(values: tuple[str, ...]) -> str:
        return "| " + " | ".join(values[i].ljust(widths[i]) for i in range(len(values))) + " |"

    return "\n".join([
        separator, line(headers), separator,
        *(line(row) for row in rows), separator,
        f"offline_analysis_only={result['offline_analysis_only']}  "
        f"actuation_authorized={result['actuation_authorized']}",
        "Synthetic offline fixtures only; not physical-hardware validation.",
    ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--high-noise", action="store_true",
                        help="exercise fail-closed insufficient-evidence behavior")
    parser.add_argument(
        "--output", type=Path,
        default=Path(__file__).resolve().parent / "CROSS_ARM_OFFLINE_TRANSFER_RESULTS.json",
    )
    args = parser.parse_args(argv)
    try:
        result = run_benchmark(args.data_dir, high_noise=args.high_noise)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(render_summary(result))
    print(f"JSON evidence: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
