"""s-exit A2: the same rules written a second time in another style (stop and goal LINES first, then the first touch). 5m bars only.
    python -X utf8 research/wave26/s-exit/second_look.py"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exits as X  # noqa: E402  (only for the entries and for the comparison)

T = 0.25


def frame():
    d = pd.read_csv(os.path.join(X.ROOT, "data", "NQ_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["m"] = et.dt.hour * 60 + et.dt.minute
    d["day"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    h = d.groupby(d.time // 3600).agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
    pc = h.c.shift(1).fillna(h.c)
    tr = pd.concat([h.h - h.l, (h.h - pc).abs(), (h.l - pc).abs()], axis=1).max(axis=1)
    d["a1h"] = (d.time // 3600).map(tr.ewm(alpha=1 / 14, adjust=False).mean().shift(1))
    return d


def levels(d):
    """per trading day: Asia, London, regular-hours high / low"""
    def g(m):
        return d[m].groupby("day").agg(h=("high", "max"), l=("low", "min"))
    a, lo, r = g((d.m >= 1080) | (d.m < 120)), g(d.m.between(120, 299)), g(d.m.between(570, 959))
    days = list(dict.fromkeys(d.day))
    pr = r.reindex(days).ffill().shift(1)
    return a, lo, pr


def trade(d, L, t, rule, at):
    k = at[t["entry_t"]]
    x = d.iloc[max(0, k - 30):k + 200]
    s = t["dir"]
    x = x.assign(H=x.high if s > 0 else -x.low, Lo=x.low if s > 0 else -x.high, O=x.open * s, C=x.close * s)
    p = x[(x.index >= k) & (x.day == d.day[k]) & (x.m < 955)]
    E, S = t["entry"] * s, t["stop"] * s
    R, n = E - S, len(p)
    o, h, l, c, m = p.O.to_numpy(), p.H.to_numpy(), p.Lo.to_numpy(), p.C.to_numpy(), p.m.to_numpy()
    best = np.maximum(np.maximum.accumulate(h), E)
    prev = np.r_[E, best[:-1]]                                   # best price known BEFORE each bar
    stop = np.full(n, S)
    if t["mem"] == "EMA":
        stop = np.where(prev >= E + R, E + 1.25, stop)
    if rule == "T2":
        low = x.Lo.rolling(12, min_periods=1).min().loc[p.index].to_numpy() - T
        run = np.where(best >= E + R, low, -np.inf)
        stop = np.maximum(stop, np.maximum.accumulate(np.r_[-np.inf, run[:-1]]))
    if rule == "V2":
        stop = np.maximum(stop, np.r_[-np.inf, np.maximum.accumulate(best - 3 * d.a1h[k])[:-1]])
    goal = np.full(n, t["target"] * s if t["target"] is not None else np.inf)
    g0 = goal[0]
    if rule == "D1" and (g0 - E) / R > 1:
        frac = (955 - m) / (955 - m[0])                          # at the open of each bar = the close of the one before
        goal = np.minimum(goal, E + R + (g0 - E - R) * frac)
    leave = np.full(n, False)                                    # out at this bar's open
    if t["mem"] != "EMA" and n > 3 and best[2] < E + .5 * R and c[2] < E - .3 * R:
        leave[3:] = True
    if rule == "N1" and m[0] < 565:
        leave |= m >= 565
    if rule == "O1":
        A, Lon, Pr = L
        day = d.day[k]
        q = []
        for tab, ok in ((A, 120 <= m[0] < 1080), (Lon, 300 <= m[0] < 1080), (Pr, True)):
            if ok and day in tab.index and np.isfinite(tab.h[day]):
                q.append(tab.h[day] if s > 0 else -tab.l[day])
        b = d.iloc[max(0, k - 300):k]
        b = b[b.day == day]
        if len(b):
            q.append(b.high.max() if s > 0 else -b.low.min())
        for lv in {v for v in q if v > E}:
            j = np.flatnonzero(h > lv)
            if len(j):
                w = [i for i in range(j[0], min(j[0] + 3, n)) if c[i] < lv]
                if w and w[0] + 1 < n:
                    leave[w[0] + 1:] = True
    q_all = max(1, math.floor(250 / (t["risk_pts"] * 2)))
    part = q_all // 2 if rule == "P2" else 0
    hit_s, hit_g = l <= stop, h >= goal
    i = next((i for i in range(n) if leave[i] or hit_s[i] or hit_g[i]), n)
    # the last bar of the day still honours stop and goal; otherwise out at its close
    if i == n:
        i, px = n - 1, c[-1] - T
        stopped = False
    elif leave[i]:
        px, stopped = o[i] - T, True
    elif hit_s[i]:
        px, stopped = (min(o[i], stop[i]) if i else stop[i]) - T, True
    else:
        gap = i > 0 and o[i] > goal[i]
        px, stopped = (o[i] - (T if goal[i] < g0 else 0) if gap else goal[i]), False
    usd = 0.0
    if part:
        w = np.flatnonzero(h[:i + (0 if stopped else 1)] >= E + R)
        if len(w):
            usd += part * ((max(o[w[0]], E + R) if w[0] else E + R) - E)
            q_run = q_all - part
        else:
            q_run = q_all
    else:
        q_run = q_all
    return (usd + q_run * (px - E)) * 2 - 1.90 * q_all


def main():
    d = frame()
    L = levels(d)
    at = dict(zip(d.time, d.index))
    ent = X.N.load_entries("NQ_1.0")
    M = X._w()
    out = {}
    for rule in ("TODAY", "P2", "T2", "V2", "D1", "O1", "N1"):
        a = X.run_set(M, ent, rule, one=())
        b = [trade(d, L, t, rule, at) for t in ent]
        df = np.array([x["usd250"] for x in a]) - np.array(b)
        bad = np.flatnonzero(abs(df) > .01)
        out[rule] = {"trades": len(b), "differ": int(len(bad)), "sum_exits": round(sum(x["usd250"] for x in a), 2), "sum_second": round(sum(b), 2)}
        print(rule, out[rule], [(ent[i]["day"], ent[i]["mem"], round(a[i]["usd250"], 1), round(b[i], 1), a[i]["kind"]) for i in bad[:6]], flush=True)
    return out


if __name__ == "__main__":
    main()
