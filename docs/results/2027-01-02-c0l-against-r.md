# Result: the central policy trained over the links (C0-L) against the Structure-Native Model R, on erg walking

Date: 2027-01-02. Issue: [#76](https://github.com/physical-edge-native/gal/issues/76). Written by an AI assistant
(Claude Code). **Status: measured in simulation; not checked by the maintainer.**

**Trained over the same links, the central policy follows commands as well as R, with no difference shown. It
keeps erg's speed test at the links' own delay, but not with one step more (delay margin M 0 against R's 3). It is
the only set-up whose every command stops when its one device stops (5 of 5 fell). With one leg's board stopped,
it fell on 2 of 5 seeds; R fell on none.**

**Everything is simulated:** MuJoCo 4.0.1, erg's model (revision 3, 1.328 kg) with assumed servo values, and gal's
link model. Nothing was measured on a real robot. No architecture is claimed to be better in general.

## Conditions, fixed before the run

The conditions are those of `docs/design/2027-01-02-c0l-and-global-model-test.md` (#72, PR #73), written before the
run.

- **C0-L** is erg's arm `C0L`:
  - C0's whole-body policy (256-128-64), trained with the timing of gal's "over links". The leg boards' values
    arrive one control step old, the commands reach the boards one step late, and there is no loss.
  - Everything else is as C0: erg.walk's PPO, 20,004,864 steps, seeds 0–4, no tuning.
  - erg trained it in its Actions run `53292101357`, at erg `788427c`.
  - Before training, erg's agreement test showed that erg's training environment gives the same observations as
    gal's runner.
- **Evaluation:**
  - gal's runner at `2daee52`, unchanged, on all six set-ups, with the thresholds of #67. Run by erg's agent in erg's
    Actions run `53302062761`, with erg at `d2a5561`.
  - Machine: AMD EPYC 7763 (4 CPUs), Ubuntu 26.04.1, Python 3.14.4, torch 2.15.0+cpu, mujoco 4.0.1. 315 s of CPU.
  - All 25 zips matched their artifact digests.
  - When loading C0-L, the runner removes erg's own link emulation (`env_config["central_links"]`), so the delay is
    applied once.
- **Result file:** [`data/2027-01-02-erg-compare-trained-c0l.json`](data/2027-01-02-erg-compare-trained-c0l.json),
  SHA-256 `659057db7632d262b758627ad505222af722ba100e068f9a6b1b2ed9e42c05b6`. It was copied from erg's branch
  `gal-compare/2027-01-02` (commit `ab15ddc`), and its hash was checked here.
- **Repeatability:** the five set-ups also in the first comparison (C0 ideal, C0 over links, R, NG, N2) gave
  **identical** results to the first comparison's file. That run was on the same processor type. Its erg commit was earlier and
  lacks C0-L's option, which is off for these set-ups.

## Results (measured in simulation)

Medians, with ranges over the 5 training seeds. Each training seed's policy is evaluated with the same-numbered
evaluation seed.

| Measure | C0 ideal (no links) | C0 over links (not trained for them) | **C0-L over links** | **R (SNM)** |
|---|---|---|---|---|
| W1 forward tracking (m/s) | 0.012 (0.011–0.017) | 0.077 (0.074–0.131) | **0.015 (0.014–0.019)** | **0.020 (0.012–0.042)** |
| L1 and L3 at 0.15 m/s, no faults | 5 of 5 | 2 of 5 | **5 of 5** | **5 of 5** |
| **M**, delay margin (extra steps; L1 and L3 on 4 of 5) | not applicable | not defined | **0** | **3** |
| M-fall (L3 only) | not applicable | 3 | **10** (no fall up to 10 steps) | **5** |
| L1 and L3 with 10 % loss | not applicable | 1 of 5 | 5 of 5 | 5 of 5 |
| L1 and L3 with 30 % loss | not applicable | 0 of 5 | **4 of 5** (seed 4 fell) | **5 of 5** |
| Centre (Central) or global model (SNM) stopped 2 s: fell | — | 4 of 5 | **5 of 5** | **1 of 5** |
| Leg board 2 stopped 1 s: fell | 0 of 5 | 0 of 5 | **2 of 5** | **0 of 5** |
| K, worst device's share of joints | 1.0 | 1.0 | 1.0 | 0.25 |
| C, multiply-adds per step on the largest device | 57,344 | 57,344 | 57,344 | 12,736 |
| Parameters stored on all devices | 57,804 | 57,804 | 57,804 | 31,328 |

**Hypotheses, R against C0-L**, by the thresholds of #67 (computed from the file; the runner's own summary compares R
only with C0):

| | |
|---|---|
| H1: R's mean W1 error ≤ C0-L's + 0.023 m/s | passed (0.025 against 0.016 + 0.023) |
| H2: ≤ 8,192 parameters per leg board (dyne's full variant) | passed (7,564); would fail with dyne's small variant (2,048) |
| H3: K ≤ 0.25 | passed (0.25; C0-L: 1.0) |
| H4: no fall with the global model stopped 2 s, on 4 of 5 | passed at its margin (4 of 5 without a fall); C0-L with its centre stopped: 0 of 5 without a fall |
| H5: M ≥ 2 steps | passed for R (3); C0-L's M is 0 |

## Against the outcomes written before the run

The record (#72) listed four outcomes for C0-L against R. What occurred:

- **Tracking:** C0-L does **not** track better than R. The ranges overlap (0.014–0.019 against 0.012–0.042), so no
  difference is shown.
- **The links' own delay:** C0-L keeps L1 and L3 there, on 5 of 5. So most of the first comparison's central
  failure under the links came from training without them, not from the architecture.
- **Extra delay:** **C0-L's delay margin is lower: 0 against R's 3 steps**, by the 4-of-5 test.
  - The runner records the margin as one number per set-up, not per seed. So the shared rule ("differ" = per-seed
    ranges not overlapping) cannot be applied to M from this file. Applying it needs a run that keeps the per-seed
    result at each delay.
  - The record's second outcome, "splitting keeps an advantage under delay that training does not remove", is
    therefore **supported by the 4-of-5 test but not decided by the shared rule**.
- **Loss:** C0-L passes at 10 % loss (5 of 5) and at 30 % (4 of 5, which meets the 4-of-5 test). There is no
  difference from R in the counts.
- **A stopped central device:** as the record expected, C0-L cannot change this. 5 of 5 fell.

## What a robot builder learns (simulated)

1. **Train the central controller over the network it will run on.** Trained so, it tracked commands as well as the
   Structure-Native Model and kept the speed test at the links' own delay. Trained without the links, it failed
   there.
2. **Extra delay is handled differently:**
   - Past the delay it was trained with, the central controller **slows down but stays up**: it keeps no speed
     margin (M = 0), but does not fall up to 10 extra steps.
   - The Structure-Native Model keeps its speed up to 3 extra steps (60 ms), and **falls** beyond 5.
   - A builder chooses between keeping the commanded speed longer (split) and never falling but slowing (central),
     on this robot.
3. **A single central device stops every command.** When it stopped for 2 s, the boards damped and the robot lay
   down on all 5 seeds. When R's global model stopped, R walked on 4 of 5.
4. **A limp leg:** with one leg's board stopped for 1 s, the central controller fell on 2 of 5 seeds and R on none.
   By the rule on binary outcomes this is "no difference shown"; it is reported as counted.
5. **The cost of splitting:** about 4.5 times fewer multiply-adds on the largest device (12,736 against 57,344), at
   the price of five devices and four copies of the leg network (31,328 parameters stored).

## Limits

- **Simulation only.** Assumed servo values. Damping is taken from erg's firmware design, not measured on the boards.
- **L1 is one forward command (0.15 m/s).** By erg's strict eight-command target, no arm walks at 20 M steps (erg's
  results record).
- **M is one number per set-up.** The shared rule cannot yet decide M; a run that records the per-seed margins
  would.
- **One robot and one training budget.** The equal-size pair (V4) has not been trained: C0-L has 57,804 parameters
  on one device, and R 31,328 over five.
- **erg's own training metric:** by erg's evaluation, C0-L reached erg's training bound on 0 of 5 seeds (C0: 3 of 5),
  but did not fall in erg's noise-free evaluation. That is erg's measure, reported here as erg's agent sent it. gal
  did not recompute it.
