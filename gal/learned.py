"""Learned versions of the two set-ups, and the random search that trains them (#54).

Every model is a small fully connected network with ReLU between layers, in plain Python. All models of a set-up
share one flat parameter vector, so one search trains the small models, the global model and the central network
alike, against the task's own objective. Only +, -, *, /, comparisons and math.sqrt (correctly rounded under IEEE 754)
are used on floats, and random numbers are uniform draws from random.Random, so a run is bit-identical on every
operating system.
"""

from __future__ import annotations

import math
import random

from .chain import MassChain
from .links import LinkModel, Network
from .setups import Central, StructureNative, run


SQRT3 = 1.7320508075688772  # sqrt(3): a uniform draw in +-SQRT3 has unit variance


class MLP:
    """Layer sizes and a slice of the set-up's parameter vector."""

    def __init__(self, sizes: list[int]) -> None:
        self.sizes = sizes
        self.size = sum(a * b + b for a, b in zip(sizes, sizes[1:]))

    def forward(self, theta: list[float], offset: int, x: list[float]) -> list[float]:
        k = offset
        last = len(self.sizes) - 2
        for layer, (a, b) in enumerate(zip(self.sizes, self.sizes[1:])):
            y = []
            for _ in range(b):
                s = 0.0
                for xi in x:
                    s += theta[k] * xi
                    k += 1
                y.append(s)
            for o in range(b):
                y[o] += theta[k]
                k += 1
            x = y if layer == last else [v if v > 0.0 else 0.0 for v in y]
        return x

    def init(self, rng: random.Random) -> list[float]:
        """Uniform in +-1/sqrt(fan_in) for weights, 0 for biases; the last layer scaled by 0.1."""
        out = []
        last = len(self.sizes) - 2
        for layer, (a, b) in enumerate(zip(self.sizes, self.sizes[1:])):
            bound = (0.1 if layer == last else 1.0) / math.sqrt(a)
            out += [rng.uniform(-bound, bound) for _ in range(a * b)]
            out += [0.0] * b
        return out


class LearnedCentral(Central):
    def __init__(self, n: int, hidden: int, theta: list[float] | None = None) -> None:
        super().__init__(n)
        self.net = MLP([2 * n, hidden, n])
        self.size = self.net.size
        self.theta = theta if theta is not None else [0.0] * self.size

    def init(self, rng: random.Random) -> list[float]:
        return self.net.init(rng)

    def commands(self, readings):
        x = [r[0] for r in readings] + [r[1] for r in readings]
        return self.net.forward(self.theta, 0, x)


class LearnedStructureNative(StructureNative):
    """One small network per part (not shared) and one linear global model. With use_global=False the global model
    is absent (the `distributed` reference SNM-g): corrections stay 0 and nothing is sent to or from it."""

    def __init__(self, n: int, hidden: int, theta: list[float] | None = None, use_global: bool = True) -> None:
        super().__init__(n)
        self.use_global = use_global
        self.small = MLP([5, hidden, 1])
        self.glob = MLP([n, n])
        self.size = n * self.small.size + (self.glob.size if use_global else 0)
        self.theta = theta if theta is not None else [0.0] * self.size
        self.name = "structure_native" if use_global else "distributed"
        self.has_global = use_global

    def init(self, rng: random.Random) -> list[float]:
        out = []
        for _ in range(self.n):
            out += self.small.init(rng)
        if self.use_global:
            out += self.glob.init(rng)
        return out

    def local(self, i, e, v, left, right, correction):
        x = [e, v, 0.0 if left is None else left, 0.0 if right is None else right, correction]
        return self.small.forward(self.theta, i * self.small.size, x)[0]

    def corrections(self, summaries):
        if not self.use_global:
            return [0.0] * self.n
        return self.glob.forward(self.theta, self.n * self.small.size, summaries)


def make(kind: str, n: int, hidden: int, theta=None):
    if kind == "central":
        return LearnedCentral(n, hidden, theta)
    if kind == "structure_native":
        return LearnedStructureNative(n, hidden, theta, use_global=True)
    if kind == "distributed":
        return LearnedStructureNative(n, hidden, theta, use_global=False)
    raise ValueError(kind)


def episode_error(kind, n, hidden, theta, seed, steps=300, link=LinkModel(), stops=(), net_seed=0) -> float:
    """Mean over the steps of the chain's mean squared error, for one episode."""
    setup = make(kind, n, hidden, theta)
    net = Network(link, seed=net_seed)
    for device, a, b in stops:
        net.stop(device, a, b)
    trace = run(setup, MassChain(n=n, seed=seed), net, steps)
    return sum(trace.errors) / len(trace.errors)


def random_search(kind, n, hidden, seed, sigma, alpha, iterations, directions=8, steps=300, on_iteration=None):
    """Basic random search (the family of Augmented Random Search, V1 with reward scaling).

    Each iteration draws `directions` random directions, each coordinate uniform with unit variance (in place of
    ARS's Gaussian, whose sampling uses log and cos, which are not bit-identical across operating systems), and evaluates theta +- sigma * delta on one training
    episode each (the same episode seed for both signs). The update is alpha / (directions * std) * sum of
    (r_plus - r_minus) * delta, where r is minus the episode's mean error and std is the standard deviation of the
    2 * directions returns. Training episode seeds start at 10_000 * (seed + 1), away from the test and validation seeds.
    Returns theta and the number of environment steps used.
    """
    rng = random.Random(seed)
    theta = make(kind, n, hidden).init(rng)
    env_steps = 0
    episode_seed = 10_000 * (seed + 1)
    for it in range(iterations):
        deltas, diffs, returns = [], [], []
        for _ in range(directions):
            delta = [rng.uniform(-SQRT3, SQRT3) for _ in theta]
            plus = [a + sigma * d for a, d in zip(theta, delta)]
            minus = [a - sigma * d for a, d in zip(theta, delta)]
            r_plus = -episode_error(kind, n, hidden, plus, episode_seed, steps)
            r_minus = -episode_error(kind, n, hidden, minus, episode_seed, steps)
            episode_seed += 1
            env_steps += 2 * steps
            deltas.append(delta)
            diffs.append(r_plus - r_minus)
            returns += [r_plus, r_minus]
        mean = sum(returns) / len(returns)
        std = math.sqrt(sum((x - mean) * (x - mean) for x in returns) / len(returns))
        if std > 0.0:
            scale = alpha / (directions * std)
            for delta, diff in zip(deltas, diffs):
                c = scale * diff
                theta = [a + c * d for a, d in zip(theta, delta)]
        if on_iteration is not None:
            on_iteration(it, theta, env_steps)
    return theta, env_steps
