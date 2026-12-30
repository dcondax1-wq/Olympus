"""Did a new build get slower? The real measuring of tools/jarvis_speed.py, and what it does with one odd run (J699).
    python -X utf8 -m tests.catalog.test_baseline"""
import contextlib, io, json, pathlib, tempfile, unittest
from tools import jarvis_speed as V


class Baseline(unittest.TestCase):
    def setUp(self): self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup); self.path = pathlib.Path(self.dir.name, "speed.json")
    def go(self, *a, run):
        o = io.StringIO()
        with contextlib.redirect_stdout(o): c = V.main(list(a), run, self.path)
        return c, o.getvalue()

    def test_J699_normal(self):
        real = V.one(); self.assertTrue(20 < real["start"] < 60000 and 0 < real["search"] < 5000 and 10 < real["memory"] < 4000, real)          # a real engine, a real search, real memory
        c, t = self.go(run=lambda: dict(real)); self.assertEqual(0, c); self.assertIn("Kept as the baseline", t); self.assertEqual(real["memory"], round(json.loads(self.path.read_text())[V.machine()]["memory"], 2) and real["memory"])
        c, t = self.go(run=lambda: dict(real)); self.assertEqual(0, c, t); self.assertIn("Nothing got slower.", t); self.assertIn("compared with", t)
        slow = {"start": real["start"] * 2 + 400, "search": real["search"] * 3 + 10, "memory": real["memory"] * 1.6 + 30}; was = self.path.read_text(); c, t = self.go(run=lambda: dict(slow)); self.assertEqual(1, c)
        self.assertRegex(t, r"First answer after the start: .+ was .+ \(\+\d+%\) SLOWER"); self.assertRegex(t, r"One search .+ SLOWER"); self.assertRegex(t, r"Memory it holds: .+ BIGGER"); self.assertIn("3 got worse.", t); self.assertEqual(was, self.path.read_text())          # a worse build never becomes the baseline by itself

    def test_J699_edge(self):
        ok = {"start": 300.0, "search": 2.0, "memory": 60.0}; V.save({"values": ok, "runs": 3}, self.path); L = [dict(ok), {**ok, "start": 4200.0}, dict(ok), {**ok, "start": 310.0}]; n = []
        def run(): n.append(1); return L[len(n) - 1]
        c, t = self.go(run=run); self.assertEqual(4, len(n)); self.assertEqual(0, c, t); self.assertRegex(t, r"one run took 4,200 ms, the others about 300 ms\. Measured again\."); self.assertIn("4 runs", t)
        n.clear(); L[:] = [{**ok, "start": 900.0}] * 8; c, t = self.go(run=run); self.assertEqual(1, c, "slow every time is slow, not odd"); self.assertEqual(3, len(n)); self.assertIn("SLOWER", t)
        n.clear(); L[:] = [dict(ok), dict(ok), *[{**ok, "start": 5000.0}] * 9]; c, t = self.go(run=run); self.assertLessEqual(len(n), 3 + V.MOST)          # it does not measure for ever


if __name__ == "__main__": unittest.main()
