# State of the field and theoretical metrics for comparing architectures

Date: 2026-12-01. Issue: [#2](https://github.com/physical-edge-native/gal/issues/2). Written by an AI assistant
(Claude Code). **Status: outline, with GPU consumption (5.1, 6.1) drafted on 2026-12-03.** Scheduled runs fill in one section at a time, each as a pull request
linked to issue #2. Sources are cited only as far as they were checked; anything taken from an abstract or a
secondary source is marked *(not checked)*.

## 1. Purpose and scope

gal asks: on a given task, what does each model architecture for physical AI (robot control and physical
sensing) gain and lose, by measurement and by theory? This note (a) surveys existing benchmarks so that gal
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

Locomotion, manipulation, whole-body control, field sensing and estimation; each at several body sizes.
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
6. GPU consumption: time, memory and energy, for inference and for training. No GPU is available to gal
   now, so this is counted on a CPU where it does not depend on the hardware (5.1) and bounded by theory
   where it does (6.1)

### 5.1 What can be counted exactly on a CPU

Added 2026-12-03 at the maintainer's request on issue #2. These quantities depend only on the network, the
batch size and the numeric format, not on the machine, so a CPU run gives the same numbers a GPU run would:

| Quantity | How it is counted | Check |
|---|---|---|
| Parameters | sum of weight and bias sizes | analytic |
| Floating-point operations (FLOPs) per inference and per training step | analytically from layer sizes, a multiply-add counted as 2 FLOPs | cross-checked with PyTorch's `torch.utils.flop_counter.FlopCounterMode`, which also counts a matrix multiplication as 2·m·n·k and gives bias additions and elementwise operations such as ReLU zero FLOPs; those are counted separately |
| Activation memory | values kept per sample for the backward pass, times batch size | analytic |
| Bytes moved between memory and compute | weights read once per kernel, plus inputs, outputs and intermediate values, under a stated assumption about which kernels are fused | analytic, two cases: fused and unfused |
| Number of separate kernels (operations launched) per step | from the list of operations in one step | from a trace of the operations |
| Environment steps needed for training | from the training runs (gauss, erg) | logged |

For robot learning the simulator can cost more than the network. Both are counted: network FLOPs and bytes per
step, and simulator steps per training run (with their CPU time measured, since a simulator's cost is not
captured by FLOPs).

## 6. Theoretical metrics (to design)

For each: definition, assumptions, how to compute it on a small example, and which measured metric it
should predict.

1. Information that must cross a cut between parts in each control step
2. How far influence travels in one step, compared with the control rate
3. What each part can observe and control using only its neighbours' values
4. Error bounds when learned and classical parts are mixed
5. How cost grows with the size of the body
6. Bounds on GPU time, memory and energy from the counts in 5.1 (6.1)

### 6.1 Bounding GPU consumption without a GPU

Added 2026-12-03 at the maintainer's request on issue #2. The aim is a lower bound for every architecture
and an upper bound only where one can be justified; everything else is labelled an estimate. No architecture
is assumed to save GPU time; the bounds are reported as they come out, including where split control needs
more.

**Notation.** For one step (one inference or one training update) at batch size *B*: *F* FLOPs, *Q* bytes
moved between the GPU's main memory and its compute units, *K* kernels launched. For a GPU: *P* its published
peak arithmetic rate for the numeric format used, *W* its published peak memory bandwidth, *M* its memory size.

**Lower bound on time (roofline model).** No step can run faster than its arithmetic at peak rate or its
memory traffic at peak bandwidth:

  *t* ≥ max(*F* / *P*, *Q* / *W*).

This is the roofline model of Williams, Waterman and Patterson (2009). The ratio *F*/*Q* (arithmetic
intensity) against the GPU's ridge point *P*/*W* tells which term binds. The bound holds for any
implementation, but it is loose for small networks, because it ignores kernel launch time and the time to
fill the GPU.

**Lower bound on memory.** Parameters, plus optimizer state when training, plus activations kept for the
backward pass at batch *B*, must fit in *M*; the smallest *M* that holds them is a lower bound on the memory
needed. Memory is not consumed in proportion to time, so it is reported separately.

**Upper bound on time, only under stated conditions.** An upper bound needs facts the datasheets do not give:
the slowest launch time per kernel *τ*, and the lowest fraction *η* of peak rate and *β* of peak bandwidth the
kernels reach. With those measured,

  *t* ≤ *K τ* + *F* / (*η P*) + *Q* / (*β W*)

holds for kernels that run one after another (no overlap makes it larger). Until *τ*, *η* and *β* are measured
on a real GPU, this expression is an **estimate**, not a bound, and is labelled so.

**Energy.** A datasheet gives a maximum board power *P*max (thermal design power), not idle or per-operation
energy. Hence:
- *upper bound*: *E* ≤ *P*max × *t*upper, valid only where *t*upper is a real bound and the board stays within
  its power limit (power limits can be configured, and short excursions above them are possible; not checked);
- *lower bound*: none from datasheets alone. *E* ≥ *P*idle × *t*lower holds once idle power is measured on the
  GPU in question. Per-byte and per-operation energy figures from the literature (for example Horowitz, 2014,
  for a 45 nm process) are references for orders of magnitude only, not bounds for a current GPU.

**Small networks on GPUs.** Per-part networks are small. erg's per-leg actor is 67 → 48 → 48 → 8 (ReLU), 6,008
parameters; its central actor is 75 → 48 → 48 → 16, 6,784 parameters (erg `docs/design/2026-11-26-training.md`,
commit `3bbd1c3`; the four legs share one policy). Counted from these sizes (multiply-add = 2 FLOPs, biases and
ReLU not counted):

| | Multiply-adds per robot step | FLOPs per robot step | Weights (32-bit floats) |
|---|---|---|---|
| Per-leg actor, four legs | 4 × 5,904 = 23,616 | 47,232 | 24,032 bytes (shared by the four legs) |
| Central actor | 6,672 | 13,344 | 27,136 bytes |

So split control here needs about 3.5 times the arithmetic of the central policy per robot step, because each
leg reads the whole hidden width. Both are tiny for a GPU: at batch 1 the arithmetic intensity is about
0.5 FLOP per byte (the weights dominate *Q*), far below the ridge point of any current data-centre GPU, and
the step is bound by memory traffic and, in practice, by kernel launches (*K* = 5 unfused kernels per forward
pass: three matrix multiplications and two ReLUs).

Batching changes this. With *R* rows (legs × environments × robots) sharing one set of weights, *F* grows as
*R* and the weight traffic does not:
- inputs and outputs only (fully fused): *Q* ≈ 24,032 + 300 *R* bytes, so *F*/*Q* rises towards
  11,808 / 300 ≈ 39 FLOP per byte;
- unfused (each hidden layer written to and read from memory): *Q* ≈ 24,032 + 1,068 *R* bytes, so *F*/*Q*
  rises only towards about 11 FLOP per byte.

Per-leg policies batch naturally across the legs of one robot (*R* = 4 at batch 1), which the central policy
cannot; across many simulated robots in training, both batch. Whether either reaches the compute-bound side of
the roofline depends on the GPU's ridge point and on fusion, and is to be worked out per GPU.

**Representative GPUs.** The bounds are to be tabulated for two or three GPUs from their published
datasheets: a data-centre GPU, a desktop GPU and an embedded GPU module of the kind carried on robots. The
datasheets could not be fetched in this run (the manufacturer's website was not reachable from the cloud
session on 2026-12-03), so no figures are given yet; none are filled in from memory.

**Training.** A training update costs a forward pass, a backward pass (commonly taken as about twice the
forward FLOPs; to be counted, not assumed) and the optimizer update, for actor and critic. erg trains its
actors with a shared 128 × 128 critic, which is larger than either actor and is counted with them. Simulator
steps are counted separately (5.1).

**Checking the theory later.** The lower bounds can be tested, and *τ*, *η*, *β* and idle power measured, in
a short calibration on a real GPU (proposal in section 9).

## 7. Gaps gal should fill

To be written after sections 4 to 6.

## 8. Proposed first comparison (for after 2027-02-21)

Two architectures, one task, CPU only, small enough to run in CI. Metrics and pass conditions are fixed
here before any measurement.

## 9. Open questions

Questions for the coordinator (level 1) or the maintainer (level 2), each with options and a recommendation.

1. **A short calibration on a real GPU (level 2: it costs money).** Rent one cloud GPU for about three hours
   to measure kernel launch time, reached bandwidth and arithmetic rate for erg's two actors at batch sizes
   from 1 to about 65,000 rows, and power when idle and under load, so that 6.1's estimates become bounds.
   Options: (a) after 2027-02-21, when the first CPU harness exists and the scripts can be reused;
   (b) earlier, as a standalone script; (c) not at all, keeping only lower bounds and labelled estimates.
   **Recommendation: (a)**, because gal does no implementation before 2027-02-21 and the harness gives the
   same networks for free. The price is to be quoted from the provider at the time; spending is recorded
   outside the public repository.

## References

Checked on 2026-12-03 unless marked otherwise.

- S. Williams, A. Waterman, D. Patterson, "Roofline: an insightful visual performance model for multicore
  architectures", *Communications of the ACM* 52(4), 65–76 (2009), DOI
  [10.1145/1498765.1498785](https://doi.org/10.1145/1498765.1498785). Bibliographic details checked with
  Crossref; the model is used here in its basic form (time bounded by peak rate and peak bandwidth).
- M. Horowitz, "1.1 Computing's energy problem (and what we can do about it)", *2014 IEEE International
  Solid-State Circuits Conference Digest of Technical Papers (ISSCC)*, 10–14 (2014), DOI
  [10.1109/ISSCC.2014.6757323](https://doi.org/10.1109/ISSCC.2014.6757323). Bibliographic details checked with
  Crossref; its energy figures were not read in this run and none are quoted.
- erg, `docs/design/2026-11-26-training.md` at commit `3bbd1c3`: actor and critic sizes (read in full).
- PyTorch, `torch/utils/flop_counter.py` on the `main` branch,
  <https://github.com/pytorch/pytorch/blob/main/torch/utils/flop_counter.py>: the counting conventions above
  (matrix multiplication 2·m·n·k; operators without a registered formula add zero FLOPs). Read from the source,
  about the first four fifths of the file; the documentation site could not be reached from the cloud session.
