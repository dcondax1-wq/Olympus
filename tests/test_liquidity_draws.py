"""Liquidity draws (tools/liquidity_draws.py + research/liquidity-draws-2026-12-03/model.json): contract, taken logic, NO LOOK-AHEAD.

  a. hand-made bars: a level traded through by one tick is taken, a touch is not (settle: a touch is enough); gap-open = taken
  b. levels at a checkpoint are identical when every later bar of the day is scrambled (no look-ahead)
  c. output contract: keys, v=1, sides, p_next in [0, 1] or null, taken levels carry no p_next, small file, no private words
  d. model.json: every checkpoint, monotone-ish in distance, the weekly-level shift lowers the odds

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
        out = LD.build(d)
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
    check("d weekly-high shift lowers odds", LD.adjust(p0, "pwh", "15-20", m) < p0 if "k=pwh" in m.get("adjust", {}) else True)


if __name__ == "__main__":
    test_taken()
    test_no_lookahead()
    test_contract()
    test_model()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} passed")
    sys.exit(1 if bad else 0)
