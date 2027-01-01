"""Time gal's fault layer on erg's walking policies, untrained (#58). One thread, CPU.

    ERG_PATH=<erg checkout at gal.erg_walk.ERG_COMMIT> python scripts/time_erg_walk.py

Prints, for each set-up and fault, the control steps run (an untrained policy falls early), whether it fell, and the
wall time per control step. The times are for this machine only and are not used for conclusions.
"""

import os
import platform
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import torch  # noqa: E402

from gal import erg_walk as W  # noqa: E402
from gal.links import LinkModel  # noqa: E402

torch.set_num_threads(1)
CASES = [
    ("no faults", W.Faults()),
    ("loss 30 %, delay 2, jitter 1", W.Faults(link=LinkModel(loss=0.3, delay=2, jitter=1))),
    ("leg board 2 stopped 1 s", W.Faults(stops=(("leg2", 50, 100),))),
    ("push 10 N for 0.1 s", W.Faults(push=(50, 5, (10.0, 0.0)))),
]


def main():
    print(f"machine: {platform.processor() or platform.machine()}, python {platform.python_version()}, "
          f"torch {torch.__version__}, one thread")
    print("| set-up | fault | steps | fell | ms per step |")
    print("|---|---|---|---|---|")
    for arm in ("C0", "R", "N2"):
        model, cfg = W.make_policy(arm, seed=0)
        runs = [("C0 ideal (as erg trained it)", W.run_central, {"ideal": True}),
                ("C0 over links", W.run_central, {})] if arm == "C0" else [(arm, W.run_structure_native, {})]
        for label, run, kw in runs:
            for name, faults in CASES:
                total_steps = total_s = fell = 0
                for seed in range(3):
                    ep, _ = run(model, cfg, faults, seed=seed, steps=1000, **kw)
                    total_steps += ep.steps
                    total_s += ep.seconds
                    fell += ep.fell
                print(f"| {label} | {name} | {total_steps} | {fell} of 3 | {1e3 * total_s / total_steps:.3f} |")


if __name__ == "__main__":
    main()
