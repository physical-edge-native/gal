"""Measure W1-W9 (#60) on erg's hand-made trot (erg.gait.trot_targets), a baseline that needs no training (#63).

    ERG_PATH=<erg checkout at gal.erg_walk.ERG_COMMIT> python scripts/baseline_trot.py

The trot follows the forward command only: its sideways and turning inputs do not exist, so W1 uses forward commands
alone. Prints one JSON line per measure.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from gal import quad_measures as Q  # noqa: E402
from erg import gait  # noqa: E402


def trot(t, env):
    return gait.trot_targets(t, float(env.command[0]))


def main():
    t0 = time.perf_counter()
    seeds = range(5)
    out = {"w1": [Q.w1_tracking(trot, s) for s in seeds],
           "l1": {vx: [Q.l1_reached(trot, s, vx) for s in seeds] for vx in (0.1, 0.15, 0.23, -0.15)},
           "w2": Q.w2_falls(trot, range(25)),
           "w3": Q.w3_push(trot, 0),
           "w5": Q.w5_slope(trot, 0),
           "w678": {vx: [Q.w678(trot, s, vx) for s in seeds] for vx in (0.15, 0.23)},
           "w9": [Q.w9_still(trot, s) for s in seeds],
           "mass_kg": Q.mass(Q.make_env(0)), "hip_height_m": Q.H}
    out["cpu_s"] = time.perf_counter() - t0
    for k, v in out.items():
        print(json.dumps({k: v}, default=float))


if __name__ == "__main__":
    main()
