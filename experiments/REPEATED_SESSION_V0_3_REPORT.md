# METIS Physical Memory Engine — Repeated-Session Benchmark v0.3

**Status:** Executed in GitHub Actions; 30 deterministic trial sequences per noise level.  
**Code:** [Commit a3077a0](https://github.com/bio-ctrl/metis.ai/commit/a3077a09906203447130a00a7957276abc5c56ca)  
**Verification:** [GitHub Actions run 49963217727](https://github.com/bio-ctrl/metis.ai/actions/runs/49963217727)  
**Machine-readable result summary:** [REPEATED_SESSION_V0_3_RESULTS.json](REPEATED_SESSION_V0_3_RESULTS.json)

## Executive result

The current METIS implementation demonstrates a limited benefit under lower injected observation noise, but **does not outperform cold-start at the higher noise setting**. The high-noise result is an important negative result, not a detail to hide.

| Position noise σ | Method | Mean probes / 4 sessions | Mean absolute relative error | Observations within 5% |
|---|---|---:|---:|---:|
| 1e-5 m | Cold-start | 12.0 | 0.947% | 120 / 120 |
| 1e-5 m | Blind memory | 3.0 | 17.180% | 60 / 120 |
| 1e-5 m | METIS | 8.0 | 1.086% | 120 / 120 |
| 5e-5 m | Cold-start | 12.0 | 4.876% | 74 / 120 |
| 5e-5 m | Blind memory | 3.0 | 19.035% | 40 / 120 |
| 5e-5 m | METIS | 15.6 | 5.817% | 60 / 120 |

At (1\times10^{-5}) m, METIS reduced simulated probe episodes by 33.3% versus cold-start while all session observations remained within the predeclared 5% mass-error threshold. Its mean error was slightly higher than cold-start.

At (5\times10^{-5}) m, METIS used more probe episodes than cold-start (15.6 versus 12.0) and had higher mean error (5.82% versus 4.88%). Therefore the hypothesis that METIS reduces repeat-interaction cost is **supported only in the lower-noise test setting** and is not supported across the tested noise range.

## Change-monitor behavior

| Metric | σ = 1e-5 m | σ = 5e-5 m |
|---|---:|---:|
| Deliberate changes detected | 30 / 30 | 30 / 30 |
| Unchanged-session checks | 60 | 60 |
| False-stale events | 0 / 60 | 0 / 60 |
| Sessions ending with insufficient evidence | 0 | 30 / 90 reuse sessions |

The high-noise configuration's validation policy gathered more evidence instead of silently reusing uncertain models. Its average validation probes per reuse session were 4.5 for Session B, 2.5 for the changed Session C, and 5.0 for Session D. Thirty reuse sessions still ended in `INSUFFICIENT_EVIDENCE`.

A zero false-stale result over 60 checks is not a production reliability guarantee. The trial count is too small to characterize rare events.

## Experiment configuration

- Simulator: MuJoCo 3.17.0 in the benchmark CI job.
- One free rigid body, one-dimensional motion, known constant force.
- Force: 0.30 N; timestep: 0.002 s; probe duration: 0.25 s.
- Gravity disabled; contacts disabled.
- Initial mass: 15.0 kg.
- Same object identity with a +50% change to 22.5 kg between Sessions B and C.
- 30 fixed-seed four-session sequences per noise level.
- Position noise: Gaussian, σ = 1e-5 m and 5e-5 m.
- Mass uncertainty propagated from the known injected Gaussian position-noise variance through quadratic least-squares covariance and (m=F/a).
- Change detector: 3-sigma normalized residual.
- Adaptive validation: up to five probes; target relative validation uncertainty 5%; otherwise set `INSUFFICIENT_EVIDENCE`.

A probe episode is a simulated 0.25-second identification experiment. It is not a robot cycle, wall-clock latency, labor saving, or monetary saving.

## Open-source robot simulator integration

The optional robosuite integration was also executed successfully in GitHub Actions:

- robosuite 1.5.2
- MuJoCo 3.9.0 (pinned to the upstream-supported range)
- Panda robot model, Lift task, headless simulator
- Reset returned 120 numeric observation fields.
- One zero-action simulation step returned 120 numeric observation fields and a finite reward.

[Robosuite smoke-test workflow](https://github.com/bio-ctrl/metis.ai/actions/runs/49963193895)

This verifies a **simulation integration**, not a physical robot test or sim-to-real transfer.

## What this does and does not establish

**Established in this run:** versioned JSON memory is exercised across sessions; the benchmark compares cold-start, blind-memory and monitored memory; the monitor detects the scripted +50% mass change at both injected noise levels; the higher-noise case explicitly returns insufficient evidence rather than silently trusting the previous estimate; and a robosuite Panda Lift simulation smoke test passes.

**Not established:** real robot performance, camera-based inference, tactile inference, unknown friction or stiction, contact dynamics, sim-to-real transfer, operation across two physical robot arms, a sub-50 ms runtime, calibrated hardware uncertainty, production false-alarm rates, customer value, or novelty.

## Decision

Do not claim a general interaction-cost advantage yet. The next benchmark must improve high-noise efficiency without losing change sensitivity. The next technical expansion should add friction/contact scenarios and a second simulated embodiment, with held-out conditions and frozen evaluation seeds. Physical hardware testing remains a separate milestone.
