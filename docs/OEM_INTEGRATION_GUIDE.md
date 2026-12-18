# OEM and University Lab Integration Guide — Offline Fure Data Path

**Audience:** robotics OEM software teams, research engineers, and university lab partners, including prospective UT Dallas collaborators.

**Scope:** offline ingestion and descriptive analysis of telemetry that has already been recorded and exported to files. This guide does not describe live robot integration, runtime control, ROS graph integration, or actuator command interfaces.

## 1. Integration boundary

Fure's initial cross-embodiment interface is a **file-based research data contract**:

1. A robot platform's approved recording workflow produces a local CSV or JSON archive.
2. A separate, offline export/curation step maps selected observation fields into one of the Fure export profiles below.
3. The Fure normalizer validates the profile, units, timestamps, finite numeric values, contact flags, and absence of command/actuation fields.
4. Offline analyzers and benchmarks compute descriptive statistics and evidence lifecycle assessments.
5. Outputs are reports and JSON evidence records. They are not sent back to a robot or control stack.

The adapter contains no robot SDK, ROS client, socket, serial interface, network request, publisher, motor driver, or command emitter. It rejects command-like field names and unknown columns rather than silently accepting them.

Every canonical frame carries:

```python
offline_analysis_only = True
actuation_authorized = False
```

Those are immutable dataclass fields. This is a software scope boundary, not a functional-safety certification or proof that source logs were collected safely.

## 2. Fure export profiles

The profiles are **Fure-defined export contracts**, not claims about the native file schema of Franka, Universal Robots, or LeRobot. Vendor-native logs differ by software version, logger, sensor, and calibration. A lab's offline curation script must explicitly map its existing recorded values into the contract and document the original source, coordinate frame, calibration, and any transforms.

| Embodiment | Required CSV columns | Canonical meaning |
|---|---|---|
| Franka Panda | `timestamp_s, object_id, contact_normal_force_n, contact_tangential_force_n, ee_x_m, ee_y_m, ee_z_m, in_contact` | Time in seconds; force magnitudes in newtons; EEF position in metres; contact boolean. |
| UR5e | `time_s, object_id, normal_force_n, tangential_force_n, tcp_x_m, tcp_y_m, tcp_z_m, contact` | Same canonical units; `tcp` denotes the recorded tool-centre-point position field in the export contract. |
| LeRobot SO-101 | `timestamp_s, item_id, force_normal_n, force_tangential_n, eef_x_m, eef_y_m, eef_z_m, contact_active` | Same canonical units; `item_id` maps to canonical `object_id`. |

All numeric values must be finite. Timestamps must be non-negative and strictly increasing for each object within a file. Normal and tangential force magnitudes must be non-negative. Boolean values may be encoded as `true/false`, `1/0`, or `yes/no`.

The adapter intentionally rejects unexpected columns and any nested field whose name indicates a command, action, actuator, motor, joint target, trajectory, torque, velocity command, setpoint, servo, or gripper command. Keep command traces in a separate archive; do not add them to this analysis input.

## 3. Accepted files

The normalizer accepts local paths ending in `.csv` or `.json`.

CSV contains one row per observation with the exact profile columns above. JSON may be either an array of row objects or an object with exactly one top-level `rows` property:

```json
{
  "rows": [
    {
      "time_s": 0.0,
      "object_id": "object_alpha",
      "normal_force_n": 10.0,
      "tangential_force_n": 2.5,
      "tcp_x_m": 0.4,
      "tcp_y_m": 0.0,
      "tcp_z_m": 0.25,
      "contact": true
    }
  ]
}
```

The example uses the UR5e Fure export profile. The JSON object must contain only `rows`; command-like nested keys, unknown row fields, missing required fields, malformed booleans, NaN/Inf, negative force magnitudes, and non-monotonic timestamps are rejected with `ValueError`.

## 4. Running the offline tools

Install the repository's development dependencies in an isolated Python environment:

```bash
python -m pip install -e ".[dev]"
```

Run a local export through the normalizer from Python:

```python
from fure.adapters.offline_telemetry_ingest import load_offline_frames

frames = load_offline_frames(
    "recorded_panda_export.csv",
    embodiment="franka_panda",
)
assert all(frame.offline_analysis_only for frame in frames)
assert all(frame.actuation_authorized is False for frame in frames)
```

The existing generic CSV report remains available:

```bash
python experiments/offline_telemetry_analyzer.py --csv path/to/canonical_telemetry.csv
python experiments/offline_telemetry_analyzer.py --synthetic-csv
```

Run the cross-embodiment fixture benchmark:

```bash
python experiments/cross_arm_offline_transfer.py
python experiments/cross_arm_offline_transfer.py --high-noise
```

Generate the deterministic research evidence bundle:

```bash
python experiments/generate_investor_evidence_bundle.py
```

The checked-in cross-arm CSV fixtures are synthetic and deterministic. They exercise profile parsing, memory reuse, residual detection, and fail-closed evidence quality. They are not Panda, UR5e, or SO-101 physical lab recordings. Replace them with curated, provenance-documented lab exports before making any hardware-specific inference.

## 5. Physical-memory lifecycle

The current memory primitives represent these states:

| State | Meaning in the offline workflow |
|---|---|
| `PROVISIONAL` | A candidate estimate exists, but its evidence has not met the workflow's acceptance criteria. |
| `CURRENT` | The estimate is the currently accepted record for its declared object/parameter and evidence conditions. This is not a truth guarantee. |
| `STALE` | A later observation produces a residual above the configured threshold; prior memory must not be silently reused as current. |
| `INSUFFICIENT_EVIDENCE` | A potential change was detected, but the new sample/noise bounds are not met for a replacement estimate. Human review is required. |

The cross-arm demonstration uses a deliberately narrow example:

- Session A: a synthetic Panda export establishes memory version `v1` for `object_alpha`.
- Session B: a synthetic SO-101 export with matching declared force signature reuses `v1`; the fixture expects zero false-stale alarms.
- Session C: a synthetic UR5e export represents a +50% normal-force shift and lower tangential/normal ratio. The residual check marks `v1` stale. If at least five contact samples are present and sample-noise bounds pass, the workflow appends `v2` as `CURRENT`; otherwise it records `INSUFFICIENT_EVIDENCE` and `HUMAN_REVIEW_REQUIRED`.

This benchmark demonstrates only the software's behavior on known synthetic fixtures. It does not establish that a physical load or friction change can be reliably inferred across robot embodiments. Real transfer validation requires calibrated sensor provenance, matched physical objects and conditions, repeated sessions, uncertainty characterization, and pre-registered acceptance criteria.

## 6. Data provenance checklist for OEM/lab submissions

Attach a metadata file alongside each curated CSV/JSON archive with, at minimum:

- originating robot/embodiment and platform/software version;
- original log identifier and cryptographic digest;
- recording date and operator/lab identifier as allowed by institutional policy;
- original sensor names, units, calibration status, and coordinate frames;
- transformations applied during offline export;
- object identifier and documented object condition;
- sample-rate information, dropped-sample policy, and timestamp source;
- known interventions and uncertainty notes;
- confirmation that the delivered analysis file excludes command/actuation fields.

Do not treat a file as calibrated ground truth merely because it passes schema validation. Schema validity establishes parseability, not sensor calibration or physical correctness.

## 7. Safety and evidence guarantees

The software-level invariant is explicit and testable:

- `offline_analysis_only=True`;
- `actuation_authorized=False`;
- local file input only;
- no live robot or network interface;
- no ROS publisher/subscriber/client;
- no serial or socket transport;
- no motor, gripper, or motion command output.

The benchmark and evidence bundle also declare `physical_hardware_validation=False`. Reports must retain fixture provenance and limitations. No status label, residual threshold, or JSON artifact authorizes robot motion or substitutes for the OEM's or institution's safety process.

## 8. Suggested lab evaluation sequence

1. Agree on the Fure export profile and metadata/provenance contract.
2. Deliver a small, de-identified archive of **previously recorded** observations for schema review.
3. Validate timestamps, units, sensor provenance, missingness, and command-field rejection.
4. Freeze object IDs, session separation, and evaluation criteria before comparing transfer results.
5. Run offline analysis and report false-stale, detected-change, insufficient-evidence, and version-history behavior.
6. Review discrepancies with the lab/OEM engineers; do not route results into a robot controller.

This guide is an integration starting point, not a statement of partnership, endorsement, or completed UT Dallas engagement.
