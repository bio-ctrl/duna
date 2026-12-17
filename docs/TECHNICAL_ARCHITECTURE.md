# Fure Robotics — Technical Architecture (Proposed)

**Status:** Proposed architecture; components are not yet implemented as a complete system.

## System loop

```text
Camera / robot state / tactile & force signals
                  |
                  v
        Observation representation
                  |
                  v
       Physical state hypotheses
                  |
         +--------+---------+
         |                  |
         v                  v
 Passive inference     Active probe planner
         |                  |
         +--------+---------+
                  v
       Belief + uncertainty state
                  |
                  v
       Forward outcome prediction
                  |
                  v
       Robot controller interface
                  |
                  v
       Action and measured feedback
                  |
                  +----> model update
```

## Proposed modules

- **Perception:** convert camera and robot-state inputs into object/contact observations.
- **Physics inference:** estimate physical parameters from observations and interaction histories.
- **System identification:** fit interpretable dynamics/contact parameters where feasible.
- **Uncertainty:** represent confidence, parameter correlations, and non-identifiability.
- **Prediction:** predict outcomes for candidate actions and quantify prediction error.
- **Control interface:** expose estimates and constraints to an external controller; Duna does not initially replace the robot's safety controller.

## Interfaces

The initial prototype uses typed Python data structures. Future interfaces may include Python SDK, C++ bindings, ROS 2 integration, and a vendor-neutral API. No compatibility is claimed until tested.

## Safety and control boundary

The research prototype must operate inside a simulation first. Any later hardware test requires a supervised, low-energy test plan, hardware emergency stop, bounded force/velocity, and an independent safety controller. The inference model must never be the sole safety mechanism.

## Latency

Measure each stage separately: sensing, feature extraction, inference, uncertainty update, planning, and total end-to-end delay. Report median and tail latency on named hardware. A 50 ms target is an aspiration to evaluate, not an established capability.
