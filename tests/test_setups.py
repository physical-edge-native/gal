import unittest

from gal.chain import MassChain
from gal.counts import CountingMLP, delay_steps, mlp_counts, reach
from gal.links import LinkModel, Network
from gal.setups import Central, StructureNative, neighbour_update_steps, run

FAULTY = LinkModel(loss=0.2, delay=1, jitter=1)


def episode(setup_cls, link=FAULTY, stops=(("p2", 100, 200),), steps=300):
    task = MassChain(n=5, seed=1)
    net = Network(link, seed=2)
    for device, a, b in stops:
        net.stop(device, a, b)
    trace = run(setup_cls(5), task, net, steps)
    return trace, net


class DeterminismTests(unittest.TestCase):
    # Golden values: only +, -, *, / and comparisons are used on floats and all randomness comes from
    # random.Random, so these must match bit for bit on Linux, macOS and Windows (decided in #52).
    GOLDEN = {
        Central: ("0x1.8715e87404f7ep-17", 2900, 620, 78),
        StructureNative: ("0x1.07ce94701354ep-20", 5090, 1067, 87),
    }

    def test_same_seed_same_result(self):
        for cls in (Central, StructureNative):
            a, _ = episode(cls)
            b, _ = episode(cls)
            self.assertEqual(a.errors, b.errors)

    def test_golden_values(self):
        for cls, (err, sent, lost, discarded) in self.GOLDEN.items():
            trace, net = episode(cls)
            self.assertEqual(
                (trace.errors[-1].hex(), net.sent, net.lost, net.discarded), (err, sent, lost, discarded), cls.name
            )


class SetupTests(unittest.TestCase):
    def test_both_hold_the_chain_without_faults(self):
        for cls in (Central, StructureNative):
            trace, _ = episode(cls, link=LinkModel(), stops=())
            self.assertLess(trace.errors[-1], 1e-4 * trace.errors[0], cls.name)

    def test_both_pay_for_the_links(self):
        for cls in (Central, StructureNative):
            _, net = episode(cls, stops=())
            self.assertGreater(net.sent, 0, cls.name)
            self.assertGreater(net.lost, 0, cls.name)

    def test_global_or_central_device_stopped(self):
        # R-g and its counterpart: the run goes on and the chain is held again after the device comes back.
        for cls, device in ((StructureNative, "global"), (Central, "centre")):
            trace, _ = episode(cls, link=LinkModel(), stops=((device, 100, 200),), steps=400)
            self.assertLess(trace.errors[-1], 1e-3 * max(trace.errors[100:200]), cls.name)

    def test_neighbour_update(self):
        trace, _ = episode(StructureNative, link=LinkModel(), stops=(("p2", 100, 200),), steps=400)
        self.assertTrue(all(trace.neighbours_ok[:100]))
        self.assertEqual(neighbour_update_steps(trace, 100), 4)  # timeout 3: silent for more than 3 steps
        self.assertEqual(neighbour_update_steps(trace, 200), 1)
        self.assertTrue(all(trace.neighbours_ok[202:]))


class CountTests(unittest.TestCase):
    def test_two_methods_agree(self):
        for sizes in ([38, 32, 32, 7], [63, 256, 128, 64, 12], [3, 1]):
            macs, params = mlp_counts(sizes)
            net = CountingMLP(sizes)
            net.forward([0.5] * sizes[0])
            self.assertEqual((net.macs, net.parameters()), (macs, params))

    def test_known_counts(self):
        # gal design record 2026-12-10: the central network 63-256-128-64-12 has 57,856 multiply-adds, 58,316 parameters.
        self.assertEqual(mlp_counts([63, 256, 128, 64, 12]), (57856, 58316))

    def test_reach(self):
        central, snm = reach(Central(5)), reach(StructureNative(5))
        self.assertEqual(max(central.values()), 1.0)
        self.assertEqual(central["centre"], 1.0)
        self.assertEqual(max(snm.values()), 0.2)
        self.assertEqual(snm["global"], 0.0)  # K-g: no command waits on the global model in this wiring

    def test_delay_steps(self):
        link = LinkModel(delay=1)
        self.assertEqual(delay_steps("central", link), {"own": 4, "neighbour": 4})
        self.assertEqual(delay_steps("structure_native", link), {"own": 0, "neighbour": 2})


if __name__ == "__main__":
    unittest.main()
