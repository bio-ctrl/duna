# METIS

**Physical intelligence before action.**

METIS is developing a hardware-agnostic software kernel intended to help robots infer hidden physical properties, predict action consequences, and adapt their behaviour using visual observations and controlled physical interaction.

> **Research-stage project.** This repository contains an initial specification and prototype scaffold. It does not yet demonstrate a validated physics-inference kernel, 50 ms inference, cross-robot generalization, or commercial readiness.

## Start here

1. Read [STATUS.md](STATUS.md) — authoritative project state, roadmap, dates, and execution ledger.
2. Read [Company thesis](docs/COMPANY_THESIS.md).
3. Read [Technical architecture](docs/TECHNICAL_ARCHITECTURE.md).
4. Read [Open-source acceleration plan](docs/OPEN_SOURCE_ACCELERATION_PLAN.md) for the selected robotics stack and license gates.
5. Read [Physical Memory Engine specification](docs/PHYSICAL_MEMORY_ENGINE.md).
6. Read [Research hypotheses](docs/RESEARCH_HYPOTHESES.md).
7. Open [the first Google Colab notebook](notebooks/metis_first_demo.ipynb).

## First experiment

The first experiment uses MuJoCo to create two visually similar cubes with different masses (0.05 kg and 15.0 kg). A documented baseline and a METIS experimental pipeline will be compared using explicit ground truth, estimation error, action outcomes, and latency measurements.

The first notebook is designed to establish a reproducible simulation and baseline. It is not a finished demonstration of the full METIS concept.

## Repository map

- `STATUS.md` — living master status and append-only dated ledger.
- `docs/` — company thesis, architecture, competitive review plan, hypotheses, protocol, and business model.
- `metis/` — Python package for physical inference, versioned physical memory, residual change monitoring, benchmark runners, and optional robotics adapters.
- `simulation/` — MuJoCo model and scenario definitions.
- `experiments/` — experiment protocol and result-record template.
- `notebooks/` — Google Colab entry point.
- `tests/` — automated tests, including persistence, benchmark, and robosuite adapter tests.
- `.github/workflows/` — basic test workflow.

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

METIS intends to license software to robotics manufacturers, potentially using enterprise licensing and recurring per-unit royalties. This is a business hypothesis to validate with customers, technical differentiation, and unit economics—not an established commercial arrangement.
