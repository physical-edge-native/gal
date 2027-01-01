# Measures and pass conditions for comparing Structure-Native and central control models

Date: 2027-01-01. Issue: [#50](https://github.com/physical-edge-native/gal/issues/50). Written by an AI assistant
(Claude Code) for the maintainer. **Status: draft; corrected after the coordinator's review of 2027-01-01.** It rests on two pena-meta records that are
proposed in pena-meta pull request 84 and not yet merged:

- `decisions/2027-01-01-structure-native-model.md`: the definition of a Structure-Native Model.
- `decisions/2027-01-01-work-until-2027-01-04.md`: gal compares Structure-Native Models with central architectures
  for control; control models are not compared by traffic.

If that pull request changes, this record follows it. Nothing here has been measured.

## Purpose

This record fixes, **before any measurement**, how gal compares two control architectures:

- a **Structure-Native Model**: small models that exchange values with their neighbours only, plus exactly one
  global model, with all four conditions of the pena-meta definition holding;
- a **central architecture**: one network that receives every sensor and outputs every command.

Both are compared on the same task, with the same sensors and under the same training budget. erg (a quadruped
with one controller per leg) is the suggested first subject. Its task, sensors and network sizes are fixed in a
later record, after erg's own check of why its per-leg policy failed is complete.

This record uses gal's shared definitions
([`2026-12-11-effect-study-definitions.md`](2026-12-11-effect-study-definitions.md)) and adds to them only what the
comparison needs.

**No claim that either architecture is better.** Results where the Structure-Native Model does worse are reported
with the same weight as results where it does better.

## 1. What is compared

| Set-up | What it is | Its `kind` (pena-meta definition) |
|---|---|---|
| **SNM** | Structure-Native Model: one small model per part (for erg, per leg), each on its own device; exchange with neighbouring small models only; one global model on its own device that receives summaries and sends corrections | `structure_native`, only if all four conditions hold (validity condition V1) |
| **Central** | Central architecture: one network on one device, with every sensor as input and every command as output | central |
| **SNM−g** *(reference, optional)* | SNM without the global model | `distributed`. It shows what the global model adds. Its results are never reported as those of a Structure-Native Model |

SNM−g is a reference, not a third contender. Earlier per-leg results in erg and gauss are of this `distributed`
form and keep their names (pena-meta definition, "What follows").

## 2. Measures

### 2.1 Measures taken from the shared definitions

| Id | Used? | Why |
|---|---|---|
| Q | yes | The task's quality measure. It is fixed in the subject's record (for erg: its reward or quality bound) |
| C | yes, all three columns | For SNM: the **central** column holds the global model, and the **largest edge device** column the largest small model. For Central: total equals central. This shows which set-up fits a small device (the ESP32-S3, as in erg) |
| L | yes, for both | Delay from a sensor reading to the command that uses it, in simulation steps. In SNM, a reading that must pass through neighbours or the global model counts those exchanges (research note, section 6.4). In Central, the sensor-to-centre and centre-to-servo messages count (section 2.3) |
| R | yes, for both | Q under message loss, extra delay, and one device stopping and coming back. The same link model and the same faults apply to both set-ups (section 2.3). The faults are fixed in the subject's record |
| M | yes, for both | Delay margin. Both set-ups send messages between devices (section 2.3), so both margins are measured and compared |
| K | yes, with the global model shown separately (section 2.2) | Share of joints whose next command waits on the worst device |
| T | yes | Learning curves against data and against computation, read at the equal-data and equal-computation points fixed in the subject's record |
| G | only if a set-up would run on a GPU | A bound from counts, never a measured GPU time |
| E | only for ESP32 devices | From dyne's ESP32 measurement, applied to C. It is **not** applied to data sent, because traffic is not compared (below) |
| D | **not used as a measure of the comparison** | pena-meta `decisions/2027-01-01-work-until-2027-01-04.md`: control models are not compared by traffic. The effect of delay is a separate question, covered by L, R and M |
| P | no | No prices are agreed |
| B | no | Perception only |

### 2.2 Additions

Each addition is made only because the shared definitions do not cover it. Their ids avoid dyne's own N, F and S
(shared definitions, "Repository-specific additions").

| Id | Addition | Unit | Reason | Source |
|---|---|---|---|---|
| R-g | **Global model lost**: Q while the global model's device is stopped for a stated interval and then comes back. Reported as **degraded operation**, not as a different model. **For Central, its counterpart is measured:** Q while Central's one device is stopped for the same interval | as Q | R's "one device stopping" does not single out the global model. The definition says that losing the global model's device for a time leaves the model what it is, and that the run reports degraded operation. Its effect must therefore be shown on its own, next to the same stop for Central | pena-meta `2027-01-01-structure-native-model.md`, last paragraph of "Decision" |
| K-g | **Reach of the global model**: the share of joints whose next command waits on the global model | share | K reports the worst device, which hides the global model when a small model is worse. Condition 3 says only summaries and corrections pass to and from the global model. K-g shows whether commands still depend on it step by step | the same record, conditions 3 and 4; gal measure K |
| U | **Neighbour update**: after a device stops, moves, joins or leaves, the number of control steps until every small model has its new set of neighbours, and Q over those steps | steps; as Q | Condition 3 requires the neighbour set to be worked out again on such changes. R measures Q under a stop, but not whether the neighbour set was rebuilt, or how long that took | the same record, condition 3 |

Only K-g and U are particular to SNM. For Central they are not applicable, and that is reported.

### 2.3 Messages in both set-ups (correction, 2027-01-01, from the coordinator's review)

Central is not free of messages. On a robot like erg, the sensors and servos sit on the legs' boards. A central
policy therefore receives its readings and sends its commands over links too. So:

- the **same link model** (loss, delay, jitter) applies to SNM's exchanges and to Central's sensor-to-centre and
  centre-to-servo messages;
- **a stopped leg board** is a fault in both set-ups;
- the stop of Central's one device is the counterpart of R-g.

Otherwise SNM alone would pay for the network, and alone get credit for surviving faults. The links of each set-up
are drawn in the subject's record.

### 2.4 Measures of how well a quadruped walks

The measures W1–W9 of [`2027-01-01-quadruped-walking-measures.md`](2027-01-01-quadruped-walking-measures.md) (#60)
are reported for every set-up next to those above. They say how good the walking is at all, with reference values
from published work where a source gives one.

## 3. Pass conditions

### 3.1 Validity conditions

A result counts only if all of the following hold, in addition to section 3 of the shared definitions.

- **V1. The four conditions, declared and checked.** For SNM, the record lists how each condition holds:
  - which device each model sits on;
  - how the division follows from the body and the devices;
  - the neighbour graph and the rule that rebuilds it;
  - that there is exactly one global model.

  The run records `kind`. If any condition does not hold, the set-up is reported as `distributed` or
  `exact_partition`, as the pena-meta definition says, and not as a Structure-Native Model.
- **V2. Same task and sensors.** SNM and Central use the same sensors at the same rates and noise. An exchange between
  devices is not an extra sensor (shared definitions, section 1, item 2).
- **V3. Same training limits.** The same limits of data, computation and hyperparameter trials, fixed in the
  subject's record. If a set-up does not reach the quality bound within them, that is its result.
- **V4. Sizes by a stated rule, with one pair of equal total size.** Parameters are reported for SNM (each small
  model and the global model) and for Central. The record states how SNM's total (the small models plus the global
  model) relates to Central's. **At least one pair of equal total size is run.** Other sizes are chosen by a rule fixed
  before measuring, for example the smallest width at which most seeds reach the quality bound.

  Why: an earlier result (gauss's run on erg's body: 5 of 5 seeds against 0) compared per-leg networks with far
  fewer parameters than the central policy. The sources are gauss `docs/records/2026-12-11-erg-split-no-gait.md` and
  `2026-12-13-effect-study-control-results.md` at gauss main `bf0c83b`; gal has not read them yet. A difference
  found only at unequal sizes cannot be given to the architecture.
- **V4b. Quality bound fixed from the task.** The quality bound of Q is fixed from the task or the hardware, never
  from either set-up's own runs, and before training. An earlier erg experiment took its bound from the central runs,
  as the coordinator reports from erg's check. That is the fault this condition avoids.
- **V5. Classical parts declared.** A classical part, such as erg's base gait and gait clock, is present in both set-ups
  or stated as a difference. Its computation is counted in C.
- **V6. Determinism.** Repeated runs with the same seed on the same machine give identical results. Counts (C, K,
  K-g) are reproduced exactly by two methods.
- **V7. CPU only.** Every run is on a CPU. GPU use, if any, is a bound (measure G).

### 3.2 Hypotheses

Each hypothesis is written with a threshold and with the outcome that would refute it. The thresholds are left open
here. Each is **proposed in the subject's record, with its reason, before training**. The reason comes from the task or
the hardware (control period, servo and body limits, ESP32-S3 figures), never from either set-up's own results.

**Who decides the thresholds:**
- The coordinator said on 2027-01-01 that it decides them, under pena-meta
  `decisions/2026-12-13-coordinator-decides-except-spending.md`.
- The shared definitions (section 3) said "fixed by the maintainer" until this pull request, which brings them in
  line. The rule for "differ" is that of the shared definitions: at least 5 seeds, and per-seed ranges that
do not overlap.

| # | Statement | Refuted if |
|---|---|---|
| H1 | At the equal-data point, SNM's Q is within *q* of Central's Q | SNM's Q is worse than Central's by more than *q*, under the "differ" rule |
| H2 | SNM's largest edge device needs at most *c* multiply-adds per step (it fits the ESP32-S3 in one control period) | the count exceeds *c* |
| H3 | SNM's K is at most *k* (the share of joints stopped by the worst device), where Central's K is 1 by construction | SNM's K exceeds *k* |
| H4 | Under R-g, SNM keeps Q within its bound for the stated interval | Q leaves its bound, under the "differ" rule against the fault-free run |
| H5 | SNM's delay margin M is at least *m* steps, and SNM's and Central's margins are compared | SNM's M is below *m*. The comparison with Central's M is reported either way |
| H6 | SNM needs at most *t* times Central's data to reach the quality bound (T) | SNM needs more than *t* times, or does not reach the bound within the limits |

Candidate hypotheses can be dropped or added in the subject's record. A dropped one is listed with the reason.

## 4. Theory alongside the measurements

The research note's theoretical metrics are reported next to the measurements. They state what the structure
implies before training:

- the cut load (6.3);
- the influence time in steps (6.4);
- what each part observes (6.5).

For SNM, influence time is bounded by the neighbour graph's diameter plus the exchanges through the global model. For Central,
it is the sensor-to-centre and centre-to-servo messages of section 2.3, with no exchange between controllers. The bound on return lost to delayed messages (research note, 4.8, Gao et al.) needs trained policies,
so it is a check after training, not a prediction.

## 5. Points decided by the coordinator (2027-01-01)

1. **Thresholds** *q*, *c*, *k*, *m* and *t*: proposed in the subject's record with their reasons, as section 3.2 says,
   and decided by the coordinator.
2. **Data sent (D)** is not counted.
3. **The subject is erg.** Its record is written once erg's own check-list is complete. Until then, nothing is
   trained on erg.
