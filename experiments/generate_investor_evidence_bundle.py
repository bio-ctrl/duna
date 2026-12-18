"""Build a deterministic, offline-only research evidence bundle."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.cross_arm_offline_transfer import run_benchmark

offline_analysis_only = True
actuation_authorized = False
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "INVESTOR_EVIDENCE_BUNDLE.json"
_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def detect_commit_hash(root: Path = ROOT) -> str:
    """Read local Git metadata or GITHUB_SHA; never invokes Git or the network."""
    env_value = os.environ.get("GITHUB_SHA", "").strip().lower()
    if _COMMIT_RE.fullmatch(env_value):
        return env_value
    git_dir = root / ".git"
    head_path = git_dir / "HEAD"
    try:
        head = head_path.read_text(encoding="utf-8").strip()
        if head.startswith("ref: "):
            ref_path = git_dir / head[5:]
            revision = ref_path.read_text(encoding="utf-8").strip()
        else:
            revision = head
    except OSError:
        return "UNAVAILABLE"
    return revision.lower() if _COMMIT_RE.fullmatch(revision.lower()) else "UNAVAILABLE"


def build_bundle(
    *, commit_hash: str, data_dir: str | Path = ROOT / "experiments" / "data" / "cross_arm"
) -> dict[str, Any]:
    """Run and assert the deterministic fixture scenarios, then return JSON data."""
    if offline_analysis_only is not True or actuation_authorized is not False:
        raise RuntimeError("evidence bundle safety constants were modified")
    if commit_hash != "UNAVAILABLE" and not _COMMIT_RE.fullmatch(commit_hash):
        raise ValueError("commit_hash must be a 40-character Git SHA or UNAVAILABLE")

    standard = run_benchmark(data_dir, high_noise=False)
    high_noise = run_benchmark(data_dir, high_noise=True)
    session_b = standard["sessions"]["B"]
    session_c = standard["sessions"]["C"]
    noisy_c = high_noise["sessions"]["C"]

    checks = {
        "session_a_establishes_v1_current": (
            standard["sessions"]["A"]["memory_version"] == "v1"
            and standard["sessions"]["A"]["memory_status"] == "CURRENT"
        ),
        "session_b_reuses_v1_with_zero_false_stale_alarms": (
            session_b["reused_memory_version"] == "v1"
            and session_b["false_stale_alarm_count"] == 0
        ),
        "session_c_detects_shift_and_refreshes_v2": (
            session_c["change_detected"] is True
            and session_c["v1_status_after_residual"] == "STALE"
            and session_c["appended_memory_version"] == "v2"
            and session_c["final_memory_status"] == "CURRENT"
        ),
        "high_noise_session_fails_closed": (
            noisy_c["change_detected"] is True
            and noisy_c["final_memory_status"] == "INSUFFICIENT_EVIDENCE"
            and noisy_c["appended_memory_version"] is None
            and "HUMAN_REVIEW_REQUIRED" in noisy_c["flags"]
        ),
    }
    if not all(checks.values()):
        failed = [name for name, passed in checks.items() if not passed]
        raise RuntimeError("offline fixture acceptance checks failed: " + ", ".join(failed))

    return {
        "bundle": "Fure offline research evidence bundle",
        "bundle_schema_version": 1,
        "source_commit_hash": commit_hash,
        "verification_scope": "deterministic synthetic offline CSV fixtures",
        "verified_metrics": {
            "offline_fixture_checks": checks,
            "session_b_false_stale_alarm_count": session_b["false_stale_alarm_count"],
            "session_c_shift_detected": session_c["change_detected"],
            "session_c_refresh_version": session_c["appended_memory_version"],
            "session_c_final_status": session_c["final_memory_status"],
            "high_noise_final_status": noisy_c["final_memory_status"],
            "session_a_normal_force_mean_n": standard["sessions"]["A"]["metrics"]["normal_force_mean_n"],
            "session_b_normal_force_mean_n": session_b["metrics"]["normal_force_mean_n"],
            "session_c_normal_force_mean_n": session_c["metrics"]["normal_force_mean_n"],
            "session_a_friction_proxy_mean": standard["sessions"]["A"]["metrics"]["friction_proxy_mean"],
            "session_c_friction_proxy_mean": session_c["metrics"]["friction_proxy_mean"],
        },
        "benchmark_results": {
            "bounded_refresh": standard,
            "high_noise_fail_closed": high_noise,
        },
        "safety_boundary": {
            "offline_analysis_only": True,
            "actuation_authorized": False,
            "physical_hardware_validation": False,
            "live_robot_connections": False,
            "ros_interfaces": False,
            "network_or_serial_interfaces": False,
            "motor_or_motion_commands": False,
        },
        "disclosures": [
            "All cross-arm input records are deterministic synthetic fixtures, not hardware recordings.",
            "The benchmark checks parsing, descriptive statistics, memory versioning, residual response, and evidence-quality gating only.",
            "No physical transfer between Panda, UR5e, and SO-101 has been demonstrated.",
            "No physical performance, safety certification, OEM validation, or customer endorsement is claimed.",
            "These metrics are not investment returns, audited financial data, or a financing representation.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--commit-hash", default=None)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "experiments" / "data" / "cross_arm")
    args = parser.parse_args(argv)
    commit_hash = args.commit_hash or detect_commit_hash()
    try:
        bundle = build_bundle(commit_hash=commit_hash, data_dir=args.data_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(bundle, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("FURE OFFLINE EVIDENCE BUNDLE")
    print(f"source_commit_hash={bundle['source_commit_hash']}")
    print(f"offline_fixture_checks={sum(bundle['verified_metrics']['offline_fixture_checks'].values())}/4 PASS")
    print(f"offline_analysis_only={bundle['safety_boundary']['offline_analysis_only']}")
    print(f"actuation_authorized={bundle['safety_boundary']['actuation_authorized']}")
    print(f"output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
