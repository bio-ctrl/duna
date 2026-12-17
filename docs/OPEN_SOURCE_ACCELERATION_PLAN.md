# METIS Open-Source Acceleration Plan

**Date:** 2026-12-16  
**Status:** Repository selection and integration strategy; no third-party code or datasets imported by this document.

## Executive decision

METIS should not recreate a simulator, robot-model library, manipulation benchmark, dataset format, or robot data pipeline. It should compose established tools and focus original engineering on the physical-memory layer and its evaluation.

The near-term stack is deliberately lightweight:

1. Keep the current MuJoCo + NumPy + Colab workflow for the January v0.
2. Add robosuite as an optional manipulation environment after the current memory benchmark is stable.
3. Use MuJoCo Menagerie models to select candidate robot embodiments, reviewing each model's individual license.
4. Study RoboMemArena as prior art and a possible external benchmark reference; do not copy its code or dataset unless a clear license and dataset terms are verified.
5. Evaluate LeRobot later for data ingestion / robot interfaces, not as a dependency of the core engine.
6. Defer ManiSkill until the benchmark needs parallelized manipulation simulation; its SAPIEN stack is heavier than METIS needs for the immediate v0.

## Repository integration matrix

| Repository | What METIS can reuse or learn from | Proposed role | License / reuse gate | Priority |
|---|---|---|---|---|
| [MuJoCo](https://github.com/google-deepmind/mujoco) | Physics engine already used by METIS | Keep as core simulator | Review Apache-2.0 notices and pinned version | P0 |
| [robosuite](https://github.com/ARISE-Initiative/robosuite) | MuJoCo robot embodiments, manipulation tasks, controllers and benchmark structure | Optional robot-task backend for repeat-session experiments | Repository LICENSE is MIT; preserve notices and check assets/dependencies | P1 |
| [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) | Curated MJCF models for real robot platforms | Candidate arm models for simulation and eventual sim-to-real planning | Each model directory has its own LICENSE; review model and mesh terms individually | P1 |
| [RoboMemArena](https://github.com/OpenHelix-Team/RoboMemArena) | Existing robotic-memory benchmark, 26 manipulation tasks, task definitions and evaluation concepts | Prior-art reference; use to prevent redundant claims and inform benchmark design | No repository-root LICENSE was visible in the inspected tree. Do not copy code, task files, assets or datasets pending explicit licensing verification | P0 research |
| [ManiSkill](https://github.com/mani-skill/ManiSkill) | Parallelized manipulation simulation, diverse embodiments and sim-to-real examples | Later-scale stress testing / benchmark extension | Repository LICENSE is Apache-2.0; inspect bundled assets and dependencies separately | P2 |
| [LeRobot](https://github.com/huggingface/lerobot) | Robot datasets, data tooling, policies and hardware integrations | Later data adapter / partner hardware workflow | Repository LICENSE is Apache-2.0; datasets, pretrained weights and robot-specific assets may have separate terms | P2 |
| [Gymnasium](https://github.com/Farama-Foundation/Gymnasium) | Standard environment API | Consider only if METIS needs a common environment interface across simulators | MIT; preserve notice | P2 |

**Important:** a repository's top-level license does not automatically license every external dataset, pretrained model, robot CAD asset, mesh, or third-party dependency it references. Record licenses per artifact before redistribution or commercial use. This document is an engineering screening, not legal advice.

## What METIS should build itself

These are the differentiating modules to implement and test in METIS, not outsource to another repository:

- Versioned physical estimate schema.
- Evidence / episode provenance and condition metadata.
- Uncertainty representation and calibration checks.
- Deterministic memory retrieval.
- Prediction-residual monitoring.
- Explicit CURRENT / STALE / INSUFFICIENT_EVIDENCE transitions.
- Memory-aware experiment protocol and baseline comparison.
- Robot-agnostic adapter interface for observations, actions, and measured outcomes.

Do not build a new physics simulator or a general-purpose robot foundation model for v0.

## Integration sequence

### Phase A — current January 15 v0

- Preserve current MuJoCo notebook and reproduce existing mass/noise results.
- Implement the memory store and change monitor independently of any robot framework.
- Add deterministic synthetic repeated-session tests.
- Keep robosuite, ManiSkill and LeRobot out of required installation dependencies.
- Record all package versions and random seeds.

### Phase B — robosuite adapter

- Pin a tested robosuite release in an optional `robotics` extra.
- Select one supported arm/task and document the environment configuration.
- Add a METIS adapter that converts environment observations and measured outcomes into METIS episode records.
- Keep the estimator and memory API simulator-independent.
- Add an explicit test that the same METIS memory code works with the existing MuJoCo scenario and the robosuite adapter.

### Phase C — embodiment expansion

- Select a second robot model from Menagerie or a second supported robosuite embodiment.
- Review each model's individual license and physical plausibility.
- Hold out the second embodiment during initial tuning.
- Report transfer results separately from same-platform results.

### Phase D — scale only when needed

- Evaluate ManiSkill if serial MuJoCo/robosuite experiments become the throughput bottleneck.
- Evaluate LeRobot when METIS has a concrete supported robot and data-collection workflow.
- Do not add a large dependency because it is popular; add it only when a named experiment needs it.

## Benchmark upgrade: beyond generic robot memory

RoboMemArena demonstrates that robotic memory benchmarking is already an active area. METIS must not claim that persistent robot memory in general is novel.

The METIS-specific hypothesis to test is narrower:

> Given repeated encounters with an object or environment, does storing versioned, evidence-linked physical parameter estimates with calibrated uncertainty and prediction-residual change monitoring reduce the interaction budget needed to reach a predeclared physical-estimation error, while controlling false-stale and missed-change rates?

Required comparisons:

1. Cold-start physical estimation each session.
2. Blind reuse of the last physical estimate.
3. METIS memory retrieval plus validation and change monitoring.
4. Oracle simulator-ground-truth diagnostic, clearly excluded from deployable baselines.

Primary metrics:

- Interactions to a fixed estimation-error threshold.
- Cumulative prediction error after a hidden physical-property change.
- False-stale rate and missed-change rate.
- Uncertainty calibration.
- Retrieval and update latency.
- Held-out object, material, parameter and embodiment performance.

RoboMemArena may inform task design and prior-art analysis, but its benchmark objective is not automatically equivalent to physical-property estimation. METIS must not claim a direct head-to-head result unless tasks, observations, baselines and metrics are genuinely comparable.

## Immediate engineering tickets

| ID | Task | Exit evidence |
|---|---|---|
| OSS-001 | Add this repository and license review to the research record | Source links, date checked, reuse restrictions |
| OSS-002 | Define simulator-neutral episode / observation adapter protocol | Typed interface and unit tests |
| OSS-003 | Build PME memory and change monitor before simulator expansion | Persistence and state-transition tests |
| OSS-004 | Add optional robosuite integration | One reproducible task adapter; optional dependency only |
| OSS-005 | Select two candidate robot embodiments | Model files, individual licenses, configuration and rationale |
| OSS-006 | Evaluate RoboMemArena paper and benchmark task taxonomy | Prior-art comparison; no unsupported novelty claim |

## Stop conditions

- If the closest prior art already implements the proposed physical-memory capability, narrow or change the hypothesis.
- If a repository or dataset has unclear licensing, do not copy or redistribute it.
- If simulator integration delays the core PME benchmark, defer it.
- If METIS does not beat cold-start and blind-memory baselines at matched accuracy, do not claim a memory advantage.

## Sources inspected

- RoboMemArena repository and README: https://github.com/OpenHelix-Team/RoboMemArena
- robosuite repository and MIT license: https://github.com/ARISE-Initiative/robosuite
- ManiSkill repository and Apache-2.0 license: https://github.com/mani-skill/ManiSkill
- MuJoCo Menagerie model collection and per-model license guidance: https://github.com/google-deepmind/mujoco_menagerie
- LeRobot repository and Apache-2.0 license: https://github.com/huggingface/lerobot
- Gymnasium: https://github.com/Farama-Foundation/Gymnasium


## robosuite adapter now implemented

METIS now has an optional integration layer:

- `metis/adapters/robosuite.py` converts numeric robosuite observation dictionaries into the METIS `Observation` type.
- `RobosuiteEnvAdapter` wraps reset/step signatures from both the traditional four-value API and Gymnasium-style five-value API.
- `make_robosuite_lift_env()` creates a headless Lift simulation when the optional dependency is installed.
- Install with `python -m pip install -e ".[robotics]"`.

The adapter is intentionally not part of the core dependency set. Unit tests use fake simulator objects to validate conversion and API normalization. **Verified in GitHub Actions:** robosuite 1.5.2 with MuJoCo 3.9.0 successfully reset and stepped a headless Panda Lift simulation; the smoke test observed 120 numeric fields at reset and after one action step, with a finite reward. This is a simulator integration check only, not physical robot performance or sim-to-real evidence. The optional dependency pins MuJoCo to the upstream-compatible range.

The adapter only speaks to a robosuite simulation environment. It is not a physical hardware driver, safety controller or proof of transfer to a real robot.

### Optional dependency compatibility note
The upstream robosuite 1.5.2 setup metadata constrains MuJoCo to `>=3.3.0,<3.10`. METIS's core MuJoCo range remains broader for its independent MuJoCo benchmark, so the optional `robotics` extra explicitly intersects with the upstream range: `robosuite>=1.5,<2` and `mujoco>=3.3,<3.10`. The CI smoke job is used to verify the actual dependency combination and the headless Lift environment.


## Two-embodiment / contact-task smoke coverage

METIS's optional robosuite adapter now exposes `make_robosuite_manipulation_env(task, robot, table_friction)` for Lift and Stack. CI smoke coverage has instantiated Panda and UR5e in both tasks with two table-friction profiles. The smoke script records numeric observation-field counts and MuJoCo contact counts after one zero-action step.

This is environment and contact-solver integration evidence only. The smoke test does not demonstrate a successful grasp, lift, stack, payload-change response, stiction identification, or slip recovery. The 1D Coulomb stick-slip surrogate lives separately in `metis/contact/friction.py` and is unit-test support, not a replacement for multi-body contact simulation.
