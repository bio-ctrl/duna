"""Transparent 1D Coulomb stick-slip contact surrogate.

This deterministic model is for unit tests and algorithm development only.
It is not a validated robot contact model and does not replace MuJoCo's
multi-body contact solver.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math


class FrictionRegime(str, Enum):
    STICKING = "STICKING"
    SLIDING = "SLIDING"


@dataclass(frozen=True)
class FrictionParameters:
    mass_kg: float
    normal_force_n: float
    static_coefficient: float
    kinetic_coefficient: float
    viscous_coefficient_ns_m: float = 0.0
    velocity_tolerance_m_s: float = 1e-6

    def __post_init__(self) -> None:
        if self.mass_kg <= 0 or self.normal_force_n < 0:
            raise ValueError("mass must be positive and normal force non-negative")
        if self.static_coefficient < 0 or self.kinetic_coefficient < 0:
            raise ValueError("friction coefficients must be non-negative")
        if self.kinetic_coefficient > self.static_coefficient:
            raise ValueError("kinetic friction must not exceed static friction")
        if self.viscous_coefficient_ns_m < 0 or self.velocity_tolerance_m_s <= 0:
            raise ValueError("viscous coefficient must be non-negative and tolerance positive")


@dataclass(frozen=True)
class FrictionState:
    position_m: float
    velocity_m_s: float
    acceleration_m_s2: float
    friction_force_n: float
    regime: FrictionRegime


class StickSlipContact:
    """One-dimensional mass on a surface with static breakaway and kinetic slip."""

    def __init__(self, parameters: FrictionParameters):
        self.parameters = parameters
        self.state = FrictionState(
            position_m=0.0,
            velocity_m_s=0.0,
            acceleration_m_s2=0.0,
            friction_force_n=0.0,
            regime=FrictionRegime.STICKING,
        )

    def step(self, applied_force_n: float, dt_s: float) -> FrictionState:
        if not math.isfinite(applied_force_n) or not math.isfinite(dt_s) or dt_s <= 0:
            raise ValueError("applied force must be finite and dt_s must be finite and positive")

        p = self.parameters
        state = self.state
        static_limit = p.static_coefficient * p.normal_force_n
        kinetic_limit = p.kinetic_coefficient * p.normal_force_n
        near_zero_velocity = abs(state.velocity_m_s) <= p.velocity_tolerance_m_s

        # Static constraint: remain at rest until applied force exceeds breakaway.
        if near_zero_velocity and abs(applied_force_n) <= static_limit:
            self.state = FrictionState(
                position_m=state.position_m,
                velocity_m_s=0.0,
                acceleration_m_s2=0.0,
                friction_force_n=-applied_force_n,
                regime=FrictionRegime.STICKING,
            )
            return self.state

        direction = (
            math.copysign(1.0, state.velocity_m_s)
            if not near_zero_velocity
            else math.copysign(1.0, applied_force_n)
        )
        friction_force = (
            -direction * kinetic_limit
            - p.viscous_coefficient_ns_m * state.velocity_m_s
        )
        acceleration = (applied_force_n + friction_force) / p.mass_kg
        next_velocity = state.velocity_m_s + acceleration * dt_s

        # When sliding decelerates through zero, static friction captures the
        # body if the remaining load is inside the static friction cone.
        if (
            state.velocity_m_s * next_velocity <= 0
            and abs(applied_force_n) <= static_limit
        ):
            self.state = FrictionState(
                position_m=state.position_m,
                velocity_m_s=0.0,
                acceleration_m_s2=0.0,
                friction_force_n=-applied_force_n,
                regime=FrictionRegime.STICKING,
            )
            return self.state

        next_position = state.position_m + next_velocity * dt_s
        self.state = FrictionState(
            position_m=next_position,
            velocity_m_s=next_velocity,
            acceleration_m_s2=acceleration,
            friction_force_n=friction_force,
            regime=FrictionRegime.SLIDING,
        )
        return self.state
