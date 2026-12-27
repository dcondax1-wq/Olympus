"""The 12 rules as code. Every rule sees closed bars only and returns trades: decided on a close, filled at the next open. Settings come from rules.json, written first.

A coin is a dict of numpy arrays t, o, h, l, c, v (bars that traded, oldest first). Trade = dict(coin, t0, p0, t1, p1, why); why: rule, open (still held on the last
day), stopped (the pair stopped trading while we held it: p1 is the last price, money() counts it as $0).
"""
from __future__ import annotations

import csv
import json
import os

import numpy as np

from .. import costs

HERE = os.path.dirname(os.path.abspath(__file__))
DAY, HOUR, WEEK = 86400, 3600, 7 * 86400
MONDAY = 4 * DAY                     # 1970-01-05 was a Monday


def rules():
    with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as f:
        return json.load(f)


def coin(name, rows, first_is_listing=True):
    a = np.array(sorted(rows), float).reshape(-1, 6)
    d = {k: a[:, i] for i, k in enumerate("tohlcv")}
    d["t"] = d["t"].astype(np.int64)
    return dict(d, name=name, listing=first_is_listing)


def read(path):
    with open(path, encoding="utf-8") as f:
        return [tuple(float(x) for x in r) for r in list(csv.reader(f))[1:]]


def week(t):
    return (int(t) - MONDAY) // WEEK


def weekday(t):                      # 0 = Monday
    return int((int(t) - MONDAY) % WEEK // DAY)


def big_enough(k, i, f):
    a = max(0, i - f["bars"] + 1)
    return float(np.median(k["c"][a:i + 1] * k["v"][a:i + 1])) >= f["min_usd_day"]


def trade(k, i0, i1, p1=None, why="rule"):
    return dict(coin=k["name"], t0=int(k["t"][i0]), p0=float(k["o"][i0]), t1=int(k["t"][i1]), p1=float(k["o"][i1] if p1 is None else p1), why=why)


def tail(k, i0, end):
    """Held to the last bar there is."""
    n = len(k["t"]) - 1
    r = trade(k, i0, n, k["c"][n], "open" if k["t"][n] >= end - 3 * DAY else "stopped")
    r["t1"] += DAY
    return r


def walk(k, enter, leave, end, filt):
    """enter(i) and leave(i, i0) look at bars up to and including i. leave may be None before the first close after the buy."""
    out, i0, n = [], None, len(k["t"])
    for i in range(n - 1):
        if i0 is None:
            if enter(i) and big_enough(k, i, filt):
                i0 = i + 1
        elif i >= i0 and leave(i, i0):
            out.append(trade(k, i0, i + 1))
            i0 = None
    if i0 is not None:
        out.append(tail(k, i0, end))
    return out


def held(k, i, i0, days):
    """The close of bar i is the last one inside a hold of `days`: the next open is the sale."""
    return k["t"][i] + DAY >= k["t"][i0] + days * DAY


def momentum(k, s, x):
    c, n = k["c"], s["look"]
    return walk(k, lambda i: i >= n and c[i] / c[i - n] - 1 >= s["enter"], lambda i, i0: c[i] / c[i - n] - 1 < s["exit"], x["end"], x["filter"])


def is_breakout(k, n):
    return lambda i: i >= n and k["c"][i] > k["h"][i - n:i].max()


def breakout(k, s, x):
    return walk(k, is_breakout(k, s["high"]), lambda i, i0: k["c"][i] < k["l"][i - s["low"]:i].min(), x["end"], x["filter"])


def crash_dip(k, s, x):
    c = k["c"]
    return walk(k, lambda i: i >= 1 and c[i] / c[i - 1] - 1 <= s["drop"], lambda i, i0: held(k, i, i0, s["hold"]), x["end"], x["filter"])


def rsi(c, n):
    """Wilder's RSI; nan until there are n changes."""
    out = np.full(len(c), np.nan)
    d = np.diff(c)
    if len(d) < n:
        return out
    up, dn = np.maximum(d, 0), np.maximum(-d, 0)
    a, b = up[:n].mean(), dn[:n].mean()
    for i in range(n, len(c)):
        if i > n:
            a, b = (a * (n - 1) + up[i - 1]) / n, (b * (n - 1) + dn[i - 1]) / n
        out[i] = 50.0 if a + b == 0 else 100 * a / (a + b)
    return out


def trend_dip(k, s, x):
    c, r = k["c"], rsi(k["c"], s["rsi"])
    return walk(k, lambda i: i >= s["trend"] - 1 and c[i] > c[i - s["trend"] + 1:i + 1].mean() and r[i] < s["below"],
                lambda i, i0: c[i] > c[i - s["out"] + 1:i + 1].mean() or held(k, i, i0, s["hold"]), x["end"], x["filter"])


def volume_burst(k, s, x):
    c, v, n = k["c"], k["v"], s["bars"]
    return walk(k, lambda i: i >= n and c[i] > c[i - 1] and v[i] >= s["times"] * v[i - n:i].mean(), lambda i, i0: held(k, i, i0, s["hold"]), x["end"], x["filter"])


def weekend(k, s, x):
    """The order is good for Saturday only: no trade that day, no buy."""
    t, out, n = k["t"], [], len(k["t"])
    for i in range(n - 1):
        if weekday(t[i]) == 4 and t[i + 1] == t[i] + DAY and big_enough(k, i, x["filter"]):
            j = i + 1
            while j < n and t[j] < t[i] + 3 * DAY:
                j += 1
            out.append(trade(k, i + 1, j) if j < n else tail(k, i + 1, x["end"]))
    return out


def bitcoin_lead(k, s, x):
    """k = hourly bars; x["btc_h"] = bitcoin's hourly bars. The order is good for the next hour only."""
    b, t, c = x["btc_h"], k["t"], k["c"]
    at = {int(u): i for i, u in enumerate(t)}
    usd = k["c"] * k["v"]
    out, free = [], 0
    for j in np.nonzero(b["c"][1:] / b["c"][:-1] - 1 >= s["btc"])[0] + 1:
        u, move = int(b["t"][j]), b["c"][j] / b["c"][j - 1] - 1
        i = at.get(u)
        if i is None or i < 1 or u < free or b["t"][j - 1] != u - HOUR or t[i - 1] != u - HOUR or u + HOUR not in at:
            continue
        if c[i] / c[i - 1] - 1 >= s["share"] * move:
            continue
        a = np.searchsorted(t, u - 20 * DAY)
        if usd[a:i + 1].sum() / max(1.0, (u - t[a]) / DAY) < x["filter"]["min_usd_day"]:       # hourly bars: the average day of the last 20
            continue
        i1 = int(np.searchsorted(t, u + HOUR + s["hold_h"] * HOUR))
        if i1 >= len(t):
            r = tail(k, i + 1, x["end"])
            r["t1"] += HOUR - DAY
        else:
            r = trade(k, i + 1, i1)
        out.append(r)
        free = r["t1"]
    return out


def bitcoin_weather(k, s, x):
    b, n = x["btc"], s["avg"]
    sun = {int(b["t"][i]): b["c"][i] > b["c"][i - n + 1:i + 1].mean() for i in range(n - 1, len(b["t"]))}
    return walk(k, lambda i: sun.get(int(k["t"][i]), False), lambda i, i0: not sun.get(int(k["t"][i]), True), x["end"], x["filter"])


def leaders(coins, s, x):
    """All coins together. Decided on Sunday's close, traded at Monday's open."""
    at = [{int(u): i for i, u in enumerate(k["t"])} for k in coins]
    first = min(int(k["t"][0]) for k in coins)
    hold, out = {}, []
    for m in range((first - MONDAY) // WEEK * WEEK + MONDAY + WEEK, x["end"], WEEK):
        rank = []
        for n, k in enumerate(coins):
            i = at[n].get(m - DAY)
            if i is not None and i >= s["look"] and big_enough(k, i, x["filter"]):
                rank.append((k["c"][i] / k["c"][i - s["look"]] - 1, n))
        top = [n for r, n in sorted(rank, reverse=True)[:s["top"]] if r > 0] if len(rank) >= s["min_coins"] else []
        for n in [n for n in hold if n not in top]:
            k = coins[n]
            j = int(np.searchsorted(k["t"], m))
            i0 = hold.pop(n)
            out.append(trade(k, i0, j) if j < len(k["t"]) else tail(k, i0, x["end"]))
        for n in top:
            if n not in hold and m in at[n]:
                hold[n] = at[n][m]
    return out + [tail(coins[n], i0, x["end"]) for n, i0 in hold.items()]


def new_listing(k, s, x):
    if not k["listing"] or len(k["t"]) < 2 or not big_enough(k, 0, x["filter"]):
        return []
    j = int(np.searchsorted(k["t"], k["t"][1] + s["hold"] * DAY))
    return [trade(k, 1, j) if j < len(k["t"]) else tail(k, 1, x["end"])]


def exit_stop_target(k, s, x):
    sig, out, i, n = is_breakout(k, s["high"]), [], 0, len(k["t"])
    while i < n - 1:
        if not (sig(i) and big_enough(k, i, x["filter"])):
            i += 1
            continue
        i0 = i + 1
        stop, goal, r = k["o"][i0] * (1 - s["stop"]), k["o"][i0] * (1 + s["target"]), None
        for j in range(i0, n):
            if j > i0 and k["t"][j] >= k["t"][i0] + s["hold"] * DAY:
                r = trade(k, i0, j)
            elif k["l"][j] <= stop:
                r = trade(k, i0, j, min(stop, k["o"][j]), "stop")
            elif k["h"][j] >= goal:
                r = trade(k, i0, j, max(goal, k["o"][j]) if j > i0 else goal, "target")
            if r:
                break
        if r is None:
            return out + [tail(k, i0, x["end"])]
        if r["why"] != "rule":
            r["t1"] += DAY            # some time inside that day: count the whole day
        out.append(r)
        i = j                         # the sale day's own close may signal again
    return out


def exit_trailing(k, s, x):
    c = k["c"]
    return walk(k, is_breakout(k, s["high"]), lambda i, i0: c[i] <= (1 - s["trail"]) * c[i0:i + 1].max(), x["end"], x["filter"])


ALL = dict(momentum=momentum, breakout=breakout, crash_dip=crash_dip, trend_dip=trend_dip, volume_burst=volume_burst, weekend=weekend, bitcoin_lead=bitcoin_lead,
           bitcoin_weather=bitcoin_weather, leaders=leaders, new_listing=new_listing, exit_stop_target=exit_stop_target, exit_trailing=exit_trailing)


def run(rule, daily, hourly, x):
    f, s = ALL[rule["key"]], rule["set"]
    if rule["key"] == "leaders":
        out = f(daily, s, x)
    else:
        out = [t for k in (hourly if rule["key"] == "bitcoin_lead" else daily) for t in f(k, s, x)]
    for r in out:                     # the pair closed here but the coin still trades elsewhere: the last price, not $0
        if r["why"] == "stopped" and r["coin"] in x.get("left", ()):
            r["why"] = "left"
    return sorted(out, key=lambda r: (r["t0"], r["coin"]))


def money(p0, p1, usd=100.0, times=1.0):
    """What the round trip leaves, in $, on the one shared cost model. times = cost stress."""
    return costs.listed_round_trip(usd, p0, p1, costs.LISTED_FEE * times, costs.LISTED_SLIP * times)["pnl"]


def pnl(r, times=1.0, stopped_zero=True):
    return money(r["p0"], 0 if r["why"] == "stopped" and stopped_zero else r["p1"], times=times * r.get("x", 1.0))      # x = this coin costs that many times more
