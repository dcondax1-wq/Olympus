"""Liquidity draws (tools/liquidity_draws.py + research/liquidity-draws-2026-12-03/model.json): contract, taken logic, NO LOOK-AHEAD.

  a. hand-made bars: a level traded through by one tick is taken, a touch is not (settle: a touch is enough); gap-open = taken
  b. levels at a checkpoint are identical when every later bar of the day is scrambled (no look-ahead)
  c. output contract: keys, v=1, sides, p_next in [0, 1] or null, taken levels carry no p_next, small file, no private words
  d. model.json: every checkpoint, monotone-ish in distance, the weekly-level shift lowers the odds
  e. red team 2026-12-03: odds interpolated between checkpoints (not the last checkpoint's row), stale bars pause the odds,
     empty / missing bars file gives an honest JSON (no traceback), a high exactly at price is not "taken"

  python -X utf8 -m tests.test_liquidity_draws
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import liquidity_draws as LD  # noqa: E402

RES = []


def check(name, cond, detail=""):
    RES.append((name, bool(cond)))
    print(("ok   " if cond else "FAIL ") + name + (f"  ({detail})" if detail and not cond else ""))


def synth_days(n=18, base=100.0):
    """n flat days (18:00-17:00 ET, 5m bars) with range base +- 10; returns a bars DataFrame."""
    rows = []
    start = pd.Timestamp("2026-03-01 18:00", tz=LD.NY)   # Sunday evening -> Monday trading day
    d = 0
    day0 = start
    while d < n:
        if day0.weekday() in (4, 5):                     # no session opening Fri/Sat evening
            day0 += pd.Timedelta(days=1)
            continue
        for k in range(276):                             # 18:00 -> 17:00 = 23 h = 276 bars
            t = day0 + pd.Timedelta(minutes=5 * k)
            rows.append([int(t.timestamp()), base, base + 10, base - 10, base])
        day0 += pd.Timedelta(days=1)
        d += 1
    return pd.DataFrame(rows, columns=["time", "open", "high", "low", "close"])


def as_bars(raw):
    p = os.path.join(tempfile.mkdtemp(), "b.csv")
    raw.to_csv(p, index=False)
    return LD.load_bars(p)


def test_taken():
    raw = synth_days()
    df = as_bars(raw)
    days = LD.split_days(df)
    i = len(days) - 1
    ctx = LD.day_context(days, i)
    check("a context built on synthetic days", ctx is not None)
    lv = {k: px for k, px, _ in ctx["levels"]}
    check("a PDH / PDL / settle from the prior day", lv.get("pdh") == 110 and lv.get("pdl") == 90 and lv.get("settle") == 100)
    td, D = days[i]
    D = {k: v.copy() for k, v in D.items()}
    days[i] = (td, D)
    # 10:00 ET bar pokes 1 tick above PDH; 11:00 bar only touches PDL
    e10 = (600 - 1080) % 1440
    e11 = (660 - 1080) % 1440
    j10 = int(np.searchsorted(D["e"], e10)); j11 = int(np.searchsorted(D["e"], e11))
    D["h"][j10] = 110.25
    D["l"][j11] = 90.0
    r = LD.levels_at(days, i, ctx, LD.CHECKPOINTS["09:30"])
    lvls, px, cpi = r
    by = {x["k"]: x for x in lvls}
    check("a PDH untaken at 09:30", by["pdh"]["taken_i"] is None and by["pdh"]["side"] == "above")
    check("a PDH taken by 16:00 (1 tick through)", LD.outcome(D, by["pdh"], cpi) == j10)
    check("a PDL touch is NOT taken", LD.outcome(D, by["pdl"], cpi) is None)
    # settle needs only a touch: put it below and touch it
    D["l"][j11] = 100.0 - 15
    by["settle"]["side"] = "below"
    check("a settle touch counts", LD.outcome(D, {**by["settle"], "px": 85.0}, cpi) == j11)
    # gap open beyond PDH = already run
    D2 = {k: v.copy() for k, v in D.items()}
    D2["h"][:] = 130; D2["l"][:] = 115; D2["c"][:] = 120
    days2 = days[:-1] + [(td, D2)]
    r2 = LD.levels_at(days2, i, ctx, LD.CHECKPOINTS["09:30"])
    by2 = {x["k"]: x for x in r2[0]}
    check("a gap above PDH counts as taken", by2["pdh"]["taken_i"] is not None)


def test_no_lookahead():
    df = LD.load_bars().tail(45 * 276).reset_index(drop=True)
    days = LD.split_days(df)
    rng = np.random.default_rng(3)
    bad = 0; n = 0
    for i in range(len(days) - 12, len(days) - 1):
        td, D = days[i]
        ctx = LD.day_context(days, i)
        if ctx is None or len(D["e"]) < 200:
            continue
        for cp, ce in LD.CHECKPOINTS.items():
            a = LD.levels_at(days, i, ctx, ce)
            if a is None:
                continue
            cpi = a[2]
            D2 = {k: v.copy() for k, v in D.items()}
            m = len(D2["h"]) - cpi
            D2["h"][cpi:] = D2["h"][cpi:] + rng.uniform(-300, 300, m)
            D2["l"][cpi:] = D2["l"][cpi:] + rng.uniform(-300, 300, m)
            D2["c"][cpi:] = D2["c"][cpi:] + rng.uniform(-300, 300, m)
            days2 = days[:i] + [(td, D2)] + days[i + 1:]
            b = LD.levels_at(days2, i, ctx, ce)
            ka = [(x["k"], x["px"], x["side"], x["taken_i"]) for x in a[0]]
            kb = [(x["k"], x["px"], x["side"], x["taken_i"]) for x in b[0]]
            n += 1
            bad += ka != kb
    check("b levels identical when later bars are scrambled", n > 30 and bad == 0, f"{bad}/{n}")


def test_contract():
    df = LD.load_bars().tail(40 * 276).reset_index(drop=True)
    # mid-session snapshot (cut the last day at 10:40 ET) and end-of-data snapshot
    last_td = LD.split_days(df)[-1][0]
    cut = pd.Timestamp(last_td + " 10:40", tz=LD.NY).timestamp()
    for name, d in (("mid", df[df.time < cut].reset_index(drop=True)), ("end", df)):
        out = LD.build(d, now_t=int(d.time.iloc[-1]) + 360)          # as if run right after the newest bar
        s = json.dumps(out)
        check(f"c {name}: keys", all(k in out for k in ("v", "t", "day", "levels", "note")) and out["v"] == 1)
        check(f"c {name}: has levels", len(out["levels"]) >= 6)
        ok = all(x["side"] in ("above", "below") and isinstance(x["taken"], bool) and
                 (x["p_next"] is None or 0 <= x["p_next"] <= 1) and (not x["taken"] or x["p_next"] is None) and
                 all(k in x for k in ("k", "label", "px", "side", "taken", "taken_t", "p_next", "n")) for x in out["levels"])
        check(f"c {name}: level fields", ok)
        check(f"c {name}: small + private-safe", len(s) < 20000 and "BLITZ" not in s.upper() and "@" not in s)
        if name == "mid":
            check("c mid: odds present at 10:30", out["checkpoint"] == "10:30" and
                  any(x["p_next"] is not None for x in out["levels"]))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "x.json")
        LD.write(LD.build(df), p)
        check("c write() makes valid JSON", json.load(open(p, encoding="utf-8"))["v"] == 1)


def test_model():
    m = json.load(open(LD.MODEL, encoding="utf-8"))
    check("d model has every checkpoint", set(m["table"]) == set(LD.CHECKPOINTS))
    mono = all(cells[0]["p"] > cells[-1]["p"] + 0.5 for cells in m["table"].values())
    check("d near levels far likelier than far ones", mono)
    later = m["table"]["15:00"][5]["p"] < m["table"]["09:30"][5]["p"]
    check("d same distance less likely later in the day", later)
    p0 = 0.5
    check("d weekly-high shift present and lowers odds", "k=pwh" in m.get("adjust", {}) and LD.adjust(p0, "pwh", "15-20", m) < p0)


def test_redteam():
    m = json.load(open(LD.MODEL, encoding="utf-8"))
    tab = m["table"]
    # interpolation: exactly at a checkpoint = that row; halfway = the mean of the two rows; after 15:00 it heads to 0 at 16:00
    for b in (3, 5, 7):
        d = (LD.DIST_BINS[b] + LD.DIST_BINS[b + 1]) / 2
        p0, _ = LD.table_p(m, LD.CHECKPOINTS["10:30"], d)
        check(f"e bin {b}: at 10:30 = the 10:30 row", abs(p0 - tab["10:30"][b]["p"]) < 1e-12)
        mid = (LD.CHECKPOINTS["10:30"] + LD.CHECKPOINTS["12:00"]) // 2
        pm, n = LD.table_p(m, mid, d)
        want = (tab["10:30"][b]["p"] + tab["12:00"][b]["p"]) / 2
        check(f"e bin {b}: 11:15 = halfway 10:30 -> 12:00 (not the 10:30 row)", abs(pm - want) < 1e-9 and pm < p0,
              f"{pm} vs {want}")
        check(f"e bin {b}: n = the smaller cell", n == min(tab["10:30"][b]["n"], tab["12:00"][b]["n"]))
        late, _ = LD.table_p(m, LD.END_E - 5, d)
        check(f"e bin {b}: 15:55 well under the 15:00 row", late < tab["15:00"][b]["p"] / 4 + 1e-9)
    check("e before 02:00 / at 16:00 no odds", LD.table_p(m, 100, 0.1) == (None, None) and LD.table_p(m, LD.END_E, 0.1)[0] is None)
    small = {"table": {"10:30": [{"p": 0.5, "n": 10}] * 11, "12:00": [{"p": 0.4, "n": 500}] * 11}}
    check("e a cell under 30 cases gives no odds", LD.table_p(small, LD.CHECKPOINTS["10:30"] + 10, 0.1)[0] is None)
    check("e junk model gives no odds, no crash", LD.table_p({"table": {"10:30": "x"}}, 1000, 0.1)[0] is None
          and LD.table_p(None, 1000, 0.1)[0] is None)
    check("e adjust survives p = 0 and p = 1", 0 <= LD.adjust(0.0, "pwh", "na", m) < 0.01 and 0.99 < LD.adjust(1.0, "x", "na", m) <= 1)
    # the live product uses the interpolated odds (10:40 run: between the 10:30 and 12:00 rows)
    df = LD.load_bars().tail(40 * 276).reset_index(drop=True)
    last_td = LD.split_days(df)[-1][0]
    cut = pd.Timestamp(last_td + " 11:15", tz=LD.NY).timestamp()
    d = df[df.time < cut].reset_index(drop=True)
    now = int(d.time.iloc[-1]) + 360
    out = LD.build(d, model=m, now_t=now)
    e_now = int(d.e.iloc[-1]) + 5
    vb = LD.vix_band(LD.prior_vix(LD.load_vix(), out["day"]))
    ok = n_odds = 0
    for x in out["levels"]:
        if x["p_next"] is None:
            continue
        n_odds += 1
        q, _ = LD.table_p(m, e_now, x["dist_adr"])
        ok += abs(LD.adjust(q, x["k"], vb, m, out["adr"]) - x["p_next"]) < 1e-3
    check("e live odds = interpolated table odds", n_odds >= 1 and ok == n_odds, f"{ok}/{n_odds}")
    check("e fresh run: bar_t set, not stale", out["bar_t"] == int(d.time.iloc[-1]) + 300 and out["stale"] is False)
    # stale: same bars, run 2 h later -> odds paused, said in the note
    st = LD.build(d, model=m, now_t=now + 7200)
    check("e stale bars mid-session pause every p_next", st["stale"] is True and all(x["p_next"] is None for x in st["levels"])
          and "old" in st["note"] and len(st["levels"]) == len(out["levels"]))
    # after the close a quiet feed is normal: not stale
    full = LD.build(df, model=m, now_t=int(df.time.iloc[-1]) + 3 * 86400)
    check("e after 16:00 not flagged stale", full["stale"] is False and "closed" in full["note"])
    # empty bars / missing file
    empty = LD.build(df.iloc[0:0], model=m, now_t=now)
    check("e empty bars: honest JSON", empty["levels"] == [] and empty["stale"] is True and "No bars" in empty["note"])
    with tempfile.TemporaryDirectory() as tmp:
        outp = os.path.join(tmp, "o.json")
        rc = LD.main(["--bars", os.path.join(tmp, "missing.csv"), "--out", outp])
        j = json.load(open(outp, encoding="utf-8"))
        check("e missing bars file: exit 1 + honest JSON", rc == 1 and j["levels"] == [] and "unreadable" in j["note"])
        bad = os.path.join(tmp, "bad.csv")
        open(bad, "w").write("time,open,high,low,close\nabc,1,2,0,1\n")
        rc2 = LD.main(["--bars", bad, "--out", outp])
        check("e garbled bars file: no traceback", rc2 in (0, 1) and json.load(open(outp, encoding="utf-8"))["v"] == 1)
    # a prior-day high exactly at the checkpoint price is still above and untaken
    raw = synth_days()
    dfx = as_bars(raw)
    days = LD.split_days(dfx)
    i = len(days) - 1
    ctx = LD.day_context(days, i)
    td, D = days[i]
    D = {k: v.copy() for k, v in D.items()}
    cpi = int(np.searchsorted(D["e"], LD.CHECKPOINTS["09:30"]))
    D["c"][cpi - 1] = 110.0                                          # close exactly at PDH (110), never traded through
    days[i] = (td, D)
    by = {x["k"]: x for x in LD.levels_at(days, i, ctx, LD.CHECKPOINTS["09:30"])[0]}
    check("e PDH exactly at price: above + untaken", by["pdh"]["side"] == "above" and by["pdh"]["taken_i"] is None)
    D["c"][cpi - 1] = 90.0
    by = {x["k"]: x for x in LD.levels_at(days, i, ctx, LD.CHECKPOINTS["09:30"])[0]}
    check("e PDL exactly at price: below + untaken", by["pdl"]["side"] == "below" and by["pdl"]["taken_i"] is None)


if __name__ == "__main__":
    test_taken()
    test_no_lookahead()
    test_contract()
    test_model()
    test_redteam()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} passed")
    sys.exit(1 if bad else 0)
