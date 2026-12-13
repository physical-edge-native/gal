# First comparison: gauss's quadruped forms with gal's metrics

Date: 2026-12-10. Issue: [#14](https://github.com/physical-edge-native/gal/issues/14). Written by an AI
assistant (Claude Code) in a scheduled night run. **Status: draft design record.** Nothing here is built before
2027-02-21. The metrics and pass conditions below are fixed before any measurement.

## Why this comparison

The research note ([`../research/2026-12-01-state-of-the-field.md`](../research/2026-12-01-state-of-the-field.md),
section 8) proposed three options for gal's first comparison. The coordinator chose **(a) first**, then (b), with
(c) waiting for erg (level 1, issue #2, comment of 2026-12-08). (a) applies gal's counts, GPU bounds and
theoretical metrics to the two forms that gauss, gal's first user, already trains at erg's size. gal does not
train them again: it takes gauss's task results at a pinned commit.

## Inputs, pinned

| Input | Where | Commit | Note |
|---|---|---|---|
| The two forms (observations, actions, networks, message exchange) | gauss `gauss/env.py`, `gauss/train.py` | `10d835f` (2026-12-06) | read for this record |
| erg's robot model used by gauss | gauss `gauss/models.py` (`Source` for `erg`) | erg `7c2f070c554eb8df5da7c2c8f750ce30692f81b0` | the merge of erg#67 (body layout L1), also listed in pena-meta `contracts.md`. The coordinator noted that the weekly check of 2026-12-07 (pena-meta#56) found gauss's erg-size results still use erg's body of 2026-11-29. Any result gal reports names this commit |
| Task results (quality reached, environment steps) | gauss `docs/records/2026-12-13-effect-study-control-results.md` and its run store `stage1-runs` | gauss code `c3dd4cd`, `205fc64`, `928bcba` (as that record lists); erg `7c2f070` | **updated 2026-12-14 (#21)**: gauss's control effect study (gauss#66). gal reports these results as gauss's, with gauss's commits. See "Update of 2026-12-14" below |

If gauss moves its erg pin, or changes a form, gal's inputs move only through a new issue. On 2026-12-13 gauss
moved its pin to erg `a8655b5` (pena-meta `contracts.md`, gauss#74). The effect study's results stay tied to
`7c2f070` (coordinator's decision on gauss#74), so gal's comparison does too, until gauss re-runs it.

## The two architectures, as gauss defines them

Both forms control erg's 12-joint quadruped at a 20 ms control step.

| | Central | Split, neighbours only |
|---|---|---|
| Controllers on the robot | one | four, one per leg, the same network shared by the legs |
| Observation of one controller | 61 values: base angular velocity, gravity direction, command (3 each), joint positions, velocities and loads, previous action (12 each), foot contact (4) | 36 values (`LEG_OBS`): own joints (12), own foot contact, base angular velocity, gravity direction and command (10), leg identifier (4), two neighbours' messages (2 × 5) |
| Action | 12 joint targets | 7 per leg (`LEG_ACT`): 3 joint targets and 4 learned message values |
| Network | multilayer perceptron, hidden 256, 128, 64, ELU | multilayer perceptron, hidden *w* × *w*, ELU; *w* is being searched in gauss (16 did not reach the quality bound; 32 is the next) |
| Messages | none | each step, each leg sends its foot contact and 4 learned values to the leg at the same end and the leg on the same side (a ring); they arrive one step later, plus any extra delay |

The central observation's 61 values are from gauss's module text (57 values plus 4 foot-contact values, which the
erg-size runs switch on). The critic is used only in training and is counted separately.

## Metrics

From the research note, sections 5.1, 6.1 and 6.3–6.5:

1. Counts that do not depend on the machine (5.1): parameters, multiply-adds and FLOPs per controller and per robot
   step, bytes of weights, number of kernels per forward pass, environment steps to the quality bound.
2. GPU bounds (6.1): lower bounds on time from the counts and published GPU figures; upper bounds only where the
   needed measurements exist. Added only after item 1 passes, as the coordinator asked.
3. Cut load (6.3), influence time (6.4) and observation sets (6.5).
4. Task results from gauss, unchanged.

## Hand counts (to be matched by the harness)

Multiply-adds count each weight once; biases and ELU are not counted (as gauss's `mlp_size` does). FLOPs are
2 × multiply-adds.

| | Multiply-adds per controller | Per robot step | FLOPs per robot step | Parameters per controller | Bytes of 32-bit weights |
|---|---|---|---|---|---|
| Central (61 → 256 → 128 → 64 → 12) | 57,344 | 57,344 | 114,688 | 57,804 | 231,216 |
| Split, *w* = 16 (36 → 16 → 16 → 7) | 944 | 3,776 | 7,552 | 983 | 3,932 (shared) |
| Split, *w* = 32 | 2,400 | 9,600 | 19,200 | 2,471 | 9,884 (shared) |
| Split, *w* = 48 | 4,368 | 17,472 | 34,944 | 4,471 | 17,884 (shared) |
| Split, *w* = 64 | 6,848 | 27,392 | 54,784 | 6,983 | 27,932 (shared) |

The general form for the split controller is *w*² + 43*w* multiply-adds and *w*² + 45*w* + 7 parameters. The central
figures equal those in gauss's record of 2026-12-04 (57,344 multiply-adds, 57,804 parameters); the split figures
for *w* = 16 equal gauss's (944 and 983).

Communication of the split form, counted from the definition above:

- Cut load across the front pair and the hind pair: 2 links, each used in both directions, so 4 messages of
  5 values = **20 values per step**. Bytes depend on the encoding, which is left open; with 32-bit values,
  80 bytes per step.
- Influence time: the ring's diameter is 2 links, so 2 steps (40 ms) without extra delay.
- Observation set of one leg: its own sensors and the two neighbours' contact and learned values, one step old.
  Nothing from the diagonal leg except through learned values, at least two steps old.

**Correction for the research note.** Section 8 of the note lists hand counts for (a) that are erg's actors
(48 × 48, ReLU; for example 47,232 against 13,344 FLOPs per robot step), not gauss's forms. For gauss's forms the
counts are those above. The note is to be corrected on #2 in a follow-up pull request.

## Update of 2026-12-14: the forms as gauss's effect study ran them (#21)

gauss's control effect study (gauss#66) changed three things against the forms above. Read from gauss `gauss/env.py`,
`gauss/train.py` and `gauss/gait.py` at gauss `94f93ec` (2026-12-13) and from the study's records. The commits that
produced the runs (`c3dd4cd`, `205fc64`, `928bcba`) were not checked out for this record.

1. **A base gait for both forms** (gauss `docs/design/2026-12-11-effect-study-control.md`, "The base gait"). This is
   a fixed trot whose joint targets each policy corrects. It is a classical part, declared and counted in C. gauss
   counts it as 6 transcendental-function evaluations and 8 multiplications per leg per step
   (`gait.OPERATIONS_PER_LEG`), so 24 and 32 per robot step.
2. **The gait clock as input.** With the base gait on, gauss's code also appends the gait clock (the sine and
   cosine of the gait's phase, 2 values) to the whole-body observation and to every leg's observation
   (`env.py`: `n_clock = 2` when `base_gait` is set). The inputs become **63** for the central form and **38** per
   leg.
3. **The widths run:** split 32 × 32 and 64 × 64 per leg; central 256-128-64 and 512-256-128.

Hand counts for the forms as run (same rules as above; FLOPs = 2 × multiply-adds; the base gait not included):

| | Multiply-adds per controller | Per robot step | Parameters per controller | Bytes of 32-bit weights |
|---|---|---|---|---|
| Central 63 → 256 → 128 → 64 → 12 | 57,856 | 57,856 | 58,316 | 233,264 |
| Central 63 → 512 → 256 → 128 → 12 | 197,632 | 197,632 | 198,540 | 794,160 |
| Split 38 → 32 → 32 → 7 | 2,464 | 9,856 | 2,535 | 10,140 (shared) |
| Split 38 → 64 → 64 → 7 | 6,976 | 27,904 | 7,111 | 28,444 (shared) |

The general form for the split controller with the clock is *w*² + 45*w* multiply-adds and *w*² + 47*w* + 7
parameters.

**A difference to report to gauss (through the coordinator).** gauss's study records give the split widths as
2,471 and 6,983 parameters per leg (results record, item 4), and give the inputs as 36 per leg and 61 for the
central form (design record, "Inputs"). Those are the counts **without** the gait clock. If the clock is in the
inputs of the runs, as gauss's code at `94f93ec` does with the base gait, the counts are 2,535 and 7,111 per leg,
and 63 inputs for the central form. Both sizes are within `mlp-actor`'s limit of 8,192 parameters, so gauss's
conclusion on that limit does not change. gauss's tests compare the counts with PyTorch's, so the code's counts
are likely the ones used for the results' "equal computation" points. Which counts the runs used is for gauss to
confirm. gal does not change gauss.

Communication is unchanged: the gait clock is computed on each device and is not sent. Each message still carries
5 values, and 20 values per step cross the front/hind cut.

## Pass conditions, fixed now

These concern the harness, not which form does better.

1. The harness's counts equal the hand counts above, exactly, for every width gauss reports (since 2026-12-14,
   the table of the forms as run, including the gait clock where gauss's runs had it).
2. Each count is cross-checked by a second method: gauss's `mlp_size`, and PyTorch's FLOP counter, which counts a
   matrix multiplication as 2·*m*·*n*·*k* (research note, 5.1). The methods agree exactly.
3. Repeated runs on one machine give bit-identical outputs. Whether outputs must also be identical across operating
   systems is decided in the first implementation issue.
4. The check runs in CI on Linux, macOS and Windows, on CPUs only, in a time fixed in that issue.
5. Both forms are reported in the same table, with gauss's task results and commits, whichever form comes out
   ahead on each metric. No claim that either form is better overall.

## Open

- The split width gauss settles on; the table above covers the widths gauss's search can reach up to 64 (the
  search can go to 256).
- The encoding of message values for byte counts.
- Which gauss runs to cite, once finished.
- Kernel counts per forward pass depend on the implementation (with or without fused operations) and are counted
  in the harness, not here.
