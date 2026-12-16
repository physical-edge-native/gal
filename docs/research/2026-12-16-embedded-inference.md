# Measuring inference on small devices: what exists, and what gal can use

Date: 2026-12-16. Issue: [#2](https://github.com/physical-edge-native/gal/issues/2). Written by an AI assistant
(Claude Code) in a scheduled night run. **Status: first pass.** It is kept as its own note so that it does not
collide with open edits to the state-of-the-field note. Its findings are summarised in that note's
section 4.6 (since 2026-12-17); this note keeps the details.

## Why

The shared definitions for the effect studies ([`../design/2026-12-11-effect-study-definitions.md`](../design/2026-12-11-effect-study-definitions.md))
report computation per device in three columns, the last being "the largest edge device", to show whether a
set-up fits a small device such as the ESP32. gal's counts are machine-independent (operations, parameters,
bytes). This note asks two questions. What do existing benchmarks measure on such devices? And what has PENA
already measured that links gal's counts to time on a device?

## Benchmarks for inference on small devices

| Work | What it benchmarks (from the abstract) | Metrics | Relation to gal *(our reading)* |
|---|---|---|---|
| Banbury et al. (22 authors), "MLPerf Tiny Benchmark" (2021) | Four tasks for ultra-low-power machine-learning systems: keyword spotting, visual wake words, image classification, anomaly detection | accuracy, latency and energy of inference | A standard way to report latency and energy per inference on small hardware. None of its tasks is robot control, so its models are not gal's. Its reporting form (accuracy next to latency and energy) is what gal's measure C needs on a device. Which hardware classes it covers was not checked; the abstract does not name them |
| Banbury et al. (17 authors), "Benchmarking TinyML Systems: Challenges and Direction" (2020) | A position paper on the challenges of a fair hardware benchmark for such systems, and the selection of the four tasks above | none measured | Background for why fair benchmarking on small devices is hard; no numbers |

Only the abstract pages were read; full texts are to be read before any detail is used.

## What PENA has already measured

dyne has timed erg's per-leg policy in its learned-solver component (`mlp-actor`, run as WebAssembly). The
measurement was **on a PC, not on an ESP32** (dyne `docs/research/2026-12-10-wamr-fast-interpreter.md`, commit
`5ce6a21`; the note says so in its first lines):

| Build of `mlp-actor` | WAMR classic interpreter | WAMR fast interpreter |
|---|---|---|
| main | 427 µs per inference | 191 µs |
| with dyne#298's faster weight loop | 129 µs | 52 µs |

erg plans to measure the same policy on its ESP32-S3 boards at its bench (erg
`docs/design/2026-11-26-leg-firmware.md`). Its pass condition, stated in advance, is that the control loop's total
time stays under 20 ms and that the outputs are bit-exact with the PC.

*For gal (our reading).*

- These PC timings cannot be turned into device time without a measurement on the device. The ESP32 runs
  double-precision arithmetic in software (erg `docs/design/2026-11-24-robot-and-comparison.md`). The fast
  interpreter has not yet been confirmed to load on the device (dyne's note, section 1).
- Once erg's bench gives the policy's time on the ESP32-S3, gal can state a per-device rate for one network
  shape (multiply-adds per second at that shape). The "largest edge device" column can then carry a time beside
  its counts. That time is marked as measured for that shape only, and as an estimate for other shapes.
- dyne's energy measurement on the ESP32 (pena-meta `decisions/2026-12-11-effect-studies-first-comparisons.md`,
  item 3) would do the same for energy (measure E).

## What is still missing

- Benchmarks of **control** policies on small devices: none found in this first pass.
- The full texts of the two MLPerf Tiny papers.
- Device timings for erg's policy, which wait for erg's bench.
