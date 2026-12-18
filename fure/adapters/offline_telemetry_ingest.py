"""Strictly offline normalizers for previously recorded robot telemetry.

The schema profiles below are Fure export contracts, not vendor-native SDK
interfaces. They only parse local CSV/JSON rows and cannot command hardware.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import re
from typing import Any, Iterable, Mapping

offline_analysis_only = True
actuation_authorized = False

EMBODIMENTS = ("franka_panda", "ur5e", "lerobot_so101")

# Explicit, narrow Fure-export schemas. No vendor SDK or runtime adapter is used.
SCHEMAS: dict[str, dict[str, str]] = {
    "franka_panda": {
        "timestamp_s": "timestamp_s",
        "object_id": "object_id",
        "normal_force_n": "contact_normal_force_n",
        "tangential_force_n": "contact_tangential_force_n",
        "ee_x": "ee_x_m",
        "ee_y": "ee_y_m",
        "ee_z": "ee_z_m",
        "contact_active": "in_contact",
    },
    "ur5e": {
        "timestamp_s": "time_s",
        "object_id": "object_id",
        "normal_force_n": "normal_force_n",
        "tangential_force_n": "tangential_force_n",
        "ee_x": "tcp_x_m",
        "ee_y": "tcp_y_m",
        "ee_z": "tcp_z_m",
        "contact_active": "contact",
    },
    "lerobot_so101": {
        "timestamp_s": "timestamp_s",
        "object_id": "item_id",
        "normal_force_n": "force_normal_n",
        "tangential_force_n": "force_tangential_n",
        "ee_x": "eef_x_m",
        "ee_y": "eef_y_m",
        "ee_z": "eef_z_m",
        "contact_active": "contact_active",
    },
}

_FORBIDDEN_KEY_PARTS = (
    "command", "cmd", "action", "actuat", "motor", "joint",
    "trajectory", "torque", "velocitycmd", "setpoint",
    "targetpose", "positiontarget", "servo", "gripper",
)
_KEY_NORMALIZER = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class OfflineTelemetryFrame:
    timestamp_s: float
    embodiment: str
    object_id: str
    normal_force_n: float
    tangential_force_n: float
    ee_position_m: tuple[float, float, float]
    contact_active: bool
    offline_analysis_only: bool = field(default=True, init=False)
    actuation_authorized: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if self.offline_analysis_only is not True or self.actuation_authorized is not False:
            raise ValueError("offline frame safety constants cannot be overridden")


def _reject_command_fields(value: Any, location: str = "row") -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            normalized = _KEY_NORMALIZER.sub("", str(key).lower())
            if any(part in normalized for part in _FORBIDDEN_KEY_PARTS):
                raise ValueError(
                    f"{location}: actuation/command field is prohibited: {key!r}"
                )
            _reject_command_fields(nested, f"{location}.{key}")
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _reject_command_fields(nested, f"{location}[{index}]")


def _number(row: Mapping[str, Any], source_key: str, field_name: str) -> float:
    try:
        value = float(row[source_key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"missing or invalid {field_name!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"{field_name!r} must be finite")
    return value


def _boolean(value: Any, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
    raise ValueError(f"{field_name!r} must be a boolean or true/false, 1/0, yes/no")


def normalize_row(row: Mapping[str, Any], embodiment: str) -> OfflineTelemetryFrame:
    """Normalize one row from a declared Fure export schema."""
    if embodiment not in SCHEMAS:
        raise ValueError(f"unsupported embodiment {embodiment!r}; expected one of {EMBODIMENTS}")
    _reject_command_fields(row)
    if not isinstance(row, Mapping):
        raise ValueError("telemetry row must be a mapping")
    schema = SCHEMAS[embodiment]
    expected = set(schema.values())
    received = set(row)
    missing = sorted(expected - received)
    extra = sorted(received - expected)
    if missing:
        raise ValueError(f"missing required telemetry fields: {', '.join(missing)}")
    if extra:
        raise ValueError(f"unexpected telemetry fields rejected by strict schema: {', '.join(map(str, extra))}")

    timestamp = _number(row, schema["timestamp_s"], "timestamp_s")
    normal = _number(row, schema["normal_force_n"], "normal_force_n")
    tangent = _number(row, schema["tangential_force_n"], "tangential_force_n")
    if timestamp < 0:
        raise ValueError("timestamp_s must be non-negative")
    if normal < 0:
        raise ValueError("normal_force_n must be non-negative")
    if tangent < 0:
        raise ValueError("tangential_force_n magnitude must be non-negative")
    object_id = str(row[schema["object_id"]]).strip()
    if not object_id:
        raise ValueError("object_id must be non-empty")
    position = (
        _number(row, schema["ee_x"], "ee_position_m.x"),
        _number(row, schema["ee_y"], "ee_position_m.y"),
        _number(row, schema["ee_z"], "ee_position_m.z"),
    )
    contact = _boolean(row[schema["contact_active"]], "contact_active")
    return OfflineTelemetryFrame(
        timestamp_s=timestamp,
        embodiment=embodiment,
        object_id=object_id,
        normal_force_n=normal,
        tangential_force_n=tangent,
        ee_position_m=position,
        contact_active=contact,
    )


def normalize_rows(
    rows: Iterable[Mapping[str, Any]], embodiment: str
) -> tuple[OfflineTelemetryFrame, ...]:
    """Normalize ordered records and reject non-monotonic per-object timestamps."""
    frames: list[OfflineTelemetryFrame] = []
    last_timestamp: dict[str, float] = {}
    for index, row in enumerate(rows):
        frame = normalize_row(row, embodiment)
        previous = last_timestamp.get(frame.object_id)
        if previous is not None and frame.timestamp_s <= previous:
            raise ValueError(
                f"timestamp_s must increase for object {frame.object_id!r} "
                f"(row index {index})"
            )
        last_timestamp[frame.object_id] = frame.timestamp_s
        frames.append(frame)
    if not frames:
        raise ValueError("input contains no telemetry rows")
    return tuple(frames)


def load_offline_frames(
    path: str | Path, embodiment: str
) -> tuple[OfflineTelemetryFrame, ...]:
    """Load a local CSV or JSON file; network and device paths are not supported."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"offline telemetry file not found: {source}")
    suffix = source.suffix.lower()
    if suffix == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise ValueError("CSV is missing a header")
            return normalize_rows(reader, embodiment)
    if suffix == ".json":
        payload = json.loads(source.read_text(encoding="utf-8"))
        _reject_command_fields(payload, "json")
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict) and set(payload) == {"rows"}:
            rows = payload["rows"]
        else:
            raise ValueError("JSON must be a row array or an object containing only 'rows'")
        if not isinstance(rows, list):
            raise ValueError("JSON 'rows' must be an array")
        return normalize_rows(rows, embodiment)
    raise ValueError("only local .csv and .json telemetry files are supported")
