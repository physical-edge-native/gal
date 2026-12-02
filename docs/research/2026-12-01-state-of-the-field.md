# State of the field and theoretical metrics for comparing architectures

Date: 2026-12-01. Issue: [#2](https://github.com/physical-edge-native/gal/issues/2). Written by an AI assistant
(Claude Code). **Status: outline only.** Scheduled runs fill in one section at a time, each as a pull request
linked to issue #2. Sources are cited only as far as they were checked; anything taken from an abstract or a
secondary source is marked *(not checked)*.

## 1. Purpose and scope

gal asks: on a given robot-control task, what does each model architecture gain and lose, by measurement and
by theory? (Narrowed to robot control on 2026-12-02, pena-meta
`decisions/2026-12-02-evaluation-repositories-and-erg-comparison.md`. Field-prediction models and perception
models are evaluated in sister repositories; where a controller uses their outputs, gal takes them as given
inputs.) This note (a) surveys existing benchmarks so that gal
adds what they leave out, (b) defines measured and theoretical metrics, and (c) proposes the first comparison
to build after 2027-02-21. It does not rank architectures, PENA's included.

## 2. Architectures in scope

To be checked and narrowed. For each: what it is, where it is claimed to help, typical published results.

- 2.1 One central network (multilayer perceptron, Transformer)
- 2.2 Split control with messages between neighbouring parts (as in PENA, gauss and erg)
- 2.3 Graph neural networks over the body's structure
- 2.4 Hierarchical controllers
- 2.5 The physical body as a reservoir (as in poise)
- 2.6 External models brought in through a common interface (for example ONNX or a policy API)

## 3. Tasks in scope

Locomotion, manipulation and whole-body control; each at several body sizes.
For each: candidate simulated tasks that run on a CPU, and which architectures they can be posed for.

## 4. Existing benchmarks and what they measure

To be written. For each benchmark or suite: tasks, architectures it was used with, metrics reported,
compute needed, whether a small CPU-only version exists, and what it leaves out for gal's question
(for example communication between parts, unit failure, or transfer across body sizes).

## 5. Measured metrics

Definitions, units, and how other work reports them.

1. Task performance, and the data and compute that training needs
2. Inference cost on the target hardware: operations, memory, latency (microcontrollers through dyne's benchmarks)
3. Communication: bytes per step; tolerance of delay and loss
4. Robustness: a unit failing, leaving and rejoining
5. Transfer to other bodies and sizes; energy where it can be measured

## 6. Theoretical metrics (to design)

For each: definition, assumptions, how to compute it on a small example, and which measured metric it
should predict.

1. Information that must cross a cut between parts in each control step
2. How far influence travels in one step, compared with the control rate
3. What each part can observe and control using only its neighbours' values
4. Error bounds when learned and classical parts are mixed
5. How cost grows with the size of the body

## 7. Gaps gal should fill

To be written after sections 4 to 6.

## 8. Proposed first comparison (for after 2027-02-21)

Two architectures, one task, CPU only, small enough to run in CI. Metrics and pass conditions are fixed
here before any measurement.

## 9. Open questions

Questions for the coordinator (level 1) or the maintainer (level 2), each with options and a recommendation.

## References

None yet.
