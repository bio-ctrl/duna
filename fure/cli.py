"""Read-only Fure showcase commands.

The benchmark command displays a committed report; it does not launch MuJoCo.
Cross-arm mode analyzes deterministic local CSV fixtures only. CSV mode reads
a previously recorded local file. No command connects to or controls a robot.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

simulation_only = True
offline_analysis_only = True
actuation_authorized = False


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _print_safety_boundary() -> None:
    print(
        "simulation_only=True  offline_analysis_only=True  "
        "actuation_authorized=False"
    )


def _benchmark_report() -> int:
    report_path = _repo_root() / "experiments" / "PME_V0_4_RESULTS.json"
    try:
        report: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
        low = report["noise_levels"]["1e-5_m"]["baselines"]
        high = report["noise_levels"]["5e-5_m"]["baselines"]
        cold_low, pme_low = low["cold_start"], low["metis_memory"]
        cold_high, pme_high = high["cold_start"], high["metis_memory"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: unable to read archived PME v0.4 report: {exc}", file=sys.stderr)
        return 2

    print("FURE PME v0.4 — ARCHIVED REPEATED-SESSION SIMULATION REPORT")
    print("This command reads committed results; it does not launch MuJoCo.")
    header = (
        "NOISE", "METHOD", "PROBE EPISODES / 4 SESSIONS",
        "MEAN ABS. REL. ERROR",
    )
    rows = (
        ("LOW", "Cold start", cold_low["mean_probe_episodes_per_four_sessions"],
         cold_low["mean_absolute_relative_error_percent"]),
        ("LOW", "PME v0.4", pme_low["mean_probe_episodes_per_four_sessions"],
         pme_low["mean_absolute_relative_error_percent"]),
        ("HIGH", "Cold start", cold_high["mean_probe_episodes_per_four_sessions"],
         cold_high["mean_absolute_relative_error_percent"]),
        ("HIGH", "PME v0.4", pme_high["mean_probe_episodes_per_four_sessions"],
         pme_high["mean_absolute_relative_error_percent"]),
    )
    widths = (8, 15, 29, 24)
    line = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    def format_row(values: tuple[str, ...]) -> str:
        return "| " + " | ".join(
            values[index].ljust(widths[index]) for index in range(len(widths))
        ) + " |"

    print(line)
    print(format_row(header))
    print(line)
    for noise, method, probes, error in rows:
        print(format_row((
            noise,
            method,
            f"{probes:.0f}",
            f"{error:.3f}%",
        )))
    print(line)
    print(
        "High-noise comparison: 4 vs 12 episodes (-66.7%); "
        "1.587% vs 5.284% error."
    )
    print(
        "Scope: deterministic 1D free-body MuJoCo mass-identification benchmark; "
        "not physical robot measurements."
    )
    _print_safety_boundary()
    return 0


def _cross_arm() -> int:
    try:
        from experiments.cross_arm_offline_transfer import (
            render_summary,
            run_benchmark,
        )

        normal = run_benchmark(high_noise=False)
        noisy = run_benchmark(high_noise=True)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: offline cross-embodiment fixture analysis failed: {exc}", file=sys.stderr)
        return 2

    print("FURE CROSS-EMBODIMENT — SYNTHETIC OFFLINE CSV FIXTURES")
    print(render_summary(normal))
    print()
    print("HIGH-NOISE FAIL-CLOSED ACCEPTANCE CASE")
    print(render_summary(noisy))
    print(
        "Panda → SO-101 → UR5e is a synthetic schema-fixture result, "
        "not physical transfer validation."
    )
    _print_safety_boundary()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fure-demo",
        description=(
            "Explore Fure's recorded benchmark, synthetic offline transfer "
            "fixtures, or local recorded CSV telemetry."
        ),
    )
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument(
        "--benchmark",
        action="store_true",
        help="display the archived PME v0.4 report; does not run MuJoCo",
    )
    actions.add_argument(
        "--cross-arm",
        action="store_true",
        help="analyze synthetic Panda/SO-101/UR5e CSV fixtures, including high-noise gating",
    )
    actions.add_argument(
        "--analyze-csv",
        type=Path,
        metavar="PATH",
        help="analyze a previously recorded local telemetry CSV",
    )
    args = parser.parse_args(argv)

    if simulation_only is not True or offline_analysis_only is not True or actuation_authorized is not False:
        raise RuntimeError("Fure CLI safety constants were modified")

    if args.benchmark:
        return _benchmark_report()
    if args.cross_arm:
        return _cross_arm()
    if args.analyze_csv is not None:
        try:
            from experiments.offline_telemetry_analyzer import main as analyze_main
        except ImportError as exc:
            print(f"error: offline CSV analyzer is unavailable: {exc}", file=sys.stderr)
            return 2
        return analyze_main(["--csv", str(args.analyze_csv)])

    parser.error("one showcase action is required")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
