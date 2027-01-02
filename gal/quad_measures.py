"""The quadruped walking measures W1-W9 (docs/design/2027-01-01-quadruped-walking-measures.md, #60) on erg's walking
task (`erg.walk.env.WalkEnv`), for any controller that gives 12 joint targets (issue #63).

A controller is a callable `controller(t_s, env) -> joint targets (rad, in erg.robot.JOINT_NAMES order)`, called once
per 20 ms control period. The first user is erg's hand-made trot (`erg.gait.trot_targets`), a baseline that needs no
training.

Conventions (as in the measures record):
- speeds also as Froude numbers v^2 / (g h), impulses divided by m sqrt(g h), with h = erg.walk's HIP_HEIGHT["erg"];
- torque and power are sampled at each control step from the servo model at that state (the affine position servo of
  erg.walk's env), not integrated over the 2 ms physics steps;
- a fall is erg.walk's rule (a body other than a foot on the floor, or a tilt above 60 degrees).
"""

from __future__ import annotations

import math

from . import erg_walk as _  # noqa: F401  (puts erg on sys.path from ERG_PATH)

import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from erg.walk import env as E  # noqa: E402

G = 9.81
H = E.HIP_HEIGHT["erg"]


def make_env(seed: int = 0):
    env = E.WalkEnv(seed=seed, config={"form": "central", "obs_foot_contact": True})
    env.resample_every = 1 << 40  # commands are set by the test, never redrawn by the env
    env.max_steps = 1 << 40  # episodes are ended by the test
    return env


def mass(env) -> float:
    return float(env.m.body_mass[1:].sum())


def _apply(env, targets):
    a = (np.asarray(targets, dtype=float) - env.stand) / env.cfg["action_scale"]
    return env.step(a)


def _set_command(env, vx, vy=0.0, yaw=0.0):
    env.command[:] = (vx, vy, yaw)


def run(env, controller, commands, steps, push=None, gravity_tilt=None):
    """Run `steps` control steps. `commands(t_step) -> (vx, vy, yaw)`. `push = (first, steps, fx, fy)` in N.
    `gravity_tilt = (angle_rad, heading_rad)` tilts gravity, which on flat ground is a slope of that angle rising
    towards `heading` (the floor's friction is the same as on a real slope; its contacts see the same normal).
    Returns per-step records and whether the robot fell."""
    if gravity_tilt is not None:
        a, hd = gravity_tilt
        env.m.opt.gravity[:] = (G * math.sin(a) * -math.cos(hd), G * math.sin(a) * -math.sin(hd), -G * math.cos(a))
    rec = {"v": [], "w": [], "cmd": [], "tau": [], "dq": [], "targets": [], "xy": [], "yaw": [], "angvel": []}
    fell = False
    for k in range(steps):
        _set_command(env, *commands(k))
        env.d.xfrc_applied[:] = 0.0
        if push is not None and push[0] <= k < push[0] + push[1]:
            env.d.xfrc_applied[1, 0:2] = push[2:4]
        targets = controller(k * env.dt, env)
        rec["targets"].append(np.array(targets))
        rec["cmd"].append(env.command.copy())
        _, _, done, info = _apply(env, targets)
        if info["fell"]:
            fell = True
            break
        R = env._rot()
        rec["v"].append((R.T @ env.d.qvel[0:3])[0:2].copy())
        rec["w"].append(float(env.d.qvel[5]))
        rec["tau"].append(env._actuator_force().copy())
        rec["dq"].append(env.d.qvel[env.vadr].copy())
        rec["xy"].append(env.d.qpos[0:2].copy())
        rec["yaw"].append(math.atan2(R[1, 0], R[0, 0]))
        rec["angvel"].append(env.d.qvel[3:6].copy())
    env.m.opt.gravity[:] = (0.0, 0.0, -G)
    env.d.xfrc_applied[:] = 0.0
    return rec, fell


# ---- W1 command tracking -----------------------------------------------------------------------------------------


def w1_tracking(controller, seed, vx_range=(-0.23, 0.23), vy_range=(0.0, 0.0), yaw_range=(0.0, 0.0), every_s=2.0,
                total_s=30.0):
    """Commands redrawn every 2 s for 30 s (Hwangbo et al. 2019's protocol); mean |v - c| and |w - c|."""
    env = make_env(seed)
    rng = np.random.default_rng(seed + 7919)
    n, every = int(total_s / env.dt), int(every_s / env.dt)
    draws = [(rng.uniform(*vx_range), rng.uniform(*vy_range), rng.uniform(*yaw_range)) for _ in range(n // every + 1)]
    rec, fell = run(env, controller, lambda k: draws[k // every], n)
    cmd = np.array(rec["cmd"][:len(rec["v"])])
    v, w = np.array(rec["v"]), np.array(rec["w"])
    lin = float(np.mean(np.linalg.norm(v - cmd[:, 0:2], axis=1))) if len(v) else float("nan")
    yaw = float(np.mean(np.abs(w - cmd[:, 2]))) if len(w) else float("nan")
    return {"lin_err_mps": lin, "yaw_err_radps": yaw, "fell": fell, "steps": len(v)}


def l1_reached(controller, seed, vx, seconds=10.0, settle_s=2.0, tolerance=0.2):
    """erg's L1 for one forward command: no fall for `seconds`, and the mean forward speed within 20 %."""
    env = make_env(seed)
    n0, n = int(settle_s / env.dt), int(seconds / env.dt)
    rec, fell = run(env, controller, lambda k: (vx, 0.0, 0.0), n0 + n)
    if fell:
        return {"reached": False, "fell": True, "mean_vx": float("nan")}
    mean_vx = float(np.mean(np.array(rec["v"])[n0:, 0]))
    return {"reached": abs(mean_vx - vx) <= tolerance * abs(vx), "fell": False, "mean_vx": mean_vx}


# ---- W2 falls ------------------------------------------------------------------------------------------------------


def w2_falls(controller, seeds, vx_range=(-0.23, 0.23), seconds=20.0):
    fell, ttf = 0, []
    for s in seeds:
        env = make_env(s)
        vx = np.random.default_rng(s + 104729).uniform(*vx_range)
        n = int(seconds / env.dt)
        rec, f = run(env, controller, lambda k: (vx, 0.0, 0.0), n)
        fell += f
        ttf.append(len(rec["v"]) / n)
    return {"fall_share": fell / len(seeds), "ttf_mean": float(np.mean(ttf)), "episodes": len(seeds)}


# ---- W3 push recovery ----------------------------------------------------------------------------------------------


def w3_push(controller, seed, vx=0.15, directions=8, push_s=0.1, step=0.05, max_levels=40, settle_s=2.0, after_s=3.0):
    """Largest impulse (in units of m sqrt(g h)) survived per direction: no fall within 3 s after a 0.1 s push."""
    env0 = make_env(seed)
    unit = mass(env0) * math.sqrt(G * H)  # N s
    out = {}
    for k in range(directions):
        ang = 2 * math.pi * k / directions
        best = 0.0
        for level in range(1, max_levels + 1):
            impulse = level * step * unit
            f = impulse / push_s
            env = make_env(seed)
            n0, np_, n1 = int(settle_s / env.dt), int(push_s / env.dt), int(after_s / env.dt)
            _, fell = run(env, controller, lambda t: (vx, 0.0, 0.0), n0 + np_ + n1,
                          push=(n0, np_, f * math.cos(ang), f * math.sin(ang)))
            if fell:
                break
            best = level * step
        out[round(math.degrees(ang))] = best
    return {"survived_by_direction": out, "min": min(out.values()), "unit_Ns": unit,
            "capped_at": max_levels * step}


# ---- W5 slope ------------------------------------------------------------------------------------------------------


def w5_slope(controller, seed, vx=0.15, step_deg=2.5, max_deg=30.0, seconds=10.0, settle_s=2.0, runs=5):
    """Largest slope crossed up and down: no fall in 10 s and at least half the commanded distance made good (the
    demotion rule of Rudin et al. 2021), on 4 of 5 runs."""
    res = {}
    for direction, sign in (("up", 1.0), ("down", -1.0)):
        best = 0.0
        deg = step_deg
        while deg <= max_deg + 1e-9:
            ok = 0
            for r in range(runs):
                env = make_env(seed + r)
                n0, n = int(settle_s / env.dt), int(seconds / env.dt)
                heading = 0.0 if sign > 0 else math.pi  # gravity tilted so that the robot walks up (or down)
                rec, fell = run(env, controller, lambda k: (vx, 0.0, 0.0), n0 + n,
                                gravity_tilt=(math.radians(deg), heading))
                if fell:
                    continue
                made = rec["xy"][-1][0] - rec["xy"][n0 - 1][0]
                ok += made >= 0.5 * vx * seconds
            if ok >= 4:
                best = deg
                deg += step_deg
            else:
                break
        res[direction] = best
    return res


# ---- W6-W8 energy, smoothness, torque margin -----------------------------------------------------------------------


def w678(controller, seed, vx=0.15, seconds=10.0, settle_s=2.0):
    env = make_env(seed)
    n0, n = int(settle_s / env.dt), int(seconds / env.dt)
    rec, fell = run(env, controller, lambda k: (vx, 0.0, 0.0), n0 + n)
    if fell:
        return {"fell": True}
    tau, dq = np.array(rec["tau"])[n0:], np.array(rec["dq"])[n0:]
    power = np.clip(tau * dq, 0.0, None).sum(axis=1)  # [tau * qdot]+ summed over the actuators
    v = float(np.mean(np.array(rec["v"])[n0:, 0]))
    cot = float(np.mean(power) / (mass(env) * G * v)) if v > 0 else float("nan")
    tgt = np.array(rec["targets"])[n0:n0 + len(tau)]
    frac = np.abs(tau) / env.force_limit
    return {"fell": False, "mean_vx": v, "froude": v * v / (G * H), "cot_mech": cot,
            "action_rate": float(np.mean(np.sum(np.diff(tgt, axis=0) ** 2, axis=1))),
            "torque_change": float(np.mean(np.sum(np.diff(tau, axis=0) ** 2, axis=1))),
            "torque_p95_frac": float(np.percentile(frac, 95)), "torque_max_frac": float(frac.max()),
            "share_above_0_9": float(np.mean(frac > 0.9))}


# ---- W9 standing still ---------------------------------------------------------------------------------------------


def w9_still(controller, seed, vx=0.15, walk_s=2.0, still_s=20.0):
    env = make_env(seed)
    n0, n = int(walk_s / env.dt), int(still_s / env.dt)
    rec, fell = run(env, controller, lambda k: (vx if k < n0 else 0.0, 0.0, 0.0), n0 + n)
    if fell:
        return {"fell": True}
    xy, yaw, av = np.array(rec["xy"]), np.array(rec["yaw"]), np.array(rec["angvel"])
    dyaw = math.atan2(math.sin(yaw[-1] - yaw[n0 - 1]), math.cos(yaw[-1] - yaw[n0 - 1]))
    return {"fell": False, "drift_m": float(np.linalg.norm(xy[-1] - xy[n0 - 1])), "drift_yaw_rad": abs(dyaw),
            "angvel_rms": float(np.sqrt(np.mean(np.sum(av[n0:] ** 2, axis=1))))}
