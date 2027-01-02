# Measures of how well a quadruped walks

Date: 2027-01-01. Issue: [#60](https://github.com/physical-edge-native/gal/issues/60). Written by an AI assistant
(Claude Code). **Status: draft for the coordinator.** It adds to the measures record
[`2027-01-01-control-comparison-measures.md`](2027-01-01-control-comparison-measures.md) (#51).

On 2027-01-01 the maintainer decided that gal mainly studies four-legged robots. Beside comparing architectures, gal
also measures how well a quadruped's control works at all. This record fixes a set of measures for quadruped walking.
Each comes with its exact definition, its test, and a reference value wherever a source gives one for a robot of
known size. A number can then say "good" or "poor", and not only "better than the other".

## Sources, and how far they were read

Every source was read through arXiv's HTML version, because the PDFs were too large to fetch or could not be
extracted. The text read word for word covered about the first 40,000 characters of each; the rest came back only as
a summary, and **nothing here rests on those summaries**.

| Ref | Work | What was read |
|---|---|---|
| [H19] | Hwangbo et al., "Learning agile and dynamic motor skills for legged robots", *Science Robotics* 4(26), eaau5872 (2019); arXiv [1901.08652](https://arxiv.org/abs/1901.08652) | Abstract, introduction and results, word for word. ANYmal's total mass is **not** in the text read |
| [L20] | Lee et al., "Learning quadrupedal locomotion over challenging terrain", *Science Robotics* 5(47), eabc5986 (2020); arXiv [2010.11251](https://arxiv.org/abs/2010.11251) | Section 2 (results) and Table 1, word for word. Figure values could not be read |
| [R21] | Rudin, Hoeller, Reist, Hutter, "Learning to walk in minutes using massively parallel deep reinforcement learning" (CoRL 2021); arXiv [2109.11978](https://arxiv.org/abs/2109.11978) | Sections 1–4.3, word for word. The appendix with the reward weights was not read |
| [K21] | Kumar, Fu, Pathak, Malik, "RMA: Rapid Motor Adaptation for Legged Robots" (RSS 2021); arXiv [2107.04034](https://arxiv.org/abs/2107.04034) | Sections I–V up to the metric list, and Table II's baseline rows, word for word. The supplementary with the metrics' formulas was not read |
| [G20] | Grimminger et al., "An Open Torque-Controlled Modular Robot Architecture for Legged Locomotion Research", *IEEE RA-L* (2020); arXiv [1910.00093](https://arxiv.org/abs/1910.00093) | Section II (the robot Solo), word for word |
| [A84] | R. McN. Alexander, "The gaits of bipedal and quadrupedal animals", *Int. J. Robotics Research* 3(2), 49–59 (1984), DOI [10.1177/027836498400300205](https://doi.org/10.1177/027836498400300205) | Crossref record and abstract only |

**Checked but not used for values:**
- Seok et al., "Design principles for energy-efficient legged locomotion and implementation on the MIT Cheetah
  robot", *IEEE/ASME Trans. Mechatronics* 20(3), 1117–1129 (2015). Only the bibliographic record was checked; the
  paper was not read.
- Margolis et al. (arXiv 2205.02824) and Margolis and Agrawal (arXiv 2212.03238) could not be read: one PDF was too
  large to fetch, and the other's text could not be extracted.

## Making robots of different sizes comparable

- **Dynamic similarity** [A84]: animals of different sizes move in a dynamically similar way when their Froude numbers
  *Fr* = *v*² / (*g h*) are equal. Here *v* is the speed and *h* the leg (hip) height. gal reports speeds as *Fr* next
  to m/s.
- **Impulses** are reported divided by *m* √(*g h*), and **step heights** by *h* or by the foot clearance. These
  scalings follow from the same similarity; they are gal's choice, not a source's.
- **erg** (the robot of the first comparison): mass 1.328 kg (model revision 3, erg's ablation record), hip height
  *h* = 0.151 m (`erg.walk.env.HIP_HEIGHT`). Its top forward command, 0.23 m/s, is *Fr* = 0.036.
- **Solo** [G20], an open robot of similar size: 2.2 kg, standing hip height about 0.24 m, joint torque up to 2.7 N·m.

## The measures

**How to read the reference values** (decided by the coordinator, 2027-01-01). Each reference value came from another
robot, with other actuators, another controller and other ground. It is **a scale, not a pass mark**. It tells the
reader where a number stands among published robots. It does not say that a result passes or fails.

Each is measured in simulation with the trained policy's mean action, over the evaluation seeds of the study. Each is
reported per set-up, and under the faults of the comparison where they apply.

| Id | Measure | Exact definition and test | Reference value: a scale, not a pass mark (robot; other actuators, controller and ground) |
|---|---|---|---|
| W1 | **Command tracking** | Commands redrawn every 2 s within the robot's ranges, for 30 s. The mean over time of \|*v*_xy − *c*_xy\| (m/s) and of \|ω_z − *c*_yaw\| (rad/s), in the heading frame. It is also reported as erg's test L1/L2: the share of commands whose 10 s mean is within 20 % (speed) or 30 % (turning) | ANYmal, the same 2 s / 30 s protocol: 0.143 m/s and 0.174 rad/s; a model-based controller 0.231 m/s and 0.278 rad/s [H19]. **Not scaled:** ANYmal's size was not in the text read, so this is a reference for the protocol, not for erg's numbers |
| W2 | **Falls** | A fall is a body other than a foot touching the ground, or a tilt above 60° (erg.walk's rule). Reported as the share of 20 s episodes with a fall, and the time to fall divided by the episode's length (*TTF*, 0–1) [K21] | ANYmal: "five minutes without a single failure" under command following and pushes [H19]; qualitative, no rate |
| W3 | **Push recovery** | While walking at a fixed command, a horizontal force on the torso for 0.1 s from each of 8 directions (every 45°). The impulse is raised in steps of 0.05 *m*√(*g h*). The measure is the largest impulse after which the robot does not fall within 3 s, per direction, and its minimum over the directions. Reported as N·s and divided by *m*√(*g h*) | **No measured reference found.** The sources read give pushes only as a training range: base velocity kicks up to ±1 m/s every 10 s for ANYmal C [R21]. For erg, a 1 m/s kick is 0.82 √(*g h*) |
| W4 | **Uneven ground** | erg's test ground: blocks from 0 to 2 cm (about a tenth of the leg length), laid out from a seed (erg's walking-targets record). Success = crossing the ground without a fall. Reported as the share of runs | ANYmal C: up to 0.2 m steps with "nearly 100 %" success; rough ground with 0.1 m variations in training [R21]. ANYmal: steps of 16.8 cm traversed, against a flat-ground foot clearance of 12.9–13.6 cm [L20], that is 1.2–1.3 times the foot clearance |
| W5 | **Slope** | An incline of *s* degrees, walking up and down at a fixed command, with *s* raised in steps of 2.5°. The largest *s* crossed without a fall on 4 of 5 runs | ANYmal C: the curriculum goes to 25°; beyond 25° the robots "are not able to climb anymore" [R21] |
| W6 | **Energy per distance** | Mechanical cost of transport, as [L20] defines it: Σ over the 12 actuators of [τ·θ̇]₊, divided by *m g v*, averaged over a run at a fixed command. *v* is the mean forward speed | ANYmal: 0.423 on moss (0.452 m/s), 0.692 on mud (0.338 m/s), 1.23 in vegetation (0.248 m/s); a baseline controller 0.625 and 0.931 [L20] |
| W7 | **Smoothness** | The mean over steps of ‖*a*_t − *a*_{t−1}‖² (the change of the joint targets; erg.walk's action-rate term), and the mean of ‖τ_t − τ_{t−1}‖² (the change of the joint torques; [K21]'s smoothness) | [K21] reports the torque-change measure for the A1 robot, but its unit is in a supplementary not read, so **no value is taken** |
| W8 | **Torque margin** | Per joint: the 95th percentile and the maximum of \|τ\| / τ_max over a run, and the share of steps with \|τ\| above 0.9 τ_max | ANYmal: mean torque 8.23 N·m against a maximum of 40 N·m (0.21 of the maximum) under command following; the maximum was reached only at the top speed, 1.5 m/s [H19] |
| W9 | **Standing still** | Zero command for 20 s after 2 s of walking. The drift of the torso in the plane (m) and in heading (rad), and the root-mean-square angular velocity of the torso (rad/s) | **No reference found** in the sources read |

## What erg's servos cannot be judged by

erg's joints are STS3215 position servos, modelled in MuJoCo as position actuators with a force limit (erg's servo
model). On such a robot:

- **W6 (energy)** gives the mechanical work only. The servo's electrical and gear losses are not in the model, so the
  mechanical cost of transport understates what the battery pays. Against ANYmal's *mechanical* cost of transport
  [L20] it is a fair comparison of mechanics, but it says little about running time. An electrical cost needs the
  servo's current, which the simulation does not give.
- **W7 (torque change)** is set mostly by the servo's own position loop, not by the policy, which sets only targets.
  The change of the targets is the part of W7 that measures the policy.
- **W8 (torque margin)** depends on the servo model's force limit, which comes from erg's bench fits. It is a margin
  against the model, to be checked on the bench.
- **W3 (push)** and **W5 (slope)** are limited by the servos' torque and speed. erg's top command is already near the
  servos' speed limit (erg's walking-targets record). A low value is then a limit of the actuators, not only of the
  control. This is reported with the value.

## How these are used

- In the architecture comparison (#51, #57), W1–W9 are reported for every set-up next to the comparison's measures.
  The comparison's Q remains erg's L1–L3, fixed from the task.
- With a reference value, a result is stated as, for example, "tracking error 0.05 m/s at *Fr* 0.036". The source's
  robot and conditions are named next to it, so the reader can judge how far the comparison carries.
- **Thresholds** for "good" or "poor" are not fixed here. They follow the rule of the measures record: they are
  proposed with reasons from the task or the hardware, and decided by the coordinator.
