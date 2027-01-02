"""A small control task that runs in CI: a chain of masses joined by springs.

Each mass is one part, with one sensor reading (its position error and velocity) and one actuator (a force). The task is
to hold every mass at its target. Neighbouring masses are coupled by springs, so a part's motion depends on its
neighbours, and the chain has the structure that split control over a body is meant to follow.

Only +, -, *, / and min/max are used on floats, so a run is bit-identical on every operating system.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class MassChain:
    n: int = 5
    dt: float = 0.01
    stiffness: float = 20.0
    damping: float = 0.5
    mass: float = 1.0
    force_limit: float = 10.0
    seed: int = 0
    x: list[float] = field(init=False)
    v: list[float] = field(init=False)

    def __post_init__(self) -> None:
        if self.n < 2:
            raise ValueError("a chain needs at least two masses")
        rng = random.Random(self.seed)
        # Positions are errors from the targets, so the target of every mass is 0.
        self.x = [rng.uniform(-0.5, 0.5) for _ in range(self.n)]
        self.v = [0.0] * self.n

    def sensors(self, i: int) -> tuple[float, float]:
        return self.x[i], self.v[i]

    def step(self, forces: list[float]) -> None:
        """Semi-implicit Euler step. Forces are clipped to the actuator limit."""
        n, x = self.n, self.x
        new_v = []
        for i in range(n):
            f = min(self.force_limit, max(-self.force_limit, forces[i]))
            spring = 0.0
            if i > 0:
                spring += self.stiffness * (x[i - 1] - x[i])
            if i < n - 1:
                spring += self.stiffness * (x[i + 1] - x[i])
            a = (spring - self.damping * self.v[i] + f) / self.mass
            new_v.append(self.v[i] + self.dt * a)
        self.v = new_v
        self.x = [x[i] + self.dt * new_v[i] for i in range(n)]

    def error(self) -> float:
        """Mean squared position error over the masses (lower is better)."""
        return sum(e * e for e in self.x) / self.n
