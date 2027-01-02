"""Run the erg walking comparison (#68) on every set-up and write one JSON file of results.

    ERG_PATH=<erg checkout> python scripts/compare_walk.py --out results/compare-untrained.json            # untrained
    ERG_PATH=<erg checkout> python scripts/compare_walk.py --out r.json --checkpoints C0=<path> R=<path> ...  # trained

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--checkpoints", nargs="*", default=[], help="ARM=path to erg's checkpoint")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    torch.set_num_threads(1)
    ckpt = dict(x.split("=", 1) for x in args.checkpoints)
    results, t_all = [], time.perf_counter()
    for label, arm, mode in SETUPS:
        t0 = time.perf_counter()
        if ckpt:
            if arm not in ckpt:
                continue
            model, cfg = C.load_policy(arm, ckpt[arm])
            setup = C.SetUp(label, arm, mode, model, cfg)
        else:
            setup = C.untrained(label, arm, mode)
        r = C.evaluate(setup, quick=args.quick)
        r["cpu_s"] = time.perf_counter() - t0
        r["trained"] = bool(ckpt)
        results.append(r)
        print(f"{label}: M={r['M']} M_fall={r['M_fall']} cpu {r['cpu_s']:.0f} s", flush=True)
    by = {r["label"]: r for r in results}
    pairs = [("R (SNM)", "C0 over links"), ("R (SNM)", "C0 ideal")]
    hyp = {f"{a} vs {b}": C.hypotheses(by[a], by[b]) for a, b in pairs if a in by and b in by}
    C.dump({"setups": results, "hypotheses": hyp, "cpu_s": time.perf_counter() - t_all}, args.out)
    print("hypotheses:", hyp)


if __name__ == "__main__":
    main()
