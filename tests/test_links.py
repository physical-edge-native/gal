import unittest

from gal.links import BASE_DELAY, LinkModel, Network


class LinkTests(unittest.TestCase):
    def test_timing_without_faults(self):
        net = Network(LinkModel(delay=2), seed=0)
        net.send(10, "a", "b", "x")
        for t in range(10, 10 + BASE_DELAY + 2):
            self.assertEqual(net.receive(t, "b"), {})
        self.assertEqual(net.receive(10 + BASE_DELAY + 2, "b"), {"a": "x"})

    def test_newest_message_kept(self):
        net = Network(LinkModel(), seed=0)
        net.send(0, "a", "b", 1)
        net.send(1, "a", "b", 2)
        self.assertEqual(net.receive(5, "b"), {"a": 2})

    def test_loss_is_seeded(self):
        def lost(seed):
            net = Network(LinkModel(loss=0.3), seed=seed)
            for t in range(1000):
                net.send(t, "a", "b", t)
            return net.lost

        self.assertEqual(lost(1), lost(1))
        self.assertTrue(200 < lost(1) < 400)

    def test_stopped_device_sends_and_receives_nothing(self):
        net = Network(LinkModel(), seed=0)
        net.stop("b", 5, 10)
        net.send(4, "a", "b", "arrives while b is stopped")
        net.send(5, "b", "a", "not sent")
        self.assertEqual(net.receive(7, "b"), {})
        self.assertEqual(net.receive(10, "b"), {})
        self.assertEqual(net.discarded, 1)
        self.assertEqual(net.receive(20, "a"), {})
        self.assertEqual(net.sent, 1)

    def test_bad_models_rejected(self):
        with self.assertRaises(ValueError):
            LinkModel(loss=1.5)
        with self.assertRaises(ValueError):
            LinkModel(delay=-1)


if __name__ == "__main__":
    unittest.main()
