# Fure Robotics — Research Hypotheses

These hypotheses are falsifiable. A failed hypothesis is a useful result.

| ID | Hypothesis | Test | Example metric |
|---|---|---|---|
| H1 | Visual cues alone can estimate some physical properties but leave important ambiguities | Compare vision-only estimates with simulator ground truth across controlled scenes | MAE, calibration, failure rate |
| H2 | Carefully selected interaction can reduce uncertainty beyond vision alone | Compare passive observation with active-probe conditions | Error reduction, information gain, probe cost |
| H3 | Explicit uncertainty improves downstream action selection | Compare uncertainty-aware and point-estimate policies | Task success, constraint violations |
| H4 | A learned physical representation can transfer to held-out objects | Train/test split by object identity and material | Held-out error and success |
| H5 | The pipeline can fit a useful latency budget | Profile end-to-end on named hardware | Median, p95, p99 latency |
| H6 | Improvements justify integration effort for a robotics customer | Customer discovery and task-specific evaluation | Integration time, ROI, willingness to pay |

## Experimental discipline

- Define baselines before tuning Duna.
- Split data by object / scene where possible to avoid leakage.
- Report all tested scenarios, not only successful examples.
- Include uncertainty calibration and out-of-distribution cases.
- Distinguish simulation metrics from real-robot metrics.
- Publish software versions, random seeds, and configuration.
- Never infer commercial defensibility from a single demo.
