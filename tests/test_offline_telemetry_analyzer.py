import ast
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.offline_telemetry_analyzer import (
    ACTUATION_AUTHORIZED,
    OFFLINE_ANALYSIS_ONLY,
    actuation_authorized,
    offline_analysis_only,
    analyze_rows,
    read_csv,
    synthetic_rows,
)


def test_synthetic_analysis_records_memory_lifecycle_and_review_flag():
    result = analyze_rows(synthetic_rows(), source="synthetic")
    item = result.objects[0]
    assert result.offline_analysis_only is True
    assert result.actuation_authorized is False
    assert item.evidence_transitions == ("CURRENT", "STALE", "CURRENT")
    assert item.memory_versions == 2
    assert "HUMAN_REVIEW_REQUIRED" in item.flags
    assert item.contact_to_noncontact_ratio > 1
    assert item.path_length_m >= item.net_drift_m


def test_short_log_is_marked_insufficient_and_requires_review():
    item = analyze_rows(synthetic_rows()[:6]).objects[0]
    assert item.status == "INSUFFICIENT_EVIDENCE"
    assert "INSUFFICIENT_EVIDENCE" in item.flags
    assert "HUMAN_REVIEW_REQUIRED" in item.flags


def test_csv_schema_and_values_are_validated(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("timestamp_s,fx\n0,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        read_csv(path)


def test_csv_reader_parses_required_fields(tmp_path):
    path = tmp_path / "ok.csv"
    path.write_text(
        "timestamp_s,fx,fy,fz,ee_x,ee_y,ee_z,object_id,contact_active\n"
        "0,1,0,0,0,0,0,obj,true\n"
        "1,0.1,0,0,0.01,0,0,obj,false\n",
        encoding="utf-8",
    )
    rows = read_csv(path)
    assert len(rows) == 2
    assert rows[0].contact_active is True
    assert rows[1].object_id == "obj"


def test_module_has_offline_locks_and_no_robot_or_network_imports():
    assert OFFLINE_ANALYSIS_ONLY is True
    assert ACTUATION_AUTHORIZED is False
    assert offline_analysis_only is True
    assert actuation_authorized is False
    source = ROOT / "experiments" / "offline_telemetry_analyzer.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert imported.isdisjoint({
        "socket", "requests", "urllib", "http", "rclpy", "rospy", "subprocess",
    })
