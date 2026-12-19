# Fast Micro-Touch — Four-Object Visual Review

## Scope

This package renders an eight-second, 30 fps editorial visualization with four object proxies: a micro-sphere/grape proxy, miniature vial/cylinder proxy, hollow capsule proxy, and weighted micro-cube proxy. Each scene is two seconds. It exports landscape and portrait H.264 MP4s plus a JSON manifest.

**This is not a MuJoCo or robosuite simulation.** It contains no robot model, kinematics, dynamics, contact solver, manipulation policy, trajectory generator, force/wrench controller, probing routine, sensor integration, or hardware interface. All geometry and timelines are synthetic graphics.

## Evidence contract

The root manifest and every frame record set \`simulation_only=true\`, \`offline_visualization_only=true\`, \`offline_analysis_only=true\`, \`actuation_authorized=false\`, and \`measured_telemetry=false\`.

The manifest records \`mujoco_executed=false\`, \`robosuite_executed=false\`, \`robot_model_loaded=false\`, and \`robot_control_executed=false\`. Contact-force and slip fields are \`null\`. No simulated or measured force/slip values are claimed.

## Outputs

- \`fure_fast_micro_touch_16x9.mp4\` — 1920×1080, 30 fps, 240 frames.
- \`fure_fast_micro_touch_9x16.mp4\` — 1080×1920, 30 fps, 240 frames.
- \`fure_fast_micro_touch.json\` — object catalog, output metadata, and root/per-frame safety flags.

The quick-cut timeline is an editorial choice only; it does not represent arm velocity, contact response, or manipulation performance.

## Verification limits

Tests validate synthetic graphics, object coverage, timeline structure, manifest flags, and the absence of simulator or robot-control imports. They do not validate robot behavior, contact safety, physical properties, manipulation performance, or hardware compatibility.
