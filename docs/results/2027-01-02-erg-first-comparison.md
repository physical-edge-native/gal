# First comparison on erg walking: the Structure-Native Model R against the whole-body policy C0

> **Superseded in part (2027-01-02):** the central policy has since been trained over the same links (C0-L). Its
> result, in `docs/results/2027-01-02-c0l-against-r.md` (PR #77), replaces this record's reading of the links. Do
> not quote the contrast between "C0 over links" and R below without it.

**No claim is made for either form before the central policy has been trained over the same links (C0-L).** Until
then, R's advantages under delay, loss and a stopped central device are measured against a central policy that
never saw a delay in training.

Date: 2027-01-02. Issue: [#70](https://github.com/physical-edge-native/gal/issues/70). Written by an AI assistant
(Claude Code). **Status: measured in simulation; not checked by the maintainer.**

**Everything here is simulated:** MuJoCo 4.0.1, erg's robot model (revision 3, 1.328 kg) with assumed servo values, and
gal's link model. Nothing was measured on a real robot. No architecture is claimed to be better in general.
Losses and gains are reported with the same weight.

## What was run

- **Policies:** erg's trained checkpoints from its ablation study (erg #226). Five training seeds per arm:
  - C0 and R at erg `e74cc47`, NG at `e74cc47`, N2 at `76d2fba`;
  - 20 M environment steps each;
  - no new training.
  - The checkpoints are GitHub Actions artifacts of erg. Each zip's SHA-256 was checked against the artifact's
    digest; each `last.pt`'s SHA-256 is in the result file.
- **Set-ups (gal's names):**

  | Set-up | What it is | Parameters |
  |---|---|---|
  | **C0 ideal** | erg's whole-body policy as erg trained it: every sensor read without delay, no links | 57,804 |
  | **C0 over links** | the same policy, with the sensors and commands sent over gal's links, one step each way | 57,804 |
  | **R** | the Structure-Native Model: per-leg networks of 64, two exchanges per step, one global model | 7,564 per leg network, 1,072 for the global model |
  | NG | the same at 32 × 32, with a global model (reported arm) | — |
  | N2 | 32 × 32, two exchanges, **no** global model: `distributed`, not a Structure-Native Model (reported arm) | — |

- **Runner:** gal `7f2c383` (PR #69), unchanged, with the thresholds of
  `docs/design/2027-01-02-erg-comparison-thresholds.md` (#67, on its pull request's branch until merged)
  exactly as decided.
  - Run by erg's agent in one GitHub Actions job (erg run `53277854695`) with erg at `17546b4`, because this session
    cannot reach erg's artifacts.
  - Machine: AMD EPYC 7763 (4 CPUs), Ubuntu 26.04.1, Python 3.14.4, torch 2.15.0+cpu, mujoco 4.0.1, numpy 2.5.5.
  - 266 s of CPU.
- **Result file:** [`data/2027-01-02-erg-compare-trained.json`](data/2027-01-02-erg-compare-trained.json),
  SHA-256 `9479095db57e83f7a008768b3cd52867fe4b6319e71a2f134aeb8e7929f65659`. It was copied from erg's branch
  `gal-compare/2027-01-02` (commit `79170ce`), and the hash was checked here.
- **Evaluation seeds:** training seed *k*'s policy is evaluated with evaluation seed *k*.
  - "*n* of 5" counts training seeds.
  - "Differ" means per-seed ranges that do not overlap; otherwise "no difference shown".

**Two conditions of the runner to keep in mind, both fixed before the results:**
- Its L1 is erg's "10 s mean forward speed within 20 %" at **one command, 0.15 m/s forward**. It is not erg's strict
  walking target over eight commands, which turning and sideways commands included, and which no arm meets (erg's
  results record).
- C0 was trained with no links. Over links, even the fault-free case gives it two steps of delay that it never saw.
  The proposal (#57) names C0-L, a central policy trained over the same links, as the fair counterpart. C0-L has not
  been trained (no new training). **So "C0 over links" is a central policy meeting a network it was not trained
  for, and a loss there is partly a training condition, not only the architecture.**

## Results

Medians, with ranges over the 5 seeds.

| Measure | C0 ideal | C0 over links | **R (SNM)** | NG | N2 (no global) |
|---|---|---|---|---|---|
| **W1** forward tracking, commands redrawn every 2 s for 30 s (m/s) | 0.012 (0.011–0.017) | 0.077 (0.074–0.131) | **0.020 (0.012–0.042)** | 0.021 (0.016–0.029) | 0.037 (0.020–0.041) |
| Falls during W1 | 0 of 5 | 0 of 5 | **0 of 5** | 1 of 5 | **5 of 5** |
| **L1 and L3** at 0.15 m/s, no faults | 5 of 5 | 2 of 5 (L3 5 of 5) | **5 of 5** | 5 of 5 | 5 of 5 |
| **M**, delay margin (steps; L1 and L3, 4 of 5) | not applicable (no links) | **not defined** (fails at delay 0) | **3** | 3 | 4 |
| M-fall (L3 only) | not applicable | 3 | 5 | 3 | 4 |
| L1 and L3 with 10 % loss | not applicable | 1 of 5 | **5 of 5** | 5 of 5 | 5 of 5 |
| L1 and L3 with 30 % loss | not applicable | 0 of 5 (L3 5 of 5) | **5 of 5** | 4 of 5 | 5 of 5 |
| Centre stopped 2 s (Central) / global model stopped 2 s (SNM): fell | — | **4 of 5** | **1 of 5** | 1 of 5 | — |
| Leg board 2 stopped 1 s: fell | 0 of 5 | 0 of 5 | **0 of 5** | 1 of 5 | 1 of 5 |
| U, neighbour update after the stop / after the return (steps) | — | — | 6 / 1 | 6 / 1 | 6 / 1 |
| **K**, worst device's share of joints (counted) | 1.0 (the centre) | 1.0 (the centre) | **0.25** | 0.25 | 0.25 |
| **C**, multiply-adds per step on the largest device (counted) | 57,344 | 57,344 | **12,736** | 2,688 | 3,936 |
| Parameters on the largest device / stored on all devices | 57,804 / 57,804 | 57,804 / 57,804 | **7,564 / 31,328** | — / 12,128 | — / 10,016 |

Notes on the table:
- W1 for an episode that fell is averaged over its steps before the fall.
- C0 ideal has no links, so loss, delay and device stops other than a leg board's do not act on it.
- "Leg board stopped" makes the board's joints limp in every set-up.

**Hypotheses, R against C0, by the thresholds as decided:**

| | Against C0 over links | Against C0 ideal |
|---|---|---|
| H1: R's mean W1 error ≤ Central's + 0.023 m/s | passed (R lower: 0.025 against 0.097) | passed (means: 0.025 against 0.013 + 0.023) |
| H2: ≤ 8,192 parameters per leg board (dyne's full variant) | passed (7,564); it would **fail** with dyne's small variant (2,048) | same |
| H3: K ≤ 0.25 | passed (0.25) | same |
| H4: no fall with the global model stopped 2 s, on 4 of 5 | passed, **at the margin**: 4 of 5 (seed 0 fell) | same |
| H5: M ≥ 2 steps | passed: M = 3 | same |

**"Differ" (ranges not overlapping):**
- W1 tracking:
  - R against C0 ideal: **no difference shown** (0.012–0.042 against 0.011–0.017).
  - R against C0 over links: R lower, but see the training condition above.
- The expected "M not defined" was for erg's strict eight-command target. At the runner's single 0.15 m/s command,
  M is defined for R (3 steps). For C0 over links it is not defined: it already fails at delay 0.

## What a robot builder learns from this (simulated)

1. **When a leg's board stops for 1 s:** no set-up fell with erg's position servos going limp on one leg (R 0 of 5,
   C0 0 of 5). R's legs re-routed their missing neighbour's messages in 6 control steps and back in 1. On this
   robot, a short loss of one leg's board is survived by both the central and the split controller.
2. **When the central device or the global model stops for 2 s:** the whole-body policy's boards receive no commands,
   damp after 0.1 s, and the robot lies down (4 of 5 fell). R's legs keep walking on their own networks (1 of 5
   fell).
   - In this simulation, the single device on which every command depends is the weak point of the central design.
   - Part of the effect is the board rule (damp after 0.1 s without commands), which is the same for both and taken
     from erg's firmware design.
3. **When messages are late or lost:** R kept erg's L1 and L3 up to 3 steps (60 ms) of extra delay and under 30 %
   loss. The central policy, trained without any delay, missed L1 already with the links' own two steps, and under
   loss.
   - **Not yet shown:** whether a central policy trained over the same links (C0-L) keeps up. That is the fair test
     of the central architecture under delay, and it needs new training.
4. **What the split costs:**
   - Without any links, the central policy tracks commands a little better (median 0.012 against 0.020 m/s), but the
     rule shows no difference.
   - R stores more parameters over all its devices than it has distinct ones (31,328 against 8,636). Every leg board
     carries a copy of the shared network.
   - R fits dyne's full inference limit (8,192 parameters per board) but not its small variant (2,048).
5. **What the global model adds** (NG, with it, against N2, without it, both 32 × 32): under commands that change
   every 2 s, N2 fell on all 5 seeds and NG on 1. Per seed the ranges still overlap, so by the rule this is "no
   difference shown". It is the largest contrast in this table and worth a test of its own.

## Limits

- **Simulation only**, with assumed servo values. Real radio delays, servo behaviour and the damping rule on hardware
  are not measured.
- **One forward command for L1.** Turning and sideways commands are not in L1 here. By erg's strict eight-command
  target, no arm walks at 20 M steps (erg's results record).
- **C0-L is missing**, so "C0 over links" is not yet a fair central architecture under delay.
- **H4 passed at its margin** (4 of 5). One more fall would fail it.
- **Repeatability.** The numbers are from one machine, a GitHub runner. erg reports its runs as repeatable on one
  machine but not bit-identical across machines.
- R and C0 differ in size. R's networks together hold fewer parameters than C0 (31,328 against 57,804). The pair of
  equal total size (V4) needs new training and was not run.
