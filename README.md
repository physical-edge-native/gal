# gal

On a given robot-control task, what does each model architecture gain and lose, by measurement and by
theory? Part of the
[Physical-Edge Native Architecture](https://physical-edge-native.github.io/) project (PENA).

**Status: just started: research and design until February 2027.**

## The question

Robots can be controlled by very different model architectures: one central network,
controllers split over the body that exchange values only with their neighbours (as PENA does), graph neural
networks over the body, hierarchical controllers, or a physical body used as part of the computation. Each
gains something and loses something, and which one suits a task depends on the task. gal looks at robot
control: locomotion, manipulation and whole-body control.

Models that perceive the state of a space, and models that predict physical fields (such as heat or air flow),
are evaluated in sister repositories of the project, not here. Where a controller uses their outputs, gal takes
those outputs as given inputs.

gal aims to make those gains and losses visible for a given task, in two ways:

- **by measurement**: task performance, data and compute needed for training, inference cost (including what
  can be counted on a CPU and bounded for a GPU), communication, robustness when a part fails, and transfer to
  other bodies;
- **by theory**: for example, how much information must cross a cut between parts in each control step, or how
  cost grows with the size of the body.

gal does not claim that any architecture, PENA's included, is best. The measured and derived differences are
the result.

## Plan

1. December 2026 to January 2027: a research note on the state of the field (existing benchmarks and what they
   leave out) and the design of theoretical metrics, in [`docs/research/`](docs/research/).
2. After 2027-02-21: a small harness, runnable on a CPU, that compares two architectures on one task. Small
   CPU-only versions of every benchmark will run in CI; GPU runs will be optional and their cost recorded.

Its first user is [gauss](https://github.com/physical-edge-native/gauss), which compares split and central
control on simulated robots. The decisions that started gal and set its scope:
[pena-meta `decisions/2026-12-01-gal-architecture-evaluation.md`](https://github.com/physical-edge-native/pena-meta/blob/main/decisions/2026-12-01-gal-architecture-evaluation.md)
and
[`decisions/2026-12-02-evaluation-repositories-and-erg-comparison.md`](https://github.com/physical-edge-native/pena-meta/blob/main/decisions/2026-12-02-evaluation-repositories-and-erg-comparison.md).

This README was written by an AI assistant (Claude Code) for the maintainer.

## License

Licensed under either of

- Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE))
- MIT license ([LICENSE-MIT](LICENSE-MIT))

at your option.
