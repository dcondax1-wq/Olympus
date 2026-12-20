"""Tests for the event-days quant lane (tools/quant/event_calendar.py, tools/quant/events_study.py).

    python -X utf8 -m tests.test_quant_events
"""
from __future__ import annotations

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import event_calendar as EC  # noqa: E402
import events_study as S  # noqa: E402


def test_kind_of():
    assert EC.kind_of("CPI (consumer inflation)") == "cpi"
    assert EC.kind_of("Non-Farm Payrolls (jobs report)") == "nfp"
    assert EC.kind_of("ADP Non-Farm Employment") is None
    assert EC.kind_of("PPI (producer inflation)") == "ppi"
    assert EC.kind_of("FOMC rate decision + projections") == "fomc"
    assert EC.kind_of("FOMC press conference") is None
    assert EC.kind_of("FOMC minutes (Oct meeting)") is None


def test_rebuilt_dates_are_weekdays_and_before_listed():
    for k, ds in EC.REBUILT.items():
        assert len(ds) == len(set(ds)), k
        for d in ds:
            assert pd.Timestamp(d).weekday() < 5, (k, d)
            assert "2021-10-18" <= d < "2023-10-01", (k, d)


def test_calendar_file():
    df = EC.load(use_only=False)
    reb = df[df["source"].str.startswith("rebuilt")]
    assert (reb["use"] == reb["verified"]).all()           # a rebuilt date is used only when the bars confirm it
    assert reb["verified"].mean() > 0.9
    assert (df.loc[df["source"] == "events.csv", "use"]).all()
    assert set(df["kind"]) <= {"cpi", "nfp", "ppi", "fomc", "earn"}


def _toy():
    rows = [("2026-01-13", 500, 1.0), ("2026-01-13", 600, -1.0), ("2026-01-14", 845, 2.0), ("2026-01-15", 600, 1.0)]
    df = pd.DataFrame([{"day": d, "entry_t": i, "mod": m, "r": r, "own_usd": r * 100} for i, (d, m, r) in enumerate(rows)])
    df["usd"] = df["r"] * S.RISK
    kinds = {"2026-01-13": {"cpi"}, "2026-01-14": {"fomc"}}
    return S.tag(df, kinds, {"2026-01-15"})


def test_variants():
    df = _toy()
    assert len(S.variant(df, "live")) == 4
    assert list(S.variant(df, "V1")["day"]) == ["2026-01-15"]
    v2 = S.variant(df, "V2")                       # 08:20 entry is inside 08:15-08:45; 10:00 and 14:05 (840+5) -> 14:05 inside 13:45-14:15
    assert list(v2["mod"]) == [600, 600]
    v3 = S.variant(df, "V3")
    assert list(v3["r"]) == [0.5, -0.5, 1.0, 1.0]
    v4 = S.variant(df, "V4")                       # CPI day: before 08:35 dropped; FOMC day: 14:05 kept
    assert list(v4["mod"]) == [600, 845, 600]


def test_eval_sim_pass_and_fail():
    days = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09"]
    win = pd.DataFrame({"day": days, "entry_t": range(5), "r": [5.0] * 5})
    lose = pd.DataFrame({"day": days, "entry_t": range(5), "r": [-1.0] * 5})
    w = S.eval_sim(win, "2026 Jan-Jun")
    assert w["pass"] == 100.0 and w["med_days"] >= 1
    # losers only: room shrinks under $100 or the floor breaks -> never a pass
    lose_long = pd.DataFrame({"day": [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-01-05", "2026-03-31")],
                              })
    lose_long["entry_t"] = range(len(lose_long))
    lose_long["r"] = -1.0
    lo = S.eval_sim(lose_long, "2026 Jan-Jun")
    assert lo.get("pass", 0) == 0.0, lo


def test_period_of():
    assert S.period_of("2023-05-01") == "2021-10..2025-12"
    assert S.period_of("2026-10-16") == "2026 Jul1-Oct16"
    assert S.period_of("2026-10-17") == "FRESH Oct17-Dec17"
    assert S.period_of("2026-12-18") is None


def main():
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            n += 1
    print(f"test_quant_events: {n} tests OK")


if __name__ == "__main__":
    main()
