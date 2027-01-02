# Split or central control for a small quadruped: what the first simulated comparisons show

Date: 2027-01-02. Issue: [#79](https://github.com/physical-edge-native/gal/issues/79). Written by an AI assistant (Claude Code) for readers who build robots. **Status: a summary of
results measured in simulation; not checked by the maintainer.**

This page summarises three records:

- `docs/results/2027-01-02-erg-first-comparison.md` (PR #71);
- `docs/results/2027-01-02-global-model-test.md` (PR #75);
- `docs/results/2027-01-02-c0l-against-r.md` (PR #77).

Each gives its conditions, its numbers and its limits. **Everything here is a computer simulation** of one small
quadruped. Nothing was measured on a real robot.

## The robot and the two ways to control it

**erg** is a small four-legged robot, about 1.3 kg in the simulation. It has three joints per leg, driven by hobby
position servos. Each leg has its own small computer (a board), and the boards talk over a link that adds a delay of
one control period (20 ms) per message. Two ways to control it were compared:

- **Central:** one computer runs one neural network (about 58,000 parameters). It reads every leg's sensors and sends
  every leg its joint targets. Sensors and commands cross the link.
- **Split, with one global model** (a "Structure-Native Model"):
  - Each leg's board runs its own small network (about 7,600 parameters, the same network on every leg).
  - A leg talks only with its two neighbouring legs, twice per control period.
  - One more small network, the global model, gets a short summary from each leg and sends each a correction.

Both were trained by the same method for the same number of simulated steps, with five training runs each. The
central network was trained **over the same links** it later ran on, so it had learned to live with their delay.

## What each did

| Situation (simulated) | Central, trained over the links | Split, with a global model |
|---|---|---|
| Follow a changing forward speed command | error 0.015 m/s (median of 5) | error 0.020 m/s: **no difference shown** |
| Walk at 0.15 m/s with the links' usual delay | all 5 runs pass erg's speed test | all 5 pass |
| **Extra delay on every message** | **slows down**: fails the speed test with 1 extra step (20 ms), but **does not fall** up to 10 extra steps | keeps the speed up to **3 extra steps (60 ms)**, but **falls** beyond 5 |
| 30 % of messages lost | 4 of 5 runs pass (one fell) | 5 of 5 pass |
| **The central computer, or the global model, stops for 2 s** | **the robot lies down in 5 of 5 runs**: no leg gets a command, so each board goes to a soft hold after 0.1 s | the legs keep walking on their own networks: **1 of 5** fell |
| One leg's board stops for 1 s (that leg goes limp) | 2 of 5 fell | 0 of 5 fell |
| Computation on the busiest computer, per control period | 57,344 multiply-adds | **12,736** per leg board (about 4.5 times fewer) |
| Computers needed | 1 central computer (plus the leg boards for the sensors and servos) | 4 leg boards and 1 computer for the global model |
| Parameters stored in total | 57,804 | **31,328**: every leg board holds a copy of the leg network, which has only 8,636 distinct parameters |

## Where the central form lost

- **The single computer.** When it stopped, every leg lost its commands at once, and the robot lay down in every
  run. This follows from the design, not from training: training over the links did not change it.
- **Extra delay.** It kept erg's speed test only at the delay it was trained with. One more step and it slowed down.
- **A limp leg.** It fell in 2 of 5 runs where the split form did not fall. On five runs of a fall-or-not outcome,
  this is not a difference by the rule used here.
- **Computation in one place.** All of it sits on one computer, 4.5 times as much as on the split form's busiest
  board.

## Where the split form lost

- **Falls under larger delay.** Beyond 5 extra steps (100 ms) it fell, where the central form slowed down but stayed
  up.
- **More computers.** It needs five computers that must work, and a network between them.
- **More parameters stored.** Its four leg boards hold four copies of the same network: 31,328 parameters stored for
  8,636 distinct. Dyne's small inference engine (at most 2,048 parameters) cannot hold its leg network; the full
  engine (8,192) can.
- **The global model matters.** Without it, the same kind of split controller fell in about half or more of the runs
  under changing commands. With it, almost never: 0–29 % per training run against 51–72 %, a difference by the
  rule. A split design without a global model is not a safe choice on this robot.
- **A stopped global model can still cost a fall** (1 of 5).

## What is not shown

- **Nothing on real hardware.** Real radio delays, servo behaviour and the soft hold were not measured.
- **Only one speed command for the speed test** (0.15 m/s forward). On erg's stricter target, eight commands
  including turning and sideways, neither form walks yet at this training budget.
- **Whether the delay margins differ by the rule.** The margin was counted once per form (0 against 3 steps), not
  per training run. A re-run that counts it per run is planned (#78).
- **Equal size.** The two forms were not matched in total parameters.
- **Other robots.** A second, larger quadruped (ANYmal C, in simulation) is planned.

## What to take away, with these limits

On this simulated robot, both ways of controlling it walk and follow commands about equally well, once each is
trained for the network it runs on. They fail in different ways:
- the central form fails when its one computer fails, and it slows down under extra delay;
- the split form spreads the computation over small boards, survives its global model stopping and a limp leg, and
  keeps its speed under more delay, but falls when the delay grows large. It needs more computers, and its global
  model.
