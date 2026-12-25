import unittest
from orbit_pet.monitor import GPU, Metrics, ActivityTracker, parse_gpus, collect

class MonitorTests(unittest.TestCase):
    def metrics(self, util):
        return Metrics(10,25,8,32,(GPU("RTX 5060 Ti",util,48,2000,16384),))

    def test_parser(self):
        self.assertEqual(parse_gpus("RTX 5060 Ti, 12, 43, 2500, 16384\ninvalid")[0].total_mib,16384)
        self.assertEqual(parse_gpus("bad, N/A, 2, 3, 4"),())

    def test_transition(self):
        tracker=ActivityTracker()
        for util in [1,80,90,10,10]:
            self.assertFalse(tracker.update(self.metrics(util)))
        self.assertTrue(tracker.update(self.metrics(10)))
        self.assertFalse(tracker.update(self.metrics(10)))

    def test_unavailable_gpu_resets(self):
        tracker=ActivityTracker()
        tracker.update(self.metrics(90))
        tracker.update(self.metrics(90))
        tracker.update(Metrics(10,10,2,32))
        for _ in range(3):
            self.assertFalse(tracker.update(self.metrics(2)))

    def test_collect(self):
        m=collect()
        self.assertTrue(0<=m.cpu<=100)
        self.assertGreater(m.ram_total_gib,0)

    def test_summary(self):
        self.assertIn("16.0 GiB",self.metrics(10).summary())
