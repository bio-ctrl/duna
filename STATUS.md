# Fure Robotics — Master Project Status

**Last updated:** 2026-12-17  
**Repository:** https://github.com/bio-ctrl/fure-robotics  
**Default branch:** `main`  
**Company name:** Fure Robotics (working name; legal/trademark clearance not completed)  
**Flagship technology:** Fure Physical Memory Engine  
**Status:** Research and prototype definition; no validated physical-intelligence performance claims yet.

---

## 1. Company definition — source of truth

Fure Robotics is developing a hardware-agnostic physical-memory and tactile-safety layer for physical robots.

**Core thesis:** Build a reusable software layer that helps robots infer hidden physical properties of objects and environments, predict the consequences of actions, and adapt control decisions before and during movement.

Fure Robotics is intended to be infrastructure software licensed to humanoid, industrial, and other robotics manufacturers. Fure Robotics is not primarily a robot manufacturer, contract robotics consultancy, or generic computer-vision company.

### Initial target capabilities (research hypotheses)
- Estimate object mass and related inertial properties.
- Estimate friction and contact behaviour.
- Estimate centre of mass / centre of gravity where observable.
- Estimate impedance or resistance during interaction.
- Represent uncertainty rather than outputting unjustified certainty.
- Predict likely outcomes of candidate actions.
- Use safe, controlled interaction to improve estimates.
- Transfer useful models across objects, tasks, and hardware platforms.

These are goals, not capabilities already demonstrated.

## 2. Product and first demonstration

**First demo concept:** Two visually similar cubes with different physical properties:
- light cube: nominal mass 0.05 kg;
- heavy cube: nominal mass 15.0 kg.

Compare a clearly defined baseline controller with a Fure Robotics experimental pipeline. The Fure Robotics side should gather observations, optionally use a bounded low-energy probe, estimate physical parameters and uncertainty, then select an action using those estimates.

The demo should log ground truth, estimates, error, latency, contact forces, action outcomes, and safety-limit events. The baseline must be fair and documented. A fixed-torque baseline may be included as an illustrative weak baseline, but it must not be presented as representative of all conventional robotics.

**Initial latency aspiration:** investigate whether useful estimates can be produced in a 50 ms window. This is a target to measure, not an achieved result or universal requirement.

**Initial simulation environment:** MuJoCo, initially in Google Colab. GPU acceleration is optional for the first small rigid-body experiment; correctness and reproducibility come first.

## 3. Business model and ambition

- License the Physics Kernel as software to robotics manufacturers.
- Explore recurring per-robot / per-unit royalties and enterprise licensing.
- Target humanoid, industrial, logistics, and other robot platforms.
- Long-term ambition: become a foundational physical-intelligence layer that multiple robot makers can build on.

Historical planning assumptions included a $5M–$8M seed fundraising target and a Delaware C-Corp / post-money SAFE strategy. These are aspirations, not commitments, offers, a valuation, or evidence of investor interest. Any legal formation, securities, fundraising, or contract decisions require qualified adult and professional support; the founder is a minor.

## 4. Roadmap and progress

The original planning tracker described M1–M3 as complete and M4 as the current milestone. This is **planning/specification progress**, not proof that the technology works.

| ID | Milestone | Status | Evidence boundary |
|---|---|---|---|
| M1 | Define the 50 ms physical-intelligence / physics-kernel thesis | COMPLETE — specification | Thesis documented; no performance validated |
| M2 | Define zero-upfront-cost Chromebook + Google Colab workflow | COMPLETE — plan only | Colab environment not yet run |
| M3 | Define Duna Robotics identity and split-screen demo specification | COMPLETE — specification | No demo video or measured result |
| M4 | Run first reproducible MuJoCo simulation and generate demo artifact | PARTIALLY EXECUTED / IN PROGRESS | Baseline and idealized controlled-force mass-estimation experiment have executed with saved outputs; robustness and broader demo validation remain outstanding |
| M5 | Add HUD telemetry and edge-case perturbations (e.g. slippery contact, external disturbance) | NOT STARTED | Depends on M4 |
| M6 | Publish a technically honest demo and begin carefully targeted outreach | NOT STARTED | Depends on reproducible results |
| M7 | Evaluate company formation and fundraising readiness | NOT STARTED | Requires adult/professional legal and financial guidance |

**Planning tracker:** 3/7 complete (42.9%).  
**Technical validation:** 0 validated milestones claimed.  
**Current next action:** execute the 30-day build and funding-readiness sprint, targeting a reproducible Physical Memory Engine v0 and evidence package by 2027-01-15. Funding is not guaranteed; adult/professional involvement is required for legal or financing actions.

## 5. Proposed next research direction — Physical Memory Engine

A new research specification is recorded in [docs/PHYSICAL_MEMORY_ENGINE.md](docs/PHYSICAL_MEMORY_ENGINE.md). The proposed system maintains versioned, evidence-linked physical records for objects and environments, monitors prediction error for stale or changed physical behaviour, and requests additional evidence when prior estimates may no longer apply.

**Core hypothesis:** provenance-tracked physical memory with change monitoring can reduce repeat-interaction cost while avoiding blind reuse of stale physical estimates. This is a hypothesis, not an established novelty claim or demonstrated capability.

**Target schedule:** 12 weeks, 2026-12-17 through 2027-03-10. The exit criteria are a documented prior-art review, tested memory layer, repeated-session MuJoCo benchmark, change-detection evaluation, fair baseline comparison, and reproducible demo. Full details and decision gates are in the specification.

## 5. Accelerated execution plan — 30-day build and funding readiness

The 12-week research schedule in `docs/PHYSICAL_MEMORY_ENGINE.md` remains the longer technical programme. It is no longer the gating timeline for preparing the company. The accelerated plan is recorded in [`docs/30_DAY_BUILD_AND_FUNDING_SPRINT.md`](docs/30_DAY_BUILD_AND_FUNDING_SPRINT.md), targeting a prototype and evidence package by **2027-01-15**.

The sprint runs technical development and funding readiness in parallel. The technical target is a narrow, reproducible Physical Memory Engine v0—not a complete robot brain or a claim of sentience. The funding-readiness target is a truthful deck, demo, prior-art review, milestone budget, and mentor/research-partner outreach preparation. It does not guarantee financing.

## 5. Dated execution ledger

### 2026-12-16 — METIS repository initialized
- Founder selected the company name METIS, replacing the earlier provisional name Kairos.
- Confirmed the original company thesis remains unchanged: hardware-agnostic physical-intelligence software for robots.
- Located the founder-created repository at `bio-ctrl/metis.ai`, default branch `main`.
- Existing README contained only the repository title; no prior STATUS.md was present.
- Initial project documentation, research scaffold, test scaffold, and Colab notebook are being established.
- No MuJoCo experiment has been run in this session.
- No 50 ms result, generalization result, proprietary dataset, customer, investor commitment, or fundraising result is claimed.
- EGS, Ceres, and Clymene repositories are outside this project and must remain untouched.

## 7. Permanent operating rules for every future update

1. Read this `STATUS.md` from `main` before making project changes.
2. Update this file whenever the founder shares meaningful progress, logs, screenshots, decisions, experiments, or blockers.
3. Preserve the full dated execution ledger. Append new entries; do not rewrite or erase history.
4. Update the roadmap checkboxes only when evidence supports the change. Planning is not execution.
5. Distinguish **PROPOSED**, **IMPLEMENTED**, **EXECUTED**, **MEASURED**, and **INDEPENDENTLY VERIFIED**.
6. Every experiment record should include date, commit, environment, software versions, configuration, seed, baseline, metrics, artifact path, and limitations where available.
7. Never fabricate data, latency, accuracy, performance, simulation runs, hardware tests, customers, patents, funding, or external validation.
8. Keep failed runs and negative results. They are useful engineering evidence.
9. Do not claim novelty or “never done before” without a documented literature and competitor review. Describe METIS as a hypothesis until comparative evidence exists.
10. Keep all METIS work isolated. Do not modify `bio-ctrl/EGS`, `bio-ctrl/ceres`, or `bio-ctrl/clymene`.
11. Before legal formation, fundraising, signing contracts, or making securities-related decisions, involve a parent/guardian and qualified professionals.

## 8. Research questions that must be answered

- Which physical properties are observable from vision alone, and which require interaction?
- What is the minimum safe and informative probe for each property?
- How should the kernel represent uncertainty and unidentifiable parameters?
- What is the right comparison against established system-identification, tactile-sensing, visual-tactile, and model-based control methods?
- Can one learned representation transfer across object geometry, material, robot embodiment, and task?
- What latency budget is useful end-to-end, including sensing, inference, planning, and actuation?
- Does the kernel improve task success, safety, energy, cycle time, or robustness enough to justify licensing?

---

**Current state in one sentence:** METIS has a defined company thesis, a reproducible baseline simulation, and a first idealized controlled-force mass-estimation run; the next job is to test robustness under less ideal conditions before making broader claims.


### 2026-12-16 — INITIAL METIS REPOSITORY SCAFFOLD COMMITTED
- Repository confirmed as `bio-ctrl/metis.ai` (public), default branch `main`.
- Replaced the placeholder README with project orientation and evidence rules.
- Added this master status ledger, company thesis, proposed technical architecture, research hypotheses, competitive-review plan, experiment protocol, and business-model hypothesis.
- Added Python package scaffolding for physical inference, uncertainty, perception, system identification, prediction, and control.
- Added a simple known-force / acceleration mass-estimation baseline and unit tests. This is classical Newtonian system identification, not a novel METIS algorithm.
- Added a MuJoCo two-cube model, Google Colab notebook, dependency configuration, result template, and GitHub Actions test workflow.
- The notebook and automated tests have been committed but have **not yet been executed** in Colab or CI. No test pass, simulation result, video, latency, or inference accuracy is claimed.
- M4 remains CURRENT. Next action: open `notebooks/metis_first_demo.ipynb` in Google Colab and run it top-to-bottom; capture the actual output and any errors before updating the milestone.


### 2026-12-16 — FIRST MUJOCO BASELINE EXECUTION VISIBLE IN COMMITTED COLAB NOTEBOOK
- Inspected the saved outputs in `notebooks/metis_first_demo.ipynb` on `main`; the notebook contains executed cells and embedded plot output.
- Recorded environment output: MuJoCo 3.17.0; NumPy 2.4.6.
- Recorded scene output: 3 bodies, 3 geometries, timestep 0.002 s.
- Recorded simulation output: 1,000 steps = 2.0 simulated seconds; final cube positions were approximately [-0.5, 0, 0.049892] m and [0.5, 0, 0.049892] m.
- The notebook includes a saved height-versus-time plot showing both cubes settling.
- Evidence supports that the initial baseline simulation executed and produced saved output. It does not demonstrate mass inference, force probing, parameter-estimation accuracy, latency, or the full METIS Physics Kernel.
- Roadmap interpretation: M4 is PARTIALLY EXECUTED / IN PROGRESS, not complete. The baseline scene is running; the controlled-interaction experiment and measured inference comparison remain outstanding.
- Next action: extend the notebook with a controlled force input, record the resulting acceleration, estimate mass using measured force divided by measured acceleration, and compare the estimate against simulator ground truth without using ground-truth mass as estimator input.


### 2026-12-16 — CONTROLLED-FORCE MASS-ESTIMATION EXPERIMENT IMPLEMENTED
- Added a new experiment section to `notebooks/metis_first_demo.ipynb` on `main`.
- The experiment builds separate gravity-free, contact-free MuJoCo cube models for nominal 0.05 kg and 15.0 kg masses and applies the same 0.30 N horizontal force for 0.25 s at a 0.002 s timestep.
- Acceleration is estimated from a quadratic fit to measured simulated position samples; the transparent baseline estimates mass as applied force divided by measured acceleration.
- Simulator ground-truth mass is read only after estimation and is used only to calculate evaluation error.
- Implementation status: COMMITTED. Execution status: NOT YET VERIFIED in Colab. No accuracy, latency, or successful-run claim is made.
- M4 remains IN PROGRESS. Next action: reopen the updated notebook in Colab, run the new experiment cells, and inspect the printed estimates and plot. Record any error without changing the evidence status.


### 2026-12-16 — CONTROLLED-FORCE MASS-ESTIMATION EXPERIMENT EXECUTED IN COLAB
- Founder uploaded the executed `metis_first_demo.ipynb`; inspected the notebook cells and saved outputs directly.
- The notebook reports MuJoCo 3.17.0 and NumPy 2.4.6. The original two-cube baseline remains present with a 0.002 s timestep and 1,000 simulation steps (2.0 simulated seconds).
- The controlled-force experiment reports a 0.30 N force applied for 0.25 s at a 0.002 s timestep.
- Light cube: estimated mass 0.050000 kg; simulator ground truth 0.050000 kg; fitted acceleration 6.000000 m/s²; reported relative error 0.000000%.
- Heavy cube: estimated mass 15.000000 kg; simulator ground truth 15.000000 kg; fitted acceleration 0.020000 m/s²; reported relative error 0.000000%.
- The estimator uses the applied force and acceleration fitted from simulated position samples; simulator mass is read after estimation for evaluation. This is an idealized, gravity-free, contact-free, noiseless simulation using a known applied force.
- Evidence supports execution of the idealized mass-estimation baseline in the uploaded notebook. It does not establish vision-only inference, robustness to sensor noise/friction/contact, 50 ms end-to-end latency, transfer across robots, or real-world performance. Zero reported error in this controlled setup must not be generalized.
- M4 remains PARTIALLY EXECUTED / IN PROGRESS; the broader reproducible demonstration and robustness work are not complete. Planning tracker remains 3/7; no milestone is promoted to fully validated.
- Next action: add controlled measurement noise and then introduce friction/contact or other disturbances; report error across repeated trials and preserve failures as evidence.


### 2026-12-16 — METIS EXPERIMENT 2 IMPLEMENTED: NOISY POSITION MEASUREMENTS
- Added a new experiment section to `notebooks/metis_first_demo.ipynb` on `main` after the executed Experiment 1 cells.
- Experiment 2 evaluates the same force/acceleration mass-estimation baseline under controlled zero-mean Gaussian noise added to simulated x-position measurements.
- Configuration: position-noise standard deviations of 0, 1e-6, 1e-5, and 5e-5 metres; 30 trials per noise level and per cube; fixed random seed 20261216; force, timestep, and duration inherit Experiment 1 settings (0.30 N, 0.002 s, 0.25 s).
- Reports valid-trial counts, median relative mass error, 90th-percentile relative mass error, invalid estimates, and error-distribution plots. Ground-truth mass is read only after each estimate for evaluation.
- Implementation status: COMMITTED. Execution status: NOT YET VERIFIED in Colab. No robustness result is claimed until the new cells are run and outputs inspected.
- Limitations: this is a simplified position-noise model, not a calibrated sensor model; force is known; the dynamics remain gravity-free and contact-free; no vision or real hardware is involved.
- M4 remains PARTIALLY EXECUTED / IN PROGRESS. Next action: run the updated notebook top-to-bottom in Colab and inspect the Experiment 2 summary and plot. Preserve invalid estimates and failures.


### 2026-12-16 — EXPERIMENT 2 EXECUTION CHECK: OUTPUTS NOT PRESENT IN GITHUB NOTEBOOK
- Founder reported running `Runtime → Run all` in Google Colab.
- Inspected the current `main` version of `notebooks/metis_first_demo.ipynb` after that report.
- Experiment 1 cells retain saved execution counts and outputs, including the idealized mass estimates of 0.050000 kg and 15.000000 kg.
- Experiment 2 cells (noise-trial summary and plot) have `execution_count: null` and empty output arrays in the GitHub copy inspected. Therefore the current GitHub notebook does not contain evidence that Experiment 2 completed, and no noise-robustness result can yet be recorded.
- This does not prove the Colab runtime failed; it means the executed Experiment 2 outputs have not been saved into the repository copy inspected. Possible cause: the Colab tab was not refreshed to the latest committed notebook or its executed state was not saved back to GitHub.
- Experiment 2 remains IMPLEMENTED / EXECUTION UNVERIFIED. Do not infer results from the code alone.
- Next action: open the current `main` notebook URL, confirm cells 12 and 13 execute (including the printed summary and plot), then save the executed notebook back to GitHub and re-check the committed file.


### 2026-12-16 — METIS EXPERIMENT 2 EXECUTED AND SAVED: GAUSSIAN POSITION-NOISE SWEEP
- Re-fetched the current `main` notebook after the prior execution check. The prior ledger entry correctly described the older repository snapshot; it is superseded by this entry.
- Current notebook cells 12 and 13 have execution counts 29 and 30. The summary cell contains a printed results table and invalid-estimate count; the plotting cell contains a saved two-panel figure.
- Configuration: 4 position-noise standard deviations (0, 1e-6, 1e-5, 5e-5 m); 30 trials per noise level for each of two cube masses; fixed seed 20261216. Total: 240 trials.
- All 240 trials produced valid positive fitted accelerations; invalid estimates: 0 / 240.
- Saved median / 90th-percentile absolute relative mass error:
  - 0 m noise — heavy cube: approximately 0% / 0%; light cube: approximately 0% / 0% (floating-point residuals only).
  - 1e-6 m noise — heavy: 0.1175% / 0.2321%; light: 0.000662% / 0.001118%.
  - 1e-5 m noise — heavy: 1.5773% / 2.7791%; light: 0.005380% / 0.013694%.
  - 5e-5 m noise — heavy: 7.5982% / 14.7771%; light: 0.023199% / 0.051792%.
- Interpretation: under this particular synthetic Gaussian position-noise model and fixed known-force setup, the heavier cube's estimate is substantially more sensitive to the same absolute position noise. The experiment demonstrates sensitivity in this simulator configuration, not general robustness.
- Limitations remain: idealized gravity-free/contact-free dynamics; known applied force; synthetic independent Gaussian position noise rather than calibrated camera/encoder/tactile sensor noise; no vision pipeline, friction/contact, hardware, cross-robot transfer, or end-to-end latency measurement. Do not claim the 50 ms target is met.
- The plotting cell emitted a Matplotlib deprecation warning: `boxplot(labels=...)` is renamed to `tick_labels` in Matplotlib 3.9. It did not prevent the saved plot output. Clean this warning in a later notebook maintenance pass.
- Evidence status: Experiment 2 EXECUTED / OUTPUTS SAVED in the current GitHub notebook. M4 remains PARTIALLY EXECUTED / IN PROGRESS; M5 and later milestones remain not started.
- Next engineering step: replace the simple position-noise-only test with a controlled dynamics perturbation (first friction/contact), retain repeated trials and failure counts, and compare estimation error without using simulator ground truth as estimator input.


### 2026-12-16 — EXPERIMENT 2 VERIFIED; PHYSICAL MEMORY ENGINE SELECTED AS NEXT RESEARCH DIRECTION
- Re-fetched the latest STATUS.md from main. The latest ledger confirms Experiment 2 was subsequently executed and saved; this supersedes the earlier entry that found empty outputs in the older repository snapshot.
- Verified recorded Experiment 2 configuration: 240 total trials, four synthetic Gaussian position-noise levels, 30 trials per level per cube, fixed seed 20261216; all trials yielded valid positive fitted accelerations.
- Recorded high-noise sensitivity: for the 15 kg cube at 5e-5 m position-noise standard deviation, the saved 90th-percentile absolute relative mass error is approximately 14.7771%. This result applies only to the stated idealized simulation and synthetic noise model.
- Reviewed the existing technical architecture and research hypotheses. Existing work already proposes active probing, uncertainty, prediction, and adaptation; simply renaming those components would not create differentiation.
- Added docs/PHYSICAL_MEMORY_ENGINE.md defining a proposed research direction: versioned, evidence-provenanced physical memory for objects/environments, prediction-residual change monitoring, stale-model detection, and evidence-driven recovery.
- Defined the falsifiable H-PME-1 hypothesis: monitored physical memory should reduce repeat-interaction cost at matched estimation error versus cold-start and blind-memory baselines, without unacceptable false-stale or missed-change rates.
- Set a 12-week target schedule (2026-12-17 to 2027-03-10) for prior-art review, memory implementation, repeated-session MuJoCo benchmark, change detection, baseline comparison, and reproducible demo. These are targets, not guarantees.
- No new algorithm, implementation, novelty, real-robot performance, 50 ms latency, customer demand, or commercial advantage is claimed by this specification.
- Next action: complete the prior-art review before implementing the memory engine; if the review shows the proposed gap is already adequately solved, revise the direction rather than claiming novelty.


### 2026-12-16 — FOUNDER DIRECTIVE: ACCELERATE TECHNICAL PROOF AND FUNDING READINESS
- Founder rejected the March 2027 timing as too slow for funding objectives.
- Reframed the execution plan: technical prototype development and funding-readiness preparation must run in parallel; the longer research programme must not delay initial evidence-backed conversations.
- Added docs/30_DAY_BUILD_AND_FUNDING_SPRINT.md with a 30-day target window from 2026-12-17 through 2027-01-15.
- Technical target: a narrow, reproducible Physical Memory Engine v0 with versioned evidence-linked estimates, repeated-session simulation, stale-model detection, and fair comparisons against cold-start and blind-memory baselines.
- Funding-readiness target: a one-page thesis, 8–10 slide deck, technical demo, prior-art comparison, milestone-based use-of-funds plan, risk register, and preparation for mentor/research-partner/potential-funder conversations.
- January 15 is a readiness review target, not a promise of financing. No funding, investor interest, valuation, customer demand, or commercial traction is claimed.
- Legal formation, securities, solicitation, contracts, and financial commitments require parent/guardian involvement and qualified professional advice because the founder is under 18.
- Next action: start the prior-art and competitor gap review on December 17, then implement the smallest testable memory engine. Daily progress must produce a committed artifact, measured result, or explicit blocker.


### 2026-12-16 — OPEN-SOURCE ACCELERATION REVIEW
- Inspected the METIS main-branch tree and confirmed the current scaffold: MuJoCo model/notebook, Python package modules, tests, experiment docs and the PME specification.
- Identified existing repositories to accelerate implementation rather than recreate infrastructure: robosuite (MIT; optional MuJoCo manipulation backend), MuJoCo Menagerie (robot MJCF models with per-model licenses), ManiSkill (Apache-2.0; later high-throughput simulation), LeRobot (Apache-2.0; later robot/data tooling), and Gymnasium (MIT; optional common environment API).
- Identified RoboMemArena as direct prior art in robotic-memory benchmarking, describing 26 manipulation tasks. This invalidates any broad claim that robotic memory itself is novel. METIS must test the narrower hypothesis of versioned physical-property estimates with evidence provenance, uncertainty, change monitoring, and reduced repeat-interaction cost.
- The inspected RoboMemArena repository tree did not expose a repository-root LICENSE. No RoboMemArena code, task files, assets, or datasets have been copied. Reuse is blocked pending explicit license and dataset-terms review.
- Added `docs/OPEN_SOURCE_ACCELERATION_PLAN.md` with the repository matrix, license gates, integration sequence, benchmark distinctions, engineering tickets and stop conditions.
- No third-party dependency has been installed, no external code has been imported, and no new simulation or test has been executed in this entry.
- Next engineering priority: implement the METIS-owned episode/memory interfaces and tests independently of simulator choice; then add robosuite as an optional backend only when the core PME test is stable.
- EGS, Ceres, and Clymene remain untouched.


### 2026-12-16 — FIRST METIS-OWNED PHYSICAL MEMORY IMPLEMENTATION COMMITTED
- Added `metis/memory/__init__.py`: standard-library-only, append-only versioned physical estimate store; JSON persistence with atomic file replacement; evidence episode IDs; operating-condition metadata; explicit memory statuses; and a transparent sigma-threshold residual change monitor.
- Added `tests/test_memory.py` covering save/reload, version history, provenance retention, missing-file behavior, evidence validation, and basic residual-monitor outcomes.
- Added `docs/OPEN_SOURCE_ACCELERATION_PLAN.md` to document selected upstream projects, integration order, license review gates, and the distinction between RoboMemArena's general robotic-memory benchmark and METIS's narrower physical-property-memory hypothesis.
- Verified by fetching the committed source files back from GitHub main. **The new tests have been written but have not yet been executed.** No passing test result is claimed.
- No third-party source code or datasets were copied into METIS. robosuite / ManiSkill / LeRobot remain optional future integrations; RoboMemArena is prior-art reference only until its repository and dataset licensing are confirmed. Menagerie model licenses must be checked individually.
- Next action: execute the new tests in Colab or a local Python environment, fix any failures, then build a repeated-session simulation harness that compares cold-start, blind-memory, and METIS memory at matched error.


### 2026-12-16 — PME V0.3 BENCHMARKS AND ROBOSUITE SIMULATOR INTEGRATION VERIFIED
- Implemented and committed a METIS-owned versioned physical-memory store with JSON persistence, estimate version history, evidence episode IDs, operating-condition metadata, explicit lifecycle states (PROVISIONAL / CURRENT / STALE / INSUFFICIENT_EVIDENCE), and a normalized residual change monitor.
- Added adaptive sequential validation: up to five validation probes; target relative validation uncertainty of 5%; uncertain records are marked INSUFFICIENT_EVIDENCE rather than silently reused.
- Latest GitHub Actions verification: [run 49963217727](https://github.com/bio-ctrl/metis.ai/actions/runs/49963217727). Python 3.11.18 / pytest 9.2.0: **17 passed in 0.50 seconds**. Both default-noise and high-noise benchmark commands completed and their JSON artifacts were uploaded.
- **Repeated-session benchmark v0.3, 30 sequences per noise level:** at position noise σ=1e-5 m, METIS used 8.0 simulated probe episodes per four sessions versus 12.0 for cold-start; mean absolute relative error was 1.086% versus 0.947%, and all 120 session observations for each method were within the 5% error threshold. Blind memory used 3.0 probes but had 17.18% mean error and failed after the scripted +50% mass change.
- **High-noise sensitivity, σ=5e-5 m:** change detection found 30/30 scripted changes with zero false-stale events across 60 unchanged checks, but 30 of 90 reuse sessions ended INSUFFICIENT_EVIDENCE. METIS averaged 15.6 simulated probes per four sessions and 5.817% mean error, versus cold-start's 12.0 probes and 4.876% mean error. Therefore the interaction-cost hypothesis is supported only at the lower tested noise level; it is not supported at the higher noise level. This negative result is retained.
- Current benchmark code commit: `a3077a09906203447130a00a7957276abc5c56ca`. Current evidence summary and raw outputs: `experiments/REPEATED_SESSION_V0_3_REPORT.md` and `experiments/REPEATED_SESSION_V0_3_RESULTS.json`. The prior v0.1 report and JSON are preserved but explicitly marked historical.
- Added optional robosuite 1.5.2 integration. The first smoke run failed because MuJoCo 3.17.0 was incompatible with robosuite 1.5.2's upstream dependency constraint (`mujoco>=3.3,<3.10`). The optional `robotics` extra was pinned to that supported range; the corrected smoke test passed in [run 49963193895](https://github.com/bio-ctrl/metis.ai/actions/runs/49963193895) with MuJoCo 3.9.0.
- Actual CI smoke result: headless robosuite Panda / Lift simulation reset and completed one zero-action step; each observation contained 120 numeric fields and reward was finite. This is simulator integration only—not a physical robot test, hardware driver, sim-to-real transfer, or control safety certification.
- Updated `docs/OPEN_SOURCE_ACCELERATION_PLAN.md`, `README.md`, and prior report labeling. No external third-party code or dataset was copied into METIS. RoboMemArena remains prior-art reference only pending explicit license verification; Menagerie robot models require per-model license checks.
- **Evidence boundaries remain:** no real robot arm has been tested; no camera or tactile inference, friction/stiction or contact benchmark, physical sensor calibration, two-platform physical transfer, measured 50 ms end-to-end latency, customer traction, patent, or funding is claimed.
- Next technical priority: strengthen high-noise validation efficiency, then add friction/contact dynamics and a second simulated embodiment with held-out conditions before considering physical robot experiments.
- EGS, Ceres, and Clymene remain untouched.


### 2026-12-16 — PME V0.4 ADAPTIVE PROBING, RECOVERY LOOP, FRICTION SURROGATE, AND TWO-ARM SIMULATION SMOKE
- Replaced fixed 250 ms repeated probes with adaptive observation-window design in `metis/benchmarks/repeated_session.py`. The selector evaluates candidate durations {0.25, 0.50, 0.75, 1.00} s using the calibrated injected position-noise model, a declared 25 kg operating-envelope upper bound, and a 5% relative mass-uncertainty target. It selects the shortest qualifying window; if none qualifies it fails explicitly rather than silently accepting low-confidence memory.
- Propagated quadratic OLS coefficient covariance to acceleration and mass uncertainty: `Sigma_beta = sigma_x^2 (X.T X)^-1`, `sigma_a = 2 sqrt(Sigma_beta[0,0])`, `sigma_m = |F/a^2| sigma_a`. In the high-noise configuration, the 25 kg envelope predicts about 15.69% relative standard uncertainty at 250 ms and 2.80% at 500 ms; the selector therefore selects 500 ms at sigma=5e-5 m. The actual 22.5 kg measurement's propagated 500 ms standard uncertainty is about 2.52%.
- **Latest complete verification:** [GitHub Actions run 49967602283](https://github.com/bio-ctrl/metis.ai/actions/runs/49967602283). Pytest: **36 passed in 0.44 seconds**. The robosuite smoke job also passed. The package-export-only commits after this verification are queued for an additional CI run.
- **PME v0.4 benchmark, 30 repeated four-session sequences at each noise level:** at sigma=1e-5 m, METIS used 4 probe episodes / 1.0 simulated probe second versus cold-start's 12 episodes / 3.0 seconds; mean absolute relative error 1.603% versus 0.960%; 117/120 versus 120/120 observations within 5%. At sigma=5e-5 m, METIS used 4 episodes / 2.0 seconds versus cold-start's 12 episodes / 3.0 seconds; mean absolute relative error 1.587% versus 5.284%; 119/120 versus 66/120 observations within 5%.
- High-noise change monitor detected **30/30** scripted +50% mass changes, with **1 false-stale event across 60 unchanged checks** (1.67%). It therefore did not eliminate false alarms. It reduced the former high-noise INSUFFICIENT_EVIDENCE bottleneck in this specific benchmark: selected observation duration meets the modelled 5% uncertainty target and all 120 METIS session observations had a stored current estimate in the run. Thirty trials are not a production reliability sample.
- Added `metis/recovery/loop.py`: simulation-only anomaly-triggered recovery state machine. It reacts to normalized residual, slip and contact-spike signals; marks previous estimates STALE; requests a bounded simulated probe; rejects non-simulation/unsafe/invalid evidence; fuses repeat evidence by inverse-variance weighting; requests another probe if uncertainty remains high and retry budget permits; appends a new CURRENT version when target uncertainty is met; otherwise fails closed as INSUFFICIENT_EVIDENCE or HUMAN_REVIEW_REQUIRED. `READY_FOR_REPLAN` is a planning recommendation only: `actuation_authorized=False` always, and hardware execution mode is explicitly rejected. No autonomous physical-arm actuation is implemented.
- Added `metis/contact/friction.py`, a transparent 1D Coulomb stick-slip surrogate with separate static/kinetic coefficients, breakaway transition and re-sticking tests. This is a simplified unit-test model, not a validated robot contact model. Five friction tests pass in the 36-test suite.
- Extended optional robosuite adapter to Lift and Stack tasks with configurable three-component MuJoCo table-friction profiles. CI smoke ran robosuite 1.5.2 / MuJoCo 3.9.0 with Panda and UR5e in four scenarios: Panda-Lift (4 contact pairs after step), UR5e-Lift (12), Panda-Stack (8), UR5e-Stack (16). Observations yielded 120, 126, 146 and 152 numeric fields respectively. Two table-friction profiles were configured. This was a headless zero-action environment smoke test—not a successful grasp, lift, stack, payload adaptation, or slip-recovery demonstration. MuJoCo's three-component Coulomb table friction does not represent independently measured static and kinetic coefficients.
- Added `docs/PME_V0_4_ADAPTIVE_PROBE_AND_RECOVERY.md` and `experiments/PME_V0_4_RESULTS.json`; refreshed README and open-source acceleration notes. No third-party source code or benchmark data was copied into METIS. robosuite remains an optional dependency.
- **Not yet demonstrated:** physical Panda/UR5e hardware, camera/tactile inference, real friction/stiction identification, contact-change recovery in a dynamic arm manipulation trial, a split-screen baseline-versus-METIS manipulation demo, physical robot clip, two-platform physical transfer, or <50 ms end-to-end latency.
- Next technical gate: create a controlled simulation manipulation experiment that changes payload and table friction during a run, measures object slip and contact residuals, and compares baseline versus METIS from identical initial conditions. Keep the hardware boundary fail-closed until an appropriately supervised lab integration and robot-specific safety case exist.
- EGS, Ceres, and Clymene remain untouched.


### 2026-12-16 — AUTOMATIC SIMULATION RECOVERY ORCHESTRATION VERIFIED END-TO-END
- Extended `SimulationRecoveryLoop` with `recover(event, probe_provider)`: the method assesses a simulation anomaly, marks the stored estimate STALE, calls a supplied simulator-probe callback, accepts and validates its result, fuses evidence, retries automatically within the configured attempt budget when uncertainty remains too high, and returns a replan recommendation only after a CURRENT estimate is established.
- The orchestration method fails closed if the simulator callback raises or returns an unsupported result. Hardware mode remains explicitly rejected. The loop contains no actuator API and every response retains `actuation_authorized=False`; READY_FOR_REPLAN is not permission to move a robot.
- Added end-to-end tests for automatic anomaly-to-reprobe-to-replan, automatic retry after an imprecise first probe, and simulator callback failure. Latest verification: [GitHub Actions run 49967981889](https://github.com/bio-ctrl/metis.ai/actions/runs/49967981889), full workflow conclusion SUCCESS: **39 tests passed in 0.58 seconds**, benchmark commands completed, benchmark artifacts uploaded, and the separate Panda/UR5e robosuite smoke job passed.
- Updated the v0.4 evidence report and machine-readable result summary to the latest verification run.
- This completes a simulation-only automatic recovery prototype. It does not command hardware or establish drop prevention, crush prevention, safe physical recovery, successful grasping, or real-time autonomous robot behavior.
- Next engineering priority remains a real manipulation benchmark in simulation: change payload or friction mid-task, measure actual slip and contact-force residuals, and compare an unchanged baseline controller against METIS from identical initial conditions. The current multi-arm smoke test executes zero-action steps only and is not that demonstration.
- No physical robot clip, advisor appointment, pilot, funding, or customer commitment is claimed.
- EGS, Ceres, and Clymene remain untouched.


### 2026-12-16 — NEXT-SESSION CHECKPOINT: CLOSED-LOOP PANDA / UR5E MANIPULATION SHOWDOWN QUEUED FOR 2026-12-17
- **Checkpoint purpose:** preserve the exact starting queue for the next METIS work session. Resume when the user says **"hey start again"**. Start by rereading this file from `main` and checking the live branch head and latest Actions state before editing; this entry is a queue, not evidence that the queued work has been completed.
- **Verified starting point:** PME v0.4 adaptive probe-duration selection, the simulation-only `SimulationRecoveryLoop.recover(event, probe_provider)` orchestration, 1D Coulomb stick-slip surrogate, and optional robosuite Panda / UR5e Lift / Stack adapter are committed. Latest complete GitHub Actions run at checkpoint time: [49967981889](https://github.com/bio-ctrl/metis.ai/actions/runs/49967981889), conclusion SUCCESS; pytest **39 passed in 0.58 seconds**; default- and high-noise benchmark jobs completed with artifacts; separate robosuite smoke job passed. Existing robosuite smoke coverage is environment reset plus one zero-action step only.
- **1. Build the closed-loop robosuite manipulation showdown (Panda + UR5e):** implement an actual, scripted, closed-loop grasp-and-lift sequence for both simulated embodiments, moving beyond zero-action initialization. Introduce a controlled mid-task change to object payload/mass or the relevant surface-friction condition. Make the perturbation time and magnitude explicit and reproducible. Verify the task sequence and perturbation are actually executed; do not infer a successful grasp/lift from environment initialization, contact counts, or finite reward alone.
- **2. Run a fair head-to-head evaluation:** compare a documented baseline controller against the METIS controller integrated with `SimulationRecoveryLoop`. Use matched simulator versions, robot/task configurations, object geometry, initial states, random seeds, perturbation timing/magnitude, action limits, and trial budgets. Repeat across multiple seeds and report per-trial results plus aggregate statistics. Log at minimum: object slip distance, object displacement, peak contact-force magnitude, anomaly/recovery latency, number of re-probes, and final task success rate. Define every metric and its measurement frame/window before interpreting results. Record failed, interrupted, and invalid trials; never remove edge cases without documenting the exclusion rule. If a metric is unavailable from the simulator API, mark it unavailable rather than inventing a proxy without disclosure.
- **3. Generate the split-screen demo artifact with HUD telemetry:** render synchronized Baseline (left) and METIS (right) simulator footage from the evaluated scenario. The intended comparison is baseline degradation/slip versus METIS anomaly detection, memory transition to `STALE`, bounded simulation re-probe, updated estimate, and recovery/replan outcome. Overlay only values captured from the running simulation and controller logs: estimated mass/friction when genuinely estimated, uncertainty, memory lifecycle state, contact-force telemetry, event markers, and recovery latency. Clearly label ground truth separately from estimates. Do not storyboard or post-edit a failure/recovery that the run did not produce; retain reproducible source logs and the exact render command alongside the video.
- **4. Maintain strict evidence integrity:** append results, configuration, seeds, code commit, workflow run URL, artifacts, metric definitions, and all edge-case/failure notes to this append-only ledger after execution. Run relevant tests and the full GitHub Actions workflow; report the exact run conclusion and counts. Do not describe CI success as manipulation success. Update README / experiment documentation only after the evidence is available.
- **Execution order for the next session:** (a) reread repository state and confirm no unexpected main changes; (b) inspect robosuite task/control APIs and current recovery interfaces; (c) implement one reproducible single-arm closed-loop scenario and prove the perturbation/measurement path; (d) extend to the second embodiment; (e) integrate telemetry and the recovery-loop callback based on measured simulation observations; (f) run the matched baseline/METIS multi-seed evaluation; (g) render the split-screen artifact from those exact runs; (h) run tests/Actions and append the measured evidence.
- **Safety and scope boundary:** all queued control and recovery work remains simulator-only. No real robot connection, hardware driver, physical actuation, or unattended robot execution is in scope. A simulation re-probe and `READY_FOR_REPLAN` state do not constitute authorization to move physical hardware. Any future physical-arm work requires an appropriately supervised lab, robot-specific safety review, and independent safety controls.
- **Status at checkpoint:** queued, not started. No closed-loop grasp/lift showdown, fair baseline-versus-METIS trial dataset, synchronized split-screen video, or contact-force/slip recovery result is claimed yet.
- EGS, Ceres, and Clymene remain untouched.


### 2026-12-16/17 — CLOSED-LOOP ROBOSUITE LIFT SHOWDOWN EXECUTED; PANDA PATH VERIFIED, UR5E GRASP BLOCKER OPEN
- **Code checkpoint:** benchmark code at `d938c8ca485a33f3160c31b4bfc55dc05f3d1f4a` (main). Added `experiments/robosuite_manipulation_showdown.py`, reusable metric/validation helpers in `metis/benchmarks/manipulation_showdown.py`, tests in `tests/test_manipulation_showdown.py`, and a dedicated robotics CI sequence in `.github/workflows/tests.yml`. The workflow now runs the full unit suite in both environments, existing robosuite smoke scenarios, the paired benchmark, and uploads machine-readable trial results.
- **Latest full CI verification:** [GitHub Actions run 49970487205](https://github.com/bio-ctrl/metis.ai/actions/runs/49970487205), exact head commit `d938c8ca485a33f3160c31b4bfc55dc05f3d1f4a`, workflow conclusion **SUCCESS**. Standard pytest: **45 passed in 0.49 seconds**; standard repeated-session and high-noise benchmark commands passed; robotics environment pytest passed; four prior Panda/UR5e robosuite environment smoke scenarios passed; paired 12-trial manipulation script completed and its artifact uploaded. CI success verifies execution and tests, not that every manipulation trial succeeded.
- **Run artifact:** [`metis-robosuite-manipulation-showdown`](https://github.com/bio-ctrl/metis.ai/actions/runs/49970487205/artifacts/17079070045), artifact ID `17079070045`, containing `manipulation_showdown.json` with trial-level data. All 12 trials are retained: 3 seeds (11, 23, 37) × 2 controllers (Baseline, METIS) × 2 robot models (Panda, UR5e). Baseline and METIS are paired by robot and explicit simulator seed; the benchmark validates equality of initial cube and EEF positions to an absolute tolerance of 1e-8 m.
- **Scenario and perturbation:** robosuite `Lift`, 20 Hz control. The cube body's MuJoCo mass and inertia were both multiplied by **4.0×**, and only after the simulator's grasp predicate returned true. Therefore Panda trials experienced the mid-grasp payload shift; UR5e trials did not, because no UR5e grasp was acquired. **No friction perturbation was implemented in this run.**
- **Panda results (3 trials per method):**
  - Baseline: grasp acquisition **3/3**; payload perturbation applied **3/3**; Lift task success **2/3 (66.7%)**; mean relative-pose slip **0.0532424195 m**; mean final cube displacement from reset pose **0.1001029436 m**; mean peak cube-contact force **11.7046927 N**; recovery **0 steps / 0 s**.
  - METIS: grasp acquisition **3/3**; payload perturbation applied **3/3**; Lift task success **2/3 (66.7%)**; mean relative-pose slip **0.0530779500 m**; mean final cube displacement **0.0975547198 m**; mean peak cube-contact force **12.8562709 N**; one bounded simulator re-probe per trial, **10 simulation steps / 0.50 simulated seconds** on average. The loop detected the scripted mass change, marked the prior memory stale, used the simulator model as an oracle-backed probe source, and stored the updated mass estimate before the slower mass-ratio-scaled lift path.
  - Seed-level outcomes: both methods succeeded for seeds 11 and 23; both methods failed the terminal Lift success predicate for seed 37. Seed 37 remains included in all aggregates.
  - **Interpretation:** no task-success-rate improvement over Baseline was measured (both 2/3). METIS mean slip was lower by about 0.0001645 m and final displacement lower by about 0.0025482 m, while mean peak cube-contact force was higher by about 1.1516 N and the re-probe added 0.50 s simulated time. With only three paired seeds, these are descriptive observations, not evidence of a statistically reliable performance advantage.
- **UR5e results (3 trials per method):**
  - Baseline: grasp acquisition **0/3**; perturbation **0/3**; task success **0/3**; mean slip recorded as **0 m** because no grasp transform was established; mean cube displacement **0.0101077554 m**; mean peak cube-contact force **0.8886057 N**; recovery **0 steps / 0 s**.
  - METIS: same **0/3** grasp, perturbation, and task success; same no-grasp slip/displacement/contact result; recovery never triggered.
  - The UR5e EEF converged to the commanded grasp waypoint with a measured position error of approximately **0.127–0.168 mm**, but the per-trial MuJoCo contact list after closing contained only table–cube contact pairs and no Robotiq finger/cube contacts. Thus the failed grasp is not explained by EEF position error alone; Robotiq finger placement/orientation/contact geometry remains unresolved. The all-scene peak contact force (about 159.46 N) is dominated by non-cube contacts and must not be reported as cube grasp force; the cube-specific peak is about 0.889 N.
  - The world-frame OSC input setting and diagnostic capture of EEF quaternion/contact geom names did not resolve or conceal this failure. UR5e is **not** considered a completed manipulation result; its rows are retained as failed trials.
- **Metric definitions and evidence limits:** slip is maximum drift in the cube-to-EEF relative position from its captured post-grasp reference during lift and terminal hold; displacement is Euclidean final-to-reset cube-center displacement; peak force is MuJoCo contact-pair wrench magnitude, with cube-involving contacts reported separately from whole-scene contacts; task success is robosuite's Lift success predicate after a 10-step terminal hold; recovery latency is probe simulation steps divided by 20 Hz, not wall-clock or physical latency. These are simulator quantities, not calibrated physical sensor values.
- **Recovery provenance:** the METIS probe reads the MuJoCo model's post-perturbation cube mass with an assumed 1% standard deviation. This is explicitly **oracle-backed simulation orchestration**, not vision, tactile, force-sensor, or real-world mass inference. The action scaling is a simple simulated Cartesian policy adjustment based on updated mass ratio, not a validated robot safety or force-control policy.
- **Iteration history retained:** [run 49969157963](https://github.com/bio-ctrl/metis.ai/actions/runs/49969157963) failed at test collection because the new test imported the experiment script as a module; helpers were moved into the installable benchmark package. [Run 49969340236](https://github.com/bio-ctrl/metis.ai/actions/runs/49969340236) passed standard tests but first exposed a MuJoCo wrapper mismatch in contact-force telemetry. [Run 49969497618](https://github.com/bio-ctrl/metis.ai/actions/runs/49969497618) ran the script but all 12 trials failed to grasp because the first version had reversed gripper open/close polarity; this was corrected to the robosuite convention (-1 open, +1 close). The later successful CI runs and retained artifacts supersede those execution defects without deleting the failure history.
- **Not yet delivered:** no friction-shift manipulation run; no successful UR5e grasp/lift; no sensor-driven slip-to-recovery wiring; no statistically powered comparison; no split-screen video/HUD artifact; no real robot or university lab experiment; no sim-to-real evidence; no calibrated physical force readings; no physical safety certification; no hardware driver or physical actuation. The current Panda benchmark is a working narrow simulation experiment, not a broad robot capability demonstration.
- **Next technical gate:** resolve UR5e Robotiq finger-to-cube geometry with a documented, robot-model-specific grasp configuration and contact validation, without substituting another gripper or changing conditions solely to force success. Then rerun paired baseline/METIS trials with the same seeds and payload perturbation. After both arm grasp paths work, extend to a separately identified friction shift and only then consider synchronized split-screen telemetry rendering.
- All work remains simulation-only. `actuation_authorized=False`; no physical robot is connected. EGS, Ceres, and Clymene remain untouched.


### 2026-12-16/17 — CONTACT-RESIDUAL PROVENANCE FIX AND UR5E ORIENTATION ITERATION VERIFIED; UR5E BLOCKER REMAINS

- **Scope:** METIS repository only. No edits to EGS, Ceres, or Clymene. All manipulation work remains robosuite 1.5.2 / MuJoCo simulation-only; no physical robot is connected and `actuation_authorized=False`.
- **Latest code commit:** `c6505d6d9603acac14497dc50d9446137b735e2b`.
- **Latest complete GitHub Actions verification:** [run 49974116434](https://github.com/bio-ctrl/metis.ai/actions/runs/49974116434) — SUCCESS. Standard pytest: **53 passed in 0.42 s**. Robotics-environment pytest: **53 passed in 0.62 s**. All four Panda/UR5e robosuite smoke cases passed. The 12-trial paired manipulation experiment completed and its artifact uploaded.
- **Result artifact:** [metis-robosuite-manipulation-showdown, artifact 17079951413](https://github.com/bio-ctrl/metis.ai/actions/runs/49974116434/artifacts/17079951413). Repeated-session benchmark artifact: [17078409613](https://github.com/bio-ctrl/metis.ai/actions/runs/49974116434/artifacts/17078409613).

#### Matched Panda results (3 seeds per controller)

- The same 4× cube payload increase and cube sliding-friction intervention (MuJoCo coefficient **1.0 → 0.08**) were applied after confirmed grasp in **3/3** Baseline trials and **3/3** METIS trials.
- Baseline: grasp **3/3**; Lift success **3/3**; mean slip **0.001325876 m (1.326 mm)**; mean final cube displacement **0.142348380 m**; mean peak cube-contact force **8.806398 N**; recovery **0 steps / 0 simulated seconds**.
- METIS: grasp **3/3**; Lift success **3/3**; mean slip **0.001325876 m (1.326 mm)**; mean final cube displacement **0.142348380 m**; mean peak cube-contact force **8.806398 N**; recovery **0 steps / 0 simulated seconds**.
- The pre/post contact-friction-utilization ratios were respectively **0.495734 → 0.510956** (seed 11), **0.107644 → 0.093351** (seed 23), and **0.061878 → 0.080419** (seed 37). None crossed the configured recovery trigger. METIS correctly retained CURRENT memory without probing, but it did not adapt its lift policy in these trials. The controllers therefore tied on all reported Panda aggregate outcomes.
- **Interpretation:** the combined payload-plus-low-friction perturbation did not make the baseline fail. It verifies the matched simulator intervention and telemetry path, not a Baseline-versus-METIS performance advantage.

#### Matched UR5e results (3 seeds per controller)

- Baseline: grasp **0/3**; perturbation applied **0/3**; Lift success **0/3**.
- METIS: grasp **0/3**; perturbation applied **0/3**; Lift success **0/3**.
- All six UR5e trials retained only table–cube contact pairs after close; no Robotiq fingerpad-to-cube contact was observed. Mean final cube displacement was **0.018432181 m**, which is not a lift and is retained as failed-trial motion. Mean peak cube-contact force was **0.945769 N**; mean whole-scene contact force peak was **160.060450 N** and is not a grasp-force measurement.
- The live finger-pad collision geometry midpoint is now used as the Cartesian target reference, and the gripper grip_site remains logged separately. UR5e receives a geometry-derived pre-grasp orientation alignment using the left/right pad separation axis and long local pad axes. Increasing the settling sequence from 8 to 40 small OSC increments reduced but did not resolve the orientation residual: final error remained **2.335–2.346 rad**. The commanded alignment is therefore **not validated and does not fix UR5e grasping**. This remains an open robot-model/controller-frame integration blocker.
- A previous attempt at the same orientation helper had a finger-name matching defect (the arm prefix `right` was mistaken for the right-hand pad). That CI run, [49973330997](https://github.com/bio-ctrl/metis.ai/actions/runs/49973330997), failed with **51 passed / 2 failed**. The matcher was corrected to distinguish `left_fingerpad` and `right_fingerpad`; the latest complete run now passes all 53 tests. Failure history is preserved.

#### Recovery measurement provenance correction

- The earlier benchmark initialized memory with the cube material-friction coefficient and fused it with a tangential/normal contact-wrench ratio. Those values are not the same physical quantity; results from that version must not be used as evidence of valid parameter fusion.
- The latest code now initializes and updates the same parameter, `contact_friction_utilization`, from pre- and post-intervention fingerpad/cube contact-wrench ratios. The material coefficient remains separately reported as `friction_before` / `friction_after`. If the pre-intervention contact measurement is unavailable, METIS fails closed with INSUFFICIENT_EVIDENCE instead of substituting the material coefficient.
- The bounded probe remains **0.10 simulated seconds** (two controller steps at 20 Hz) when triggered. In the latest Panda run, no anomaly crossed the recovery trigger, so a 0.10 s recovery was **not** exercised. Do not claim a verified recovery-latency improvement from this run.

#### Current delivery status and next gates

- **Delivered:** live finger-pad midpoint targeting; logged UR5e pad axes/alignment residual; combined payload-plus-friction simulator intervention; matched Baseline/METIS trials; contact-force, slip, displacement, recovery-step, and success metrics; same-quantity contact-utilization memory; 53-test CI and robosuite smoke verification.
- **Not delivered:** successful UR5e grasp/lift; an orientation correction that converges; a stress condition under which Baseline fails and METIS succeeds; a calibrated force-limited or deformable/fragile-object damage model; validated mass inference; a METIS recovery event on the latest Panda trials; split-screen/HUD demo; real-robot, sim-to-real, or safety-certification evidence.
- **Next technical gate:** inspect the UR5e Robotiq85 composed controller/gripper frames and actual live opening/extension axes; determine why OSC alignment leaves >2.3 rad residual before changing more quaternions or force gains. Add explicit pre/post axis telemetry and prove fingerpad/cube contacts before running payload/friction perturbations. Separately calibrate a simulator-only fragile-object or limited-gripper-effort stress model before claiming the baseline-break requirement.
- The benchmark is a narrow simulator experiment. Failed grasps remain in denominators. No physical actuation or unattended hardware operation is authorized or claimed.


### 2026-12-17 — DUNA ROBOTICS REBRAND AND PYTHON PACKAGE MIGRATION

- Project identity changes from METIS to **Duna Robotics**; the flagship product name is **Duna Physical Memory Engine** and the Python package is `duna`.
- This entry is additive. All earlier dated METIS milestones, experiment attributions, run URLs, commit URLs, metrics, failures, and evidence limitations remain preserved verbatim.
- The package migration is implemented on `rebrand/duna-robotics`; `main` is not modified by this branch.
- Historical experiment JSON keys and established controller/result labels such as `metis_memory` and `METIS` remain unchanged where they are part of existing result schemas.
- GitHub repository metadata was observed as `bio-ctrl/duna` on 2026-12-17, before this migration PR was merged. The migration does not rename the GitHub repository; its current canonical identity is recorded as observed.
- **Validated code commit:** `e45fffb4ea319a58b43c81e01116cf87bc208aba`.
- **Final CI:** [GitHub Actions run 50154556065](https://github.com/bio-ctrl/duna/actions/runs/50154556065) — both jobs SUCCESS.
- **Package/import checks:** `import duna` passed; `importlib.util.find_spec("metis") is None`; `compileall` passed.
- **Ruff:** `ruff check duna experiments tests` passed with only F401/F821 enabled. The first run found one unused import (F401), which was removed without reformatting unrelated code or changing logic.
- **Pytest:** standard environment **53 passed in 0.53s**; robotics environment **53 passed in 0.78s**.
- **Benchmarks and robotics checks:** both repeated-session noise configurations passed; robosuite smoke and paired Panda/UR5e showdown completed. Artifacts: [repeated-session](https://github.com/bio-ctrl/duna/actions/runs/50154556065/artifacts/17162578487) and [manipulation showdown](https://github.com/bio-ctrl/duna/actions/runs/50154556065/artifacts/17162359570).
- **Invariant audit:** lifecycle values remain PROVISIONAL / CURRENT / STALE / INSUFFICIENT_EVIDENCE; recovery authorization remains fail-closed with `actuation_authorized=False`; units, provenance, and control logic were not intentionally changed.
- **Validation status: COMPLETE for the migration branch.** PR #1 remains draft/open and unmerged; repository `main` remains unchanged.

---

## Duna Robotics experiment ledger migration

The following Duna-specific entries are appended verbatim from the prior Panda experiment branch. The preceding METIS-era history is retained byte-for-byte; no prior records are removed or rewritten.

### 2026-12-17 — PANDA CONSTRAINED-GRIP SHOWDOWN IMPLEMENTATION (VALIDATION PENDING)

- **Scope:** Duna repository only. This experiment is Panda / robosuite Lift simulation-only. No physical robot is connected; `actuation_authorized=False` remains invariant. EGS, Ceres, and Clymene remain untouched.
- **Branch:** `exp/panda-constrained-grip-showdown`, created from the merged Duna `main` commit `35c94cb329e5228a54a7a3bc6335c52818bc67a5`.
- **Rebrand history:** PR #1 was merged by the repository owner; Duna Robotics and the `duna` package are now on `main`. Earlier ledger statements about PR #1 being open/unmerged are historical snapshots and are not rewritten.
- **Implementation commit before this ledger update:** `a9bf429238372f95d1f0b51c4dadc6146fdd8f89`.
- **Controller policy correction:** added `utilization_adjusted_lift_fraction` using `ratio = friction_proxy_before / max(friction_estimate_after, 1e-6)`. Unit tests check that higher measured contact-friction utilization strictly reduces the resulting lift-action fraction and that invalid evidence is rejected.
- **Mid-lift perturbation:** the matched Panda trials first ascend to a measured 40 mm finger-pad-midpoint checkpoint. Only then does the experiment apply the 4.0x cube mass/inertia change, require the configured default cube mass to yield exactly 0.20 kg, set cube sliding friction to 0.08, and cap each of the two force-limited Panda finger actuators at the candidate symmetric force range (±14 N, then ±12 N and ±10 N only if needed). Original actuator force ranges and actuator names are logged.
- **Recovery provenance:** Duna uses the same dimensionless finger-pad/cube contact-wrench utilization proxy before and after intervention. The bounded 0.10 s / 5% simulated probe must retain contact, yield finite samples, and remain within a declared 3x-slip-trigger envelope before evidence can be accepted. The probe records that the prior memory was `STALE`; insufficient or unsafe evidence remains fail-closed.
- **Seed separation:** calibration uses seeds `101, 103, 107`; held-out evaluation reserves seeds `11, 23, 37`. Calibration selects the first candidate cap meeting the predeclared baseline-failure / Duna-recovery gate. Held-out evaluation is skipped, not force-fit, if no candidate qualifies.
- **Execution status at this entry:** **PENDING**. Calibration, held-out evaluation, pytest, and GitHub Actions have not yet been run for this branch. No success rate, recovery result, or trial metric is claimed in this entry. The eventual artifact is designed to retain full per-seed records, including failures and skipped perturbations.
- **Historical records:** this entry is additive. Prior METIS results, metrics, limitations, and run links remain unchanged.



### 2026-12-17 — PANDA CONSTRAINED-GRIP CALIBRATION AND HELD-OUT DIAGNOSTIC COMPLETED; BASELINE-BREAK NOT ACHIEVED

- **Scope and safety:** Panda / robosuite Lift simulation only. No physical robot or hardware path exists. Every output row retains `actuation_authorized=False`; the recovery loop remains fail-closed. EGS, Ceres, and Clymene were not touched.
- **Branch and review:** `exp/panda-constrained-grip-showdown`, based on `main` commit `35c94cb329e5228a54a7a3bc6335c52818bc67a5`. Implementation head for this run: `15137a21e6628da6b1d6b1ec82142714d2eacb47`. Draft PR #2: https://github.com/bio-ctrl/duna/pull/2. The branch is open and unmerged; `main` still points to `35c94cb329e5228a54a7a3bc6335c52818bc67a5`.
- **Code and tests:** corrected utilization-to-action mapping is `ratio = friction_proxy_before / max(friction_estimate_after, 1e-6)`; tests check that a higher utilization index strictly reduces the returned lift-action fraction and that invalid/non-finite evidence is rejected. The paired validator now matches the `Duna` method label. Added a Panda-only calibrated experiment, seed-separated calibration/evaluation runner, force-cap checks, intervention telemetry, actual per-contact friction logging, and fail-closed static contact probe.
- **Physical-model setup:** the stock robosuite Lift cube mass is seed-dependent (observed approximately 0.073–0.076 kg), so both matched methods normalize the cube's mass and inertia proportionally to 0.05 kg before grasping. At the checkpoint, the measured finger-pad midpoint rose 0.0376316–0.0376692 m (37.632–37.669 mm; accepted within the explicit 40 mm ±5 mm checkpoint window). The experiment then set mass/inertia to 0.20 kg (4×), configured cube sliding friction to 0.08, raised cube collision-geometry friction priority so the cube coefficient would govern contact mixing, and capped each of the two Panda finger actuators symmetrically at ±14 N, ±12 N, or ±10 N. Original model mass, normalization factor, actuator identities/ranges, geometry priorities, and per-contact effective friction values are retained in the artifact. The artifact records actual contact friction values per pair (typically 0.08; some held-out contacts were 0.0774783).
- **Why the first experiments were invalid or uninformative:** the first attempt's strict 0.05 kg precondition failed against the stock robosuite cube mass, so no intended mass/force intervention was applied. After normalizing mass, equal-priority MuJoCo friction mixing masked the cube's 0.08 value because higher-friction finger pads could dominate; this was corrected by setting cube geom priority and checking live `contact.friction[0]`. A subsequent shared post-intervention diagnostic ascent let the cube slip before Duna could evaluate the change; that ascent was removed. The recovery decision now occurs immediately after the perturbation, post-change slip is measured from a fresh checkpoint reference, and the bounded 0.10 s probe is a static hold rather than an additional upward motion.
- **Probe and memory semantics:** Duna stores a normalized pre-change contact-susceptibility reference of 1.0 and updates it from the inverse of sampled finger-pad/cube tangential-to-normal MuJoCo contact-wrench ratio. This is a derived dimensionless susceptibility index, not a material friction coefficient or calibrated physical sensor reading. The probe uses two simulation steps (0.10 s), retains the close command, and does not command further upward displacement. Evidence is accepted only with finite continuing-contact samples and post-change slip within the 9 mm declared envelope. Accepted measurements move memory `STALE → CURRENT` and loop state to `READY_FOR_REPLAN`; unsafe/insufficient measurements retain `STALE` and return `HUMAN_REVIEW_REQUIRED`. The returned replan recommendation never authorizes actuation.
- **Calibration conclusion:** calibration seeds were `101, 103, 107`; held-out seeds `11, 23, 37` were not used for tuning. All candidates were run in the declared order:
  - ±14 N: Baseline **0/3** successes; Duna **1/3** successes and accepted recovery.
  - ±12 N: Baseline **0/3**; Duna **0/3**.
  - ±10 N: Baseline **0/3**; Duna **0/3**.
  - The predeclared calibration gate required Baseline ≤1/3 and Duna 3/3 with accepted `READY_FOR_REPLAN` / `CURRENT` evidence on every seed. **No candidate passed.**
- **Held-out diagnostic conclusion:** to complete the requested independent-seed check without selecting a cap based on held-out outcomes, the predeclared primary cap ±14 N was run on seeds `11, 23, 37` and explicitly labelled diagnostic / non-confirmatory because calibration failed. Baseline task success was **0/3** and Duna task success was **0/3**. Duna did accept the probe and update memory on seeds 23 and 37 (2/3), but neither completed the lift; seed 11 failed closed and remained `STALE`. Therefore this run demonstrates a baseline-breaking condition but **does not demonstrate Duna recovery or a success-rate advantage**.
- **CI:** [GitHub Actions run 50160880695](https://github.com/bio-ctrl/duna/actions/runs/50160880695) — both `pytest` and `robosuite-smoke` jobs **SUCCESS**. Standard pytest: **55 passed in 0.62 s**. Robotics-environment pytest: **55 passed in 0.71 s**. `ruff check duna experiments tests`, package compilation, Duna import/legacy-absence checks, repeated-session benchmarks, robosuite environment smoke scenarios, calibration, held-out diagnostic, and artifact upload all completed successfully. CI success means the workflow ran, not that manipulation succeeded.
- **Complete machine-readable per-trial records:** [run 50160880695 manipulation artifact 17166417149](https://github.com/bio-ctrl/duna/actions/runs/50160880695/artifacts/17166417149). The artifact preserves every original trial-record field for all 18 calibration rows (3 candidate force caps × 3 seeds × 2 methods) and all 6 held-out diagnostic rows, including failures, missed recovery, lifecycle states, force/friction telemetry, and action fractions. The compact tables below reproduce the exact selected per-seed values from those records; `failure_reason=None` is retained for Baseline task failures exactly as emitted by the experiment (the task-success predicate is false).
- **Calibration rows — all seeds and both methods (values copied from artifact):**

| Cap (N/finger) | Seed | Method | Task success | Checkpoint (m) | Post-change max slip (m) | Raw contact ratio before → event | Inverse ratio at event → probe estimate | Probe calls / steps / s | Loop state | Memory during → after | Probe safe | Lift fraction | failure_reason |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|
| 14 | 101 | Baseline | false | 0.03763851616728919 | 0.13442061614721784 | 0.72004350291335 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 14 | 101 | Duna | false | 0.03763851616728919 | 0.04396555735653881 | 0.72004350291335 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 14 | 103 | Baseline | false | 0.03765340877282575 | 0.1349855780363871 | 0.42004740144579367 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 14 | 103 | Duna | false | 0.03765340877282575 | 0.04456420647439279 | 0.42004740144579367 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 14 | 107 | Baseline | false | 0.03766320535254031 | 0.13583071258400436 | 0.01249891745004624 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 14 | 107 | Duna | true | 0.03766320535254031 | 0.0013575170016578823 | 0.01249891745004624 → 0.08 | 12.5 → 12.76046436317461 | 1 / 2 / 0.10 | READY_FOR_REPLAN | STALE → CURRENT | true | 0.2799411617011293 | None |
| 12 | 101 | Baseline | false | 0.03763851616728919 | 0.13441985820650879 | 0.72004350291335 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 12 | 101 | Duna | false | 0.03763851616728919 | 0.04398730046980303 | 0.72004350291335 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 12 | 103 | Baseline | false | 0.03765340877282575 | 0.13498535690718666 | 0.42004740144579367 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 12 | 103 | Duna | false | 0.03765340877282575 | 0.044581242090192284 | 0.42004740144579367 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 12 | 107 | Baseline | false | 0.03766320535254031 | 0.13585552936133716 | 0.01249891745004624 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 12 | 107 | Duna | false | 0.03766320535254031 | 0.023624325964134836 | 0.01249891745004624 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 10 | 101 | Baseline | false | 0.03763851616728919 | 0.13441916011859054 | 0.72004350291335 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 10 | 101 | Duna | false | 0.03763851616728919 | 0.04400983668623244 | 0.72004350291335 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 10 | 103 | Baseline | false | 0.03765340877282575 | 0.1349694245675144 | 0.42004740144579367 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 10 | 103 | Duna | false | 0.03765340877282575 | 0.04498108983933305 | 0.42004740144579367 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 10 | 107 | Baseline | false | 0.03766320535254031 | 0.13585242454517343 | 0.01249891745004624 → 0.08000000000000002 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 10 | 107 | Duna | false | 0.03766320535254031 | 0.0418424301244567 | 0.01249891745004624 → 0.08000000000000002 | 12.499999999999998 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |

- **Held-out diagnostic rows — predeclared ±14 N cap; seeds were not used for calibration or cap selection:**

| Seed | Method | Task success | Checkpoint (m) | Post-change max slip (m) | Raw contact ratio before → event | Inverse ratio at event → probe estimate | Probe calls / steps / s | Loop state | Memory during → after | Probe safe | Lift fraction | failure_reason |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|
| 11 | Baseline | false | 0.03763533192873603 | 0.13471194141823975 | 0.5007991410718307 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 11 | Duna | false | 0.03763533192873603 | 0.0443891053362048 | 0.5007991410718307 → 0.08 | 12.5 → 1.0 | 1 / 2 / 0.10 | HUMAN_REVIEW_REQUIRED | STALE → STALE | false | 1.0 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| 23 | Baseline | false | 0.03766917759398214 | 0.13779201034483096 | 0.06824407698769265 → 0.08 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 23 | Duna | false | 0.03766917759398214 | 0.13577792415125614 | 0.06824407698769265 → 0.08 | 12.5 → 12.5 | 1 / 2 / 0.10 | READY_FOR_REPLAN | STALE → CURRENT | true | 0.282842712474619 | None |
| 37 | Baseline | false | 0.037631644273352305 | 0.13375219810511565 | 0.056714834852519484 → 0.07747833643058372 | — | 0 / 0 / 0 | NOT_RUN | — → NOT_USED | — | 1.0 | None |
| 37 | Duna | false | 0.037631644273352305 | 0.13371342544539677 | 0.056714834852519484 → 0.07747833643058372 | 12.90683365273265 → 12.5 | 1 / 2 / 0.10 | READY_FOR_REPLAN | STALE → CURRENT | true | 0.282842712474619 | None |

- **Held-out aggregate (descriptive only):** Baseline 0/3 and Duna 0/3 task successes. Mean post-change slip was 0.1353744985527179 m for Baseline and 0.10459754866496167 m for Duna; neither met the Lift task success predicate. Duna triggered one two-step / 0.10 s probe on each held-out trial, but accepted memory updates on only 2/3; this is not a lift-recovery win.
- **Interpretation and next gate:** the experiment now reliably applies the intended mid-lift mass, friction, and actuator-limit interventions and exposes a blind-baseline failure regime. Duna's bounded probe can sometimes produce `CURRENT` memory and a slower replan, but the held-out lift still failed on every seed. The system has **not** achieved the requested 0/3-or-1/3 Baseline versus 3/3 Duna contrast. Keep PR #2 draft/open; next work must diagnose why accepted estimates and slower action still fail to retain the cube, and establish a calibration gate on fresh seeds before claiming recovery. Do not tune or retroactively relabel the current held-out seeds.
- This entry is additive and supersedes the earlier “VALIDATION PENDING” checkpoint as the current status. Earlier historical entries remain unchanged.


### 2026-12-17 — RECOVERY-ACTION AUDIT AND NEXT POLICY REVISION (PRE-IMPLEMENTATION)

- **User-directed scope:** continue only on `exp/panda-constrained-grip-showdown` and PR #2. Keep GitHub `main` untouched. Keep held-out seeds `11, 23, 37` reserved until the final evaluation. Fresh calibration seeds proposed for this revision: `211, 223, 227`.
- **Historical evidence inspection:** read the full trial JSON from workflow run `50160880695` and current `experiments/robosuite_manipulation_showdown.py`. The old artifact did not record per-step slip samples or per-finger force/contact timelines, so exact millimeter displacement within each historical 0.10 s probe cannot be recovered. Accepted probes on held-out seeds 23/37 establish that their maximum slip during the probe was at most 9 mm; their final recorded maxima were 135.777924 mm and 133.713425 mm. Their additional large slip therefore occurred after the accepted probe, during the subsequent remaining-lift/hold path. Historical seeds 11 and calibration 101/103 exceeded the 9 mm probe safety envelope and did not proceed to lift.
- **Existing command audit:** `_position_action` puts the normalized gripper command in action slot 6. Both the probe and post-probe lift already command `GRIPPER_CLOSE_COMMAND = +1.0`; the gripper is not being commanded open. Each Panda finger actuator's MuJoCo force range is capped at ±14 N (or a lower calibration candidate). The ±14 N range is a simulator actuator limit, not measured fingertip normal force. The post-probe lift uses a constant clipped action fraction of about 0.2828 on accepted held-out seeds, but has no explicit action slew/acceleration limit or dedicated post-probe stabilization stage.
- **Root-cause evidence boundary:** the historical results prove large cube-to-EEF relative displacement during the later lift, but do not preserve end-of-trial fingerpad contact state or per-actuator force. Accordingly, they do not by themselves prove whether the final separation was caused by actuator saturation, loss of pad contact, or excessive lift dynamics.
- **Proposed code revision before implementation:** (1) lower slip trigger from 3 mm to 1 mm; (2) raise an explicit recovery event at the checkpoint when the absolute log-change in the measured tangential/normal contact-wrench ratio is at least 10%, independent of direction; (3) after accepted `CURRENT` evidence, add a 0.20 s in-place hold with the existing full-close command and ≤±14 N actuator cap; (4) ramp the vertical normalized action with a 0.04-per-20-Hz-step slew bound instead of applying a constant fraction immediately; (5) monitor slip and both fingerpad contacts on every probe, stabilization, and lift step, abort upward motion on ≥1 mm slip or contact loss, and fail closed to `HUMAN_REVIEW_REQUIRED` / `STALE`; (6) record per-step slip in mm, pad contact counts/forces, actuator forces/controls, stage, and action commands for Baseline and Duna.
- **Execution status:** no implementation changes or new simulation runs have been made for this policy revision at the time of this entry. The next code commit will append its own implementation/validation checkpoint, and the final fresh-seed experiment will append complete per-seed outcomes and artifact/run links. This is an additive ledger entry; no historical record was edited.


### 2026-12-17 — PANDA GRIP-STABILIZATION POLICY IMPLEMENTED; FRESH-SEED VALIDATION PENDING

- **Branch:** `exp/panda-constrained-grip-showdown`; PR #2 remains draft/open/unmerged. This work is isolated from `main`; EGS, Ceres, and Clymene remain untouched.
- **Implementation head before this ledger commit:** `5448991b56a0111d60cbdf97e9eaeac4ec8188d9`.
- **Trigger changes:** slip trigger lowered from 3 mm to 1 mm. Added a symmetric contact-wrench residual trigger when the absolute log-change in the observed tangential/normal ratio reaches 10%, so large increases and decreases both initiate recovery. A zero measured ratio is treated as finite boundary evidence via a 1e-6 numerical floor; no material friction coefficient is substituted.
- **Post-probe action:** when a probe is accepted and memory reaches `CURRENT`, Duna holds the EEF position for 0.20 s, continues the existing normalized full-close command `+1.0`, and retains the configured per-finger actuator cap (never above ±14 N). The command is not increased beyond its normalized maximum.
- **Lift action:** Duna applies a normalized vertical action slew bound of 0.04 per 20 Hz control step rather than jumping immediately to a constant action fraction. This is explicitly a normalized command-rate bound, not a calibrated SI acceleration.
- **Fail-closed guard:** during probe, stabilization, remaining lift, and terminal hold, the experiment records both fingerpad/cube contact counts, contact forces, actuator forces and controls, gripper command, arm action, and slip in millimeters. A 1 mm post-probe slip or loss of either pad contact aborts further upward movement, holds the current simulator pose with the full-close command, marks memory `STALE`, and moves recovery to `HUMAN_REVIEW_REQUIRED`. Missing or rejected evidence does not proceed to lift.
- **Historical slip timeline limitation:** prior CI artifact `17166417149` has only aggregate maxima; it lacks a separate probe-step trace. Accepted historical probes on held-out seeds 23 and 37 bounded probe slip to ≤9 mm, while subsequent combined probe-plus-lift maxima were 135.777924 mm and 133.713425 mm. New artifacts now preserve every post-intervention probe, stabilization, lift, abort-hold, and terminal-hold step. The exact historical probe millimeters cannot be reconstructed retrospectively.
- **Calibration/evaluation separation:** calibration seeds are now fresh `211, 223, 227`; the held-out set remains `11, 23, 37` and is not used for tuning. Force-cap candidates remain ±14 N, ±12 N, and ±10 N, all within the ±14 N maximum. If calibration fails the predeclared gate, the held-out run is still labelled diagnostic/non-confirmatory at the predeclared primary cap.
- **Tests added:** symmetric contact-residual trigger tests (up, down, and zero cases) and normalized action slew tests in both directions, alongside the existing monotonic utilization-scaling tests.
- **Execution status:** code is committed and CI/calibration have been triggered or are pending. No new recovery success is claimed until the fresh-seed artifact is inspected. This entry is additive; the complete prior trial ledger is preserved verbatim.


### 2026-12-17 — FRESH-SEED STEP-TRACE RESULT: FORCE-LIMIT / FRICTION MARGIN BLOCKER

- **Run:** [GitHub Actions 50164445009](https://github.com/bio-ctrl/duna/actions/runs/50164445009), artifact [17168675181](https://github.com/bio-ctrl/duna/actions/runs/50164445009/artifacts/17168675181). Implementation commit `5448991b56a0111d60cbdf97e9eaeac4ec8188d9`; both CI jobs succeeded.
- **Validation:** Ruff passed; standard pytest **59 passed in 0.50 s**; robotics pytest **59 passed in 0.82 s**; compilation, repeated-session benchmarks, robosuite smoke, fresh calibration, held-out diagnostic, and artifact upload succeeded.
- **Seed separation:** fresh calibration seeds `211, 223, 227`; held-out seeds `11, 23, 37` remained reserved until calibration completed. All three candidate caps (±14 N, ±12 N, ±10 N) were tried. No candidate passed. Held-out evaluation used predeclared ±14 N and is diagnostic/non-confirmatory.
- **Task results:** Baseline was **0/3** on every calibration cap and **0/3** on held-out. Duna was **0/3** on every calibration cap and **0/3** on held-out. All calibration Duna trials ended with `HUMAN_REVIEW_REQUIRED` and `STALE` memory. Held-out Duna seed 11 failed during the probe; seeds 23/37 entered the post-probe stabilization stage but were stopped by the 1 mm slip guard. No Duna remaining-lift ramp was executed in this run.
- **Exact step trace — calibration Duna seeds:** on each candidate cap, seeds 211/223/227 had no fingerpad contacts (0/0) by the first 50 ms sample; slip was 31.714–32.461 mm at 50 ms and 44.007–45.008 mm at 100 ms. The gripper command was `+1.0`; each actuator output was already saturated at its ±cap limit. The probe was rejected and the controller did not proceed to lift.
- **Exact step trace — held-out Duna seed 11:** 31.793 mm at 50 ms and 44.389 mm at 100 ms; both fingerpad contact counts were zero. Probe rejected; memory remained `STALE`.
- **Exact step trace — held-out Duna seed 23:** slip 0.750 mm at 50 ms, 1.354 mm at 100 ms, and 1.681 mm at the first 50 ms stabilization sample. Both pads remained in contact (4/3 contact points). At the stabilization sample, summed pad normal force was 22.305 N and tangential load was 1.749 N; the two actuator outputs remained at −14 N / +14 N. The 1 mm recovery guard aborted the trial and memory was returned to `STALE`.
- **Exact step trace — held-out Duna seed 37:** slip 0.899 mm at 50 ms, 1.567 mm at 100 ms, and 1.765 mm at the first stabilization sample. Both pads remained in contact (4/3 contact points). At the stabilization sample, summed pad normal force was 22.290 N and tangential load was 1.783 N; the two actuator outputs remained at −14 N / +14 N. The 1 mm recovery guard aborted the trial and memory was returned to `STALE`.
- **Force-balance finding:** for a 0.20 kg cube at standard 9.81 m/s² gravity, weight is approximately **1.962 N**. At the measured two-pad normal loads in held-out seeds 23/37, a first-order `mu * sum(normal force)` estimate at `mu=0.08` gives only about **1.78 N** maximum vertical friction support, approximately **0.18–0.21 N below the cube's static weight**. The measured tangential load was at or near the friction boundary. This is a first-order Coulomb-friction check, not a full constrained-dynamics proof, but it explains why a slower vertical command cannot by itself create the missing static grip margin.
- **Interpretation:** the new trigger, step-level telemetry, and 1 mm stop guard worked as intended. They prevented the old 13 cm-class post-probe slip from being followed by an uncontrolled remaining-lift sequence. They did **not** recover the task. The close command was already at its normalized maximum and actuator outputs were saturated at the allowed force cap. No claim of Duna lift recovery is made.
- **Next controlled diagnostic proposal (not yet implemented):** (1) apply the same candidate ±14/±12/±10 N cap at environment reset, before approach and grasp, for both Baseline and Duna, so the cap is not introduced simultaneously with the 4× mass change; (2) retain the 1 mm event trigger but use a distinct 3 mm hard abort envelope during accepted-probe stabilization/lift (hysteresis), so the full 0.20 s hold and slew-limited lift can be tested when slip is 1–3 mm and both pads remain in contact; (3) calibrate only on fresh seeds `311, 313, 317`, then evaluate held-out `11, 23, 37` only after the calibration stage. If measured normal force remains below the static requirement under ±14 N, software-only vertical slowing/closing cannot solve the load; the grasp geometry or physical contact model must change.
- This entry is additive; all prior calibration/held-out histories and exact trial data remain preserved.


### 2026-12-17 — NEXT DIAGNOSTIC PLAN: PRE-GRASP FORCE CAP AND SEPARATE DETECTION / ABORT THRESHOLDS

- **Reason:** the latest fresh-seed trace found that four Duna trials had already lost both pad contacts by 50 ms when the ±14 N force cap was first applied at the perturbation checkpoint. Held-out seeds 23/37 retained both pads but were stopped during stabilization at 1.68/1.77 mm, before the slew-limited lift. A first-order friction support estimate at measured normal load was still below the 0.20 kg cube weight.
- **Next controlled test:** apply each candidate symmetric Panda finger actuator force range (±14 N, ±12 N, ±10 N) immediately after environment reset and before approach/grasp. Apply the same candidate to both Baseline and Duna for matched trials, and keep that cap active through perturbation and lift. Record that the cap was active before grasp as well as its original ranges and actuator identities.
- **Threshold separation:** keep 1 mm as the anomaly detection trigger, but use a distinct 3 mm recovery abort envelope during the 0.20 s stabilization, remaining-lift ramp, and terminal hold. This hysteresis allows a short controlled stabilization and lets the slew-limited lift be exercised only when both pad contacts remain and slip stays below 3 mm; the initial event trigger remains at 1 mm.
- **Seed boundary:** next calibration set will be fresh `311, 313, 317`. Held-out `11, 23, 37` remain excluded from force-cap and policy selection until all calibration candidates complete. The existing 211/223/227 calibration and current held-out records remain immutable historical results.
- **Claim boundary:** this test will determine whether the force cap's timing caused the immediate contact loss and whether the 3 mm abort envelope permits a controlled lift under the existing 0.20 kg / 0.08-friction / ±14 N constraints. It does not presuppose a successful recovery. If measured force support remains below cube weight, do not claim that a software-only speed adjustment can overcome the missing static friction margin.
- **Execution status:** plan recorded before code changes; implementation and fresh CI pending.


### 2026-12-17 — PRE-GRASP FORCE-CAP / ABORT-HYSTERESIS DIAGNOSTIC IMPLEMENTED

- **Implementation commit:** `fe2056a4e6dc09a8a575bf31a847587c8387be95`.
- **Fresh calibration seeds:** `311, 313, 317`. Held-out `11, 23, 37` remain reserved and are only run after the calibration sweep completes.
- **Force-cap timing:** each candidate force cap is now applied immediately after environment reset and nominal cube mass normalization, before approach or grasp, and remains active for both Baseline and Duna for the entire trial. The experiment logs whether the cap was installed before grasp, actuator names, and original force ranges. This removes the simultaneous checkpoint-time force-limit step change from the previous experiment.
- **Threshold hysteresis:** the 1 mm slip threshold remains the anomaly detector; a separate 3 mm limit is now the abort envelope during post-probe stabilization, the remaining lift, and terminal hold. Probe evidence remains bounded to 3 mm and requires both pads to remain in contact. The vertical action ramp remains slew-limited to 0.04 normalized action units per 20 Hz step.
- **Invariant:** no actuator range above ±14 N is used. The normalized close command remains +1.0; the code does not pretend that it can command more closure than the existing actuator interface allows. `actuation_authorized=False` remains unchanged.
- **Execution status:** new CI and the fresh calibration/held-out run are pending. No performance or recovery result is claimed by this implementation entry.


### 2026-12-17 — PRE-GRASP FORCE-CAP FRESH CALIBRATION AND HELD-OUT RESULT

- **Run:** [GitHub Actions 50165686636](https://github.com/bio-ctrl/duna/actions/runs/50165686636), both jobs SUCCESS. Standard pytest **59 passed in 0.77 s**; robotics pytest **59 passed in 0.58 s**. Ruff, package/compile checks, repeated-session benchmarks, robosuite smoke, calibration, held-out diagnostic, and artifact upload succeeded.
- **Experiment code commit:** `fe2056a4e6dc09a8a575bf31a847587c8387be95`. A subsequent diagnostics-string/formatting-only commit clarifying the 3 mm abort threshold is `b521b2ebd8a4b559af4078a91584d97471b0ea4e`; its CI run was queued at the time of this ledger append.
- **Artifact:** [manipulation artifact 17168186890](https://github.com/bio-ctrl/duna/actions/runs/50165686636/artifacts/17168186890). It contains the full machine-readable per-trial rows and post-intervention per-step slip/contact/actuator/action traces.
- **Force cap timing:** all matched Baseline and Duna trials applied the selected per-finger cap immediately after reset and before approach/grasp; all artifact rows confirm `gripper_force_cap_applied_before_grasp=True`. The cap then remained active through the 40 mm checkpoint and subsequent behavior.
- **Threshold semantics:** event detection remained 1 mm plus the 10% symmetric contact-ratio residual trigger; the stabilization / remaining-lift / terminal-hold hard-abort threshold was 3 mm. Probe evidence also required both pads to remain contacting the cube and slip ≤3 mm. The vertical slew limit remained 0.04 normalized action units per 20 Hz step.
- **Calibration seeds:** fresh `311, 313, 317`. Held-out `11, 23, 37` were not used to select a cap or tune the recovery policy. All three candidates were completed before the held-out diagnostic.
- **Calibration totals:** Baseline 0/3 at ±14 N, ±12 N and ±10 N. Duna was 1/3 at ±14 N (seed 313), 0/3 at ±12 N, and 0/3 at ±10 N. The predeclared 3/3 Duna recovery gate therefore did not pass, so ±14 N remained the primary held-out cap and the held-out comparison is non-confirmatory.
- **Held-out totals at ±14 N:** Baseline 0/3; Duna 0/3. Duna seed 11 failed in the probe; seed 23 completed probe and 0.20 s stabilization, entered remaining lift, then aborted at 3.061 mm and ended at 3.256 mm; seed 37 passed the probe but lost both pad contacts during stabilization, with slip jumping from 2.976 mm to 8.141 mm. The held-out task success criterion was not met on any seed.
- **Force-cap calibration outcomes — all trial records, including failures:**

| Cap / phase | Seed | Method | Task | Checkpoint (mm) | Probe max slip (mm) | Probe accepted | Stabilization | Recovery state | Memory after | Post-intervention max slip (mm) | Exact failure / abort reason |
|---|---:|---|---|---:|---:|---|---|---|---|---:|---|
| ±14 N calibration | 311 | Baseline | FAIL | 37.631 | — | — | — | NOT_RUN | NOT_USED | 133.950 | None (task predicate false) |
| ±14 N calibration | 311 | Duna | FAIL | 37.631 | 44.369 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.369 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±14 N calibration | 313 | Baseline | FAIL | 37.628 | — | — | — | NOT_RUN | NOT_USED | 133.982 | None (task predicate false) |
| ±14 N calibration | 313 | Duna | PASS | 37.628 | 1.858 | Yes | PASS, 4 steps | READY_FOR_REPLAN | CURRENT | 2.098 | None |
| ±14 N calibration | 317 | Baseline | FAIL | 37.631 | — | — | — | NOT_RUN | NOT_USED | 134.132 | None (task predicate false) |
| ±14 N calibration | 317 | Duna | FAIL | 37.631 | 43.433 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 43.433 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±12 N calibration | 311 | Baseline | FAIL | 37.631 | — | — | — | NOT_RUN | NOT_USED | 133.953 | None (task predicate false) |
| ±12 N calibration | 311 | Duna | FAIL | 37.631 | 44.365 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.365 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±12 N calibration | 313 | Baseline | FAIL | 37.628 | — | — | — | NOT_RUN | NOT_USED | 133.999 | None (task predicate false) |
| ±12 N calibration | 313 | Duna | FAIL | 37.628 | 36.197 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 36.197 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±12 N calibration | 317 | Baseline | FAIL | 37.633 | — | — | — | NOT_RUN | NOT_USED | 134.144 | None (task predicate false) |
| ±12 N calibration | 317 | Duna | FAIL | 37.633 | 44.550 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.550 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±10 N calibration | 311 | Baseline | FAIL | 37.631 | — | — | — | NOT_RUN | NOT_USED | 133.951 | None (task predicate false) |
| ±10 N calibration | 311 | Duna | FAIL | 37.631 | 44.379 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.379 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±10 N calibration | 313 | Baseline | FAIL | 37.628 | — | — | — | NOT_RUN | NOT_USED | 134.009 | None (task predicate false) |
| ±10 N calibration | 313 | Duna | FAIL | 37.628 | 45.818 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 45.818 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| ±10 N calibration | 317 | Baseline | FAIL | 37.633 | — | — | — | NOT_RUN | NOT_USED | 134.148 | None (task predicate false) |
| ±10 N calibration | 317 | Duna | FAIL | 37.633 | 44.573 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.573 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| Held-out ±14 N | 11 | Baseline | FAIL | 37.635 | — | — | — | NOT_RUN | NOT_USED | 134.705 | None (task predicate false) |
| Held-out ±14 N | 11 | Duna | FAIL | 37.635 | 44.407 | No | Not reached | HUMAN_REVIEW_REQUIRED | STALE | 44.407 | Duna contact-residual recovery did not establish CURRENT memory: simulator safety envelope did not clear; no estimate accepted |
| Held-out ±14 N | 23 | Baseline | FAIL | 37.669 | — | — | — | NOT_RUN | NOT_USED | 136.309 | None (task predicate false) |
| Held-out ±14 N | 23 | Duna | FAIL | 37.669 | 1.788 | Yes | PASS, 4 steps | HUMAN_REVIEW_REQUIRED | STALE | 3.256 | post-probe lift aborted: slip reached the 3 mm abort envelope or a fingerpad lost cube contact |
| Held-out ±14 N | 37 | Baseline | FAIL | 37.632 | — | — | — | NOT_RUN | NOT_USED | 133.779 | None (task predicate false) |
| Held-out ±14 N | 37 | Duna | FAIL | 37.632 | 2.124 | Yes | FAIL, 4 steps | HUMAN_REVIEW_REQUIRED | STALE | 8.141 | post-probe stabilization failed: slip reached the 3 mm abort envelope or a fingerpad lost cube contact |

- **Interpretation:** moving the actuator cap before grasp enabled Duna to succeed on one fresh calibration seed (313), which is a useful causal clue. It did not make the configuration robust across calibration seeds or transfer to the held-out set. Seeds 311/317 and held-out 11 lost both pads during the probe. Held-out 23 stabilized and entered the ramp before crossing 3 mm at 0.35 s. Held-out 37 crossed from 2.976 mm to 8.141 mm while losing both pads during one stabilization step. No held-out lift succeeded.
- **Physical limit remains:** even successful seed 313 is a single calibration outcome; this test does not demonstrate 3/3 repeatability. Keep PR #2 draft/open. No claim of held-out recovery or a Duna performance advantage is made. The full unedited step traces in artifact 17168186890 are authoritative for per-step diagnostics.
- This entry supersedes the previous pre-grasp-cap implementation checkpoint as the latest experiment record and is additive; all historical entries remain unchanged.


### 2026-12-17 — FINAL CI / PR CHECKPOINT FOR PRE-GRASP-CAP DIAGNOSTIC

- **Final diagnostic artifact source:** run 50165686636, artifact 17168186890; the exact 24 calibration and held-out trial rows are reproduced in the preceding ledger table, and the ZIP/JSON retain every per-step trace.
- **Diagnostic conclusion:** the ±14 N candidate achieved one full calibration lift (seed 313) but no held-out Duna lift completed. ±12 N and ±10 N had zero Duna calibration successes. This is not a validated recovery result.
- **Final code-text correction:** commit b521b2ebd8a4b559af4078a91584d97471b0ea4e clarifies that the stabilization/lift abort is 3 mm, not the 1 mm event-detection threshold. No control behavior was changed by that final wording/indentation correction.
- **Final full CI validation:** [run 50166236099](https://github.com/bio-ctrl/duna/actions/runs/50166236099) — both jobs SUCCESS. Standard pytest **59 passed in 0.53 s**; robotics pytest **59 passed in 0.55 s**; Ruff, compilation, benchmark suite, robosuite smoke, calibration/held-out execution, and artifact upload all passed.
- **Latest status-synchronized CI:** [run 50166385888](https://github.com/bio-ctrl/duna/actions/runs/50166385888) — both jobs SUCCESS; standard pytest **59 passed in 0.48 s** and robotics pytest **59 passed in 0.77 s**. This run re-executed the same calibration/held-out setup from the updated branch; the authoritative detailed table remains the artifact from run 50165686636.
- **PR:** [#2](https://github.com/bio-ctrl/duna/pull/2) remains **OPEN / DRAFT / UNMERGED** with the latest experimental results and CI links in its description. The main branch remains unchanged. No physical hardware actuation was introduced; actuation_authorized=False remains invariant.
- This entry is append-only and records the final validation/review state for this diagnostic iteration.

### 2026-12-17 — GENTLE-TOUCH FEASIBILITY AND SET-DOWN REFLEX IMPLEMENTED; CALIBRATION PENDING

- **Branch:** `research/panda-gentle-touch-setdown`, created from verified `main` SHA `35c94cb329e5228a54a7a3bc6335c52818bc67a5`. PR #2 remains untouched; no changes were pushed to `main`.
- **Ledger reconciliation:** retained the original 380-line main-branch STATUS history byte-for-byte and appended the 184-line Duna experiment ledger from `exp/panda-constrained-grip-showdown`. This preserves the METIS-era historical entries and the complete PR #2 Duna experiment record without deleting or rewriting prior entries.
- **Physics configuration implemented:** nominal cube mass 0.05 kg; 3× mass/inertia change to **0.15 kg** (weight 1.4715 N); initial cube sliding friction **0.12**; symmetric Panda per-finger actuator-model cap **±14 N** applied before approach/grasp. Calibration-only friction candidates are 0.12, 0.11, and 0.10. The 0.11/0.10 candidates are considered only after the 0.12 calibration candidate fails the measured baseline-break / Duna-success gate.
- **Intervention timing:** mass and friction changes are applied after grasp acquisition while the cube is still table-supported, at a zero-height checkpoint, before any lift command. This makes Case A a genuine pre-lift rejection rather than an attempted mid-air recovery.
- **Physics telemetry:** per-step logs now include actual combined fingerpad normal force, effective fingerpad/cube sliding coefficient, first-order Coulomb support bound `mu*N`, gravity load, measured EEF and cube upward acceleration, time-aligned upward demand, calculated breakaway acceleration boundary, and static/dynamic grip-margin proxies. These are MuJoCo simulation quantities, not calibrated physical sensor readings or separately identified static/kinetic material coefficients.
- **Case A implemented:** if Duna's bounded probe finds the measured quasi-static Coulomb margin below 1.5× gravity, it does not lift. It records whether table support is independently verified from live cube/table contact plus cube-bottom/table-surface geometry. No physical actuation is authorized.
- **Case B implemented:** if dynamic grip margin degrades during ascent while both pads remain in contact and slip remains inside the abort envelope, Duna requests a bounded simulated descent at normalized action fraction 0.05. It verifies live table contact and cube-bottom height before opening the gripper. If contact continuity is lost, slip exceeds the abort envelope, or table support cannot be verified, it stops and marks human review required; it does not claim a guaranteed set-down.
- **Held-out protection:** fresh calibration seeds are 401, 409, and 419. Seeds 11, 23, and 37 are reserved and explicitly rejected as calibration inputs. The runner will not call the held-out benchmark unless every calibration seed shows a measured baseline friction-boundary crossing with slip and every Duna calibration trial completes with the required grip margin and CURRENT evidence. Parameters are frozen before any held-out run.
- **Safety invariant:** all experiment outputs remain simulation-only and retain `actuation_authorized=False`. No physical robot driver or hardware path was added.
- **Code and tests:** carried the reviewed Panda experiment baseline onto this fresh main-based branch; implemented the 0.15 kg / 0.12 friction challenge, acceleration-boundary telemetry, both set-down cases, and a calibration-gated held-out runner. Added unit tests for the first-principles Coulomb margin and acceleration-boundary calculations. CI has not yet executed this implementation; results remain **PENDING**.
- **Important repository observation:** GitHub still reports PR #3 as OPEN / UNMERGED and `main` at `35c94cb...`; its README does not yet reflect the requested positioning update in the currently verifiable main snapshot. This was not modified as part of the physics branch.
- **Next gate:** run static checks and fresh-seed calibration only. If calibration fails, preserve all outcomes, tune only within the predeclared friction candidates, and do not touch held-out seeds 11/23/37.

### 2026-12-17 — FIRST GENTLE-TOUCH CALIBRATION FAILED; BASELINE DYNAMICS REDESIGN REQUIRED

- **CI run:** [50169531386](https://github.com/bio-ctrl/duna/actions/runs/50169531386) completed its standard and robotics jobs successfully. Compilation passed, Ruff passed, and the full suite reported **61 passed**. Robosuite smoke passed.
- **Calibration artifact:** [manipulation showdown artifact 17169012940](https://github.com/bio-ctrl/duna/actions/runs/50169531386/artifacts/17169012940). The workflow executed 18 calibration trials: three seeds (401, 409, 419) × Baseline/Duna × three friction candidates (0.12, 0.11, 0.10).
- **Held-out protection worked:** no evaluation was run; seeds 11, 23, and 37 were untouched. No friction was frozen and no confirmatory result is claimed.
- **Primary 0.12-friction result:** Baseline completed 2/3; its measured boundary-crossing gate passed only 1/3. Duna completed 2/3 accepted lifts; seed 409 failed its pre-lift probe safety envelope. The calibration gate correctly failed.
- **Measured baseline dynamics:** stable-grasp baseline trials had peak upward EEF acceleration around **0.666–0.666 m/s²**. Their measured per-trial breakaway boundaries were approximately 10.87 m/s² (seed 401) and 6.50 m/s² (seed 419); acceleration remained about 7.98 and 5.27 m/s² below those boundaries, respectively. Seed 409 lost pad support and slipped, which is not evidence that the fast baseline crossed the friction boundary while maintaining a valid grasp.
- **Duna seed 409:** the probe recorded a transient combined pad-normal force of about 1.09 N, a minimum Coulomb margin ratio around 0.125, and 3.017 mm slip at the end of the probe. The recovery loop rejected the probe; it did not lift. The object remained table-supported. This is a safety-rejection observation, not a successful lift.
- **Friction sweeps:** 0.11 and 0.10 did not solve the baseline acceleration deficit and reduced Duna's margin on some seeds. These were exploratory calibration diagnostics; they did not produce a selected parameter set. The revised runner now permits a lower-friction candidate only when the baseline's measured acceleration shortfall is at most 1.0 m/s² and Duna's probe margin is already sufficient. Large controller deficits or weak Duna probes stop the sweep.
- **Follow-up implementation:** Baseline now receives a deliberately aggressive vertical OSC output scale of 0.15 m per normalized vertical command, applied only after table-supported grasp and intervention. Duna retains the default 0.05 m mapping and its existing action slew limit. This is an intentionally aggressive simulation comparator, not a claim about all conventional controllers.
- **Case A correction:** a rejected/unsafe pre-lift probe with measured margin below 1.5× gravity is now classified as a table-supported pre-lift rejection when live table contact and cube-bottom/table-height checks pass. It never authorizes lift.
- **Next calibration:** rerun only seeds 401, 409, and 419 on the updated baseline policy. Held-out seeds remain reserved. The new implementation commit is `37510a8a40dd64c78795c32a7fcbe0559cb3ed72`; its CI is pending.


### 2026-12-17 — Consolidated Progress & Rebrand to Fure Robotics
- Created the isolated review branch `rebrand/fure-robotics` from the engineering branch head for PR #4 (`f0d39078f8c164b465e88194df2fd425b5a7c074`).
- Consolidated the PR #4 engineering state, including the Gentle Set-Down Reflex, per-step contact/slip telemetry, pre-lift table-support rejection, and bounded simulated descent to verified table contact.
- Incorporated PR #3's product-positioning headline and updated README identity to Fure Robotics; product positioning remains research-stage and does not claim validated physical-hardware performance.
- Migrated the Python package path from `duna/` to `fure/`, changed distribution metadata to `fure-robotics`, and package discovery to `fure*`. Updated active Python imports in package modules, tests, and experiments.
- Updated the CI workflow to run `compileall`, `ruff check`, and `pytest` against `fure/`, experiments, and tests. Workflow execution is the authoritative validation gate; no local execution is claimed in this ledger entry.
- Historical METIS and Duna ledger entries and machine-readable experiment result files are retained without edits. Historical JSON keys and recorded results are not rewritten.
- The previously recorded 61-test CI result remains a historical receipt only; this rebrand commit requires a fresh run before it can be treated as validated.
- **Standing operating rule:** append a dated STATUS.md ledger entry at every recorded milestone, PR, experiment run, or rebrand checkpoint. Never rewrite or delete historical METIS or Duna entries.
- Evidence state: consolidation and source migration are implemented on this review branch; compileall/Ruff/pytest results are pending CI execution. No new experiment or hardware validation is claimed.


### 2026-12-17 — CONSOLIDATION REVIEW PR #5 OPENED
- Opened [PR #5 — Fure Robotics consolidation and Python package migration](https://github.com/bio-ctrl/fure-robotics/pull/5) from `rebrand/fure-robotics` into `main`.
- PR head at opening: `683d1563e02f4f2213f9d5f55a2a85508f397bf8`; base: `main` at `35c94cb329e5228a54a7a3bc6335c52818bc67a5`.
- Review scope: consolidate PR #3 positioning and PR #4 engineering progress, migrate package identity to `fure-robotics`, and preserve append-only historical ledgers and experiment result schemas.
- GitHub Actions run `50175397117` was created for the PR head and was queued at the time of this entry. Validation is not yet marked passed; compileall, Ruff, and pytest results must be read from the completed run.
- PR #5 remains open for review; no merge into `main` has been performed.


### 2026-12-17 — ACTIVE DOCUMENTATION IDENTITY MIGRATION COMPLETED
- Updated the active company and technical documentation set to use Fure Robotics / Fure Physical Memory Engine naming, including the company thesis, architecture, research hypotheses, experiment protocol, business model, competitive review, open-source plan, and build sprint.
- Updated the v0.4 report's project-identity note to identify Fure as the current name and Duna / `duna` as the former identity; historical experiment attribution, run URLs, metrics, and limitations remain intact.
- Historical METIS and Duna STATUS ledger entries remain byte-for-byte unchanged; historical JSON result artifacts remain untouched.
- This documentation-only checkpoint does not claim new test or experiment results. The review PR remains open and CI is the source of truth for validation.


### 2026-12-17 — FURE CORE VALIDATION GATE PASSED; ROBOTICS SMOKE IN PROGRESS
- GitHub Actions run [50175462138](https://github.com/bio-ctrl/fure-robotics/actions/runs/50175462138) executed the Fure package validation workflow against code commit `ff240a9d539d3e95a77758231ba2d975d9eb1127`. The later documentation-only commit does not change the validated Python source, package configuration, or workflow.
- `python -m compileall -q fure experiments tests`: PASS.
- `ruff check fure experiments tests`: PASS (`All checks passed!`).
- `pytest`: PASS — 61 passed in 0.59 seconds.
- Both repeated-session MuJoCo benchmark commands (standard and high-noise) completed successfully and their artifacts were uploaded by the workflow.
- The separate robotics job also completed its dependency installation and full 61-test suite successfully; robosuite environment smoke and the gated Panda manipulation evaluation were still running when this entry was written.
- This entry records the checks that have completed only. The complete two-job workflow is not yet marked successful, and no physical-hardware validation is claimed.


### 2026-12-17 — FULL FURE CI VALIDATION GATE PASSED
- GitHub Actions run [50175462138](https://github.com/bio-ctrl/fure-robotics/actions/runs/50175462138) completed with overall conclusion `success` on commit `ff240a9d539d3e95a77758231ba2d975d9eb1127`.
- Core job: package install PASS; `python -m compileall -q fure experiments tests` PASS; `ruff check fure experiments tests` PASS; `pytest` PASS with 61 tests; standard and high-noise repeated-session MuJoCo benchmarks PASS; benchmark artifacts uploaded.
- Robotics job: robotics dependency install PASS; full unit test suite PASS; robosuite environment smoke PASS; Panda gentle-touch calibration and gated held-out evaluation completed successfully; manipulation artifact uploaded.
- Both jobs completed successfully. This is simulation / CI evidence only; it is not physical-hardware validation.
- The validated Python package, tests, and workflow were unchanged by the subsequent documentation and STATUS-only commits. A second workflow run against the latest branch head is in progress as a final head-level confirmation.
- PR #5 remains open against `main`; no merge has been performed.


### 2026-12-17 — LATEST PR HEAD VALIDATION CONFIRMED GREEN
- Final PR-head workflow [50175787287](https://github.com/bio-ctrl/fure-robotics/actions/runs/50175787287) completed successfully on branch commit `5a0f551f4fb64c737807e49f99177d9cee3df924`.
- Core validation job: Fure package installation, `compileall`, Ruff, `pytest`, standard and high-noise MuJoCo benchmarks, and artifact upload all completed successfully.
- Robotics job: robotics dependency installation, complete unit suite, robosuite smoke scenarios, Panda gentle-touch calibration / gated held-out evaluation, and artifact upload all completed successfully.
- Both jobs reported `success`; no failure or pending job remained in this run. The earlier explicit test receipt remains 61 passed.
- PR #5 remains open for review against `main`; no merge or physical-hardware validation is claimed.


### 2026-12-17 — FURE SPLIT-SCREEN RENDERER BRANCH AND IMPLEMENTATION CHECKPOINT
- Confirmed PR #5 was merged into `main` at `49bea5925bd787a097d837bb110ff244dd2a143b`; the Fure consolidation and 61-test package state are now on the default branch.
- Created `feat/fure-splitscreen-demo` from that merged main commit.
- Added optional offscreen RGB frame capture and per-step telemetry callbacks to the existing Panda Lift trial runner. Default benchmark behavior remains headless and unchanged when no callback is supplied.
- Added `experiments/render_fure_splitscreen.py` for matched Seed 401 Baseline/Fure runs, synchronized 1920x1080 H.264 MP4 composition, live HUD fields, event timelines, and a simulation-only evidence boundary.
- Added fast HUD composition, memory-event timeline, and MP4 export tests; added a manually dispatchable rendering workflow with a feature-branch push trigger and MP4/JSON artifact upload.
- Rendering and CI execution are pending. No MP4 artifact or rendering pass is claimed in this checkpoint.
- The selected Seed 401 comparison is explicitly an illustrative calibration trial; the merged calibration artifact records baseline post-intervention slip of approximately 3.134 mm and Fure slip of approximately 0.671 mm, with both simulated lifts completing. The aggregate calibration gate did not pass and held-out seeds remain reserved.


### 2026-12-17 — PAUSE & HANDOFF: FURE REBRAND, CONSOLIDATION, AND SEED 401 SPLIT-SCREEN DEMO COMPLETED

- **Fure Robotics rebrand and PR #5 consolidation:** PR #5, “Fure Robotics consolidation and Python package migration,” was merged to `main`. The merged main commit is `49bea5925bd787a097d837bb110ff244dd2a143b`. The Python package is `fure/`, the distribution is `fure-robotics`, and the company / flagship identity is Fure Robotics / Fure Physical Memory Engine. Historical METIS and Duna ledger entries and experiment evidence remain preserved.
- **Split-screen review PR:** Opened [PR #6 — Add Seed 401 Fure split-screen Panda Lift demo renderer](https://github.com/bio-ctrl/fure-robotics/pull/6) from `feat/fure-splitscreen-demo` into `main`. The PR remains open and unmerged. Current source head at the time of this entry: `df77503feecbf54c3cbfa80c40ff6c53a4944825`.
- **Renderer implementation:** Added `experiments/render_fure_splitscreen.py`, optional offscreen per-step RGB capture in `experiments/robosuite_manipulation_showdown.py`, lightweight composition / event timeline / MP4 tests in `tests/test_render_fure_splitscreen.py`, and manually dispatchable workflow `.github/workflows/render-fure-splitscreen.yml`. Output layout is 1920x1080 H.264 at 20 fps, using ImageIO + Pillow. Baseline label is exactly “WITHOUT FURE — Fixed Baseline (No Reflex)”.
- **Successful Seed 401 render:** GitHub Actions rendering run [50231646751](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231646751) completed with conclusion `success` on renderer commit `d7e0dbb67a554ce3248a3bc4af4043a55da9e810`. It uploaded artifact [17197282323 — fure-seed401-splitscreen-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231646751/artifacts/17197282323). Verified MP4 properties: H.264, 1920x1080, 20 fps, 108 frames, 5.4 seconds. The artifact contains `fure_seed401_splitscreen.mp4` and `fure_seed401_splitscreen.json`.
- **Seed 401 measured simulation output:** Baseline post-perturbation slip 3.1345 mm; Fure post-perturbation slip 0.6707 mm; both seeded trials completed the simulated lift task. Captured Fure memory transitions were CURRENT → STALE → CURRENT. Fure's recorded lift action fraction was 0.3464 with per-step slew cap 0.04. Both sides reported `actuation_authorized=false`.
- **PR validation:** GitHub Actions PR run [50231723323](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231723323) completed successfully against PR source head `df77503feecbf54c3cbfa80c40ff6c53a4944825`. Core job passed compile, Ruff, pytest (64 passed), and both repeated-session MuJoCo benchmarks. Robotics job passed the complete unit suite, robosuite smoke scenarios, and the Panda calibration/evaluation command execution.
- **Evidence boundary:** Seed 401 is an illustrative calibration trial, not a confirmatory held-out evaluation. The aggregate calibration gate did not pass; held-out seeds 11, 23, and 37 remain reserved. This MP4 is robosuite / MuJoCo simulation only. It is not physical-robot evidence, does not show a successful Gentle Set-Down, and does not authorize physical actuation. Contact-wrench values are simulator-derived proxies, not calibrated physical sensor readings.
- **Pause state:** Stop feature development after this checkpoint. Keep PR #6 open for review; do not merge without the user's review. The Seed 401 video and metrics artifact are ready for download and review.

#### Next Steps When Resuming

1. Merge the split-screen demo PR #6 after review.
2. Download and review the Seed 401 MP4 artifact and its metrics JSON.
3. Unblock UR5e two-arm manipulation transfer.
4. Send the UTD robotics lab outreach email with the split-screen clip in early January 2027.
5. Finalize the January 15 sprint deck with parent/guardian sign-off.

### 2026-12-18 — OFFLINE CSV TELEMETRY ANALYZER AND README RESEARCH POSITIONING

- Added `experiments/offline_telemetry_analyzer.py`, a strictly local CSV reader for the fixed telemetry schema (`timestamp_s`, `fx`, `fy`, `fz`, `ee_x`, `ee_y`, `ee_z`, `object_id`, `contact_active`). It computes descriptive contact/non-contact wrench-norm ratios and end-effector drift statistics, and prints a terminal summary.
- Integrated the analyzer with `fure.memory` for evidence-version tracking and residual assessment. The deterministic synthetic example demonstrates `CURRENT → STALE → CURRENT`; insufficient windows are flagged `INSUFFICIENT_EVIDENCE`, and stale/insufficient evidence adds `HUMAN_REVIEW_REQUIRED`.
- Safety boundary: `offline_analysis_only=True`; `actuation_authorized=False`. The analyzer accepts local CSV paths or `--synthetic-csv` only. No robot connection, network socket, ROS, SDK, command, or actuation interface was added.
- Added `tests/test_offline_telemetry_analyzer.py` with 5 focused tests. In the isolated local validation harness, `python -m compileall -q fure experiments tests` completed successfully and `pytest` reported **5 passed**. These counts apply only to the analyzer-focused harness, not the complete repository test suite.
- `ruff check fure experiments tests`: **NOT RUN** — Ruff was not installed in the execution environment. Full-repository compile/test verification also remains pending because a repository checkout could not be obtained in this session. No full-suite pass is claimed.
- Updated `README.md` with research-stage positioning, the Seed 401 MuJoCo/robosuite simulation-only calibration result and limitations, a qualified prior-art comparison covering RoboMemArena, VLA policies, and one-shot system identification, and offline analyzer quickstarts. The prior-art table is a positioning summary, not an exhaustive novelty or freedom-to-operate review.
- PR #6 remains open and unmerged by design; the founder plans to merge it manually after review. Do not merge it as part of this work.
- **Next-step schedule reminders:** (1) founder manually merges PR #6 on GitHub after review; (2) resume UTD outreach in early January 2027 with the simulation-only evidence boundary explicit; (3) finalize the January 15, 2027 sprint deck and obtain parent/guardian sign-off before external funding or legal discussions.
- No live robot monitor or robot-connected feature was created. No physical-hardware validation, safety certification, or operational authorization is claimed.

### 2026-12-18 — ANALYZER PR OPENED; CI VERIFIED; SUPERSEDED PRS CLOSED

- **PR #6 merge confirmation:** GitHub confirms [PR #6](https://github.com/bio-ctrl/fure-robotics/pull/6) is `closed` and `merged=true`; merged at 2026-12-18 05:39:06 UTC. Merge commit: `5676f85228bd8a2cf40a740d449f11eb78ced64b`. The earlier entry above is a historical snapshot and remains unchanged.
- **Offline analyzer review:** opened [PR #8 — Add strictly offline CSV telemetry analysis](https://github.com/bio-ctrl/fure-robotics/pull/8) from `feat/offline-telemetry-analyzer` into `main`. Tested code head: `fa4baedd0c719cae3bc66fdf42dfcdb75e184210`.
- **GitHub Actions:** [run 50366032112](https://github.com/bio-ctrl/fure-robotics/actions/runs/50366032112) for PR #8 completed with overall conclusion **SUCCESS**; both `pytest` and `robosuite-smoke` jobs concluded success.
- **Exact code-check receipts from the `pytest` job:**
  - `python -m compileall -q fure experiments tests` — **PASS**, exit success; all three requested trees compiled with zero reported errors. Quiet mode does not emit a per-file compilation count.
  - `ruff check fure experiments tests` — **PASS**, output: `All checks passed!` (zero lint findings).
  - `pytest` — **69 passed in 0.89s** (full repository test collection: 69 items).
- **Robotics-environment unit-test receipt:** `pytest -q` — **69 passed in 0.66s**. The existing workflow then ran its configured robosuite smoke and Panda calibration command. Its output states calibration did not pass and held-out seeds 11/23/37 were not run; the workflow's green job status is not a claim of manipulation success. This simulation workflow is not part of the offline analyzer's function or its verification criteria.
- **Superseded review cleanup:** closed [PR #2](https://github.com/bio-ctrl/fure-robotics/pull/2) and [PR #3](https://github.com/bio-ctrl/fure-robotics/pull/3), adding explanatory comments that their earlier work was superseded/consolidated through the later implementation and PR #5. These PRs were closed, not merged by this housekeeping action.
- **PR #7:** left open and in draft state, unchanged.
- **Merge state:** PR #8 remains open for owner review/merge. PR #6 is already merged. No other branch or repository was changed in this housekeeping step.

### 2026-12-18 — CROSS-EMBODIMENT OFFLINE SDK, TRANSFER BENCHMARK, AND OEM EVIDENCE TOOLING VERIFIED

- **Branch / review:** implemented on `feat/cross-arm-offline-sdk`; opened [PR #9 — Add cross-embodiment offline telemetry SDK and evidence tooling](https://github.com/bio-ctrl/fure-robotics/pull/9) targeting `main`. The tested source head was `fdbf67014411e4f6659d3286bf658c1edcc4ebeb`. PR #9 remains open for review; no merge is claimed.
- **New ingestion adapter:** added `fure/adapters/offline_telemetry_ingest.py` and `tests/test_offline_telemetry_ingest.py`. The pure-Python normalizer accepts local CSV/JSON records using explicit Fure export profiles for Franka Panda, UR5e, and LeRobot SO-101, then emits immutable `OfflineTelemetryFrame` records with canonical timestamps, embodiment, object ID, force magnitudes, metre-based EEF position, and contact state.
- **Fail-closed schema validation:** missing or unexpected columns, malformed booleans, non-finite values, negative force magnitudes, non-monotonic timestamps, and nested command/actuation-like field names are rejected. Every frame and adapter module fixes `offline_analysis_only=True` and `actuation_authorized=False`. The profiles are Fure export contracts, not native vendor SDK schemas.
- **Cross-arm benchmark:** added `experiments/cross_arm_offline_transfer.py`, `tests/test_cross_arm_offline_transfer.py`, and deterministic CSV fixtures under `experiments/data/cross_arm/`:
  - Session A — synthetic Panda fixture: mean normal-force signature **10.000 N**; establishes `v1 CURRENT`.
  - Session B — synthetic SO-101 fixture: mean **10.024 N**; reuses `v1` with **0 false-stale alarms**.
  - Session C — synthetic UR5e changed-condition fixture: mean **15.000 N** (+50% versus Session A) and tangential/normal proxy **0.120** versus **0.250**; residual check marks `v1 STALE`, bounded evidence is accepted, and `v2 CURRENT` is appended.
  - High-noise Session C: change is detected, evidence quality fails the configured sample-spread bound, and the result remains `INSUFFICIENT_EVIDENCE` with `HUMAN_REVIEW_REQUIRED`; no `v2` is created.
- **OEM/lab documentation and evidence bundle:** added `docs/OEM_INTEGRATION_GUIDE.md`, `experiments/generate_investor_evidence_bundle.py`, `experiments/INVESTOR_EVIDENCE_BUNDLE.json`, and `tests/test_investor_evidence_bundle.py`. Updated `README.md`, `fure/adapters/__init__.py`, and `.github/workflows/tests.yml` to document the offline-only scope and run the transfer/high-noise fixtures plus bundle generation in CI.
- **Fixture provenance limitation:** all four committed Panda/UR5e/SO-101 CSVs are deterministic synthetic acceptance fixtures, not physical robot recordings. The numeric transfer results establish expected software behavior on those fixtures only; they do not demonstrate physical cross-arm transfer, calibrated force sensing, hardware performance, an OEM evaluation, or a UT Dallas partnership.
- **GitHub Actions verification:** [run 50369567341](https://github.com/bio-ctrl/fure-robotics/actions/runs/50369567341) completed with overall conclusion **SUCCESS** on source head `fdbf67014411e4f6659d3286bf658c1edcc4ebeb`. Both jobs concluded success.
  - `python -m compileall -q fure experiments tests` — **PASS**, zero reported compilation errors.
  - `ruff check fure experiments tests` — **PASS**, output `All checks passed!`.
  - Full repository `pytest` — **87 passed in 1.14s**.
  - Robotics-dependency environment `pytest -q` — **87 passed in 1.33s**.
  - Standard and high-noise cross-arm offline benchmark CLI runs — **PASS**; investor evidence generator — **PASS, 4/4 fixture acceptance checks**.
- **Uploaded CI artifacts:** [cross-arm offline evidence ZIP](https://github.com/bio-ctrl/fure-robotics/actions/runs/50369567341/artifacts/17259855252) and [repeated-session benchmark ZIP](https://github.com/bio-ctrl/fure-robotics/actions/runs/50369567341/artifacts/17258867160).
- **Scope isolation:** no changes were made to PR #7 / `fix/ur5e-grasp-alignment` or `feat/lerobot-so101-adapter`. No live robot connection, ROS interface, network/serial transport, command publisher, motor driver, or actuation path was added.
- **Next evidence gate:** obtain provenance-documented, previously recorded and appropriately de-identified lab CSV/JSON exports for each embodiment; validate the export mappings and sensor calibration offline before making any real-data transfer claim.


### 2026-12-18 — README GENERATIONAL PHYSICAL-MEMORY THESIS AND EVIDENCE SUMMARY

- Updated the README hero and core thesis to position Fure as a research-stage, hardware-agnostic physical-memory layer for embodied AI. The long-term middleware architecture is explicitly distinguished from the currently implemented offline CSV/JSON SDK; no live robot integration, planning interface, or controller authorization is claimed.
- Added a qualified comparison covering custom tactile hardware, single-shot impedance/slip controllers, VLA/vision policies, and general robotic-memory benchmarks (including RoboMemArena). The comparison is framed as complementary research scope, not proof of superiority or novelty.
- Surfaced existing evidence with its limitations: Seed 401 Panda Lift split-screen (MuJoCo/robosuite simulation-only; baseline 3.1345 mm vs. Fure 0.6707 mm simulated post-perturbation slip; one illustrative calibration seed, aggregate gate not passed); repeated-session PME v0.4 high-noise benchmark (4 vs. 12 probe episodes across four-session sequences; 1.587% vs. 5.284% mean absolute relative error; 119/120 vs. 66/120 observations within 5%; simulated one-dimensional mass-identification only); cross-embodiment Panda → SO-101 → UR5e results remain synthetic-fixture acceptance tests only.
- **Latest full-repository CI receipt available at this update:** [GitHub Actions run 50369567341](https://github.com/bio-ctrl/fure-robotics/actions/runs/50369567341), source head `fdbf67014411e4f6659d3286bf658c1edcc4ebeb), completed successfully before this README-only PR. `python -m compileall -q fure experiments tests`: **PASS** (zero reported errors); `ruff check fure experiments tests`: **PASS** (`All checks passed!`, zero findings); full-repository `pytest`: **87 passed in 1.14s**; robotics-environment `pytest -q`: **87 passed in 1.33s**.
- Opened [PR #10 — Clarify Fure's generational physical-memory thesis and evidence](https://github.com/bio-ctrl/fure-robotics/pull/10) from `docs/generational-thesis-readme` into `main`. README commit: `106e426e09dc02557571e378e9182c85b5f4878d`. The PR changes README.md only; no Python source, tests, or workflow files changed.
- **PR-head CI status:** as of this ledger update, GitHub reports no Actions workflow run or commit status for PR #10's head SHA. The 87-test receipt above is the latest verified full-suite result on the same code lineage, not a fresh execution on PR #10. A new PR-head run remains unconfirmed; no claim of fresh local execution is made.
- Evidence boundary remains explicit: no physical-hardware validation, OEM customer, commercial deployment, 50 ms end-to-end latency, sim-to-real transfer, or certified safety performance is claimed. All offline tools retain `offline_analysis_only=True` and `actuation_authorized=False`.
- Parked PR #7 / `fix/ur5e-grasp-alignment` and `feat/lerobot-so101-adapter` were not modified.


### 2026-12-18 — OFFLINE PHYSICAL-MEMORY OS DEMO POST-PROCESSOR AND ARTIFACT WORKFLOW

- Created `experiments/render_fure_physical_memory_demo.py` as a media-only post-processor. It reads the previously rendered Seed 401 MP4 and its companion JSON from the existing successful artifact run [50231646751](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231646751), then adds presentation overlays using ImageIO and Pillow. It does not import or execute the simulator, manipulation experiment, controller, robot SDK, or hardware interface.
- Source artifact provenance: [artifact 17197282323](https://github.com/bio-ctrl/fure-robotics/actions/runs/50231646751/artifacts/17197282323), `fure-seed401-splitscreen-mp4`; source workflow reports a 1920x1080 H.264, 20 fps, 108-frame, 5.4-second MuJoCo/robosuite Seed 401 replay. Seed 401 remains one illustrative calibration trial; aggregate calibration gate did not pass and held-out seeds 11/23/37 remain unrun.
- Added `tests/test_render_fure_physical_memory_demo.py` covering 1920x1080 composition, source safety validation, CURRENT/STALE/CURRENT sequence presentation, MP4 export/decode, and per-frame JSON safety flags.
- Added `.github/workflows/render-fure-physical-memory-os-demo.yml`. It downloads the existing recorded artifact from run 50231646751, installs media-only dependencies (no robosuite/MuJoCo simulation stack), runs focused renderer checks, creates `fure_physical_memory_os_demo.mp4` and `fure_physical_memory_os_demo.json`, verifies the output, and uploads artifact `fure-physical-memory-os-demo-mp4`.
- HUD disclosures: `simulation_only=True` and `actuation_authorized=False` are emitted for every output frame and in the JSON summary. The Seed 401 slip numbers are shown as recorded final run metrics, not invented per-frame live counters. The cross-embodiment ticker is explicitly labelled an offline/synthetic schema-scope benchmark, not physical transfer evidence. Contact-wrench values remain simulator-derived proxies, not calibrated sensor readings.
- **Verification:** GitHub Actions [run 50375156939](https://github.com/bio-ctrl/fure-robotics/actions/runs/50375156939) completed with conclusion **SUCCESS** on renderer/test source head `3ca6c6ed38ea47bef3c6872f33df78193b6208d1`. Focused `python -m compileall -q experiments/render_fure_physical_memory_demo.py tests/test_render_fure_physical_memory_demo.py` — **PASS** (zero reported errors); focused `ruff check experiments/render_fure_physical_memory_demo.py tests/test_render_fure_physical_memory_demo.py` — **PASS** (`All checks passed!`, zero findings); focused `pytest -q tests/test_render_fure_physical_memory_demo.py` — **3 passed in 0.54s**. This workflow did not run repository-wide compileall, Ruff, or full pytest; no full-suite pass is claimed. The first two workflow attempts failed during test collection because the pytest console entry point omitted the repository root from `sys.path`; the test now adds the root explicitly, and run 50375156939 verifies the corrected source.
- **Scope isolation:** no edits to `fix/ur5e-grasp-alignment`, PR #7, or `feat/lerobot-so101-adapter`. No simulation trajectory was generated or changed; this deliverable only post-processes the previously recorded video artifact. No physical-hardware validation, actuation authorization, or certified safety claim is made.

- **Rendered artifact:** run 50375156939 uploaded [artifact 17260873352 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50375156939/artifacts/17260873352). Workflow verification decoded the first frame as 1920x1080 RGB and verified all 108 frame records carry `simulation_only=True` and `actuation_authorized=False`; output is H.264 MP4 with companion JSON.

### 2026-12-18 — THREE-COLUMN PHYSICAL-MEMORY OPS UI AND DUAL-ASPECT EXPORTS

- **Branch / review:** implemented on `feat/physical-memory-ops-ui-v2`; opened [PR #12 — Add three-column physical-memory ops HUD and dual-aspect exports](https://github.com/bio-ctrl/fure-robotics/pull/12) targeting `main`. PR #12 is open and unmerged.
- **Renderer:** upgraded `experiments/render_fure_physical_memory_demo.py` to compose a dark three-column landscape command-center HUD and a vertically stacked mobile HUD. The landscape view has the recorded Seed 401 split-screen replay, structured telemetry/status table, and sequential state-machine / embodiment schema panel. The portrait layout stacks replay, telemetry, and pipeline panels. Both show the fail-closed actuation lock.
- **Recorded Seed 401 results:** source JSON raw values were baseline slip `3.1344989515773083 mm` and Fure slip `0.6706631785764254 mm`; the HUD displays the approved four-decimal values **3.1345 mm** and **0.6707 mm**, or **78.6% lower** for this single illustrative simulation trial. The renderer validates that the source values round to those four-decimal values. The aggregate calibration gate did not pass; this is not confirmatory evaluation or physical-hardware evidence.
- **Separate PME v0.4 benchmark:** displays **4 vs 12 probe episodes (-66.7%)** and **1.587% vs 5.284% high-noise error** as separate repeated-session benchmark results, not as Seed 401 measurements.
- **State-machine and embodiment disclosure:** displays the ordered `CURRENT → STALE → CURRENT` sequence. The source artifact contains no transition timestamps, so node lighting is an editorial sequence visualization, not event-time synchronization. Panda → SO-101 → UR5e is labelled synthetic/offline schema benchmark scope only. Humanoid(s) are shown as future targets, explicitly unverified.
- **Tests:** updated `tests/test_render_fure_physical_memory_demo.py` to render and decode both aspect ratios, validate frame counts and 20 fps metadata, and assert top-level plus per-frame `simulation_only=True` / `actuation_authorized=False` values.
- **Workflow:** added `.github/workflows/render-fure-memory-demo.yml` to install development/media dependencies, run full-repository checks, download the already-recorded Seed 401 source artifact, render both MP4s plus JSON, verify dimensions/frame counts/safety flags, and upload the combined artifact. It does not launch a simulator or robot-control experiment.
- **Successful CI / export receipt:** [GitHub Actions run 50377045695](https://github.com/bio-ctrl/fure-robotics/actions/runs/50377045695) completed with conclusion **SUCCESS** on implementation source head `c81de5adc205428941a808eab0939c73301f8b8f`.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS**, `All checks passed!`, zero findings.
  - Full-repository `pytest` — **90 passed in 2.21s**.
  - Both outputs decoded and validated at **1920×1080** and **1080×1920**, **20 fps**, **108 frames** each, valid MP4 containers, matching frame counts, and all 108 safety records set to `simulation_only=True` and `actuation_authorized=False`. Renderer configures H.264 / libx264 encoding.
- **Uploaded output:** run 50377045695 uploaded [artifact 17262693504 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50377045695/artifacts/17262693504), containing `fure_physical_memory_os_demo_16x9.mp4`, `fure_physical_memory_os_demo_9x16.mp4`, and `fure_physical_memory_os_demo.json`. Both videos have 108 frames; the JSON contains the two video manifests and 108 per-frame safety records.
- **Correction history:** earlier workflow attempts caught an overly strict raw-float comparison and an unused import after that comparison changed. The renderer was corrected to validate source values at displayed four-decimal precision and the import was removed; run 50377045695 verifies the final renderer/test source.
- **PR workflow safety:** the repository's default PR workflow includes a separate robosuite manipulation/calibration simulation job. The PR head therefore uses the `[skip ci]` commit convention, and the dedicated offline workflow above supplies the requested full compile, lint, pytest, and export evidence. A workflow comment records this scope reason.
- **Evidence and safety boundaries:** all outputs are post-processed replays of a previously recorded MuJoCo/robosuite artifact. No new simulation trajectory was generated; no simulator, manipulation experiment, controller, robot SDK, driver, live robot connection, or actuation path was executed or added. Contact-wrench values remain simulator-derived proxies, not calibrated sensor data. No human-like sentience, physical transfer, physical-hardware validation, or certified safety claim is made.
- **Scope isolation:** no edits to `fix/ur5e-grasp-alignment`, PR #7, or `feat/lerobot-so101-adapter`. No other repository or parked branch was changed.

### 2026-12-18 — FURE REPOSITORY SHOWCASE, READ-ONLY CLI, AND CINEMATIC OFFLINE MEDIA

- **Branch:** implemented on `feat/supercharge-fure-showcase`, based on the then-current `main`. The working tree changes are limited to the README, offline showcase CLI, media-only renderer, package metadata, tests, and the dedicated offline media workflow.
- **Cinematic presentation upgrade:** `experiments/render_fure_physical_memory_demo.py` now applies a restrained contrast / slate color grade to frames from the existing recorded Seed 401 MP4, adds a moving cursor on a labelled schematic sparkline, and improves recorded-slip progress bars within the 3-column Ops HUD. The vertical layout carries the same schematic cue and recorded metrics. The sparkline is explicitly a visual motif, not measured residual telemetry.
- **No 3D scene or simulation rewrite:** the requested aesthetic improvement was implemented strictly as post-production of the existing RGB recording. MuJoCo floor/skybox, scene lighting, shadows, camera pose, robot geometry, contact, controller, and simulator state were not changed. No new simulator launch, robot manipulation, trajectory generation, or live hardware interaction occurred. No physical-hardware validation is claimed.
- **Exports:** generated `fure_physical_memory_os_demo_16x9.mp4` (1920×1080, H.264/libx264, 20 fps, 108 frames), `fure_physical_memory_os_demo_9x16.mp4` (1080×1920, H.264/libx264, 20 fps, 108 frames), `fure_physical_memory_os_demo_preview.gif` (480×270 looping GIF, 19 sampled frames, under 5 MB), and `fure_physical_memory_os_demo.json`. The source is the existing Seed 401 recorded artifact, not a new run.
- **Safety manifest:** the demo JSON root, both video manifests, MP4 per-frame safety records, and GIF preview/per-frame records include `simulation_only=True`, `offline_analysis_only=True`, and `actuation_authorized=False`. The render HUD exposes these fail-closed flags. The CLI module independently hard-locks the same three values.
- **Read-only showcase CLI:** added `fure/cli.py`, registered the `fure-demo` entry point in `pyproject.toml`, and added package discovery for `experiments` plus packaged PME report and synthetic CSV fixtures.
  - `fure-demo --benchmark` reads the committed PME v0.4 results JSON and prints the low- and high-noise comparisons. It does not launch MuJoCo. High-noise recorded values remain **4 vs 12 probe episodes (-66.7%)** and **1.587% vs 5.284%** mean absolute relative error.
  - `fure-demo --cross-arm` runs the deterministic local synthetic CSV fixture suite, including the high-noise fail-closed case. The high-noise case remains `INSUFFICIENT_EVIDENCE`; this does not establish physical Panda → SO-101 → UR5e transfer.
  - `fure-demo --analyze-csv PATH` delegates to the existing read-only analyzer for a previously recorded local CSV. `python -m fure.cli` is also supported.
- **README / data room:** added a Mermaid architecture diagram that explicitly depicts the Foundation/VLA → Fure → controller path as a long-term integration target, not a deployed API. Added the three-command quickstart, CI/Python/license/actuation badges, links to `docs/OEM_INTEGRATION_GUIDE.md` and `experiments/INVESTOR_EVIDENCE_BUNDLE.json`, and embedded `docs/assets/fure_physical_memory_os_demo_preview.gif`. The license badge truthfully says no license has been selected.
- **Tests:** added `tests/test_cli.py` for archived benchmark display, offline fixture behavior, local CSV analysis, and safety constants. Extended `tests/test_render_fure_physical_memory_demo.py` to validate the visual render, both aspect ratios, GIF output, frame counts, and safety flags.
- **Successful validation:** GitHub Actions [run 50379525930](https://github.com/bio-ctrl/fure-robotics/actions/runs/50379525930) completed with conclusion **SUCCESS** on renderer/CLI/package source head `6caf6931b796c552cfd7c3af959ed13324d237b4`.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS**, `All checks passed!`.
  - Full repository `pytest` — **95 passed in 2.30s**.
  - `fure-demo --benchmark` and `fure-demo --cross-arm` — **PASS**; high-noise synthetic fixture remains fail-closed.
  - Both MP4s decoded and verified at the requested dimensions and 20 fps, each with 108 frames. The preview GIF was verified as 480×270 and below 5 MB. All MP4/GIF manifest and per-frame safety records passed.
- **Final downloadable CI bundle:** [run 50379525930 artifact 17263432321 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50379525930/artifacts/17263432321) contains both H.264 exports, the looping GIF, and the JSON safety manifest.
- **README preview asset:** the workflow successfully committed `docs/assets/fure_physical_memory_os_demo_preview.gif` through a regular non-force fast-forward push after rebasing the generated asset commit onto the latest feature-branch head.
- **Evidence boundaries:** Seed 401 remains one illustrative MuJoCo/robosuite calibration trial; the aggregate calibration gate did not pass. Displayed slip numbers are recorded final-run metrics, not per-frame live counters. PME v0.4 statistics are a separate deterministic simulated one-dimensional benchmark. Cross-embodiment input data are synthetic offline CSV fixtures. No human-like sentience, OEM contract/customer, physical transfer, physical-hardware validation, or certified safety performance is claimed.
- **Scope isolation:** no changes to PR #7 / `fix/ur5e-grasp-alignment` or `feat/lerobot-so101-adapter`. No other repository or parked branch was changed.
- **Review handoff:** a follow-up append-only note will record the created PR number and URL after the review request is opened. The PR head is marked to skip the repository's separate default robosuite manipulation/calibration workflow; this dedicated offline workflow is the verification receipt for this presentation/CLI change.

### 2026-12-18 — SHOWCASE SUPERCHARGE PR OPENED

- Opened [PR #13 — Supercharge Fure README, CLI, and offline visual showcase](https://github.com/bio-ctrl/fure-robotics/pull/13) from `feat/supercharge-fure-showcase` into `main`.
- PR #13 is open and unmerged for review. The implementation and artifact evidence are recorded in the preceding 2026-12-18 ledger entry. The successful dedicated offline workflow is [run 50379525930](https://github.com/bio-ctrl/fure-robotics/actions/runs/50379525930), with output [artifact 17263432321](https://github.com/bio-ctrl/fure-robotics/actions/runs/50379525930/artifacts/17263432321).
- The PR head carries the `[skip ci]` convention so GitHub does not trigger the repository's separate robosuite manipulation/calibration PR workflow. The dedicated offline workflow completed the full repository compile, Ruff, pytest, CLI, and visual export checks. No manipulation simulation was run for this showcase upgrade.
- PR #7 / `fix/ur5e-grasp-alignment` and `feat/lerobot-so101-adapter` remain untouched.

### 2026-12-18 — SAFETY SCOPE CLARIFICATION

- The showcase renderer, its MP4/GIF/JSON outputs, and the new `fure-demo` CLI enforce the stated fail-closed flags within their own scope. This change does **not** claim that every historical experiment or robot-facing script in the repository was globally audited or retrofitted with all three constants. Those legacy scripts were not modified or executed as part of this offline showcase work.

### 2026-12-18 — MINIMALIST HARDWARE REVEAL FILM / CINEMATIC SEED 401 POST-PROCESSOR

- **Branch / PR:** implemented on `feat/optimus-reveal-grade`; review request [PR #14 — Create minimalist Fure hardware reveal film](https://github.com/bio-ctrl/fure-robotics/pull/14) targets `main` and remains open / unmerged.
- **Visual direction:** replaced the three-column Ops dashboard with a pitch-black minimalist film frame, tracked white wordmark, muted silver disclosure typography, thin charcoal hairlines, and two clean recorded comparison viewports. The baseline viewport receives a cool desaturated grade and crimson indicator; the Fure viewport receives a crisp studio grade and an ice-blue → amber → emerald state indicator.
- **Cinematic processing:** high-contrast S-curve and radial vignette are applied to the archived Seed 401 RGB pixels only. The existing source is treated as a recorded side-by-side comparison; left/right source halves are retained in separate viewports. The state indicator follows the recorded CURRENT → STALE → CURRENT labels as an editorial sequence only; the source has no transition timestamps.
- **Hero metrics / footer:** large 3.13 mm baseline and 0.67 mm Fure metrics (exact 3.1345 mm / 0.6707 mm retained in JSON), -78.6% comparison, PME v0.4 4 vs 12 probes (-66.7%), high-noise error 1.59% vs 5.28%, and Panda → SO-101 → UR5e (offline schema) disclosure.
- **Four generated media assets:** `fure_physical_memory_os_demo_16x9.mp4` (1920×1080, H.264/libx264, 20 fps), `fure_physical_memory_os_demo_9x16.mp4` (1080×1920, H.264/libx264, 20 fps), `fure_physical_memory_os_demo_preview.gif` (480×270 looping preview, under 5 MB), and `fure_physical_memory_os_demo.json`. Both MP4s contain the same 108 recorded source frames; the GIF samples the rendered landscape frames.
- **Fail-closed manifest:** root JSON, both video descriptors, each MP4 frame record, GIF descriptor, and each GIF frame record set `simulation_only=True`, `offline_analysis_only=True`, and `actuation_authorized=False`. The HUD footer subtly displays `simulation_only=True | actuation_authorized=False` and identifies the content as a recorded simulation with no physical hardware validation.
- **Successful verification:** dedicated GitHub Actions [run 50385409386](https://github.com/bio-ctrl/fure-robotics/actions/runs/50385409386) completed with conclusion **SUCCESS** on source/workflow head `21f8795fc78b968e36cdf1a78a396da9241113eb`.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS**, `All checks passed!`.
  - Full repository `pytest` — **96 passed in 2.52s**.
  - Both CLI / benchmark steps in the workflow and source artifact download — **PASS**.
  - Both MP4s decoded and verified at the requested dimensions, 20 fps, and matching 108-frame counts.
  - GIF verified at 480×270 and under 5 MB; root and per-frame safety flags verified.
  - Separate `robosuite-smoke` manipulation job — **SKIPPED** for this media-only PR.
- **Artifact bundle:** [run 50385409386 artifact 17265607943 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50385409386/artifacts/17265607943) contains both MP4s, the looping GIF, and JSON safety manifest.
- **README preview asset:** generated preview is published at `docs/assets/fure_physical_memory_os_demo_preview.gif` in commit `35cd6e5cd787dd4c9ef860d658ebf4ef987d089d`; the existing README embed points to this asset.
- **Workflow correction:** an earlier push run completed rendering and verification but failed at the preview publish step because `git push --ff-only` is not a supported Git option. The workflow was corrected to rebase, verify the remote branch is an ancestor, then use a normal non-force push. The subsequent run 50385409386 succeeded.
- **Evidence boundaries:** Seed 401 remains one illustrative simulation calibration trial and its aggregate calibration gate did not pass. Displayed slip values are recorded final-run metrics, not live counters. PME v0.4 values are a separate repeated-session benchmark. Panda → SO-101 → UR5e is an offline schema benchmark only, not physical transfer. No new simulation, trajectory, controller, robot SDK, live hardware, physical validation, OEM contract, sentience, or certified safety performance was introduced or claimed.
- **Scope isolation:** PR #7 / `fix/ur5e-grasp-alignment` and `feat/lerobot-so101-adapter` were not modified. The separate robosuite manipulation/calibration job was skipped for PR #14.


### 2026-12-18 — PAUSE & RESUME CHECKPOINT

**Repository baseline**
- **PR #14 merged:** [Create minimalist Fure hardware reveal film](https://github.com/bio-ctrl/fure-robotics/pull/14) was merged into `main` on 2026-12-18. Merge commit: `ae909e58d9941b1cd2cb0dc47b061de707dd29c7`. The PR source branch was `feat/optimus-reveal-grade`, head commit `3ebf9962d43bdcc42e914efda81e3faf7a90ffa3`. This merged state supersedes the earlier ledger note above saying PR #14 was open / unmerged; that historical note is intentionally retained.
- **Media deliverables:** artifact [17265607943 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50385409386/artifacts/17265607943) contains `fure_physical_memory_os_demo_16x9.mp4` (1920×1080, H.264, 20 fps), `fure_physical_memory_os_demo_9x16.mp4` (1080×1920, H.264, 20 fps), the 480×270 looping GIF preview, and the JSON safety manifest. GitHub reports the artifact exists, is not expired, and expires 2027-01-17. **Local download is not observable from GitHub and remains unconfirmed.**
- **Verification receipt:** [GitHub Actions run 50385409386](https://github.com/bio-ctrl/fure-robotics/actions/runs/50385409386) completed successfully on source/workflow commit `21f8795fc78b968e36cdf1a78a396da9241113eb`. `python -m compileall -q fure experiments tests` — PASS; `ruff check fure experiments tests` — PASS; full `pytest` — **96 passed in 2.52s**. Both MP4s were validated at their requested dimensions and 20 fps; GIF size/dimensions and root/per-frame safety flags were validated. The separate `robosuite-smoke` manipulation job was skipped because this PR was media-only.
- **Fail-closed artifact invariants:** the renderer outputs and manifest preserve `simulation_only=True`, `offline_analysis_only=True`, and `actuation_authorized=False`. These are deliverable-level guarantees for this media pipeline; they do not mean every historical robot-facing file in the repository has been globally audited.
- **Parked work:** PR #7 / `fix/ur5e-grasp-alignment` remains open and unmerged (current head `bcdcbb5daba3e4483ea5ed0391962662b6c535da`). The `feat/lerobot-so101-adapter` branch remains present (current head `61b7a09177d1ebdfc6a76f667ee7cdbc32ea6fe8`). Neither parked workstream was changed by the PR #14 merge or this checkpoint.

**Next-session resume queue — begin when the user says “hey start again”**
1. **Reconfirm delivery:** verify PR #14 remains merged into `main`; download artifact 17265607943 and confirm both the 16:9 and 9:16 MP4 files are present locally. Complete this before the artifact's 2027-01-17 expiration.
2. **Pre-seed materials and legal readiness — deadline 2027-01-15:** finalize the 10-slide pre-seed pitch deck and 1-page executive memo. Complete a parent/guardian-led legal-readiness review and USPTO trademark-readiness check, including appropriate adult/professional review before any legal filing or commitment.
3. **Outreach — start 2027-01-02:** prepare and send personalized, parent/guardian-aware outreach emails with the reveal video to UT Dallas robotics faculty **Prof. Yu Xiang, Prof. Justin Ruths, and Prof. Yonas Tadesse**, and to youth-founder funding prospects **1517 Fund** and **Emergent Ventures**. The objective is to ask about feedback, youth-founder grant/pre-seed pathways, and the possibility of institutionally approved, supervised physical Panda / SO-101 lab validation. Clearly distinguish the existing offline schema benchmark and recorded simulation evidence from any future physical validation; do not imply hardware validation has already occurred.
4. **Maintain workstream isolation:** leave PR #7 / `fix/ur5e-grasp-alignment` and `feat/lerobot-so101-adapter` parked unless they are explicitly selected as the next task. Keep any future physical lab activity subject to parent/guardian involvement, institutional permission, and the lab's own safety review; this checkpoint does not authorize unsupervised operation or robot actuation.

**Resume rule:** on “hey start again,” read this checkpoint and the latest repository state first, verify the artifact download, then continue the dated pitch/legal/outreach queue without rewriting historical STATUS.md entries.


### 2026-12-18 — MULTI-OBJECT GENTLE INTUITION / OPEN-SOURCE ECOSYSTEM DELIVERY

**Branch / PR**
- Workstream: `feat/baymax-multi-object-os`, created from `main` at baseline commit `6de8d3cf9c235b3f1bda67a57f31427b92a7eb4b`.
- Opened [draft PR #16 — Concept visualization: Multi-Object Gentle Intuition + open-source ecosystem](https://github.com/bio-ctrl/fure-robotics/pull/16), targeting `main`. It is open, draft, and unmerged. This PR is explicitly described as a concept visualization—not a MuJoCo / robosuite manipulation simulation.
- Feature implementation head before this final ledger append: `2a46bfa58bee640a511aa4ffe66444506cea040e`.
- `main` was not modified.

**Files added**
1. `experiments/render_cyberpunk_multi_object_film.py` — deterministic 9-second, 180-frame, 20 fps, 2-D concept-film renderer.
2. `tests/test_render_cyberpunk_multi_object_film.py` — output geometry, timeline, research-receipt integrity, and manifest flag tests.
3. `fure/adapters/vla_safety_wrapper.py` — value-free, non-actuating VLA/IL memory-context metadata adapter.
4. `tests/test_vla_safety_wrapper.py` — CURRENT, STALE, and missing-record fail-closed tests.
5. `docs/OPEN_SOURCE_ECOSYSTEM_MAP.md` — independently authored stack map, differentiation notes, license signals, and reuse cautions.
6. `.github/workflows/render-cyberpunk-multi-object.yml` — dedicated render, scoped test, output verification, and artifact upload workflow.
7. `STATUS.md` — this append-only ledger update; no prior section was edited or removed.

**Truthful scope and fail-closed invariants**
- The three object sequences are a **CONCEPT VISUALIZATION** produced by 2-D compositing. The renderer does not import or execute MuJoCo, robosuite, a Panda model, a robot SDK, a grasp policy, a force controller, a probe routine, or a hardware interface.
- Grape force, cylinder friction, and payload mass values are explicitly illustrative scenario inputs, not measured multi-object telemetry. The manifest sets `measured_multi_object_telemetry=null` and each frame sets its measured telemetry flag to false.
- Root code/manifest and every rendered frame preserve `simulation_only=True`, `offline_analysis_only=True`, and `actuation_authorized=False`. Manifest also records `physics_simulation_executed=False`, `mujoco_executed=False`, `robosuite_executed=False`, `robot_model_loaded=False`, and `robot_control_executed=False`.
- The VLA wrapper reads only memory status, version, and evidence count. It always returns `HUMAN_REVIEW_REQUIRED`, `policy_execution_allowed=False`, `safe_force_bounds=None`, and `actuation_authorized=False`. It accepts no action payload and provides no force recommendation or robot command interface. It is not a validated universal-arm middleware or certified safety layer.
- No physical robot was operated and no physical validation, universal cross-arm compatibility, or No Crush / No Drop performance claim was established.

**Separate historical evidence receipts**
- **Seed 401:** exact recorded values retained in the manifest: 3.1345 mm baseline slip and 0.6707 mm Fure slip (displayed as 3.13 mm and 0.67 mm). This remains one illustrative calibration trial; the aggregate calibration gate did **not** pass. It does not validate the three concept scenes.
- **PME v0.4:** historical METIS PME v0.4 record reports 4 `metis_memory` vs 12 `cold_start` mean probe episodes per four sessions, across two noise levels and 30 trials per noise level. Historical naming and attribution are retained. This is separate from the multi-object concept film and is not a physical contact-safety result.

**Open-source attribution review**
- MuJoCo Playground: repository-root Apache-2.0 license checked.
- LeRobot: repository-root Apache-2.0 license checked; upstream LICENSE also contains third-party MIT notices for derived components.
- robosuite: repository-root MIT license checked; its LICENSE notes a partial MuJoCo implementation under Apache-2.0.
- RoboMemArena: project/repository reviewed as a 26-task robotic-memory benchmark; no repository-root LICENSE file was found at the checked public path. Its code/data/assets are not reused; verify applicable terms before any future adoption.
- No upstream source code, weights, robot models, datasets, images, or substantial text was copied into this change. The ecosystem document links the upstream projects and their license files.

**Verification and artifact receipts**
- First render workflow [run 50442851217](https://github.com/bio-ctrl/fure-robotics/actions/runs/50442851217): compileall and Ruff passed; scoped pytest reported 63 passed / 2 failed. The two failures were a test sampling the grid/background intersection at pixel (0,0), not renderer output failures. The test was corrected to sample an unadorned background pixel.
- Corrected workflow [run 50442958020](https://github.com/bio-ctrl/fure-robotics/actions/runs/50442958020) completed with **SUCCESS** on `2a46bfa58bee640a511aa4ffe66444506cea040e`.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS** (`All checks passed!`).
  - Scoped pytest — **65 passed in 2.79s**. The manipulation-specific modules `tests/test_manipulation_showdown.py`, `tests/test_recovery_loop.py`, and `tests/test_robosuite_adapter.py` were intentionally excluded; the complete unfiltered repository suite was not run for this presentation / metadata-only scope.
  - Landscape MP4: `fure_cyberpunk_multi_object_16x9.mp4`, 1920×1080, H.264, 20 fps, 180 frames.
  - Portrait MP4: `fure_cyberpunk_multi_object_9x16.mp4`, 1080×1920, H.264, 20 fps, 180 frames.
  - JSON manifest: `fure_cyberpunk_multi_object.json`; both videos and root/per-frame safety flags passed workflow verification.
- Artifact [17291365811 — fure-cyberpunk-multi-object-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50442958020/artifacts/17291365811) contains both MP4s and the JSON manifest. GitHub reported it present and not expired; stated expiry is **2027-01-18**.

**Scope isolation**
- PR #7 / `fix/ur5e-grasp-alignment` remains open and unmerged; its head remains `bcdcbb5daba3e4483ea5ed0391962662b6c535da`.
- `feat/lerobot-so101-adapter` remains at `61b7a09177d1ebdfc6a76f667ee7cdbc32ea6fe8`.
- PR #15 remains open / draft / unmerged at `330464530e2bbc097dc8f7275a2a3d4b4074eb46`.
- None of these parked workstreams was modified by this branch.

**Next steps and schedule reminders**
1. Review PR #16 with its concept-only evidence boundary intact; keep it draft until its intended use and scope are agreed. Do not present the film as a physical or simulated manipulation result.
2. Download and inspect artifact 17291365811 before its 2027-01-18 expiry.
3. For any future research comparison, define an independently reviewed offline evaluation protocol and provenance format first. Any real-world work must be separately designed, institutionally approved, parent/guardian-supervised, and performed by appropriately qualified lab personnel; this branch authorizes no actuation.
4. Preserve the existing roadmap reminders: begin parent/guardian-aware research/funding outreach from 2027-01-02; finalize the 10-slide pitch deck, 1-page memo, and parent/guardian-led legal / USPTO trademark-readiness review by 2027-01-15.

**Resume cue:** on “hey start again,” read this final section, confirm PR #16 and the artifact state, then pick up the review and outreach preparation without rewriting prior STATUS.md history.


### 2026-12-18 — FAST FOUR-OBJECT MICRO-TOUCH STUDIO CONCEPT FILM

**Branch / PR**
- Workstream: `feat/fast-micro-touch-sim`, based on the repository `main` state read before changes.
- Opened [draft PR #17 — Fast four-object micro-touch studio concept film](https://github.com/bio-ctrl/fure-robotics/pull/17), targeting `main`.
- Final implementation and CI-scope commit before this ledger-only append: `c8350642ebe3334cd407e5a34ea0636806d6edb2`.
- `main` was not modified by this work.

**Files added / changed**
1. `experiments/render_fast_micro_touch_sim.py` — deterministic 2-D studio concept renderer; four consecutive object scenes, split-screen concept comparison, black-stage spotlight treatment, metallic rim-light graphic elements, rapid editorial sweep, and historical-receipt footer.
2. `tests/test_render_fast_micro_touch_sim.py` — output shape, four-scene timing, manifest integrity, illustrative-value labels, separate receipt integrity, and no-simulator-import tests.
3. `.github/workflows/render-fast-micro-touch.yml` — compile, Ruff, scoped pytest, landscape/portrait render, metadata/safety verification, and artifact upload; push, pull-request, and manual triggers.
4. `.github/workflows/tests.yml` — branch-specific exclusions for manipulation-focused test modules and a guard that skips the separate robosuite manipulation job for this presentation-only PR. Existing behavior for other branches is retained.
5. `STATUS.md` — this append-only dated entry; earlier ledger content was not rewritten.

**Visual output and exact scope**
- Four consecutive 1.5-second scenes: micro-sphere / grape-and-egg proxy; mini glass vial; hollow capsule; weighted micro-cube.
- 6-second total timeline, 180 frames at 30 fps.
- Landscape: `fure_fast_micro_touch_16x9.mp4`, 1920×1080, H.264.
- Portrait: `fure_fast_micro_touch_9x16.mp4`, 1080×1920, H.264.
- Manifest: `fure_fast_micro_touch.json`.
- Presentation uses a pure-black stage, blurred overhead spotlight falloff, chrome-like abstract highlight motifs, and fast editorial sweep accents. These are 2-D visual effects; they do not represent a functional gripper or an object-transfer trajectory.
- The four comparison panels are storyboard concepts, not executed fixed-gain or memory-aware controller trials. CURRENT / STALE labels are editorial states only.

**Illustrative values and arithmetic**
- Micro-sphere / grape-and-egg proxy: radius 14 mm, mass 0.015 kg, 0.60 N illustrative ceiling.
- Mini vial: radius 12 mm, mass 0.040 kg, friction coefficient 0.09.
- Hollow capsule: size 18 mm, mass 0.010 kg, illustrative low-stiffness label.
- Weighted micro-cube: size 20 mm, mass 0.180 kg. This is **18×** the 0.010 kg capsule mass, not 12×; the renderer labels the arithmetic accurately.
- Every scenario value is explicitly marked illustrative and unmeasured. The manifest root and every frame set `concept_visualization=True`, `simulation_only=True`, and `actuation_authorized=False`.

**Evidence boundary**
- No MuJoCo or robosuite physics was executed by this renderer; no robot model, policy, trajectory, controller, contact probe, force-control path, SDK, driver, or hardware interface is imported or run.
- Root manifest records `mujoco_executed=False`, `robosuite_executed=False`, `robot_model_loaded=False`, and `robot_control_executed=False`.
- Measured contact-force and slip fields are `null`; per-frame measured force and slip are also `null`.
- Seed 401 is displayed separately as 3.1345 mm baseline vs 0.6707 mm Fure recorded slip. It remains one historical illustrative trial; its aggregate calibration gate did **not** pass.
- PME v0.4 is displayed separately as 4 memory vs 12 cold-start mean probe episodes per four sessions. It is a historical METIS benchmark, not a contact-safety result for these scenes.
- No physical hardware validation, contact-safety performance, or new measured physical-intelligence capability is claimed.

**Verification and artifact receipts**
- Dedicated render workflow [run 50444744681](https://github.com/bio-ctrl/fure-robotics/actions/runs/50444744681) completed **SUCCESS** on implementation head `c8350642ebe3334cd407e5a34ea0636806d6edb2`.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS** (`All checks passed!`).
  - Scoped non-manipulation pytest — **73 passed in 3.21s**. The manipulation-focused modules `tests/test_manipulation_showdown.py`, `tests/test_recovery_loop.py`, and `tests/test_robosuite_adapter.py` were excluded.
  - Both MP4s were decoded and checked for 180 frames, 30 fps, requested dimensions, and manifest safety flags.
- Artifact [17291627430 — fure-fast-micro-touch-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50444744681/artifacts/17291627430) contains both MP4s and the JSON manifest. GitHub reported it present, not expired, with expiry **2027-01-18**.
- Default PR checks [run 50444744682](https://github.com/bio-ctrl/fure-robotics/actions/runs/50444744682) completed **SUCCESS** on the same implementation head. The scoped pytest step reported **73 passed in 3.46s**; the separate `robosuite-smoke` job was **SKIPPED** by the new branch-specific guard. The default workflow's non-manipulation offline transfer and repeated-session benchmark steps completed.
- **CI correction disclosure:** an earlier automatic default PR run [50444657465](https://github.com/bio-ctrl/fure-robotics/actions/runs/50444657465), started before the branch-specific guard was committed, also ran the repository's pre-existing robosuite smoke and manipulation-calibration job and completed successfully. This was an unintended consequence of the repository's broad PR trigger, not part of this concept-film implementation; no physical hardware was operated. The guard is now present on this branch, and the later current-head default run skipped that job. The earlier run is not used as evidence for this deliverable.

**Scope isolation**
- PR #7 / `fix/ur5e-grasp-alignment`, `feat/lerobot-so101-adapter`, and PR #15 were not edited by this feature branch.
- PR #17 remains draft / open / unmerged. The feature branch is isolated from `main`.

**Next steps**
1. Review both aspect ratios and the JSON manifest from artifact 17291627430 before its 2027-01-18 expiry.
2. Keep PR #17 draft until the presentation, evidence labels, and scope are reviewed.
3. Any future simulator or physical-robot research must be scoped separately and receive appropriate adult, institutional, and qualified-lab oversight; this concept branch authorizes no actuation.


### 2026-12-18 — INTERACTIVE BROWSER CONCEPT SANDBOX

**Branch / PR**
- Created clean branch `feat/interactive-web-sandbox` from `main` at base commit `26b6ddd6fdc88e6ff53dac931f29820df446107e`.
- Opened [draft PR #18 — Add four-object interactive browser concept sandbox](https://github.com/bio-ctrl/fure-robotics/pull/18), targeting `main`. PR remains open, draft, and unmerged.
- Implementation head validated before this append: `892022c0c9ce83a03b046a305db0ce3b61a46a50`.
- `main` was not modified by this work.

**Files added / changed**
1. `docs/index.html` — standalone responsive browser preview with four selectable object illustrations, Panda / SO-101 / UR5e display-label selector, two concept panels, six-second storyboard timeline, and separate historical evidence footer.
2. `tests/test_interactive_web_sandbox.py` — seven focused checks for object labels, embodiment selector, run button, timestamp-based `dt`, safety flags, illustrative-only index/state labels, historical evidence caveats, and absence of robot/network control interfaces.
3. `README.md` — prominent `Interactive Browser Concept Sandbox` link to `docs/index.html`.
4. `.github/workflows/tests.yml` — presentation-only branch scoping. On this branch, compileall and Ruff remain required; pytest excludes the unrelated manipulation-focused modules `test_manipulation_showdown.py`, `test_recovery_loop.py`, and `test_robosuite_adapter.py`. The robosuite manipulation job and repeated-session MuJoCo benchmark steps are skipped for this browser-only PR. Existing behavior for other branches is retained.

**Interactive preview behavior**
- Objects: `01 · Fragile Grape`, `02 · Mini Glass Vial`, `03 · Hollow Capsule`, and `04 · Weighted 18× Micro-Cube`.
- Embodiment pills select a presentation label only; they do not load vendor adapters or establish robot connections.
- `▶ Run / Trigger Perturbation` starts only a browser-side visual storyboard. It does not create a simulated contact event, move a robot model, or send a command.
- Animation uses `requestAnimationFrame(timestamp)` and elapsed wall-clock `dt`, rather than per-frame increments, so the six-second timeline is frame-rate independent across 60 / 120 / 240 Hz displays.
- The on-page indices are unitless illustrative display values, not sensor readings. `CURRENT → STALE → CURRENT` is a scripted concept sequence, not a verified evidence-lifecycle decision.
- Explicit declarations are present in markup and JavaScript: `concept_visualization=True`, `simulation_only=True`, `actuation_authorized=False`, and `ACTUATION_AUTHORIZED = FALSE`.
- No MuJoCo / robosuite, robot model, ROS, SDK, driver, sensor stream, network API, actuator, or hardware connection is loaded by this page.

**Separate historical evidence receipts**
- **Seed 401:** the footer retains 0.6707 mm Fure-labelled vs 3.1345 mm baseline recorded slip from one illustrative MuJoCo calibration trial. The aggregate calibration gate did **not** pass. These results are not produced by this browser preview and do not validate its four visual scenes.
- **PME v0.4:** the footer retains 4 vs 12 mean probe episodes per four-session sequence from the historical METIS benchmark record. This is separate historical software/simulation evidence, not a physical contact-safety result or live sandbox telemetry.

**Verification receipts on implementation head `892022c`**
- Default CI run [50447944273](https://github.com/bio-ctrl/fure-robotics/actions/runs/50447944273) completed **SUCCESS**.
  - `python -m compileall -q fure experiments tests` — **PASS**.
  - `ruff check fure experiments tests` — **PASS** (`All checks passed!`).
  - Scoped pytest — **80 passed in 2.72s**. The three manipulation-focused modules listed above were excluded from this presentation-only scope.
  - Offline cross-arm fixture generation and investor-evidence bundle completed; bundle reported `offline_fixture_checks=4/4 PASS`, `offline_analysis_only=True`, and `actuation_authorized=False`.
  - Artifact [17293606015 — fure-cross-arm-offline-evidence](https://github.com/bio-ctrl/fure-robotics/actions/runs/50447944273/artifacts/17293606015) was uploaded and reported not expired at verification.
  - The `robosuite-smoke`, repeated-session MuJoCo benchmark, high-noise sensitivity benchmark, and benchmark artifact steps were **SKIPPED** for this presentation-only PR.
- **Test correction disclosure:** initial workflow attempt [50447870820](https://github.com/bio-ctrl/fure-robotics/actions/runs/50447870820) on earlier head `63d2312` reported 78 passed / 2 assertion failures. Both were case-normalization issues in the newly added static tests (CSS-rendered uppercase label assertion, and a camel-case API assertion after lowercasing the script). The tests were corrected in `892022c`; the corrected head passed the full scoped suite above.
- A separate pre-existing MP4 concept-render workflow was also triggered by the repository-wide PR trigger. Its render run was still in progress at the time of this ledger append; it is not required for this interactive-preview deliverable.

**Scope isolation / next steps**
- This branch is independent of the merged four-object MP4 concept film and does not modify its source renderer.
- PR #18 remains draft / open / unmerged. Do not merge automatically.
- Review the preview in a browser and keep the visual-only / illustrative-evidence boundary intact. Any future robot integration or physical testing is a separate project requiring appropriate adult, institutional, and qualified-lab oversight; this page authorizes no actuation.


### 2026-12-18 — ARTICULATED ARM CONCEPT VISUALS — FINAL LOCK

**Branch / PR**
- Workstream branch: `feat/full-articulated-arm-visuals`, created from `main` at `6fc081d2a2bffe8c7c528fc542d56ff4072664c1`.
- Opened [draft PR #19 — Replace concept tokens with static articulated arm visuals](https://github.com/bio-ctrl/fure-robotics/pull/19), targeting `main`.
- Implementation head verified by the final pre-ledger CI runs: `50433d489fa34e7b720d5d12240ade1464ec4d7c`.
- PR #19 remains open / draft / unmerged. No merge was performed.
- `main` remained at `6fc081d2a2bffe8c7c528fc542d56ff4072664c1` during implementation and verification.

**Files added / changed**
1. `docs/index.html` — replaced the crosshair / centered-token scenes in both comparison panels with a fixed two-link arm illustration, shoulder/elbow/wrist joints, wrist housing, and open parallel two-finger claw. The four object selectors, embodiment display pills, and historical-evidence footer remain.
2. `experiments/render_fast_micro_touch_sim.py` — replaced decorative finger-rim graphics with static arm / wrist / open-claw artwork across the four 45-frame object scenes.
3. `tests/test_interactive_web_sandbox.py` — added checks for both articulated SVG illustrations, two arm links per panel, wrist housing, open finger elements, absence of crosshair/orbit art, fixed geometry, delta-time lifecycle UI, and safety disclosures.
4. `tests/test_render_fast_micro_touch_sim.py` — added manifest, per-frame, and static-arm-contract assertions.
5. `.github/workflows/render-fast-micro-touch.yml` — added this branch to push rendering and validated offline-analysis, arm-contract, per-frame safety, frame-count, FPS, decode, and output-dimension requirements before artifact upload.
6. `.github/workflows/tests.yml` — includes this branch in the presentation-only non-manipulation test scope and skips the robosuite manipulation job.
7. `README.md` — updated the Interactive Browser Concept Sandbox description to describe the static arm/claw reference pose and lifecycle-only highlights.
8. `STATUS.md` — this dated append-only final checkpoint; all prior entries were retained.

**Scope and safety lock**
- The arm artwork is a **static reference pose**. It shows two links, shoulder/elbow/wrist joints, wrist housing, and an open parallel claw above each object with a visible gap.
- No robot reach, joint trajectory, gripper closure, contact, lift, perturbation, slip/drop recovery, adaptive grasp, set-down, control policy, sensor stream, robot model, SDK, ROS connection, or physical hardware action was implemented or executed. Only illustrative lifecycle labels and highlight colors vary with the browser / render timeline.
- Browser disclosure and MP4 manifest root plus every frame set `concept_visualization=True`, `simulation_only=True`, `offline_analysis_only=True`, and `actuation_authorized=False`. Explicit browser lock: `ACTUATION_AUTHORIZED = FALSE`.
- The render manifest explicitly records `robot_arm_motion_executed=False`, `gripper_motion_executed=False`, and `object_interaction_executed=False`; measured force and slip values remain `null`.
- **Seed 401** remains a separate historical single illustrative MuJoCo calibration trial: Fure-labelled slip 0.6707 mm vs baseline 3.1345 mm; aggregate calibration gate did **not** pass.
- **PME v0.4** remains a separate historical METIS benchmark receipt: 4 vs 12 average probe episodes per four-session sequence. Neither historical receipt validates the current visual scenes.

**Verification receipts — implementation head `50433d4`**
- Default CI [run 50450942325](https://github.com/bio-ctrl/fure-robotics/actions/runs/50450942325) completed **SUCCESS**.
  - Exact compile command: `python -m compileall -q fure experiments tests` — **PASS**.
  - Exact Ruff command: `ruff check fure experiments tests` — **PASS** (`All checks passed!`).
  - Non-manipulation repository pytest command: `pytest -q --ignore=tests/test_manipulation_showdown.py --ignore=tests/test_recovery_loop.py --ignore=tests/test_robosuite_adapter.py` — **84 passed in 3.23s**.
  - The three manipulation-focused modules were excluded from this presentation-only scope; therefore this is not reported as an unfiltered full-suite run.
  - `robosuite-smoke` and the standard repeated-session MuJoCo benchmark step were **SKIPPED**. The high-noise sensitivity benchmark step completed successfully.
  - Cross-arm offline evidence artifact [17294601387](https://github.com/bio-ctrl/fure-robotics/actions/runs/50450942325/artifacts/17294601387).
  - Repeated-session benchmark artifact [17294930550](https://github.com/bio-ctrl/fure-robotics/actions/runs/50450942325/artifacts/17294930550).
- Render workflow [run 50450942275](https://github.com/bio-ctrl/fure-robotics/actions/runs/50450942275) completed **SUCCESS**.
  - Both MP4 outputs were decoded and verified at **30 fps**, **180 frames**, and requested dimensions: landscape 1920×1080; portrait 1080×1920.
  - The JSON manifest root and all 180 frame records passed all four safety-flag assertions and static-arm/no-interaction assertions.
  - Uploaded [artifact 17294592037 — fure-fast-micro-touch-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50450942275/artifacts/17294592037), containing `fure_fast_micro_touch_16x9.mp4`, `fure_fast_micro_touch_9x16.mp4`, and `fure_fast_micro_touch.json`. GitHub reported it present and not expired; expiry **2027-01-18**.
- The render and test checks above ran against implementation head `50433d4`; this final commit only appends this ledger entry.

**Scope isolation and outreach schedule**
- PR #7 / `fix/ur5e-grasp-alignment`, `feat/lerobot-so101-adapter`, and PR #15 were not modified by this workstream.
- PR #19 remains draft / open / unmerged pending review. Do not merge automatically.
- Preserve the existing schedule: **2027-01-02** — begin parent/guardian-aware research and funding outreach using reviewed materials. Keep the **2027-01-15** target for the 10-slide pitch deck, 1-page memo, and parent/guardian-led legal / USPTO trademark-readiness review.
- Next review step: inspect both MP4 aspect ratios and the JSON manifest from artifact 17294592037 before its 2027-01-18 expiry. This branch authorizes no robot operation or actuation.


### 2026-12-18 — END-OF-NIGHT PAUSE CHECKPOINT

**Pause timestamp / repository baseline**
- End-of-night checkpoint recorded for **2026-12-18 (America/Chicago)**. GitHub recorded the PR merge at 2026-12-19 05:54:28 UTC, which is still the evening of 2026-12-18 in the user's Central time zone.
- **PR #19 is now MERGED**, not open/draft: [PR #19 — Replace concept tokens with static articulated arm visuals](https://github.com/bio-ctrl/fure-robotics/pull/19). Its reviewed feature head was `4790a6804de6c2a1cc5ce7e52274638b7ec18d64`; GitHub reports merge commit `44a300784366feca400b42ff6110a6f016b690a8`.
- Current `main` head verified as **`44a300784366feca400b42ff6110a6f016b690a8`**. The merged `docs/index.html` and `experiments/render_fast_micro_touch_sim.py` were fetched from `main`; both contain the articulated-arm implementation. The browser HTML retains all four required safety disclosures and the explicit `ACTUATION_AUTHORIZED = FALSE` lock.
- The final pre-merge implementation-head checks remain the recorded receipts: `python -m compileall -q fure experiments tests` — PASS; `ruff check fure experiments tests` — PASS; scoped pytest — **84 passed**. This was a scoped non-manipulation suite, not an unfiltered full repository run; `test_manipulation_showdown.py`, `test_recovery_loop.py`, and `test_robosuite_adapter.py` were excluded.
- Final MP4 package: workflow [run 50451084282](https://github.com/bio-ctrl/fure-robotics/actions/runs/50451084282), artifact [17295240518 — fure-fast-micro-touch-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50451084282/artifacts/17295240518). At this checkpoint GitHub reported the artifact present and not expired, with expiry **2027-01-18**. It contains the 16:9 MP4, 9:16 MP4, and JSON manifest.
- Safety invariants remain locked across the browser concept and MP4 manifest: `concept_visualization=True`, `simulation_only=True`, `offline_analysis_only=True`, `actuation_authorized=False`. The arm/claw artwork is static; it does not demonstrate robot motion, contact, grasping, or validated manipulation performance. Seed 401 and PME v0.4 remain separate historical receipts.

**Parked workstream isolation — rechecked**
- PR #7 / `fix/ur5e-grasp-alignment`: still open, draft, unmerged; head `bcdcbb5daba3e4483ea5ed0391962662b6c535da`.
- `feat/lerobot-so101-adapter`: branch still exists; head `61b7a09177d1ebdfc6a76f667ee7cdbc32ea6fe8`.
- PR #15 / `feat/gentle-touch-showdown-video`: still open, draft, unmerged; head `330464530e2bbc097dc8f7275a2a3d4b4074eb46`.
- No changes were made to these parked workstreams during this pause-checkpoint operation.

**GitHub Pages verification note**
- The merged source is present on `main`, and the intended Pages URL is [https://bio-ctrl.github.io/fure-robotics/](https://bio-ctrl.github.io/fure-robotics/).
- A live-page fetch / deployment confirmation could not be established in this checkpoint. Do **not** record Pages as deployment-verified yet. First item on the next-session queue is to confirm the GitHub Pages deployment and inspect the live page against the merged source.

**Next-session resume queue — when the user says “hey start again”**
1. Reconfirm PR #19's merged state and current `main` head; verify the GitHub Pages deployment and that [the live sandbox](https://bio-ctrl.github.io/fure-robotics/) displays the articulated two-link arm, wrist housing, and parallel claw on both panels. Do not rely solely on the source file being merged.
2. Finalize the **10-slide pre-seed pitch deck** and **1-page executive memo**. Complete the parent/guardian-led legal and USPTO trademark-readiness review before **2027-01-15**. Keep legal conclusions with the parent/guardian and qualified counsel; do not imply trademark clearance before a proper search/review.
3. Prepare the planned **2027-01-02** parent/guardian-reviewed outreach to UT Dallas robotics faculty **Prof. Yu Xiang, Prof. Justin Ruths, and Prof. Yonas Tadesse**, and youth-founder funding contacts **1517 Fund** and **Emergent Ventures**. Include the live GitHub Pages link and the Seed 401 reveal video only after verifying that the live page is deployed and that the video is the correct, accessible historical evidence asset. Clearly label Seed 401 as a single illustrative MuJoCo calibration trial (0.6707 mm vs. 3.1345 mm); do not represent it as an aggregate pass or physical-robot validation.
4. Frame any proposed Panda / SO-101 lab validation as a request for **supervised, institutionally approved evaluation**, with parent/guardian involvement and qualified lab supervision. No physical robot operation is authorized by this repository checkpoint.

**Pause state**
- No outreach emails were sent by this checkpoint.
- No PR merge was performed by this checkpoint; PR #19 had already been merged by GitHub.
- No changes were made to parked branches or PRs #7 / #15.
- Repository resume anchor: `main` at `44a300784366feca400b42ff6110a6f016b690a8`.
- This entry is appended after the prior ledger entries; historical entries above remain unchanged.


### 2026-12-19 — RESUME: PITCH / PARTNER PACKAGE AND BRAND READINESS

**Repository and Pages baseline**
- Resume date: **2026-12-19**. PR #19 remains merged at merge commit `44a300784366feca400b42ff6110a6f016b690a8`; current `main` before this ledger append was `3d7e80eb8d3626b5afa37ee41d320f65a612360e`.
- GitHub Pages build/deploy workflow [run 50451665829](https://github.com/bio-ctrl/fure-robotics/actions/runs/50451665829) completed SUCCESS for the current main head; build, status-report, and deploy jobs passed. The site endpoint was not independently rendered/visually inspected in this session, so report deployment-workflow success, not a completed browser visual audit. Intended URL: https://bio-ctrl.github.io/fure-robotics/.
- PR #7 / `fix/ur5e-grasp-alignment`, `feat/lerobot-so101-adapter`, and PR #15 / `feat/gentle-touch-showdown-video` were rechecked and remain separate/untouched.

**Latest main CI and research evidence**
- Main workflow [run 50451667024](https://github.com/bio-ctrl/fure-robotics/actions/runs/50451667024) completed SUCCESS.
  - Core pytest job: `python -m compileall -q fure experiments tests` PASS; `ruff check fure experiments tests` PASS; pytest **126 passed in 3.30s** with `tests/test_robosuite_adapter.py` excluded from that core run.
  - Robotics-enabled `robosuite-smoke` job: full `pytest -q` **126 passed in 2.41s**; robosuite smoke passed.
  - The Panda gentle-touch calibration step produced `trial_count=6`, no aggregate result, no frozen friction configuration, and `evaluation_is_confirmatory=false`. Explicit result: **calibration did not pass; held-out seeds 11/23/37 were not run**. Workflow success is software/step execution status, not experimental validation.
  - PME v0.4 repeated-session benchmark artifacts were produced. At higher noise, the recorded simulation comparison is 4 vs 12 mean probe episodes per four sessions and 1.587% vs 5.284% MARE, with 119/120 vs 66/120 observations within 5%; one false-STALE event occurred among 60 unchanged checks. At lower noise, cold-start had better error (0.96% vs 1.60%). This is a deterministic one-dimensional simulated mass-identification benchmark, not physical-robot performance.
  - Cross-embodiment pipeline: 4/4 deterministic synthetic fixture checks passed; no physical Panda→SO-101→UR5e transfer is demonstrated. High-noise fixture fails closed to `INSUFFICIENT_EVIDENCE` / `HUMAN_REVIEW_REQUIRED`.

**Verified Seed 401 media package**
- Archived GitHub Actions artifact [17265607943 — fure-physical-memory-os-demo-mp4](https://github.com/bio-ctrl/fure-robotics/actions/runs/50385409386/artifacts/17265607943) was downloaded and inspected; expiry recorded as **2027-01-17**.
- It contains landscape 1920×1080 and portrait 1080×1920 H.264 MP4s, each 20 fps / 108 frames / 5.4 seconds, the JSON safety manifest, and preview GIF.
- Manifest records Panda / robosuite Lift / seed 401; `simulation_only=true`, `offline_analysis_only=true`, `actuation_authorized=false`. Recorded slip values are 3.1345 mm baseline vs 0.6707 mm Fure-labelled in one calibration trial only. Aggregate calibration gate did not pass; held-out seeds 11/23/37 remained unrun. Replay is post-processed; this is not physical sensor or hardware evidence.

**External discussion materials created locally (not committed / not sent)**
- `Fure_Robotics_PreSeed_Discussion_Deck_10_Slides.pptx` and PDF: 10-slide, evidence-limited research-stage partner discussion deck.
- `Fure_Robotics_Executive_Memo_One_Page.docx` and PDF: one-page summary of current product boundary, evidence, customer hypotheses, and readiness gaps.
- `Fure_Robotics_Brand_IP_Readiness_Checklist.docx` and PDF: parent/guardian + qualified counsel triage checklist. Status is **NOT READY TO FILE**. Current blockers: name inconsistency (`Fure Robotics` vs legacy `Duna`; historical `METIS` attribution), no selected repository software license, no verified legal entity/mark owner/signatory, no comprehensive clearance search or counsel opinion, and no confirmed goods/services or filing basis.
- These are working drafts for review, not an investment offer, legal opinion, trademark clearance, validated product claim, or request for unsupervised hardware access.

**January partner/outreach queue**
- UT Dallas faculty emails are prepared as drafts only: Prof. Yu Xiang (`yu.xiang@utdallas.edu`), Prof. Justin Ruths (`jruths@utdallas.edu`), and Prof. Yonas Tadesse (`yonas.tadesse@utdallas.edu`). Official faculty/lab pages were checked on 2026-12-19.
- 1517 Fund has an official website inquiry form that explicitly includes current high-school/undergraduate students. Any inquiry should ask about eligibility and parent/guardian requirements; no assumption of investment or grant eligibility is made.
- **2027-01-02 is a Saturday**. Use that date for draft review and preparation; after parent/guardian approval, consider sending faculty messages on **Monday 2027-01-04**.
- Emergent Ventures is an application channel, not a general cold-email target. Its official rules say applicants must be at least 13 and that applications must not be AI-written; AI is permitted only for proofreading. Therefore no AI-authored application narrative is prepared. The applicant must write any application independently and follow the program's one-application-per-applicant/project rule.
- No emails, website forms, applications, or funding requests were submitted or sent in this session.

**Physical evaluation and safety boundary**
- Any Panda / SO-101 evaluation remains a proposal for supervised, institutionally approved research discussion with parent/guardian involvement and qualified lab staff. This repository and its media authorize no physical robot operation or actuation.
- Preserve all existing fail-closed / offline-only boundaries. Do not turn a simulation receipt, CI success, or a static concept visualization into a hardware-performance or safety claim.
