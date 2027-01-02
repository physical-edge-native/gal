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
          ("R (SNM)", "R", "snm"), ("NG (SNM, 32 x 32)", "NG", "snm"), ("N2 (distributed)", "N2", "snm")]


def _sha256(path):
    import hashlib

    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", default=None, help="directory of erg's run directories <arm>-<seed>/last.pt")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    torch.set_num_threads(1)
    results, t_all = [], time.perf_counter()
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
