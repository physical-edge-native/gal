"""The comparison runner for erg walking (issue #68): every set-up of the robot comparison under the same faults and
seeds, with the measures of the measures record and the thresholds of docs/design/2027-01-02-erg-comparison-thresholds.md.

A set-up is one of erg's policies run as deployed (gal/erg_walk.py):
- "central-ideal": erg's whole-body policy as erg trained it (no links);
- "central-links": the same policy with its sensors and commands over the links;
- "snm": a per-leg policy with messages inside the network (erg's arms R, NG; N2 and N1 are the `distributed`
  references without a global model).

Until erg's arms are final, the runner is exercised on untrained policies (`erg_walk.make_policy`). Trained policies
come from erg's run directories through `load_policy`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from . import erg_walk as W
from .links import LinkModel

import numpy as np  # noqa: E402
import torch  # noqa: E402

SEEDS = (0, 1, 2, 3, 4)
SETTLE_S, HOLD_S = 2.0, 10.0  # erg's L1: 10 s at the command, after settling
DT = 0.02


@dataclass
class SetUp:
    label: str
    arm: str
    mode: str  # "central-ideal", "central-links" or "snm"
    model: object = None
    env_cfg: dict | None = None

    def run(self, faults, seed, steps, command_fn=None):
        if self.mode == "snm":
            return W.run_structure_native(self.model, self.env_cfg, faults, seed, steps, command_fn=command_fn)
        return W.run_central(self.model, self.env_cfg, faults, seed, steps, ideal=self.mode == "central-ideal",
                             command_fn=command_fn)


def load_policy(arm: str, checkpoint: str):
    """A trained policy from erg's checkpoint, built from the checkpoint's own settings ("hp" and "env_config"), as
    erg.walk.evaluate does. `arm` is only checked against the checkpoint's settings."""
    from erg.walk import env as E
    from erg.walk import train as T

    state = torch.load(checkpoint, weights_only=False)
    hp, cfg = state["hp"], dict(state["env_config"])
    # erg's C0L was trained with erg.walk's own emulation of the links (env_config["central_links"]). gal's runner
    # emulates the links itself, so the key is removed: otherwise the delay would be applied twice.
    cfg.pop("central_links", None)
    env = E.WalkEnv(seed=0, config=cfg)
    model = T.make_model(hp, cfg, env.obs_dim, env.act_dim, env.critic_dim)
    model.load_state_dict(state["model"])
    model.eval()
    expect = {"C0": "central", "C0L": "central"}.get(arm, "split")
    if hp["form"] != expect:
        raise ValueError(f"{checkpoint}: form {hp['form']}, expected {expect} for {arm}")
    return model, cfg


def untrained(label, arm, mode, seed=0) -> SetUp:
    model, cfg = W.make_policy(arm, seed=seed)
    return SetUp(label, arm, mode, model, cfg)


def l1_l3(setup: SetUp, faults, seed, vx=0.15):
    """erg's L1 (10 s mean forward speed within 20 % of the command) and L3 (no fall), at one forward command."""
    n0, n = int(SETTLE_S / DT), int(HOLD_S / DT)
    ep, _ = setup.run(faults, seed, n0 + n, command_fn=lambda t: (vx, 0.0, 0.0))
    if ep.fell:
        return {"l1": False, "l3": False, "mean_vx": None}
    mean_vx = float(np.mean(ep.vx[n0:]))
    return {"l1": abs(mean_vx - vx) <= 0.2 * abs(vx), "l3": True, "mean_vx": mean_vx}


def margin(setups, key: str, max_delay=10, need=4):
    """M (key "l1l3": L1 and L3) or M-fall (key "l3"): the largest extra delay, raised from 0, at which the test
    holds on `need` of the seeds. None ("not defined") if it fails already at delay 0. `setups` maps each seed to
    its set-up: the policy trained with that seed, evaluated with that seed."""
    best = None
    for d in range(max_delay + 1):
        faults = W.Faults(link=LinkModel(delay=d))
        ok = 0
        for s, setup in setups.items():
            r = l1_l3(setup, faults, s)
            ok += (r["l1"] and r["l3"]) if key == "l1l3" else r["l3"]
        if ok < need:
            break
        best = d
    return best


def margins_per_seed(setups, key: str, max_delay=10) -> dict:
    """Each seed's own margin: the largest extra delay d such that the seed passes the test (key "l1l3": L1 and L3;
    "l3": L3 alone) at every delay from 0 to d. None ("not defined") if the seed fails already at delay 0. Each seed
    is swept until its first failure, so the shared rule ("differ": per-seed ranges that do not overlap) can be
    applied to M (issue #78)."""
    out = {}
    for s, setup in setups.items():
        best = None
        for d in range(max_delay + 1):
            r = l1_l3(setup, W.Faults(link=LinkModel(delay=d)), s)
            ok = (r["l1"] and r["l3"]) if key == "l1l3" else r["l3"]
            if not ok:
                break
            best = d
        out[s] = best
    return out


def margin_values(per_seed: dict) -> list:
    """Per-seed margins as numbers for the rule: "not defined" counts as -1 (it failed at delay 0)."""
    return [-1 if v is None else v for v in per_seed.values()]


def tracking(setup: SetUp, seed, every_s=2.0, total_s=30.0, vx_range=(-0.23, 0.23)):
    """W1: forward commands redrawn every 2 s for 30 s; mean |v_x - c_x|."""
    rng = np.random.default_rng(seed + 7919)
    every, n = int(every_s / DT), int(total_s / DT)
    draws = [float(rng.uniform(*vx_range)) for _ in range(n // every + 1)]
    ep, _ = setup.run(W.Faults(), seed, n, command_fn=lambda t: (draws[t // every], 0.0, 0.0))
    err = [abs(v - draws[k // every]) for k, v in enumerate(ep.vx)]
    return {"lin_err_mps": float(np.mean(err)) if err else None, "fell": ep.fell, "steps": ep.steps}


def stop_test(setup: SetUp, device: str, seed, stop_s=2.0, after_s=3.0, vx=0.15, rebuild=False):
    """A device stopped for `stop_s` after settling; no fall during the stop and `after_s` after it (H4)."""
    n0, ns, na = int(SETTLE_S / DT), int(stop_s / DT), int(after_s / DT)
    faults = W.Faults(stops=((device, n0, n0 + ns),), rebuild=rebuild)
    ep, _ = setup.run(faults, seed, n0 + ns + na, command_fn=lambda t: (vx, 0.0, 0.0))
    out = {"fell": ep.fell, "steps": ep.steps}
    if rebuild and ep.slots_ok:
        out["u_stop"] = W.neighbour_update_steps(ep, n0)
        out["u_back"] = W.neighbour_update_steps(ep, n0 + ns)
    return out


def loss_test(setup: SetUp, loss, seed, vx=0.15):
    r = l1_l3(setup, W.Faults(link=LinkModel(loss=loss)), seed, vx)
    return r


def evaluate(setups, quick=False) -> dict:
    """Every measure of the comparison for one set-up. `setups` maps each seed to its set-up (the policy trained with
    that seed; untrained: the same policy for every seed), evaluated with that seed. `quick` shortens the delay
    search for tests."""
    first = next(iter(setups.values()))
    c = W.counts(first.model)
    k = W.reach(first.model)
    res = {"label": first.label, "arm": first.arm, "mode": first.mode, "counts": c, "reach": k,
           "seeds": list(setups)}
    items = list(setups.items())
    res["w1"] = [tracking(u, s) for s, u in items]
    res["l1_l3"] = [l1_l3(u, W.Faults(), s) for s, u in items]
    res["M"] = margin(setups, "l1l3", max_delay=2 if quick else 10)
    res["M_fall"] = margin(setups, "l3", max_delay=2 if quick else 10)
    res["loss"] = {str(p): [loss_test(u, p, s) for s, u in items] for p in (0.1, 0.3)}
    if first.mode == "snm" and first.model.global_model:
        res["global_stop"] = [stop_test(u, W.GLOBAL, s) for s, u in items]
    elif first.mode == "central-links":
        res["centre_stop"] = [stop_test(u, W.CENTRE, s) for s, u in items]
    rebuild = first.mode == "snm"
    res["leg_stop"] = [stop_test(u, W.leg(2), s, stop_s=1.0, rebuild=rebuild) for s, u in items]
    return res


def fall_share(setups, episodes=100, every_s=2.0, total_s=30.0) -> dict:
    """The global model's test (docs/design/2027-01-02-c0l-and-global-model-test.md): for each training seed, the
    share of `episodes` episodes of the W1 protocol (forward commands redrawn every 2 s for 30 s, evaluation seeds
    0..episodes-1) in which the robot fell, and the mean W1 error."""
    out = {}
    for k, setup in setups.items():
        falls, errs = 0, []
        for e in range(episodes):
            r = tracking(setup, e, every_s=every_s, total_s=total_s)
            falls += r["fell"]
            if r["lin_err_mps"] is not None:
                errs.append(r["lin_err_mps"])
        out[k] = {"fall_share": falls / episodes, "w1_mean": float(np.mean(errs)) if errs else None,
                  "episodes": episodes}
    return out


def differ(a: list, b: list) -> bool:
    """The shared rule: at least 5 seeds each, and the per-seed ranges do not overlap."""
    return len(a) >= 5 and len(b) >= 5 and (max(a) < min(b) or max(b) < min(a))


def hypotheses(snm: dict, central: dict) -> dict:
    """H1-H5 of the thresholds record for one pair. "undecided" where the record says so."""
    def mean_err(r):
        vals = [x["lin_err_mps"] for x in r["w1"] if x["lin_err_mps"] is not None]
        return float(np.mean(vals)) if vals else None

    out = {}
    e_s, e_c = mean_err(snm), mean_err(central)
    out["H1"] = None if e_s is None or e_c is None else bool(e_s <= e_c + 0.023)
    largest = max(d["params"] for name, d in snm["counts"]["devices"].items() if name.startswith("leg"))
    out["H2"] = bool(largest <= 8192)
    out["H3"] = bool(max(v for name, v in snm["reach"].items() if name.startswith("leg")) <= 0.25)
    if "global_stop" in snm:
        out["H4"] = bool(sum(not r["fell"] for r in snm["global_stop"]) >= 4)
    out["H5"] = "undecided (M not defined)" if snm["M"] is None else bool(snm["M"] >= 2)
    return out


def dump(results, path):
    with open(path, "w") as f:
        json.dump(results, f, indent=1, default=float)
