"""Deep Field, market lane: the session table cannot look ahead, the calendar is right, outputs are sane. No network, < 60 s.

    python -X utf8 tests/test_atlas_market.py
"""
import datetime as dt
import json
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlaslab.market import cal, import_csv, regimes, sessions as S, similar, unknown  # noqa: E402

A = S.load_all()
OUT = S.OUT


def utc(d, hh, mm):
    import zoneinfo
    return int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=zoneinfo.ZoneInfo("America/New_York")).timestamp())


def cut(lo, hi):
    f = lambda b: b[(b.time >= utc(lo, 0, 0)) & (b.time < utc(hi, 0, 0))].reset_index(drop=True)
    return f(A["bars"]), f(A["es"])


class NoLookAhead(unittest.TestCase):
    """Scramble everything from the decision time on; whatever is stamped as known by then must not move by one digit."""

    def scramble(self, day, hh, mm, daily_from):
        lo = day - dt.timedelta(days=75)
        nq, es = cut(lo, day + dt.timedelta(days=6))
        kw = dict(rolls=A["rolls"], es_rolls=A["es_rolls"])
        base = {r["date"]: r for r in S.build(nq, es=es, daily=A["daily"], **kw)}
        rng, t0 = np.random.default_rng(7), utc(*((day, hh, mm)))
        out = []
        for b in (nq, es):
            b = b.copy()
            m = (b.time >= t0).to_numpy()
            for c in ("open", "high", "low", "close", "volume"):
                b[c] = b[c].astype(float)
                b.loc[m, c] = b.loc[m, c] * rng.uniform(.5, 1.5, m.sum())
            if (hh, mm) == (9, 30):                      # the 09:30 print is known at 09:30, the rest of that bar is not
                src = nq if len(out) == 0 else es
                b.loc[b.time == t0, "open"] = float(src.loc[src.time == t0, "open"].iloc[0]) if (src.time == t0).any() else 0
            out.append(b)
        daily = {}
        for k, df in A["daily"].items():
            df = df.copy()
            m = (df.date >= daily_from.isoformat()).to_numpy()
            for c in df.columns[1:]:
                df[c] = df[c].astype(float)
                df.loc[m, c] = df.loc[m, c] * rng.uniform(.5, 1.5, m.sum())
            daily[k] = df
        new = {r["date"]: r for r in S.build(out[0], es=out[1], daily=daily, **kw)}
        return base[day.isoformat()], new[day.isoformat()]

    def test_future_cannot_reach_back(self):
        days = [dt.date(2022, 3, 14), dt.date(2023, 11, 6), dt.date(2024, 9, 17), dt.date(2025, 10, 10), dt.date(2026, 6, 15),
                dt.date(2026, 12, 11)]
        moved = 0
        for day in days:
            for known in sorted(set(S.KNOWN.values())):
                hh, mm = map(int, known.split(":"))
                eve = day - cal.ONE
                src = (eve, 18, 0) if known in ("00:00", "08:00") else (day, hh, mm)
                old, new = self._run(day, src, known)
                for f, k in S.KNOWN.items():
                    if k <= known and not (known == "08:00" and k == "02:00"):
                        self.assertEqual(old[f], new[f], f"{f} (known {k}) moved when bars from {known} on {day} were scrambled")
                moved += sum(old[f] != new[f] for f in S.KNOWN)
        self.assertGreater(moved, 500, "the scramble must really change later columns")

    def _run(self, day, src, known):
        if src[0] == day:
            return self.scramble(day, src[1], src[2], day)
        # from 18:00 the evening before
        real = globals()["utc"]
        try:
            globals()["utc"] = lambda d, h, m: real(day - cal.ONE, 18, 0) if (d, h, m) == (day, 0, 0) else real(d, h, m)
            return self.scramble(day, 0, 0, day)
        finally:
            globals()["utc"] = real

    def test_levels_do_not_matter(self):
        """Back-adjustment adds future roll gaps to old prices. Shifting every bar and its gap together must change nothing."""
        nq, es = cut(dt.date(2024, 7, 1), dt.date(2024, 9, 28))
        a = S.build(nq, rolls=A["rolls"], daily=A["daily"])
        up = nq.copy()
        up[["open", "high", "low", "close"]] += 500.0
        b = S.build(up, rolls=A["rolls"] + [(4102444800, 500.0)], daily=A["daily"])
        for x, y in zip(a, b):
            for f in S.COLS[1:]:
                if x[f] is None or y[f] is None:
                    self.assertEqual(x[f], y[f], f)
                else:
                    self.assertAlmostEqual(x[f], y[f], places=2, msg=f + x["date"])


class Models(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = S.build(**A)

    def test_regime_of_a_day_ignores_later_days(self):
        import copy
        a, b = copy.deepcopy(self.rows), copy.deepcopy(self.rows[:700])
        regimes.label(a, A["daily"], 5)
        regimes.label(b, A["daily"], 5)
        self.assertEqual([r["regime"] for r in a[:700]], [r["regime"] for r in b])
        self.assertGreater(sum(r["regime"] is not None for r in b), 300)

    def test_look_alikes_are_older_and_blind_to_the_future(self):
        import copy
        i = 1100
        M = similar.Model(self.rows, "10:00")
        late = copy.deepcopy(self.rows)
        for r in late[i:]:                       # wreck every later column of the asked day and everything after it
            for f, k in S.KNOWN.items():
                if (r is not late[i] or k > "10:00") and isinstance(r[f], (int, float)):
                    r[f] = r[f] * 3 + 1
        N = similar.Model(late, "10:00")
        a, b = M.nearest(i), N.nearest(i)
        self.assertTrue(all(j < i for j, *_ in a))
        self.assertEqual([(j, round(d, 9)) for j, d, _ in a], [(j, round(d, 9)) for j, d, _ in b])
        self.assertTrue(all(S.KNOWN[f] <= "10:00" for f in M.m["ids"]))

    def test_known_before_outcome_and_noise_stays_noise(self):
        use = unknown.table(self.rows)
        unknown.add_break_pnl(use, S.split(A["bars"]))
        rng = np.random.default_rng(1)
        fake = [dict(u) for u in use]                # shuffle outcomes in blocks: a sound miner must then find (almost) nothing
        idx = unknown.block_perm(len(use), 10, rng)
        for k, j in enumerate(idx):
            for o in unknown.OUTS:
                fake[k][o] = use[j].get(o)
        sc, raw = unknown.scan(fake, n=200)
        self.assertLessEqual(sc["confirmed"], 1)
        self.assertLess(sc["cuts_passed"], 25)
        cs, outs, ok = raw[0], raw[1], raw[4]
        for i, c in enumerate(cs):
            for j, o in enumerate(outs):
                self.assertEqual(ok[i, j], S.KNOWN[c[0]] <= unknown.OUTS[o][0])


class Import(unittest.TestCase):
    def test_same_rows_from_other_formats(self):
        nq, _ = cut(dt.date(2024, 7, 1), dt.date(2024, 8, 24))
        want = S.build(nq, daily=A["daily"])
        import pandas as pd
        et = pd.to_datetime(nq.time, unit="s", utc=True).dt.tz_convert("America/New_York")
        head = nq.to_csv(index=False)
        iso = nq.assign(time=et.map(lambda x: x.isoformat())).to_csv(index=False)
        nt = "\n".join(f"{w:%Y%m%d %H%M%S};{o};{h};{l};{c};{v}" for w, o, h, l, c, v in zip(et, nq.open, nq.high, nq.low, nq.close, nq.volume))
        two = nq.assign(Date=et.dt.strftime("%Y-%m-%d"), time=et.dt.strftime("%H:%M")).to_csv(index=False)
        for name, text in (("epoch", head), ("iso", iso), ("ninjatrader", nt), ("date + time", two)):
            got, _ = import_csv.rows(text)
            self.assertEqual(got, want, name)

    def test_bad_files_are_refused(self):
        for text in ("a,b\n1,2\n", "time,open,high,low,close\n" + "\n".join(f"{1.7e9 + i * 3600:.0f},1,2,0.5,1" for i in range(99)),
                     "time,open,high,low,close\n" + "\n".join(f"{1700000100 + i * 300},5,2,9,1" for i in range(99))):
            with self.assertRaises(import_csv.BadFile):
                import_csv.read(text)


class Calendar(unittest.TestCase):
    def test_known_days(self):
        D = dt.date
        for d in (D(2021, 12, 24), D(2022, 6, 20), D(2023, 4, 7), D(2024, 3, 29), D(2025, 1, 9), D(2026, 4, 3), D(2026, 7, 3),
                  D(2026, 12, 25), D(2027, 1, 1)):
            self.assertFalse(cal.is_trading(d), d)
        for d in (D(2021, 12, 31), D(2022, 11, 25), D(2026, 12, 24), D(2026, 12, 28)):
            self.assertTrue(cal.is_trading(d), d)
        for d in (D(2022, 11, 25), D(2023, 7, 3), D(2024, 12, 24), D(2025, 7, 3), D(2026, 12, 24)):
            self.assertTrue(cal.is_half(d), d)
        self.assertFalse(cal.is_half(D(2026, 7, 2)))
        self.assertEqual(cal.third_friday(2026, 12), D(2026, 12, 18))

    def test_daylight_saving(self):
        """Every session puts the 09:30 bar at minute 930, on both sides of a clock change."""
        parts = S.split(A["bars"])
        for d in (dt.date(2024, 3, 8), dt.date(2024, 3, 11), dt.date(2024, 11, 1), dt.date(2024, 11, 4), dt.date(2025, 3, 10)):
            s = parts[d]
            i = list(s[0]).index(S.O930)
            v = s[5]
            self.assertGreater(v[i], 3 * np.median(v[max(0, i - 24):i - 12]), f"no opening volume burst at 09:30 on {d}")
        self.assertTrue(all((np.diff(s[0]) > 0).all() for s in parts.values()))


class Files(unittest.TestCase):
    def j(self, n):
        with open(os.path.join(OUT, n), encoding="utf-8") as f:
            return json.load(f)

    def test_table(self):
        s, f = self.j("sessions.json"), self.j("features.json")["features"]
        self.assertEqual(s["cols"][0], "date")
        self.assertEqual(s["cols"][1:], [x["id"] for x in f])
        self.assertGreaterEqual(len(f), 40)
        self.assertGreater(len(s["rows"]), 1290)
        ds = [r[0] for r in s["rows"]]
        self.assertEqual(ds, sorted(set(ds)))
        self.assertTrue(all(len(r) == len(s["cols"]) for r in s["rows"]))
        self.assertTrue(all(cal.is_trading(dt.date.fromisoformat(d)) for d in ds))

    def test_other_files(self):
        r, s, u, b, d = (self.j(n + ".json") for n in ("regimes", "similar", "unknown", "briefing", "datacenter"))
        self.assertEqual(len(r["states"]), r["k"])
        for q in s["queries"]:
            self.assertTrue(all(x["date"] < q["date"] for x in q["days"]))
        self.assertTrue(all(y[0] < k for k, v in s["byDate"].items() for y in v))
        self.assertGreaterEqual(len(u["questions"]), 13)
        self.assertTrue(all(q["answer"] and q["status"] in u["legend"] for q in u["questions"]))
        self.assertTrue(b["session"] and b["lines"] and b["gaps"])
        self.assertTrue(d["sources"] and all(c["ok"] for c in d["checks"]))
        for n in ("regimes", "similar", "unknown", "briefing", "datacenter", "sessions"):
            with open(os.path.join(OUT, n + ".json"), encoding="utf-8") as f:
                t = f.read()
            self.assertNotIn("ATLAS", t, "the app is called Deep Field; ATLAS is the trading bot")
            self.assertNotIn("NaN", t)
            self.assertNotIn("\u2014", t, "plain punctuation only")


if __name__ == "__main__":
    unittest.main(verbosity=1)
