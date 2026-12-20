"""Liquidity walls history (day-1220-hubs-liquidity): data/NQ_5m.csv -> tools/web_public/nq/hubs/liq_walls.json for the Data hub
'Liquidity map' (renaissance/hubs/s_liquidity.js).

    python -X utf8 tools/hubs/liq_walls_build.py
    python -X utf8 tools/hubs/liq_walls_build.py --src data/NQ_5m.csv --out path/liq_walls.json

The hub draws six walls for the next session: the last session's high and low, its Asia (20:00-24:00 ET) and London (02:00-05:00 ET)
highs and lows. This file says how often each kind of wall, still untouched at the 17:00 ET close, was traded through in the NEXT
session, overall and by how far it sat from the close (in day ranges: the 20-session average high-low). Same definitions as the page.
NQ futures 5m bars only (TradingView NQ1! export / NinjaTrader), never Yahoo / CFD; market data only, never an account file.
Run nightly by tools/hubs/nightly.py (DATA_HUBS); a missing source keeps the old file. Checked by tests/test_hub_liq_walls.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "data", "NQ_5m.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "liq_walls.json")
ET = ZoneInfo("America/New_York")
KINDS = {"pdh": "Prior day high", "pdl": "Prior day low", "ah": "Asia high", "al": "Asia low", "lh": "London high", "ll": "London low"}
BUCKETS = [(0.0, 0.25, "under a quarter of a day's range"), (0.25, 0.5, "a quarter to half a day's range"),
           (0.5, 1.0, "half to one day's range"), (1.0, 99.0, "more than a day's range")]


def read_bars(path: str) -> list:
    """-> [(t, h, l, c)] sorted, bad rows dropped."""
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                out.append((int(float(r["time"])), float(r["high"]), float(r["low"]), float(r["close"])))
            except (KeyError, TypeError, ValueError):
                continue
    out.sort()
    return out


def sessions(bars: list) -> list:
    """CME sessions 18:00 -> 17:00 ET, named by the end date; each with its bars as (et_minute, h, l, c)."""
    by = {}
    for t, h, lo, c in bars:
        e = dt.datetime.fromtimestamp(t, ET)
        d = e.date() + dt.timedelta(days=1) if e.hour >= 18 else e.date()
        if e.hour == 17 or d.weekday() >= 5:
            continue
        by.setdefault(d, []).append((e.hour * 60 + e.minute, h, lo, c, e.hour >= 18))
    out = []
    for d in sorted(by):
        b = by[d]
        if len(b) < 60:                                  # holidays / half days with few bars
            continue
        b.sort(key=lambda x: (not x[4], x[0]))           # evening bars first, then the day
        out.append({"d": d.isoformat(), "bars": [(m, h, lo, c) for m, h, lo, c, _ in b]})
    return out


def walls(s: dict) -> dict:
    """the six walls of a session: {kind: (price, swept_in_session)}; Asia / London may be missing."""
    b = s["bars"]
    out = {"pdh": (max(x[1] for x in b), False), "pdl": (min(x[2] for x in b), False)}
    for kh, kl, a, z in (("ah", "al", 20 * 60, 24 * 60), ("lh", "ll", 2 * 60, 5 * 60)):
        idx = [i for i, x in enumerate(b) if a <= x[0] < z]       # bars run 18:00 -> 17:00, so Asia is evening, London morning
        if not idx:
            continue
        hi, lo, end = max(b[i][1] for i in idx), min(b[i][2] for i in idx), idx[-1]
        later = b[end + 1:]
        out[kh] = (hi, any(x[1] > hi for x in later))
        out[kl] = (lo, any(x[2] < lo for x in later))
    return out


def build(bars: list) -> dict:
    ss = sessions(bars)
    if len(ss) < 40:
        raise ValueError("too few sessions")
    rng = [max(x[1] for x in s["bars"]) - min(x[2] for x in s["bars"]) for s in ss]
    st = {k: {"n": 0, "hit": 0, "b": [[0, 0] for _ in BUCKETS]} for k in KINDS}
    for k in range(20, len(ss) - 1):
        adr = sum(rng[k - 19:k + 1]) / 20
        close = ss[k]["bars"][-1][3]
        nh, nl = max(x[1] for x in ss[k + 1]["bars"]), min(x[2] for x in ss[k + 1]["bars"])
        for kind, (px, swept) in walls(ss[k]).items():
            if swept:
                continue                                 # only walls still full at the close, as the page shows them
            up = kind in ("pdh", "ah", "lh")
            hit = nh >= px if up else nl <= px
            dist = abs(px - close) / max(adr, 1e-9)
            o = st[kind]
            o["n"] += 1
            o["hit"] += hit
            for j, (a, z, _) in enumerate(BUCKETS):
                if a <= dist < z:
                    o["b"][j][0] += 1
                    o["b"][j][1] += hit
    kinds = {}
    for k, o in st.items():
        if not o["n"]:
            continue
        kinds[k] = {"name": KINDS[k], "n": o["n"], "touch": round(o["hit"] / o["n"], 3),
                    "by_dist": [{"lo": a, "hi": z, "say": w, "n": n, "touch": round(h / n, 3) if n else None}
                                for (a, z, w), (n, h) in zip(BUCKETS, o["b"])]}
    pd = kinds.get("pdh"), kinds.get("pdl")
    head = "Untouched walls of resting stops get traded through most often when they sit close to price."
    near = [v["by_dist"][0] for v in kinds.values() if v["by_dist"][0]["n"]]
    far = [v["by_dist"][3] for v in kinds.values() if v["by_dist"][3]["n"]]
    if near and far:
        pn = sum(b["touch"] * b["n"] for b in near) / sum(b["n"] for b in near)
        pf = sum(b["touch"] * b["n"] for b in far) / sum(b["n"] for b in far)
        head = ("A wall of resting stops within a quarter of a day's range was traded through the next session %d%% of the time; "
                "one more than a day's range away only %d%%." % (round(pn * 100), round(pf * 100)))
    if pd[0] and pd[1]:
        head += " Prior-day high: %d%%, prior-day low: %d%%." % (round(pd[0]["touch"] * 100), round(pd[1]["touch"] * 100))
    return {"id": "liq_walls", "v": 1, "asof": ss[-1]["d"], "since": ss[0]["d"], "sessions": len(ss),
            "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "src": "data/NQ_5m.csv (NQ1! futures 5m bars)", "headline": head, "kinds": kinds,
            "method": ("Each session's high / low, Asia (20:00-24:00 ET) and London (02:00-05:00 ET) high / low; a wall counts only if no later "
                       "bar of its own session traded through it; touched = the next session's high (or low) reached it. Distance = "
                       "|wall - 17:00 close| / the 20-session average range.")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="NQ 5m bars -> nq/hubs/liq_walls.json")
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    try:
        d = build(read_bars(a.src))
    except (OSError, ValueError) as e:
        print(f"liq_walls: not built, old file kept ({e})")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"liq_walls: {d['sessions']} sessions to {d['asof']}: {d['headline']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
