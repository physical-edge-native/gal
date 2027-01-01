# Baseline: the quadruped measures on erg's hand-made trot

Date: 2027-01-01. Issue: [#63](https://github.com/physical-edge-native/gal/issues/63). Written by an AI assistant
(Claude Code). **Status: measured; not checked by the maintainer.**

These are the measures W1–W9 of
`docs/design/2027-01-01-quadruped-walking-measures.md` (#60; on its pull request's branch until merged), run on erg's
hand-made trot. The trot needs no training, so it is a first baseline while erg's ablation arms are still running.

**What these numbers are not:**
- They are not a result of the architecture comparison.
- They do not judge the trot. erg wrote it as a fallback to show the robot walking, and it is not part of erg's
  comparison.
- The reference values of #60 are a scale, not a pass mark.

## Conditions

- **Controller:** `erg.gait.trot_targets(t, v)` at erg `e5a405c`. It is an open-loop trot:
  - diagonal legs move together;
  - the period is 0.45 s and the foot lift 12 mm;
  - the stride is set so that the feet move back at the commanded forward speed *v*.
  - It has no feedback, and no sideways or turning input. So W1 uses forward commands only, and the turning error
    is the trot's yaw drift.
- **Task and robot:** erg.walk's environment on erg's MuJoCo model (model revision 3, 1.328 kg, hip height 0.151 m),
  flat ground. The falls follow erg.walk's rule. The joint targets go to erg's position-servo model as the action
  (target − standing pose) / 0.25.
- **Software:** MuJoCo 4.0.1 and numpy 2.5.5. The code is `gal/quad_measures.py`, run by `scripts/baseline_trot.py`.
  It took 50 s of CPU on one thread in this cloud session.
- **Seeds:** environment seeds 0–4 for W1 and W6–W9, 0–24 for W2, and 0 for W3 and W5 (with seeds 0–4 as the five runs
  of W5). The seeds change only the start pose: the joint noise is ±0.1 rad and the base velocity noise ±0.1 m/s.
- **Torque and power** are sampled once per 20 ms control step from the servo model at that state. They are not
  integrated over the 2 ms physics steps.

## Results (measured in simulation)

| Id | Measure | Result | Reference (a scale) |
|---|---|---|---|
| W1 | Tracking, forward commands in ±0.23 m/s redrawn every 2 s for 30 s | speed error **0.052–0.079 m/s** (5 seeds); yaw error 0.19–0.26 rad/s, which is the trot's drift, since it cannot turn | ANYmal 0.143 m/s and 0.174 rad/s [H19] |
| W1 / L1 | erg's L1: the 10 s mean speed within 20 % of the command | **not reached at any command**. The trot walks at about **half the commanded speed**: 0.049 at 0.10, 0.073 at 0.15 and 0.112 at 0.23 m/s; −0.084 at −0.15 m/s. The same on every seed | — |
| W2 | Falls, 20 s episodes at a random forward command | **0 of 25** fell; TTF 1.0 | — |
| W3 | Push, 0.1 s, at 0.15 m/s; largest impulse survived, in units of *m*√(*gh*) = 1.62 N·s | front (0°) **0.85**, rear (180°) 0.90, sides (90°, 270°) 1.1 and 1.5; diagonals (45°–315°) 1.9 to **≥ 2.0**. The search stopped at 2.0, so "2.0" means "at least 2.0". **Minimum 0.85** (1.37 N·s) | no measured reference |
| W5 | Slope, at 0.15 m/s: no fall in 10 s and at least half the commanded distance, on 4 of 5 runs | up **0°** (it fails even at 2.5°); down **12.5°** | ANYmal C to 25° [R21] |
| W6 | Mechanical cost of transport | **2.97–2.99** at 0.15 m/s commanded (0.073 m/s walked, *Fr* 0.0036); **3.28–3.30** at 0.23 commanded (0.112 m/s walked, *Fr* 0.0085) | ANYmal 0.423–1.23 on natural ground [L20] |
| W7 | Smoothness | change of the joint targets 0.0049 rad² per step at 0.15 m/s and 0.0077 at 0.23 m/s; change of the torques 0.31 and 0.51 (N·m)² per step | — |
| W8 | Torque margin | 95th percentile of \|τ\|/τ_max **0.28** (0.15 m/s) and **0.35** (0.23 m/s); maximum 0.39 and 0.54; no step above 0.9 | ANYmal mean 0.21 of the maximum [H19] |
| W9 | Standing still, after 2 s of walking at 0.15 m/s, for 20 s with the command at zero (the trot steps in place) | drift **0.217 m** in the plane and 0.006–0.010 rad in heading; angular velocity 0.22 rad/s RMS | no reference |
| W4 | Uneven ground | **not measured**: erg's test ground (0–2 cm blocks) is not built yet in erg, as its walking-targets record says | ANYmal steps 1.2–1.3 × the foot clearance [L20] |

## What this shows, and its limits

- **The open-loop trot walks at about half the commanded speed on flat ground.** That failure alone makes L1 fail and
  W5's uphill test fail: W5 asks for half the commanded distance, and the trot makes slightly less than half even on
  flat ground. W5's uphill result is therefore a speed result, not a slope result.
- **It does not fall** on flat ground (W2). It survives pushes of at least 0.85 *m*√(*gh*) from every direction,
  weakest from the front and the back.
- **It spends about 3 in mechanical cost of transport.** This is a mechanical figure from a sampled servo model (see
  #60 on what erg's servos cannot be judged by). The references are for other robots on other ground, with other
  actuators and controllers.
- **It drifts 0.22 m while stepping in place** for 20 s. Every seed drifts the same amount, so the drift comes from the
  gait itself, not from the start.
- **Reproducibility.** The numbers are from one machine. W1–W9 are deterministic for a given seed and machine here,
  but no test checks that yet, and bit equality across operating systems is not claimed: MuJoCo and numpy use
  platform libraries.
