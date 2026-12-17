# Duna Robotics — Company Thesis

## Mission

Give robots a reusable layer of physical intelligence so they can reason about the physical world before and while acting.

## What the company is

Duna is intended to be a foundational software company. Its product is a hardware-agnostic physical-intelligence kernel, not a proprietary robot body.

The kernel's proposed loop is:

1. Observe the scene and the robot's own state.
2. Maintain hypotheses about hidden physical properties.
3. Choose a safe, informative interaction when passive observation is insufficient.
4. Update estimates from the resulting observations and contact feedback.
5. Predict outcomes of candidate actions.
6. Pass an action recommendation and uncertainty to the robot's control stack.
7. Compare predicted and observed outcomes and learn from the residual.

## Initial physical properties

- Mass and inertial parameters.
- Friction and contact characteristics.
- Centre of mass / centre of gravity.
- Impedance and resistance.
- Object and environment state relevant to manipulation.

Not every property is identifiable in every situation. Duna must explicitly represent uncertainty and abstain or request additional evidence when needed.

## Customer and product hypothesis

Potential customers include humanoid robot developers, industrial robotics manufacturers, and integrators with repeated manipulation tasks. The proposed product is a software module / SDK that integrates with a customer's sensing and control stack.

Potential pricing structures include annual enterprise licensing, deployment licensing, and per-robot royalties. These require customer discovery and validation.

## Differentiation hypothesis

The opportunity is not simply “use AI for robotics.” The research question is whether Duna can combine multimodal observation, active system identification, uncertainty-aware physical prediction, and cross-embodiment adaptation into a reliable, low-latency component that improves measurable outcomes.

Competitors and prior art must be studied before claiming uniqueness. Existing research in tactile sensing, system identification, visual-tactile learning, model-based control, and world models is directly relevant.

## Non-goals

- Manufacturing a complete robot as the primary business.
- Claiming a general-purpose solution before demonstrating scope.
- Treating simulation success as proof of real-world performance.
- Hiding negative results or cherry-picking comparisons.
