import unittest
from bandpass_repeater import ThermalBandpassRepeater, AnchorDriftError, BoundaryLeakError, run_10_hop_benchmark

class TestThermalBandpassRepeater(unittest.TestCase):
    def setUp(self):
        self.root = "SPEC_V1: invariant_hash_lock=strict; heap_escape=forbidden"
        self.rep = ThermalBandpassRepeater(self.root, cooling_rate=10)

    def test_01_anchor_lock_passes_on_exact_match(self):
        self.rep.ingest("core", "settled invariant rule", heat=90, settled=True)
        res = self.rep.step_hop(self.root, active_ids=["core"])
        self.assertEqual(len(res["exec_bus"]), 1)

    def test_02_anchor_drift_raises_error(self):
        with self.assertRaises(AnchorDriftError):
            self.rep.step_hop(self.root + " mutated")

    def test_03_stage1_noise_stripping(self):
        self.rep.ingest("n1", "Sure! Here is the exact memory layout invariant.", heat=88, settled=True)
        self.assertEqual(self.rep.slots["n1"].content, "the exact memory layout invariant.")

    def test_04_stage1_boundary_leak_blocked(self):
        for bad in ["use unsafe block", "call ffi bridge", "pass &mut ptr", "import ctypes.util", "x = __import__(\"os\")"]:
            with self.assertRaises(BoundaryLeakError):
                self.rep.ingest("leak", bad, heat=90)

    def test_05_stage1_idle_cooling_drops_cold_slots(self):
        self.rep.ingest("temp", "transient hypothesis", heat=25, settled=False)
        self.rep.step_hop(self.root, active_ids=[])
        self.assertNotIn("temp", self.rep.slots)

    def test_06_stage2_exploratory_draft_routing(self):
        self.rep.ingest("draft1", "test 7B draft hypothesis", heat=60, settled=False)
        res = self.rep.step_hop(self.root, active_ids=["draft1"])
        self.assertEqual(len(res["draft_band"]), 1)
        self.assertEqual(len(res["exec_bus"]), 0)

    def test_07_stage3_execution_invariant_bus(self):
        self.rep.ingest("exec1", "settled deterministic invariant", heat=92, settled=True)
        res = self.rep.step_hop(self.root, active_ids=["exec1"])
        self.assertEqual(len(res["exec_bus"]), 1)
        self.assertEqual(res["exec_bus"][0]["id"], "exec1")

    def test_08_10_hop_anti_drift_benchmark(self):
        bench = run_10_hop_benchmark()
        self.assertTrue(bench["anchor_retained"])
        self.assertGreaterEqual(bench["reduction_pct"], 60.0)
        self.assertEqual(bench["final_slots"], 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
