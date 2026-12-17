# Fure Robotics

**The drop-in gentle reflex for physical robots.**

Fure Robotics is developing a hardware-agnostic physical-memory and tactile-safety layer designed to help robots reason about contact, physical properties, and safe manipulation. By tracking real-time contact forces, detecting hidden changes in weight or friction, and running split-second micro-probes before committing force, Fure helps robots handle fragile or unpredictable objects without dropping or crushing them—and fails closed (`actuation_authorized=False`) whenever sensor evidence is uncertain.

> **Research-stage project.** Fure Robotics now contains a tested versioned physical-memory prototype, repeated-session MuJoCo benchmarks, and an optional robosuite Panda Lift simulation adapter. It has not demonstrated physical hardware performance, camera/tactile inference, sim-to-real transfer, 50 ms end-to-end latency, cross-platform physical transfer, customer adoption, or commercial readiness.

## Fure Physical Memory Engine

Fure Robotics develops the **Fure Physical Memory Engine (PME)**: a simulation-first, evidence-provenanced software layer for versioned physical-property estimates, uncertainty tracking, changed-condition detection, and cautious reuse of physical memory.

## Start here

1. Read [STATUS.md](STATUS.md) — authoritative project state, roadmap, dates, and execution ledger.
2. Read [Company thesis](docs/COMPANY_THESIS.md).
3. Read [Technical architecture](docs/TECHNICAL_ARCHITECTURE.md).
4. Read [Open-source acceleration plan](docs/OPEN_SOURCE_ACCELERATION_PLAN.md) for the selected robotics stack and license gates.
5. Read [Physical Memory Engine specification](docs/PHYSICAL_MEMORY_ENGINE.md).
6. Read [Research hypotheses](docs/RESEARCH_HYPOTHESES.md).
7. Read the [PME v0.4 adaptive-probe and recovery report](docs/PME_V0_4_ADAPTIVE_PROBE_AND_RECOVERY.md) and [machine-readable results](experiments/PME_V0_4_RESULTS.json).
8. Open [the first Google Colab notebook](notebooks/metis_first_demo.ipynb) (legacy filename retained for historical continuity).

## First experiment

The first experiment uses MuJoCo to create two visually similar cubes with different masses (0.05 kg and 15.0 kg). A documented baseline and a Fure Robotics experimental pipeline will be compared using explicit ground truth, estimation error, action outcomes, and latency measurements.

The first notebook is designed to establish a reproducible simulation and baseline. It is not a finished demonstration of the full Fure Robotics concept.

## Repository map

- `STATUS.md` — living master status and append-only dated ledger.
- `docs/` — company thesis, architecture, competitive review plan, hypotheses, protocol, and business model.
- `fure/` — Python package for physical inference, versioned physical memory, adaptive probe design, simulation recovery planning, contact/friction surrogates, benchmark runners, and optional robotics adapters.
- `simulation/` — MuJoCo model and scenario definitions.
- `experiments/` — repeatable benchmark runners, versioned result files, two-embodiment robosuite smoke test, and experiment protocols.
- `notebooks/` — Google Colab entry point.
- `tests/` — automated tests, including persistence, benchmark, and robosuite adapter tests.
- `.github/workflows/` — tests, repeated-session benchmarks at two noise levels, artifact upload, and a robosuite Panda Lift simulation smoke job.

## Development

Python 3.10+ is recommended.

```bash
python -m pip install -e ".[dev]"
pytest
```

See [docs/EXPERIMENT_PROTOCOL.md](docs/EXPERIMENT_PROTOCOL.md) before interpreting experiment results.

## Evidence policy

No result is considered achieved unless the corresponding experiment has actually run and its configuration, output, and limitations are recorded. See [STATUS.md](STATUS.md) for permanent project rules.

## Intended business model

Fure Robotics intends to license software to robotics manufacturers, potentially using enterprise licensing and recurring per-unit royalties. This is a business hypothesis to validate with customers, technical differentiation, and unit economics—not an established commercial arrangement.
