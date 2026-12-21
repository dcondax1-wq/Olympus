"""Stock lab pipeline (night-1221-stocklab), on the synthetic fixture: no network, ~15 s.

    python -X utf8 -m tests.test_stocks
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from tools.stocks import backtest as B  # noqa: E402
from tools.stocks import fixture, fundamentals as F, lab, nightly, sec_data  # noqa: E402

_EV = {}


def ev():
    if not _EV:
        d = fixture.make()
        _EV["data"], _EV["ev"] = d, lab.evaluate(d, log=lambda m: None)
    return _EV["data"], _EV["ev"]


class Fundamentals(unittest.TestCase):
    def test_q4_derived_and_ttm(self):
        rows = [["2023-03-31", "2023-01-01", 10, "2023-05-01", "10-Q"], ["2023-06-30", "2023-04-01", 11, "2023-08-01", "10-Q"],
                ["2023-09-30", "2023-07-01", 12, "2023-11-01", "10-Q"], ["2023-12-31", "2023-01-01", 50, "2024-02-20", "10-K"],
                ["2023-09-30", "2023-07-01", 99, "2024-11-01", "10-Q"]]          # a later restatement must not replace the first print
        q = F.quarterly(rows)
        self.assertEqual(list(q["val"]), [10, 11, 12, 17])
        t = F.ttm(q)
        self.assertEqual(float(t["val"].iloc[-1]), 50.0)
        self.assertEqual(t["filed"].iloc[-1], "2024-02-20")

    def test_point_in_time(self):
        df = pd.DataFrame({"end": ["2023-12-31"], "val": [5.0], "filed": ["2024-02-20"]})
        s = F._asof_series(df, pd.DatetimeIndex(["2024-02-19", "2024-02-20", "2024-03-01"]))
        self.assertTrue(pd.isna(s.iloc[0]))                # not known the day before it was filed
        self.assertEqual(s.iloc[1], 5.0)
        late = F._asof_series(df, pd.DatetimeIndex(["2026-01-01"]))
        self.assertTrue(pd.isna(late.iloc[0]))             # a company that stopped filing: stale figure dropped

    def test_extract_facts(self):
        doc = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
            {"start": "2023-01-01", "end": "2023-03-31", "val": 7, "filed": "2023-05-01", "form": "10-Q"},
            {"start": "2023-01-01", "end": "2023-03-31", "val": 7, "filed": "2023-05-01", "form": "8-K"}]}}}}}
        f = sec_data.extract_facts(doc)
        self.assertEqual(len(f["rev"]), 1)


class Engine(unittest.TestCase):
    def test_no_lookahead_and_costs(self):
        idx = pd.bdate_range("2020-01-01", periods=60)
        px = pd.DataFrame({"A": [100.0] * 30 + [200.0] * 30, "B": [100.0] * 60}, index=idx)
        dates = pd.DatetimeIndex([idx[10], idx[40], idx[59]])
        sig = pd.DataFrame({"A": [1.0, 1.0, 1.0], "B": [0.0, 0.0, 0.0]}, index=dates)
        univ = pd.DataFrame(True, index=dates, columns=["A", "B"])
        res = B.run(sig, px, univ, top_frac=0.5, min_names=1)
        self.assertAlmostEqual(res["ret_gross"].iloc[0], 1.0)           # bought at 100 on day 10, 200 on day 40
        self.assertAlmostEqual(res["ret"].iloc[0], 1.0 - B.COST_SIDE)   # first buy: turnover 1
        self.assertAlmostEqual(res["ret"].iloc[1], 0.0)                 # held, no new cost

    def test_dsr_penalises_trials(self):
        import numpy as np
        x = pd.Series(np.random.default_rng(1).normal(0.004, 0.03, 96))
        self.assertGreater(B.deflated_sharpe(x, 2), B.deflated_sharpe(x, 200))

    def test_verdict_rules(self):
        self.assertEqual(B.verdict({"annual_excess_spy_pct": 1}, {"n_periods": 90, "annual_excess_spy_pct": 2}, 0.7), "works")
        self.assertEqual(B.verdict({"annual_excess_spy_pct": -1}, {"n_periods": 90, "annual_excess_spy_pct": 2}, 0.7), "weak")
        self.assertEqual(B.verdict({"annual_excess_spy_pct": 1}, {"n_periods": 90, "annual_excess_spy_pct": -2}, 0.9), "no edge")


class Pipeline(unittest.TestCase):
    def test_finds_planted_momentum(self):
        _, e = ev()
        m = e["runs"]["mom_12_1"]
        self.assertEqual(m["verdict"], "works")
        self.assertGreater(m["variants"]["quintile"]["oos"]["annual_excess_spy_pct"], 0)
        self.assertGreater(e["n_trials"], 10)

    def test_picks_shape(self):
        d, e = ev()
        p = lab.picks(d, e)
        self.assertTrue(p)
        for r in p:
            for k in ("ticker", "score", "top_factors", "why", "buy_zone", "stop", "target", "horizon_days", "conviction", "weight_pct", "evidence"):
                self.assertIn(k, r)
            self.assertLessEqual(r["weight_pct"], 10)
            self.assertLess(r["stop"], r["buy_zone"][0])
            self.assertGreater(r["target"], r["buy_zone"][1])
            self.assertTrue(r["evidence"])

    def test_public_factors_keys(self):
        _, e = ev()
        for f in lab.public_summary(e):
            for k in ("id", "name", "oos_years", "hit_rate", "annual_excess_pct", "sharpe", "n", "verdict", "weight"):
                self.assertIn(k, f)
            self.assertIn(f["verdict"], ("works", "weak", "no edge"))

    def test_log_and_grade(self):
        rows = nightly.add_picks([], [{"ticker": "X", "last": 100.0, "buy_zone": [99, 101], "stop": 95.0, "target": 110.0,
                                       "horizon_days": 30, "conviction": "high", "weight_pct": 10, "score": 0.9, "top_factors": []}],
                                 "2024-01-02")
        rows = nightly.add_picks(rows, [{"ticker": "X", "last": 1, "buy_zone": [1, 1], "stop": 1, "target": 1, "horizon_days": 30,
                                         "conviction": "low", "weight_pct": 5, "score": 0, "top_factors": []}], "2024-01-03")
        self.assertEqual(len(rows), 1)                                  # an open pick is not logged twice
        idx = pd.bdate_range("2024-01-03", periods=5)
        df = pd.DataFrame({"close": [101, 103, 108, 111, 90], "high": [102, 104, 109, 112, 95], "low": [100, 101, 106, 109, 89]}, index=idx)
        rows = nightly.grade_log(rows, lambda t: df)
        self.assertEqual(rows[0]["status"], "win")
        self.assertEqual(rows[0]["result_pct"], 10.0)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "log.jsonl")
            nightly.write_log(rows, p)
            self.assertEqual(nightly.read_log(p)[0]["ticker"], "X")

    def test_pending_payload_has_v1_keys_and_no_picks(self):
        p = nightly.pending_payload(450, "no key")
        for k in ("v", "id", "asof", "status", "universe", "factors", "ranks"):
            self.assertIn(k, p)
        self.assertEqual(p["status"], "pending_prices")
        self.assertEqual(p["ranks"], [])
        json.dumps(p)

    def test_committed_json_is_public_safe(self):
        path = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "stock_factors.json")
        if not os.path.exists(path):
            self.skipTest("not built")
        txt = open(path, encoding="utf-8").read()
        d = json.loads(txt)
        self.assertEqual(d["id"], "stock_factors")
        self.assertIn(d["status"], ("ok", "pending_prices"))
        self.assertLess(len(txt), 400_000)
        for r in d["ranks"]:
            self.assertLessEqual(r["weight_pct"], 10)
            self.assertTrue(r["evidence"])                              # picks + levels only, never price series
        self.assertNotIn("blitz", txt.lower())


class Proof(unittest.TestCase):
    def test_french_parser(self):
        import io as _io
        import zipfile as _zf
        from tools.stocks import factor_proof as FP
        csv_txt = "header text\n\n  Value Weighted\n,BIG HiPRIOR,Mkt\n201001,   1.00,  2.00\n201002,  -0.50, -99.99\n\n  Equal\n,BIG HiPRIOR\n201001, 9\n"
        buf = _io.BytesIO()
        with _zf.ZipFile(buf, "w") as z:
            z.writestr("x.csv", csv_txt)
        orig = FP._get
        FP._get = lambda url, name: buf.getvalue()
        try:
            df = FP.french("whatever")
        finally:
            FP._get = orig
        self.assertEqual(list(df.columns), ["BIG HiPRIOR", "Mkt"])
        self.assertAlmostEqual(df["BIG HiPRIOR"].iloc[0], 0.01)
        self.assertTrue(pd.isna(df["Mkt"].iloc[1]))                     # -99.99 = missing
        self.assertEqual(len(df), 2)                                    # only the first block

    def test_weights_in_sample_only(self):
        from tools.stocks import sec_picks
        proof = {"tests": {"quality": {"long_only": {"is": {"annual_excess_pct": 0.3}, "oos": {"annual_excess_pct": 1.2}}},
                           "value": {"long_only": {"is": {"annual_excess_pct": -2.0}, "oos": {"annual_excess_pct": 3.5}}},
                           "investment": {"long_only": {"is": {"annual_excess_pct": 0.1}, "oos": {"annual_excess_pct": -9}}}}}
        w = sec_picks.model_weights(proof)
        self.assertNotIn("value", w)                                    # great out-of-sample, lost in-sample: no weight
        self.assertAlmostEqual(w["quality"], 0.75)

    def test_sec_only_pick_logged_not_graded(self):
        p = {"ticker": "Y", "buy_zone": "within 3% of today's price", "stop": "-12% from your entry", "target": "+20% from your entry",
             "horizon_days": 180, "conviction": "low", "weight_pct": 4.0, "score": 0.9, "top_factors": ["quality"],
             "price_tested": False, "levels_pct": {"stop_pct": -12}}
        rows = nightly.add_picks([], [p], "2026-12-21")
        self.assertIsNone(rows[0]["entry"])
        rows = nightly.grade_log(rows, lambda t: (_ for _ in ()).throw(AssertionError("must not read prices")))
        self.assertEqual(rows[0]["status"], "open")


if __name__ == "__main__":
    unittest.main(verbosity=1)
