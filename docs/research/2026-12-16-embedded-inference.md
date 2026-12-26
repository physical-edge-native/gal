# Measuring inference on small devices: what exists, and what gal can use

Date: 2026-12-16. Issue: [#2](https://github.com/physical-edge-native/gal/issues/2). Written by an AI assistant
(Claude Code) in a scheduled night run. **Status: first pass, with a second pass on control policies (2026-12-25).** It is kept as its own note so that it does not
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

## Control policies measured on small devices

Second pass, 2026-12-25. Found by an arXiv search for neural-network controllers on microcontrollers. Only the
abstract pages were read. These are single works that report their own measurements, not benchmarks.

| Work | What runs on the device (from the abstract) | Measured on the device | Relation to gal *(our reading)* |
|---|---|---|---|
| Cao, Curcio, Ottaviano, Caccamo, "Micro Neural Policies for Safe Real-Time Robotic Control", arXiv [2610.08541](https://arxiv.org/abs/2610.08541) (2026) | Small neural policies found by an evolution strategy with statistical model checking, for cart-pole and a quadrotor, at several control rates and network shapes; transferred to the physical systems | Memory of 0.5–7.5 kB; real-time inference with under 25 ns of jitter; the chip idle over 97 % of the time. The microcontroller is not named in the abstract | The closest to gal's measure C on a device: policy size, timing and spare time, over several network shapes |
| El Filali, Feng, Gao, Gu, "Spiking Neural Network Control of a Flapping-Wing Robot on Resource-Constrained Hardware", arXiv [2605.19430](https://arxiv.org/abs/2605.19430) (2026, v3; full text read, below) | Two spiking networks on an **ESP32-S3**: one estimates the state, one modulates a central pattern generator that drives the wings; trained by imitation | Inference latency 680 µs against 1,059 µs for a conventional network, and inference-induced power 0.027 W against 0.033 W | A measured comparison of two network kinds for the same controller on the ESP32-S3, the chip erg uses. The controller is hierarchical, with a classical pattern generator under the learned part |
| Roy et al. (5 authors), "TinyNav: End-to-End TinyML for Real-Time Autonomous Navigation on Microcontrollers", arXiv [2603.11071](https://arxiv.org/abs/2603.11071) (2026; presented at an undergraduate conference according to the arXiv comments) | A quantized 2D convolutional network of 23,000 parameters on an **ESP32**, mapping 20 depth frames to steering and throttle | 30 ms per inference | One more point of network size against time on an ESP32. A perception-to-action network rather than a joint controller |

*First observation (our reading, from abstracts only).* Device timings for learned controllers exist, but each
work uses its own task, network and device, and none compares central and split structures. They can give gal
reference points for the "largest edge device" column of measure C. They do not replace a measurement of gal's
own network shapes on erg's bench.

**El Filali et al. (2026) from the full text** (arXiv v3, 15 pages, read on 2026-12-27 as text extracted from the
PDF; section and appendix letters are the paper's):

- *Robot and chip* (sections 3–4). A 26 g butterfly-like flapping robot with an **ESP32-S3** (240 MHz dual core,
  512 KB on-chip SRAM) and an inertial unit. The paper contrasts it with earlier work on a 600 MHz Cortex-M7.
- *Networks* (section 4, Appendix D).
  - State estimation: a 150-neuron feedforward spiking layer, a 150-neuron recurrent spiking layer and a linear
    readout of three outputs.
  - Control: one recurrent spiking layer of 130 neurons and a linear readout. It outputs pitch and yaw offsets to
    a central pattern generator that keeps the wings flapping at a set rhythm.
  - Baseline: recurrent networks with ReLU of the **same sizes**, with the same inputs, outputs and training. The
    authors call it "unoptimized dense-float". All networks use 32-bit floating-point parameters.
- *Timing* (section 5, Fig. 5, Appendix E). One inference per 100 Hz interrupt from the inertial unit, so each step
  has a 10 ms budget. The event-driven spiking implementation takes 680 µs against 1,059 µs for the baseline. A
  spiking network implemented densely performs only about as well as the baseline, because the chip has no
  event-driven hardware. With SIMD instructions, the baseline and the dense spiking network gain more than the
  event-driven one, but remain slower.
- *Power.* 0.027 W against 0.033 W is the power **added by inference**, shown above the board's baseline power
  (Fig. 5). It is not the whole board's power.
- *Memory* (Table 2). Each implementation needs about 250–275 KiB of flash arrays and resident RAM. The spiking
  networks are slightly larger, because they also store neuron states.
- *Limits stated by the authors* (section 6). There is no comparison yet with vector-optimised or quantized
  baselines.

*For gal (our reading).*
- This is a measured example of the "largest edge device" column of measure C. The same controller in two
  network kinds, equal in size, on the chip erg uses, with time per step and power added by inference.
- It shows how much the implementation matters on one chip: a dense spiking network and an event-driven one have
  the same parameters but different times. Measure C on a device must therefore state the implementation along
  with the network shape.
- The comparison is of neuron models in a central controller, not of central against split structures.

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

- Benchmarks of **control** policies on small devices: none found. Three single works with device timings are
  listed above; El Filali et al. read in full, the other two from their abstracts only.
- The full texts of the two MLPerf Tiny papers.
- Device timings for erg's policy, which wait for erg's bench.
