# Fure Robotics


[![CI](https://github.com/bio-ctrl/fure-robotics/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/bio-ctrl/fure-robotics/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B%20%7C%20CI%203.11-blue)
![License](https://img.shields.io/badge/License-not%20selected-lightgrey)
![Actuation](https://img.shields.io/badge/Actuation-NOT%20AUTHORIZED-locked)


**The Physical Memory Layer for Embodied AI — a research thesis, not a validated product claim.**

Fure Robotics is researching a hardware-agnostic **physical memory layer** for embodied systems: persistent, evidence-linked records of object and contact properties—such as payload, friction-related behaviour, and interaction resistance—with explicit uncertainty, provenance, and version history.

## The generational thesis

Vision-language-action (VLA) models and conventional robot controllers operate with incomplete information about hidden physical properties. A camera may show two objects with nearly identical appearance while one is a 0.05 kg hollow shell and the other a 15.0 kg loaded block. Appearance alone does not establish mass, friction, compliance, or how those properties may change during interaction. When a system's physical assumptions are wrong or stale, a downstream policy may apply excessive force to a fragile object or fail to maintain a grasp after payload or surface conditions change.

Fure's research thesis is that embodied AI needs a **persistent physical-truth layer** alongside perception, planning, and control: not another general-purpose policy, but a versioned record of what has actually been observed, under which conditions, with what uncertainty, and whether later evidence still supports reuse.

The long-term architecture target is a hardware-agnostic middleware layer between foundation/planning models and robot-specific controllers. It would make physical-memory records available across embodiments such as **Franka Panda, LeRobot SO-101, and UR5e**, using existing force/torque or joint telemetry where available rather than requiring custom tactile skins. The currently implemented SDK is deliberately narrower: it ingests previously recorded, curated CSV/JSON exports and performs offline analysis. It does not connect to robots, select forces, plan actions, or authorize control.

> **Research boundary:** Fure is not currently a robot-safety product or operational middleware. Its lifecycle labels and residual checks are research mechanisms, not certified safety functions. The code does not prove that a physical estimate is true merely because it is marked `CURRENT`.



## Visual showcase preview

![Fure Physical Memory Engine offline Ops Command-Center preview](docs/assets/fure_physical_memory_os_demo_preview.gif)

*Looping, color-graded post-process of the recorded Seed 401 MuJoCo/robosuite replay. The residual sparkline is a schematic animation, not measured telemetry. The accompanying CI artifact contains the widescreen and vertical H.264 exports plus the JSON safety manifest.*

## System architecture

The diagram describes the **long-term integration target**, not a currently deployed robot-control interface:

```mermaid
flowchart LR
    A[Foundation Model / VLA Planner] --> B[Fure Physical Memory Engine]
    subgraph F[Evidence-linked physical memory]
      B --> C[Versioned Store]
      B --> D[Residual Monitor]
      C --> E[Fail-Closed Evidence Gate]
      D --> E
    end
    E --> G[Robot-specific Controller]
    G -. future integration only .-> H[Physical Robot]
```

**Current implementation boundary:** the shipped research path ingests previously recorded CSV/JSON, evaluates evidence and version transitions, and emits offline reports. The arrows to planner/controller are architectural intent only. No live robot, ROS, SDK, motion-command, or actuation interface is provided. All current offline analysis artifacts set `offline_analysis_only=True` and `actuation_authorized=False`; recorded simulation media also sets `simulation_only=True`.

## Interactive showcase CLI

Install the package in editable mode from the repository root:

```bash
python -m pip install -e .
```

Display the committed PME v0.4 benchmark report (read-only; **does not rerun MuJoCo**):

```bash
fure-demo --benchmark
```

Run the synthetic Panda → SO-101 → UR5e CSV fixture suite, including the high-noise fail-closed acceptance case:

```bash
fure-demo --cross-arm
```

Analyze a previously recorded local telemetry file:

```bash
fure-demo --analyze-csv path/to/recorded_telemetry.csv
```

The benchmark report is the archived deterministic one-dimensional MuJoCo result: at the higher-noise setting, PME v0.4 used 4 probe episodes versus 12 for cold-start and reported 1.587% versus 5.284% mean absolute relative error. The CLI reads the committed JSON report; it does not execute the original simulation. The cross-arm CLI reads deterministic synthetic CSV fixtures only. Neither command accesses a robot or authorizes control.

## Fure Physical Memory Engine

The **Fure Physical Memory Engine (PME)** is a research architecture for:
- representing physical-property estimates with units, uncertainty, conditions, and evidence identifiers;
- maintaining versioned records (for example, `v1` and `v2`) rather than silently overwriting prior estimates;
- comparing later observations with stored estimates using transparent residual baselines;
- transitioning records through explicit states such as `PROVISIONAL`, `CURRENT`, `STALE`, and `INSUFFICIENT_EVIDENCE`; and
- failing closed to `INSUFFICIENT_EVIDENCE` / `HUMAN_REVIEW_REQUIRED` when the available offline evidence does not meet configured quality bounds.

The current repository implements research primitives, deterministic simulation experiments, synthetic cross-embodiment fixtures, and offline data tools. The longer-term goal—using physical memory to inform downstream planning or control—remains a hypothesis requiring independent evaluation and a separate safety case. Every offline artifact hard-locks `offline_analysis_only=True` and `actuation_authorized=False`.

## Why existing approaches leave a research gap

This is a high-level positioning map, not a claim that other approaches are ineffective or that Fure is proven superior.

| Approach | Typical strength / constraint | Fure research distinction |
|---|---|---|
| **Custom tactile hardware** (for example, optical or tactile skins) | Can provide rich local contact observations, but may add cost, integration effort, fragility, and per-gripper hardware dependencies. | Fure's offline research path consumes existing recorded force/torque or joint telemetry where available; no custom tactile hardware is required for the current CSV/JSON analysis workflow. It does not claim to reproduce the spatial resolution of tactile skins. |
| **Single-shot impedance and slip controllers** | Can respond to contact or slip within a control episode; a controller need not maintain a reusable cross-session physical-property record. | Fure investigates persistent, evidence-versioned estimates (`v1`, `v2`) and explicit stale-state detection across recorded sessions. Reusing a `CURRENT` record to reduce repeat probing or select minimum-necessary force is a future control-integration hypothesis—not a demonstrated capability of this offline SDK. |
| **End-to-end VLA / vision policies** | Learn broad perception-to-action mappings; visual observations can remain ambiguous about hidden mass, friction, or compliance. | Fure focuses on explicit physical-property evidence and residual-based invalidation. When evidence quality is inadequate, the offline pipeline records `INSUFFICIENT_EVIDENCE` / `HUMAN_REVIEW_REQUIRED`. It is complementary to VLA policies, not a proven replacement, and no VLA integration is claimed. |
| **General robotic-memory benchmarks** (for example, [RoboMemArena](https://arxiv.org/abs/2605.10921)) | Evaluate broader task and episodic memory across diverse tasks and settings. | Fure narrows the research question to versioned physical-property provenance, uncertainty, residual response, and fail-closed evidence-quality handling. These are complementary evaluation scopes, not an apples-to-apples benchmark win. |

A rigorous novelty or performance claim requires a documented literature review and matched comparisons. One-shot system-identification methods can also be extended with persistence and uncertainty; custom tactile sensing and VLA approaches may complement a physical-memory layer.

## Verified research evidence at a glance

| Evidence item | Recorded result | Boundary |
|---|---|---|
| **Full-repository CI** | **95 tests passed** in [run 50379525930](https://github.com/bio-ctrl/fure-robotics/actions/runs/50379525930); `compileall` and `ruff check` passed. | Software verification receipt for the showcased offline CLI and renderer; not hardware validation. |
| **Repeated-session MuJoCo benchmark** | At the higher injected-noise setting, PME v0.4 used **4 probe episodes vs. 12** for cold-start across four-session sequences (66.7% fewer); mean absolute relative error was **1.587% vs. 5.284%**, with **119/120 vs. 66/120** observations within 5%. | Deterministic simulated one-dimensional mass-identification benchmark; not physical robot measurements. Results vary by noise setting, and the lower-noise trade-off is documented in the v0.4 report. |
| **Seed 401 Panda Lift split-screen** | Baseline simulated post-perturbation slip **3.1345 mm** vs. Fure pipeline **0.6707 mm**; both simulated lift trials completed. | One illustrative MuJoCo/robosuite calibration seed only. Aggregate calibration gate did not pass; held-out seeds were reserved. Not a confirmatory result or physical-hardware evidence. |
| **Cross-embodiment offline transfer SDK** | Synthetic Panda → SO-101 → UR5e fixtures: `v1 CURRENT` reuse with zero false-stale alarms; scripted shift marks `v1 STALE` and appends `v2 CURRENT`; high-noise fixture fails closed. | Deterministic synthetic CSV fixtures only—not recorded robot data or demonstrated physical cross-arm transfer. |

The repeated-session benchmark's high-noise result is not a universal performance guarantee. The underlying report also records a lower-noise trade-off and a small-sample false-stale event at the higher noise setting. Read [the PME v0.4 report](docs/PME_V0_4_ADAPTIVE_PROBE_AND_RECOVERY.md), [raw results](experiments/PME_V0_4_RESULTS.json), and [STATUS.md](STATUS.md) before reusing any number in external materials.

**No physical-hardware validation, OEM customer, commercial deployment, certified safety performance, sim-to-real transfer, or 50 ms end-to-end latency is claimed.** All offline tools enforce `offline_analysis_only=True` and `actuation_authorized=False`.


## Research and diligence materials

- [OEM and university-lab integration guide](docs/OEM_INTEGRATION_GUIDE.md) — recorded-data schema, units, provenance, and offline acceptance boundaries.
- [Investor evidence bundle](experiments/INVESTOR_EVIDENCE_BUNDLE.json) — machine-readable synthetic-fixture checks, evidence provenance, and safety disclosures.
- [PME v0.4 report](docs/PME_V0_4_ADAPTIVE_PROBE_AND_RECOVERY.md) and [raw benchmark results](experiments/PME_V0_4_RESULTS.json).

## Offline CSV Telemetry Analyzer

The analyzer reads **previously recorded local CSV files only**. It has no robot connection, network socket, ROS, robot SDK, command, or actuation interface. It reports descriptive statistics and review flags; it is not a live monitor or a safety system.

### Quickstart

Install the development dependencies from the repository root:

```bash
python -m pip install -e ".[dev]"
```

Run the deterministic demonstration. It generates a temporary synthetic CSV, analyzes it, prints a terminal summary, and removes the temporary file:

```bash
python experiments/offline_telemetry_analyzer.py --synthetic-csv
```

Analyze an existing recorded log:

```bash
python experiments/offline_telemetry_analyzer.py --csv path/to/recorded_telemetry.csv
```

The CSV must contain these columns:

```text
timestamp_s,fx,fy,fz,ee_x,ee_y,ee_z,object_id,contact_active
```

The analyzer reports contact/non-contact wrench-norm ratios, end-effector position drift statistics, evidence lifecycle transitions, residual magnitude, memory versions, and flags such as `INSUFFICIENT_EVIDENCE` and `HUMAN_REVIEW_REQUIRED`. The lifecycle demonstration uses three chronological evidence windows and a transparent sigma-threshold residual check; it is descriptive and not calibrated for operational decisions.

The output hard-locks:

```text
offline_analysis_only=True
actuation_authorized=False
```

Insufficient samples are not silently treated as valid evidence. Review flags are informational prompts for a human to inspect the source data; they do not direct or authorize physical actions.

## Cross-embodiment offline data SDK

The offline ingest adapter normalizes previously recorded, curated CSV/JSON exports for Franka Panda, UR5e, and LeRobot SO-101 into a canonical `OfflineTelemetryFrame`. The profiles are Fure-defined export contracts, not native vendor SDK bindings. Unknown fields and command/actuation payloads are rejected.

Read the [OEM and university lab integration guide](docs/OEM_INTEGRATION_GUIDE.md) for schemas, units, provenance requirements, and lifecycle semantics.

Run the deterministic synthetic-fixture transfer benchmark:

```bash
python experiments/cross_arm_offline_transfer.py
python experiments/cross_arm_offline_transfer.py --high-noise
python experiments/generate_investor_evidence_bundle.py
```

The cross-arm examples are synthetic, offline-only acceptance fixtures—not physical recordings or evidence of real cross-robot transfer. The generated bundle explicitly reports `offline_analysis_only=True`, `actuation_authorized=False`, and `physical_hardware_validation=False`.

## Start here

1. Read [STATUS.md](STATUS.md) — authoritative project state, roadmap, dates, and append-only execution ledger.
2. Read [Company thesis](docs/COMPANY_THESIS.md).
3. Read [Technical architecture](docs/TECHNICAL_ARCHITECTURE.md).
4. Read [Open-source acceleration plan](docs/OPEN_SOURCE_ACCELERATION_PLAN.md) for the selected research stack and license gates.
5. Read [Physical Memory Engine specification](docs/PHYSICAL_MEMORY_ENGINE.md).
6. Read [Research hypotheses](docs/RESEARCH_HYPOTHESES.md).
7. Read the [PME v0.4 adaptive-probe and recovery report](docs/PME_V0_4_ADAPTIVE_PROBE_AND_RECOVERY.md) and [machine-readable results](experiments/PME_V0_4_RESULTS.json).
8. Open [the first Google Colab notebook](notebooks/metis_first_demo.ipynb) (legacy filename retained for historical continuity).

## Repository map

- `STATUS.md` — living master status and append-only dated ledger.
- `docs/` — company thesis, architecture, hypotheses, protocol, and business-model research.
- `fure/` — Python package for physical inference and versioned physical-memory research primitives.
- `simulation/` — MuJoCo model and scenario definitions.
- `experiments/` — simulation benchmarks, experiment records, and offline CSV analysis utilities.
- `notebooks/` — Google Colab research entry point.
- `tests/` — automated tests, including memory persistence and offline analyzer validation.
- `.github/workflows/` — automated test and simulation benchmark workflows.

## Development and verification

Python 3.10+ is recommended.

```bash
python -m compileall -q fure experiments tests
ruff check fure experiments tests
pytest
```

See [docs/EXPERIMENT_PROTOCOL.md](docs/EXPERIMENT_PROTOCOL.md) before interpreting benchmark results.

## Evidence policy

No result is considered achieved unless the corresponding experiment has actually run and its configuration, output, and limitations are recorded. Preserve negative results and distinguish implementation, execution, measurement, and independent verification. See [STATUS.md](STATUS.md) for the permanent project rules.

## Intended business model

Fure Robotics is exploring software licensing to robotics manufacturers, potentially through enterprise licensing and recurring per-unit royalties. This is a business hypothesis to validate with customer research, technical differentiation, and unit economics—not an established commercial arrangement.
