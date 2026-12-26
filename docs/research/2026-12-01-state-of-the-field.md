# State of the field and theoretical metrics for comparing architectures

Date: 2026-12-01. Issue: [#2](https://github.com/physical-edge-native/gal/issues/2). Written by an AI assistant
(Claude Code). **Status: outline, with GPU consumption (5.1, 6.1) drafted on 2026-12-03, a first pass of
existing benchmarks (4) on 2026-12-04, first drafts of theoretical metrics 1–3 (6.2–6.5) on 2026-12-06, and of metrics 4–5 (6.6–6.7) on
2026-12-07; a first list of gaps (7) on 2026-12-08, a proposed first comparison (8) on 2026-12-09, corrected on 2026-12-11.** Scheduled runs fill in one section at a time, each as a pull request
linked to issue #2. Sources are cited only as far as they were checked; anything taken from an abstract or a
secondary source is marked *(not checked)*.

## 1. Purpose and scope

gal asks: on a given robot-control task, what does each model architecture gain and lose, by measurement and
by theory? (Narrowed to robot control on 2026-12-02, pena-meta
`decisions/2026-12-02-evaluation-repositories-and-erg-comparison.md`. Field-prediction models and perception
models are evaluated in sister repositories; where a controller uses their outputs, gal takes them as given
inputs.) This note (a) surveys existing benchmarks so that gal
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

Locomotion, manipulation and whole-body control; each at several body sizes.
For each: candidate simulated tasks that run on a CPU, and which architectures they can be posed for.

## 4. Existing benchmarks and what they measure

First pass, 2026-12-04. Only the abstract pages (arXiv) or bibliographic records (Crossref) of the works
below were read; anything beyond what an abstract says is marked *(not checked)* or *(our reading)*. Full
texts are to be read in later runs before any number from them is used.

For each benchmark or suite: what it provides, which architectures it was used with, and what it leaves out
for gal's question (communication between parts, a part failing, transfer across body sizes, inference cost
on the robot).

**4.1 Simulators and task collections.** These fix tasks and interfaces, not architectures.

| Work | What it provides (from the abstract) | Architectures named in the abstract | Left out for gal *(our reading)* |
|---|---|---|---|
| MuJoCo (Todorov, Erez, Tassa, 2012) | A physics engine for model-based control | — | Not a benchmark; the simulator erg uses |
| OpenAI Gym (Brockman et al., 2016) | A common interface to a growing collection of reinforcement-learning problems, and a site for comparing results | none | Architecture is left to the user; no cost or communication metrics |
| DeepMind Control Suite (Tassa et al., 2018) | Continuous-control tasks on MuJoCo with standardised structure and interpretable rewards; baseline results for several learning algorithms | none | Compares learning algorithms, not controller structure |
| Meta-World (Yu et al., 2019/2021; CoRL 2019) | 50 simulated manipulation tasks for multi-task and meta reinforcement learning; seven algorithms evaluated | none | Single arm; algorithms rather than architectures |
| robosuite (Zhu et al., 2020; v1.5 in the latest revision) | A modular MuJoCo framework for building robot tasks, with benchmark environments | none | Manipulation only |
| HumanoidBench (Sferrazza et al., 2024) | A simulated humanoid with dexterous hands; whole-body locomotion and manipulation tasks | contrasts flat reinforcement learning with a hierarchical approach built on low-level walking or reaching policies, which does better (flat learning struggles on most tasks) | The nearest to an architecture comparison (flat against hierarchical); no communication or inference-cost metrics |

**4.2 GPU-parallel training.** Isaac Gym (Makoviychuk et al., 2021) runs physics and policy training on the
GPU, passing data from physics buffers to PyTorch tensors; Rudin et al. (2021, CoRL) used massively
parallel training to learn quadruped locomotion in minutes, with transfer to a real robot. Neither compares
architectures. They matter for gal's GPU metrics (6.1): when the simulator also runs on the GPU, the
per-step cost of the simulator and of the policy are on the same device and must be counted together
*(our reading)*. erg's reward follows legged_gym (erg's training record), which is the code of Rudin et al.
*(not checked)*.

**4.3 Works that compare controller structure.** These are closest to gal's question.

| Work | Architecture (from the abstract) | Tasks | Relation to gal *(our reading)* |
|---|---|---|---|
| Huang, Mordatch, Pathak, "One Policy to Control Them All" (ICML 2020) | One shared module per limb; each module sees only its local sensors; modules pass messages along the body's tree (full text, below) | Locomotion of planar bodies (hoppers, quadrupeds, bipeds), including unseen variants | Structurally the same idea as split control with neighbour messages (PENA, gauss, erg). Its question is generalisation across bodies, not cost, communication or failure of a part |
| Gupta, Fan, Ganguli, Fei-Fei, "MetaMorph" (ICLR 2022) | One Transformer over the body's parts, conditioned on the body's structure | Many bodies from a modular design space; zero-shot and transfer to new bodies and tasks | A central model that sees the body as a sequence of parts; a natural comparison for per-part policies |
| Kurin, Igl, Rocktäschel, Boehmer, Whiteson, "My Body is a Cage" (Amorpheus, ICLR 2021) | Compares graph neural networks whose message passing follows the body's structure with a Transformer-based controller (Amorpheus) that ignores that structure | Control across bodies with different structures (incompatible state and action spaces) | The abstract reports that encoding the body's structure in the graph does not improve the graph networks, and that the Transformer, which ignores it, does substantially better. The authors' hypothesis is that the structure makes message passing harder. This is evidence against assuming that messages along the body help, in their setting; it concerns task performance, not cost |

**4.4 First observations** *(our reading, to be checked against full texts)*.

1. Common suites (4.1) fix tasks and leave the architecture to the user; their reported metric is task
   return or success. None of the abstracts mentions inference cost, communication between parts, or a part
   failing.
2. Works that compare structure (4.3) ask about generalisation across bodies. Modular and Transformer
   controllers are therefore compared on transfer, not on the cost of running them on a robot.
3. gal's measured metrics 2–4 (inference cost, communication, robustness to a part failing) and the GPU bounds
   of 6.1 appear to be what is missing. This is to be confirmed by reading the full texts and by surveying
   further work.

**Huang et al. (2020) from the full text** (arXiv v1, 12 pages, read on 2026-12-05 as text extracted from the
PDF; section numbers are the paper's):

- *Modules and messages* (sections 3.1–3.3, 4). One sensorimotor module per limb, with its parameters shared
  across all limbs of all bodies. Messages are 32-dimensional learned vectors passed along the body's tree.
  In the "both-way" scheme, one pass runs from the leaves up to the root, producing only messages. A second
  pass runs from the root back to the leaves and produces the actions. The two passes use two separate
  four-layer fully-connected networks (ReLU and tanh). Bottom-up only and top-down only schemes are also
  tested.
- *What one control step contains* *(our reading)*. Within a single time step, information crosses the whole
  tree twice, and the passes are sequential from leaf to root and back. So the number of sequential module
  evaluations per step grows with the depth of the tree. This differs from a scheme in which each part
  exchanges values with its neighbours once per control step. Which scheme gauss and erg use is to be
  checked and stated in section 6 (theoretical metric 2).
- *Baseline and results* (sections 5, 5.1, Appendix A.4). The baseline is one monolithic four-layer network
  trained with the same algorithm (TD3) on all bodies at once. Its input is the whole body's state, zero-padded
  to the largest body, plus a task descriptor. Bodies are variants of Gym MuJoCo Walker2D, Hopper, HalfCheetah
  and a 2D Humanoid. The monolithic multi-task baseline performs poorly on the walker and humanoid sets, and
  messages in both directions are found crucial. A sanity check on single bodies compares the modular policy
  with a monolithic one (Appendix A.4).
- *Not found in the text*. We searched the extracted text for hidden sizes, parameter counts, compute or
  wall-clock cost, inference time, message volume and failure of a module, and found no report of them. The
  layer widths are not given in the main text. Dynamic batching across independent modules is mentioned only
  as a speed-up (Appendix). This supports observation 2 in 4.4 for this paper.

**MetaMorph (Gupta et al., 2022) from the full text** (arXiv version, 18 pages, read on 2026-12-12 as text
extracted from the PDF; section numbers are the paper's):

- *Architecture* (section 4, Appendix A.3, Table 1). Each module of the robot (a limb) becomes one token,
  in depth-first order over the body's tree. A one-layer network embeds each token, and learned position
  embeddings are added. A Transformer encoder with 5 layers, 1 attention head, embedding size 128 and
  feed-forward size 1024 processes the sequence. Global sensing is embedded by a two-layer network (64, 64), and
  actions are decoded per module. It is one central model that sees every module at every step, with no message
  passing between separate controllers.
- *Baselines* (section 5.2, Appendix A.3). A graph network adapted from NerveNet, with the same inputs and outputs,
  differing only in the processing step. A two-layer network (64, 64) trained separately for each robot. The
  paper states that all baselines and ablations have about the same number of parameters, about 3.3 million.
- *Results* (section 5). Training on 100 robots in three MuJoCo environments, MetaMorph matches the average reward of
  the per-robot networks on two of the three. The graph network saturates 2 to 3 times below MetaMorph. Zero-shot
  results on unseen variations, and transfer, are reported.
- *Cost reported*. Training compute is given once, to explain why Amorpheus was not run directly: about
  1.5 GPU-days on an Nvidia RTX 2080 for MetaMorph against an estimated 30 GPU-days for Amorpheus' sequential
  training, for 100 million steps (Appendix B.1). Parameter counts are given. We found no report of inference
  cost, per-step latency or communication. Hardware failures are mentioned only as a motivation for zero-shot
  generalisation (section 1).

This qualifies observation 2 in 4.4 and gap G1 in section 7. One of the works that compare structure does report
training compute and parameters. It does not report inference cost on a robot, which is what G1 is about.

**Amorpheus (Kurin et al., 2021) from the full text** (arXiv version, 20 pages, read on 2026-12-14 as text
extracted from the PDF; section numbers are the paper's):

- *What it tests* (section 3). It asks whether the body's structure, written into the graph along which messages
  pass, is what makes Huang et al.'s modular policies (SMP) and NerveNet work. Each method gets three graphs: the
  true body structure, a star (every limb joined to one node) and a line. For SMP, the star does as well as the true
  structure. The line does worse, which the authors put down to information being lost at each hop through
  fixed-size networks. For NerveNet, all variants do about equally well.
- *Architecture* (section 4, Appendix A, Table 1). Amorpheus has a per-limb encoder and decoder, as in SMP, and is built on SMP's code. It replaces
  the message passing along the tree with a Transformer over all limbs: 3 attention layers, 2 heads, hidden size
  256. It ignores the body's structure, and the authors report that it clearly outperforms the graph-based
  methods (section 6).
- *Evaluation*. Three seeds per configuration, mean return and standard error (section 3). That is fewer than the
  5 seeds the effect studies require (gal design record of 2026-12-11).
- *Cost*. Not measured. The conclusion (section 6) names the Transformer's cost, which is quadratic in the number
  of limbs, as a possible drawback. It argues that bodies have few limbs and that Transformers parallelise
  better than SMP, which must process the tree level by level.

*For gal (our reading).* Two findings bear on section 6:

1. The line graph doing worse is evidence, in that setting, that more hops between parts cost task performance.
   It supports measuring influence time (metric 2, 6.4).
2. The star doing as well as the true structure suggests that the body's structure is not what makes messages
   useful there.

Neither finding is about one exchange per control step with delay, which is the scheme gauss and erg use (6.2).

MetaMorph's report that a graph network saturates below a Transformer agrees in direction with Amorpheus. Both
concern task reward across many bodies, not cost.

**4.5 Hierarchical controllers** (first pass, 2026-12-15, from arXiv abstract pages; full texts of Jain et al. and
Heess et al. and HIRO read since, below).
These split the controller in **time** rather than over the body. A slow upper level sets goals, commands or
modulation for a fast lower level.

| Work | Structure (from the abstract) | Tasks | Relation to gal *(our reading)* |
|---|---|---|---|
| Heess et al., "Learning and Transfer of Modulated Locomotor Controllers" (2016) | A fast low-level network with proprioceptive sensing is pre-trained and then fixed. A slower high-level network modulates its inputs | Locomotion of a swimming snake, a quadruped and a humanoid in simulation; the abstract reports high-level tasks solved where an end-to-end network failed | The interface between the levels is a cut in time. Its load (values per slow step) and the lag it adds can be counted like metrics 1 and 2 |
| Nachum, Gu, Lee, Levine, "Data-Efficient Hierarchical Reinforcement Learning" (HIRO, NeurIPS 2018 according to the arXiv comments) | The upper level proposes goals; the lower level is trained to reach them; both levels are trained off-policy | Simulated robots pushing objects and using them to reach targets | Concerns training data (measure T), not the cost of running the controller |
| Jain, Iscen, Caluwaerts, "Hierarchical Reinforcement Learning for Quadruped Locomotion" (2019) | The upper level issues latent commands and chooses how long each runs, at a lower rate than the lower level, which drives the actuators from onboard sensors | Path following with a quadruped; the abstract reports transfer of the lower level to another task and validation on a real robot | The closest to gal's quadruped. A hierarchy could be combined with per-leg splitting (a slow whole-body level over fast per-leg levels), which none of the three abstracts describes |

**Jain, Iscen and Caluwaerts (2019) from the full text** (arXiv version, 7 pages, read on 2026-12-16 as text
extracted from the PDF; section numbers are the paper's):

- *Robot and levels* (sections III–IV). A Minitaur quadruped with 8 actuated degrees of freedom, 2 per leg. Both
  levels are **linear** networks.
  - The upper level sees 4 values: position and heading. It outputs a latent command and a duration *d*.
  - The lower level sees the state of 4 trajectory generators (8 values, one generator per leg), 4 IMU values
    and the latent command. It outputs 8 motor positions and 8 parameters of the generators.
  - The trajectory generators (the authors' earlier PMTG architecture) supply periodic leg motion and add the
    recurrence and nonlinearity.
- *Time scales* (section IV.B). The lower level runs every 6 ms. The upper level runs every *d* lower-level
  steps, with *d* between 100 and 700, that is every 0.6–4.2 s.
- *Training and comparison* (section IV.D, Fig. 5). Both levels are trained with Augmented Random Search, a
  derivative-free method, and the best hyperparameters of each method are averaged over 5 training runs. Learning
  curves are compared for a flat policy with the same inputs and the same trajectory generators, a hierarchy with
  an expert-designed lower level, and the learned hierarchy. Policies were also run on the real robot.
- *Not reported.* We found no computation counts, inference times or measurements of the interface between the
  levels in the extracted text.

*For gal (our reading).*
- In the terms of 6.8, the boundary carries the latent command plus one duration, once every 100–700 control
  steps. Its load per control step is therefore small. A change sensed by the lower level reaches the upper level
  only after up to 700 steps (4.2 s).
- The trajectory generators are a classical part under the learned lower level, like gauss's base gait (6.8).
  Under the shared definitions they are declared and counted in measure C.

**Heess et al. (2016) from the full text** (arXiv version, 13 pages, read on 2026-12-17 as text extracted from
the PDF; section numbers are the paper's):

- *Levels* (sections 1–2, Appendix A).
  - The lower level sees only proprioceptive sensing. It is a feedforward network with three hidden layers
    (tanh). For the snake and the quadruped it has 150 units per layer, and for the humanoid 300.
  - The upper level sees everything, including exteroceptive information. It is a recurrent network (an LSTM)
    with a perceptual encoder. Its output to the lower level is a bottleneck of 10 values, concatenated with the
    lower level's second hidden layer.
- *Time scales.* The upper level updates its signal every *K* simulation steps: *K* = 10 for the snake's transfer
  tasks (section 4.2) and for the humanoid's high-level controller (Appendix). The overview figure uses
  *K* = 2 as an example (section 1).
- *Bodies* (section 4). A snake with 5 action dimensions, a quadruped with 8 (two joints per leg; 34 inputs to
  the lower level) and a humanoid with 21.
- *Procedure and comparison* (section 4.1). The lower level is pre-trained with a provisional upper level and
  then frozen. A new upper level is trained for each transfer task with sparse rewards. Comparisons are with
  feedforward or recurrent policies trained from scratch (2 layers of 300 units for the flat case) and with a
  pre-trained network given a new input layer. Results use the best hyperparameters over an average of
  5 repeated experiments.
- *Not reported.* We found no computation counts or run times in the extracted text.

*For gal (our reading).* In the terms of 6.8, the boundary carries 10 values every *K* steps (*K* = 10 in the
transfer tasks named above). The lower level's own reaction is limited to proprioception, by design. This is
the same separation of local and global sensing as split control over the body, but in time rather than over
the body's parts.

**HIRO (Nachum et al., 2018) from the full text** (arXiv v4, 17 pages, read on 2026-12-22 as text extracted from
the PDF; section numbers are the paper's):

- *Levels* (section 3, Figure 2).
  - The upper level observes the state and outputs a goal: a desired change of the state's positional part. Its
    output is one goal every *c* steps. Between those steps, a fixed function shifts the goal so that the same
    absolute target holds as the robot moves.
  - The lower level observes the state and the goal and outputs the joint torques at every step. It is rewarded
    for reaching the goal.
  - In the simulated ant tasks, the goal covers all positional observations: the torso's position and
    orientation and the limbs' joint positions (section 3.2, Figure 3).
- *Networks* (Appendix C.1). Both levels use the network of the TD3 method with two hidden layers of 300 units.
- *Time scales* (Appendix B, C.2). The simulator step is given as dt = 0.02 with a frame skip of 5. The
  higher-level training step is every 10 environment steps. We did not find a numerical value of *c* in the
  extracted text, so the training interval is not taken as *c* here.
- *Tasks and comparison* (section 5, Table 1, Figure 4). A simulated ant gathers objects, or navigates a maze,
  pushes a block or falls back onto a pushed block to reach a target. Episodes are 500 steps. Results are means
  over 10 seeds with standard error, after 10 million training steps. The comparisons are with other
  hierarchical methods (re-implemented variants of FeUdal Networks, SNN4HRL, VIME) and with variants of HIRO
  itself (for example a lower level pre-trained and then frozen).
- *Not reported.* We found no computation counts or run times in the extracted text.

*For gal (our reading).*
- In the terms of 6.8, the boundary carries one goal of the size of the positional state every *c* steps. For
  the ant, that is larger than the 10 values of Heess et al. (above). Its load per control step depends on *c*,
  which we could not confirm.
- The paper's question is training data (measure T), not the cost of running the controller. Like the other
  hierarchical works read here, it gives none of measures C, D or L.

A fourth work often cited for hierarchical locomotion, Peng, Berseth, Yin and van de Panne, "DeepLoco" (*ACM
Transactions on Graphics* 36(4), 2017, DOI [10.1145/3072959.3073602](https://doi.org/10.1145/3072959.3073602)),
was checked with Crossref for its bibliographic details only. Its content is not used here.

*For gal (our reading).* In gauss's control effect study (#21), the base gait and its clock already act as a fixed
slow level under both forms' learned controllers. How gal's metrics treat a level boundary (as a cut in time, with a load
and a lag) is to be stated in section 6 before any hierarchical set-up is compared.

**Still to survey** (updated 2026-12-19): graph-network controllers over the body (for example NerveNet, whose
page on openreview.net could not be reached from the cloud session, and which was not found by title on arXiv or
Crossref on 2026-12-22, so it is not cited yet); and benchmarks of **control** policies on small devices (none found in the first
pass, 4.6). The full texts of Jain et al., Heess et al. and HIRO (4.5) and the classical-plus-learned works (4.7, the
comparison named G2-R) have been read.

**4.6 Inference on small devices** (summary of
[`2026-12-16-embedded-inference.md`](2026-12-16-embedded-inference.md), which holds the details and sources).
MLPerf Tiny (Banbury et al., 2021) reports accuracy next to latency and energy per inference on ultra-low-power
systems. None of its four tasks is robot control. Its position paper (2020) explains why fair benchmarking of
such systems is hard. Both were read from their abstracts only. Within PENA, dyne has timed erg's per-leg policy
in its `mlp-actor` component **on a PC** (52–427 µs per inference, depending on the build and interpreter). erg
plans to measure the same policy on its ESP32-S3 boards. No benchmark of control policies on small devices was
found. A second pass (2026-12-25, abstracts only) found three single works with device timings for learned
controllers, two of them on ESP32 boards; each uses its own task, network and device, and none compares central
and split structures. *For gal (our reading):* a device measurement from erg's bench would let the "largest
edge device" column of the shared definitions carry a measured time for one network shape. For other shapes it
would be an estimate.

**4.7 Classical controllers with a learned correction** (first pass, 2026-12-17, from arXiv abstract pages; full
texts of both works read since, below).
This is the structure of the comparison named G2-R in pena-meta (`decisions/2026-12-03-comparison-names-and-g2r.md`),
which moves to gal after erg's design choice.

| Work | Structure (from the abstract) | Tasks | Relation to gal *(our reading)* |
|---|---|---|---|
| Silver, Allen, Tenenbaum, Kaelbling, "Residual Policy Learning" (2018) | A learned residual on top of a good but imperfect controller: hand-designed, or model-predictive with a known or learned model | Six simulated manipulation tasks with partial observability, sensor noise, model misspecification and miscalibrated controllers. The abstract says learning from scratch is data-inefficient or intractable there, without numbers | The direct form of G2-R. Its claim concerns training data (measure T); gal's shared definitions would read it at equal data and at equal computation |
| Johannink et al. (9 authors), "Residual Reinforcement Learning for Robot Control" (2018) | The task is split into a part solved by conventional feedback control and a residual learned by reinforcement learning; the command is the sum of the two | A real block-assembly task with contacts and unstable objects | The same structure on a real robot. The abstract makes no claim about data efficiency |

**Residual Policy Learning (Silver et al., 2018) from the full text** (arXiv version, 12 pages, read on
2026-12-18 as text extracted from the PDF; section numbers are the paper's):

- *Structure* (section IV). The action is the initial policy's action plus a learned residual. The residual
  network's last layer starts at zero, so training starts from the initial policy unchanged. The critic is
  trained alone for a "burn-in" period first. The initial policies are hand-designed reactive policies and
  model-predictive controllers, one of them using a learned model.
- *Set-up* (section V). Simulated manipulation with a Fetch robot (push, slippery push, pick and place, and harder
  tasks with a hook and complex objects). Learning uses DDPG with hindsight experience replay. Actor and critic
  each have 3 fully connected layers of 256 units. Results are given as the mean and standard deviation over
  5 random seeds.
- *Results reported* (section V, Fig. 3).
  - In two tasks, the residual policy reaches perfect success in roughly the same number of simulation steps as
    learning from scratch, but does better before convergence. In one of them it needs about ten times fewer
    samples to reach a success rate of 0.9.
  - In the pick-and-place task with a badly tuned initial controller, it converges with roughly ten times fewer
    samples.
  - In the hardest tasks, learning from scratch does not succeed.
- *Not reported.* We found no computation counts or run times, and no comparison at equal computation, in the
  extracted text.

*For gal (our reading).*
- The data-efficiency claims are about samples to a success level (measure T, read at equal data).
- How the comparison reads at equal computation, the second reading point of the shared definitions, is not
  known from this paper.
- The initial controllers (an MPC with a learned model, for example) have computation of their own, which
  measure C would count alongside the residual network.

**Johannink et al. (2018) from the full text** (arXiv version, 8 pages, read on 2026-12-18 as text extracted from
the PDF; section numbers are the paper's):

- *Structure* (section III). The command is the sum of a fixed hand-engineered feedback controller and a learned
  policy. The authors argue that the controller handles the part of the task that feedback control solves well,
  such as position control, and the learned part handles contacts and objects. Learning uses a variant of TD3.
- *Set-up* (section IV). Block insertion between two standing blocks without tipping them, with a 7-degree-of-
  freedom Sawyer arm. In simulation the arm takes Cartesian position commands; on the real robot it runs a
  compliant joint-space impedance controller.
- *Results reported* (sections V–VI, Fig. 2). In simulation (10 random seeds, 95 % intervals) and on the real
  robot, residual learning learns faster and ends better than learning alone, and better than the hand-engineered
  controller. When the blocks' orientation is noisy, the hand-engineered controller fails, and residual learning
  solves the task on the real robot in under 3 hours, about 8,000 samples (sections I and VI).
- *Not reported.* We found no computation counts or comparisons at equal computation in the extracted text.

*For gal (our reading).* As with Residual Policy Learning, the comparison is at equal data (measure T). The real
robot's training time (under 3 hours) is the closest the two papers come to a cost figure, and it is wall-clock
time, which gal's shared definitions record for reference only.

Two works already in this note use the same structure in locomotion: Jain et al. (2019, 4.5), whose learned
policy modulates trajectory generators, and gauss's effect study with its base gait (6.8). The error bound of
6.6 is the theory side of the same structure.

A third identifier tried for this subsection (for trajectory generators modulated by a learned policy) pointed to
an unrelated paper. That work is not cited until its identifier is checked.

**4.8 Learned control with delayed or lost messages between controllers** (first pass, 2026-12-22, from arXiv
abstract pages; full texts of all four read since, below; found by an arXiv search for delayed communication in multi-agent reinforcement learning and
in decentralized robot control). Gap G3 (section 7) notes that the structure comparisons of 4.3 assume perfect
communication, while erg and gauss exchange messages once per step with delay and loss.

| Work | Structure (from the abstract) | Tasks | Relation to gal *(our reading)* |
|---|---|---|---|
| Gama, Tolstaya, Ribeiro, "Graph Neural Networks for Decentralized Controllers" (2020; submitted to ICASSP 2021 according to the arXiv comments) | Graph neural networks learned from data as decentralized controllers, adapted to delayed communication | Flocking of autonomous agents | Neighbour exchange with delay is the setting of split control over a body. The agents are separate robots, not parts of one body |
| Gao, Liang, Hao, Ke, "Communication Gain and Delay Cost Under Cross-Timestep Delays in Cooperative Multi-Agent Reinforcement Learning" (2026, v3) | Splits a message's effect into a gain and a delay cost (a quantity they call CGDC). Gives a bound on the value lost to delayed messages: a discounted sum of the gap between the actions taken with timely and with delayed messages | Cooperative navigation, predator–prey, SMAC (a StarCraft benchmark), at several delay levels | The bound is of the same kind as gal's delay margin (measure M of the shared definitions): it ties delay to loss of task performance. None of its tasks is robot control |
| Mednikov, Gal, "Decoupled Delay Compensation" (2026) | A state estimator (a learned transition model with a Kalman filter) inserted between delayed messages and an already trained policy, with no retraining | Multi-agent and continuous-control benchmarks with delay and packet loss (not named in the abstract) | An added classical-plus-learned part at execution time. Under the shared definitions its cost would be declared and counted in measure C |
| Alves Neto, "Reinforcement Learning for Control Systems with Time Delays: A Comprehensive Survey" (2026) | Survey. Five families of methods for delays: state augmentation and history, recurrent policies, predictors and models, robust or randomised training, safe learning with constraints | — | A source for how other works handle delay. Names standardised benchmarking of delay as an open challenge |

*First observation (our reading, from abstracts only).* These works study delay as something to compensate for in
one given structure. We did not find, in the abstracts, a comparison of **structures** (central against split, or
different exchange patterns) at equal delay, which is what gal's measure M would show. This is to be checked
against the full texts.

**Gao et al. (2026) from the full text** (arXiv v3, 26 pages, read on 2026-12-22 as text extracted from the PDF;
section numbers are the paper's):

- *Setting* (section 3). Agents act on their own observations and on messages from the others. A message sent
  at step *k* arrives *d* steps later. If several messages from one sender arrive at once, only the newest is kept.
- *Bound* (Theorem 3.3; proof in Appendix C). The return lost by acting on the delayed message, instead of on a
  timely reference message, is bounded by 2·*R*max/(1 − γ) times the expected discounted sum, over steps, of a term
  built from the KL divergence between the agent's action distributions under the two messages. The term is a
  square root of half that divergence, as we read the extracted equation. *R*max bounds the reward, and γ is the
  discount factor. The theorem assumes bounded rewards and a joint policy that factorises across agents.
- *Method* (section 4). A learned method (CDCMA) requests a message only when a learned estimate of its gain
  minus its delay cost is positive. It predicts future observations and weights delayed messages by that
  estimate.
- *Delays and tasks* (section 5.1, Appendix E.2). The delay per ordered pair of agents and per step is drawn from
  {1, …, 5} steps, from one of four distributions (easy to super hard), plus a delay-free setting. Messages are
  always delivered; loss is named as future work (section 6). The tasks are two particle-world tasks (cooperative
  navigation and predator–prey without seeing teammates) and two maps of SMAC, a StarCraft benchmark.
- *Comparison* (Table 1). CDCMA and seven other communication methods share the same delay distributions and
  delivery rules.
  Results are means and standard deviations over **4** training seeds.
- *Networks* (Appendix E.1, Table 4). The actor has 64 hidden units and the critic 128.
- *Not reported.* We found no computation counts, run times or message sizes in the extracted text.

*For gal (our reading).*
- The bound links a per-step quantity (how much a delayed message changes the action distribution) to the loss
  of task performance. It is a candidate theory side for the delay margin (measure M). It needs the policy's
  action distributions under both messages, so it applies after training, not before.
- With 4 seeds, the shared definitions' rule for "differ" (at least 5 seeds, per-seed ranges not overlapping)
  could not be applied to Table 1 as reported. This is not a judgement of the paper's own claims.
- The structure compared is the same in every row: one learned policy per agent, with differences only in how
  messages are used. This confirms, for this work, the observation above.

**Gama, Tolstaya and Ribeiro (2020) from the full text** (arXiv v2, 5 pages, read on 2026-12-23 as text extracted
from the PDF; section numbers are the paper's):

- *Information structure* (section 2, eq. 2). Each exchange with a neighbour takes one step. Agent *i* therefore
  knows the state of an agent *k* hops away only as it was *k* steps ago. The controller is required to use only
  this delayed, local information.
- *Architectures* (section 3). A linear graph convolution, a graph convolutional network and a graph recurrent
  network, each of one layer with *G* features, *K* filter taps and tanh. The *k*-th tap uses information from the
  *k*-hop neighbourhood, gathered by *k* successive exchanges. A delayed-aggregation graph network from earlier
  work is the fourth architecture compared. The same learned weights run on every agent.
- *Training* (sections 2 and 4). Imitation learning: the networks are trained to copy an optimal **centralized**
  controller, which needs every agent's position and velocity at once and is used only offline.
- *Task* (section 4). Flocking of 50 point agents in the plane, which must reach one common velocity without
  collisions. The sampling time is 0.01 s, trajectories last 2 s, and agents within 2 m of each other can
  exchange messages. The authors assume the exchange fits within one sampling interval.
- *Results* (Table 1, Fig. 1). Costs are means and standard deviations over 5 realisations of the dataset. The
  optimal centralized controller's cost is 52 (±1). The linear convolution is about five times worse than the
  nonlinear networks, according to the text. The tables are scrambled in the extracted text, so we do not quote
  their other numbers. Larger communication radii give lower costs, which the authors explain as information
  travelling "faster with less delay". Networks trained on 50 agents keep their cost on up to 100 agents.
- *Not reported.* We found no computation counts, run times or message sizes in the extracted text.

*For gal (our reading).*
- Eq. 2 is the same information structure as influence time (6.4): with one exchange per step, what an agent
  knows of a part *k* hops away is *k* steps old. The effect of the communication radius is a measured instance
  of that metric changing task cost.
- This is one of the few works found that sets a learned decentralized controller against a centralized one on
  the same task and reports both costs. The centralized controller is a hand-derived optimum, not a learned
  network at equal computation, so it is not a comparison of architectures under the shared definitions.
- The agents are separate robots. Over one body, the neighbours and the hop counts would be fixed by the body's
  structure, not by distance.

**Mednikov and Gal (2026) from the full text** (arXiv v1, 8 pages, read on 2026-12-24 as text extracted from the
PDF; section numbers and figure numbers are the paper's):

- *Setting.* A message from agent *j* to agent *i* sent at step *t* arrives at *t* + τ, where τ is a random delay.
  Messages can be dropped. The figure of the method shows three cases: ordinary delay, several packets arriving
  at once, and loss (Fig. 1).
- *Method.* Between the delayed messages and a policy trained without delay, each agent runs an estimator of its
  neighbours' current state. The estimator is a learned recurrent transition model (a GRU, gated recurrent unit)
  inside a Kalman filter. To save computation, the transition Jacobian is approximated by the identity matrix.
  When messages stop, the estimator predicts open loop. The policy is not retrained.
- *Tasks and comparison.* Multi-agent particle tasks (MPE, against a published delay-compensation method on
  QMIX), VMAS and multi-agent MuJoCo tasks (Walker2D and Reacher are named; a task called Buzz Wire also appears)
  with MAPPO-style policies. Ablations compare with a first-order kinematic Kalman filter and with the GRU alone,
  under three levels of injected noise. Results are reported over 8 seeds with 50 evaluation episodes each.
- *Not found.* We did not find, in the extracted text, the numerical delays or loss rates used, the estimator's
  size, or its computation per step. The paper states the cost argument (identity Jacobian) without a count.

*For gal (our reading).*
- This is a classical part (the Kalman filter) wrapped around a learned part (the GRU), added at execution time
  to a learned controller. Under the shared definitions, its computation belongs in measure C and its effect on
  delay tolerance would show in measure M. Without the estimator's size, C cannot be filled in from this paper.
- As with the other works of 4.8, the controller's structure is fixed. The paper compares ways of handling delay,
  not architectures.

**Alves Neto (2026), the delay survey, from the full text** (arXiv v1, 30 pages, read on 2026-12-24 as text
extracted from the PDF; sections 2, 4 and 5 read closely, section 3 skimmed; section numbers are the paper's):

- *Kinds of delay* (section 2). Observation, action and communication delays. In multi-agent control, an agent's
  next state depends on its neighbours' states from τ steps earlier (eq. 3). Random delay, jitter and packet loss
  are treated as part of the environment's dynamics, not as small disturbances (2.4). All of them make the
  problem depend on history, so the Markov assumption no longer holds (2.5).
- *Trade-offs* (section 4.1, the author's comparison, not measurements):
  - State augmentation adds input dimensions as the delay grows.
  - Recurrent policies are more compact but harder to train.
  - Predictors depend on the accuracy of a learned model.
  - Training over randomised delays costs more samples.
  - Safe-learning methods may be conservative.
- *Open challenges* (section 5):
  - Formal stability guarantees for learned controllers under delay (5.1).
  - Large and variable delays (5.2).
  - In multi-agent systems, co-design of communication and control, and fixed or simplified communication
    patterns in most frameworks (5.3).
  - **No standard benchmark** for learning under delay (5.5). Most studies use custom environments with their
    own delay models, so results are hard to compare. Delayed variants of pendulum, cart-pole and MuJoCo
    locomotion tasks are common. The survey asks for benchmark suites that vary delay size, jitter and packet
    loss in single-agent and multi-agent control.

*For gal (our reading).*
- Section 5.5 supports gap G3: gal's measure M (delay margin, varied one step at a time with a stated limit and
  seeded network) is one such systematic variation. It would be applied across architectures, not across
  delay-handling methods.
- The survey covers how a given controller copes with delay. It does not compare central and split structures.
  This matches what the other works of 4.8 show.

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

### 6.2 Common setting for metrics 1–3

First draft, 2026-12-06. A controller is split into parts (for example one per leg). The parts and the links
that carry values between them form a **communication graph**. A control step has period *T*. The scheme by
which values move matters, and it differs between the works in section 4:

- **One exchange per control step** (erg, checked in erg `erg/env.py`, `_exchange`, at commit `f641381`).
  At step *t* each leg reads the messages sent at *t* − 1 or earlier, then sends its own. A message arrives
  at *t* + 1 at the earliest, and later when the simulated network delays it; a leg keeps the newest
  value from each sender. The legs form a ring (front-left, front-right, hind-right, hind-left), and each leg
  exchanges with its two neighbours (erg `docs/design/2026-11-25-expected-differences.md`). gauss's
  "neighbours only" form uses the neighbours in the body (gauss `docs/design/2026-11-27-scope-and-comparison.md`,
  commit `ed5690b`). gauss also exchanges once per step: messages sent at step *t* arrive at *t* + 1 plus
  any extra delay, and each leg's neighbours are the other leg at the same end and the leg on the same side,
  the same ring as erg (gauss `gauss/env.py`, module text and `_exchange_messages`, commit `10d835f`).
  A gauss message carries the sender's foot contact and its learned values.
- **Several passes within one step** (Huang et al., 2020, section 4.3): values go from the leaves to the root
  and back within the same step, so information crosses the whole body in one step, at the cost of
  2 × depth sequential module evaluations.
- **No exchange** (central): one controller reads every sensor in the same step.

The metrics below are stated for the first scheme and say how they change for the others.

### 6.3 Metric 1: information that must cross a cut in each control step

**Definition.** Split the parts into two groups *A* and *B* (a cut). The **cut load** is the number of bytes
per control step on links between *A* and *B*, in both directions. It is a property of the architecture,
counted without running it. For a central controller, the matching count is the sensor data and commands that
must reach and leave the one controller in each step.

**Example (erg, counted from its design record).** A leg's message carries 11 values (gravity direction 3,
angular velocity 3, foot contact 1, learned 4). On the wire it is 120 bytes: 24 bytes of header, 8 bytes of
count and per-point fields, 88 bytes of values (erg `docs/design/2026-11-24-robot-and-comparison.md`). The cut
between the front pair and the hind pair crosses two links of the ring, each used in both directions:
4 messages, **480 bytes per step**, or 24,000 bytes per second at 50 Hz (352 bytes per step if only the values
are counted). The matching count for erg's central form (all 12 servos on one bus) is to be taken from the
servo bus protocol; it is not counted here.

**Theory (to design).** The count above is what the design sends, not what the task needs. A lower bound on
what must cross the cut for a given task performance is the open question. Two classical references on
control with information spread over several controllers are candidates for the framework: Witsenhausen
(1968) and Wang and Davison (1973). Only their bibliographic details were checked in this run; their content
was not read, and no result of theirs is used yet.

### 6.4 Metric 2: how far influence travels in one step, compared with the task's time scale

**Definition.** Let *d*(*i*, *j*) be the number of links on the shortest path from part *i* to part *j*
in the communication graph, and *k* the delay of one message in control steps beyond the one-step minimum.
With one exchange per step, part *j*'s action can depend on part *i*'s sensors from step *t* no earlier than
step *t* + *d*(*i*, *j*)(1 + *k*). The **influence time** is the largest such delay over all pairs, times
*T*. It is compared with a time scale of the task, such as the duration of a step of a foot.

**Example (erg).** The ring of four legs has a diameter of 2 links (a leg and the diagonally opposite leg).
At *T* = 20 ms: 40 ms without extra delay, and up to 120 ms with erg's largest tested delay of 2 control steps
per message (erg `docs/design/2026-11-24-robot-and-comparison.md`). erg's reward uses an air time of 0.2 s for a
foot as its reference (`AIR_TARGET` in erg `erg/reward.py`). So information from one leg reaches the diagonal
leg in 0.2 to 0.6 of that time. For the central form the influence time is zero links (one step), apart from
sensor delay. For the scheme of Huang et al. it is also one step, but each step takes 2 × depth sequential
evaluations.

**Theory (to design).** Whether a task can tolerate a given influence time depends on how fast the body's
coupled motion changes. The candidate measure is the ratio of influence time to the shortest time over which
one leg's state affects another's through the body. How to obtain that time from a linearised model of the
body is to be worked out.

### 6.5 Metric 3: what each part can observe and act on

**Definition.** For each part *i*, list its **observation set**: its own sensors, plus the contents of its
neighbours' messages with their ages, plus anything relayed through those messages (only through learned
values, and one step older per link). Compare it with the central controller's, which is every sensor at the
current step.

**Example (erg).** A leg sees its three joints (position, speed, load), its own IMU and foot contact, and
from each of its two neighbours their gravity direction, angular velocity, foot contact and 4 learned values,
at least one step old. It sees nothing of the diagonal leg directly. Anything from that leg can arrive only
through a neighbour's learned values, at least two steps old.

**Theory (to design).** For a linearised model of the body, two questions follow. Can the body's state that
matters for the task be estimated from a part's observation set? And can the set of all parts, each acting
only on its own joints, steer the body as a central controller can? Wang and Davison (1973) are the candidate
reference for the second question (not yet read). A small worked example (a linearised quadruped standing,
CPU only) is planned before any claim is made.

### 6.6 Metric 4: error bounds when learned and classical parts are mixed

First draft, 2026-12-07. This is the theory side of the comparison named G2-R in pena-meta
(`decisions/2026-12-03-comparison-names-and-g2r.md`): an all-learned policy against a classical controller
with a learned correction.

**What dyne has proven, and for what** (dyne `docs-site/theory.md`, section "Learned regions that leave a
residual", commit `72cd64e`). For the explicit heat scheme, let Φ be one step with exact training. When
‖Φ‖∞ ≤ 1 and each step's learned output differs from the exact step by at most δ, the error after *n* steps
is at most the initial error plus *n*·δ. Dyne proves ‖Φ‖∞ ≤ 1 for its heat schemes (for example *r* ≤ 1/2
in one dimension, with classical and learned regions in any arrangement). It notes that the bound cannot be
improved in general and that it says the error grows no faster than the defects add up, not that it stays
small. This is a result for a linear field solver. It does not carry over to a robot as it stands.

**The same structure for control (to design).** Let the closed loop with the classical controller alone
be the reference, and let the learned correction change each step's command by at most δ. The bound has the
same form if the closed loop's one-step map, from a deviation in state to the deviation one step later, has
gain at most 1 in some norm. If the gain is at most λ < 1, the same argument gives a bound of
λⁿ times the initial error plus δ/(1 − λ), which does not grow with *n* *(elementary; our derivation)*.
For a legged robot the loop is nonlinear and switches with foot contacts, so such a gain holds at best
locally, for example for a linearised standing or walking cycle. Finding where it holds, and with which
norm, is the open part.

**What the metric would report.** For a given classical controller and task: the gain λ of the classical
loop (or that none below 1 was found), the largest correction δ the learned part makes, and the resulting
bound, next to the measured deviation. erg's base controller (erg `docs/design/2026-11-27-base-controller.md`)
is the first candidate classical part. This work follows erg's own G2-R experiments and does not repeat them.

### 6.7 Metric 5: how cost grows with the size of the body

First draft, 2026-12-07. Counts follow from the architecture and the body. With *P* parts, *N* joints and a
communication graph with *E* links:

| Quantity | Central network | Split, one exchange per step | Split, passes along a tree within a step (Huang et al.) |
|---|---|---|---|
| Inputs of one network | grow with *N* (all sensors) | fixed per part, plus its neighbours' messages | fixed per part, plus its children's or parent's messages |
| Arithmetic per step | first layer grows with *N* at fixed width; more if the width must grow with the body (not known) | *P* times one part's network | about 2*P* module evaluations |
| Messages per step | none | 2*E* (each link in both directions) | 2*E* |
| Influence time (6.4) | one step | diameter of the graph, in steps | one step, but 2 × depth sequential evaluations |

**The robots of gauss** (gauss `docs/design/2026-11-27-scope-and-comparison.md`, "The robots"):

| Robot | Joints | Unit of split control | Graph | Diameter (links) |
|---|---|---|---|---|
| Quadrupeds (three sizes) | 12 | per leg (4) | ring of 4 | 2 |
| Robot arm | 6–7 | per joint, neighbours along the chain | chain of 6–7 | 5–6 |
| Humanoid | 19–29 | per limb (5: two legs, two arms, torso) | star around the torso *(our reading of "neighbours in the body tree")* | 2 |

The arm is where the influence time is largest: with one exchange per step, the base joint hears from the
last joint only after 5–6 steps, while a central controller sees all joints in the same step. For erg's
quadruped the counted arithmetic is already lower for the central actor at this size (6.1: 47,232 against 13,344
FLOPs per robot step). How the comparison moves with size depends on how wide each network must be for the
task, which only training can tell; gauss's runs at three quadruped sizes will give the first data.

### 6.8 Boundaries between levels (hierarchical set-ups)

First draft, 2026-12-15. Hierarchical controllers (section 4.5) split the computation in time: an upper level
runs every *m* control steps and the lower level every step. gal treats the boundary between levels like a cut
between parts, so that the same metrics apply:

- **Load of the boundary (metric 1, measure D):** the values the upper level sends down per upper step, divided
  by *m*, gives values per control step. If the lower level's state goes up, it is counted the same way. If the two
  levels run on different devices, these are bytes on a link. If they run on one device, the values are still
  counted, as the interface's width, but no data is sent.
- **Lag of the boundary (metric 2, measure L):** a change sensed by the lower level reaches the upper level's output
  after up to *m* control steps, plus any message delay if the levels are on different devices. The lower level's
  reaction to its own sensors keeps the one-step delay. Both are stated in steps.
- **Computation (measure C):** the upper level's operations are divided by *m* per control step, and reported in
  the three columns of the shared definitions according to the device each level runs on.
- **Combined with splitting over the body:** with a slow whole-body level over fast per-part controllers, the
  influence time between two parts is the smaller of two paths. One is through their neighbours, at one link per
  step. The other is up to the upper level and back down, at most 2*m* steps plus message delay.

**Example (gauss's effect study, #21).** The base gait is a fixed upper level with no inputs. Its period is
0.45 s (gauss `gauss/gait.py`, `PERIOD`), and it is computed on each leg's own device. It sends nothing, and it
adds no lag to the legs' reaction to their sensors. Its computation is the classical part counted in the
first-comparison record (6 transcendental-function evaluations and 8 multiplications per leg per step). A
*learned* upper level, as in 4.5, would add both a load and a lag. That is where these definitions start to
matter.

## 7. Gaps gal should fill

First draft, 2026-12-08, drawn only from sections 4–6 of this note; evidence updated on 2026-12-18 with the
works of 4.3, 4.5 and 4.7 read in full since then (MetaMorph, Amorpheus, Jain et al., Residual Policy Learning,
Johannink et al.), and on 2026-12-24 for G3 with the works of 4.8. Each gap is still a working hypothesis, drawn from the works read so far, not a survey of
the whole field.

| # | Gap | Evidence in this note | What gal would add |
|---|---|---|---|
| G1 | The cost of running a controller is not reported next to its task performance | 4.4 (abstracts of the suites); 4.3 (no parameter counts, compute, inference time or message volume found in Huang et al.; MetaMorph reports parameters and training GPU-days, but not inference cost or latency); 4.5 and 4.7 (no computation counts or inference times found in Jain et al., Residual Policy Learning or Johannink et al.) | Counts that do not depend on the machine (5.1), bounds on GPU time, memory and energy (6.1), reported with every result |
| G2 | Structure comparisons ask about generalisation across bodies, not about what splitting costs or saves on one body | 4.3 (Huang et al., MetaMorph, Amorpheus) | The same body and task under each architecture, with cost and communication counted |
| G3 | Communication between parts is assumed perfect and instantaneous, or happens several times within a step | 4.3 (Huang et al.: two passes over the whole body per step); 6.2 (erg and gauss: one exchange per step, with delay and loss); 4.8 (works that do model delay or loss handle it within one fixed structure, between separate agents rather than parts of one body; Gama et al. tie hop count to information age but compare with a hand-derived central optimum; the delay survey reports no standard delay benchmark) | Cut load (6.3), influence time (6.4) and observation sets (6.5) as stated properties of each architecture, and runs under delay and loss: the delay margin (measure M of the shared definitions) compared **across** architectures at equal delay |
| G4 | A part failing, leaving or rejoining is not tested | 4.4; gal's measured metric 4 (section 5) | A shared protocol for failures, following erg's fault settings (erg `docs/design/2026-11-24-robot-and-comparison.md`, "Faults") and gauss's M4 (a controller that stops, holds its last target and comes back; reported with what one computer stopping does to the central form) |
| G5 | Mixing a classical controller with a learned correction has no stated error bound for robots | 6.6 (dyne's bound covers linear field solvers only) | The bound's structure for a closed loop, with the gain found or reported as not found, next to measured deviation |
| G6 | How the comparison moves with the size and kind of body is not counted | 6.7 | The scaling table filled for gauss's robots, with network widths taken from training |
| G7 | Comparisons of a classical part plus a learned correction against learning alone are made at equal data, not at equal computation | 4.7 (Residual Policy Learning and Johannink et al. report samples to a success level; their only cost figure is wall-clock time) | Both reading points of the shared definitions (equal data and equal computation), with the classical part's computation counted in C |
| G8 | Boundaries between levels of a hierarchy are not measured as interfaces | 4.5 (Heess et al. and Jain et al. state the boundary's size and rate, but report neither the data that crosses it nor the lag it adds) | Load and lag of the boundary (6.8), reported next to task results |

**Not claimed.** These gaps say what is missing from the works read so far. They do not say that any
architecture will gain or lose on them. In particular, 6.1 and 6.7 already show split control needing more
arithmetic than the central actor for erg's quadruped; such results are reported in the same way as any other.

**To check before relying on this list** (updated 2026-12-22; the full texts of MetaMorph, Amorpheus, three
hierarchical works and two classical-plus-learned works have been read): graph-network controllers (NerveNet);
section 3 of the delay survey (4.8, skimmed); benchmarks that
report inference cost on embedded hardware.

## 8. Proposed first comparison (for after 2027-02-21)

Two architectures, one task, CPU only, small enough to run in CI. Metrics and pass conditions are fixed
here before any measurement.

First draft, 2026-12-09. Nothing here is built before 2027-02-21. **The coordinator chose (a) first, then (b),
with (c) waiting for erg** (level 1, issue #2, comment of 2026-12-08). The design record of (a) is
[`../design/2026-12-10-first-comparison-gauss-forms.md`](../design/2026-12-10-first-comparison-gauss-forms.md);
it supersedes the pass conditions below.

**Options.**

| Option | Architectures and task | What it tests first | Cost and risk |
|---|---|---|---|
| (a) **gauss's quadruped forms, metrics first** | Neighbours-only split and central MLP on the 12-joint quadruped of erg's size, as defined in gauss | Gaps G1 and G3 (section 7): counts (5.1), GPU bounds (6.1), cut load, influence time and observation sets (6.3–6.5) computed from the architecture definitions, checked against the numbers already counted by hand in this note | Cheapest. No training in CI beyond a short smoke run. Overlaps with gauss's own runs, so the task results come from gauss at a pinned commit and gal adds only the metrics |
| (b) A planar chain of *N* joints (reaching) | Per-joint split along the chain against a central MLP, for *N* = 3, 5, 7 | Gaps G3 and G6: the influence time grows with *N* under one exchange per step (6.4, 6.7), so the effect on task performance can be measured against theory | New task and simulator setup; small enough for a CPU. Duplicates part of gauss's arm robot later |
| (c) Classical controller plus learned correction against all-learned (G2-R) | erg's base controller with a learned correction against an all-learned policy | Gap G5: the bound of 6.6 against measured deviation | Waits for erg's own G2-R experiments and design choice (pena-meta `decisions/2026-12-03-comparison-names-and-g2r.md`) |

**Recommendation: (a), then (b).** (a) is what gauss, gal's first user, needs. Its numbers can be checked
against values already in this note, and it needs no new task. (b) follows as the first comparison where gal
produces task results of its own, chosen because it isolates one effect (influence time) whose theory is
written down. (c) waits for erg, as decided.

**Pass conditions for (a), as first proposed** (superseded by the design record). They concern the harness,
not which architecture does better:

1. The counted quantities equal the hand counts. *Correction (2026-12-11):* the first version of this item
   listed erg's actors (48 × 48, ReLU: 47,232 against 13,344 FLOPs per robot step; 480 bytes across the
   front/hind cut). Those are erg's numbers, not those of gauss's forms, which (a) compares. gauss's forms use
   a central network of 61 → 256 → 128 → 64 → 12 and a split network of 36 → *w* → *w* → 7 with ELU, and
   messages of 5 values. Their hand counts are in the design record (for example 57,344 multiply-adds per step
   for the central form, and 9,600 for the split form at *w* = 32).
2. Every count is cross-checked by a second method (for FLOPs, PyTorch's FLOP counter, 5.1), and the two agree
   exactly.
3. The same inputs give bit-identical outputs on repeated runs on one machine; whether results must also be
   bit-identical across operating systems is decided in the first implementation issue (CLAUDE.md, design
   premises).
4. The whole check runs in CI on Linux, macOS and Windows on CPUs, in a time to be fixed in that issue.
5. Results are reported for both forms in the same table, whichever form comes out ahead on each metric.

## 9. Open questions

Questions for the coordinator (level 1) or the maintainer (level 2), each with options and a recommendation.

1. *Decided by the maintainer on 2026-12-13: option (a), after 2027-02-21; until then gal uses lower bounds
   from operation counts only and spends no money* (issue #2). **A short calibration on a real GPU (level 2: it
   costs money).** Rent one cloud GPU for about three hours
   to measure kernel launch time, reached bandwidth and arithmetic rate for erg's two actors at batch sizes
   from 1 to about 65,000 rows, and power when idle and under load, so that 6.1's estimates become bounds.
   Options: (a) after 2027-02-21, when the first CPU harness exists and the scripts can be reused;
   (b) earlier, as a standalone script; (c) not at all, keeping only lower bounds and labelled estimates.
   **Recommendation: (a)**, because gal does no implementation before 2027-02-21 and the harness gives the
   same networks for free. The price is to be quoted from the provider at the time; spending is recorded
   outside the public repository.
2. **Which first comparison (level 1).** *Answered by the coordinator on 2026-12-08: (a) first, then (b);
   (c) waits for erg.* Design record of (a): issue #14.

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
- E. Todorov, T. Erez, Y. Tassa, "MuJoCo: A physics engine for model-based control", *2012 IEEE/RSJ
  International Conference on Intelligent Robots and Systems*, 5026–5033 (2012), DOI
  [10.1109/IROS.2012.6386109](https://doi.org/10.1109/IROS.2012.6386109). Checked with Crossref.
- G. Brockman et al. (7 authors), "OpenAI Gym", arXiv [1606.01540](https://arxiv.org/abs/1606.01540) (2016).
  Abstract page read.
- Y. Tassa et al. (12 authors), "DeepMind Control Suite", arXiv [1801.00690](https://arxiv.org/abs/1801.00690)
  (2018). Abstract page read.
- T. Yu et al. (10 authors), "Meta-World: A Benchmark and Evaluation for Multi-Task and Meta Reinforcement
  Learning", arXiv [1910.10897](https://arxiv.org/abs/1910.10897) (2019, revised 2021; first at CoRL 2019
  according to the arXiv comments). Abstract page read.
- Y. Zhu et al. (9 authors), "robosuite: A Modular Simulation Framework and Benchmark for Robot Learning",
  arXiv [2009.12293](https://arxiv.org/abs/2009.12293) (2020, revised 2025). Abstract page read.
- W. Huang, I. Mordatch, D. Pathak, "One Policy to Control Them All: Shared Modular Policies for
  Agent-Agnostic Control", arXiv [2007.04976](https://arxiv.org/abs/2007.04976) (2020; ICML 2020 according to
  the arXiv comments). Abstract page and full text (v1 PDF) read.
- V. Makoviychuk et al. (11 authors), "Isaac Gym: High Performance GPU-Based Physics Simulation For Robot
  Learning", arXiv [2108.10470](https://arxiv.org/abs/2108.10470) (2021). Abstract page read.
- N. Rudin, D. Hoeller, P. Reist, M. Hutter, "Learning to Walk in Minutes Using Massively Parallel Deep
  Reinforcement Learning", arXiv [2109.11978](https://arxiv.org/abs/2109.11978) (2021; CoRL 2021 according to
  the arXiv comments). Abstract page read.
- A. Gupta, L. Fan, S. Ganguli, L. Fei-Fei, "MetaMorph: Learning Universal Controllers with Transformers",
  arXiv [2203.11931](https://arxiv.org/abs/2203.11931) (2022; ICLR 2022 according to the arXiv comments and
  the paper's header). Abstract page and full text (arXiv PDF) read.
- V. Kurin, M. Igl, T. Rocktäschel, W. Boehmer, S. Whiteson, "My Body is a Cage: the Role of Morphology in
  Graph-Based Incompatible Control", arXiv [2010.01856](https://arxiv.org/abs/2010.01856) (2020, revised 2021;
  ICLR 2021 according to the arXiv comments and the paper's header). Abstract page and full text (arXiv PDF)
  read.
- Heess et al. (6 authors), "Learning and Transfer of Modulated Locomotor Controllers", arXiv
  [1610.05182](https://arxiv.org/abs/1610.05182) (2016). Abstract page and full text (arXiv PDF) read.
- Nachum, Gu, Lee, Levine, "Data-Efficient Hierarchical Reinforcement Learning", arXiv
  [1805.08296](https://arxiv.org/abs/1805.08296) (2018; NeurIPS 2018 according to the arXiv comments). Abstract
  page and full text (arXiv PDF, v4) read.
- Jain, Iscen, Caluwaerts, "Hierarchical Reinforcement Learning for Quadruped Locomotion", arXiv
  [1905.08926](https://arxiv.org/abs/1905.08926) (2019). Abstract page and full text (arXiv PDF) read.
- Peng, Berseth, Yin, Van De Panne, "DeepLoco", *ACM Transactions on Graphics* 36(4), 1–13 (2017),
  DOI [10.1145/3072959.3073602](https://doi.org/10.1145/3072959.3073602). Bibliographic details checked with
  Crossref; content not read.
- Silver, Allen, Tenenbaum, Kaelbling, "Residual Policy Learning", arXiv
  [1812.06298](https://arxiv.org/abs/1812.06298) (2018). Abstract page and full text (arXiv PDF) read.
- Johannink, Bahl, Nair, Luo et al. (9 authors), "Residual Reinforcement Learning for Robot Control", arXiv
  [1812.03201](https://arxiv.org/abs/1812.03201) (2018). Abstract page and full text (arXiv PDF) read.
- Gama, Tolstaya, Ribeiro, "Graph Neural Networks for Decentralized Controllers", arXiv
  [2003.10280](https://arxiv.org/abs/2003.10280) (2020, v2). Abstract page and full text (arXiv PDF, v2) read.
- Gao, Liang, Hao, Ke, "Communication Gain and Delay Cost Under Cross-Timestep Delays in Cooperative Multi-Agent
  Reinforcement Learning", arXiv [2604.03785](https://arxiv.org/abs/2604.03785) (2026, v3). Abstract page and full
  text (arXiv PDF, v3) read.
- Mednikov, Gal, "Decoupled Delay Compensation: Enhancing Pre-trained MARL Policies via Learned Dynamics
  Filtering", arXiv [2605.26286](https://arxiv.org/abs/2605.26286) (2026). Abstract page and full text (arXiv
  PDF, v1) read.
- Alves Neto, "Reinforcement Learning for Control Systems with Time Delays: A Comprehensive Survey", arXiv
  [2602.00399](https://arxiv.org/abs/2602.00399) (2026). Abstract page and full text (arXiv PDF, v1) read; sections
  2, 4 and 5 closely, section 3 skimmed.
- C. Sferrazza et al. (5 authors), "HumanoidBench: Simulated Humanoid Benchmark for Whole-Body Locomotion and
  Manipulation", arXiv [2403.10506](https://arxiv.org/abs/2403.10506) (2024). Abstract page read.
- H. S. Witsenhausen, "A Counterexample in Stochastic Optimum Control", *SIAM Journal on Control* 6(1),
  131–147 (1968), DOI [10.1137/0306011](https://doi.org/10.1137/0306011). Bibliographic details checked with
  Crossref; content not read.
- S.-H. Wang, E. J. Davison, "On the stabilization of decentralized control systems", *IEEE Transactions on
  Automatic Control* 18(5), 473–478 (1973), DOI [10.1109/TAC.1973.1100362](https://doi.org/10.1109/TAC.1973.1100362).
  Bibliographic details checked with Crossref; content not read.
- erg at commit `f641381`: `erg/env.py` (`_exchange`: one exchange per control step), `erg/reward.py`
  (`AIR_TARGET`), `docs/design/2026-11-24-robot-and-comparison.md` (message contents and size, control period,
  tested delays), `docs/design/2026-11-25-expected-differences.md` (the ring of neighbours).
- gauss at commit `ed5690b`: `docs/design/2026-11-27-scope-and-comparison.md` (forms compared); at commit
  `10d835f`: the same record ("The robots") and `gauss/env.py` (message timing and neighbours).
- dyne at commit `72cd64e`: `docs-site/theory.md` (the bound for learned regions that leave a residual) and
  `theory/guarantee/README.md`.
- erg, `docs/design/2026-11-27-base-controller.md` (named as a candidate classical part; not read in detail).
- erg, `docs/design/2026-11-26-training.md` at commit `3bbd1c3`: actor and critic sizes (read in full).
- PyTorch, `torch/utils/flop_counter.py` on the `main` branch,
  <https://github.com/pytorch/pytorch/blob/main/torch/utils/flop_counter.py>: the counting conventions above
  (matrix multiplication 2·m·n·k; operators without a registered formula add zero FLOPs). Read from the source,
  about the first four fifths of the file; the documentation site could not be reached from the cloud session.
