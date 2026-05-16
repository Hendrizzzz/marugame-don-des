"""Sampling helpers for the simulation."""

from __future__ import annotations

import random

from .config import StageSpec


def sample_triangular_seconds(rng: random.Random, stage: StageSpec) -> float:
    return rng.triangular(stage.min_seconds, stage.max_seconds, stage.mode_seconds)


def sample_empirical_seconds(
    rng: random.Random,
    values: list[float],
    *,
    scale: float = 1.0,
    floor_seconds: float = 0.05,
) -> float:
    if not values:
        raise ValueError("Cannot sample from an empty empirical distribution")
    return max(floor_seconds, rng.choice(values) * scale)

