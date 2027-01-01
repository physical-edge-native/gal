"""Tests of the quadruped measures (#63). Skipped unless numpy, mujoco and erg are available (set ERG_PATH)."""

import unittest

try:
    from gal import quad_measures as Q
    from erg import gait

    HAVE = True
except ImportError:
    HAVE = False


def trot(t, env):
    return gait.trot_targets(t, float(env.command[0]))


@unittest.skipUnless(HAVE, "needs numpy, torch, mujoco and erg (set ERG_PATH)")
class QuadMeasureTests(unittest.TestCase):
    def test_deterministic(self):
        a = Q.w678(trot, 1, seconds=2.0, settle_s=0.5)
        b = Q.w678(trot, 1, seconds=2.0, settle_s=0.5)
        self.assertEqual(a, b)

    def test_gravity_and_push_restored(self):
        env = Q.make_env(0)
        Q.run(env, trot, lambda k: (0.1, 0.0, 0.0), 20, push=(2, 3, 1.0, 0.0), gravity_tilt=(0.1, 0.0))
        self.assertEqual(tuple(env.m.opt.gravity), (0.0, 0.0, -Q.G))
        self.assertEqual(float(abs(env.d.xfrc_applied).sum()), 0.0)

    def test_tilted_gravity_is_a_slope(self):
        # Tilting gravity by a towards heading 0 is a slope rising towards +x: gravity pulls towards -x.
        env = Q.make_env(0)
        seen = []
        Q.run(env, lambda t, e: seen.append(tuple(e.m.opt.gravity)) or e.stand, lambda k: (0.0, 0.0, 0.0), 1,
              gravity_tilt=(0.2, 0.0))
        self.assertLess(seen[0][0], 0.0)


if __name__ == "__main__":
    unittest.main()
