# METIS Physical Memory Engine — Research Specification

**Status:** Proposed research direction; not a validated capability.
**Version:** 0.1
**Date:** 2026-12-16

## 1. The problem

A robot can estimate an object's physical properties during one interaction and still fail later if it forgets what it learned, applies stale estimates, or cannot recognize that the object's behaviour has changed.

METIS will investigate a persistent, object-centred physical memory that stores evidence from interactions, tracks uncertainty and model age, detects changes in observed dynamics, and decides when prior knowledge is safe to reuse.

This is not a claim that robots have no memory or that online system identification is new. Persistent memory, system identification, adaptive control, world models, and robot foundation models are active research areas. The proposed contribution must be established by a literature review and controlled comparisons.

## 2. Proposed product

**METIS Physical Memory Engine (PME):** a software component that maintains a versioned physical record for each encountered object or environment.

A memory record may contain:
- object and environment identifiers;
- estimated physical parameters (initially mass and planar friction);
- uncertainty intervals or covariance where supported;
- the observations and interaction episodes supporting each estimate;
- model version, timestamp, and conditions under which it was learned;
- prediction errors from later interactions;
- a change score indicating whether the old model may be stale;
- a status: PROVISIONAL, CURRENT, STALE, or INSUFFICIENT_EVIDENCE.

The engine must preserve evidence provenance. It must never silently replace a previous estimate with a new one.

## 3. Core research hypothesis

**H-PME-1:** Reusing a provenance-tracked physical memory, while monitoring prediction error and explicitly detecting model changes, can reduce the number and cost of repeat interactions needed to reach a useful physical estimate compared with (a) estimating from scratch every time and (b) blindly reusing a stale estimate.

This is falsifiable. The hypothesis fails if memory does not improve interaction cost at matched estimation error, or if change detection is too slow or too noisy.

## 4. The experiment that matters

Build a MuJoCo benchmark with objects that are encountered repeatedly across sessions.

1. Session A: estimate an object's mass and friction from a bounded, known simulation interaction; save the estimate, uncertainty, conditions, and evidence.
2. Session B, unchanged object: compare cold-start estimation against retrieval and validation of the stored memory.
3. Session C, changed object or environment: alter one property (for example, surface friction) while retaining the object identity; test whether the engine detects the mismatch instead of trusting stale memory.
4. Recovery: let the engine gather additional evidence and update the record while preserving the old version.
5. Held-out test: evaluate on object identities, parameter combinations, and conditions excluded from tuning.

Use simulation only at first. No physical probing by the founder or unsupervised robot hardware tests are part of this milestone.

## 5. Required baselines

- **Cold start:** estimate from the current session only.
- **Blind memory:** reuse the previous estimate without checking for change.
- **Memory + change monitor:** retrieve prior evidence, compare predictions with new observations, flag stale models, and request additional evidence in simulation.
- **Oracle diagnostic (upper bound only):** use simulator ground truth to quantify the best possible reference; never present this as a deployable method.

All baselines must receive comparable observations and interaction budgets.

## 6. Metrics

Primary:
- interactions required to reach a pre-registered estimation-error threshold;
- cumulative prediction error after object/environment changes;
- false-stale and missed-change rates;
- calibration of uncertainty;
- memory retrieval and update latency;
- performance on held-out objects and conditions.

Secondary:
- storage per object;
- compute cost;
- robustness to missing/noisy observations;
- recovery time after a detected change.

Do not claim the 50 ms target is met until end-to-end latency is measured on named hardware, with median and tail percentiles.

## 7. Minimum viable implementation

The first implementation is a Python research prototype:
- typed episode and estimate records;
- JSON-serializable versioned memory store;
- deterministic retrieval by object ID and conditions;
- prediction-residual change monitor;
- explicit stale/current state transitions;
- tests for persistence, provenance, change detection, and false alarms.

Start with a transparent statistical baseline before considering neural networks. Keep the estimator, memory, and change detector independently testable.

## 8. Twelve-week execution plan

Dates assume a start on 2026-12-17 and are targets, not promises.

| Window | Deliverable | Exit criterion |
|---|---|---|
| Weeks 1–2 (Dec 17–30) | Prior-art review and benchmark definition | Read and summarize at least 15 directly relevant papers/systems; define fair baselines and metrics; document what is and is not differentiated |
| Weeks 3–4 (Dec 31–Jan 13) | Memory data model and tested persistence layer | Records survive save/reload; every estimate links to its supporting episodes; automated tests pass |
| Weeks 5–6 (Jan 14–27) | Repeated-session MuJoCo benchmark | Reproducible unchanged and changed-condition scenarios with fixed seeds |
| Weeks 7–8 (Jan 28–Feb 10) | Change monitor and recovery loop | Detect controlled parameter changes and quantify false alarms/missed changes |
| Weeks 9–10 (Feb 11–24) | Baseline comparison | Compare cold start, blind memory, and monitored memory over repeated trials and held-out conditions |
| Weeks 11–12 (Feb 25–Mar 10) | Reproducible research demo | Publish code, configs, results, plots, limitations, and a short demonstration; make no unsupported novelty claims |

## 9. Decision gates

Continue only if:
- the prior-art review identifies a specific unresolved gap;
- the implementation beats cold-start and blind-memory baselines on predeclared metrics;
- results reproduce across seeds and held-out conditions;
- failures and negative results are published in the project record.

If these conditions fail, narrow or change the research question rather than dressing up a weak result.

## 10. Safety, scope, and boundaries

- Simulation-first; no real-world robot control in this phase.
- Never let an experimental estimator replace an independent safety controller.
- Any future physical testing requires qualified adult supervision, an appropriate lab, and a documented safety review.
- METIS is not being built as sentient or conscious AI. This project concerns measurable physical modelling, memory, prediction, and adaptation.
- Company formation, fundraising, contracts, and legal decisions are outside this technical milestone and require parent/guardian and qualified professional involvement.

## 11. Novelty standard

The phrase “never done before” is not a specification. METIS will earn a novelty claim only after:
1. a documented search of papers, patents, open-source projects, and commercial systems;
2. a precise statement of the closest prior methods;
3. an apples-to-apples benchmark;
4. independently reproducible evidence of a distinct improvement.

Until then, Physical Memory Engine is a research direction and product hypothesis, not a proven invention.
