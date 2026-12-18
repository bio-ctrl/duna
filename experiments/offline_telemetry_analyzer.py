"""Offline descriptive analysis of completed CSV telemetry files only.

No robot, ROS, network, streaming, or actuation interfaces are present.
The tangential/normal ratio is coordinate-dependent: sqrt(fx**2 + fy**2)
divided by abs(fz). It is not a calibrated physical measurement.
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from fure.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor

REQUIRED_COLUMNS = (
    "timestamp_s", "fx", "fy", "fz", "ee_x", "ee_y", "ee_z",
    "object_id", "contact_active",
)
OFFLINE_ANALYSIS_ONLY = True
ACTUATION_AUTHORIZED = False
MIN_CONTACT_SAMPLES = 6
NORMAL_FORCE_EPSILON = 1e-9


@dataclass(frozen=True)
class TelemetrySample:
    timestamp_s: float
    fx: float
    fy: float
    fz: float
    ee_x: float
    ee_y: float
    ee_z: float
    object_id: str
    contact_active: bool


@dataclass(frozen=True)
class ObjectSummary:
    object_id: str
    row_count: int
    contact_sample_count: int
    mean_tangential_normal_ratio: float | None
    max_tangential_normal_ratio: float | None
    mean_ee_drift_mm: float | None
    max_ee_drift_mm: float | None
    evidence_transitions: tuple[str, ...]
    flags: tuple[str, ...]
    offline_analysis_only: bool = True
    actuation_authorized: bool = False


def _parse_bool(value: str, line_number: int) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes"}:
        return True
    if normalized in {"0", "false", "no"}:
        return False
    raise ValueError(f"line {line_number}: invalid contact_active value")


def _finite_float(value: str, field: str, line_number: int) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"line {line_number}: {field} must be numeric") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"line {line_number}: {field} must be finite")
    return parsed


def read_samples(source: str | Path | io.TextIOBase) -> list[TelemetrySample]:
    """Read a closed CSV file or in-memory text stream."""
    close_after = not hasattr(source, "read")
    handle = Path(source).open("r", encoding="utf-8", newline="") if close_after else source
    try:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        missing = [name for name in REQUIRED_COLUMNS if name not in fields]
        if missing:
            raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")
        samples = []
        for line_number, row in enumerate(reader, start=2):
            object_id = (row.get("object_id") or "").strip()
            if not object_id:
                raise ValueError(f"line {line_number}: object_id must be non-empty")
            samples.append(
                TelemetrySample(
                    timestamp_s=_finite_float(row["timestamp_s"], "timestamp_s", line_number),
                    fx=_finite_float(row["fx"], "fx", line_number),
                    fy=_finite_float(row["fy"], "fy", line_number),
                    fz=_finite_float(row["fz"], "fz", line_number),
                    ee_x=_finite_float(row["ee_x"], "ee_x", line_number),
                    ee_y=_finite_float(row["ee_y"], "ee_y", line_number),
                    ee_z=_finite_float(row["ee_z"], "ee_z", line_number),
                    object_id=object_id,
                    contact_active=_parse_bool(row["contact_active"], line_number),
                )
            )
        if not samples:
            raise ValueError("CSV contains no telemetry rows")
        return samples
    finally:
        if close_after:
            handle.close()


def _synthetic_csv() -> io.StringIO:
    """Create a deterministic in-memory CSV with a changed middle window."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=REQUIRED_COLUMNS)
    writer.writeheader()
    ratios = [
        0.20, 0.21, 0.19, 0.20, 0.21, 0.19,
        0.78, 0.82, 0.80, 0.79, 0.81, 0.80,
        0.21, 0.20, 0.22, 0.21, 0.20, 0.19,
    ]
    for index, ratio in enumerate(ratios):
        writer.writerow(
            {
                "timestamp_s": f"{index * 0.05:.3f}",
                "fx": f"{ratio * 10.0:.4f}",
                "fy": "0.0",
                "fz": "10.0",
                "ee_x": f"{0.001 * index:.5f}",
                "ee_y": "0.0",
                "ee_z": "0.1000",
                "object_id": "demo-object",
                "contact_active": "true",
            }
        )
    output.seek(0)
    return output


def _ratio(sample: TelemetrySample) -> float | None:
    if not sample.contact_active or abs(sample.fz) <= NORMAL_FORCE_EPSILON:
        return None
    return math.hypot(sample.fx, sample.fy) / abs(sample.fz)


def analyze_samples(samples: Iterable[TelemetrySample]) -> list[ObjectSummary]:
    """Analyze samples and exercise Fure's versioned memory primitives."""
    grouped: dict[str, list[TelemetrySample]] = defaultdict(list)
    for sample in samples:
        grouped[sample.object_id].append(sample)
    if not grouped:
        raise ValueError("no telemetry samples supplied")

    summaries = []
    for object_id, object_samples in sorted(grouped.items()):
        ratios = [value for sample in object_samples if (value := _ratio(sample)) is not None]
        first_position = (object_samples[0].ee_x, object_samples[0].ee_y, object_samples[0].ee_z)
        drift_mm = [
            math.dist(first_position, (sample.ee_x, sample.ee_y, sample.ee_z)) * 1000.0
            for sample in object_samples
        ]
        transitions: list[str] = []
        flags: list[str] = []

        if len(ratios) < MIN_CONTACT_SAMPLES:
            transitions.append(MemoryStatus.INSUFFICIENT_EVIDENCE.value)
            flags.extend([MemoryStatus.INSUFFICIENT_EVIDENCE.value, "HUMAN_REVIEW_REQUIRED"])
        else:
            store = PhysicalMemoryStore(Path(":offline-memory:"))
            window = len(ratios) // 3
            baseline, changed, refreshed = (
                ratios[:window],
                ratios[window : 2 * window],
                ratios[2 * window :],
            )
            baseline_mean = statistics.fmean(baseline)
            baseline_std = max(statistics.stdev(baseline), 0.01)
            store.add_estimate(
                object_id=object_id,
                parameter="tangential_normal_ratio",
                value=baseline_mean,
                unit="ratio",
                standard_deviation=baseline_std,
                conditions={"source": "offline_csv", "normal_axis": "z"},
                evidence_episode_ids=[f"offline-csv:{object_id}:window-1"],
                status=MemoryStatus.CURRENT,
            )
            transitions.append(MemoryStatus.CURRENT.value)

            assessment = ResidualChangeMonitor(threshold_sigma=3.0).assess(
                predicted_value=baseline_mean,
                observed_value=statistics.fmean(changed),
                predicted_std=baseline_std,
                observation_std=max(statistics.stdev(changed), 0.01),
            )
            if assessment.stale:
                store.set_latest_status(object_id, "tangential_normal_ratio", MemoryStatus.STALE)
                transitions.append(MemoryStatus.STALE.value)
                if len(refreshed) < 2:
                    flags.append("HUMAN_REVIEW_REQUIRED")
                else:
                    store.add_estimate(
                        object_id=object_id,
                        parameter="tangential_normal_ratio",
                        value=statistics.fmean(refreshed),
                        unit="ratio",
                        standard_deviation=max(statistics.stdev(refreshed), 0.01),
                        conditions={"source": "offline_csv", "normal_axis": "z"},
                        evidence_episode_ids=[f"offline-csv:{object_id}:window-3"],
                        status=MemoryStatus.CURRENT,
                    )
                    transitions.append(MemoryStatus.CURRENT.value)

        summaries.append(
            ObjectSummary(
                object_id=object_id,
                row_count=len(object_samples),
                contact_sample_count=len(ratios),
                mean_tangential_normal_ratio=statistics.fmean(ratios) if ratios else None,
                max_tangential_normal_ratio=max(ratios) if ratios else None,
                mean_ee_drift_mm=statistics.fmean(drift_mm) if drift_mm else None,
                max_ee_drift_mm=max(drift_mm) if drift_mm else None,
                evidence_transitions=tuple(transitions),
                flags=tuple(dict.fromkeys(flags)),
            )
        )
    return summaries


def analyze_csv(path: str | Path) -> list[ObjectSummary]:
    return analyze_samples(read_samples(path))


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.4f}"


def render_summary(summaries: Iterable[ObjectSummary]) -> str:
    headers = (
        "OBJECT", "ROWS", "CONTACT", "MEAN RATIO", "MAX RATIO",
        "MEAN DRIFT mm", "MAX DRIFT mm", "EVIDENCE", "FLAGS",
    )
    rows = []
    for item in summaries:
        rows.append(
            (
                item.object_id, str(item.row_count), str(item.contact_sample_count),
                _fmt(item.mean_tangential_normal_ratio), _fmt(item.max_tangential_normal_ratio),
                _fmt(item.mean_ee_drift_mm), _fmt(item.max_ee_drift_mm),
                " -> ".join(item.evidence_transitions),
                ", ".join(item.flags) if item.flags else "NONE",
            )
        )
    widths = [max(len(headers[i]), *(len(row[i]) for row in rows)) for i in range(len(headers))]
    header = " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers)))
    rule = "-+-".join("-" * width for width in widths)
    body = [" | ".join(row[i].ljust(widths[i]) for i in range(len(headers))) for row in rows]
    return "\n".join(
        [header, rule, *body, "", "OFFLINE_ANALYSIS_ONLY=True  ACTUATION_AUTHORIZED=False"]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze a completed telemetry CSV; offline only.")
    parser.add_argument("csv_path", nargs="?", help="path to a previously recorded CSV log")
    parser.add_argument("--synthetic-csv", action="store_true", help="run an in-memory CSV demo")
    args = parser.parse_args(argv)
    if args.synthetic_csv and args.csv_path:
        parser.error("provide either csv_path or --synthetic-csv, not both")
    if not args.synthetic_csv and not args.csv_path:
        parser.error("provide csv_path or --synthetic-csv")
    source = _synthetic_csv() if args.synthetic_csv else args.csv_path
    print(render_summary(analyze_samples(read_samples(source))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
