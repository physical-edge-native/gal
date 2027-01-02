# Result: the central policy trained over the links (C0-L) against the Structure-Native Model R, on erg walking

Date: 2027-01-02. Issue: [#76](https://github.com/physical-edge-native/gal/issues/76). Written by an AI assistant
(Claude Code). **Status: measured in simulation; not checked by the maintainer.**

**Trained over the same links, the central policy follows commands as well as R, with no difference shown. It
keeps erg's speed test at the links' own delay. Under extra delay, the per-seed margins vary widely for both (C0-L
0–10 steps, R 1–9), and no difference is shown. It is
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
- **Extra delay:** by the 4-of-5 test, C0-L's delay margin is 0 and R's is 3 steps. **Per seed** (section "Per-seed
  margins" below), C0-L's margins are 4, 0, 1, 10, 0 and R's are 1, 8, 3, 9, 6. The ranges overlap, so by the shared
  rule **no difference is shown**. The record's second outcome, "splitting keeps an advantage under delay that
  training does not remove", is **not supported** by the rule.
- **Loss:** C0-L passes at 10 % loss (5 of 5) and at 30 % (4 of 5, which meets the 4-of-5 test). There is no
  difference from R in the counts.
- **A stopped central device:** as the record expected, C0-L cannot change this. 5 of 5 fell.

## What a robot builder learns (simulated)

1. **Train the central controller over the network it will run on.** Trained so, it tracked commands as well as the
   Structure-Native Model and kept the speed test at the links' own delay. Trained without the links, it failed
   there.
2. **Extra delay: no difference shown.** How much extra delay a trained policy tolerates varies more between
   training runs than between the two forms. Per training seed, the central controller kept the speed test up to 0–10
   extra steps, and the Structure-Native Model up to 1–9. Neither form can be promised a margin from these five runs.
3. **A single central device stops every command.** When it stopped for 2 s, the boards damped and the robot lay
   down on all 5 seeds. When R's global model stopped, R walked on 4 of 5.
4. **A limp leg:** with one leg's board stopped for 1 s, the central controller fell on 2 of 5 seeds and R on none.
   By the rule on binary outcomes this is "no difference shown"; it is reported as counted.
5. **The cost of splitting:** about 4.5 times fewer multiply-adds on the largest device (12,736 against 57,344), at
   the price of five devices and four copies of the leg network (31,328 parameters stored).

## Per-seed margins (added 2027-01-02, #78)

**The run:**
- gal's runner at `62d4586` (PR #81) swept each training seed's extra delay from 0 to 10 steps until its first
  failure, on the same 25 checkpoints (all digests matched).
- Run by erg's agent in erg's Actions run `53303557830`, with erg at `7983349`, on an AMD EPYC 9V45 (4 CPUs),
  Ubuntu 26.04.1, Python 3.14.4, torch 2.15.0+cpu and mujoco 4.0.1. 102 s of CPU.
- **Result file:** [`data/2027-01-02-erg-margins.json`](data/2027-01-02-erg-margins.json), SHA-256
  `57fa2a20524d8ba7a000b47d573361cea02102a0bfab2dd96ede84fa02282a2a`, from erg's branch `gal-compare/2027-01-02`
  (commit `5db88a6`).

| Set-up | M per seed (0, 1, 2, 3, 4): L1 and L3 | M-fall per seed: L3 only |
|---|---|---|
| C0 over links (not trained for them) | 0, not defined, 0, not defined, not defined | 3, 10, 3, 10, 10 |
| **C0-L over links** | **4, 0, 1, 10, 0** | 10, 10, 10, 10, 2 |
| **R (SNM)** | **1, 8, 3, 9, 6** | 5, 10, 3, 9, 10 |
| NG | 6, 1, 3, 5, 7 | 10, 1, 3, 10, 10 |
| N2 | 3, 4, 4, 6, 10 | 3, 4, 4, 6, 10 |

"10" is the top of the tested range: that seed passed at every delay up to 10.

**By the shared rule:**
- Only C0 over links (never trained for the links) differs from the three split arms on M, because it fails already
  at delay 0 on three seeds.
- **C0-L and R do not differ, on M or on M-fall.** No other pair differs.
- The 4-of-5 numbers in the table above (0 and 3) agree with these per-seed margins. They are a different summary of
  the same runs, and they do not decide a difference.

## Limits

- **Simulation only.** Assumed servo values. Damping is taken from erg's firmware design, not measured on the boards.
- **L1 is one forward command (0.15 m/s).** By erg's strict eight-command target, no arm walks at 20 M steps (erg's
  results record).
- **Margins vary between training seeds.** The per-seed margins span most of the tested range for both forms, so five
  seeds cannot separate them. More seeds would be needed to tell them apart, if they differ at all.
- **One robot and one training budget.** The equal-size pair (V4) has not been trained: C0-L has 57,804 parameters
  on one device, and R 31,328 over five.
- **erg's own training metric:** by erg's evaluation, C0-L reached erg's training bound on 0 of 5 seeds (C0: 3 of 5),
  but did not fall in erg's noise-free evaluation. That is erg's measure, reported here as erg's agent sent it. gal
  did not recompute it.
