"""The two set-ups of the comparison, wired over the same network, and the episode loop.

Devices:
- "p0".."p{n-1}": one board per part, holding that part's sensor and actuator (in both set-ups);
- "centre": the one device of the central set-up;
- "global": the global model's device in the Structure-Native set-up.

Both set-ups send every message between devices through the same Network, so both pay for the links and both meet
the same faults (design record 2027-01-01-control-comparison-measures.md, section 2.3). A stopped part board outputs
zero force in both.

The controllers here are hand-written stand-ins with the same control law in both set-ups. The learned models come
later; the wiring, timing, faults and counters do not depend on what the models are.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .chain import MassChain
from .links import Network


@dataclass(frozen=True)
class Gains:
    """The stand-in control law: u_i = -kp e_i - kd v_i + kn * sum_j (e_j - e_i) over neighbours j, plus a global term."""

    kp: float = 8.0
    kd: float = 3.0
    kn: float = 1.0
    kg: float = 2.0


def part(i: int) -> str:
    return f"p{i}"


def _law(g: Gains, e: float, v: float, neighbour_errors: list[float], correction: float) -> float:
    u = -g.kp * e - g.kd * v + correction
    for ej in neighbour_errors:
        u += g.kn * (ej - e)
    return u


@dataclass
class Trace:
    errors: list[float] = field(default_factory=list)
    neighbours_ok: list[bool] = field(default_factory=list)  # Structure-Native only: every live part's set is right


def _chain_neighbours(i: int, live: list[bool]) -> tuple[int, ...]:
    """The nearest live part on each side of i."""
    left = next((j for j in range(i - 1, -1, -1) if live[j]), None)
    right = next((j for j in range(i + 1, len(live)) if live[j]), None)
    return tuple(j for j in (left, right) if j is not None)


class Central:
    """One device computes every command from the latest readings it has received."""

    name = "central"

    def __init__(self, n: int, gains: Gains = Gains()) -> None:
        self.n = n
        self.gains = gains
        self._readings = [(0.0, 0.0)] * n  # until a reading arrives, the centre assumes the part is at its target
        self._commands = [0.0] * n  # the last command each part board received

    def devices(self) -> list[str]:
        return [part(i) for i in range(self.n)] + ["centre"]

    def producers(self) -> dict[int, str]:
        """Which device produces the command of each part (used for the reach K)."""
        return {i: "centre" for i in range(self.n)}

    def step(self, t: int, task: MassChain, net: Network, trace: Trace) -> list[float]:
        n, g = self.n, self.gains
        for i in range(n):
            if net.is_up(part(i), t):
                net.send(t, part(i), "centre", task.sensors(i))
        if net.is_up("centre", t):
            for src, reading in net.receive(t, "centre").items():
                self._readings[int(src[1:])] = reading
            errors = [r[0] for r in self._readings]
            mean_e = sum(errors) / n
            for i in range(n):
                nb = [errors[j] for j in _chain_neighbours(i, [True] * n)]
                u = _law(g, errors[i], self._readings[i][1], nb, -g.kg * mean_e)
                net.send(t, "centre", part(i), u)
        forces = []
        for i in range(n):
            if not net.is_up(part(i), t):
                forces.append(0.0)
                continue
            got = net.receive(t, part(i))
            if "centre" in got:
                self._commands[i] = got["centre"]
            forces.append(self._commands[i])
        return forces


class StructureNative:
    """One small model per part board, exchanging with its neighbours only, and one global model.

    Neighbour rule (condition 3 of the pena-meta definition): a part believes every other part is live until a current
    neighbour has been silent for more than `timeout` steps; that part is then believed stopped until a message from
    it arrives. Its neighbours are the nearest believed-live part on each side. A part that comes back after a stop
    starts again from believing every part live. It sends its state to those neighbours, and a summary (its error) to the global model, every
    step. The global model sends each part a correction computed from the latest summaries. A part keeps the last
    correction it received, so no command waits on the global model (K-g = 0 for this wiring).
    """

    name = "structure_native"

    def __init__(self, n: int, gains: Gains = Gains(), timeout: int = 3) -> None:
        self.n = n
        self.gains = gains
        self.timeout = timeout
        self._last_heard = [[0] * n for _ in range(n)]  # part i's last step hearing from part j (or restart)
        self._alive = [[True] * n for _ in range(n)]  # part i's belief about part j
        self._states = [[(0.0, 0.0)] * n for _ in range(n)]  # part i's latest state of part j
        self._correction = [0.0] * n
        self._summaries = [0.0] * n
        self._neighbours = [_chain_neighbours(i, [True] * n) for i in range(n)]

    def devices(self) -> list[str]:
        return [part(i) for i in range(self.n)] + ["global"]

    def producers(self) -> dict[int, str]:
        return {i: part(i) for i in range(self.n)}

    def neighbours(self, i: int) -> tuple[int, ...]:
        return self._neighbours[i]

    def step(self, t: int, task: MassChain, net: Network, trace: Trace) -> list[float]:
        n, g = self.n, self.gains
        forces = []
        for i in range(n):
            if not net.is_up(part(i), t):
                forces.append(0.0)
                continue
            if t > 0 and not net.is_up(part(i), t - 1):  # back after a stop: start again
                self._last_heard[i] = [t] * n
                self._alive[i] = [True] * n
            for src, payload in net.receive(t, part(i)).items():
                if src == "global":
                    self._correction[i] = payload
                else:
                    j = int(src[1:])
                    self._states[i][j] = payload
                    self._last_heard[i][j] = t
                    self._alive[i][j] = True
            for j in self._neighbours[i]:
                if t - self._last_heard[i][j] > self.timeout:
                    self._alive[i][j] = False
            self._neighbours[i] = _chain_neighbours(i, self._alive[i])
            e, v = task.sensors(i)
            nb = [self._states[i][j][0] for j in self._neighbours[i]]
            forces.append(_law(g, e, v, nb, self._correction[i]))
            for j in self._neighbours[i]:
                net.send(t, part(i), part(j), (e, v))
            net.send(t, part(i), "global", e)
        if net.is_up("global", t):
            for src, e in net.receive(t, "global").items():
                self._summaries[int(src[1:])] = e
            mean_e = sum(self._summaries) / n
            for i in range(n):
                net.send(t, "global", part(i), -g.kg * mean_e)
        live = [net.is_up(part(i), t) for i in range(n)]
        trace.neighbours_ok.append(
            all(self._neighbours[i] == _chain_neighbours(i, live) for i in range(n) if live[i])
        )
        return forces


def run(setup, task: MassChain, net: Network, steps: int) -> Trace:
    """Run one episode. The same task, network and faults can be given to either set-up."""
    trace = Trace()
    for t in range(steps):
        forces = setup.step(t, task, net, trace)
        task.step(forces)
        trace.errors.append(task.error())
    return trace


def neighbour_update_steps(trace: Trace, event: int) -> int | None:
    """Measure U: steps from a device change at `event` until every live part has the right neighbours again."""
    for t in range(event, len(trace.neighbours_ok)):
        if trace.neighbours_ok[t]:
            return t - event
    return None
