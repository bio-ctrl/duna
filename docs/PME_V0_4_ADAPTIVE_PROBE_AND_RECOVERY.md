# PME v0.4 — Adaptive Probe Design, Recovery Loop, and Simulation Evidence

**Status:** Implemented and executed in GitHub Actions.  
**Latest test suite:** 39 passed in 0.58 seconds.  
**Verification:** [CI run 49967981889](https://github.com/bio-ctrl/metis.ai/actions/runs/49967981889)  
**Benchmark code:** [repeated_session.py](../duna/benchmarks/repeated_session.py)  
**Recovery code:** [loop.py](../duna/recovery/loop.py)  
**Raw result summary:** [PME_V0_4_RESULTS.json](../experiments/PME_V0_4_RESULTS.json)

## 1. High-noise bottleneck: exact algorithmic correction

The v0.3 benchmark used a fixed 250 ms observation window. At high injected Gaussian position noise, the mass uncertainty was too large for the 5% precision target. Repeating identical short probes was inefficient and could still finish with `INSUFFICIENT_EVIDENCE`.

PME v0.4 changes the experiment design, not the detection threshold.

For each candidate duration (T):

1. Build the centered-time quadratic regression matrix (X=[t^2,t,1]).
2. Use the calibrated position-noise variance (sigma_x^2) to compute coefficient covariance:

[
\Sigma_\beta=\sigma_x^2(X^TX)^{-1}
]

3. Propagate uncertainty from the quadratic coefficient to acceleration, then mass:

[
\sigma_a=2\sqrt{(\Sigma_\beta)_{00}}
\qquad
\hat m=\frac{F}{\hat a}
\qquad
\sigma_m=\left|\frac{F}{\hat a^2}\right|\sigma_a
]

4. Select the shortest configured observation window whose predicted relative mass uncertainty at the declared upper mass bound is at or below 5%.
5. Use that observation window for the identification probe. If no configured duration meets the target, raise an explicit error instead of pretending the estimate is reliable.

Candidate durations are 0.25, 0.50, 0.75 and 1.00 seconds. The mass upper bound is 25 kg. It is a declared operating-envelope assumption, not simulator ground truth.

At (\sigma_x=5\times10^{-5}\) m, the predicted relative standard uncertainty at the 25 kg upper bound is approximately 15.68% for 250 ms and 2.80% for 500 ms. At the 22.5 kg changed-mass test condition, the corresponding propagated standard uncertainty for 500 ms is approximately 2.52%.

This avoids collecting several redundant short episodes when one longer low-energy observation supplies enough information. The benchmark reports both probe episodes and total simulated observation time so the result is not inflated by counting a longer probe as a free action.

### Results: 30 repeated four-session sequences per noise level

| Noise σ | Method | Probe episodes / four sessions | Probe seconds / four sessions | Mean absolute relative error | Sessions within 5% |
|---|---|---:|---:|---:|---:|
| 1e-5 m | Cold-start | 12.0 | 3.0 s | 0.960% | 120 / 120 |
| 1e-5 m | Blind memory | 1.0 | 0.25 s | 17.437% | 60 / 120 |
| 1e-5 m | PME v0.4 | 4.0 | 1.0 s | 1.603% | 117 / 120 |
| 5e-5 m | Cold-start | 12.0 | 3.0 s | 5.284% | 66 / 120 |
| 5e-5 m | Blind memory | 1.0 | 0.50 s | 17.260% | 60 / 120 |
| 5e-5 m | PME v0.4 | 4.0 | 2.0 s | 1.587% | 119 / 120 |

At the high-noise setting, PME v0.4 reduced mean absolute relative error from 5.284% to 1.587% versus the cold-start benchmark, while reducing simulated probe time from 3.0 to 2.0 seconds per four-session sequence. Its probe episode count was 4 rather than 12.

At the lower-noise setting, PME used less probe time but had higher average estimation error than cold-start (1.603% versus 0.960%) and 117 rather than 120 observations within 5%. This trade-off is kept in the results rather than hidden.

### Change monitoring

| Noise σ | Changed sessions detected | Unchanged checks | False-stale events |
|---|---:|---:|---:|
| 1e-5 m | 30 / 30 | 60 | 0 |
| 5e-5 m | 30 / 30 | 60 | 1 |

The high-noise false-stale rate in this run was 1/60 (1.67%). This is a small test sample, not a production false-alarm-rate estimate. A 100% detection result across 30 scripted changes is also not a general reliability guarantee.

## 2. Self-adapting recovery state machine

`duna/recovery/loop.py` implements a simulation-only, fail-closed recovery planner.

**Trigger inputs**
- prediction residual normalized by the combined stored and observation uncertainty;
- a slip-detected event from the simulator;
- a contact-spike event from the simulator.

**State sequence**
1. `READY`: current physical estimate is available.
2. An anomaly is detected.
3. Prior memory is marked `STALE` and persisted.
4. `PROBE_REQUESTED`: issue a bounded simulated probe request.
5. A simulator result is checked for finite values and a clear simulation safety envelope.
6. If uncertainty is above target, record `INSUFFICIENT_EVIDENCE` and request another simulated probe if attempts remain.
7. Fuse independent probe results by inverse-variance weighting.
8. If relative uncertainty meets the target, append a new `CURRENT` estimate and return `READY_FOR_REPLAN`.

The default demonstration probe is configured at 5% of the simulation's chosen effort scale and 0.5 seconds. These are **simulation parameters only**, not real-arm safety settings.

The result can request that a downstream planner recompute a candidate plan. The module contains no actuator interface, and every decision returns `actuation_authorized=False`. Non-simulation input, an uncleared simulation safety envelope, or invalid evidence fails closed. Hardware execution mode is rejected.

### Test coverage

- High normalized residual marks memory stale.
- Slip and contact-spike events trigger recovery.
- A valid re-probe appends a new current version while preserving the old stale record.
- An unsafe or invalid probe cannot restore current status.
- Imprecise evidence triggers another probe when retry budget remains.
- Two independent estimates are fused by inverse-variance weighting.
- Non-simulation events and hardware execution mode are rejected.

## 3. Friction and contact simulation extensions

### 1D stick-slip surrogate

`duna/contact/friction.py` provides a deterministic 1D Coulomb model with separate static and kinetic coefficients. It tests:
- sticking below the static breakaway force (F_s=\mu_sN);
- transition to sliding above breakaway;
- deceleration and recapture into sticking when the load falls.

This is a **unit-test surrogate**, not a validated multi-body robot contact model. It exists to exercise the state transitions and recovery triggers. The robosuite environments provide the separate multi-body contact simulation.

### Two robot embodiments and two manipulation tasks

The robosuite CI smoke test ran:
- Panda / Lift;
- UR5e / Lift;
- Panda / Stack;
- UR5e / Stack.

It tested two table friction profiles. After a single zero-action simulation step, the MuJoCo contact counts were 4, 12, 8 and 16 respectively. Observation vectors contained 120, 126, 146 and 152 numeric fields.

This is evidence that both robot models and both task environments initialize, expose observations and execute a simulation step with active contacts. It is **not** a successful pick, lift, stack, slip-recovery trial, physical-arm result, or sim-to-real transfer.

MuJoCo's table friction input is a three-component Coulomb contact profile (sliding, torsional and rolling). It is not a separately measured pair of static and kinetic friction coefficients. The static/kinetic split in the 1D surrogate must not be misrepresented as a measured robosuite/robot parameter.

## 4. Reproducibility

From the repository root:

```bash
python -m pip install -e ".[dev]"
pytest
python -m duna.benchmarks.repeated_session --trials 30 --output artifacts/pme_v04_low_noise.json
python -m duna.benchmarks.repeated_session --trials 30 --noise-std-m 5e-5 --output artifacts/pme_v04_high_noise.json
```

For optional robosuite support:

```bash
python -m pip install -e ".[robotics]"
python experiments/robosuite_smoke.py
```

## 5. Remaining limitations and next gates

Not demonstrated:
- real Panda or UR5e hardware;
- camera or tactile based mass/friction inference;
- actual pick/lift/stack success;
- measured slip recovery or unexpected-contact recovery during manipulation;
- independent static/kinetic friction identification on robot hardware;
- multi-object generalization or transfer between physical robot arms;
- 50 ms end-to-end runtime;
- control safety certification or prevention of all drops/crush events.

Next simulation gate: add a controlled contact-rich task that perturbs object/table friction and payload properties during a run, measure slip onset and recovery outcome, and compare baseline versus Duna Robotics using identical initial states and safety limits. Only after that passes should the team plan a supervised physical-arm evaluation with lab staff and a robot-specific safety case.

### End-to-end simulation orchestration

The recovery state machine also exposes `SimulationRecoveryLoop.recover(event, probe_provider)`. This method automatically advances the simulation-only state sequence: assess event, invalidate stale memory, invoke the supplied simulation probe callback, validate and store its result, and retry within the configured probe budget when uncertainty remains above target. A simulator callback exception or unsupported result type transitions to `HUMAN_REVIEW_REQUIRED`; no actuator action is issued. New tests exercise one-probe recovery, automatic second-probe retry and failure-closed behavior.

The latest orchestration test run is [GitHub Actions run 49967981889](https://github.com/bio-ctrl/metis.ai/actions/runs/49967981889). The pytest job collected 39 tests and passed; its separate robosuite smoke job is also part of that workflow.


> **Project identity note (2026-12-17):** This report was originally produced under the METIS name. The project is now Duna Robotics and the Python package is `duna`; the historical experiment attribution, run URLs, metrics, and limitations above remain unchanged.
