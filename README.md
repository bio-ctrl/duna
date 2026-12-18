# Fure Robotics

**Evidence-provenanced physical memory for robotics research.**

Fure Robotics is researching a hardware-agnostic **physical-memory layer**: a way to represent physical-property estimates as versioned records with explicit evidence provenance, uncertainty, and change history. The central research question is whether this kind of persistent, reviewable evidence can make physical-state estimates more reusable without blindly trusting stale observations.

Fure is a research project—not a validated robot-safety product, general-purpose robot brain, or autonomous control system. This repository contains simulation research, memory primitives, benchmark code, and offline analysis utilities. The offline CSV analyzer documented below cannot connect to a robot or issue commands.

> **Evidence boundary:** no physical-hardware performance, certified safety, sim-to-real transfer, camera/tactile inference, cross-platform physical transfer, 50 ms end-to-end latency, customer adoption, or commercial readiness is established by this repository.

## Fure Physical Memory Engine

The **Fure Physical Memory Engine (PME)** is a research architecture for:
- storing estimates with units, uncertainty, conditions, and evidence identifiers;
- assigning explicit lifecycle states such as `CURRENT`, `STALE`, and `INSUFFICIENT_EVIDENCE`;
- assessing later observations against prior estimates using a transparent residual baseline; and
- retaining version history so a refreshed estimate does not erase its provenance.

These are software research capabilities and hypotheses. A residual threshold is not a certified safety mechanism, and a `CURRENT` label does not establish that an estimate is physically correct.

## Seed 401 split-screen benchmark — simulation only

The Seed 401 split-screen artifact is an **illustrative MuJoCo/robosuite simulation-only calibration trial**:

| Metric | Baseline | Fure research pipeline |
|---|---:|---:|
| Post-perturbation simulated slip | 3.1345 mm | 0.6707 mm |
| Simulated lift task | Completed | Completed |

The trial recorded a baseline-to-Fure slip difference of approximately 2.46 mm. Fure's recorded memory lifecycle included `CURRENT → STALE → CURRENT`.

**Interpretation limits:** this is one illustrative calibration seed, not a held-out confirmation. The aggregate calibration gate did not pass; held-out seeds remained reserved in the recorded checkpoint. The numbers are simulator-derived, not calibrated physical sensor measurements. They do not establish physical robot performance, a safety guarantee, generalization, or authorization to operate hardware. See [STATUS.md](STATUS.md) for the exact execution record and limitations.

## How Fure Differs from Existing Work

The following is a positioning comparison, not a claim that Fure is universally better or that the listed approaches lack memory.

| Area | Primary emphasis | Fure research distinction | Relationship / limitation |
|---|---|---|---|
| [RoboMemArena](https://arxiv.org/abs/2605.10921) | A robotic-memory benchmark with 26 long-horizon tasks spanning transferring, occlusion, counting, and sequential execution, plus paired real-world memory tasks. | Fure focuses more narrowly on versioned physical-property estimates, uncertainty, evidence provenance, and residual-triggered staleness. | Complementary problem framing: task/episodic memory benchmarks and physical-property memory are not interchangeable. RoboMemArena is an important prior-art and evaluation reference, not a straw-man baseline. |
| Vision-language-action (VLA) policies | Generalist policies that connect visual/language context to robot actions; current research increasingly explores memory-augmented VLA architectures. | Fure's research question is whether a typed, evidence-linked physical-state record can be represented and evaluated as a distinct layer alongside broader task/policy memory. | Not a replacement for a VLA and not a claim that VLAs cannot represent physical state or use memory. Integration and comparative evaluation remain future work. |
| One-shot system identification | Estimate model parameters from a particular observation or identification episode. | Fure emphasizes persistent version history, evidence identifiers, uncertainty, and explicit stale/current transitions across recorded episodes. | A conceptual distinction, not a novelty claim: system-identification methods can also be extended with persistence, uncertainty, and change detection. A rigorous matched comparison is still needed. |

This table is a starting map for prior-art review, not an exhaustive literature survey or freedom-to-operate analysis. The research claims must be tested against relevant papers, code, and matched baselines before asserting novelty.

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
