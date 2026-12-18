#!/usr/bin/env python3
"""Analyze previously recorded CSV telemetry; never connects to robot systems.

This module is intentionally file-in/file-out only. It has no network, ROS,
robot SDK, command, or actuation interface. Results are descriptive research
summaries and are not operational guidance or safety certification.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import math
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Iterable

from fure.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor

offline_analysis_only = True
actuation_authorized = False
OFFLINE_ANALYSIS_ONLY = offline_analysis_only
ACTUATION_AUTHORIZED = actuation_authorized
REQUIRED_COLUMNS = (
    "timestamp_s", "fx", "fy", "fz", "ee_x", "ee_y", "ee_z",
    "object_id", "contact_active",
)
MIN_ROWS_PER_SEGMENT = 3


@dataclass(frozen=True)
class TelemetryRow:
    timestamp_s: float
    fx: float
    fy: float
    fz: float
    ee_x: float
    ee_y: float
    ee_z: float
    object_id: str
    contact_active: bool

    @property
    def wrench_norm_n(self) -> float:
        return math.sqrt(self.fx**2 + self.fy**2 + self.fz**2)

    @property
    def position(self) -> tuple[float, float, float]:
        return (self.ee_x, self.ee_y, self.ee_z)


@dataclass(frozen=True)
class ObjectAnalysis:
    object_id: str
    rows: int
    contact_rows: int
    contact_wrench_mean_n: float | None
    noncontact_wrench_mean_n: float | None
    contact_to_noncontact_ratio: float | None
    net_drift_m: float
    path_length_m: float
    mean_step_m: float
    max_step_m: float
    drift_rate_mps: float
    evidence_transitions: tuple[str, ...]
    residual_sigma: float | None
    memory_versions: int
    status: str
    flags: tuple[str, ...]


@dataclass(frozen=True)
class AnalysisResult:
    source: str
    objects: tuple[ObjectAnalysis, ...]
    offline_analysis_only: bool = OFFLINE_ANALYSIS_ONLY
    actuation_authorized: bool = ACTUATION_AUTHORIZED

    def __post_init__(self) -> None:
        if self.offline_analysis_only is not True or self.actuation_authorized is not False:
            raise ValueError("offline telemetry analysis is permanently non-actuating")


def _parse_bool(value: str, line_number: int) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError(
        f"line {line_number}: contact_active must be true/false, 1/0, or yes/no"
    )


def read_csv(path: str | Path) -> list[TelemetryRow]:
    """Read and validate a local CSV file with the required fixed schema."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    rows: list[TelemetryRow] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV is empty or has no header")
        missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing:
            raise ValueError(f"CSV missing required columns: {', '.join(missing)}")
        for line_number, raw in enumerate(reader, start=2):
            try:
                numeric = {
                    key: float(raw[key])
                    for key in REQUIRED_COLUMNS[:7]
                }
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"line {line_number}: invalid numeric telemetry value"
                ) from exc
            if not all(math.isfinite(value) for value in numeric.values()):
                raise ValueError(f"line {line_number}: telemetry values must be finite")
            object_id = (raw.get("object_id") or "").strip()
            if not object_id:
                raise ValueError(f"line {line_number}: object_id must be non-empty")
            rows.append(TelemetryRow(
                **numeric,
                object_id=object_id,
                contact_active=_parse_bool(raw.get("contact_active") or "", line_number),
            ))
    if not rows:
        raise ValueError("CSV contains a header but no telemetry rows")
    by_object: dict[str, list[TelemetryRow]] = {}
    for row in rows:
        by_object.setdefault(row.object_id, []).append(row)
    for object_id, group in by_object.items():
        times = [row.timestamp_s for row in group]
        if any(later <= earlier for earlier, later in zip(times, times[1:])):
            raise ValueError(
                f"timestamps for object {object_id!r} must be strictly increasing"
            )
    return rows


def _mean(values: Iterable[float]) -> float | None:
    materialized = list(values)
    return statistics.fmean(materialized) if materialized else None


def _std(values: list[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def _drift(rows: list[TelemetryRow]) -> tuple[float, float, float, float, float]:
    positions = [row.position for row in rows]
    steps = [math.dist(a, b) for a, b in zip(positions, positions[1:])]
    net = math.dist(positions[0], positions[-1]) if len(positions) > 1 else 0.0
    path = math.fsum(steps)
    duration = rows[-1].timestamp_s - rows[0].timestamp_s
    return (
        net, path, _mean(steps) or 0.0, max(steps, default=0.0),
        net / duration if duration > 0 else 0.0,
    )


def _analyze_object(object_id: str, rows: list[TelemetryRow]) -> ObjectAnalysis:
    contact = [row.wrench_norm_n for row in rows if row.contact_active]
    noncontact = [row.wrench_norm_n for row in rows if not row.contact_active]
    contact_mean = _mean(contact)
    noncontact_mean = _mean(noncontact)
    ratio = (
        contact_mean / noncontact_mean
        if contact_mean is not None and noncontact_mean is not None and noncontact_mean > 0
        else None
    )
    net, path, mean_step, max_step, drift_rate = _drift(rows)
    flags: list[str] = []
    transitions: list[str] = []
    residual_sigma: float | None = None
    versions = 0
    status = MemoryStatus.INSUFFICIENT_EVIDENCE.value

    # Three chronological windows are descriptive evidence episodes, not a
    # control sequence. Each window must contain at least three contact rows.
    segment_size = len(rows) // 3
    segments = (
        [rows[:segment_size], rows[segment_size:2 * segment_size], rows[2 * segment_size:]]
        if segment_size else []
    )
    sufficient = (
        len(rows) >= 3 * MIN_ROWS_PER_SEGMENT
        and len(segments) == 3
        and all(
            sum(row.contact_active for row in segment) >= MIN_ROWS_PER_SEGMENT
            for segment in segments
        )
    )
    if not sufficient:
        flags.extend([MemoryStatus.INSUFFICIENT_EVIDENCE.value, "HUMAN_REVIEW_REQUIRED"])
        return ObjectAnalysis(
            object_id, len(rows), len(contact), contact_mean, noncontact_mean, ratio,
            net, path, mean_step, max_step, drift_rate, tuple(transitions), None,
            0, status, tuple(flags),
        )

    episode_means = [
        statistics.fmean(row.wrench_norm_n for row in segment if row.contact_active)
        for segment in segments
    ]
    episode_stds = [
        _std([row.wrench_norm_n for row in segment if row.contact_active])
        for segment in segments
    ]
    # The store is ephemeral: only this offline report uses the evidence.
    with tempfile.TemporaryDirectory(prefix="fure-offline-memory-") as temp_dir:
        store = PhysicalMemoryStore(Path(temp_dir) / "memory.json")
        monitor = ResidualChangeMonitor(threshold_sigma=3.0)
        first = store.add_estimate(
            object_id=object_id, parameter="contact_wrench_norm", value=episode_means[0],
            unit="N", standard_deviation=max(episode_stds[0], 0.01),
            conditions={"source": "offline_csv", "episode": 1},
            evidence_episode_ids=[f"{object_id}:episode-1"], status=MemoryStatus.CURRENT,
        )
        transitions.append(first.status.value)
        assessment = monitor.assess(
            predicted_value=first.value, observed_value=episode_means[1],
            predicted_std=first.standard_deviation,
            observation_std=max(episode_stds[1], 0.01),
        )
        residual_sigma = assessment.normalized_residual
        if assessment.stale:
            store.set_latest_status(object_id, "contact_wrench_norm", MemoryStatus.STALE)
            transitions.append(MemoryStatus.STALE.value)
            flags.append("HUMAN_REVIEW_REQUIRED")
        refreshed = store.add_estimate(
            object_id=object_id, parameter="contact_wrench_norm", value=episode_means[2],
            unit="N", standard_deviation=max(episode_stds[2], 0.01),
            conditions={
                "source": "offline_csv", "episode": 3,
                "refresh_after_review": assessment.stale,
            },
            evidence_episode_ids=[f"{object_id}:episode-3"], status=MemoryStatus.CURRENT,
        )
        transitions.append(refreshed.status.value)
        versions = len(store.history(object_id, "contact_wrench_norm"))
        status = refreshed.status.value
        store.save()

    if not flags:
        flags.append("NO_AUTOMATED_DECISION")
    return ObjectAnalysis(
        object_id, len(rows), len(contact), contact_mean, noncontact_mean, ratio,
        net, path, mean_step, max_step, drift_rate, tuple(transitions), residual_sigma,
        versions, status, tuple(flags),
    )


def analyze_rows(rows: list[TelemetryRow], source: str = "<memory>") -> AnalysisResult:
    grouped: dict[str, list[TelemetryRow]] = {}
    for row in rows:
        grouped.setdefault(row.object_id, []).append(row)
    analyses = tuple(
        _analyze_object(key, value) for key, value in sorted(grouped.items())
    )
    return AnalysisResult(source=source, objects=analyses)


def synthetic_rows() -> list[TelemetryRow]:
    """Return a deterministic offline example containing a change episode."""
    rows: list[TelemetryRow] = []
    for index in range(30):
        segment = index // 10
        magnitude = (1.0, 3.5, 3.5)[segment]
        contact = index % 4 != 0
        force = magnitude if contact else 0.1
        rows.append(TelemetryRow(
            timestamp_s=index * 0.1, fx=force, fy=0.0, fz=0.0,
            ee_x=index * 0.0005, ee_y=0.0, ee_z=0.2,
            object_id="synthetic-object", contact_active=contact,
        ))
    return rows


def render_summary(result: AnalysisResult) -> str:
    headers = ("OBJECT", "ROWS", "CONTACT", "WRENCH RATIO", "NET DRIFT", "MEMORY", "FLAGS")
    data = []
    for item in result.objects:
        ratio = (
            f"{item.contact_to_noncontact_ratio:.2f}x"
            if item.contact_to_noncontact_ratio is not None else "n/a"
        )
        flags = ",".join(item.flags) if item.flags else "none"
        data.append((
            item.object_id, str(item.rows), str(item.contact_rows), ratio,
            f"{item.net_drift_m * 1000:.2f} mm", item.status, flags,
        ))
    widths = [
        max(len(headers[i]), *(len(row[i]) for row in data))
        for i in range(len(headers))
    ]
    line = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    def format_row(values: tuple[str, ...]) -> str:
        return "| " + " | ".join(
            values[i].ljust(widths[i]) for i in range(len(values))
        ) + " |"

    output = [line, format_row(headers), line]
    output.extend(format_row(row) for row in data)
    output.append(line)
    output.append(
        f"offline_analysis_only={result.offline_analysis_only}  "
        f"actuation_authorized={result.actuation_authorized}"
    )
    output.append(
        "Descriptive offline analysis only; not a robot monitor, controller, "
        "or safety certification."
    )
    return "\n".join(output)


def _write_synthetic_csv(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(REQUIRED_COLUMNS)
        for row in synthetic_rows():
            writer.writerow((
                row.timestamp_s, row.fx, row.fy, row.fz, row.ee_x, row.ee_y,
                row.ee_z, row.object_id, str(row.contact_active).lower(),
            ))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--csv", type=Path,
        help="path to a previously recorded CSV telemetry file",
    )
    source.add_argument(
        "--synthetic-csv", action="store_true",
        help="analyze a generated offline demonstration CSV",
    )
    args = parser.parse_args(argv)
    try:
        if args.synthetic_csv:
            with tempfile.TemporaryDirectory(prefix="fure-synthetic-csv-") as temp_dir:
                csv_path = Path(temp_dir) / "synthetic_telemetry.csv"
                _write_synthetic_csv(csv_path)
                result = analyze_rows(
                    read_csv(csv_path), source="synthetic demonstration CSV"
                )
        else:
            result = analyze_rows(read_csv(args.csv), source=str(args.csv))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"FURE OFFLINE TELEMETRY SUMMARY — {result.source}")
    print(render_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
