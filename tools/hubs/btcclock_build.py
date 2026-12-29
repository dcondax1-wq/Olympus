"""Data hub "Bitcoin by the clock" (night-1228, lane newhubs): what bitcoin does by hour, by weekday and after a big move, with luck marked.

    python -X utf8 tools/hubs/btcclock_build.py [--out FILE] [--offline]

Source: Coinbase Exchange public hourly candles, BTC-USD, since 2018 (free, no key). Every hour is read on the New York clock. Only counts and
averages are written; no candle leaves this script. A failed download keeps the last good file.

The looks were written down before any number was read:
  hours     24 looks: is the average move of that hour different from zero?
  weekdays  7 looks: is that day's average (midnight to midnight New York) different from the other days?
  after     4 looks: the next 24 hours after a day of +5% or more / -5% or less, the next hour after an hour of +2% or more / -2% or less.
"Luck" = the chance that the BEST of all looks in its family is at least this far out when nothing is there: for hours whole days get a random
sign, for weekdays the labels are shuffled, for big moves the same number of random days or hours is drawn (then times 4). Real = luck under
0.05 AND the same direction in both halves of the history. How MUCH it moves is a separate question and is reported apart.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cross_core as cc  # noqa: E402

START, SPLIT = "2018-01-01", "2022-07-01"
OUT = os.path.join(cc.OUT, "btcclock.json")
URL = "https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start=%s&end=%s"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
REPS = 4000
FEE = 0.8                                    # % a side for a market order at a small size (Kraken Pro first tier, July 2026: research/wave26/s-btc/REPORT.md)


def candles(t0: int, t1: int) -> pd.DataFrame:
    step = 300 * 3600

    def one(a):
        f = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        x = json.loads(cc.get(URL % (f(a), f(min(t1, a + step) - 3600)), 6))
        time.sleep(0.3)
        return x
    with ThreadPoolExecutor(3) as ex:
        rows = [r for part in ex.map(one, range(t0, t1, step)) for r in part]
    b = pd.DataFrame([(int(r[0]), float(r[4])) for r in rows], columns=["t", "c"]).drop_duplicates("t").sort_values("t", ignore_index=True)
    return b[b["t"] < t1]


def hourly(b: pd.DataFrame) -> pd.DataFrame:
    """one row an hour: r = its move in % (close to close, only true neighbours), day / hour / weekday on the New York clock"""
    r = (b["c"] / b["c"].shift(1) - 1) * 100
    r[b["t"].diff() != 3600] = np.nan
    et = pd.to_datetime(b["t"], unit="s", utc=True).dt.tz_convert("America/New_York")
    x = pd.DataFrame({"t": b["t"], "c": b["c"], "r": r, "day": et.dt.strftime("%Y-%m-%d"), "h": et.dt.hour, "w": et.dt.weekday}).dropna(ignore_index=True)
    return x


def tstat(m: np.ndarray) -> np.ndarray:
    """t of each column's average, gaps left out"""
    n = np.isfinite(m).sum(0)
    return np.nanmean(m, 0) / (np.nanstd(m, 0, ddof=1) / np.sqrt(n))


def luck_hours(x: pd.DataFrame, rng) -> tuple:
    m = x.pivot_table(index="day", columns="h", values="r").reindex(columns=range(24)).values
    t, z, n = tstat(m), np.nan_to_num(m), np.isfinite(m).sum(0)
    sq, best = (z ** 2).sum(0), np.empty(REPS)
    for i in range(REPS):                                    # a whole day keeps its shape and only its sign is thrown
        s = (rng.integers(0, 2, len(m)) * 2 - 1) @ z / n
        best[i] = np.abs(s / np.sqrt((sq / n - s * s) / (n - 1))).max()
    return t, np.array([(np.sum(best >= abs(v)) + 1) / (REPS + 1) for v in t])


def luck_days(day: pd.DataFrame, rng) -> tuple:
    r, w = day["r"].values, day["w"].values
    f = lambda lab: np.array([abs(r[lab == k].mean() - r[lab != k].mean()) / (r[lab == k].std(ddof=1) / np.sqrt((lab == k).sum())) for k in range(7)])
    real, best = f(w), np.array([f(rng.permutation(w)).max() for _ in range(REPS)])
    return real, np.array([(np.sum(best >= v) + 1) / (REPS + 1) for v in real])


def after(sig: np.ndarray, nxt: np.ndarray, late: np.ndarray, rng, looks: int = 4) -> dict:
    ok = np.isfinite(nxt)
    pick, al = nxt[ok & sig], nxt[ok]
    n = len(pick)
    if n < 20:
        return {"n": int(n), "up": None, "avg": None, "luck": None}
    d = abs(pick.mean() - al.mean())
    h = [nxt[ok & sig & p].mean() - nxt[ok & p].mean() for p in (~late, late)]           # against every other day of the same half
    draw = np.array([abs(rng.choice(al, n, replace=False).mean() - al.mean()) for _ in range(REPS)])
    return {"n": int(n), "up": round(float((pick > 0).mean()) * 100), "avg": round(float(pick.mean()), 2), "bup": round(float((al > 0).mean()) * 100),
            "bavg": round(float(al.mean()), 2), "luck": round(min(1.0, looks * float((np.sum(draw >= d) + 1) / (REPS + 1))), 3), "same": bool(np.sign(h[0]) == np.sign(h[1])), "halves": [round(float(v), 2) for v in h]}


def same_half(v: pd.Series, late: pd.Series) -> bool:
    return bool(np.sign(v[~late].mean()) == np.sign(v[late].mean()))


def study(b: pd.DataFrame) -> dict:
    rng = np.random.default_rng(1228)
    x = hourly(b)
    full = x.groupby("day")["r"].size()
    x = x[x["day"].isin(full[full >= 22].index)].reset_index(drop=True)          # a day with holes is no day (23 or 25 hours when the clock changes)
    late = x["day"] >= SPLIT
    _, ph = luck_hours(x, rng)
    hours = []
    for h in range(24):
        k = x["h"] == h
        v = x.loc[k, "r"]
        same = same_half(v, late[k])
        hours.append({"h": h, "n": int(len(v)), "up": round(float((v > 0).mean()) * 100, 1), "avg": round(float(v.mean()), 3), "size": round(float(v.abs().mean()), 3),
                      "luck": round(float(ph[h]), 3), "same": same, "real": bool(ph[h] < 0.05 and same)})
    g = x.groupby("day")
    day = pd.DataFrame({"r": (g["r"].apply(lambda s: np.prod(1 + s / 100)) - 1) * 100, "w": g["w"].first()}).reset_index()
    dl = day["day"] >= SPLIT
    _, pw = luck_days(day, rng)
    week = []
    for w in range(7):
        k = day["w"] == w
        v = day.loc[k, "r"]
        same = np.sign(v[~dl].mean() - day.loc[~dl & ~k, "r"].mean()) == np.sign(v[dl].mean() - day.loc[dl & ~k, "r"].mean())
        week.append({"d": DAYS[w], "n": int(len(v)), "up": round(float((v > 0).mean()) * 100, 1), "avg": round(float(v.mean()), 2), "size": round(float(v.abs().mean()), 2),
                     "luck": round(float(pw[w]), 3), "real": bool(pw[w] < 0.05 and same)})
    nd = np.where(pd.to_datetime(day["day"]).diff().shift(-1).dt.days == 1, day["r"].shift(-1), np.nan)
    nh = np.where(x["t"].diff().shift(-1) == 3600, x["r"].shift(-1), np.nan)
    big = [dict(k="A day of +5% or more", then="next day", **after((day["r"] >= 5).values, nd, dl.values, rng)), dict(k="A day of −5% or worse", then="next day", **after((day["r"] <= -5).values, nd, dl.values, rng)),
           dict(k="An hour of +2% or more", then="next hour", **after((x["r"] >= 2).values, nh, late.values, rng)), dict(k="An hour of −2% or worse", then="next hour", **after((x["r"] <= -2).values, nh, late.values, rng))]
    for q in big:
        q["real"] = bool(q["luck"] is not None and q["luck"] < 0.05 and q["same"])
    cell = x.assign(a=x["r"].abs()).pivot_table(index="w", columns="h", values="a", aggfunc="mean")
    sz = x.assign(a=x["r"].abs(), y=x["day"].str[:4]).pivot_table(index="y", columns="h", values="a", aggfunc="mean")
    hi, lo = max(hours, key=lambda q: q["size"]), min(hours, key=lambda q: q["size"])
    return {"from": x["day"].iloc[0], "to": x["day"].iloc[-1], "n_hours": int(len(x)), "n_days": int(len(day)), "hours": hours, "week": week, "after": big,
            "cells": [[round(float(v), 3) for v in row] for row in cell.values],
            "busy": {"h": hi["h"], "quiet": lo["h"], "x": round(hi["size"] / lo["size"], 1), "years": int((sz[hi["h"]] > sz[lo["h"]]).sum()), "of": int(len(sz))},
            "weekend": round(float(day.loc[day["w"] >= 5, "r"].abs().mean() / day.loc[day["w"] < 5, "r"].abs().mean()), 2)}


def clock(h: int) -> str:
    return "%d %s" % (h % 12 or 12, "AM" if h < 12 else "PM")


def words(s: dict) -> str:
    R = sorted((q for q in s["hours"] if q["real"]), key=lambda q: q["luck"])
    if not R:
        return "No hour of the day beats luck. Bitcoin only moves more at some hours, never in a direction you can lean on."
    q = R[0]
    a = "Only 1 hour of 24 beats luck" if len(R) == 1 else "%d hours of 24 beat luck, the best" % len(R)
    pay = abs(q["avg"]) > 2 * FEE
    return "%s: the one that starts at %s in New York, %s %.2f%% on average. Buying and selling costs about %.1f%%, so %s." % (
        a, clock(q["h"]), "up" if q["avg"] > 0 else "down", abs(q["avg"]), 2 * FEE, "it could pay" if pay else "it is not money")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    if a.offline:
        print("btcclock: offline, last good file kept")
        return 0
    t0 = int(dt.datetime.fromisoformat(START + "T00:00+00:00").timestamp())
    t1 = int(time.time()) // 3600 * 3600
    try:
        b = candles(t0, t1)
    except Exception as e:  # noqa: BLE001
        print("btcclock: Coinbase did not answer (%s), last good file kept" % e.__class__.__name__)
        return 0 if os.path.isfile(a.out) else 1
    if len(b) < 0.97 * (t1 - t0) / 3600:
        print("btcclock: only %d of %d hours came, last good file kept" % (len(b), (t1 - t0) // 3600))
        return 0 if os.path.isfile(a.out) else 1
    s = study(b)
    cc.write(a.out, {"id": "btcclock", "asof": s["to"], "one": words(s), "source": "Coinbase Exchange, public hourly candles, BTC-USD", "fee": FEE, "split": SPLIT, **s})
    return 0


if __name__ == "__main__":
    sys.exit(main())
