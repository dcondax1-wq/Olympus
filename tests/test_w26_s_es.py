"""Lane s-es (wave 12-26): the simulator's known answers, the shifted candles, and the report's numbers against the result files. No network.
python -X utf8 tests/test_w26_s_es.py"""
import json, os, sys, unittest
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(ROOT, "research", "wave26", "s-es"); sys.path.insert(0, L); sys.path.insert(0, ROOT)
import gen, study as Y  # noqa: E402
import pathlib
J = lambda f: json.loads(pathlib.Path(L, f).read_text(encoding="utf-8"))


def fake(bars, mod0=600):
    M = object.__new__(Y.Mkt); n = len(bars); M.sym, M.pv, M.rolls = "NQ", 2., []; M.t = np.arange(n) * 300; M.mod = mod0 + np.arange(n) * 5
    M.o, M.h, M.l, M.c = (np.array(x, float) for x in zip(*bars)); M.day = np.array(["2026-01-05"] * n); M.pos = {int(t): i for i, t in enumerate(M.t)}; return M


class T(unittest.TestCase):
    def test_sim_known_answers(self):
        up = fake([(100, 101, 99, 100), (100, 121, 100, 120)]); r = Y.sim(up, 0, 1, 10, 20)
        self.assertEqual((r["kind"], r["usd"]), ("TARGET", 20 * 2 - .5 - 1.9)); self.assertAlmostEqual(r["gross_r"], 2.0)      # one tick on the entry only
        both = Y.sim(fake([(100, 130, 80, 100)]), 0, 1, 10, 20); self.assertEqual((both["kind"], both["usd"]), ("STOP", -10 * 2 - 1. - 1.9))
        gapped = Y.sim(fake([(100, 101, 99, 100), (85, 86, 84, 85)]), 0, 1, 10, 20); self.assertAlmostEqual(gapped["gross_r"], -1.5)
        short = Y.sim(fake([(100, 101, 99, 100), (100, 100, 79, 80)]), 0, -1, 10, 20); self.assertEqual(short["kind"], "TARGET")
        flat = Y.sim(fake([(100, 101, 99, 100), (104, 105, 103, 104)], 950), 0, 1, 10, 20); self.assertEqual((flat["kind"], flat["gross_r"]), ("FLAT", .4))

    def test_book_one_at_a_time_two_a_day(self):
        t = lambda a, b: dict(day="d", entry_t=a, exit_t=b); self.assertEqual([x["entry_t"] for x in Y.book([t(0, 10), t(5, 8), t(10, 12), t(20, 21)])], [0, 10])

    def test_shifted_candles(self):
        import pandas as pd
        real = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).set_index("time"); one = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")).set_index("time")
        t = int(pd.Timestamp("2026-03-18 09:30", tz="America/New_York").timestamp())
        def want(a, z): x = one.loc[a:z - 60]; return [x.open.iloc[0], x.high.max(), x.low.min(), x.close.iloc[-1]]
        got = lambda how, k: gen.altered(how).set_index("time").loc[k, ["open", "high", "low", "close"]].tolist()
        self.assertEqual(got("0", t), real.loc[t, ["open", "high", "low", "close"]].tolist()); self.assertEqual(got("3", t), want(t + 180, t + 480))
        s = gen.altered("safe3").set_index("time")[["open", "high", "low", "close"]]
        self.assertEqual(s.loc[t].tolist(), want(t, t + 480)); self.assertEqual(s.loc[t - 300].tolist(), want(t - 120, t))

    def test_report_matches_results(self):
        R, A, P, S = J("results.json"), J("addendum.json"), J("addendum3.json"), J("safe.json"); rep = pathlib.Path(L, "REPORT.md").read_text(encoding="utf-8"); Q, F = J("mirror.json"), J("srfamily.json")
        self.assertIn(f"keeps {round(100 * Q['EMA']['tuned on +0']['kept'])}%", rep); self.assertIn(f"{F['NQ']['2021-10..2025-04']['avg_net_r']:.2f}R in Oct 2021", rep)
        for v in (A["H"]["ATLAS"]["kept"], S["ATLAS"]["2026"]["kept"]): self.assertIn(f"{round(100 * v)}%", rep)
        for m in ("EMA", "MD", "SR", "ATLAS", "LIT"):
            for p in ("P1", "P2", "P3", "P4"): self.assertIn(f"{R['A']['ES'][m][p]['net']:,}".replace("-", "-$") if R["A"]["ES"][m][p]["net"] < 0 else f"${R['A']['ES'][m][p]['net']:,}", rep, (m, p))
        for h in range(5): self.assertIn(f"${P[f'+{h} min']['net']:,.0f}", rep); self.assertEqual(P[f"+{h} min"]["entry_price_off"], 0)
        self.assertEqual(json.loads(pathlib.Path(ROOT, "research", "wave1226", "s-es.json").read_text(encoding="utf-8"))["lane"], "s-es")


if __name__ == "__main__": unittest.main()
