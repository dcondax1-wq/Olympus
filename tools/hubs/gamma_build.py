"""Gamma field data (day-1219-hubs): data/GEX_1d.csv -> tools/web_public/nq/hubs/gamma.json for the Data hub 'Gamma field'.

    python -X utf8 tools/hubs/gamma_build.py                  # last 250 days
    python -X utf8 tools/hubs/gamma_build.py --days 250 --out path/gamma.json

The site cannot read data/, so this copies the last ~250 days of dealer gamma (GEX, $ of S&P 500 gamma per 1% move, SqueezeMetrics
free file) and the dark-pool index (DIX) into one small JSON: {"id": "gamma", "asof", "rows": [[date, gex_bn, dix], ...], ...}.
Only those three columns (no index price), GEX in $ billions, 2 decimals; DIX as a fraction, 4 decimals. Market data only: never an
account file. Since day-1220-hubs-liquidity also: "headline" (one plain sentence), "regime" (plain words), "streak" (days in a row
in the same regime), "flip" (how often a similar reading flipped sign within a week), "next_range" (the next-day NQ range after a
similar reading, from data/NQ_1d.csv futures bars) and "dix" (5-day vs 20-day average). Run by tools/hubs/nightly.py (step "datahubs") so it stays fresh; checked by tests/test_hub_gamma_build.py.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "data", "GEX_1d.csv")
NQ_1D = os.path.join(ROOT, "data", "NQ_1d.csv")      # NQ1! futures daily bars (TradingView export / NinjaTrader), never Yahoo / CFD
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "gamma.json")


def read_rows(path: str) -> list:
    """-> [(date, gex, dix)] sorted by date, bad / empty rows dropped, one row per date (the last one wins)."""
    by = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                d = dt.date.fromisoformat((r.get("date") or "").strip()[:10]).isoformat()
                g, x = float(r["gex"]), float(r["dix"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isfinite(g) and math.isfinite(x) and 0 < x < 1:
                by[d] = (d, g, x)
    return [by[k] for k in sorted(by)]


def read_nq_days(path: str) -> list:
    """NQ futures daily bars -> [(date, high, low, close)] sorted by date (the bar's UTC date names the session). [] when missing."""
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    t = int(float(r["time"]))
                    h, lo, c = float(r["high"]), float(r["low"]), float(r["close"])
                except (KeyError, TypeError, ValueError):
                    continue
                if h >= lo > 0 and c > 0:
                    out[dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()] = (h, lo, c)
    except OSError:
        return []
    return [(d, *out[d]) for d in sorted(out)]


def _q(xs: list, k: float) -> float:
    """k-th quantile (linear), xs sorted."""
    if not xs:
        return float("nan")
    f = (len(xs) - 1) * k
    i = int(f)
    return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (f - i)


def trailing_pct(gs: list, win: int = 250) -> list:
    """each day's GEX as a percentile of its own trailing year (so 2012 and 2026 readings compare fairly); None for the first 60 days."""
    out = []
    for i, g in enumerate(gs):
        w = gs[max(0, i - win + 1):i + 1]
        out.append(sum(1 for x in w if x <= g) / len(w) if len(w) >= 60 else None)
    return out


def streak(rows: list) -> dict:
    """days in a row in today's regime (same sign), and the longest run of each sign in the shown window."""
    sign = rows[-1][1] >= 0
    n = 0
    for r in reversed(rows):
        if (r[1] >= 0) != sign:
            break
        n += 1
    return {"days": n, "sign": "positive" if sign else "negative"}


def extras(all_rows: list, nq: list, show: int = 250) -> dict:
    """The plain-words extras (day-1220-hubs-liquidity): regime words, streak, flip risk, the next-day NQ range after a similar reading,
    DIX 5-day vs 20-day. 'Similar' = a day whose GEX sat within 8 percentile points of today's, each measured against its own trailing
    year. Ranges are % of the prior close turned into points at today's NQ price, so 2021 and 2026 days compare fairly."""
    gs = [r[1] for r in all_rows]
    tp = trailing_pct(gs)
    last = all_rows[-1]
    pos = last[1] >= 0
    tnow = tp[-1] if tp[-1] is not None else 0.5
    sim = [i for i in range(len(all_rows) - 1) if tp[i] is not None and abs(tp[i] - tnow) <= 0.08]
    st = streak(all_rows)
    # flip risk: of the similar days, how often did GEX change sign within the next 5 trading days
    fl = [i for i in sim if i + 5 < len(all_rows)]
    flips = sum(1 for i in fl if any((gs[j] >= 0) != (gs[i] >= 0) for j in range(i + 1, i + 6)))
    out = {
        "regime": {"sign": "positive" if pos else "negative",
                   "say": "Dealers calm moves down" if pos else "Dealers make moves bigger",
                   "why": ("Dealers hold positive gamma: they sell rallies and buy dips, which damps moves." if pos else
                           "Dealers hold negative gamma: they sell into drops and buy into rallies, which makes moves bigger.")},
        "streak": st,
        "flip": {"gap_bn": round(last[1] / 1e9, 2), "n": len(fl), "week": round(flips / len(fl), 3) if fl else None,
                 "say": "the flip line is zero gamma: below it dealers stop calming moves and start chasing them"},
    }
    # the next-day NQ range after a similar reading
    if nq:
        nd = [d for d, *_ in nq]

        def nxt(d):                                    # the first NQ session after GEX day d (weekends / holidays skipped)
            j = bisect.bisect_right(nd, d)
            if j >= len(nq) or j == 0:
                return None
            return (nq[j][1] - nq[j][2]) / nq[j - 1][3] if nq[j - 1][0] <= d else None
        px = nq[-1][3]
        sr = sorted(x for x in (nxt(all_rows[i][0]) for i in sim) if x is not None)
        ar = sorted(x for x in (nxt(r[0]) for r in all_rows[:-1]) if x is not None)
        ng = sorted(x for x in (nxt(r[0]) for r in all_rows[:-1] if r[1] < 0) if x is not None)
        if len(sr) >= 20:
            out["next_range"] = {"n": len(sr), "lo": round(_q(sr, 0.25) * px), "mid": round(_q(sr, 0.5) * px), "hi": round(_q(sr, 0.75) * px),
                                 "all_mid": round(_q(ar, 0.5) * px), "neg_mid": round(_q(ng, 0.5) * px) if len(ng) >= 20 else None,
                                 "px": round(px, 2), "since": nq[0][0],
                                 "say": "the middle half of next-day NQ ranges after a similar gamma reading, in today's points"}
    dx = [r[2] for r in all_rows]
    if len(dx) >= 20:
        a5, a20 = sum(dx[-5:]) / 5, sum(dx[-20:]) / 20
        out["dix"] = {"d5": round(a5, 4), "d20": round(a20, 4),
                      "say": ("dark pools are buying more than usual this week" if a5 > a20 + 0.005 else
                              "dark pools are buying less than usual this week" if a5 < a20 - 0.005 else
                              "dark-pool buying is about normal this week")}
    return out


def headline(last_bn: float, ex: dict) -> str:
    """one plain sentence: what today's gamma means."""
    s = ex["streak"]
    h = ("Gamma is positive (+%.1f bn), %d days in a row: dealers calm moves down" % (last_bn, s["days"]) if last_bn >= 0 else
         "Gamma is negative (%.1f bn), %d days in a row: dealers make moves bigger" % (last_bn, s["days"]))
    nr = ex.get("next_range")
    if nr:
        h += "; after readings like this NQ's next day usually ranged %s to %s points" % (format(nr["lo"], ","), format(nr["hi"], ","))
    return h + "."


def build(all_rows: list, days: int = 250, nq: list = None) -> dict:
    rows = all_rows[-days:]
    if not rows:
        raise ValueError("no GEX rows")
    gs = sorted(r[1] for r in rows)
    last = rows[-1]
    pct = sum(1 for g in gs if g <= last[1]) / len(gs)
    neg = sum(1 for r in rows if r[1] < 0)
    out = {
        "id": "gamma", "v": 1, "asof": last[0], "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "src": "data/GEX_1d.csv (SqueezeMetrics free GEX / DIX)", "unit": {"gex": "$bn per 1% move", "dix": "fraction"},
        "cols": ["date", "gex", "dix"],
        "rows": [[d, round(g / 1e9, 2), round(x, 4)] for d, g, x in rows],
        "last": {"date": last[0], "gex": round(last[1] / 1e9, 2), "dix": round(last[2], 4), "pct": round(pct, 3),
                 "sign": "positive" if last[1] >= 0 else "negative"},
        "neg_days": neg, "days": len(rows),
    }
    ex = extras(all_rows, nq or [])
    out.update(ex)
    out["headline"] = headline(round(last[1] / 1e9, 2), ex)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="GEX / DIX -> nq/hubs/gamma.json")
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--days", type=int, default=250)
    ap.add_argument("--nq", default=NQ_1D, help="NQ futures daily bars (for the next-day range)")
    a = ap.parse_args(argv)
    try:
        d = build(read_rows(a.src), a.days, read_nq_days(a.nq))
    except (OSError, ValueError) as e:
        print(f"gamma: not built ({e})")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"gamma: {d['days']} days to {d['asof']}, GEX {d['last']['gex']} bn ({d['last']['sign']}), DIX {d['last']['dix']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
