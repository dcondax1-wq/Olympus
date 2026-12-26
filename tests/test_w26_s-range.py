"""s-range: the range forecast never sees the day it forecasts, and its file is honest.   python3 -X utf8 tests/test_w26_s-range.py"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import range_forecast as R  # noqa: E402

LANE = os.path.join(ROOT, "research", "wave26", "s-range")


def test_no_peek():
    """Triple every bar range from a day on (and from the clock time that day): that day's forecasts must not move."""
    f, orig = R.frame(False), R.bars
    base = {m: R.walk(f, "full", m).pred for m in ("M3", "M4", "M5")}
    for day in f.index[[700, 1100]]:
        for m, stop in (("M3", 0), ("M4", 120), ("M5", 570)):
            b = orig().copy()
            mod = b["mod"]
            fut = (b["day"] > day) | ((b["day"] == day) & ~((mod >= 1080) | (mod < stop) if stop else (mod < 0)))
            mid = (b["high"] + b["low"]) / 2
            for c in ("open", "high", "low", "close"):
                b.loc[fut, c] = mid[fut] + 3 * (b.loc[fut, c] - mid[fut]) + (400 if c == "high" else 0)
            if m == "M3":                                             # the 18:00 open itself is known (it prices the VXN move)
                i = b.index[b["day"] == day][0]
                b.loc[i, "open"] = orig().loc[i, "open"]
            R.bars = lambda x=b: x
            R.frame.cache_clear()
            try:
                p = R.walk(R.frame(False), "full", m).pred
            finally:
                R.bars = orig
                R.frame.cache_clear()
            assert abs(p[day] - base[m][day]) < 1e-6, (day, m, p[day], base[m][day])
            later = f.index[f.index.get_loc(day) + 3]
            assert abs(p[later] - base[m][later]) > 1, "the change did not reach later days: the test proves nothing"


def test_never_below_the_range_already_made():
    f = R.frame(False)
    w = R.walk(f, "full", "M5")
    k = w.pred.notna()
    assert k.sum() > 900 and (w.pred[k] >= f.o_hl[k] - 1e-9).all() and (w.lo[k] <= w.hi[k]).all()


def test_nightly_number():
    r = R.nightly()
    x = r["full"]
    assert 0 < x["low"] < x["points"] < x["high"] and np.isfinite(x["usual"]) and r["for"] > r["data_to"]
    assert x["last_250"]["miss"] < x["last_250"]["miss_usual"]
    assert "does not say up or down" in r["headline"]
    s = json.dumps(r).lower()
    assert not any(w in s for w in ('"price', '"close"', '"open"', "buy", "sell")), "range only: no price level, no direction"


def test_report_matches_files():
    s = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
    f, m = (json.load(open(os.path.join(LANE, n))) for n in ("forecast.json", "money.json"))
    a = f["full"]["all"]
    for k in ("M3", "M4", "M5"):
        assert f"{a['models'][k]['miss']:.0f} points" in s, k
    for k in ("G1", "G1x0.8", "G1x1.25", "G2", "G0"):
        assert " / ".join(f"{m['goal'][k][p]['net'] - m['live'][p]['net']:+,}" for p in ("2021-25", "2026H1", "2026H2")) in s, k
    assert all(v[0] == v[1] == v[2] for v in m["parity_stored_mine_same"].values())


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
