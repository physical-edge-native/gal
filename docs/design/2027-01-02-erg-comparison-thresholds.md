# Thresholds for the erg comparison

Date: 2027-01-02. Issue: [#66](https://github.com/physical-edge-native/gal/issues/66). Written by an AI assistant
(Claude Code). **Status: decided by the coordinator on 2027-01-02, before any new training; waiting for the maintainer's merge.**

The measures record ([`2027-01-01-control-comparison-measures.md`](2027-01-01-control-comparison-measures.md),
section 3.2) leaves the thresholds of its hypotheses to each subject's record. The robot proposal
([`2027-01-01-robot-comparison-proposal.md`](2027-01-01-robot-comparison-proposal.md)) makes erg walking the first
subject. This record proposes its thresholds.

Each threshold comes from erg's task or hardware, never from any set-up's results, and none of them has been measured
on a trained policy. **No claim that either architecture is better.** The rule for "differ" is the shared one:
5 seeds, and per-seed ranges that do not overlap.

| Hypothesis | Proposed threshold | Reason, from the task or the hardware |
|---|---|---|
| **H1.** At the equal-data point, the Structure-Native Model follows commands about as well as Central | SNM's W1 speed error is at most Central's + *q*, with *q* = 0.2 × 0.115 m/s = **0.023 m/s** | 0.115 m/s is the mean magnitude of a forward command drawn uniformly in ±0.23 m/s (erg's range). 20 % of the command is erg's own tolerance for "a commanded speed counts as reached" (erg's walking-targets record). A smaller gap is inside that tolerance |
| **H2.** The largest board holds its model | parameters per leg board at most **8,192** | Dyne's limit `PARAM_MAX = 8192` in `crates/mlp-core/src/lib.rs`, read at dyne `bd61ae5`. Its comment calls that the full variant; the `small` feature allows 2,048 and is described there as the variant for real devices. **The full variant is assumed on erg's ESP32-S3.** With the small variant, R's per-leg network (7,564 parameters, counted in #59) would not fit, and that is reported. The multiply-adds per step are reported beside it (12,736 for R). The time on the ESP32-S3 stays open until erg's bench measures it: no device rate is known for these shapes |
| **H3.** A stopped board stops only its own leg | K at most **3/12 = 0.25** | Condition 3 of the Structure-Native definition. Central's K is 1 by construction |
| **H4.** The walk survives the global model's absence | with the global model's device stopped for **2 s** (Central: the centre for 2 s), **no fall** during the stop and the 3 s after, on at least 4 of 5 seeds | 2 s is about 4 periods of erg's trot (0.45 s each), long enough for the missing corrections to matter for several strides. "No fall" is erg's L3, its safety condition. Tracking during the stop is reported, not judged |
| **H5.** The delay margin | SNM's M at least **2 control steps** (40 ms); Central's M is measured and compared the same way | 2 steps is the top of the delay range of the shared measure R. It also keeps a margin below erg's neighbour timeout of 5 steps (0.1 s), after which a board damps |
| H6 | dropped | Neither the task nor the hardware gives a ratio of training data; T is reported without a threshold (as for #54) |

**M's test:** the extra delay is raised one step at a time from 0 to 10. M is the largest delay at which L1 (10 s mean
speed within 20 %) and L3 (no fall) still hold on at least 4 of 5 seeds.

- **If the test already fails at delay 0, M is "not defined"**, not 0. H5 is then **undecided**: neither passed nor
  failed.
- **A second margin, M-fall,** uses L3 alone (no fall) and the same 4 of 5 seeds. It is fixed now as a reported figure,
  without a threshold.

**What was known when this rule was written.** erg's interim ablation results, reported to gal by the coordinator on
2027-01-02, show erg's strict walking targets met on at most 1 of 5 seeds by every architecture. So M may be undefined
for every set-up. The rule for an undefined M and the second margin were added because of that. **No threshold was
lowered because of it:** H1–H5 are as proposed, and H2 gained only its source.

**Decided by the coordinator on 2027-01-02:**
- H1, H3, H4 and H6 as proposed;
- H2 with its source in dyne's code;
- H5 with the rule for an undefined M and the second margin M-fall.
