from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.cross_arm_offline_transfer import render_summary, run_benchmark

DATA = ROOT / "experiments" / "data" / "cross_arm"


def test_cross_arm_transfer_reuses_v1_then_refreshes_v2():
    result = run_benchmark(DATA)
    assert result["offline_analysis_only"] is True
    assert result["actuation_authorized"] is False
    assert result["physical_hardware_validation"] is False

    session_a = result["sessions"]["A"]
    session_b = result["sessions"]["B"]
    session_c = result["sessions"]["C"]
    assert session_a["embodiment"] == "franka_panda"
    assert session_a["memory_version"] == "v1"
    assert session_a["memory_status"] == "CURRENT"
    assert session_b["embodiment"] == "lerobot_so101"
    assert session_b["reused_memory_version"] == "v1"
    assert session_b["false_stale_alarm_count"] == 0
    assert session_b["memory_status"] == "CURRENT"
    assert session_c["embodiment"] == "ur5e"
    assert session_c["change_detected"] is True
    assert session_c["v1_status_after_residual"] == "STALE"
    assert session_c["bounded_evidence_accepted"] is True
    assert session_c["appended_memory_version"] == "v2"
    assert session_c["final_memory_status"] == "CURRENT"
    assert all(
        len(history) == 2
        and history[0]["version"] == 1
        and history[0]["status"] == "STALE"
        and history[1]["version"] == 2
        and history[1]["status"] == "CURRENT"
        for history in result["memory_history"].values()
    )


def test_high_noise_shift_fails_closed_without_v2():
    result = run_benchmark(DATA, high_noise=True)
    session_c = result["sessions"]["C"]
    assert session_c["change_detected"] is True
    assert session_c["v1_status_after_residual"] == "STALE"
    assert session_c["bounded_evidence_accepted"] is False
    assert session_c["appended_memory_version"] is None
    assert session_c["final_memory_status"] == "INSUFFICIENT_EVIDENCE"
    assert "HUMAN_REVIEW_REQUIRED" in session_c["flags"]
    assert all(
        len(history) == 1
        and history[0]["version"] == 1
        and history[0]["status"] == "INSUFFICIENT_EVIDENCE"
        for history in result["memory_history"].values()
    )


def test_transfer_benchmark_has_no_live_or_actuation_interface():
    import experiments.cross_arm_offline_transfer as module

    assert module.offline_analysis_only is True
    assert module.actuation_authorized is False



def test_terminal_summary_renders_current_and_insufficient_session_c_states():
    normal = render_summary(run_benchmark(DATA))
    noisy = render_summary(run_benchmark(DATA, high_noise=True))
    assert "v2 CURRENT" in normal
    assert "INSUFFICIENT_EVIDENCE" in noisy
    assert "actuation_authorized=False" in normal
