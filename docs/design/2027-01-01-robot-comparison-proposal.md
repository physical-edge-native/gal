# Proposal: the first comparison on a robot (erg walking in MuJoCo)

Date: 2027-01-01. Issue: [#56](https://github.com/physical-edge-native/gal/issues/56). Written by an AI assistant
(Claude Code). **Status: proposal, design only; the coordinator's decisions of 2027-01-01 are written in (sections 8 and 9). Nothing
runs before the maintainer agrees.**

It replaces the chain comparison of #54. On 2027-01-01 the maintainer said that gal is to produce findings about robot
control, not about a toy task. The chain stays only as the harness's small test in CI (#53).

It uses the measures of [`2027-01-01-control-comparison-measures.md`](2027-01-01-control-comparison-measures.md) (#51),
and the harness's link model, counters and faults (#53).

**No claim that either architecture is better.** The findings are reported as plainly when the Structure-Native Model
loses.

## 1. Questions it answers for a robot builder

On one quadruped (erg: 12 joints, one board per leg, ESP32-S3 boards), with the same sensors, reward and training
budget:

| # | Question | Measures |
|---|---|---|
| 1 | How much message **delay and loss** does each architecture tolerate before it stops following its speed command or falls? | M (delay margin), R (loss 0–30 %, delay, jitter) |
| 2 | What happens when **one leg's board stops** for a second and comes back, and when the **central device** (for the Structure-Native Model: the global model's device) stops? | R, R-g and its counterpart, K, K-g, U |
| 3 | How much **computation sits on the largest board**, and does it fit an ESP32-S3 in one 20 ms control period? | C in three columns, H2 |
| 4 | What does the **global model add**? | SNM against the same per-leg models without it (SNM−g) |
| 5 | How well does each **follow speed commands**, and **recover from a push**? | Q as erg's walking tests L1–L3, plus a push added to the faults (section 4); the quadruped measures W1–W9 (#60) |
| 6 | How much **training** does each need to get there? | T at equal data and at equal computation |

## 2. Set-ups, taken from erg's ablation study

erg is running an ablation study now (#226, `docs/design/2027-01-01-per-leg-ablations.md`, branch
`walk-runs/2027-01-01-arms`). Its check-list (#224) explains why gauss's per-leg policy failed. It uses gauss's walking
task and trainer, copied into erg as `erg.walk`. Four of its arms are the set-ups gal needs:

| gal set-up | erg arm | What it is | Distinct parameters |
|---|---|---|---|
| **SNM** | **R** | per-leg networks of 64 × 64, with weights shared over the legs and a leg identifier; messages computed inside the network; 2 exchanges per step; one global model on its own device | at most 7,564 per leg network, plus 1,072 for the global model |
| **SNM−g** | **N2** (or N1) | the same per-leg models without the global model: `distributed` | — |
| **Central** | **C0** | whole-body policy, 256-128-64 | 57,804 |
| *reference* | NG | N1 plus a global model, at 32 × 32 | — |

- **Check of the four conditions (V1) for R.** erg's design record says that NG and R are Structure-Native Models and
  that P0 to ND are not.
  - Conditions 1 (each model on its own device), 2 (division by the legs) and 4 (one global model) hold by
    construction.
  - **Condition 3 is not yet met.** It asks that the neighbour set be worked out again when a board fails, and erg's
    ring of neighbours is fixed. gal adds its neighbour rule (#53) at test time, when a board is stopped. Until then,
    R is reported as holding conditions 1, 2 and 4, with condition 3 added by gal's harness at test.
- **Nothing is trained twice.** gal takes erg's trained policies of C0, R, N2 and NG (5 seeds each, at the end of their
  budget) and evaluates them under gal's faults.

### Two additions gal must train

**A. Central under the same links (measures record, section 2.3).**
- In erg's arms, the whole-body policy sees every sensor without delay, and only the per-leg forms have delayed
  messages (check-list, item 15).
- On erg, the sensors sit on the leg boards. A central policy therefore receives its readings and sends its commands
  over links too.
- gal trains **C0-L**: C0 with the link model applied to the sensor-to-centre and centre-to-servo messages, one step
  each, as the per-leg messages are. It uses the same trainer, budget and seeds.
- Both C0 (no delay) and C0-L are reported, so the cost of the links can be seen on its own.

**B. One pair of equal total size (V4).**
- R and C0 differ in size: about 8,600 distinct parameters against 57,804.
- gal trains a central policy whose size equals R's, at the budget and settings of C0-L.
- **Which total counts is an open point** (section 7). One option is the distinct parameters (R's shared per-leg
  network counted once). The other is the parameters stored on all devices (R's network four times over, as the four
  boards each hold a copy).

## 3. Quality measure and bound (V4b)

- **Q: erg's walking tests L1–L3.** They are from erg's walking targets (`docs/design/2026-11-25-walking-targets.md`),
  fixed from the task before any of these runs:
  - L1: forward speed within ±20 %;
  - L2: turning within ±30 %;
  - L3: no fall in 25 runs of 20 s;
  - evaluated with the mean action and without exploration noise.
- **The training-metric bounds are not used for pass or fail.** The check-list (item 5) found that gauss's bounds of
  success were set from the whole-body runs themselves, on noisy training rollouts. erg's ablation study still
  reports that measure for continuity; gal reports it only for information.

## 4. Faults, at test time (the harness's link model, #53)

| Fault | Setting |
|---|---|
| Message loss | 0, 10, 30 % on every link, the central set-ups' sensor and command links included |
| Extra delay | 0, 1, 2 steps, jitter 0 or 1; the delay margin M from 0 up to 10 steps |
| One leg's board stopped | 1 s, then back |
| The global model's device stopped (SNM), or the central device stopped (Central) | 2 s, then back |
| Push (new) | a horizontal impulse on the torso while it walks; its size is to be set from erg's stability limits (`docs/research/2026-12-03-walk-speed-and-stability-limits.md`), not from any policy's result |

**Timing of the extra exchanges.** R's second exchange happens within the 20 ms step. The link model's time unit is a
whole step. Under an extra delay, a within-step exchange is therefore treated as one more message on the same link,
with the same delay. This is an open point (section 7).

## 5. CPU time

- **erg's figure:** one run of 20 M environment steps takes about 45 minutes on four CPU threads (erg's ablation design
  record). It has not been measured again here.
- **New training** (additions A and B): 2 set-ups × 5 seeds = 10 runs, about **7.5 hours** of a four-thread machine.
  Their training time is what the measured runs will show. They are run in erg's trainer, in the way erg runs its arms
  (GitHub's Linux runners, free for a public repository, a few jobs at a time).
- **Evaluation under faults:**
  - 4 trained set-ups × 5 seeds × about 20 fault settings × 25 runs of 20 s = 10,000 simulated runs of 1,000 steps.
  - On one thread, at erg's measured 0.5–0.8 ms per environment step (`docs/design/2026-11-26-training.md`; a
    different environment, so an estimate), that is about 1.5–2.5 hours.
  - To be measured on the first set-up before the rest.
- **No spending.** Nothing is rented. CPU only.

## 6. A second body: another quadruped (a later step)

On 2027-01-01 the maintainer decided that gal mainly studies four-legged robots. So the second body is **another
quadruped, of a different size and mass**. An arm is no longer planned. So that a finding is not about one robot only,
the same comparison is run on it, with the same measures, after the erg results.

**Candidates from MuJoCo Menagerie** (google-deepmind/mujoco_menagerie at commit `75baad4`, read 2027-01-01):

- The licences are those of each model's `LICENSE` file:
  - "BSD 3-clause" means the three-clause BSD text, including the clause against using the names to endorse.
  - "Apache-2.0" means the Apache License, version 2.0. No licence limits the use to non-commercial.
- Masses and heights were measured from the models.
- **Cost** is the time to simulate 1 s with MuJoCo 4.0.1, on one thread of this cloud session. The robot stands
  under its own position servos, with no policy. This is the physics only, the best of 3 runs.

| Model | Licence | Mass (kg) | Base height at start (m) | Time step (s) | Cost of 1 s simulated (ms) |
|---|---|---|---|---|---|
| erg (for comparison) | MIT OR Apache-2.0 | 1.33 | 0.157 | 0.002 | 8.1 |
| **ANYbotics ANYmal C** | BSD 3-clause | 44.97 | 0.620 | 0.002 | 8.7 |
| Unitree Go1 | BSD 3-clause | 12.74 | 0.270 | 0.002 | 9.3 |
| Unitree A1 | BSD 3-clause | 12.45 | 0.270 | 0.002 | 10.1 |
| Google Barkour vB | Apache-2.0 | 14.50 | 0.280 | 0.001 | 23.2 |

Also in Menagerie, and not proposed:
- ANYmal B (33.3 kg): an older version of ANYmal C.
- Boston Dynamics Spot (50.3 kg): near ANYmal C in size.
- Unitree Go2 (15.2 kg) and Rainbow Robotics RBQ-10 (40.7 kg): in this test they did not stand under their own
  servos within 1 s, so their cost was not measured fairly.
- Barkour v0: an older version of Barkour vB.

**Decided by the coordinator (2027-01-01): ANYmal C**, because most published reference values are for it. Unitree Go1
was the alternative. Menagerie's position actuators are a limit of every result on this model (below).

- **Training before it starts.** Walking policies for ANYmal C must be trained. Their cost in CPU hours is given to the
  coordinator before any training. Training starts only after erg's comparison has its first results.

- **Size.** ANYmal C is about 34 times erg's mass, with a base about 4 times as high. A finding that holds on both is
  about quadrupeds, not about one small robot. Go1 sits between the two (about 10 times erg's mass).
- **References.** The published reference values of the quadruped measures (#60) are mostly for ANYmal C or ANYmal
  (Rudin et al. 2021, Lee et al. 2020, Hwangbo et al. 2019, as listed in #60). On ANYmal C, gal's numbers can be set
  directly next to them.
- **Cost.** It simulates as fast as erg (8.7 against 8.1 ms per simulated second, standing).
- **Licence.** The BSD 3-clause licence lets the model be used and changed with its notice kept.
- **Limit.** The real ANYmal has series-elastic actuators. Menagerie's model has position actuators "roughly
  corresponding to the motor spec", in the words of the model's README, with a force limit of 80 N·m. Results on the
  model are about that model. A torque-controlled variant would be a separate set-up.

On either robot, erg's walking task and trainer (`erg.walk`) need a robot configuration: command ranges, hip height,
air time and the fall rule. gauss's task already scales these for an "a2" reference robot (`HIP_HEIGHT` in
`erg.walk.env`). That configuration is fixed in the second body's own record, before any training.

## 7. What would be worth telling a robot builder

Written now, so that losses are reported with the same weight:

- **If the SNM wins on faults but loses on tracking:** for example, "with a leg board stopped for 1 s, the SNM kept
  walking on 5 of 5 seeds and the central policy fell on *x*; but at equal data the SNM followed the speed command
  within ±20 % on fewer seeds." That is a trade a builder can weigh.
- **If the SNM loses once the central policy also pays for the links:** for example, "with the same delay on the
  sensor and command links, the central policy's delay margin was as large." The usual argument for splitting would
  then not hold on this robot.
- **If each leg's computation fits an ESP32-S3 and the central one does not:** the count is exact and
  hardware-facing, whatever the learning results.
- **If the global model adds nothing (SNM against SNM−g):** a builder can leave it out. The pena-meta definition still
  requires it for the name, so such a result is reported under `distributed`.
- **If the SNM fails only at unequal size:** the equal-size pair says whether the cause is size or architecture.

## 8. Points decided by the coordinator (2027-01-01)

1. **Equal total size.** The pair is matched on the **parameters stored on all devices**: R's per-leg network counts
   four times, once for each board that holds it. The distinct parameters and the operations per step are reported as
   well.
2. **Within-step exchanges.** Under an extra delay, a within-step exchange counts as one more message on the same
   link, with the same delay (section 4).
3. **erg's arms** are used only once erg says they are final.
4. **Where the new runs go:** erg's trainer and workflow, by agreement with erg's agent. At most 6 jobs run at a time,
   counting erg's own.
5. **Thresholds** go to the coordinator, with their reasons, before any new training.

## 9. Additions decided by the coordinator (2027-01-01)

- **A second training stage, under faults.**
  - If the set-ups trained without delay fail early under the faults of section 4, C0-L and R are also trained with
    random delay and loss. That second stage is stated now, before any result.
  - A policy never shown a delay says little about the architecture.
  - The random ranges are those of section 4. Both set-ups get the same ranges, budget and seeds.
- **Falls and tracking, counted separately under each fault.**
  - L3 (falls) is reported apart from L1 and L2 (tracking).
  - A policy can keep upright without following the command, or follow it and fall later.
- **What a leg board does when no command arrives,** the same rule in both set-ups. It is taken from erg's leg
  firmware (`docs/design/2026-12-02-safety-states.md`, read for this record): "if the links between legs are down as
  well, each leg damps on its own after the neighbour timeout: 0.1 s". So:
  - **A board that receives nothing it needs for 0.1 s (5 control periods) goes to damping.**
    - For Central, that is a new command from the centre.
    - For the Structure-Native Model, that is any message from its neighbours or the global model.
    - Until the timeout, the Central board holds its last joint targets, and the Structure-Native board keeps
      computing with the last values it received.
  - **Damping** is erg's "soft hold": every period, the goal is the present position, with the torque limited to
    25 % of the stall torque. The body sinks slowly and comes to rest lying, about 10–12 s in erg's MuJoCo check,
    instead of falling.
  - **A board that is itself stopped goes limp** (zero torque) in both set-ups, as in the harness.
  - The rule is applied in simulation exactly as written, so that neither set-up gets a kinder fallback.
  - erg lists its timeouts as still to be checked in simulation and on the boards. If erg changes them, this
    record follows.
