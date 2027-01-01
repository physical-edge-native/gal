# Shared definitions for PENA's effect studies

Date: 2026-12-11. Issue: [#17](https://github.com/physical-edge-native/gal/issues/17). Written by an AI assistant
(Claude Code) for the maintainer. **Status: ready for the maintainer to merge; all three questions decided on 2026-12-12**: this is a shared definition and
public wording. The maintainer merges it.

## Purpose

On 2026-12-11 the maintainer decided that PENA's effect studies start now, in simulation. They are to show in
numbers what gets better and what gets worse when PENA is used. The decisions are pena-meta
`decisions/2026-12-11-dyne-as-partitioning-library.md` and `decisions/2026-12-11-effect-studies-first-comparisons.md`.
gal publishes the definitions the studies share:

- the conditions of a fair comparison;
- the measures;
- how pass conditions are written and judged;
- how results are reported.

stokes (prediction), phot (perception) and gauss (control) follow them, and their own design records add what is
specific to each. Where a repository's record and this one differ, the repository says so and why, and this
record is updated through gal.

**No claim that PENA, or any architecture, is better overall.** Results where PENA does worse are reported with the
same weight as results where it does better.

## Terms

- **Architecture**: how the computation is arranged (for example one large model; a swarm of small models, one per
  region or part, exchanging values with neighbours; classical solvers in place of learned parts; one central policy
  against one controller per leg).
- **Set-up**: an architecture placed on devices (which device computes what, and which links carry what).
- **Task**: what is predicted, estimated or controlled, with its inputs, its test conditions and its quality
  measure.
- **Budget**: what may be spent to build an architecture for a task (data, compute, tuning). No single budget is
  fixed across set-ups; section 1, item 3 says how resources are compared.
- **Run**: one training and evaluation of one set-up with one seed.

## 1. Conditions of a fair comparison

Every comparison holds the following equal across the set-ups it compares, or says plainly which one it does not
hold and why. The list is fixed in the repository's design record before any measurement.

1. **Same task.** The same scenario, the same test cases (start states, sources, paths, commands) and the same
   quality measure, from the same seeds.
2. **Same sensors.** Every set-up may use only the sensors listed for the comparison, at the same rates, noise and
   resolution. A set-up may place them on different devices, but it may not get information the others cannot get.
   Exchanging values between devices is part of a set-up, not an extra sensor. Which sensors a comparison uses,
   cameras included, is the repository's choice and is stated in its record. Leaving cameras out is never
   presented as a principle of PENA (pena-meta `decisions/2026-12-11-vision.md`).
3. **Fair use of computing resources** (decided by the maintainer on 2026-12-12; pull request #18). No single
   training budget is fixed. Instead:
   - **Training on two axes.** Every learned set-up records its learning curve against **data** (simulation
     steps, samples or epochs, as the study states) and against **computation** (operation counts, counted two
     ways that must agree, as in measure C). Two **reading points**, an equal-data point and an
     equal-computation point, are written in the repository's design record before measuring. The rule of
     section 3 for "differ" is applied at each point. If the two points disagree, that is reported as a result.
   - **Equal tuning effort.** Every set-up gets the same number of hyperparameter trials.
   - **Inference in three columns** (measure C).
   - **Wall-clock time** is recorded for reference only and is not used for conclusions.

   A per-part model trained on less data per part is a consequence of the architecture and is reported, not
   corrected.
4. **Same evaluation.** The same number of seeds (at least 5 where training is random; with fewer, no
   difference can be claimed under section 3), the same evaluation episodes or test set, and the same numeric precision.
5. **Model size: reported, and matched by a stated rule.** Parameters are reported for every set-up. They are
   either held equal, or chosen by a rule fixed in advance (for example gauss's width search: the smallest width at
   which most seeds reach the quality bound).
6. **Classical parts are declared and counted.** A classical solver, controller or map in a set-up is listed as
   part of it, and its computation and data are counted like a learned part's.
7. **Pinned inputs.** Code, models and data are named by commit, and the machine is stated (processor, threads,
   operating system, library versions).

## 2. Measures

Each repository reports every measure that applies to its comparison and says why the others do not. Counts that do
not depend on the machine come first. Anything that depends on hardware the study does not have is a **bound** or
an **estimate**, labelled as such (section 5).

| Id | Measure | Unit | How it is obtained |
|---|---|---|---|
| Q | **Quality** of the task: the repository's own quality measure (control: the quality bound of gauss; prediction: error against a reference solver at stated horizons; perception: error of the estimated state) | the task's unit | measured in simulation, on the test set |
| C | **Computation** per step: multiply-adds (FLOPs = 2 × multiply-adds) and parameters; memory (parameters and the largest set of values alive at once). For inference, reported in **three columns: total / the part that stays central (if any) / the largest edge device**. A purely central set-up has total = central and an empty edge column; a fully split set-up has an empty central column. The largest edge device is found by counting, not by role: it shows whether the set-up fits a small device (such as the ESP32) and what bounds the step. Data sent (D) is reported next to these columns | operations, values, bytes | counted from the model's shapes; cross-checked by a second method that must agree exactly (for example PyTorch's FLOP counter) |
| D | **Data sent** per step: bytes on each link, the total, and the most loaded cut between two groups of devices; separately, raw sensor data that crosses from one owner's devices to another's. **When devices have positions** (added 2026-12-19, #35): each link's bytes are given with the link's length or its number of radio hops, so that traffic can be weighted by a cost that grows with distance, and turned into energy with E | bytes per step; metres or hops per link | counted from the set-up's data flow at the stated encoding; positions and radio reach as stated in the set-up |
| L | **Delay of one step**: from a sensor reading to the output that uses it | **simulation steps**, counted exactly (decided by the maintainer on 2026-12-12); milliseconds only as a value marked **upper-bound estimate** | message delay and computation counted in steps; a millisecond value, if given, comes from C and a stated device rate and is marked as an upper-bound estimate; delay on real hardware is a limit (section 5) |
| R | **Robustness**: Q under message loss (0–30 %), extra message delay (0–2 steps, with jitter), and one device stopping and coming back | as Q | measured in simulation with a seeded network; the faults are fixed in the repository's record |
| M | **Delay margin** (added 2026-12-19, #35): the largest extra message delay, in steps, at which Q stays within its bound | steps | measured in simulation with a seeded network, increasing the extra delay one step at a time from 0 up to a limit stated in the repository's record; the rule of section 3 for "differ" applies across seeds |
| K | **Reach of one device stopping** (added 2026-12-19, #35, after dyne's measure of the same name): for the worst device, the share of outputs whose next value waits on it. Control: the share of joints whose next command waits on the stopped controller. Prediction: the share of the field's points. Perception: the share of the region of interest that loses its estimate | share | counted from the set-up's dependency graph |
| T | **Training cost**: learning curves against data and against computation (section 1, item 3), read at the stated equal-data and equal-computation points | samples, steps or epochs; operations | logged; operations counted two ways; CPU time for reference only |
| G | **GPU use** of the part that would run on a GPU | operations, bytes moved; time as a bound | counts from C and D; a lower bound on time from published peak rate and memory bandwidth (the roofline model), never a measured GPU time; upper bounds only where they can be justified (gal research note, section 6.1) |
| E | **Energy** | joules per step | only on devices whose energy is measured: dyne's ESP32 measurement of the energy to send one bit and of one computation, applied to D and C; for other devices, a limit (section 5) |
| P | **Price** of sensors and computers | currency class | only with assumed prices the maintainer has agreed to, with their sources (pena-meta decision of 2026-12-11, item 3); until then not reported |
| B | **Blind spots** (perception) | share of the region of interest | the part of the region where the estimate misses its tolerance, or that no sensor observes |

## 3. Pass conditions

Two kinds, both written in the repository's design record before any measurement.

**Validity conditions**: a result counts only if all hold.

1. The fairness conditions of section 1 hold, or each exception is stated.
2. Counts (C, D) are reproduced exactly by two methods, and repeated runs on one machine give identical results.
3. Every seed is reported. None is dropped after the fact.
4. Each set-up was trained up to the limits stated in the repository's record (data, computation, hyperparameter
   trials). If a set-up does not reach the quality bound within them, that is reported as its result; its limits
   are not raised after the fact.

**Hypothesis conditions**: each hypothesis is written as a measurable statement with a threshold, and with the
outcome that would refute it. For example: "at the quality bound, the per-leg split needs at most *k* times the
central policy's environment steps (T)". The refuting outcome is reported with the same weight. Thresholds are
the repository's. Each is proposed in its design record with its reason, taken from the task or the hardware and never
from a set-up's own results, before training, and is decided by the coordinator (changed 2027-01-01, #50; pena-meta
`decisions/2026-12-13-coordinator-decides-except-spending.md`).

**When two set-ups differ** (decided by the maintainer on 2026-12-12, option A; pull request #18). Each set-up's
result is given as its median and its range (lowest to highest seed). Two set-ups are said to **differ** on a
measure only when each was run with **at least 5 seeds** and their **per-seed ranges do not overlap**. Otherwise
the result is reported as **"no difference shown"**. A statistical test is not used as the rule. The rule is the
same for every effect study (stokes, phot, gauss). A mean and its standard error may be reported as extra
information, but they do not decide "differ". Counted measures (C, D) are exact and need no rule.

## 4. Reporting

- One table per comparison with every set-up in it, every applicable measure, and the commits and machine.
- Each number is marked as **measured** (in simulation), **counted**, **bound** or **estimate**.
- Strong and weak results for PENA are reported together. Where PENA does worse, the table says so as plainly as
  where it does better.
- Measures not reported are listed with the reason.

## 5. Limits of simulation (recorded, not measured, until 2027-02-21)

As decided by the maintainer (pena-meta decision of 2026-12-11, item 5):

- **delay on real hardware** (radio, scheduling, buses): L is reported in steps and as a bound only;
- **real energy of devices other than the ESP32**: E is reported only where dyne has measured it;
- **ease of use**.

Also: GPU use is a bound from counts, not a measurement (G), and prices are reported only once agreed (P).

## 6. How each first comparison uses these definitions

From pena-meta `decisions/2026-12-11-effect-studies-first-comparisons.md`, item 2. Each repository's design record
fixes the details (tasks, thresholds, seeds) and may add measures.

| | stokes (prediction) | phot (perception) | gauss (control) |
|---|---|---|---|
| Task | dyne's existing heat and wave solvers; predict the field | dyne's tutorial room, furnished; estimate the state around one robot moving on a fixed path: obstacle positions, the room's shape, nearby physical fields. The robot's control is not compared | erg's MuJoCo quadruped (at the commit erg has pinned) walking to a commanded velocity |
| Set-ups | one large model; a swarm of small models (with and without a small global model); classical solvers in place where they suffice | the robot alone (computing on its own GPU, or sending to the cloud); the devices in the space alone; robot and devices sharing the work in one network | one controller per leg, exchanging values with its neighbours only; one policy that sees the whole body |
| Sensors held equal (1.2) | the same sources, boundary and sensor readings for every set-up | a few devices in the space with distance sensors, thermometers and IMUs, and the robot's own sensors, the same in every set-up. The first comparison starts without cameras; that is phot's choice for this comparison, not a PENA principle (pena-meta `decisions/2026-12-11-vision.md`) | the same body sensors (joints, IMU, foot contact) for both forms |
| Training read on two axes (1.3) | epochs and operation counts; classical regions count inference only | only for its learned parts; inference computation and data sent are its main comparison | simulation (environment) steps and operation counts; equal hyperparameter trials |
| Q | error against the finite-difference reference at stated horizons | accuracy of the estimated state | the quality bound fixed by the maintainer on 2026-12-04 (gauss) |
| C, G | per device and on the central computer; GPU bound for the large model and the global model | per device; robot-side GPU bound; cloud share | per controller and per robot step; GPU bound for completeness |
| D | values between neighbouring regions, and between regions and the global model | data sent to the robot and to the cloud; raw data crossing owners | messages between legs (the central form sends none) |
| L | prediction steps | simulation steps of one estimation step | control steps (20 ms each) and message delay in steps |
| R | a region's device stopping; loss and delay | devices removed; link to the robot lost | message loss and delay; one leg's controller stopping (gauss M4) |
| T | training data and computation to reach the error threshold | where learning is used | environment steps to the quality bound |
| E | from dyne's ESP32 measurements, for devices of that class | as stokes | from dyne's measurements, for the per-leg controllers if they are of that class |
| M | the extra delay at which the prediction error first exceeds its threshold | the extra delay at which the estimate first misses its tolerance | the extra delay at which the quality bound is first missed |
| K | share of the field's points waiting on one region's device | share of the region of interest that loses its estimate when one device stops | share of the 12 joints waiting on one controller (3 of 12 for one leg's controller; 12 of 12 for the central form) |
| B | — | remaining blind spots | — |
| P | after agreement | after agreement (devices in the space against robot-side compute) | after agreement |

**Repository-specific additions.** A repository may add measures that apply only to its own set-ups, stated in its
design record with the same columns as section 2. For example, dyne's record of 2026-12-18
(`docs/design/2026-12-18-structure-aware-split-measures.md`) adds neighbours per device (N), fit to its boards'
solver interface (F) and configuration size (S), which depend on dyne's boards. They stay dyne's (#35).

gal's own first comparison (design record of 2026-12-10,
[`2026-12-10-first-comparison-gauss-forms.md`](2026-12-10-first-comparison-gauss-forms.md)) applies the counted
measures (C, D, L, G) to gauss's two forms. It follows this record.

## Decisions by the maintainer (2026-12-12)

All three questions of the first draft were decided on 2026-12-12 and relayed by the coordinating agent in pull
request #18:

1. **The rule for "differ"**: at least 5 seeds and per-seed ranges that do not overlap; no statistical test as the
   rule (section 3).
2. **Fair use of computing resources**: training read on two axes at stated points; equal hyperparameter trials;
   inference in three columns; wall-clock for reference only (section 1, item 3; measure C).
3. **Delay of one step**: in simulation steps; milliseconds only as a marked upper-bound estimate (measure L).
