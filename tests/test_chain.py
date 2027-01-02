import unittest

from gal.chain import MassChain


class ChainTests(unittest.TestCase):
    def test_uncontrolled_chain_keeps_moving(self):
        task = MassChain(n=4, seed=3, damping=0.0)
        start = task.error()
        for _ in range(50):
            task.step([0.0] * 4)
        self.assertNotEqual(task.error(), start)

    def test_forces_are_clipped(self):
        a, b = MassChain(n=2, seed=0), MassChain(n=2, seed=0)
        a.step([1e6, -1e6])
        b.step([a.force_limit, -a.force_limit])
        self.assertEqual((a.x, a.v), (b.x, b.v))

    def test_needs_two_masses(self):
        with self.assertRaises(ValueError):
            MassChain(n=1)


if __name__ == "__main__":
    unittest.main()
