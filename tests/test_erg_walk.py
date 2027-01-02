"""Tests of gal's faults and counters on erg's walking policies (#58).

Skipped unless numpy, torch, mujoco and erg (at gal.erg_walk.ERG_COMMIT, via ERG_PATH) are available, so the
standard-library CI does not need them. Run with: ERG_PATH=<erg checkout> python -m unittest tests.test_erg_walk
"""

import unittest

try:
    import numpy as np
    import torch

    from gal import erg_walk as W
    from gal.links import LinkModel

    HAVE = True
except ImportError:  # numpy, torch, mujoco or erg missing
    HAVE = False


@unittest.skipUnless(HAVE, "needs numpy, torch, mujoco and erg (set ERG_PATH)")
class ErgWalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.policies = {arm: W.make_policy(arm, seed=0) for arm in ("C0", "R", "N2")}

    def test_no_faults_reproduces_ergs_network(self):
        # The per-device computation equals erg's batched PerLegNet.mean on the same observations, to float32
        # rounding: a single vector and a batch of one go through different matrix kernels, so bit equality is not
        # expected; 1e-6 is about 30 float32 ulps at these magnitudes.
        from erg.walk import env as E

        model, cfg = self.policies["R"]
        rec = []
        orig = E.WalkEnv.step

        def step(env, a):
            rec.append((env._obs().copy(), np.array(a)))
            return orig(env, a)

        E.WalkEnv.step = step
        try:
            W.run_structure_native(model, cfg, W.Faults(), seed=1, steps=40)
        finally:
            E.WalkEnv.step = orig
        with torch.no_grad():
            for obs, a in rec:
                ref = model.to_env(model.mean(torch.as_tensor(obs, dtype=torch.float32)[None]))[0].numpy()
                self.assertLess(float(np.abs(ref - a).max()), 1e-6)

    def test_same_seed_same_result(self):
        f = W.Faults(link=LinkModel(loss=0.1, delay=1, jitter=1), stops=(("leg2", 10, 30),))
        for arm, run in (("C0", W.run_central), ("R", W.run_structure_native)):
            model, cfg = self.policies[arm]
            a, _ = run(model, cfg, f, seed=3, steps=60)
            b, _ = run(model, cfg, f, seed=3, steps=60)
            self.assertEqual((a.lin_err, a.yaw_err, a.steps), (b.lin_err, b.yaw_err, b.steps), arm)

    def test_central_pays_for_links_and_damps_without_commands(self):
        model, cfg = self.policies["C0"]
        ep, net = W.run_central(model, cfg, W.Faults(stops=(("centre", 10, 40),)), seed=1, steps=60)
        self.assertGreater(net.sent, 0)
        # Commands stop after step 10; each board damps once it has been silent for more than TIMEOUT_STEPS.
        for i in range(4):
            self.assertGreater(ep.damped[W.leg(i)], 0)
        _, net_ideal = W.run_central(model, cfg, W.Faults(), seed=1, steps=20, ideal=True)
        self.assertEqual(net_ideal.sent, 0)

    def test_global_model_stopped_damps_nothing(self):
        # The legs still hear their neighbours, so no board reaches the timeout.
        model, cfg = self.policies["R"]
        ep, _ = W.run_structure_native(model, cfg, W.Faults(stops=(("global", 10, 50),)), seed=1, steps=60)
        self.assertEqual(sum(ep.damped.values()), 0)

    def test_stopped_board_goes_limp_and_model_is_restored(self):
        model, cfg = self.policies["R"]
        from erg.walk import env as E

        env = E.WalkEnv(seed=1, config=cfg)
        before = env.m.actuator_forcerange.copy()
        boards = W._Boards(env)
        boards.apply(np.zeros(env.nu), ["limp", "run", "run", "run"])
        self.assertTrue((env.m.actuator_forcerange[env.leg_act[0]] == 0).all())
        boards.restore()
        self.assertTrue((env.m.actuator_forcerange == before).all())

    def test_push_only_in_its_window(self):
        from erg.walk import env as E

        model, cfg = self.policies["C0"]
        env = E.WalkEnv(seed=1, config=cfg)
        f = W.Faults(push=(5, 2, (3.0, 0.0)))
        W._push(env, f, 4)
        self.assertEqual(float(np.abs(env.d.xfrc_applied).sum()), 0.0)
        W._push(env, f, 5)
        self.assertEqual(float(env.d.xfrc_applied[1, 0]), 3.0)
        W._push(env, f, 7)
        self.assertEqual(float(np.abs(env.d.xfrc_applied).sum()), 0.0)

    def test_neighbour_rebuild(self):
        # Condition 3: without faults, re-routing changes nothing; with a stopped board, the slots move to the
        # diagonal leg after the timeout and back when the board is heard again.
        model, cfg = self.policies["R"]
        plain, _ = W.run_structure_native(model, cfg, W.Faults(), seed=1, steps=30)
        rebuilt, _ = W.run_structure_native(model, cfg, W.Faults(rebuild=True), seed=1, steps=30)
        self.assertEqual(plain.lin_err, rebuilt.lin_err)
        ep, _ = W.run_structure_native(model, cfg, W.Faults(rebuild=True, stops=(("leg2", 20, 60),)), seed=1, steps=80)
        self.assertTrue(all(ep.slots_ok[:20]))
        self.assertEqual(W.neighbour_update_steps(ep, 20), W.TIMEOUT_STEPS + 1)
        self.assertEqual(W.neighbour_update_steps(ep, 60), 1)
        self.assertTrue(all(ep.slots_ok[61:]))

    def test_counts_two_methods(self):
        # Method 2: count the multiply-adds of every Linear call during one steady control step, with hooks.
        for arm in ("C0", "R", "N2"):
            model, cfg = self.policies[arm]
            calls = []
            hooks = [m.register_forward_hook(lambda mod, i, o: calls.append(mod.in_features * mod.out_features))
                     for m in model.modules() if isinstance(m, torch.nn.Linear) and m is not None]
            run = W.run_central if arm == "C0" else W.run_structure_native
            try:
                kw = {"ideal": True} if arm == "C0" else {}
                run(model, cfg, W.Faults(), seed=1, steps=2, **kw)
                two = sum(calls)
                calls.clear()
                run(model, cfg, W.Faults(), seed=1, steps=3, **kw)
                three = sum(calls)
            finally:
                for h in hooks:
                    h.remove()
            c = W.counts(model)
            self.assertEqual(three - two, sum(d["macs"] for d in c["devices"].values()), arm)

    def test_known_sizes(self):
        self.assertEqual(W.counts(self.policies["C0"][0])["stored_params"], 57804)  # erg's record: 57,804
        c = W.counts(self.policies["R"][0])
        self.assertEqual((c["devices"]["leg0"]["params"], c["devices"]["global"]["params"]), (7564, 1072))
        self.assertEqual(c["stored_params"], 4 * 7564 + 1072)
        self.assertEqual(W.reach(self.policies["C0"][0])["centre"], 1.0)
        self.assertEqual(max(W.reach(self.policies["R"][0]).values()), 0.25)


if __name__ == "__main__":
    unittest.main()
