"""ATHENA market-state DB v1 + CHRONOS coverage audit (tools/athena_db.py, research/athena/, aegis/data/{coverage,market_state}.json).

    python -X utf8 -m tests.test_athena            # everything (~40 s)
    python -X utf8 -m tests.test_athena --quick    # parts a-c only (planted data, no real-data rebuild)

  a. coverage on a planted data dir (2024-10-28 .. 2024-12-06: the DST end on Sun Nov 3, Thanksgiving 13:00, the day after
     13:15): expected bars per session from hand-written UTC offsets (not the builder's own clock), a missing bar, a duplicate,
     a break bar, an off-grid bar, a missing day, the order-flow calendar-day expectation
  b. market state on the planted data: 3 sessions a day at the right UTC starts across DST, session OHLC = the bars, the holiday
     sessions shortened, VIX = the PREVIOUS date's close, econ flags, ER = 1 on a straight run; the liquidity-event rule on arrays
  c. no look-ahead: every 'pit' column of a session (and every 'eos' column of a finished one) is unchanged when every bar after
     a cut and the cut day's VIX are rewritten; the build is byte-identical twice (idempotent)
  d. the committed files: manifest sha256 / rows / bytes, parquet column kinds, < 50 MB, trade_features from completed bars only,
     the order-flow tick bars = NQ_5m in the TradingView era; bars per day = the older independent audit
     (data/clean/audit/quality_by_day.csv); NY high/low from 1m = from 5m; real-data point-in-time: 3 sessions rebuilt from bars cut
     at their first bar give the same 'pit' values; the trade joins hold every run trade
  e. the AEGIS lane JSON: the envelope contract, < 200 KB, no e-mail / account ids, coverage cards = a recount of the parquet
  f. the stamp scan (tools/athena_db.stamp_scan) finds a planted 1-minute and 1-bar time shift and none on same-stamped files
  g. the slump check (research/athena/slump_check.json): V0 = the edge-health fresh trades, V1 unchanged before the seam, the
     causes consistent, the lane JSON carries the sources table, the stamp check and the verdict
"""
from __future__ import annotations

import calendar
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import athena_db as A  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:700]}"), flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ------------------------------------------------------------------------------------------------ planted data
D0, D1 = dt.date(2024, 10, 28), dt.date(2024, 12, 6)
DST_END = dt.date(2024, 11, 3)
HALT = {dt.date(2024, 11, 28): (13, 0), dt.date(2024, 11, 29): (13, 15)}
GAP_DAY, DUP_DAY, BRK_DAY, OFF_DAY, NO_DAY, ER_DAY = (dt.date(2024, 11, d) for d in (12, 13, 14, 15, 19, 20))


def utc(day, hh, mm):
    """ET wall clock -> unix seconds with a hand-written offset (EDT +4 until Sun 2024-11-03, EST +5 from it)."""
    off = 5 if day >= DST_END else 4
    return calendar.timegm((day.year, day.month, day.day, 0, 0, 0)) + (hh + off) * 3600 + mm * 60


def weekdays():
    d, out = D0, []
    while d <= D1:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def make_data(root):
    os.makedirs(os.path.join(root, "news"), exist_ok=True)
    rng = np.random.default_rng(11)
    rows, px = [], 20000.0
    for d in weekdays():
        if d == NO_DAY:
            continue
        a = utc(d - dt.timedelta(days=1), 18, 0)
        b = utc(d, *HALT.get(d, (17, 0)))
        for t in range(a, b, 300):
            o = px
            c = round((px + rng.normal(0, 6)) * 4) / 4
            h = max(o, c) + round(abs(rng.normal(0, 3)) * 4) / 4
            lo = min(o, c) - round(abs(rng.normal(0, 3)) * 4) / 4
            rows.append([t, o, h, lo, c, int(rng.integers(100, 900))])
            px = c
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
    # a straight run of 25 rising closes ending at London's start on ER_DAY (ER of the 24 bars before = 1)
    lon = utc(ER_DAY, 2, 0)
    idx = df.index[(df["time"] >= lon - 25 * 300) & (df["time"] < lon)]
    base = float(df.loc[idx[0], "open"])
    for k, i in enumerate(idx):
        df.loc[i, ["open", "high", "low", "close"]] = [base + k, base + k + 1, base + k, base + k + 1]
    df = df[df["time"] != utc(GAP_DAY, 10, 0)]                                   # a missing bar
    dup = df[df["time"] == utc(DUP_DAY, 11, 0)]
    extra = pd.DataFrame([[utc(BRK_DAY, 17, 30), px, px, px, px, 5],              # a bar in the 17:00-18:00 break
                          [utc(OFF_DAY, 10, 2), px, px + 1, px - 1, px, 5]],      # off the 5m grid
                         columns=df.columns)
    df = pd.concat([df, dup, extra]).sort_values("time", kind="mergesort")
    df.to_csv(os.path.join(root, "NQ_5m.csv"), index=False)
    days = [d for d in weekdays()]
    pd.DataFrame({"date": [d.isoformat() for d in days], "open": 15, "high": 16, "low": 14,
                  "close": [10.0 + k for k in range(len(days))]}).to_csv(os.path.join(root, "VIX_1d.csv"), index=False)
    pd.DataFrame({"date": [d.isoformat() for d in days], "open": 20, "high": 21, "low": 19,
                  "close": [30.0 + k for k in range(len(days))]}).to_csv(os.path.join(root, "VXN_1d.csv"), index=False)
    pd.DataFrame({"date": [d.isoformat() for d in days], "price": 5000, "dix": 0.45,
                  "gex": [(-1) ** k * 1e9 for k in range(len(days))]}).to_csv(os.path.join(root, "GEX_1d.csv"), index=False)
    with open(os.path.join(root, "news", "events.csv"), "w") as fh:
        fh.write("date,time_et,event,impact,source\n2024-11-07,14:00,FOMC rate decision,high,x\n2024-11-07,14:30,FOMC press conference,high,x\n"
                 "2024-11-13,08:30,CPI (consumer inflation),high,x\n")
    return df


def build(data, out, of_path=None):
    os.makedirs(out, exist_ok=True)
    cov, files, dates = A.build_coverage(data, of_path or os.path.join(out, "none.json"))
    A.write_parquet(cov, os.path.join(out, "coverage.parquet"), {"t": 1})
    st, ev, prov = A.build_state(data, os.path.join(out, "lab"), with_trades=False)
    A.write_parquet(st, os.path.join(out, "market_state.parquet"), {"t": 1})
    return cov, st, ev


# ------------------------------------------------------------------------------------------------ a + b
def test_planted(tmp):
    data = os.path.join(tmp, "data")
    os.makedirs(data)
    bars = make_data(data)
    cov, st, ev = build(data, os.path.join(tmp, "o1"))
    c5 = cov[cov["file"] == "NQ_5m"].set_index("date")
    normal = [d for d in weekdays() if d not in HALT and d not in (GAP_DAY, DUP_DAY, OFF_DAY, NO_DAY)]
    check("a. every normal day: 276 expected, 276 bars, complete (incl. the DST week: Fri Nov 1 EDT, Mon Nov 4 EST)",
          all(c5.loc[d, "expected"] == 276 and c5.loc[d, "bars"] == 276 and c5.loc[d, "status"] == "complete" for d in normal),
          c5.loc[normal, ["expected", "bars", "status"]].head())
    check("a. Thanksgiving halt 13:00 -> 228 expected; the day after 13:15 -> 231; both complete",
          c5.loc[dt.date(2024, 11, 28), "expected"] == 228 and c5.loc[dt.date(2024, 11, 29), "expected"] == 231
          and set(c5.loc[list(HALT), "status"]) == {"complete"}, c5.loc[list(HALT)])
    g = c5.loc[GAP_DAY]
    check("a. a missing 10:00 bar: partial, missing_inside 1, max gap 1, 275 bars", g["status"] == "partial" and g["missing_inside"] == 1
          and g["max_gap_bars"] == 1 and g["bars"] == 275, g.to_dict())
    check("a. a duplicated row: dup 1, rows 277, bars 276, partial", c5.loc[DUP_DAY, "dup"] == 1 and c5.loc[DUP_DAY, "rows"] == 277
          and c5.loc[DUP_DAY, "bars"] == 276 and c5.loc[DUP_DAY, "status"] == "partial", c5.loc[DUP_DAY].to_dict())
    check("a. a 17:30 bar is counted as in_break and never as a session bar", c5.loc[BRK_DAY, "in_break"] == 1 and c5.loc[BRK_DAY, "bars"] == 276
          and c5.loc[BRK_DAY, "status"] == "complete", c5.loc[BRK_DAY].to_dict())
    check("a. a 10:02 bar is off-grid -> partial", c5.loc[OFF_DAY, "off_grid"] == 1 and c5.loc[OFF_DAY, "status"] == "partial", c5.loc[OFF_DAY].to_dict())
    check("a. a weekday with no bars inside the file's range is 'missing'; dates before the file are 'outside_file' (not gaps)",
          c5.loc[NO_DAY, "status"] == "missing" and c5.loc[dt.date(2024, 1, 2), "status"] == "outside_file", c5.loc[NO_DAY].to_dict())
    check("a. order-flow calendar days: a Sunday file expects 72 bars (18:00-24:00), Mon-Thu 276, Friday 204, Thanksgiving 228",
          [A.of_expected(dt.date(2024, 11, 3)), A.of_expected(dt.date(2024, 11, 4)), A.of_expected(dt.date(2024, 11, 8)),
           A.of_expected(dt.date(2024, 11, 28))] == [72, 276, 204, 228],
          [A.of_expected(dt.date(2024, 11, 3)), A.of_expected(dt.date(2024, 11, 4)), A.of_expected(dt.date(2024, 11, 8))])
    # ---- b. market state
    st = st.set_index(["trading_date", "session"])
    ok_start = (st.loc[(dt.date(2024, 11, 1), "asia"), "start_utc"] == utc(dt.date(2024, 10, 31), 18, 0)
                and st.loc[(dt.date(2024, 11, 4), "asia"), "start_utc"] == utc(dt.date(2024, 11, 3), 18, 0)
                and st.loc[(dt.date(2024, 11, 4), "ny"), "start_utc"] == utc(dt.date(2024, 11, 4), 9, 30)
                and st.loc[(dt.date(2024, 11, 1), "london"), "start_utc"] == utc(dt.date(2024, 11, 1), 2, 0))
    check("b. session starts across the DST end: Asia Fri Nov 1 = Thu 22:00 UTC, Asia Mon Nov 4 = Sun 23:00 UTC, NY 14:30 UTC", ok_start)
    b2 = bars.drop_duplicates("time").sort_values("time")
    bad = []
    for d in normal[:8] + [dt.date(2024, 11, 28)]:
        for nm, (h0, m0, h1, m1, prev) in {"asia": (18, 0, 2, 0, True), "london": (2, 0, 8, 30, False), "ny": (9, 30, 16, 0, False)}.items():
            a = utc(d - dt.timedelta(days=1), h0, m0) if prev else utc(d, h0, m0)
            e = min(utc(d, h1, m1), utc(d, *HALT.get(d, (17, 0))))
            x = b2[(b2["time"] >= a) & (b2["time"] < e)]
            r = st.loc[(d, nm)]
            if not (r["open"] == x["open"].iloc[0] and r["high"] == x["high"].max() and r["low"] == x["low"].min() and r["close"] == x["close"].iloc[-1]
                    and r["bars"] == len(x) and r["expected_bars"] == (e - a) // 300):
                bad.append((d, nm))
    check("b. session open/high/low/close/bars = the planted bars in hand-computed UTC windows (incl. Thanksgiving's short NY)", not bad, bad)
    check("b. Thanksgiving NY = 09:30-13:00 (42 bars), the day after = 09:30-13:15 (45 bars)",
          st.loc[(dt.date(2024, 11, 28), "ny"), "expected_bars"] == 42 and st.loc[(dt.date(2024, 11, 29), "ny"), "expected_bars"] == 45)
    days = weekdays()
    k = days.index(dt.date(2024, 11, 6))
    check("b. vix_prev on Nov 6 = Nov 5's close (10 + index), never Nov 6's own; vix_close_eod = Nov 6's",
          st.loc[(dt.date(2024, 11, 6), "ny"), "vix_prev"] == 10.0 + k - 1 and st.loc[(dt.date(2024, 11, 6), "ny"), "vix_close_eod"] == 10.0 + k)
    check("b. econ flags: FOMC on Nov 7 (all 3 sessions), CPI on Nov 13, none on Nov 8",
          bool(st.loc[(dt.date(2024, 11, 7), "asia"), "fomc"]) and bool(st.loc[(dt.date(2024, 11, 13), "ny"), "cpi"])
          and not bool(st.loc[(dt.date(2024, 11, 8), "ny"), "fomc"]) and "FOMC" in st.loc[(dt.date(2024, 11, 7), "ny"), "events"])
    check("b. ER of the 24 bars before London on the straight-run day = 1.0, net 2h = +24 pts",
          abs(st.loc[(ER_DAY, "london"), "er24_pre"] - 1.0) < 1e-12 and st.loc[(ER_DAY, "london"), "net2h_pre_pts"] == 24.0,
          st.loc[(ER_DAY, "london"), ["er24_pre", "net2h_pre_pts"]].to_dict())
    pdh = st.loc[(dt.date(2024, 11, 6), "asia"), "pdh"]
    prev = b2[(b2["time"] >= utc(dt.date(2024, 11, 4), 18, 0)) & (b2["time"] < utc(dt.date(2024, 11, 5), 17, 0))]
    check("b. pdh / pdl = the previous trading date's full Globex high / low", pdh == prev["high"].max()
          and st.loc[(dt.date(2024, 11, 6), "ny"), "pdl"] == prev["low"].min())
    check("b. the missing day has no rows; the day after it takes pdh from the last day WITH bars",
          NO_DAY not in set(st.index.get_level_values(0)) and not np.isnan(st.loc[(ER_DAY, "asia"), "pdh"]))
    # liquidity rule on arrays
    o = np.array([100, 101, 102, 103, 104, 100.0]); h = np.array([101, 102, 103, 106, 105, 101.0]); lo = np.array([99, 100, 101, 102, 101, 95.0])
    c = np.array([101, 102, 103, 104, 101, 96.0]); tm = np.array(["a", "b", "c", "d", "e", "f"])
    ev1 = A.liquidity_events(o, h, lo, c, tm, [("asia_hi", 104.0, "high")], 2.0)
    check("b. liquidity event: high 106 over a 104 level, close back under on the next bar -> depth 2, reclaim 1 bar, reversal 9 pts = 4.5 ATR",
          len(ev1) == 1 and ev1[0]["depth_pts"] == 2.0 and ev1[0]["reclaim_bars"] == 1 and ev1[0]["rev_pts"] == 6.0 and ev1[0]["et"] == "d"
          and ev1[0]["extreme_retaken"] is False, ev1)
    ev2 = A.liquidity_events(o, h, lo, c, tm, [("asia_hi", 99.0, "high")], 2.0)
    ev3 = A.liquidity_events(o, h, lo, c + 10, tm, [("asia_hi", 104.0, "high")], 2.0)
    check("b. no event when the session opened beyond the level, or when no close comes back inside within 6 bars", ev2 == [] and ev3 == [], (ev2, ev3))
    return data


def test_lookahead(tmp, data):
    base = os.path.join(tmp, "o1")
    s1 = pd.read_parquet(os.path.join(base, "market_state.parquet"))
    cut = utc(dt.date(2024, 11, 25), 4, 0)                        # inside London of Mon Nov 25
    data2 = os.path.join(tmp, "data2")
    shutil.copytree(data, data2)
    df = pd.read_csv(os.path.join(data2, "NQ_5m.csv"))
    m = df["time"] >= cut
    rng = np.random.default_rng(3)
    df.loc[m, "close"] = df.loc[m, "close"] + 500 + rng.normal(0, 40, m.sum()).round()
    df.loc[m, "high"] = df.loc[m, ["open", "close"]].max(axis=1) + 77
    df.loc[m, "low"] = df.loc[m, ["open", "close"]].min(axis=1) - 77
    df.to_csv(os.path.join(data2, "NQ_5m.csv"), index=False)
    v = pd.read_csv(os.path.join(data2, "VIX_1d.csv"))
    v.loc[v["date"] >= "2024-11-25", "close"] = 99.0
    v.to_csv(os.path.join(data2, "VIX_1d.csv"), index=False)
    _, s2, _ = build(data2, os.path.join(tmp, "o2"))
    pit = [k for k, (kind, _) in A.COLS.items() if kind == "pit"]
    eos = [k for k, (kind, _) in A.COLS.items() if kind == "eos"]
    a = s1.set_index(["trading_date", "session"])
    b = s2.set_index(["trading_date", "session"])
    started = a.index[a["start_utc"] <= cut - 300]                 # sessions whose start bar closed before the cut
    done = a.index[a["end_utc"] <= cut]

    def same(x, y):
        return x.equals(y) or all((pd.isna(p) and pd.isna(q)) or p == q for p, q in zip(x.tolist(), y.tolist()))
    bad_pit = [c for c in pit if not same(a.loc[started, c], b.loc[started, c])]
    bad_eos = [c for c in eos if not same(a.loc[done, c], b.loc[done, c])]
    check(f"c. no look-ahead: {len(pit)} pit columns of the {len(started)} sessions started before the cut are unchanged when every later bar and VIX row is rewritten",
          not bad_pit and len(started) > 50, bad_pit)
    check(f"c. ... and the {len(eos)} eos columns of the {len(done)} sessions finished before the cut too", not bad_eos and len(done) > 50, bad_eos)
    check("c. vix_close_eod is kind 'eod' (the day's VIX close comes after Asia / London end: it changed for the cut day's Asia row)",
          A.COLS["vix_close_eod"][0] == "eod" and a.loc[(dt.date(2024, 11, 25), "asia"), "vix_close_eod"] != b.loc[(dt.date(2024, 11, 25), "asia"), "vix_close_eod"])
    after = a.index[a["start_utc"] > cut]
    check("c. (the rewrite is real: sessions after the cut did change)", not same(a.loc[after, "close"], b.loc[after, "close"]))
    build(data, os.path.join(tmp, "o3"))
    check("c. idempotent: two builds from the same CSVs give byte-identical parquet files",
          all(sha(os.path.join(tmp, "o1", f)) == sha(os.path.join(tmp, "o3", f)) for f in ("coverage.parquet", "market_state.parquet")))


# ------------------------------------------------------------------------------------------------ d + e (committed outputs)
OUT = os.path.join(ROOT, "research", "athena")
WEB = os.path.join(ROOT, "tools", "web_public", "aegis", "data")


def test_stamps(tmp):
    """f. the stamp scan finds a planted time shift: files stamped like the tick bars -> shift 0 / lag 0; a 1m file stamped at the
    bar CLOSE -> best shift -1 min; a 5m file stamped at the close -> best lag +1 bar."""
    rng = np.random.default_rng(7)
    t0 = int(dt.datetime(2024, 3, 5, 18, 0, tzinfo=A.ET).timestamp())
    t1 = np.arange(t0, t0 + 2 * 23 * 3600, 60)
    px = 18000 + np.cumsum(rng.choice([-1.0, -0.5, -0.25, 0.25, 0.5, 1.0], len(t1)))
    true1 = pd.DataFrame({"time": t1, "open": px, "high": px + rng.choice([0.25, 0.5, 1.0], len(t1)), "low": px - rng.choice([0.25, 0.5, 1.0], len(t1)),
                          "close": px + rng.choice([-0.25, 0.0, 0.25], len(t1)), "volume": 10})
    true1["high"] = true1[["open", "high", "close"]].max(axis=1)
    true1["low"] = true1[["open", "low", "close"]].min(axis=1)

    def to5(d1):
        g = d1.assign(b=d1["time"] // 300 * 300).groupby("b")
        return pd.DataFrame({"time": g["b"].first(), "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                             "close": g["close"].last(), "volume": g["volume"].sum()}).reset_index(drop=True)
    of = to5(true1).rename(columns={"time": "t", "open": "o", "high": "h", "low": "l", "close": "c", "volume": "vol"})
    of["day"] = [str(x) for x in A.tdate_of(of["t"].to_numpy())]
    for c in ("buy", "sell", "unk"):
        of[c] = 0
    res = {}
    for name, f1, f5 in (("same", true1, to5(true1)), ("1m close-stamped", true1.assign(time=true1["time"] + 60), to5(true1)),
                         ("5m close-stamped", true1, to5(true1).assign(time=lambda x: x["time"] + 300))):
        d = os.path.join(tmp, "stamp_" + name.replace(" ", "_"))
        os.makedirs(d, exist_ok=True)
        f1.to_csv(os.path.join(d, "NQ_1m.csv"), index=False)
        f5.to_csv(os.path.join(d, "NQ_5m.csv"), index=False)
        of.to_parquet(os.path.join(d, "of_bars5m.parquet"))
        r = A.stamp_scan(d, d).get("TV") or {}
        res[name] = (r.get("best_shift_min"), r.get("best_lag_bars"))
    check("f. stamp scan: same stamps -> shift 0 / lag 0; 1m file stamped at the close -> shift -1; 5m file stamped at the close -> lag +1",
          res["same"] == (0, 0) and res["1m close-stamped"][0] == -1 and res["5m close-stamped"][1] == 1, res)


def test_slump():
    """g. the slump check (research/athena/slump_check.json, tools/athena_slump.py): V0 = the edge-health fresh trades, V1 changes
    nothing before the seam, the causes add up, and the lane JSON carries the sources table, the stamp check and the verdict."""
    p = os.path.join(OUT, "slump_check.json")
    if not os.path.isfile(p):
        check("g. research/athena/slump_check.json exists (python -X utf8 tools/athena_slump.py)", False)
        return
    s = json.load(open(p, encoding="utf-8"))
    eh = json.load(open(os.path.join(ROOT, "research", "lab", "edge_health.json"), encoding="utf-8")).get("fresh_trades") or []
    # night-1217: the edge light is refreshed nightly again (runner JOBS.md), so its fresh trades run past this study's window
    # (12-15 is in it now); the parity is about the study's own window, trade for trade
    w0, w1 = (list(s.get("window") or []) + ["", "9999-12-31"])[:2]
    eh = [t for t in eh if str(w0) <= str(t.get("day") or "") <= str(w1)]
    v0 = [r["v0_1m"] for r in s["lit"]["rows"] if r["v0_1m"]]
    check("g. slump V0 (files, live settings) = research/lab/edge_health.json fresh_trades, trade for trade (day, exit, $)",
          s["parity_edge_health"] and [(t["day"], t["exit"], round(t["pnl"], 1)) for t in eh] == [(r["day"], r["v0_1m"]["exit"], round(r["v0_1m"]["pnl"], 1)) for r in s["lit"]["rows"] if r["v0_1m"]]
          and abs(sum(t["pnl"] for t in v0) - s["lit"]["all"]["v0_1m"]["usd"]) < 0.5)
    w = s["lit"]["nq_window"]
    c = {x["cause"].split(" (")[0]: x for x in s["causes"]}
    meas = [x for x in s["causes"] if x["usd"] is not None]
    check("g. slump: V1 identical before the seam; the price-source cause = 5m files minus 5m NQ in the NQ window; the 1m-trigger cause is "
          "marked not measurable (never a number)", s["pre_seam_identical"] and abs(meas[1]["usd"] - (w["v0_5m"]["usd"] - w["v1_5m"]["usd"])) < 0.01
          and any(x["usd"] is None and "NOT measurable" in x["how"] for x in s["causes"]) and s["verdict"] in ("ARTIFACT", "REAL", "MIXED"), c.keys())
    oc = [o for o in s["lit"]["nq_outcome"] if "same_outcome_on_nq" in o]
    ok = True
    for o in oc:                             # the stored verdict agrees with its own numbers: a STOP exit <=> NQ went past the stop
        ok &= ((o["nq_past_stop_ticks"] > 0) == (o["exit"] == "STOP") and o["nq_short_of_target_ticks"] > 0) == o["same_outcome_on_nq"] or not o["entry_traded_on_nq"]
    check(f"g. slump: {len(oc)} LIT trades checked on NQ ticks; each 'same outcome' agrees with its numbers (STOP exit <=> NQ past the stop, target never reached)",
          len(oc) >= 5 and ok)
    cj = json.load(open(os.path.join(WEB, "coverage.json"), encoding="utf-8"))
    titles = [t["title"] for t in cj["tables"]]
    src = next((t for t in cj["tables"] if t["title"].startswith("Sources by date range")), None)
    check("g. coverage.json: sources by date range (PC rows say MNQ), the stamp check table, the slump verdict card + tables",
          src is not None and any("MNQ" in r[4] and r[0] == "data/NQ_5m.csv" for r in src["rows"]) and any(x.startswith("Stamp check") for x in titles)
          and any(x.startswith("Slump check: LIT $ by cause") for x in titles) and any(cd["label"].startswith("LIT slump") for cd in cj["cards"])
          and len(json.dumps(cj)) < 200_000, titles)


def test_committed(tmp, quick):
    man = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
    bad = []
    for rel, info in man["outputs"].items():
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p) or sha(p) != info["sha256"] or os.path.getsize(p) != info["bytes"] or (
                rel.endswith(".parquet") and len(pd.read_parquet(p)) != info["rows"]):
            bad.append(rel)
    check("d. manifest.json: every output's sha256, bytes and rows match the committed file (schema_version 1)", not bad and man.get("schema_version") == 1, bad)
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) + sum(os.path.getsize(os.path.join(WEB, f)) for f in os.listdir(WEB) if f in ("coverage.json", "market_state.json"))
    check(f"d. outputs stay small ({total / 1e6:.2f} MB < 50 MB)", total < 50e6)
    import pyarrow.parquet as pq
    meta = json.loads(pq.read_schema(os.path.join(OUT, "market_state.parquet")).metadata[b"athena"])
    st = pd.read_parquet(os.path.join(OUT, "market_state.parquet"))
    check("d. market_state columns = COLS, each with a kind (id / pit / eos / eod / label) in the parquet metadata",
          list(st.columns) == list(A.COLS) and set(v["kind"] for v in meta["columns"].values()) <= {"id", "pit", "eos", "eod", "label"}
          and set(meta["columns"]) == set(A.COLS))
    check("d. one row per (trading date, session), sessions asia / london / ny, bars <= expected + 0, start < end",
          not st.duplicated(["trading_date", "session"]).any() and set(st["session"]) == {"asia", "london", "ny"}
          and (st["start_utc"] < st["end_utc"]).all() and (st["bars"] <= st["expected_bars"]).all())
    cov = pd.read_parquet(os.path.join(OUT, "coverage.parquet"))
    qp = os.path.join(ROOT, "data", "clean", "audit", "quality_by_day.csv")
    if os.path.isfile(qp):
        q = pd.read_csv(qp)
        q = q[q["file"] == "NQ_5m"][["day", "bars"]]
        m = cov[cov["file"] == "NQ_5m"].assign(day=lambda x: x["date"].astype(str))[["day", "bars"]]
        j = q.merge(m, on="day", suffixes=("_old", "_new"))
        check(f"d. NQ 5m bars per day = the older independent audit (data/clean/audit/quality_by_day.csv) on all {len(j)} shared days",
              len(j) == len(q) and (j["bars_old"] == j["bars_new"]).all(), j[j["bars_old"] != j["bars_new"]].head())
    one = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    t = one["time"].values
    ny = st[(st["session"] == "ny") & st["complete"] & (st["trading_date"].astype(str) >= "2026-01-05")].head(40)
    bad = [r.trading_date for r in ny.itertuples() if (np.searchsorted(t, r.end_utc) - np.searchsorted(t, r.start_utc)) > 300 and (
        one["high"].values[np.searchsorted(t, r.start_utc):np.searchsorted(t, r.end_utc)].max() != r.high
        or one["low"].values[np.searchsorted(t, r.start_utc):np.searchsorted(t, r.end_utc)].min() != r.low)]
    check(f"d. NY high / low from data/NQ_1m.csv = from 5m on {len(ny)} 2026 sessions", not bad, bad)
    xc = A.of_xcheck(OUT, os.path.join(ROOT, "data"))
    if xc:
        tv = {d: v for d, v in xc.items() if d <= str(A.PC_SEAM)}
        check(f"d. order-flow tick bars vs data/NQ_5m.csv, TradingView era ({len(tv)} days): OHLC within 1 tick on >= 90% of bars every day, stamp lag 0 (both open-stamped), offset 0",
              tv and all(v["agree_1tick"] >= 0.9 and v["stamp_lag_s"] == 0 and v["offset_pts"] == 0 for v in tv.values()),
              {d: v for d, v in tv.items() if v["agree_1tick"] < 0.9})
    tr = meta.get("trades") or {}
    if tr.get("lit_live") and tr.get("atlas_fresh_fixed"):
        check("d. every LIT (run lit_live) and ATLAS (run atlas_fresh_fixed) trade sits on exactly one session row",
              int(st["lit_n"].sum()) == tr["lit_live"]["trades"] and int(st["atlas_n"].sum()) == tr["atlas_fresh_fixed"]["trades"],
              (st["lit_n"].sum(), st["atlas_n"].sum(), tr))
        tf = pd.read_parquet(os.path.join(OUT, "trade_features.parquet"))
        check("d. trade_features: one row per run trade, every feature from COMPLETED bars (last bar open + 5 min <= entry), against_2h = dir opposes the 2 h move",
              len(tf) == tr["lit_live"]["trades"] + tr["atlas_fresh_fixed"]["trades"] and bool(((tf["last_bar_t"] + 300) <= tf["entry_t"]).all())
              and bool(((tf["entry_t"] - tf["last_bar_t"]) < 600).all())
              and bool((tf["against_2h"] == ((np.sign(tf["net2h_pts"]) != tf["dir"]) & (tf["net2h_pts"] != 0))).all()),
              (len(tf), (tf["entry_t"] - tf["last_bar_t"]).describe().to_dict()))
        check("d. labels are null (unknown), not 0, after a run's end: LIT session rows after lit_live's last date",
              st[st["trading_date"].astype(str) > tr["lit_live"]["covers_to"]]["lit_n"].isna().all())
    if not quick:
        rng_rows = st[(st["complete"]) & (st["trading_date"].astype(str).isin(["2022-06-15", "2024-08-05", "2026-11-18"]))]
        picks = [rng_rows[(rng_rows["trading_date"].astype(str) == "2022-06-15") & (rng_rows["session"] == "ny")],
                 rng_rows[(rng_rows["trading_date"].astype(str) == "2024-08-05") & (rng_rows["session"] == "london")],
                 rng_rows[(rng_rows["trading_date"].astype(str) == "2026-11-18") & (rng_rows["session"] == "asia")]]
        pit = [k for k, (kind, _) in A.COLS.items() if kind == "pit"]
        src = os.path.join(ROOT, "data")
        full = pd.read_csv(os.path.join(src, "NQ_5m.csv"))
        bad = []
        for p in picks:
            r = p.iloc[0]
            d2 = os.path.join(tmp, "cut")
            os.makedirs(os.path.join(d2, "news"), exist_ok=True)
            for f in ("VIX_1d.csv", "VXN_1d.csv", "GEX_1d.csv", "NQ_rolls.json"):
                if os.path.isfile(os.path.join(src, f)):
                    shutil.copy(os.path.join(src, f), d2)
            shutil.copy(os.path.join(src, "news", "events.csv"), os.path.join(d2, "news"))
            full[full["time"] <= r["start_utc"]].to_csv(os.path.join(d2, "NQ_5m.csv"), index=False)   # up to the session's first bar
            s2, _, _ = A.build_state(d2, os.path.join(tmp, "nolab"), with_trades=False)
            r2 = s2[(s2["trading_date"] == r["trading_date"]) & (s2["session"] == r["session"])].iloc[0]
            for c in pit:
                x, y = r[c], r2[c]
                if not ((pd.isna(x) and pd.isna(y)) or x == y):
                    bad.append((str(r["trading_date"]), r["session"], c, x, y))
            shutil.rmtree(d2)
        check("d. real data, no look-ahead: 3 sessions (2022-06-15 NY, 2024-08-05 London, 2026-11-18 Asia) rebuilt from the bars up to their first bar give the same pit values",
              not bad, bad)
        rc = A.main(["check", "--out", OUT])
        print(f"  [INFO] committed parquet vs a fresh build from today's data/: {'fresh' if rc == 0 else 'STALE (re-run python -X utf8 tools/athena_db.py all)'}")
    # ---- e. lane JSON
    for lane in ("coverage", "market_state"):
        p = os.path.join(WEB, f"{lane}.json")
        raw = open(p, encoding="utf-8").read()
        j = json.loads(raw)
        ok = (j.get("v") == 1 and j.get("lane") == lane and j.get("status") in ("done", "partial", "insufficient_data")
              and all(k in j for k in ("title", "generated", "headline", "verdict", "cards", "tables", "findings", "next", "files"))
              and all({"label", "value", "note", "level"} <= set(c) and c["level"] in ("ok", "warn", "bad", "info") for c in j["cards"])
              and all(f["kind"] in ("evidence", "math", "hypothesis", "unverified") for f in j["findings"])
              and all(len(r) == len(t["columns"]) for t in j["tables"] for r in t["rows"])
              and re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", j["generated"]))
        check(f"e. {lane}.json: the lane envelope (v, lane, status, cards / tables / findings kinds, row widths), {len(raw) // 1024} KB < 200 KB", ok and len(raw) < 200_000)
        check(f"e. {lane}.json: no e-mail address or account id", "@" not in raw and not re.search(r"\b(?:MFFU|acct)[-_ ]?\d{4,}", raw, re.I))
        for f in j["files"]:
            if not os.path.exists(os.path.join(ROOT, f)):
                check(f"e. {lane}.json files[] exist: {f}", False)
    cj = json.load(open(os.path.join(WEB, "coverage.json"), encoding="utf-8"))
    m5 = cov[(cov["file"] == "NQ_5m") & ~cov["status"].isin(["outside_file", "closed"])]
    card = next(c for c in cj["cards"] if c["label"].startswith("NQ 5m sessions"))
    check("e. coverage.json's NQ 5m card = a recount of coverage.parquet (verified counts, never estimates)",
          card["value"] == f"{int((m5['status'] == 'complete').sum())} complete / {len(m5)}", card)
    of = cov[cov["file"] == "OF_ticks_day"]
    check("e. the order-flow count shown is the files actually listed (of_days.json), and '~300' is labelled NOT VERIFIED",
          any(c["value"] == "NOT VERIFIED" for c in cj["cards"]) and f"{len(of)} files" in json.dumps(cj["cards"]))
    mj = json.load(open(os.path.join(WEB, "market_state.json"), encoding="utf-8"))
    check("e. market_state.json: strategy patterns are labelled hypotheses (never evidence), verdict says hypotheses only",
          "HYPOTHES" in mj["verdict"] and all(f["kind"] != "evidence" or not re.search(r"\bPF\b", f["text"]) for f in mj["findings"]))


def main():
    quick = "--quick" in sys.argv
    tmp = tempfile.mkdtemp(prefix="t_athena_")
    try:
        print("a/b. planted data")
        data = test_planted(tmp)
        print("c. look-ahead + idempotence")
        test_lookahead(tmp, data)
        print("d/e. committed outputs")
        test_committed(tmp, quick)
        print("f/g. stamp scan + slump check")
        test_stamps(tmp)
        test_slump()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n_bad = sum(1 for _, ok in RESULTS if not ok)
    print(f"\n{len(RESULTS) - n_bad}/{len(RESULTS)} passed")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
