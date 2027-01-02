"""Run the erg walking comparison (#68) on every set-up and write one JSON file of results.

    ERG_PATH=<erg checkout> python scripts/compare_walk.py --out results/compare-untrained.json            # untrained
    ERG_PATH=<erg checkout> python scripts/compare_walk.py --out r.json --runs <dir>                          # trained

With --runs, <dir> holds erg's run directories <arm>-<seed>/last.pt (the artifacts of erg's ablation runs); each arm is
evaluated with its five trained seeds, seed k's policy with evaluation seed k.

Without --checkpoints the policies are untrained (erg's initialisation, seed 0): this exercises the runner and times it;
its numbers are not results of the comparison.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import torch  # noqa: E402

from gal import compare_walk as C  # noqa: E402

SETUPS = [("C0 ideal", "C0", "central-ideal"), ("C0 over links", "C0", "central-links"),
          ("C0-L over links", "C0L", "central-links"),
          ("R (SNM)", "R", "snm"), ("NG (SNM, 32 x 32)", "NG", "snm"), ("N2 (distributed)", "N2", "snm")]


def _sha256(path):
    import hashlib

    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _setups_for(arm, label, mode, args):
    if args.runs:
        paths = {s: os.path.join(args.runs, f"{arm}-{s}", "last.pt") for s in C.SEEDS}
        if not all(os.path.exists(p) for p in paths.values()):
            return None, None
        return {s: C.SetUp(label, arm, mode, *C.load_policy(arm, p)) for s, p in paths.items()}, paths
    if arm == "C0L":
        return None, None
    u = C.untrained(label, arm, mode)
    return {s: u for s in C.SEEDS}, None


def margins(args):
    t_all = time.perf_counter()
    out = {"test": "per-seed delay margins", "setups": {}}
    for label, arm, mode in SETUPS:
        if mode == "central-ideal":
            continue  # no links: delay does not act on it
        setups, paths = _setups_for(arm, label, mode, args)
        if setups is None:
            print(f"{label}: checkpoints missing, skipped", flush=True)
            continue
        t0 = time.perf_counter()
        m = C.margins_per_seed(setups, "l1l3")
        mf = C.margins_per_seed(setups, "l3")
        out["setups"][label] = {"M_per_seed": m, "M_fall_per_seed": mf, "cpu_s": time.perf_counter() - t0,
                                "trained": bool(paths)}
        if paths:
            out["setups"][label]["checkpoint_sha256"] = {s: _sha256(p) for s, p in paths.items()}
        print(label, "M", m, "M-fall", mf, flush=True)
    labels = list(out["setups"])
    out["differ"] = {}
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            A, B = out["setups"][a], out["setups"][b]
            out["differ"][f"{a} vs {b}"] = {
                "M": C.differ(C.margin_values(A["M_per_seed"]), C.margin_values(B["M_per_seed"])),
                "M_fall": C.differ(C.margin_values(A["M_fall_per_seed"]), C.margin_values(B["M_fall_per_seed"]))}
    out["cpu_s"] = time.perf_counter() - t_all
    C.dump(out, args.out)
    print("differ:", out["differ"])


def global_test(args):
    t_all = time.perf_counter()
    out = {"test": "global model", "episodes": args.episodes, "arms": {}}
    for arm in ("N1", "NG", "N2"):
        paths = {s: os.path.join(args.runs, f"{arm}-{s}", "last.pt") for s in C.SEEDS} if args.runs else None
        if paths and not all(os.path.exists(p) for p in paths.values()):
            print(f"{arm}: checkpoints missing, skipped", flush=True)
            continue
        if paths:
            setups = {s: C.SetUp(arm, arm, "snm", *C.load_policy(arm, p)) for s, p in paths.items()}
        else:
            u = C.untrained(arm, arm, "snm")
            setups = {s: u for s in C.SEEDS}
        t0 = time.perf_counter()
        res = C.fall_share(setups, episodes=args.episodes)
        out["arms"][arm] = {"per_seed": res, "cpu_s": time.perf_counter() - t0, "trained": bool(paths)}
        if paths:
            out["arms"][arm]["checkpoint_sha256"] = {s: _sha256(p) for s, p in paths.items()}
        print(arm, {s: r["fall_share"] for s, r in res.items()}, flush=True)
    if "N1" in out["arms"] and "NG" in out["arms"]:
        a = [r["fall_share"] for r in out["arms"]["N1"]["per_seed"].values()]
        b = [r["fall_share"] for r in out["arms"]["NG"]["per_seed"].values()]
        out["N1_vs_NG_differ"] = C.differ(a, b)
    out["cpu_s"] = time.perf_counter() - t_all
    C.dump(out, args.out)
    print("N1 vs NG differ:", out.get("N1_vs_NG_differ"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", default=None, help="directory of erg's run directories <arm>-<seed>/last.pt")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--global-test", action="store_true",
                    help="only the test of the global model: N1 against NG (and N2), the fall share per seed")
    ap.add_argument("--episodes", type=int, default=100)
    ap.add_argument("--margins", action="store_true",
                    help="only the per-seed delay margins (M and M-fall) of every set-up, and the rule for each pair (#78)")
    args = ap.parse_args()
    torch.set_num_threads(1)
    results, t_all = [], time.perf_counter()
    if args.global_test:
        return global_test(args)
    if args.margins:
        return margins(args)
    for label, arm, mode in SETUPS:
        t0 = time.perf_counter()
        if args.runs:
            paths = {s: os.path.join(args.runs, f"{arm}-{s}", "last.pt") for s in C.SEEDS}
            if not all(os.path.exists(p) for p in paths.values()):
                print(f"{label}: checkpoints missing, skipped", flush=True)
                continue
            setups = {}
            for s, p in paths.items():
                model, cfg = C.load_policy(arm, p)
                setups[s] = C.SetUp(label, arm, mode, model, cfg)
        else:
            if arm == "C0L":  # C0-L exists only as trained checkpoints
                continue
            u = C.untrained(label, arm, mode)
            setups = {s: u for s in C.SEEDS}
        r = C.evaluate(setups, quick=args.quick)
        r["cpu_s"] = time.perf_counter() - t0
        r["trained"] = bool(args.runs)
        if args.runs:
            r["checkpoint_sha256"] = {s: _sha256(p) for s, p in paths.items()}
        results.append(r)
        print(f"{label}: M={r['M']} M_fall={r['M_fall']} cpu {r['cpu_s']:.0f} s", flush=True)
    by = {r["label"]: r for r in results}
    pairs = [("R (SNM)", "C0 over links"), ("R (SNM)", "C0 ideal")]
    hyp = {f"{a} vs {b}": C.hypotheses(by[a], by[b]) for a, b in pairs if a in by and b in by}
    C.dump({"setups": results, "hypotheses": hyp, "cpu_s": time.perf_counter() - t_all}, args.out)
    print("hypotheses:", hyp)


if __name__ == "__main__":
    main()
