# Proposal: the first comparison on a robot (erg walking in MuJoCo)

Date: 2027-01-01. Issue: [#56](https://github.com/physical-edge-native/gal/issues/56). Written by an AI assistant
(Claude Code). **Status: proposal, design only, for the coordinator to show to the maintainer. Nothing runs before the
maintainer agrees.**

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
| 5 | How well does each **follow speed commands**, and **recover from a push**? | Q as erg's walking tests L1–L3, plus a push added to the faults (section 4) |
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

## 6. A second body (a later step)

So that a finding is not about one robot only, the same comparison is then run on a body of another kind: **an arm**
(for example a planar or 6-joint arm reaching targets in MuJoCo), with one small model per joint or per pair of joints
plus one global model, against a central policy. It is fixed in its own record after the erg results. gauss had
started an arm robot before it stopped; whether any of it can be reused is to be checked then.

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

## 8. Open points for the coordinator and the maintainer

1. **Equal total size:** distinct parameters, or the parameters stored on all devices (section 2, B). Recommended:
   report both, and match on the parameters stored on all devices, because that is what the boards hold.
2. **Timing of within-step exchanges** under extra delay (section 4).
3. **When erg's arms are final:** gal uses erg's trained policies of C0, R, N2 and NG only after erg says they are.
4. **Where the new runs go:** in erg's trainer and workflow (recommended, so that the same code trains every arm), or
   in gal with erg pinned by commit.
5. **Thresholds** for erg's set-up (measures record, section 3.2): proposed with their reasons from the task and the
   hardware before any new training, for the coordinator to decide.
