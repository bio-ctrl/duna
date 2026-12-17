# Duna Robotics — Experiment Protocol

## Objective

Establish a reproducible MuJoCo manipulation experiment with known ground truth before implementing claims about learned physical inference.

## Initial scene

Two cubes with identical or closely matched visual appearance and different masses:
- Light: 0.05 kg.
- Heavy: 15.0 kg.

Record geometry, density/mass, friction, solver settings, timestep, initial pose, and random seed. Keep visual appearance constant where the experimental question requires it.

## Conditions

1. **Baseline:** a clearly specified controller with fixed assumptions. Document its tuning and limitations.
2. **Duna prototype:** initially a transparent, explicit estimator or rule-based system; replace components with learned methods only when there is a measurable reason.
3. **Ablations:** vision-only, interaction-only, and combined evidence when the required sensors are available.

Do not intentionally create unsafe or misleading physical demonstrations. In simulation, define force, velocity, and workspace constraints.

## Metrics

- Mass estimate absolute / relative error.
- Parameter uncertainty and calibration.
- Contact / slip classification where applicable.
- Task success and failure categories.
- Peak and integrated contact force where available.
- Action duration and energy proxy.
- End-to-end latency (median, p95, p99).
- Robustness across randomized seeds and held-out conditions.

## Required run record

Copy `experiments/RESULT_TEMPLATE.md` for each experiment. Include commit SHA, date, environment, dependencies, seed, model, controller, parameter settings, outputs, artifacts, failures, and interpretation.

## Reproducibility

Use fixed seeds for repeatability, then run multiple seeds for robustness. Save raw CSV / JSON outputs. Never overwrite a failed run. Separate simulator ground truth from estimated values.
