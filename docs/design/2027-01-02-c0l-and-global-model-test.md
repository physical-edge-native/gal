# Conditions first: the central policy trained over the links (C0-L), and the test of the global model

Date: 2027-01-02. Issue: [#72](https://github.com/physical-edge-native/gal/issues/72). Written by an AI assistant
(Claude Code). **Status: conditions written before any of these runs, for the coordinator.** Nothing here has been
trained or evaluated.

The first comparison (`docs/results/2027-01-02-erg-first-comparison.md`, PR #71) left two questions open. This
record fixes how both are answered, and what each outcome would mean, before any run.

Everything is in simulation, as in the first comparison.

## 1. C0-L: the central policy trained over the same links

**Why.** In the first comparison, the central policy had been trained with every sensor read without delay. Over the
links it met two steps of delay it had never seen, and it missed erg's speed test already at the links' own delay. R
had been trained with its messages one step late. Until the central policy has been trained over the same links, a
difference under delay or loss cannot be charged to the architecture.

**Training, by erg's agent in erg's trainer** (erg.walk, the same as C0 except the timing):

- **Timing:**
  - Observation: the central policy reads the leg boards' values one control step old. These are the joint angles,
    speeds, loads and foot contacts.
  - Observation, without delay: the values that live on the central device itself, that is, the torso's inertial
    unit, the command and its own previous output.
  - Action: its joint targets reach the boards one control step after it computes them.
  - This is gal's "C0 over links" with no faults (`gal/erg_walk.py`, `run_central`).
  - **Agreement test:** erg's training environment must give the same observations and actions as gal's runner for
    the same policy and seed, checked by a test in erg before training.
- **Loss and extra delay: none**, as R was trained (erg.walk's message network at its defaults).
- **Everything else as C0:**
  - 256-128-64 actor and critic;
  - PPO with erg.walk's settings;
  - 20,004,864 environment steps;
  - seeds 0–4;
  - no tuning.
- **Cost:** about 20 CPU hours (5 runs; erg's figure is about 45 min per run on four threads). No money is spent.
  ERG runs it after the film runs on its machine, or on GitHub's runners once dyne v0.3.0 is out, in the order
  agreed with ERG.

**Evaluation:**
- gal's runner, as frozen for the first comparison (gal `7f2c383`), with C0-L's checkpoints as a sixth set-up,
  "C0-L over links". The thresholds of #67 are unchanged.
- C0-L is compared with R, and C0 ideal stays in the table as the reference.

**What each outcome means for a robot builder:**

| Outcome (C0-L against R, the rule "differ" = ranges over the 5 seeds not overlapping) | What it means |
|---|---|
| C0-L keeps L1 and L3 at the links' own delay, and its M and its results under loss show no difference from R's | The delay and loss tolerance seen in the first comparison is **not** an advantage of splitting. It came from training with the delay. A central controller trained for its network tolerates the network as well |
| C0-L's M is lower than R's (differ), or it still fails L1 at 10 % or 30 % loss where R passes | Splitting keeps an advantage under delay that training does not remove. A leg that reads its own sensors without delay reacts sooner than a centre that reads them one step late |
| C0-L tracks better than R (W1, differ) | Once both are trained for the network, splitting costs tracking accuracy on this robot |
| No difference on any measure | On this robot and task, choose by the other measures: computation per device, reach of one device stopping, cost of the devices |

**What C0-L cannot change:** a stopped central device. Its boards still receive no commands, damp after 0.1 s, and
the robot lies down, whatever it learned. That result of the first comparison (4 of 5 fell) is a property of having
one device that every command depends on, together with the board rule taken from erg's firmware design. It is
re-measured for C0-L, but it is not expected to move.

## 2. The test of the global model

**Why.** Under commands redrawn every 2 s for 30 s, N2 (no global model) fell on 5 of 5 seeds, and NG (with one) on
1 of 5. With one episode per seed, a seed's result is only "fell" or "did not fall", so the per-seed ranges overlapped
and the rule could not decide.

**The pair, one change at a time:**
- N2 differs from NG in two things: it has 2 exchanges per step and no global model, while NG has 1 exchange and a
  global model (erg's arms, `erg/walk/arms.py`). So N2 against NG cannot say which change matters.
- **The test is N1 against NG.** Both are 32 × 32 with 1 exchange; NG adds the global model. Both were trained in erg's
  ablation study (N1 in erg's Actions run `53191654198`, NG in `53133308372`), with seeds 0–4. **No training is
  needed.**
- N2 is reported beside them, as the first comparison's arm.

**Test:**
- Per training seed, **100 evaluation episodes** of 30 s with forward commands redrawn every 2 s in ±0.23 m/s,
  evaluation seeds 0–99, no faults (the protocol of W1).
- The measure is each training seed's **fall share**, the falls in its 100 episodes, resolved to 1 %. The W1 tracking
  error is reported beside it.
- "Differ" is the shared rule: the five per-seed fall shares of N1 and of NG have ranges that do not overlap.
- **Cost:** about 3 × 5 × 100 episodes of 1,500 steps at about 1 ms per step, **about 40 minutes of one thread**.
- It runs with the artifacts, so on erg's side, with a new function of gal's runner frozen before the run.

**What each outcome means for a robot builder:**

| Outcome | What it means |
|---|---|
| NG falls less than N1 (differ) | On this robot, the global model makes the per-leg controller robust to changing commands. Keep it. The Structure-Native definition requires it in any case |
| No difference shown | The global model does not change falls under changing commands at this size. The contrast in the first comparison came from the number of exchanges, or from chance in one episode per seed |
| NG falls more than N1 (differ) | The global model, as trained here, hurts under changing commands. That is worth knowing before keeping it for the name |

The result is reported for this robot, this task and these training runs only.
