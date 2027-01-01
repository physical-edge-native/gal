# First learned comparison: the spring-mass chain

Date: 2027-01-01. Issue: [#54](https://github.com/physical-edge-native/gal/issues/54). Written by an AI assistant
(Claude Code). **Status: conditions written before training; thresholds proposed, waiting for the coordinator's
decision.** Nothing has been trained.

This is the subject's record that the measures record
([`2027-01-01-control-comparison-measures.md`](2027-01-01-control-comparison-measures.md), #50) asks for. It fixes
the task, the set-ups, their sizes, the training and its limits, the faults and the thresholds, **before any
training**. The subject is the chain of masses in `gal/chain.py` (#52). It is small and runs on a CPU in CI. It is not
erg: erg comes later, once erg's own check-list is done.

**No claim that either architecture is better.**

## 1. Task

- **Body:** a chain of *n* = 5 masses of 1 kg in a line, neighbours joined by springs of stiffness 20 N/m, with damping
  0.5 N·s/m. The step is 0.01 s (100 Hz), and the force on each mass is limited to ±10 N.
- **Goal:** hold every mass at its target. Positions are errors from the targets.
- **Episode:** 300 steps (3 s). The start positions are drawn from ±0.5 m by the episode's seed, with zero velocity.
- **Test set:** 20 episodes with seeds 1000–1019, the same for every set-up. Training episodes use other seeds.
- **Q:** the mean, over the test episodes and over all steps, of the mean squared position error (m²). Lower is
  better.

## 2. Quality bound (validity condition V4b)

The bound is taken from the task, not from either set-up:

- Q0 is the Q of the same test episodes with **zero force**. It is computed from the task alone: Q0 = 0.03695 m².
- **Bound:** Q ≤ 0.1 × Q0 = 0.0037 m², a tenth of the error left when nothing is controlled.

## 3. Set-ups and sizes

Both set-ups use the same sensors. Each part board reads its own mass's position error and velocity and drives its
own force. Messages between devices cross the same link model (section 2.3 of the measures record).

| Set-up | Models | Inputs → outputs | Parameters |
|---|---|---|---|
| **Central** (h = 32) | one network on the centre device | 10 (all errors and velocities) → 32 → 5 forces | 16h + 5 = **517** |
| **SNM** (h = 14) | one small network per part board, not shared | 5 (own error and velocity, the left and right neighbours' errors, the global correction) → 14 → 1 force | 7h + 1 = 99 each, 495 in all |
|  | one global model on its own device, linear | 5 summaries (the parts' errors) → 5 corrections | 30 |
|  |  |  | total **525** |
| **SNM−g** (reference) | as SNM, with the correction input held at 0 and no global model | | 495 |

- Hidden layers use ReLU. A missing neighbour (at an end of the chain, or believed stopped) gives 0 in its input.
- **Equal total size (V4):** Central with h = 32 is paired with SNM with h = 14. The rule is the SNM width whose total
  is closest to Central's: 525 against 517, a difference of 1.5 %.
- A second pair, Central h = 16 (261) against SNM h = 7 (280), shows the effect of size. It is run only if time allows,
  and is reported either way.

## 4. Training

- **Method:** the same derivative-free search for every set-up, basic random search on the parameters (the method
  family of Augmented Random Search, as used by Jain et al., research note 4.5).
  - Each iteration tries 8 random directions, both signs, with perturbation σ and step size α.
  - The objective is the negative mean error over one training episode of 300 steps.
  - All models of a set-up are one parameter vector, so the small models, the global model and the central network
    are all trained against the task's own objective.
  - No gradients, no new dependency, deterministic from the seed.
- **Links during training:** the same link model as in the fault-free test (no loss, no extra delay). Both set-ups
  train under the one-step exchange of `gal/links.py`.
- **Limits, the same for every set-up (V3):**
  - Data: 1,500,000 environment steps. That is 5,000 training episodes of 300 steps, about 312 iterations of 16
    episodes.
  - Hyperparameter trials: three pairs (σ, α) ∈ {(0.02, 0.01), (0.05, 0.02), (0.1, 0.05)}. The best is chosen by Q on
    10 validation seeds (2000–2009), never on the test set.
  - Seeds: 5 training seeds (0–4) for each set-up, at the chosen pair.
- **Reading points (T):**
  - **Equal data:** the end of training, 1,500,000 steps.
  - **Equal computation:** the point at which a set-up has used the multiply-adds that Central uses in 1,500,000
    steps. Central needs 480 multiply-adds per step; SNM needs 5 × 84 for the small models plus 25 for the global
    model, 445 in all. So the two points are close; both are reported.
- **CPU only**, and the time is recorded for reference. The CI runs only a short smoke version (a few iterations, one
  seed), to keep CI jobs few.

## 5. Faults (R, R-g, M, U)

| Fault | Setting |
|---|---|
| Message loss | 0 %, 10 %, 30 % |
| Extra delay | 0, 1, 2 steps, with jitter 0 and 1 |
| One part board stopped | board p2 stopped for steps 100–199 of each test episode |
| Global model stopped (R-g) / centre stopped (its counterpart) | for steps 100–299, 2 s |
| Delay margin (M) | extra delay raised one step at a time from 0 to 10 steps |

The faults are applied at test time only. Training is fault-free for every set-up.

## 6. Proposed thresholds (for the coordinator to decide)

Each is taken from the task or the hardware, not from any set-up's results.

| Hypothesis (measures record, 3.2) | Proposed threshold | Reason |
|---|---|---|
| H1: at equal data, SNM's Q is within *q* of Central's | *q* = 0.02 × Q0 = 0.00074 m² | A fifth of the quality bound's margin (0.1 × Q0). A smaller gap cannot decide whether either meets the bound |
| H2: SNM's largest edge device needs at most *c* multiply-adds per step | *c* = 10,000 | A tenth of the 10 ms control period on an ESP32-S3, at a rate well below the one reported by El Filali et al. (a network of 150/150/130 units ran in 1.06 ms on an ESP32-S3; small-devices note). The small model needs 84 |
| H3: SNM's K is at most *k* | *k* = 1/*n* = 0.2 | Condition 3 of the definition: a stopped board should stop only its own part |
| H4: under R-g, SNM keeps Q within the bound | the bound of section 2, over the 2 s stop | 2 s is close to the period of the chain's slowest spring mode (2.27 s), so the stop lasts long enough for the chain to move |
| H5: SNM's delay margin M is at least *m* steps | *m* = 2 | The top of the delay range in the shared definitions' measure R (0–2 steps) |
| H6: SNM needs at most *t* times Central's data | **dropped** | Neither the task nor the hardware gives a ratio. T is reported as a result without a threshold |

The rule for "differ" is the shared one: 5 seeds, and per-seed ranges that do not overlap.

## 7. What is reported

For every set-up:

- Q, against the bound;
- C in three columns;
- L, R, R-g or its counterpart, M, K, K-g and U, as the measures record says;
- T, the learning curves at both reading points.

Each number is marked as measured or counted. Results in which SNM does worse are reported with the same weight.
