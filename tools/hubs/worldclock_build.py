"""Data hub "World clock" (wave 12-26, lane d-world): 24 hours of world sessions and how far NQ travels in each, nq/hubs/worldclock.json.

  pace     for each 5 minutes from 6 PM to 5 PM New York time: how big NQ's usual 5 minutes are next to the same day's median 5 minutes,
           once for New York winter time and once for summer time (Tokyo, Hong Kong and Mumbai do not change their clocks, so in New York they
           open an hour earlier in winter). `now` = the size of the last 20 sessions in points turns it into points.
  cities   eight stock markets: opening hours on their own clock (IANA time zones, never fixed offsets), how much faster NQ runs in the first
           15 minutes after the open than in the 15 before, and the fair comparison: the SAME New York clock minutes on the days when that
           market did not open then (another clock-change season). That is the only clean test of "is it them, or just the hour?".
  years, shut, half, lunch: the exchange's own holidays, early closes and lunch break (tools/hubs/market_days.json, sources in it).
  watch    the day cut in four without overlap (Asia until London opens, Europe until 9:30, New York until 4 PM, the last hour): share of the
           travel (sum of 5-minute ranges), share of the hours, and how often each one made the biggest one-way move of the day.
  relay    does the way NQ went in one part carry on in the next? With n, a 95% range and the plain base rate.

    python -X utf8 tools/hubs/worldclock_build.py              # writes the file
    python -X utf8 tools/hubs/worldclock_build.py --offline    # the same: this hub never uses the network

NQ futures bars only (data/NQ_5m.csv). Derived numbers only. When the bars cannot be read or are too few the last good file stays.
Tests: python -X utf8 tests/test_w26_d-world.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "worldclock.json")
N5 = 276                      # 5-minute bars from 18:00 to 17:00 ET
RECENT = 60
LATE = 20
ET = "America/New_York"
# id, name, zone, lon, lat, open, close (minutes of the local day; Tokyo closes 15:30 since 2024-11-05, 15:00 before)
CITIES = [
    ("syd", "Sydney", "Australia/Sydney", 151.21, -33.87, 600, 960),
    ("tyo", "Tokyo", "Asia/Tokyo", 139.77, 35.68, 540, 930),
    ("sha", "Shanghai", "Asia/Shanghai", 121.47, 31.23, 570, 900),
    ("hkg", "Hong Kong", "Asia/Hong_Kong", 114.16, 22.28, 570, 960),
    ("bom", "Mumbai", "Asia/Kolkata", 72.83, 18.93, 555, 930),
    ("fra", "Frankfurt", "Europe/Berlin", 8.68, 50.11, 540, 1050),
    ("lon", "London", "Europe/London", -0.10, 51.51, 480, 990),
    ("nyc", "New York", ET, -74.01, 40.71, 570, 960),
]


def load(path: str | None = None):
    """5-minute NQ bars as day x slot tables of the CME session (6 PM ET belongs to the next day). -> (days, {open, high, low, close})"""
    df = pd.read_csv(path or os.path.join(DATA, "NQ_5m.csv")).drop_duplicates("time").sort_values("time")
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET).dt.tz_localize(None)
    slot = ((et.dt.hour * 60 + et.dt.minute + 360) % 1440) // 5
    day = (et + pd.Timedelta(hours=6)).dt.normalize()
    ok = (slot < N5) & (day.dt.dayofweek < 5)
    df, slot, day = df[ok], slot[ok].to_numpy(), day[ok]
    days = pd.DatetimeIndex(np.unique(day.values))
    r = np.searchsorted(days.values, day.values)
    g = {}
    for k in ("open", "high", "low", "close"):
        a = np.full((len(days), N5), np.nan)
        a[r, slot] = df[k].to_numpy(float)
        g[k] = a
    return days, g


def offset(d, zone: str) -> int:
    """minutes from UTC in `zone` at noon New York time of day d"""
    t = dt.datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo(ET))
    return int(t.astimezone(ZoneInfo(zone)).utcoffset().total_seconds() // 60)


def open_slot(d, zone: str, local_min: int) -> int:
    """the 5-minute slot of the session (0 = 6 PM ET) in which a market opening at local_min opens on session day d"""
    return ((local_min - offset(d, zone) + offset(d, ET) + 360) % 1440) // 5


def calendar(path: str | None = None) -> dict:
    """lunch breaks, holidays and early closes by market id, in minutes of the local day (tools/hubs/market_days.json: each exchange's own calendar)"""
    with open(path or os.path.join(ROOT, "tools", "hubs", "market_days.json"), encoding="utf-8") as f:
        raw = json.load(f)
    mins = lambda t: int(t[:2]) * 60 + int(t[3:])
    out = {}
    for k, c in raw["cities"].items():
        out[k] = {"years": c["years"], "shut": c["shut"], "half": {d: mins(t) for d, t in c.get("half", {}).items()}}
        if "lunch" in c:
            out[k]["lunch"] = [mins(t) for t in c["lunch"]]
    return {"read": raw["read"], "cities": out}


def ci(v: np.ndarray, fn=np.median, reps: int = 2000, seed: int = 26) -> list:
    g = np.random.default_rng(seed).integers(0, len(v), (reps, len(v)))
    return [float(x) for x in np.percentile(fn(v[g], axis=1), [2.5, 97.5])]


def jump(rel: np.ndarray, rows: np.ndarray, s: int) -> np.ndarray:
    """per day: NQ's 5-minute size in the 15 minutes after slot s over the 15 minutes before it"""
    return np.log(np.nanmean(rel[rows, s:s + 3], axis=1) / np.nanmean(rel[rows, s - 3:s], axis=1))


def cities(days, rel) -> list:
    out = []
    for i, name, zone, lon, lat, a, b in CITIES:
        row = {"id": i, "name": name, "zone": zone, "lon": lon, "lat": lat, "open": a, "close": b}
        s = np.array([open_slot(d, zone, a) for d in days])
        main = int(np.bincount(s).argmax())
        if main >= 3:
            on = np.where(s == main)[0]
            j = jump(rel, on, main)
            j = j[np.isfinite(j)]
            row.update(slot=main, n=int(len(j)), jump=round(float(np.exp(np.median(j))), 2), ci=[round(float(np.exp(x)), 2) for x in ci(j)])
            off = np.where(s != main)[0]                          # the same New York minutes in the season this market opens at another hour
            k = jump(rel, off, main) if len(off) >= 60 else np.array([])
            k = k[np.isfinite(k)]
            if len(k) >= 60:
                row.update(n_off=int(len(k)), off=round(float(np.exp(np.median(k))), 2), off_ci=[round(float(np.exp(x)), 2) for x in ci(k)])
        out.append(row)
    return out


def blocks(days) -> np.ndarray:
    """per day the slot where Europe starts (London's open)"""
    return np.array([open_slot(d, "Europe/London", 480) for d in days])


def watch(days, g, rng) -> tuple:
    eu, ny, end = blocks(days), 186, 264                       # 9:30 and 16:00 ET
    o, c = g["open"], g["close"]
    trav, move = np.zeros((len(days), 4)), np.zeros((len(days), 4))
    for i in range(len(days)):
        for k, (a, b) in enumerate(((0, eu[i]), (eu[i], ny), (ny, end), (end, N5))):
            trav[i, k] = np.nansum(rng[i, a:b])
            move[i, k] = 100 * (c[i, b - 1] / o[i, a] - 1)
    share = 100 * trav.sum(0) / trav.sum()
    hours = np.array([eu.mean(), ny - eu.mean(), end - ny, N5 - end]) / N5 * 100
    ok = np.isfinite(move).all(1)
    big = np.bincount(np.abs(move[ok]).argmax(1), minlength=4) * 100 / ok.sum()
    names = ["Asia", "Europe", "New York", "Last hour"]
    rows = [{"name": names[k], "travel": round(float(share[k]), 1), "time": round(float(hours[k]), 1), "biggest": round(float(big[k]), 1)} for k in range(4)]
    relay = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        x, y = move[ok, a], move[ok, b]
        q = (x != 0) & (y != 0)
        same = (np.sign(x[q]) == np.sign(y[q])).astype(float)
        up = (x[q] > 0).mean(), (y[q] > 0).mean()
        lim = np.quantile(np.abs(x[q]), 0.75)
        w = same[np.abs(x[q]) >= lim]
        relay.append({"a": names[a], "b": names[b], "n": int(q.sum()), "same": round(100 * same.mean(), 1), "ci": [round(100 * v, 1) for v in ci(same, np.mean)],
                      "base": round(100 * (up[0] * up[1] + (1 - up[0]) * (1 - up[1])), 1), "big_n": int(len(w)), "big_same": round(100 * w.mean(), 1),
                      "big_ci": [round(100 * v, 1) for v in ci(w, np.mean)]})
    return rows, relay, int(ok.sum())


def build(path: str | None = None) -> dict:
    days, g = load(path)
    full = np.isfinite(g["close"]).sum(1) >= 0.95 * N5
    days, g = days[full], {k: v[full] for k, v in g.items()}
    if len(days) < 250:
        raise ValueError("only %d full sessions" % len(days))
    rng = 100 * (g["high"] - g["low"]) / g["close"]
    lvl = np.nanmedian(rng, axis=1)
    rel = rng / lvl[:, None]
    dst = np.array([offset(d, ET) == -240 for d in days])
    # what the page calls "usual" in points: that very 5 minutes over the newest sessions. The five-year shape times a recent day overstated 9:30 by a fifth.
    near = np.nanmedian((g["high"] - g["low"])[-RECENT:], axis=0)
    price = float(g["close"][-1][np.isfinite(g["close"][-1])][-1])
    pts = float(np.median(lvl[-LATE:]) * price / 100)
    rows, relay, n = watch(days, g, rng)
    cal = calendar()
    pace = {k: [round(float(x), 2) for x in np.nanmedian(rel[q], axis=0)] for k, q in (("winter", ~dst), ("summer", dst))}
    return {
        "id": "worldclock", "asof_et": str(days[-1].date()), "from": str(days[0].date()), "to": str(days[-1].date()), "n": int(len(days)),
        "source": "NQ futures, 5-minute bars (own files); market hours as each exchange publishes them, in its own time zone",
        "unit_pts": round(pts, 2), "late_n": LATE, "pts": [round(float(x), 2) for x in near], "pts_n": RECENT, "pace": pace, "pace_n": {"winter": int((~dst).sum()), "summer": int(dst.sum())},
        "cities": [{**c, **cal["cities"].get(c["id"], {"years": [], "shut": [], "half": {}})} for c in cities(days, rel)], "cal_read": cal["read"], "watch": rows, "watch_n": n, "relay": relay,
        "headline": "New York's six and a half hours hold %.0f%% of everything NQ travels in a day." % rows[2]["travel"],
        "notes": ["Sessions with under 95% of their bars (holidays, half days, gaps) are left out.", "The five years of history keep the days when a foreign market had a holiday."],
    }


def save(d: dict, out: str) -> None:
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="World clock hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="accepted for the nightly run; this hub never uses the network")
    a = ap.parse_args(argv)
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("worldclock: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    save(d, a.out)
    print("worldclock:", d["n"], "sessions to", d["to"], os.path.getsize(a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
