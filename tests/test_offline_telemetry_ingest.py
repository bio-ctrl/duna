from __future__ import annotations

import json
from pathlib import Path

import pytest

from fure.adapters.offline_telemetry_ingest import (
    EMBODIMENTS,
    OfflineTelemetryFrame,
    load_offline_frames,
    normalize_row,
    normalize_rows,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments" / "data" / "cross_arm"


@pytest.mark.parametrize(
    ("embodiment", "row"),
    [
        ("franka_panda", {
            "timestamp_s": "0.0", "object_id": "alpha",
            "contact_normal_force_n": "10", "contact_tangential_force_n": "2",
            "ee_x_m": "0.1", "ee_y_m": "0.2", "ee_z_m": "0.3",
            "in_contact": "true",
        }),
        ("ur5e", {
            "time_s": "0.0", "object_id": "alpha",
            "normal_force_n": "10", "tangential_force_n": "2",
            "tcp_x_m": "0.1", "tcp_y_m": "0.2", "tcp_z_m": "0.3",
            "contact": "true",
        }),
        ("lerobot_so101", {
            "timestamp_s": "0.0", "item_id": "alpha",
            "force_normal_n": "10", "force_tangential_n": "2",
            "eef_x_m": "0.1", "eef_y_m": "0.2", "eef_z_m": "0.3",
            "contact_active": "true",
        }),
    ],
)
def test_normalizes_the_three_declared_fure_export_profiles(embodiment, row):
    frame = normalize_row(row, embodiment)
    assert frame.embodiment == embodiment
    assert frame.object_id == "alpha"
    assert frame.normal_force_n == 10.0
    assert frame.tangential_force_n == 2.0
    assert frame.ee_position_m == (0.1, 0.2, 0.3)
    assert frame.contact_active is True
    assert frame.offline_analysis_only is True
    assert frame.actuation_authorized is False


def test_all_three_recorded_format_fixture_files_load_offline():
    assert EMBODIMENTS == ("franka_panda", "ur5e", "lerobot_so101")
    panda = load_offline_frames(DATA / "session_a_franka_panda.csv", "franka_panda")
    so101 = load_offline_frames(DATA / "session_b_lerobot_so101.csv", "lerobot_so101")
    ur5e = load_offline_frames(DATA / "session_c_ur5e_shifted.csv", "ur5e")
    assert len(panda) == len(so101) == len(ur5e) == 8
    assert {panda[0].embodiment, so101[0].embodiment, ur5e[0].embodiment} == set(EMBODIMENTS)


def test_json_row_array_loads_and_normalizes(tmp_path):
    rows = [{
        "time_s": "0.0", "object_id": "alpha",
        "normal_force_n": "10", "tangential_force_n": "2",
        "tcp_x_m": "0.1", "tcp_y_m": "0.2", "tcp_z_m": "0.3",
        "contact": True,
    }]
    path = tmp_path / "telemetry.json"
    path.write_text(json.dumps({"rows": rows}), encoding="utf-8")
    frames = load_offline_frames(path, "ur5e")
    assert len(frames) == 1
    assert frames[0].ee_position_m == (0.1, 0.2, 0.3)


@pytest.mark.parametrize("bad_value", ["NaN", "Inf", "-Inf"])
def test_rejects_non_finite_numeric_values(bad_value):
    row = {
        "timestamp_s": "0", "object_id": "alpha",
        "contact_normal_force_n": bad_value, "contact_tangential_force_n": "2",
        "ee_x_m": "0", "ee_y_m": "0", "ee_z_m": "0", "in_contact": "true",
    }
    with pytest.raises(ValueError, match="finite"):
        normalize_row(row, "franka_panda")


def test_rejects_negative_normal_force():
    row = {
        "timestamp_s": "0", "object_id": "alpha",
        "contact_normal_force_n": "-0.1", "contact_tangential_force_n": "2",
        "ee_x_m": "0", "ee_y_m": "0", "ee_z_m": "0", "in_contact": "true",
    }
    with pytest.raises(ValueError, match="non-negative"):
        normalize_row(row, "franka_panda")


def test_rejects_nested_actuation_or_command_fields():
    row = {
        "time_s": "0", "object_id": "alpha",
        "normal_force_n": "10", "tangential_force_n": "2",
        "tcp_x_m": "0", "tcp_y_m": "0", "tcp_z_m": "0",
        "contact": "true", "metadata": {"motor_command": "close"},
    }
    with pytest.raises(ValueError, match="actuation/command"):
        normalize_row(row, "ur5e")


def test_rejects_unexpected_columns_and_missing_fields():
    row = {
        "time_s": "0", "object_id": "alpha",
        "normal_force_n": "10", "tangential_force_n": "2",
        "tcp_x_m": "0", "tcp_y_m": "0", "tcp_z_m": "0",
        "contact": "true", "comment": "unexpected",
    }
    with pytest.raises(ValueError, match="unexpected telemetry fields"):
        normalize_row(row, "ur5e")
    with pytest.raises(ValueError, match="missing required"):
        normalize_row({"time_s": "0"}, "ur5e")


def test_rejects_non_monotonic_timestamps_per_object():
    rows = [
        {"time_s": "1", "object_id": "alpha", "normal_force_n": "1",
         "tangential_force_n": "0.1", "tcp_x_m": "0", "tcp_y_m": "0",
         "tcp_z_m": "0", "contact": "true"},
        {"time_s": "1", "object_id": "alpha", "normal_force_n": "1",
         "tangential_force_n": "0.1", "tcp_x_m": "0", "tcp_y_m": "0",
         "tcp_z_m": "0", "contact": "true"},
    ]
    with pytest.raises(ValueError, match="must increase"):
        normalize_rows(rows, "ur5e")


def test_frame_locks_cannot_be_overridden():
    with pytest.raises(TypeError):
        OfflineTelemetryFrame(
            timestamp_s=0.0, embodiment="ur5e", object_id="alpha",
            normal_force_n=1.0, tangential_force_n=0.1,
            ee_position_m=(0.0, 0.0, 0.0), contact_active=True,
            actuation_authorized=True,
        )
