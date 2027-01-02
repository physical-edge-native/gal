"""Tests of the comparison runner (#68) on untrained policies. Skipped unless numpy, torch, mujoco and erg are present."""

import unittest

try:
    import torch

    from gal import compare_walk as C
    from gal import erg_walk as W

    HAVE = True
except ImportError:
    HAVE = False


@unittest.skipUnless(HAVE, "needs numpy, torch, mujoco and erg (set ERG_PATH)")
class CompareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.snm = C.untrained("R", "R", "snm")
        cls.central = C.untrained("C0 links", "C0", "central-links")

    def test_command_is_held(self):
        ep, _ = self.snm.run(W.Faults(), 0, 30, command_fn=lambda t: (0.1, 0.0, 0.0))
        self.assertEqual(len(ep.vx), ep.steps)

    def test_margin_not_defined_when_delay_zero_fails(self):
        # An untrained policy stands still, so L1 fails at delay 0: M is "not defined" (None), not 0.
        self.assertIsNone(C.margin({0: self.snm}, "l1l3", max_delay=1, need=1))

    def test_hypotheses_shape(self):
        r_s = {"w1": [{"lin_err_mps": 0.1}], "counts": W.counts(self.snm.model), "reach": W.reach(self.snm.model),
               "M": None, "global_stop": [{"fell": False}] * 5}
        r_c = {"w1": [{"lin_err_mps": 0.09}]}
        h = C.hypotheses(r_s, r_c)
        self.assertEqual((h["H1"], h["H2"], h["H3"], h["H4"]), (True, True, True, True))
        self.assertEqual(h["H5"], "undecided (M not defined)")

    def test_differ_rule(self):
        self.assertTrue(C.differ([0.0, 0.01, 0.02, 0.0, 0.01], [0.1, 0.2, 0.3, 0.15, 0.12]))
        self.assertFalse(C.differ([0.0, 0.2, 0.02, 0.0, 0.01], [0.1, 0.2, 0.3, 0.15, 0.12]))
        self.assertFalse(C.differ([0.0] * 4, [1.0] * 4))  # fewer than 5 seeds: no difference can be claimed

    def test_fall_share_shape(self):
        r = C.fall_share({0: self.snm}, episodes=2, total_s=0.2)
        self.assertEqual(r[0]["episodes"], 2)
        self.assertTrue(0.0 <= r[0]["fall_share"] <= 1.0)

    def test_margins_per_seed(self):
        # An untrained policy stands still: L1 fails at delay 0 (not defined); it does not fall (L3 holds).
        m = C.margins_per_seed({0: self.snm}, "l1l3", max_delay=1)
        self.assertIsNone(m[0])
        mf = C.margins_per_seed({0: self.snm}, "l3", max_delay=1)
        self.assertEqual(mf[0], 1)
        self.assertEqual(C.margin_values({0: None, 1: 3}), [-1, 3])

    def test_stop_tests_run(self):
        r = C.stop_test(self.snm, W.leg(2), 0, stop_s=0.2, after_s=0.2, rebuild=True)
        self.assertIn("u_stop", r)
        r = C.stop_test(self.central, W.CENTRE, 0, stop_s=0.2, after_s=0.2)
        self.assertIn("fell", r)


if __name__ == "__main__":
    unittest.main()
