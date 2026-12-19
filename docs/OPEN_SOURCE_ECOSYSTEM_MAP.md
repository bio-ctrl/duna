# Fure in the Open-Source Robotics Ecosystem

**Review date:** 2026-12-18  
**Status:** architectural positioning and an adapter-contract proposal; not an independent compatibility certification.

## Executive map

Fure is intended to occupy a versioned physical-memory and evidence-provenance layer between perception / learned policy stacks and robot-specific execution systems. It should complement—not replace—simulation engines, robot dataset tooling, task benchmarks, or independently validated safety systems.

    Vision / language / imitation policy
    (e.g. a LeRobot policy or research VLA)
                    |
                    | descriptive context + object identity
                    v
    +-------------------------------------------+
    | Fure physical-memory context layer        |
    | version / status / uncertainty / evidence |
    | CURRENT / STALE / INSUFFICIENT_EVIDENCE   |
    +-------------------------------------------+
                    |
                    | metadata only; always blocked
                    v
    Human review / independent safety case
                    |
                    | separately designed and approved
                    v
    Robot-specific controller and safety stack

The current VLA adapter is deliberately a metadata-only reference seam. It does not return force bounds, actions, trajectories, probe commands, or permission to execute a grasp. Even a CURRENT memory record returns HUMAN_REVIEW_REQUIRED and policy_execution_allowed=False. This is not a certified safety layer.

## Project boundaries and complementarity

| Project | Main role (as described by its project) | License signal reviewed | Possible relationship to Fure |
|---|---|---|---|
| [MuJoCo Playground](https://github.com/google-deepmind/mujoco_playground) | Open-source MuJoCo-based robot-learning environments and sim-to-real demonstrations. | Apache-2.0 at repository root. | Candidate environment for future offline experiments. Fure memory records could be analyzed alongside environment metadata; no integration or transfer result is claimed here. |
| [LeRobot](https://github.com/huggingface/lerobot) | Robot-learning models, datasets, policy tooling, and hardware-agnostic interfaces; its documented dataset format uses Parquet plus video/image data. | Apache-2.0 at repository root, with additional third-party MIT notices for some derived components. | Candidate policy / episode-data ecosystem. A future adapter could map episode IDs and task/object metadata into Fure evidence references without coupling Fure to a specific policy architecture. |
| [robosuite](https://github.com/ARISE-Initiative/robosuite) | Modular simulation framework for robot-learning research and manipulation environments. | MIT at repository root; its license also notes a partial MuJoCo implementation under Apache-2.0. | Candidate simulation environment for controlled research comparisons and provenance capture; it is not replaced by Fure. |
| [RoboMemArena](https://github.com/OpenHelix-Team/RoboMemArena) | Robotic-memory benchmark with 26 tasks, demonstrations, and evaluation interfaces; its project describes multi-object transfer, occlusion, counting, and sequential task demands. | A repository-root LICENSE file was not found in the checked public path during this review. No code or dataset material is copied or redistributed. Confirm code, dataset, and asset terms directly before any reuse. | Candidate external benchmark for future, independently designed evaluations of memory-dependent task performance. It is a benchmark—not a drop-in physical-memory middleware or safety certification. |

## Proposed Fure integration seam

The current local primitives include an append-only PhysicalMemoryStore, versioned estimates, evidence episode identifiers, and lifecycle states (PROVISIONAL, CURRENT, STALE, INSUFFICIENT_EVIDENCE). Those are useful metadata concepts for reproducible research and episode-level audit trails.

The new fure.adapters.vla_safety_wrapper.inspect_policy_context(...) is intentionally narrower than deployment middleware:

- Inputs: a Fure memory store and descriptive policy_name, object_id, and parameter identifiers.
- Read: the latest record's status, version, and evidence count.
- Output: a metadata-only assessment and a reason string.
- Fail-closed result: always HUMAN_REVIEW_REQUIRED; policy_execution_allowed=False; safe_force_bounds=None; actuation_authorized=False.
- It accepts no policy action and has no actuator, robot SDK, transport, or controller interface.

This is an architectural seam for discussion with researchers—not a validated “any robot arm” adapter. Any future integration would require separately reviewed risk analysis, independently validated limits, supervised work, and institutional approval. Fure memory status alone cannot establish a safe contact force.

## Evidence that must remain separate

### Seed 401

The repository's prior recorded Seed 401 simulation receipt reports **3.1345 mm baseline slip** and **0.6707 mm Fure slip** (rounded for display as 3.13 mm and 0.67 mm). It is one illustrative calibration trial; the aggregate calibration gate did **not** pass. It is not evidence for the three new concept-film scenes or universal arm compatibility.

### PME v0.4

The historical PME v0.4 artifact records mean probe episodes per four sessions of **4 for metis_memory versus 12 for cold_start**, at each of two reported noise levels over 30 trials per level. The source artifact labels the benchmark “METIS PME v0.4”; retain that historical attribution. This is a separate repeated-session, simulated research benchmark—not the multi-object concept film, physical manipulation validation, or a certified contact-safety result.

## Licensing and attribution discipline

This repository takes architectural inspiration only from the projects above. No source code, trained weights, robot models, datasets, images, or substantial text passages were copied into this change. The integration ideas—modular simulation environments, episode/provenance schemas, policy adapters, and task-level evaluation—are described in our own words.

Before any future code or data reuse:
1. Re-check the exact upstream revision and the license applying to the specific file, dataset, model, or asset.
2. Preserve required copyright, license, NOTICE, and attribution text for any permitted reuse.
3. Track transitive and mixed-license components; a repository-level license does not automatically relicense every included artifact.
4. Keep Fure's original implementation and API contracts independently authored and document all dependencies.

## Sources checked

- MuJoCo Playground repository and [LICENSE](https://github.com/google-deepmind/mujoco_playground/blob/main/LICENSE).
- LeRobot repository and [LICENSE](https://github.com/huggingface/lerobot/blob/main/LICENSE).
- robosuite repository and [LICENSE](https://github.com/ARISE-Initiative/robosuite/blob/master/LICENSE).
- [RoboMemArena repository](https://github.com/OpenHelix-Team/RoboMemArena), [project page](https://robomemarena.github.io/), and [arXiv paper](https://arxiv.org/abs/2605.10921).

*Links and license signals reviewed on 2026-12-18. Upstream branches and license contents can change; verify again before redistribution or dependency adoption.*
