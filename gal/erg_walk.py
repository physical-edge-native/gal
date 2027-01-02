"""Faults and counters for erg's walking policies (issue #58, proposal #56).

This module runs a policy of erg's walking study (`erg.walk`, erg at the commit named in ERG_COMMIT) as it would run on
the robot's devices, and sends every value that crosses between devices through gal's Network (gal/links.py):

- **Central** (erg's whole-body form, `ActorCritic`): the leg boards send their joint angles, speeds, loads and foot
  contact to the central device; the central device sends each board its three joint targets. The torso's inertial
  unit and the command are on the central device. `ideal=True` runs the policy as erg trained it (no links).
- **Structure-Native** (erg's per-leg form with messages inside the network, `PerLegNet`, with or without the
  global model): each leg board runs the shared per-leg network on its own values. The messages of round 1 are
  computed from a leg's values of the step before and cross one step late; the later rounds cross within the step;
  the summaries go to the global model within the step, and the corrections come back one step late. With no
  faults this reproduces erg's training exactly (tested).

The same rules hold in both set-ups (proposal #56, section 9):
- a board that is itself stopped goes limp (zero torque);
- a board that receives nothing it needs for TIMEOUT_STEPS (0.1 s, erg's neighbour timeout) goes to erg's soft hold
  ("damping"): every control period the joint's goal is its present position (the torque cap of erg's safety states
  is not applied; erg found it made no difference in MuJoCo, docs/design/2026-12-02-safety-states.md);
- until then, a board holds its last command (Central) or keeps using the last values it received (Structure-Native).

Needs numpy, torch, mujoco and an erg checkout: set ERG_PATH, or put erg on sys.path.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass, field

from .links import LinkModel, Network

ERG_COMMIT = "e5a405c"  # erg branch 226-ablations, the ablation study's code (not yet on erg's main)
TIMEOUT_STEPS = 5  # 0.1 s at 20 ms: erg's neighbour timeout
CENTRE, GLOBAL = "centre", "global"

if os.environ.get("ERG_PATH") and os.environ["ERG_PATH"] not in sys.path:
    sys.path.insert(0, os.environ["ERG_PATH"])

import mujoco  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from erg.walk import env as E  # noqa: E402
from erg.walk import train as T  # noqa: E402


def leg(i: int) -> str:
    return f"leg{i}"


@dataclass
class Faults:
    link: LinkModel = field(default_factory=LinkModel)
    stops: tuple = ()  # (device, first step, end step): the device is stopped for first <= t < end
    push: tuple | None = None  # (first step, steps, (fx, fy) in N, world frame) applied to the torso
    rebuild: bool = False  # Structure-Native: re-route a silent neighbour's slot to the diagonal leg (condition 3)


@dataclass
class Episode:
    lin_err: list = field(default_factory=list)
    vx: list = field(default_factory=list)  # forward speed in the heading frame (m/s), per step
    yaw_err: list = field(default_factory=list)
    fell: bool = False
    steps: int = 0
    damped: dict = field(default_factory=dict)  # board -> steps spent in damping
    seconds: float = 0.0
    slots_ok: list = field(default_factory=list)  # Structure-Native with rebuild: every live leg's slots are right


def make_policy(arm: str, seed: int = 0):
    """An untrained policy of one of erg's arms, with erg's initialisation from `seed` (for tests and timing)."""
    from erg.walk import arms

    args, hp, env_cfg = T.settings(["--out", "unused", "--seed", str(seed)] + arms.ARMS[arm])
    torch.manual_seed(seed)
    env = E.WalkEnv(seed=seed, config=env_cfg)
    model = T.make_model(hp, env_cfg, env.obs_dim, env.act_dim, env.critic_dim)
    model.eval()
    return model, env_cfg


class _Boards:
    """What the leg boards do with the joints: limp when stopped, damping after the timeout, else the command."""

    def __init__(self, env):
        self.env = env
        self.saved_range = env.m.actuator_forcerange.copy()

    def apply(self, action: np.ndarray, mode: list[str]) -> np.ndarray:
        """`mode[i]` for leg i in erg's LEGS order: "run", "damp" or "limp". Returns the action to give env.step."""
        env, a = self.env, np.array(action, dtype=float)
        rng = env.m.actuator_forcerange
        rng[:] = self.saved_range
        q = env.d.qpos[env.qadr]
        for i, m in enumerate(mode):
            idx = env.leg_act[i]
            if m == "damp":  # goal = present position, re-anchored every period
                a[idx] = (q[idx] - env.stand[idx]) / env.cfg["action_scale"]
            elif m == "limp":
                rng[idx] = 0.0
        return a

    def restore(self):
        self.env.m.actuator_forcerange[:] = self.saved_range


def _push(env, faults: Faults, t: int):
    env.d.xfrc_applied[:] = 0.0
    if faults.push is not None:
        start, steps, (fx, fy) = faults.push
        if start <= t < start + steps:
            env.d.xfrc_applied[1, 0:2] = (fx, fy)  # body 1 is the torso


def _env(seed, env_cfg, command_fn):
    env = E.WalkEnv(seed=seed, config=env_cfg)
    if command_fn is not None:  # the test sets the command; the env neither redraws it nor times out
        env.resample_every = 1 << 40
        env.max_steps = 1 << 40
        env.command[:] = command_fn(0)
    return env


def run_central(model, env_cfg, faults: Faults, seed: int, steps: int, ideal: bool = False, net_seed: int = 0,
                command_fn=None):
    """`command_fn(t) -> (vx, vy, yaw)` sets the command every step; without it the env draws its own."""
    env = _env(seed, env_cfg, command_fn)
    net, boards, ep = Network(faults.link, net_seed), _Boards(env), Episode()
    for device, a, b in faults.stops:
        net.stop(device, a, b)
    obs = env._obs()
    nu = env.nu
    # The centre's table of what it last received, filled with the true values at the start (a power-up handshake).
    table = obs.copy()
    own_last = np.zeros(nu)  # the centre's own last output (the observation's previous action)
    cmd = [np.zeros(3) for _ in range(E.N_LEGS)]  # each board's last command, as joint actions
    heard = [0] * E.N_LEGS
    contact_col = {i: 57 + env.leg_act[i][0] // E.LEG_JOINTS for i in range(E.N_LEGS)}
    t0 = time.perf_counter()
    for t in range(steps):
        if command_fn is not None:
            env.command[:] = command_fn(t)
        obs = env._obs()
        if ideal:
            action = model.mean(torch.as_tensor(obs, dtype=torch.float32)[None])[0].detach().numpy()
            mode = ["run"] * E.N_LEGS
        else:
            for i in range(E.N_LEGS):  # 1. the boards send their sensors
                if net.is_up(leg(i), t):
                    idx = env.leg_act[i]
                    net.send(t, leg(i), CENTRE, (obs[9 + idx], obs[21 + idx], obs[33 + idx], obs[contact_col[i]]))
            if net.is_up(CENTRE, t):  # 2. the centre computes from its table
                for src, (q, dq, load, c) in net.receive(t, CENTRE).items():
                    i = int(src[3:])
                    idx = env.leg_act[i]
                    table[9 + idx], table[21 + idx], table[33 + idx], table[contact_col[i]] = q, dq, load, c
                table[0:9] = obs[0:9]  # the torso's inertial unit and the command are on the centre
                table[45:57] = own_last
                out = model.mean(torch.as_tensor(table, dtype=torch.float32)[None])[0].detach().numpy()
                own_last = np.clip(out, -env.cfg["action_clip"], env.cfg["action_clip"])
                for i in range(E.N_LEGS):
                    net.send(t, CENTRE, leg(i), out[env.leg_act[i]].copy())
            action, mode = np.zeros(nu), []
            for i in range(E.N_LEGS):  # 3. the boards apply
                if not net.is_up(leg(i), t):
                    mode.append("limp")
                    continue
                got = net.receive(t, leg(i))
                if CENTRE in got:
                    cmd[i], heard[i] = got[CENTRE], t
                mode.append("damp" if t - heard[i] > TIMEOUT_STEPS else "run")
                action[env.leg_act[i]] = cmd[i]
        for i, m in enumerate(mode):
            ep.damped[leg(i)] = ep.damped.get(leg(i), 0) + (m == "damp")
        _push(env, faults, t)
        a = boards.apply(action, mode)
        _, _, done, info = env.step(a)
        ep.lin_err.append(float(info["lin_err"]))
        ep.yaw_err.append(float(info["yaw_err"]))
        ep.vx.append(float(info["vx"]))
        ep.steps = t + 1
        if done:
            ep.fell = bool(info["fell"])
            break
    boards.restore()
    ep.seconds = time.perf_counter() - t0
    return ep, net


class _Leg:
    """What one leg board of the Structure-Native set-up keeps between steps."""

    def __init__(self, first_corr):
        self.inbox = {}  # (round, sender) -> message, held until a newer one arrives
        self.corr = first_corr
        self.heard = 0
        self.last_from = {}  # sender leg -> last step a message from it arrived (power-up counts as heard)


def _channel(i: int, r: int) -> str:
    return f"{leg(i)}#{r}"


def run_structure_native(model, env_cfg, faults: Faults, seed: int, steps: int, net_seed: int = 0, command_fn=None):
    """Each leg board runs erg's shared per-leg network on its own values.

    Condition 3 of the Structure-Native definition (re-working the neighbours when a board stops) is not in erg's
    network, whose message slots are fixed. With `faults.rebuild`, gal adds it: every leg sends its messages to all
    legs (a broadcast medium, as a radio link gives), and a leg whose slot's sender has been silent for more than
    TIMEOUT_STEPS feeds that slot from the diagonal leg instead (on erg's ring of four, the next leg beyond the
    silent one), until the sender is heard again. Without `rebuild`, each leg sends only to the legs that listen to
    it, and the slots keep their senders. Without faults the two give the same actions.
    """
    env = _env(seed, env_cfg, command_fn)
    net, boards, ep = Network(faults.link, net_seed), _Boards(env), Episode()
    for device, a, b in faults.stops:
        net.stop(device, a, b)
    act, src = model.act, model.src.numpy()
    rounds, use_g = model.rounds, model.global_model
    if faults.rebuild:
        hearers = {i: [k for k in range(E.N_LEGS) if k != i] for i in range(E.N_LEGS)}
    else:
        hearers = {i: [k for k in range(E.N_LEGS) if i in src[k]] for i in range(E.N_LEGS)}

    def slots(i, t):
        """The leg that feeds each message slot of leg i at step t."""
        if not faults.rebuild:
            return list(src[i])
        L, d, out = legs[i], (i + 2) % E.N_LEGS, []
        for j in src[i]:
            silent = t - L.last_from.get(j, L.start) > TIMEOUT_STEPS
            d_live = t - L.last_from.get(d, L.start) <= TIMEOUT_STEPS
            out.append(d if silent and d_live and d not in src[i] else j)
        return out
    with torch.no_grad():
        zero_h = act(model.enc(torch.zeros(E.OWN_OBS)))
        first_msg = model.msg(zero_h).numpy()  # what erg's network sees at t = 0: messages from zero values
        zero_summary = model.summary(zero_h).numpy() if use_g else None
        first_corr = (model.glob(torch.as_tensor(np.tile(zero_summary, E.N_LEGS))).reshape(E.N_LEGS, -1).numpy()
                      if use_g else [None] * E.N_LEGS)
    legs = [_Leg(first_corr[i]) for i in range(E.N_LEGS)]
    for L in legs:
        L.start = 0
    summaries = {}

    def inbox_value(L, r, j):
        m = L.inbox.get((r, j))
        return m if m is not None else (first_msg if r == 0 else np.zeros(E.MSG_SIZE))

    def take(i, t):
        L = legs[i]
        for r in range(rounds):
            for sender, payload in net.receive(t, _channel(i, r)).items():
                j = int(sender[3:].split("#")[0])
                L.inbox[(r, j)] = payload
                L.last_from[j] = t
                L.heard = t
        for sender, payload in net.receive(t, leg(i)).items():  # the global model's correction
            L.corr = payload
            L.heard = t

    t0 = time.perf_counter()
    with torch.no_grad():
        for t in range(steps):
            if command_fn is not None:
                env.command[:] = command_fn(t)
            obs = env._obs()
            own = obs[env.critic_dim:].reshape(E.N_LEGS, env.leg_obs)[:, :E.OWN_OBS]
            h, enc_now, mode = {}, {}, []
            for i in range(E.N_LEGS):
                if not net.is_up(leg(i), t):
                    mode.append("limp")
                    continue
                if t > 0 and not net.is_up(leg(i), t - 1):  # back after a stop: start again, as at power-up
                    legs[i] = _Leg(first_corr[i])
                    legs[i].heard = t
                    legs[i].start = t
                take(i, t)
                enc_now[i] = act(model.enc(torch.as_tensor(own[i], dtype=torch.float32)))
                h[i] = enc_now[i]
                mode.append("damp" if t - legs[i].heard > TIMEOUT_STEPS else "run")
            cur = {i: slots(i, t) for i in h}
            if faults.rebuild:
                ok = True
                for i in h:
                    d = (i + 2) % E.N_LEGS
                    truth = [j if net.is_up(leg(j), t) or not net.is_up(leg(d), t) or d in src[i] else d for j in src[i]]
                    ok = ok and cur[i] == truth
                ep.slots_ok.append(ok)
            for r in range(rounds):
                new_h = {}
                for i in h:
                    L = legs[i]
                    x = [h[i], torch.as_tensor(np.concatenate([inbox_value(L, r, j) for j in cur[i]]),
                                               dtype=torch.float32)]
                    if use_g:
                        x.append(torch.as_tensor(L.corr, dtype=torch.float32))
                    new_h[i] = act(model.upd(torch.cat(x)))
                h = new_h
                if r + 1 < rounds:  # exchange within the step: this round's messages, for the next round
                    for i in h:
                        m = model.msg(h[i]).numpy()
                        for k in hearers[i]:
                            net.send(t, leg(i), _channel(k, r + 1), m, base=0)
                    for k in h:
                        take(k, t)
            action = np.zeros(env.nu)
            for i in h:
                action[env.leg_act[i]] = model.head(h[i]).numpy()
            for i in h:  # round 1's messages for the next step, from this step's values; the summary
                m0 = model.msg(enc_now[i]).numpy()
                for k in hearers[i]:
                    net.send(t, leg(i), _channel(k, 0), m0)
                if use_g:
                    net.send(t, leg(i), GLOBAL, model.summary(enc_now[i]).numpy(), base=0)
            if use_g and net.is_up(GLOBAL, t):
                for sender, sm in net.receive(t, GLOBAL).items():
                    summaries[int(sender[3:])] = sm
                s_all = np.concatenate([summaries.get(i, zero_summary) for i in range(E.N_LEGS)])
                c = model.glob(torch.as_tensor(s_all, dtype=torch.float32)).reshape(E.N_LEGS, -1).numpy()
                for i in range(E.N_LEGS):
                    net.send(t, GLOBAL, leg(i), c[i].copy())
            for i, m in enumerate(mode):
                ep.damped[leg(i)] = ep.damped.get(leg(i), 0) + (m == "damp")
            _push(env, faults, t)
            a = E_to_env(env, boards.apply(action, mode))
            _, _, done, info = env.step(a)
            ep.lin_err.append(float(info["lin_err"]))
            ep.yaw_err.append(float(info["yaw_err"]))
            ep.vx.append(float(info["vx"]))
            ep.steps = t + 1
            if done:
                ep.fell = bool(info["fell"])
                break
    boards.restore()
    ep.seconds = time.perf_counter() - t0
    return ep, net


def neighbour_update_steps(ep: Episode, event: int):
    """U: steps from a board's stop or return at `event` until every live leg's slots are right again."""
    for t in range(event, len(ep.slots_ok)):
        if ep.slots_ok[t]:
            return t - event
    return None


def E_to_env(env, joint_action: np.ndarray) -> np.ndarray:
    """The split env takes 3 joint targets and MSG_LEARNED unused values per leg, in LEGS order."""
    out = np.zeros((E.N_LEGS, E.LEG_ACT))
    for i in range(E.N_LEGS):
        out[i, :E.LEG_JOINTS] = joint_action[env.leg_act[i]]
    return out.ravel()


# ---- counters ------------------------------------------------------------------------------------------------------


def linear_macs(module) -> int:
    return module.in_features * module.out_features


def counts(model) -> dict:
    """Parameters stored on every device and multiply-adds per control step, from the layer shapes."""
    if isinstance(model, T.ActorCritic):
        lin = [m for m in model.actor if isinstance(m, torch.nn.Linear)]
        p = T.n_params(model.actor)
        macs = sum(linear_macs(m) for m in lin)
        return {"devices": {CENTRE: {"params": p, "macs": macs}}, "stored_params": p, "distinct_params": p,
                "largest_device_macs": macs}
    r = model.rounds
    per_leg_macs = (linear_macs(model.enc) + linear_macs(model.msg) * r + linear_macs(model.upd) * r
                    + linear_macs(model.head) + (linear_macs(model.summary) if model.global_model else 0))
    sizes = model.sizes()
    dev = {leg(i): {"params": sizes["per_leg_params"], "macs": per_leg_macs} for i in range(E.N_LEGS)}
    if model.global_model:
        g_lin = [m for m in model.glob if isinstance(m, torch.nn.Linear)]
        dev[GLOBAL] = {"params": sizes["global_params"], "macs": sum(linear_macs(m) for m in g_lin)}
    return {"devices": dev, "stored_params": sum(d["params"] for d in dev.values()),
            "distinct_params": sizes["robot_distinct_params"], "largest_device_macs": max(d["macs"] for d in dev.values())}


def reach(model) -> dict:
    """K per device: the share of the 12 joints whose next command waits on it. A leg's joints wait on its own
    board, and in the central set-up on the centre. Values kept from earlier messages (neighbours' messages, the
    global model's correction) make nothing wait."""
    shares = {leg(i): E.LEG_JOINTS / (E.N_LEGS * E.LEG_JOINTS) for i in range(E.N_LEGS)}
    if isinstance(model, T.ActorCritic):
        shares[CENTRE] = 1.0
    elif model.global_model:
        shares[GLOBAL] = 0.0
    return shares
