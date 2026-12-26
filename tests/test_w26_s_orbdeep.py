"""s-orbdeep (wave 12-26): the rule card's numbers, no look-ahead, and a paper sheet that is frozen and never says yes early. No network, a few seconds."""
import os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-orbdeep"))
import deep as X
OLD = X.nd                       # the list the report's main tables use; paper.py switches to the steady one
import paper as P


class OrbDeep(unittest.TestCase):
    def test_numbers(self):
        new, X.nd = X.nd, OLD; self.addCleanup(setattr, X, "nd", new)
        for kw, a, y in (({}, 9786, 6637), ({"shrink": 250}, 9581, 6721)):
            t = X.tab(X.book(X.m, X.BASE, **kw)); self.assertEqual((t["21-25"][1], t["2026"][1]), (a, y))
        self.assertLessEqual(max(t["risk"] for t in X.book(X.m, X.BASE, shrink=250)), 250)

    def test_no_look_ahead(self):
        m, n = X.m, 0
        for k in m.rt[-150:]:
            x = X.sig(m, int(k), X.BASE)
            if not x: continue
            e = x[1]; cols = (m.O, m.H, m.L, m.C); keep = [c[e:e + 200].copy() for c in cols]
            for c in cols: c[e:e + 200] *= 0.97
            try: self.assertEqual(x, X.sig(m, int(k), X.BASE)); n += 1
            finally:
                for c, v in zip(cols, keep): c[e:e + 200] = v
        self.assertGreater(n, 30)

    def test_paper_sheet(self):
        self.assertEqual(P.rule_hash(), P.FROZEN)
        s = P.sheet("2026-08-01"); self.assertGreater(s["sessions"], 60); self.assertNotEqual(s["status"], "YES CARD"); self.assertNotIn(60, s["yes_marks"])
        self.assertAlmostEqual(sum(r["usd"] for r in s["rows"]), s["net_usd"], places=0)


if __name__ == "__main__":
    unittest.main()
