import json

import pytest

from metis.memory import MemoryStatus, PhysicalMemoryStore, ResidualChangeMonitor


def test_memory_round_trip_preserves_versions_and_provenance(tmp_path):
    path = tmp_path / "memory.json"
    store = PhysicalMemoryStore(path)
    first = store.add_estimate(
        object_id="cube-01",
        parameter="mass",
        value=0.5,
        unit="kg",
        standard_deviation=0.02,
        conditions={"surface": "table", "temperature_c": 22},
        evidence_episode_ids=["episode-001"],
        status=MemoryStatus.CURRENT,
        created_at_utc="2026-12-16T12:00:00+00:00",
    )
    store.set_latest_status("cube-01", "mass", MemoryStatus.STALE)
    second = store.add_estimate(
        object_id="cube-01",
        parameter="mass",
        value=0.52,
        unit="kg",
        standard_deviation=0.01,
        conditions={"surface": "table", "temperature_c": 22},
        evidence_episode_ids=["episode-002"],
        status=MemoryStatus.CURRENT,
        created_at_utc="2026-12-16T12:01:00+00:00",
    )
    store.save()

    loaded = PhysicalMemoryStore.load(path)
    assert loaded.latest("cube-01", "mass") == second
    assert [record.version for record in loaded.history("cube-01", "mass")] == [1, 2]
    assert loaded.history("cube-01", "mass")[0].evidence_episode_ids == ("episode-001",)
    assert loaded.history("cube-01", "mass")[0].status == MemoryStatus.STALE
    assert loaded.history("cube-01", "mass")[1].status == MemoryStatus.CURRENT
    assert json.loads(path.read_text())["schema_version"] == 1
    assert first.version == 1


def test_missing_memory_file_loads_empty_store(tmp_path):
    store = PhysicalMemoryStore.load(tmp_path / "missing.json")
    assert store.latest("unknown", "mass") is None


def test_memory_rejects_estimate_without_evidence(tmp_path):
    store = PhysicalMemoryStore(tmp_path / "memory.json")
    with pytest.raises(ValueError, match="evidence"):
        store.add_estimate(
            object_id="cube-01",
            parameter="mass",
            value=0.5,
            unit="kg",
            standard_deviation=0.02,
            conditions={},
            evidence_episode_ids=[],
        )


def test_change_monitor_flags_large_normalized_residual():
    monitor = ResidualChangeMonitor(threshold_sigma=3.0)
    result = monitor.assess(
        predicted_value=0.3,
        observed_value=0.6,
        predicted_std=0.05,
        observation_std=0.02,
    )
    assert result.stale
    assert result.normalized_residual > 3.0


def test_change_monitor_does_not_flag_small_residual():
    monitor = ResidualChangeMonitor(threshold_sigma=3.0)
    result = monitor.assess(
        predicted_value=0.3,
        observed_value=0.31,
        predicted_std=0.05,
        observation_std=0.02,
    )
    assert not result.stale
