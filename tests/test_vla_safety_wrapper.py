from __future__ import annotations

from fure.adapters.vla_safety_wrapper import inspect_policy_context
from fure.memory import MemoryStatus, PhysicalMemoryStore


def _memory(tmp_path, status=MemoryStatus.CURRENT):
    store = PhysicalMemoryStore(tmp_path / "memory.json")
    store.add_estimate(
        object_id="sample-object",
        parameter="surface_profile",
        value=0.5,
        unit="dimensionless",
        standard_deviation=0.02,
        conditions={"fixture": "unit-test-only"},
        evidence_episode_ids=["offline-episode-1", "offline-episode-2"],
        status=status,
        created_at_utc="2026-12-18T00:00:00+00:00",
    )
    return store


def test_current_record_returns_metadata_but_never_force_bounds_or_execution(tmp_path):
    result = inspect_policy_context(
        _memory(tmp_path),
        policy_name="example-vla-policy",
        object_id="sample-object",
        parameter="surface_profile",
    )
    assert result.memory_status == "CURRENT"
    assert result.memory_version == 1
    assert result.evidence_count == 2
    assert result.decision == "HUMAN_REVIEW_REQUIRED"
    assert result.policy_execution_allowed is False
    assert result.safe_force_bounds is None
    assert result.actuation_authorized is False
    assert result.simulation_only is True
    assert result.offline_analysis_only is True


def test_stale_record_remains_blocked(tmp_path):
    result = inspect_policy_context(
        _memory(tmp_path, MemoryStatus.STALE),
        policy_name="example-il-policy",
        object_id="sample-object",
        parameter="surface_profile",
    )
    assert result.memory_status == "STALE"
    assert result.policy_execution_allowed is False
    assert result.safe_force_bounds is None


def test_absent_memory_record_fails_closed(tmp_path):
    result = inspect_policy_context(
        PhysicalMemoryStore(tmp_path / "empty.json"),
        policy_name="example-vla-policy",
        object_id="unknown-object",
        parameter="surface_profile",
    )
    assert result.memory_status == "NO_RECORD"
    assert result.memory_version is None
    assert result.evidence_count == 0
    assert result.policy_execution_allowed is False
    assert result.safe_force_bounds is None


def test_empty_policy_metadata_is_rejected(tmp_path):
    try:
        inspect_policy_context(
            _memory(tmp_path), policy_name=" ", object_id="sample-object",
            parameter="surface_profile",
        )
    except ValueError as exc:
        assert "policy_name" in str(exc)
    else:
        raise AssertionError("empty policy_name must fail validation")
