"""Wave 12-26 lane s-lit: the study is reproducible, uses no future bar, and its answer matches the saved files. No network, about 15 s.
    python -X utf8 tests/test_w26_s-lit.py"""
import json, os, sys, unittest
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "research", "wave26", "s-lit"); sys.path.insert(0, D)
import study as S, rebuild as B, placebo as P  # noqa: E401,E402


def load(n):
    return json.load(open(os.path.join(D, n), encoding="utf-8"))


class SLit(unittest.TestCase):
    def test_no_future_bar_in_any_condition(self):
        cut = next(int(s) for d, s, e in S.M.days if str(d) >= "2026-07-01"); t = int(S.M.t[cut])
        a = {k: v for k, v in S.setup_features(S.day_features()).items() if k[0] < "2026-07-01"}
        keep = {n: getattr(S.M, n).copy() for n in "ohlc"}
        try:
            for n in "ohlc": getattr(S.M, n)[cut:] = getattr(S.M, n)[cut:] * 1.07 + (40 if n == "h" else -40 if n == "l" else 0)
            b = {k: v for k, v in S.setup_features(S.day_features()).items() if k[0] < "2026-07-01"}
        finally:
            for n, x in keep.items(): getattr(S.M, n)[:] = x
        self.assertGreater(len(a), 500); self.assertEqual(a.keys(), b.keys()); self.assertGreater(t, 0)
        for k in a:
            for n, (_, fn) in S.RULES.items():
                self.assertEqual(bool(fn(a[k])), bool(fn(b[k])), (k, n))

    def test_replay_and_verdicts(self):
        r = load("results.json"); _, T = S.job(("LIVE", {}))
        for sp in ("H1", "H2", "REF"):
            self.assertEqual(S.summ([t[0] for t in T], [t[3] for t in T], sp)["net"], r["live"][sp]["net"])
        self.assertEqual(len(r["rules"]), 37); self.assertEqual({x["verdict"] for x in r["rules"].values()}, {"NO"})

    def test_separate_code_gives_the_same_trades(self):
        r = B.main(); self.assertGreaterEqual(r["identical"], r["checked"] - 2); v = r["live_vs_replay"]
        if v is None:                                     # the private bot trades file is only on the owner's side: check the saved result instead
            self.assertFalse(os.path.exists(os.path.join(ROOT, "research/discretion/d-review/trades_labeled.csv"))); v = load("rebuild.json")["live_vs_replay"]
        self.assertGreater(v["in_replay"], 0); self.assertEqual(v["in_replay"], v["same_exit"])

    def test_random_entry_exit_code(self):
        for k, v in load("placebo.json").items():
            self.assertLess(v["self_check_max_diff_R"], .07, k)
        self.assertEqual(P.first(np.array([False, True])), 1); self.assertEqual(P.first(np.zeros(0, bool)), 10 ** 9)


if __name__ == "__main__":
    unittest.main()
