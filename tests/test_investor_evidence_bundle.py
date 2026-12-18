from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.generate_investor_evidence_bundle import build_bundle


def test_evidence_bundle_asserts_only_deterministic_offline_fixture_metrics():
    bundle = build_bundle(commit_hash="a" * 40)
    assert bundle["source_commit_hash"] == "a" * 40
    assert all(bundle["verified_metrics"]["offline_fixture_checks"].values())
    assert bundle["verified_metrics"]["session_b_false_stale_alarm_count"] == 0
    assert bundle["verified_metrics"]["session_c_refresh_version"] == "v2"
    assert bundle["safety_boundary"]["offline_analysis_only"] is True
    assert bundle["safety_boundary"]["actuation_authorized"] is False
    assert bundle["safety_boundary"]["physical_hardware_validation"] is False
    assert any("synthetic fixtures" in text for text in bundle["disclosures"])
