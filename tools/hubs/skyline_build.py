"""Data hub `skyline`: five years of NQ volume at price as a city (wave 12-26, lane d-profile) -> nq/hubs/skyline.json.

    python -X utf8 tools/hubs/skyline_build.py [--check]

Printed prices (price_core.py), 100-point blocks x calendar months. A 5-minute bar's volume is spread evenly over the blocks its high-low range
covers: an estimate of volume at price, not exchange tick data. Reads data/ only, no network, so there is nothing to go offline from.
Two honest tests, both with only what was known the evening before (the 250 sessions before that day):
  speed   does NQ move faster through thin prices? each New York 5-minute bar against the usual bar of that same clock time (20 sessions)
  pull    is the nearest busy block a magnet? touched in the New York session, against a price just as far on the other side of the open
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import price_core as pc

STEP = 100


def spread(lo, hi, vol, step):
    """bars -> (bar index, block number, volume): each bar's volume split evenly by how much of its range lies in a block."""
    a, z = np.floor(lo / step).astype(int), np.floor(hi / step).astype(int)
    n = z - a + 1
    i = np.repeat(np.arange(len(lo)), n)
    k = a[i] + (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
    rng = np.where(hi > lo, hi - lo, 1.0)[i]
    part = np.minimum(hi[i], (k + 1) * step) - np.maximum(lo[i], k * step)
    part = np.where(n[i] == 1, 1.0, np.clip(part, 0, None) / rng)
    return i, k, vol[i] * part


def tests(b: pd.DataFrame, d: pd.DataFrame) -> dict:
    """prices on the joined chart, so a contract roll is never a jump; blocks of 50 points; the profile of the 250 sessions before each day."""
    st = 50
    b = b[b["sess"].isin(d.index)]
    sid = d.index.get_indexer(b["sess"])
    i, k, v = spread(b["low"].values, b["high"].values, b["vol"].values, st)
    k0 = k.min()
    M = np.zeros((len(d), k.max() - k0 + 1))
    np.add.at(M, (sid[i], k - k0), v)
    ny = (b["x"].values >= 570) & (b["x"].values < 960)
    slot = (b["x"].values - 570) // 5
    R = np.full((len(d), 78), np.nan)
    O = np.full((len(d), 78), np.nan)
    R[sid[ny], slot[ny]] = (b["high"] - b["low"]).values[ny]
    O[sid[ny], slot[ny]] = b["open"].values[ny]
    ker = np.array([1, 2, 3, 2, 1]) / 9
    rows, pulls = [], []
    for t in range(250, len(d)):
        p = np.convolve(M[t - 250:t].sum(0), ker, "same")
        live = np.where(p > 0)[0]
        usual = np.nanmedian(R[t - 20:t], axis=0)
        o = O[t]
        kk = np.floor(o / st)
        ok = np.isfinite(o) & np.isfinite(R[t]) & (usual > 0)
        kk = np.where(ok, kk - k0, 0).astype(int)
        ok &= (kk > live[0] + 2) & (kk < live[-1] - 2)              # inside the year's range only: no trades above a record high is not a thin zone
        if ok.any():
            rel = np.searchsorted(np.sort(p[live]), p[kk[ok]]) / len(live)     # where this block ranks among the year's blocks: 0 thinnest, 1 busiest
            rows.append(np.c_[np.full(ok.sum(), t), rel, (R[t] / usual)[ok]])
        # pull: the closest local peak of the profile 0.15 to 0.75 of a usual day away from the 9:30 open
        px, adr = d["ro"].iat[t], d["adr"].iat[t]
        pk = [j for j in live[3:-3] if p[j] == p[j - 3:j + 4].max() and p[j] > p[live].mean()]
        c = [(j + k0 + .5) * st for j in pk]
        c = [x for x in c if .15 * adr <= abs(x - px) <= .75 * adr]
        if c:
            x = min(c, key=lambda q: abs(q - px))
            m = 2 * px - x
            hit = lambda q: d["rl"].iat[t] <= q <= d["rh"].iat[t]
            pulls.append((t, hit(x), hit(m)))
    A = np.vstack(rows)
    yr = d.index.year.values
    thin, thick = A[A[:, 1] <= 1 / 3], A[A[:, 1] >= 2 / 3]
    by = []
    for y in sorted(set(yr[250:])):
        a, z = thin[yr[thin[:, 0].astype(int)] == y, 2], thick[yr[thick[:, 0].astype(int)] == y, 2]
        if len(a) > 300 and len(z) > 300:
            by.append([int(y), round(float(np.median(a)), 2), round(float(np.median(z)), 2)])
    # by day, not by bar (bars of one day move together): resample whole days 400 times for the honest range
    rng = np.random.default_rng(1226)
    days = np.unique(A[:, 0])
    dm = np.array([[np.median(g[g[:, 0] == t, 2]) if (g[:, 0] == t).any() else np.nan for g in (thin, thick)] for t in days])
    bs = [np.nanmean(dm[s, 0]) / np.nanmean(dm[s, 1]) - 1 for s in rng.integers(0, len(days), (400, len(days)))]
    P = np.array(pulls, float)
    diff = P[:, 1] - P[:, 2]
    return {"speed": {"thin": round(float(np.median(thin[:, 2])), 3), "thick": round(float(np.median(thick[:, 2])), 3), "n": int(len(thin)),
                      "n2": int(len(thick)), "days": int(len(set(thin[:, 0]))),
                      "more": round(float(np.nanmean(dm[:, 0]) / np.nanmean(dm[:, 1]) - 1), 3), "lo": round(float(np.quantile(bs, .025)), 3), "hi": round(float(np.quantile(bs, .975)), 3), "by": by},
            "pull": {"hit": round(float(P[:, 1].mean()), 3), "base": round(float(P[:, 2].mean()), 3), "n": int(len(P)),
                     "pm": round(float(1.96 * diff.std() / np.sqrt(len(P))), 3)}}


def area70(full):
    """the block numbers [a, z] that hold 70% of the volume, grown from the tallest block outwards. full: a Series on every block number."""
    a = z = int(full.idxmax())
    s, tot = float(full[a]), float(full.sum())
    while s < .7 * tot:
        up, dn = full.get(z + 1, -1), full.get(a - 1, -1)
        if up >= dn:
            z += 1; s += max(up, 0)
        else:
            a -= 1; s += max(dn, 0)
    return a, z


def window(b, d, n, step, name):
    """the last n sessions, on the joined chart's prices (what the NQ1! chart shows today), finer blocks"""
    w = b[b["sess"] >= d.index[-n]]
    _, k, v = spread(w["low"].values, w["high"].values, w["vol"].values, step)
    t = pd.Series(v).groupby(k).sum()
    t = t.reindex(range(t.index.min(), t.index.max() + 1), fill_value=0.0)
    a, z = area70(t)
    return {"name": name, "step": step, "n": n, "since": str(d.index[-n].date()), "lo": int(t.index[0]) * step, "v": [round(float(x) / 1e6, 4) for x in t], "area": [a * step, (z + 1) * step], "busy": int(t.idxmax()) * step}


def build() -> dict:
    b = pc.load()
    d = pc.sessions(b)
    off = b["off"].values
    i, k, v = spread(b["low"].values - off, b["high"].values - off, b["vol"].values, STEP)
    mon = (b["sess"].dt.year * 12 + b["sess"].dt.month - 1).values
    m0, m1 = int(mon.min()), int(mon.max())
    ds = pd.DataFrame({"m": mon[i] - m0, "k": k, "v": v, "s": b["sess"].values[i]})
    C = ds.groupby(["m", "k"])["v"].sum()
    C = C[C >= 500]
    T = ds.groupby("k").agg(v=("v", "sum"), s=("s", "nunique"), last=("s", "max"))
    now = float(b["close"].iat[-1])
    kn = int(now // STEP)
    tot = float(T["v"].sum())
    full = T["v"].reindex(range(T.index.min(), T.index.max() + 1), fill_value=0.0)
    top = T["v"].sort_values(ascending=False)
    # districts: local peaks of the smoothed total, at least 600 points apart, tallest first
    sm = full.rolling(5, center=True, min_periods=1).mean()
    peaks = []
    for kk in sm.sort_values(ascending=False).index:
        if sm[kk] >= sm.loc[max(sm.index[0], kk - 6):kk + 6].max() and all(abs(kk - q) >= 6 for q in peaks):
            peaks.append(int(kk))
        if len(peaks) == 6:
            break
    # the thinnest 300-point stretch inside the middle of the map (not its edges)
    lo_e, hi_e = full.cumsum().searchsorted(tot * .03), full.cumsum().searchsorted(tot * .97)
    mid = full.iloc[lo_e:hi_e].rolling(3).sum().dropna()
    tk = int(mid.idxmin()) - 2
    # the 70% area: from the tallest block outwards
    a, z = area70(full)
    ser = b.groupby(mon - m0)
    path = [[int(m), round(float((g["close"] - g["off"]).iat[-1])), round(float((g["low"] - g["off"]).min())), round(float((g["high"] - g["off"]).max()))] for m, g in ser]
    t = tests(b, d)
    big, near = int(top.index[0]), float(T["v"].get(kn, 0))
    above = float(T["v"][T.index > kn].sum()) / tot
    rank = int((full > near).sum()) + 1
    S = t["speed"]
    spd = round(100 * S["more"])
    sure = "" if S["lo"] > 0 or S["hi"] < 0 else ", which could be luck"
    P = t["pull"]
    pullw = "The nearest busy price does pull a little." if P["hit"] - P["base"] > P["pm"] else "No proof that a busy price pulls NQ in."
    f = lambda x: f"{x:,.0f}"
    one = f"NQ's busiest price in five years is {f(big * STEP)} to {f((big + 1) * STEP)}; today's block at {f(kn * STEP)} is number {rank} of {len(full)}."
    head = (f"NQ's 5-minute candles were {abs(spd)}% {'taller' if spd >= 0 else 'shorter'} at thin prices than at busy ones ({f(S['n'])} candles on {f(S['days'])} days{sure}). {pullw} "
            f"It was reached on {P['hit'] * 100:.0f}% of {P['n']} days, a price just as far the other way on {P['base'] * 100:.0f}%.")
    return {"id": "skyline", "v": 1, "asof": str(d.index[-1].date()), "asof_t": int(b["time"].iat[-1]) + 300, "since": str(d.index[0].date()), "sessions": int(len(d)),
            "src": "NQ futures 5-minute bars (TradingView export, then the desk's NinjaTrader chart from Oct 16, 2026)", "step": STEP, "m0": m0, "months": m1 - m0 + 1, "now": now, "one": one, "headline": head,
            "cells": [[int(m), int(kk), round(x / 1000, 1)] for (m, kk), x in C.items()],
            "total": [[int(kk), round(r.v / 1e6, 3), int(r.s), str(pd.Timestamp(r["last"]).date())] for kk, r in T.iterrows()],
            "path": path, "peaks": peaks, "thin": [tk * STEP, (tk + 3) * STEP, round(float(mid.min()) / 3 / (tot / len(full)), 2)], "area": [a * STEP, (z + 1) * STEP],
            "above": round(above, 4), "rank": rank, "win": [window(b, d, 252, 50, "1 year"), window(b, d, 63, 25, "3 months"), window(b, d, 10, 10, "2 weeks")], "blocks": int(len(full)), "tests": t}


if __name__ == "__main__":
    doc = build()
    s = pc.write("skyline", doc, "--check" in sys.argv)
    print("skyline", len(s), "bytes", doc["asof"], "|", doc["one"], "|", doc["headline"], "|", doc["tests"], doc["peaks"], doc["thin"], doc["area"], doc["above"])
