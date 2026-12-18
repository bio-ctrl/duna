# Fure Robotics

**Evidence-aware physical-memory research for robotics, with an offline-first development boundary.**

Fure Robotics is researching a versioned physical-memory layer: software primitives for recording estimates, attaching provenance and uncertainty, monitoring residual changes, and identifying when old evidence should no longer be treated as current. The near-term engineering focus is reproducible simulation research and analysis of previously recorded data.

Fure is a research-stage project, not a validated robot-safety product. The current repository does not establish physical-hardware performance, sim-to-real transfer, commercial readiness, or a general improvement across robot platforms. The offline telemetry analyzer below cannot connect to a robot and cannot authorize or issue actions.

## What Fure is investigating

The Fure Physical Memory Engine explores four linked questions:

1. **Evidence provenance:** Which observation episode supports an estimate, and which version is being referenced?
2. **Uncertainty:** How variable is the estimate, and when is the available evidence too thin?
3. **Change detection:** Do new observations differ enough from prior evidence to mark a stored estimate stale?
4. **Evidence refresh:** What new observations are needed before a record can be considered current again?

The current fure.memory package provides transparent research primitives (PhysicalMemoryStore, MemoryStatus, and ResidualChangeMonitor). They store estimates and assess simple normalized residuals; they do not infer physical properties by themselves. Thresholds and uncertainty assumptions require task-specific calibration.

## Seed 401 split-screen benchmark — simulation only

**MuJoCo / robosuite simulation only.** The Seed 401 split-screen artifact is an illustrative calibration trial from a Panda Lift simulation. It is not a held-out confirmatory result and is not physical-robot evidence.

| Recorded metric | Fixed baseline | Fure experimental pipeline |
|---|---:|---:|
| Post-perturbation simulated slip | 3.1345 mm | 0.6707 mm |
| Simulated lift outcome | Completed | Completed |

These values come from one selected seed. The aggregate calibration gate did not pass, and held-out seeds remained reserved in the recorded experiment. Contact-wrench values are simulator-derived proxies, not calibrated physical sensor readings. Do not generalize this single comparison into an overall-superiority claim.

- [Seed 401 split-screen artifact](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231646751/artifacts/17197282323)
- [PR #6 validation run](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231723323)

## How Fure Differs from Existing Work

This is a scope comparison, not a claim that Fure is more capable or that the research areas are mutually exclusive.

| Area | Primary emphasis in the cited work / common method | Fure's current research question |
|---|---|---|
| **RoboMemArena** | A 26-task benchmark for long-horizon robotic memory, including sequence, counting, occlusion, and transfer tasks; the project also reports paired real-world memory tasks. [Paper](https://arxiv.org/abs/2605.10921) · [Project](https://robomemarena.github.io/) | Can physical-property estimates be stored as versioned, uncertainty-bearing records with explicit evidence provenance and stale/current transitions? This is complementary to a task benchmark, not a replacement. |
| **Vision-language-action (VLA) systems** | VLA research connects visual/language context to action prediction; memory-augmented systems may add planners, retrieval, or persistent context. The design space is broad and evolving. | Can an inspectable physical-evidence layer represent estimates and uncertainty alongside a policy, without assuming a particular VLA architecture? |
| **One-shot system identification** | A conventional identification workflow estimates model parameters from a defined observation or experiment window. Many methods already support repeated estimation and online adaptation; “one-shot” here means a single-window comparison, not all system-identification research. | Can evidence versions and residual-based staleness make cross-session changes easier to audit while retaining estimate provenance? |
| **Fure Physical Memory Engine (research prototype)** | Versioned estimates, evidence episode IDs, uncertainty fields, lifecycle states, and a simple sigma-threshold residual monitor are implemented in fure.memory. | Validate whether these primitives improve auditability and evidence reuse in controlled, reproducible studies. No advantage has yet been established. |

RoboMemArena and VLA memory systems already address substantial parts of the broader robotic-memory problem. Fure's proposed distinction is narrower: explicit versioning and evidence lifecycle for physical-property estimates. Whether that distinction is useful or novel requires rigorous comparative research.

## Offline CSV Telemetry Analyzer

The analyzer reads a completed CSV file from disk or creates an in-memory synthetic CSV for demonstration. It calculates descriptive statistics only:

- Contact-wrench ratio proxy: sqrt(fx² + fy²) / abs(fz) for contact-active rows with nonzero fz.
- End-effector position drift relative to the first recorded position for each object.
- Evidence lifecycle transitions using fure.memory (CURRENT → STALE → CURRENT) when the three evidence windows support that sequence.
- INSUFFICIENT_EVIDENCE and HUMAN_REVIEW_REQUIRED flags when minimum evidence is not met or a stale record lacks a refresh window.

The ratio assumes the CSV z-axis is the normal axis. It is a coordinate-dependent descriptive proxy, not a calibrated friction coefficient or safety metric. Drift is computed from recorded end-effector coordinates and does not establish object motion or task success.

### CSV schema

Required columns:

    timestamp_s, fx, fy, fz, ee_x, ee_y, ee_z, object_id, contact_active

The boolean field accepts true/false, yes/no, or 1/0. Numeric fields must be finite.

### Quickstart

Install development dependencies:

~~~bash
python -m pip install -e ".[dev]"
~~~

Run the deterministic offline demonstration:

~~~bash
python experiments/offline_telemetry_analyzer.py --synthetic-csv
~~~

Analyze a previously recorded CSV file:

~~~bash
python experiments/offline_telemetry_analyzer.py path/to/recorded_telemetry.csv
~~~

The analyzer hard-locks offline_analysis_only=True and actuation_authorized=False. It contains no robot connection, network socket, ROS, live telemetry, or actuation interface. It does not open devices or subscribe to streams.

## Repository map

- STATUS.md — authoritative project state, roadmap, and append-only execution ledger.
- fure/memory/ — versioned evidence records and residual-change assessment primitives.
- experiments/ — simulation research and strictly offline data analysis.
- simulation/ — simulation assets.
- docs/ — company thesis, architecture, hypotheses, and experiment protocols.
- tests/ — automated unit tests.

## Development and evidence policy

Python 3.10+ is recommended.

~~~bash
python -m pip install -e ".[dev]"
python -m compileall -q fure experiments tests
ruff check fure experiments tests
pytest
~~~

A result is not considered achieved unless its configuration, output, environment, and limitations are recorded. Simulation results must remain explicitly labeled as simulation. A passing software test is not evidence of physical safety or hardware performance; see STATUS.md and docs/EXPERIMENT_PROTOCOL.md.

## Company hypothesis

Fure may eventually explore licensing evidence-aware physical-memory software to robotics developers and manufacturers. That remains a business hypothesis requiring independent technical validation, customer discovery, and qualified adult/professional guidance for any legal or financing decisions.
