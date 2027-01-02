# Result: the test of the global model, N1 against NG, on erg walking

Date: 2027-01-02. Issue: [#74](https://github.com/physical-edge-native/gal/issues/74). Written by an AI assistant
(Claude Code). **Status: measured in simulation; not checked by the maintainer.**

**On erg's simulated quadruped, under forward commands redrawn every 2 s, the per-leg controller with a global model
(NG) fell in 0–29 % of episodes per training seed; the same controller without it (N1) fell in 51–72 %.** The
per-seed ranges do not overlap, so by the shared rule the two **differ**.

**Everything is simulated:** MuJoCo 4.0.1, erg's model (revision 3, 1.328 kg) and assumed servo values. Nothing was
measured on a real robot.

## Conditions, fixed before the run

The conditions are those of `docs/design/2027-01-02-c0l-and-global-model-test.md` (#72, PR #73), written before the run:

- **Pair.** N1 and NG are both erg's per-leg controllers: 32 × 32 networks with the messages computed inside the
  network, 1 exchange per control step. NG adds a global model that receives a summary from each leg and returns a
  correction. This is the only difference between them (erg's arms, `erg/walk/arms.py`). N2 (2 exchanges, no global
  model) is reported beside them.
- **Policies.** erg's trained checkpoints from its ablation study, 20 M environment steps, training seeds 0–4. There
  was no new training.
  - N1 and N2 come from erg's Actions run `53191654198`, NG from `53133308372`.
  - Each zip's SHA-256 was checked against its artifact's digest.
  - N1's seeds 0–2 also have unfinished artifacts from the cancelled run `53133308372`. erg's agent found them by a
    count check before anything was computed, and did not use them.
- **Test.** For each training seed, 100 episodes of 30 s. Forward commands are redrawn every 2 s in ±0.23 m/s, with
  evaluation seeds 0–99 and no faults. The measure is each seed's **fall share**, with the W1 tracking error beside
  it.
- **Rule.** The two arms "differ" when their five per-seed fall shares have ranges that do not overlap.
- **Run.**
  - gal's runner at `2daee52`, unchanged, command `scripts/compare_walk.py --global-test --episodes 100 --runs runs`.
  - It was run by erg's agent in one GitHub Actions job (erg run `53280098436`), with erg at `d37bfb1`.
  - Machine: Intel Xeon 6975P-C (4 CPUs), Ubuntu 26.04.1, Python 3.14.4, torch 2.15.0+cpu, mujoco 4.0.1,
    numpy 2.5.5. 1,124 s of CPU.
- **Result file.** [`data/2027-01-02-erg-global-test.json`](data/2027-01-02-erg-global-test.json), SHA-256
  `a69e66551a80398f683f8bf0dd096be98b01f6ef645236ff681dde050eedf6b9`. It was copied from erg's branch
  `gal-compare/2027-01-02` (commit `62f91ba`), and its hash was checked here.

## Results (measured in simulation)

| Arm | Global model | Exchanges per step | Fall share per training seed (0, 1, 2, 3, 4) | Range | W1 error per seed (m/s) |
|---|---|---|---|---|---|
| **N1** | no | 1 | 0.72, 0.51, 0.53, 0.60, 0.68 | **0.51–0.72** | 0.022, 0.024, 0.020, 0.031, 0.060 |
| **NG** | yes | 1 | 0.00, 0.29, 0.02, 0.00, 0.00 | **0.00–0.29** | 0.028, 0.024, 0.025, 0.030, 0.022 |
| N2 (reported) | no | 2 | 0.42, 0.64, 0.51, 0.95, 0.46 | 0.42–0.95 | 0.023, 0.025, 0.028, 0.027, 0.026 |

- **N1 against NG: they differ** (0.51–0.72 against 0.00–0.29). NG falls less.
- **Tracking:** the W1 error of the episodes' walking time is at the same level for the three arms (0.020–0.060 m/s).
  It is averaged over the steps before a fall, so an arm that falls often is measured on shorter walks.
- **N2,** with 2 exchanges and no global model, also falls often (0.42–0.95). Its range overlaps N1's.

## What it means, by the outcomes written before the run

The record listed three outcomes. The one that occurred is **"NG falls less than N1 (differ)"**. It was read then as:
on this robot, the global model makes the per-leg controller robust to changing commands, so keep it, and the
Structure-Native definition requires it in any case.

For a robot builder, in the terms of this simulation:
- A per-leg controller whose legs talk only to their neighbours fell in about half or more of the 30 s runs with
  changing commands.
- One small global model, holding summaries of all four legs and sending each a correction, brought that to nearly
  none on four of five training seeds, and to 29 % on the fifth.
- A second exchange between neighbours (N2) did not do the same.

## Limits

- **Simulation only**, with assumed servo values and no faults in this test.
- **One robot, one size (32 × 32), one task.** The result is for these training runs.
- **R (64 × 64, 2 exchanges, with a global model) was not in this test.** In the first comparison R did not fall
  during its single W1 episode per seed, but that is 1 episode, not 100.
- **Different machines.** This run used an Intel runner, and the first comparison an AMD one. erg reports runs as
  repeatable on one machine, not bit-identical across machines. The conclusion rests on non-overlapping ranges, not
  on exact values.
- No claim that a global model helps in general, or that the Structure-Native form is better than a central one.
  The central comparison waits for C0-L.
