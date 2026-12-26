"""s-redteam (wave 12-26): the rebuilt numbers in REPORT.md still come out of the code, and no signal sees the future. No network, about 10 s."""
import json, os, sys, unittest
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-redteam")
sys.path.insert(0, LANE)
import step1_rules as S


class RedTeam(unittest.TestCase):
    def test_rebuilt_numbers(self):
        for nm, a, y in (("C1_IBX", 13242, 6518), ("C2_IB1214", 4803, 2413), ("C3_ODflat", 7525, 795), ("C4_OD", 11337, -547), ("C7_O5", 16178, 2392)):
            t = S.table(S.run(S.m, S.signals(S.m, S.R[nm])))
            self.assertEqual((t["A"]["net"], t["2026"]["net"]), (a, y), nm)

    def test_no_look_ahead(self):
        m, rng = S.m, np.random.default_rng(1)
        for nm, fn in S.R.items():
            sg = S.signals(m, fn)
            for x in rng.choice(len(sg), 10, replace=False):
                k, i = sg[x][0], sg[x][1]; cols = (m.O, m.H, m.L, m.C); keep = [c[i + 1:i + 200].copy() for c in cols]
                for c in cols: c[i + 1:i + 200] *= 1.03
                try: self.assertIn(sg[x], fn(m, k), nm)
                finally:
                    for c, v in zip(cols, keep): c[i + 1:i + 200] = v

    def test_report_and_ledger(self):
        txt = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
        for n in range(1, 15): self.assertIn(f"| C{n} |", txt)
        g = [l for l in txt.splitlines() if l.startswith("| C") and "**STANDS**" in l]; w = [l for l in txt.splitlines() if l.startswith("| C") and "**WEAKER**" in l]
        self.assertEqual((len(g), len(w)), (2, 12))
        d = json.load(open(os.path.join(ROOT, "research", "wave1226", "s-redteam.json"), encoding="utf-8"))
        self.assertEqual(set(d), {"lane", "done", "summary", "items", "wire", "left"})


if __name__ == "__main__":
    unittest.main()
