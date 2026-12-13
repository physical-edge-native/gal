# The harness for gal's first comparison

Date: 2026-12-14. Issue: [#23](https://github.com/physical-edge-native/gal/issues/23). Written by an AI assistant
(Claude Code) in a scheduled night run. **Status: draft design record. Nothing is built before 2027-02-21.**

## Purpose

[`2026-12-10-first-comparison-gauss-forms.md`](2026-12-10-first-comparison-gauss-forms.md) fixes what gal's first
comparison counts and its pass conditions. [`2026-12-11-effect-study-definitions.md`](2026-12-11-effect-study-definitions.md)
fixes the shared measures and reporting rules. This record says how the harness that produces those numbers will be
built. The aim is to start at once after 2027-02-21, and to let gauss see what gal will read from its runs.

## What the harness does and does not do

- **Does:** reads gauss's run configurations and computes, for each form, measures C (computation), D (data sent),
  L (delay of one step, in steps) and G (a lower bound on GPU time) of the shared definitions. It also computes
  gal's theoretical metrics 1–3 (cut load, influence time, observation sets; research note 6.3–6.5). It writes them
  in one table with gauss's task results, which are copied unchanged with their commits.
- **Does not:** train, evaluate policies, or run the simulator. Task results stay gauss's. No GPU is used; G is
  a bound from counts only (maintainer's decision of 2026-12-13 on #2).

## Inputs

| Input | Source | Why |
|---|---|---|
| Run configuration | `config.json` of each gauss run (gauss `gauss/train.py` writes it: settings, versions, machine, commit) | the network shapes, the form, the base gait, the inputs actually used. Reading the configuration rather than gauss's documents avoids the kind of difference found in #21 |
| Form definitions | gauss's code at the commit named in the configuration: observation and action sizes, neighbours, message size | to rebuild the forms' shapes without importing trained weights |
| Task results | gauss's results record and run store, at pinned commits | copied as gauss's; gal adds no task numbers |
| GPU figures for G | published peak arithmetic rate and memory bandwidth of two or three GPUs, with sources and the date checked | for the roofline lower bound. Not yet obtained: the manufacturer's site could not be reached from the cloud session (research note 6.1) |

gauss is used at a pinned commit, fetched read-only. gal does not depend on gauss's package for counting. It
re-derives shapes from the configuration so that the two counts are independent.

## What it computes, and the two methods for each count

| Quantity | First method | Second method (must agree exactly) |
|---|---|---|
| Multiply-adds and parameters per controller, per robot step, and in the three columns of measure C (total / central part / largest edge device) | from the layer shapes, as in the hand counts of the first-comparison record | build the same network in PyTorch with random weights and count with `torch.utils.flop_counter.FlopCounterMode` and `numel()` |
| The classical part (the base gait) | gauss's declared operation counts per leg | counted from gauss's base-gait code by an operation counter in the harness *(method to be chosen when built)* |
| Data sent per step (D) and cut load | from the communication graph (neighbours, message size) | by running one simulated exchange of the message layout and counting the values sent |
| Influence time (L, metric 2) | graph diameter × (1 + extra delay) | breadth-first search on the graph |
| Observation sets (metric 3) | listed from the form's definition | derived from the observation layout in the configuration |
| GPU lower bound (G) | `max(FLOPs / peak rate, bytes / bandwidth)` | none; reported as a bound with its inputs |

## Output

- One table per comparison, as in the definitions' section 4: every set-up and every applicable measure, with
  each value marked *counted*, *bound* or *copied from gauss*, and the commits and the machine.
- A machine-readable file of the same values, so that a later run can be checked against it.
- The hand counts of the first-comparison record are pass condition 1. The harness checks itself against them in
  its tests.

## Running in CI

- On Linux, macOS and Windows, on CPUs only, from `scripts/ci-check.sh`.
- No network during tests. The gauss configurations and the shapes needed are committed as small test fixtures,
  copied from runs at pinned commits.
- Expected to take seconds: counting needs no simulation and no training. The time limit is fixed in the first
  implementation issue.
- Repeated runs give identical output on one machine. Whether output must also be identical across the three
  systems is decided in the first implementation issue (CLAUDE.md, design premises). Integer counts are expected
  to be identical everywhere.

## Language and dependencies (to be decided when building)

Python, because gauss and the counting cross-check use PyTorch. Dependencies would be PyTorch (CPU) and NumPy,
managed with `uv` as in the other repositories. Adding them is part of the first implementation issue.

## Open

- Which gauss runs, and which reading points of the shared definitions, the first table shows.
- The second method for the base gait's operation count.
- The GPU figures for G, once the manufacturers' datasheets can be read.
- Byte counts of messages depend on the encoding on a device, which gauss does not fix. Values are counted, and
  bytes are given at a stated encoding.
