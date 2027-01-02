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
| **Extra delay on every message** | per training run, keeps the speed test up to 0–10 extra steps (20 ms each) | per training run, up to 1–9 extra steps: **no difference shown**. The margin varies more between training runs than between the forms |
| 30 % of messages lost | 4 of 5 runs pass (one fell) | 5 of 5 pass |
| **The central computer, or the global model, stops for 2 s** | **the robot lies down in 5 of 5 runs**: no leg gets a command, so each board goes to a soft hold after 0.1 s | the legs keep walking on their own networks: **1 of 5** fell |
| One leg's board stops for 1 s (that leg goes limp) | 2 of 5 fell | 0 of 5 fell |
| Computation on the busiest computer, per control period | 57,344 multiply-adds | **12,736** per leg board (about 4.5 times fewer) |
| Computers needed | 1 central computer (plus the leg boards for the sensors and servos) | 4 leg boards and 1 computer for the global model |
| Parameters stored in total | 57,804 | **31,328**: every leg board holds a copy of the leg network, which has only 8,636 distinct parameters |

## Where the central form lost

- **The single computer.** When it stopped, every leg lost its commands at once, and the robot lay down in every
  run. This follows from the design, not from training: training over the links did not change it.
- **Extra delay, on some training runs.** Two of its five training runs lost the speed test with a single extra step. Others kept it far longer. Taken over the five runs, this is no difference from the split form.
- **A limp leg.** It fell in 2 of 5 runs where the split form did not fall. On five runs of a fall-or-not outcome,
  this is not a difference by the rule used here.
- **Computation in one place.** All of it sits on one computer, 4.5 times as much as on the split form's busiest
  board.

## Where the split form lost

- **Falls under larger delay, on some training runs.** Without a fall, one training run lasted only to 3 extra steps
  (60 ms) and another to 5. The central form's runs stayed up to 10 steps on four of five. Taken over the five runs,
  this is no difference either.
- **More computers.** It needs five computers that must work, and a network between them.
- **Copies of the same network.** Its four leg boards hold four copies of the same network: 31,328 parameters stored
  for 8,636 distinct. In total this is still fewer than the central form's 57,804. Dyne's small inference engine (at most 2,048 parameters) cannot hold its leg network; the full
  engine (8,192) can.
- **The global model matters.** Without it, the same kind of split controller fell in 51–72 % of the episodes
  under changing commands, per training run. With it, in 0–2 % of the episodes for four training runs and 29 % for
  one, a difference by the rule. A split design without a global model is not a safe choice on this robot.
- **A stopped global model can still cost a fall** (1 of 5).

## What is not shown

- **Nothing on real hardware.** Real radio delays, servo behaviour and the soft hold were not measured.
- **Only one speed command for the speed test** (0.15 m/s forward). On erg's stricter target, eight commands
  including turning and sideways, neither form walks yet at this training budget.
- **A difference in delay tolerance.** Counted per training run (#78), the margins overlap for the two forms. Five
  training runs cannot tell them apart.
- **Equal size.** The two forms were not matched in total parameters.
- **Other robots.** A second, larger quadruped (ANYmal C, in simulation) is planned.

## What to take away, with these limits

On this simulated robot, both ways of controlling it walk and follow commands about equally well, once each is
trained for the network it runs on. They fail in different ways:
- the central form fails when its one computer fails;
- the split form spreads the computation over small boards. When its global model stopped, it stayed up in 4 of 5
  runs. With a limp leg it did not fall (0 of 5, against 2 of 5 for the central form), but on five runs this is no
  difference by the rule. It needs more computers, and its global model.

Under extra delay, neither form showed a difference: how much delay a trained controller tolerates varied more
between training runs than between the forms.
