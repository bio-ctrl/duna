> **Historical snapshot (v0.1):** This report preserves the original 30-trial run and its initial uncertainty proxy. It has been superseded by [Repeated-Session Benchmark v0.3](REPEATED_SESSION_V0_3_REPORT.md), which adds propagated noise uncertainty, adaptive validation, an insufficient-evidence state, and a high-noise sensitivity run. Do not use this older run as the current benchmark result.

# Repeated-Session Physical Memory Benchmark — Initial Results

**Run date:** 2026-12-16 (America/Chicago; GitHub Actions timestamps are UTC)  
**Code commit:** `ed8f36cfaa3e16068bf90f5382b64384e13c8ac7`  
**CI run:** [GitHub Actions #49962509700](https://github.com/bio-ctrl/metis.ai/actions/runs/49962509700)  
**Raw result:** [experiments/REPEATED_SESSION_RESULTS.json](REPEATED_SESSION_RESULTS.json)

## Summary

The initial benchmark ran 30 independent four-session sequences in MuJoCo 3.17.0. The object retained its identity while its simulated mass changed from 15.0 kg to 22.5 kg between Sessions B and C.

| Method | Mean probe episodes across four sessions | Mean absolute relative error | Sessions within 5% |
|---|---:|---:|---:|
| Cold-start every session | 12.00 | 0.947% | 120 / 120 |
| Blind reuse of first estimate | 3.00 | 17.180% | 60 / 120 |
| METIS memory + validation | 8.07 | 1.085% | 120 / 120 |

At the predefined 5% estimation-error threshold, METIS memory used approximately **32.8% fewer simulated probe episodes than cold-start** (8.07 versus 12.00) while all 120 METIS session observations remained within that threshold in this run. Blind memory used fewer probes but failed after the property changed: its median error was approximately 33.48% in both the changed session and the following session.

## Change-monitor results

- Changed sessions detected: **30 / 30** (100% recall in this test).
- Unchanged-session checks: **60**.
- False-stale events: **1 / 60** (1.67%).
- Therefore, this detector has a measurable false-alarm cost. The observed average METIS interaction count increased from the idealized 8.00 to 8.07 probes per four-session sequence.

The detector used a 3-sigma normalized residual. The stored estimate's across-probe dispersion was provisionally reused as both the prior-model and validation-measurement uncertainty. This is an initial proxy, not yet a calibrated uncertainty model. The false alarm must remain in the record.

## Exact experiment conditions

- One free rigid body in MuJoCo; one-dimensional constant applied force.
- Gravity disabled; contacts disabled.
- Known applied force: 0.30 N.
- Timestep: 0.002 s.
- Probe duration: 0.25 s.
- Position observation noise: Gaussian, standard deviation (1\times10^{-5}) m.
- Initial mass: 15.0 kg.
- Changed mass: 22.5 kg (+50%), same object identifier.
- 30 fixed-seed sequences; four sessions per sequence.
- Cold-start uses three probes every session.
- METIS uses three initial probes, one validation probe in unchanged sessions, and three total probes in the changed session (including the validation probe).

A "probe interaction" in this report is one simulated 0.25-second identification episode. It is **not** a physical robot interaction count, robot cycle, wall-clock time, labor saving, or monetary saving.

## Important limitations

This is a narrow simulation result, not proof of a general physical-memory capability.

It does not test real hardware, robot arms, cameras, tactile sensing, friction, stiction, contact dynamics, gravity, unknown applied forces, hardware transfer, end-to-end latency, multi-object identity, calibration under distribution shift, or independent replication.

Only one object mass and one +50% change magnitude were tested at one position-noise level. The detector threshold and provisional uncertainty proxy need a pre-registered sensitivity study across noise levels and smaller/larger parameter changes. A single false alarm in 60 unchanged checks is too small a sample to estimate production false-positive rates confidently.

The result supports one limited next step: expand the benchmark with held-out noise levels, change magnitudes, repeated random seeds, and friction/contact scenarios before making a stronger performance or novelty claim.

## Reproducibility

From the repository root:

```bash
python -m pip install -e ".[dev]"
pytest
python -m metis.benchmarks.repeated_session --trials 30 --output artifacts/repeated_session.json
```

The GitHub Actions run above executed the test suite and benchmark and uploaded the generated JSON artifact. The 12 tests on that run passed. This earlier run predates the robosuite adapter. The current v0.3 verification reports 17 passing tests and a separate successful robosuite smoke test.
