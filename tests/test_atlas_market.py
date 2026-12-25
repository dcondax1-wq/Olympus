"""ATLAS Research, market lane: the session table cannot look ahead, the calendar is right, outputs are sane. No network, < 60 s.

    python -X utf8 tests/test_atlas_market.py
"""
import datetime as dt
import json
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlaslab.market import cal, sessions as S  # noqa: E402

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


if __name__ == "__main__":
    unittest.main(verbosity=1)
