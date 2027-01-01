"""Counted measures: multiply-adds and parameters (C), reach (K, K-g) and delay of one step (L).

C is counted two ways that must agree exactly (shared definitions, section 3, validity condition 2): from the layer
shapes, and by running an instrumented forward pass that counts every multiply-add it performs.
"""

from __future__ import annotations

import random

from .links import BASE_DELAY, LinkModel


def mlp_counts(sizes: list[int]) -> tuple[int, int]:
    """Multiply-adds per forward pass and parameters of a fully connected network with these layer sizes."""
    macs = sum(a * b for a, b in zip(sizes, sizes[1:]))
    params = sum(a * b + b for a, b in zip(sizes, sizes[1:]))
    return macs, params


class CountingMLP:
    """A plain-Python fully connected network (ReLU between layers) that counts the multiply-adds it performs."""

    def __init__(self, sizes: list[int], seed: int = 0) -> None:
        rng = random.Random(seed)
        self.layers = [
            ([[rng.uniform(-1.0, 1.0) for _ in range(a)] for _ in range(b)], [0.0] * b)
            for a, b in zip(sizes, sizes[1:])
        ]
        self.macs = 0

    def parameters(self) -> int:
        return sum(len(w) * len(w[0]) + len(b) for w, b in self.layers)

    def forward(self, x: list[float]) -> list[float]:
        for k, (w, b) in enumerate(self.layers):
            y = []
            for row, bias in zip(w, b):
                s = bias
                for wi, xi in zip(row, x):
                    s += wi * xi
                    self.macs += 1
                y.append(s)
            x = y if k == len(self.layers) - 1 else [max(0.0, v) for v in y]
        return x


def reach(setup) -> dict[str, float]:
    """K per device: the share of parts whose next command waits on that device.

    A part's command waits on the device that produces it and on the part's own board (its actuator). Information
    that a device keeps from earlier messages (a neighbour's last state, the last correction) does not make it wait.
    """
    n = setup.n
    producers = setup.producers()
    shares = {}
    for d in setup.devices():
        waiting = sum(1 for i in range(n) if producers[i] == d or d == f"p{i}")
        shares[d] = waiting / n
    return shares


def delay_steps(setup_name: str, link: LinkModel) -> dict[str, int]:
    """L in steps, without jitter: from a part's own reading to the command that uses it, and from a neighbour's
    reading to the command that uses it."""
    hop = BASE_DELAY + link.delay
    if setup_name == "central":
        return {"own": 2 * hop, "neighbour": 2 * hop}
    if setup_name == "structure_native":
        return {"own": 0, "neighbour": hop}
    raise ValueError(setup_name)
