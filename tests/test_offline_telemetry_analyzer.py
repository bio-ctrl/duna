import ast
from pathlib import Path

import pytest

from experiments.offline_telemetry_analyzer import (
    ACTUATION_AUTHORIZED,
    OFFLINE_ANALYSIS_ONLY,
    REQUIRED_COLUMNS,
    _synthetic_csv,
    analyze_samples,
    main,
    read_samples,
)
from fure.memory import MemoryStatus


def test_synthetic_csv_exercises_versioned_evidence_lifecycle():
    summary = analyze_samples(read_samples(_synthetic_csv()))[0]
    assert summary.object_id == "demo-object"
    assert summary.contact_sample_count == 18
    assert summary.evidence_transitions == ("CURRENT", "STALE", "CURRENT")
    assert summary.flags == ()
    assert summary.offline_analysis_only is True
    assert summary.actuation_authorized is False


def test_insufficient_contact_evidence_requires_human_review():
    summary = analyze_samples(read_samples(_synthetic_csv())[:3])[0]
    assert MemoryStatus.INSUFFICIENT_EVIDENCE.value in summary.flags
    assert "HUMAN_REVIEW_REQUIRED" in summary.flags
    assert summary.evidence_transitions == ("INSUFFICIENT_EVIDENCE",)


def test_csv_schema_is_strict():
    with pytest.raises(ValueError, match="missing required columns"):
        read_samples(__import__("io").StringIO("timestamp_s,fx\n0,1\n"))


def test_non_finite_values_are_rejected():
    source = _synthetic_csv().getvalue().replace("0.000,2.0000", "0.000,nan")
    with pytest.raises(ValueError, match="must be finite"):
        read_samples(__import__("io").StringIO(source))


def test_demo_cli_prints_offline_terminal_summary(capsys):
    assert main(["--synthetic-csv"]) == 0
    output = capsys.readouterr().out
    assert "CURRENT -> STALE -> CURRENT" in output
    assert "OFFLINE_ANALYSIS_ONLY=True" in output
    assert "ACTUATION_AUTHORIZED=False" in output


def test_safety_constants_are_hard_locked():
    assert OFFLINE_ANALYSIS_ONLY is True
    assert ACTUATION_AUTHORIZED is False
    assert "object_id" in REQUIRED_COLUMNS


def test_analyzer_has_no_live_robot_or_network_imports():
    source = Path(__file__).parents[1] / "experiments" / "offline_telemetry_analyzer.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    forbidden = {"socket", "requests", "httpx", "websocket", "rclpy", "rospy", "subprocess"}
    assert imported.isdisjoint(forbidden)
