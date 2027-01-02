# The fault layer for erg's walking policies: how it runs, what it counts, and its time per step

Date: 2027-01-01. Issue: [#58](https://github.com/physical-edge-native/gal/issues/58). Written by an AI assistant
(Claude Code). It is the first step of the robot comparison (proposal #56). Nothing is trained here.

## What it is

`gal/erg_walk.py` runs a policy of erg's walking study the way it would run on erg's devices. Every value that
crosses between devices goes through gal's link model (`gal/links.py`), with its loss, delay, jitter and stopped
devices.

- **erg's code is pinned** at commit `e5a405c` of erg's branch `226-ablations`, the ablation study. It is not yet on
  erg's main.
- **Dependencies:** numpy 2.5.5, mujoco 4.0.1 and torch 2.15.0+cpu, the versions of erg's `uv.lock`.
- **Python:** erg asks for Python 3.14. The code ran here on Python 3.13.18.

| Set-up | erg's model | What crosses between devices |
|---|---|---|
| Central | `ActorCritic` (arm C0, 256-128-64) | each leg board's joint angles, speeds, loads and foot contact go to the centre (one step); the centre's three joint targets go to each board (one step). The torso's inertial unit, the command and the centre's previous output are on the centre. **Ideal mode:** the policy as erg trained it, with no links |
| Structure-Native | `PerLegNet` (arms R, N2, NG) | round 1's messages, computed from a leg's values of the step before (one step); the later rounds' messages, within the step; the summaries to the global model, within the step; the corrections back (one step). With no faults this is erg's training computation |

**Rules of the leg boards, the same in both set-ups** (proposal #56, section 9):

- A stopped board goes limp: the force range of its actuators is set to zero, and restored afterwards.
- A board that has received nothing it needs for more than 5 control steps (erg's neighbour timeout, 0.1 s) goes to
  damping. In damping, every period the goal of each joint is its present position. The torque cap of erg's safety
  states is not applied, because erg found that the cap made no difference in MuJoCo.
- Until then, a Central board holds its last command, and a Structure-Native board uses the last values it received.
- A board that comes back after a stop starts again as at power-up.

**Push:** a horizontal force on the torso for a stated number of steps.

**Condition 3**, re-working the neighbours when a board stops, is added by gal with `Faults(rebuild=True)`. erg's
network has fixed slots, so the rule works around them:
- Every leg broadcasts its messages to all legs, as a radio link allows.
- A leg whose slot sender has been silent for more than 5 steps feeds that slot from the diagonal leg instead, until
  the sender is heard again. On erg's ring of four, the diagonal leg is the next leg beyond the silent one.
- The slot receives a message the network was not trained on. That is the honest cost of re-routing a network with
  fixed slots.
- U is measured from the episode's record (`neighbour_update_steps`).
- Without faults, re-routing changes nothing (tested).

## What the tests check

The tests are in `tests/test_erg_walk.py`. They are skipped in CI, which uses the standard library only, and are run
locally with `ERG_PATH` set. All 9 pass here.

- **No faults reproduces erg's network.**
  - The per-device computation equals erg's batched `PerLegNet.mean` on the same observations, to within 1e-6. The
    largest difference seen was 4.5e-8.
  - The result is not bit-identical, because a single vector and a batch of one go through different float32 matrix
    kernels.
- **Determinism.** The same seed gives an identical episode, under loss, delay, jitter and a stopped board.
- **Central pays for its links,** and its boards damp when the centre stops.
- **With the global model stopped,** the Structure-Native boards still hear their neighbours and do not damp.
- **Limp and restore.** A stopped board goes limp, and the model is restored afterwards.
- **The push** acts only in its window.
- **Counts by two methods.**
  - Multiply-adds from the layer shapes equal those counted by hooks on every `Linear` call during one control step.
  - For C0 the count is 57,344 per step. For R it is 12,736 per leg board and 1,024 for the global model.
- **Sizes.**
  - C0 has 57,804 parameters, as in erg's record.
  - R has 7,564 parameters per leg board and 1,072 for the global model: 31,328 stored on all devices, 8,636
    distinct.
- **Condition 3.** With a board stopped at step 20, every live leg's slots are right again after 6 steps (the
  timeout plus one). After the board returns at step 60, they are right again after 1 step.
- **Reach (K).** The centre has K = 1. The worst leg board has K = 0.25 (3 of 12 joints). The global model has K-g =
  0, because its correction is held.

## Time per control step

Untrained policies with erg's initialisation, seed 0. Three episodes of up to 20 s (1,000 control steps) each. One
thread on this cloud session's CPU, reported by Python as `x86_64`. Produced by `scripts/time_erg_walk.py`.

The untrained policies did not fall in 20 s: their outputs start near zero, so the robot stands.

| Set-up | Fault | Steps | Fell | ms per step |
|---|---|---|---|---|
| C0 ideal (as erg trained it) | no faults | 3000 | 0 of 3 | 0.496 |
| C0 ideal | loss 30 %, delay 2, jitter 1 | 3000 | 0 of 3 | 0.400 |
| C0 ideal | leg board 2 stopped 1 s | 3000 | 0 of 3 | 0.442 |
| C0 ideal | push 10 N for 0.1 s | 3000 | 0 of 3 | 0.497 |
| C0 over links | no faults | 3000 | 0 of 3 | 0.627 |
| C0 over links | loss 30 %, delay 2, jitter 1 | 3000 | 0 of 3 | 0.649 |
| C0 over links | leg board 2 stopped 1 s | 3000 | 0 of 3 | 0.831 |
| C0 over links | push 10 N for 0.1 s | 3000 | 0 of 3 | 0.674 |
| R | no faults | 3000 | 0 of 3 | 0.992 |
| R | loss 30 %, delay 2, jitter 1 | 3000 | 0 of 3 | 0.895 |
| R | leg board 2 stopped 1 s | 3000 | 0 of 3 | 0.890 |
| R | push 10 N for 0.1 s | 3000 | 0 of 3 | 0.894 |
| N2 | no faults | 3000 | 0 of 3 | 0.768 |
| N2 | loss 30 %, delay 2, jitter 1 | 3000 | 0 of 3 | 0.851 |
| N2 | leg board 2 stopped 1 s | 3000 | 0 of 3 | 0.826 |
| N2 | push 10 N for 0.1 s | 3000 | 0 of 3 | 0.767 |

In ideal mode C0 ignores the link faults: it has no links. The row only shows the time.

**What this means for the evaluation.**
- A 20 s episode takes about 0.4–1.0 s on one thread.
- The proposal's evaluation is 4 set-ups × 5 seeds × about 20 fault settings × 25 episodes of 20 s, about 10,000
  episodes. That is about 1–3 hours on one thread, in line with the proposal's estimate.
- The timings are for this machine only and are not used for conclusions.
