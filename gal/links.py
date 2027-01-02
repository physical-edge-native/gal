"""The link model and the network between devices.

Every message between two different devices goes through a Network, in both set-ups: the exchanges between small
models, the summaries and corrections of the global model, and a central policy's readings and commands
(design record 2027-01-01-control-comparison-measures.md, section 2.3).

Timing: a message sent at step t is available to its receiver from step t + BASE_DELAY + delay + j, where j is drawn
uniformly from 0..jitter. With BASE_DELAY = 1 this is one exchange per step, as in erg and gauss.

Determinism: all randomness comes from one random.Random(seed). Each send draws exactly two numbers (loss, then jitter),
in the order of the calls, so the stream depends only on the sequence of sends. Only +, -, *, / and comparisons are used
on floats, so results are bit-identical across operating systems.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

BASE_DELAY = 1


@dataclass(frozen=True)
class LinkModel:
    """Faults of a link: the share of messages lost, extra delay in steps, and jitter in steps."""

    loss: float = 0.0
    delay: int = 0
    jitter: int = 0

    def __post_init__(self) -> None:
        if not 0.0 <= self.loss <= 1.0:
            raise ValueError("loss must be in [0, 1]")
        if self.delay < 0 or self.jitter < 0:
            raise ValueError("delay and jitter must be >= 0")


class Network:
    """Carries messages between devices with one LinkModel, and knows when each device is stopped."""

    def __init__(self, model: LinkModel, seed: int) -> None:
        self.model = model
        self._rng = random.Random(seed)
        self._queue: list[tuple[int, int, int, str, str, object]] = []
        self._seq = 0
        self._stops: dict[str, list[tuple[int, int]]] = {}
        self.sent = 0
        self.lost = 0
        self.discarded = 0

    def stop(self, device: str, start: int, end: int) -> None:
        """Stop a device for steps start <= t < end. A stopped device computes, sends and receives nothing."""
        if end <= start:
            raise ValueError("end must be after start")
        self._stops.setdefault(device, []).append((start, end))

    def is_up(self, device: str, t: int) -> bool:
        """A name "device#channel" is a channel of that device: it is up when the device is."""
        device = device.split("#", 1)[0]
        return not any(a <= t < b for a, b in self._stops.get(device, ()))

    def send(self, t: int, src: str, dst: str, payload: object, base: int = BASE_DELAY) -> None:
        """Send at step t. `base` is the link's own delay before the faults: BASE_DELAY (one exchange per step), or 0
        for an exchange within the step (available later in the same step, to receivers that read after it)."""
        if base < 0:
            raise ValueError("base must be >= 0")
        if src.split("#", 1)[0] == dst.split("#", 1)[0]:
            raise ValueError("a device does not send to itself; local data needs no link")
        if not self.is_up(src, t):
            return
        self.sent += 1
        u = self._rng.random()
        j = self._rng.randint(0, self.model.jitter)
        if u < self.model.loss:
            self.lost += 1
            return
        arrival = t + base + self.model.delay + j
        self._queue.append((arrival, t, self._seq, src, dst, payload))
        self._seq += 1

    def receive(self, t: int, dst: str) -> dict[str, object]:
        """Messages for dst available at step t, newest per sender. Messages that arrived while dst was stopped are
        discarded."""
        if not self.is_up(dst, t):
            return {}
        keep = []
        newest: dict[str, tuple[int, int, object]] = {}
        for item in self._queue:
            arrival, sent_t, seq, src, d, payload = item
            if d != dst or arrival > t:
                keep.append(item)
                continue
            if not self.is_up(dst, arrival):
                self.discarded += 1
                continue
            old = newest.get(src)
            if old is None or (sent_t, seq) > (old[0], old[1]):
                newest[src] = (sent_t, seq, payload)
        self._queue = keep
        return {src: v[2] for src, v in sorted(newest.items())}
