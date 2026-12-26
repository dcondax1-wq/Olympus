"""Deep Field engine: no look-ahead, the experiment numbers, DNA rules, memory that only grows. No network, < 60 s."""
import json
import os
import random
import sys
import tempfile
import unittest

_TMP = tempfile.mkdtemp()
os.environ["DEEPFIELD_MEMORY"] = os.path.join(_TMP, "mem")
os.environ["DEEPFIELD_OUT"] = os.path.join(_TMP, "out")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from deepfield.engine import CONFIRM, HOLDOUT, SEARCH  # noqa: E402
from deepfield.engine import backtest as BT  # noqa: E402
from deepfield.engine import dna as D  # noqa: E402
from deepfield.engine import export, ideas, relate, skeptic  # noqa: E402
from deepfield.engine import table as T  # noqa: E402


def many(n=60, seed=4):
    rng, out, cond = random.Random(seed), [], [(1.0, c) for c in ideas.conditions()]
    seeds = [q["dna"] for q in ideas.seeds() if q["kind"] == "strategy"]
    for k in D.SETUPS:                                           # every setup at least twice, then random children
        out += [d for d in seeds if d["setup"]["k"] == k][:2]
    while len(out) < n:
        c = D.mutate(rng.choice(out), rng, cond)
        if c:
            out.append(c[0])
    return out


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        T.load()

    def test_no_look_ahead(self):
        """scramble every bar from each signal's entry on: the signal itself must not move."""
        t = T.load()
        keep = {k: v.copy() for k, v in t.M.items()}
        rng = np.random.default_rng(1)
        di, seen = {d: i for i, d in enumerate(t.iso)}, 0
        try:
            for d in many(48):
                for k, v in keep.items():
                    t.M[k][:] = v
                BT.prev.cache_clear()
                BT.vwap.cache_clear()
                s = BT.signals(d, "2023-01-01", "2023-12-31")
                if not len(s):
                    continue
                row = [di[x] for x in (pd.to_datetime(s["time"], unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")]
                for i, tm in zip(row, s["time"]):
                    j = int(np.nanargmin(np.abs(keep["T"][i] - tm)))
                    j += keep["T"][i, j] < tm
                    for k in "OHLC":
                        t.M[k][i, j:] = keep[k][i, j:] + rng.normal(0, 300, t.M[k].shape[1] - j)
                    t.M["V"][i, j:] = rng.random(t.M["V"].shape[1] - j) * 1e5
                BT.prev.cache_clear()
                BT.vwap.cache_clear()
                q = BT.signals(d, "2023-01-01", "2023-12-31")
                a = s[["time", "side"]].to_numpy()
                b = {tuple(x) for x in q[["time", "side"]].to_numpy()}
                self.assertTrue(all(tuple(x) in b for x in a), D.name(d))
                seen += len(a)
            self.assertGreater(seen, 3000)
        finally:
            for k, v in keep.items():
                t.M[k][:] = v
            BT.prev.cache_clear()
            BT.vwap.cache_clear()

    def test_features_known_when_they_say(self):
        """rebuild the table with the bars after 10:00 of one day thrown about: nothing known by 10:00 that day may change."""
        t = T.load()
        i = int(np.searchsorted(t.iso, "2024-05-15"))
        b = T.B.load_bars("NQ", "5m")
        old = b.copy()
        m = ((b.day == t.days[i]) & (b["mod"] >= 600) & (b["mod"] < 1080)).to_numpy()
        try:
            for c, s in (("open", 50), ("high", 400), ("low", -400), ("close", -90)):
                b.loc[m, c] = old.loc[m, c] + s
            T.load.cache_clear()
            n = T.load()
            changed = 0
            for f, meta in T.FEATURES.items():
                a, z = t.cols[f][i], n.cols[f][i]
                if not f.startswith("m_") and T.when(meta["knownAt"]) <= T.when("10:00"):
                    self.assertTrue(a == z or (np.isnan(a) and np.isnan(z)), f)
                else:
                    changed += a != z
            self.assertGreater(changed, 8)
        finally:
            for c in ("open", "high", "low", "close"):
                b[c] = old[c]
            T.load.cache_clear()
            T.load()

    def test_conditions_are_known_in_time(self):
        d = D.base("clock", t="10:00", ref="09:30")
        d["env"] = [{"f": "f60_ret", "op": ">", "v": 0.1}]
        self.assertEqual(D.check(d), "condition known too late")
        d["env"] = [{"f": "o_day", "op": ">", "v": 0.1}]
        self.assertEqual(D.check(d), "not a condition")
        self.assertIsNone(ideas.relation([{"f": "am_ret", "op": ">", "v": 0}], "o_10_16", "", 1))
        for d in many(200):
            self.assertIsNone(D.check(d))

    def test_random_numbers_match_javascript(self):
        self.assertEqual([round(x, 9) for x in relate.mulberry32(7, 4)], [0.011704753, 0.061958258, 0.976907633, 0.699028706])

    def test_same_numbers_as_the_browser_engine(self):
        """data/golden_exp.json (lane a-analyst) pins the browser; mean / prob cases must agree here too."""
        p = os.path.join(ROOT, "tools", "web_public", "deepfield", "data", "golden_exp.json")
        if not os.path.exists(p):
            self.skipTest("no golden file yet")
        with open(p, encoding="utf-8") as f:
            G = json.load(f)
        tab, n = G.get("table"), 0
        if not tab:
            self.skipTest("golden without a table")
        cols = {c: np.array([np.nan if r[i] is None else r[i] for r in tab["rows"]], float) for i, c in enumerate(tab["cols"]) if i and not any(isinstance(r[i], str) for r in tab["rows"])}
        iso = np.array([r[0] for r in tab["rows"]])
        for c in G["cases"]:
            s, want = c["spec"], c.get("result") or c.get("want") or {}
            if any(w["f"] not in cols for w in s.get("where", [])) or s["outcome"]["f"] not in cols or not s.get("where") or not want.get("n"):
                continue
            if s["outcome"]["stat"] == "prob" and "op" not in s["outcome"]:
                continue
            r = relate.run({k: v for k, v in s.items() if k != "by"}, cols, iso)
            n += 1
            self.assertEqual((r["n"], r["base"]["n"]), (want["n"], want["base"]["n"]), s)
            self.assertAlmostEqual(r["val"], want["val"], places=3)
            for a, b in zip(r["ci"], want["ci"]):
                self.assertAlmostEqual(a, b, places=3)
            if want.get("p") is not None:
                self.assertAlmostEqual(r["p"], want["p"], delta=0.03)
        self.assertGreater(n, 2)

    def test_trades_pay_costs_and_end_the_same_day(self):
        d = D.base("drift", t="10:00", sd=1)
        d["exit"] = {"r": 0, "hold": 60}
        a, b = BT.trades(d, *SEARCH), BT.trades(d, *SEARCH, slip=0, comm=0)
        self.assertAlmostEqual((b.usd - a.usd).mean(), 1.0 + 1.9, delta=0.02)
        self.assertLessEqual((a.exit_t - a.entry_t).max(), 3900)
        d["exit"] = {"r": 0, "hold": 0}
        self.assertLess((BT.trades(d, *CONFIRM).pipe(lambda q: q.exit_t - q.entry_t)).max(), 6.2 * 3600)

    def test_luck_count_bites(self):
        m = {"days": 1100, "sr": 0.08, "skew": 0.5, "kurt": 6}
        self.assertGreater(skeptic.deflated(m, 1, 0.0), skeptic.deflated(m, 2000, 0.0))

    def test_rules_from_one_question_are_one_line(self):
        from deepfield.engine.memory import Memory
        m = Memory()
        q = ideas.relation([{"f": "gap", "op": ">", "v": 0.3}], "o_10_16", "", 1)
        m._exp({**q, "id": "Q9001", "res": {}})
        kids = []
        for i, x in enumerate((0.25, 0.4)):
            d = D.base("drift", t="10:00", sd=1)
            d["stop"] = {"k": "atr", "x": x}
            m._exp({**ideas.strat(d, "", 1, "", ["Q9001"]), "id": f"S900{i}", "res": {}})
            kids.append(m.line(m.exp[f"S900{i}"]))
        self.assertEqual(kids, [q["hash"]] * 2)

    def test_a_line_gets_one_sealed_look(self):
        from deepfield.engine.memory import Memory
        from deepfield.engine.runner import Run
        m = Memory()
        q = ideas.relation([{"f": "gap", "op": ">", "v": 0.31}], "o_10_16", "", 1)
        m._exp({**q, "id": "Q9101", "res": {}})
        for i, x in enumerate((0.25, 0.4, 0.6)):                 # three rules of one line, all let through by The Skeptic
            d = D.base("drift", t="10:00", sd=1)
            d["stop"] = {"k": "atr", "x": x}
            m._exp({**ideas.strat(d, "", 1, "", ["Q9101"]), "id": f"S910{i}", "res": {}})
            m.checks[f"S910{i}"] = {"skeptic": {"res": {"alive": True, "m": {"sr": x}}}}
        r = Run(0, procs=0, log=lambda *a: None)
        r.m = m
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        from deepfield.engine.memory import path
        p = path("checks")
        with self.assertRaises(ValueError):
            m.check("S9100", "holdout", {"n": 20, "ok": True})   # no result without booking
        self.assertEqual([j[1] for j in r.looks()], ["S9102"])   # the best one, once
        self.assertEqual(r.looks(), [])                          # even before the result is back
        with self.assertRaises(ValueError):
            m.open_look("S9100")
        m.check("S9102", "holdout", {"n": 20, "ok": True})
        self.assertEqual(r.looks(), [])
        with self.assertRaises(ValueError):
            m.check("S9102", "holdout", {"n": 20, "ok": True})
        m.checks["S9100"]["holdout"] = {"res": {}}               # a look from before the rule was enforced still uses up its line
        del m.checks["S9102"]
        self.assertTrue(m.used(q["hash"]))

    def test_the_real_ledger_has_one_valid_look_a_line(self):
        from deepfield.engine import PKG
        from deepfield.engine import memory as M
        old, M.MEMORY = M.MEMORY, os.path.join(ROOT, PKG, "memory")
        try:
            m = M.Memory()
        finally:
            M.MEMORY = old
        ok = [m.line(m.exp[i]) for i, _, void in m.looks() if not void]
        self.assertGreater(len(ok), 20)
        self.assertEqual(len(ok), len(set(ok)))

    def test_run_remembers_and_never_repeats(self):
        from deepfield.engine.memory import Memory, path
        from deepfield.engine.runner import Run
        Run(0.5, procs=2, budget={"experiments": 60}, log=lambda *a: None).loop()
        m = Memory()
        self.assertEqual(len(m.exp), 60)
        first = open(path("experiments"), encoding="utf-8").read()
        Run(0.5, procs=2, budget={"experiments": 40}, log=lambda *a: None).loop()
        self.assertTrue(open(path("experiments"), encoding="utf-8").read().startswith(first))
        m = Memory()
        self.assertEqual(len(m.exp), 100)
        self.assertEqual(len({e["hash"] for e in m.exp.values()}), 100)
        for e in m.relations():
            self.assertLess(e["spec"]["to"], HOLDOUT[0])
        roots = [m.line(m.exp[i]) for i, c in m.checks.items() if "holdout" in c]
        self.assertEqual(len(roots), len(set(roots)))
        export.build(log=lambda *a: None)
        for n in ("status", "experiments", "strategies", "skeptic", "queue", "journal", "graph"):
            with open(os.path.join(os.environ["DEEPFIELD_OUT"], n + ".json"), encoding="utf-8") as f:
                json.load(f, parse_constant=lambda c: self.fail(c))


if __name__ == "__main__":
    unittest.main()
