# Shared definitions for PENA's effect studies

Date: 2026-12-11. Issue: [#17](https://github.com/physical-edge-native/gal/issues/17). Written by an AI assistant
(Claude Code) for the maintainer. **Status: draft for the maintainer's review**: this is a shared definition and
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
- **Budget**: what may be spent to build an architecture for a task (data, compute, tuning).
- **Run**: one training and evaluation of one set-up with one seed.

## 1. Conditions of a fair comparison

Every comparison holds the following equal across the set-ups it compares, or says plainly which one it does not
hold and why. The list is fixed in the repository's design record before any measurement.

1. **Same task.** The same scenario, the same test cases (start states, sources, paths, commands) and the same
   quality measure, from the same seeds.
2. **Same sensors.** Every set-up may use only the sensors listed for the comparison, at the same rates, noise and
   resolution. A set-up may place them on different devices, but it may not get information the others cannot get.
   Exchanging values between devices is part of a set-up, not an extra sensor.
3. **Same training budget.** The same amount of training data (samples, or environment steps), the same total
   training computation (counted as in measure C below, or as CPU time on a stated machine), and the same budget
   for tuning (number of configurations tried). A per-part model trained on less data per part is a consequence of
   the architecture and is reported, not corrected.
4. **Same evaluation.** The same number of seeds (at least 5 where training is random; fewer only where the
   repository's record gives the reason), the same evaluation episodes or test set, and the same numeric precision.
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
| C | **Computation** per step: multiply-adds (FLOPs = 2 × multiply-adds) and parameters, **per device** and **in total**; memory (parameters and the largest set of values alive at once) | operations, values, bytes | counted from the model's shapes; cross-checked by a second method that must agree exactly (for example PyTorch's FLOP counter) |
| D | **Data sent** per step: bytes on each link, the total, and the most loaded cut between two groups of devices; separately, raw sensor data that crosses from one owner's devices to another's | bytes per step | counted from the set-up's data flow at the stated encoding |
| L | **Delay of one step**: from a sensor reading to the output that uses it | control or simulation steps, and milliseconds under a stated assumption | message delay counted in steps; computation time as a bound from C and a stated device rate; delay on real hardware is a limit (section 5) |
| R | **Robustness**: Q under message loss (0–30 %), extra message delay (0–2 steps, with jitter), and one device stopping and coming back | as Q | measured in simulation with a seeded network; the faults are fixed in the repository's record |
| T | **Training cost**: data and computation until the quality bound is reached (or the full budget, if it is not) | samples or steps; operations or CPU time | logged |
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
4. Each set-up was given its full budget. If a set-up does not reach the quality bound, that is reported as its
   result; it is not given a larger budget.

**Hypothesis conditions**: each hypothesis is written as a measurable statement with a threshold, and with the
outcome that would refute it. For example: "at the quality bound, the per-leg split needs at most *k* times the
central policy's environment steps (T)". The refuting outcome is reported with the same weight. Thresholds are
the repository's and are fixed by the maintainer.

**When two set-ups differ.** With *n* seeds per set-up, each set-up's result is given as its median and its range
(lowest to highest seed). Two set-ups are said to **differ** on a measure only if their ranges do not overlap.
Otherwise the result is **not distinguished**. A repository may fix a different rule in its design record (for
example a statistical test) before measuring, and must say so. Counted measures (C, D) are exact and need no rule.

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
| Sensors held equal (1.2) | the same sources, boundary and sensor readings for every set-up | a few devices in the space with distance sensors, thermometers and IMUs, and the robot's own sensors, the same in every set-up; no cameras | the same body sensors (joints, IMU, foot contact) for both forms |
| Budget held equal (1.3) | training data and training computation | training data and computation, where a set-up learns | environment steps (gauss: 20 million per seed at erg's size) and tuning |
| Q | error against the finite-difference reference at stated horizons | accuracy of the estimated state | the quality bound fixed by the maintainer on 2026-12-04 (gauss) |
| C, G | per device and on the central computer; GPU bound for the large model and the global model | per device; robot-side GPU bound; cloud share | per controller and per robot step; GPU bound for completeness |
| D | values between neighbouring regions, and between regions and the global model | data sent to the robot and to the cloud; raw data crossing owners | messages between legs (the central form sends none) |
| L | prediction step | delay of one step | control step (20 ms) and message delay in steps |
| R | a region's device stopping; loss and delay | devices removed; link to the robot lost | message loss and delay; one leg's controller stopping (gauss M4) |
| T | training data and computation to reach the error threshold | where learning is used | environment steps to the quality bound |
| E | from dyne's ESP32 measurements, for devices of that class | as stokes | from dyne's measurements, for the per-leg controllers if they are of that class |
| B | — | remaining blind spots | — |
| P | after agreement | after agreement (devices in the space against robot-side compute) | after agreement |

gal's own first comparison (design record of 2026-12-10,
[`2026-12-10-first-comparison-gauss-forms.md`](2026-12-10-first-comparison-gauss-forms.md)) applies the counted
measures (C, D, L, G) to gauss's two forms. It follows this record.

## Questions for the maintainer

1. **The rule for "differ"** (section 3): ranges over seeds that do not overlap, with at least 5 seeds.
   Options: (a) this rule, simple and strict, so a small difference is reported as not distinguished;
   (b) a statistical test fixed in each repository's record; (c) both, (a) as the headline. **Recommendation:
   (a)**, because it needs no assumption about distributions, and 5 seeds are what the repositories can afford on
   CPUs.
2. **Training computation as part of the equal budget** (1.3): equal data *and* equal computation may not both be
   possible when one set-up's model is much smaller. Options: (a) hold data equal and report computation; (b) hold
   both, with the smaller set-up allowed to stop early; (c) each repository chooses and states it. **Recommendation:
   (a)** for gauss (environment steps already fixed), (c) for stokes and phot, stated in their records.
3. **Delay in milliseconds** (L): give it only as a bound from counts and an assumed device rate, or leave it in
   steps until hardware is available. **Recommendation: steps, plus a bound marked as such.**
