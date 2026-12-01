"""Draw-on-liquidity map + target rules (DESIGN.md next to this file). PAPER RESEARCH ONLY.

Look-ahead free: at entry time T the map sees only the 5m bars of data/NQ_5m.csv whose close (open + 300 s) <= T.
    pools(T, e, dr)        -> [(dist_pts, level, tier, kind)] beyond e in direction dr, unswept, sorted by distance
    choose(P, risk, tl_r, rule, min_r) -> (t1_R, t2_R or None, info)   (R units from e; t2 only for rule E)
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TICK = 0.25
DAY = 86400
LOOK = 5 * DAY
CAP_R = 8.0
_D = {}


class RMQ:
    """Sparse table range max over [a, b)."""

    def __init__(self, x):
        x = np.asarray(x, float)
        self.t = [x]
        k = 1
        while 2 * k <= len(x):
            p = self.t[-1]
            self.t.append(np.maximum(p[:-k], p[k:]))
            k *= 2

    def q(self, a, b):
        if b <= a:
            return -np.inf
        a, b = int(a), int(b)
        j = (b - a).bit_length() - 1
        return float(max(self.t[j][a], self.t[j][b - (1 << j)]))


def _wall(d, minutes):
    """ET wall clock: naive date d + minutes, localized to New York (DST-correct)."""
    return (pd.Timestamp(d).tz_localize(None).normalize() + pd.Timedelta(minutes=minutes)).tz_localize("America/New_York")


def _sessions(et, t, h, l, mask, end_clock_min, key_shift_days=0):
    """Instances of a clock session: arrays (end_epoch, hi, lo, last_idx) sorted by end."""
    idx = np.flatnonzero(mask)
    if not len(idx):
        return np.zeros(0), np.zeros(0), np.zeros(0), np.zeros(0, int)
    dates = et[idx].tz_localize(None).normalize()
    df = pd.DataFrame({"i": idx, "d": dates})
    g = df.groupby("d")["i"]
    ends, his, los, last = [], [], [], []
    for d, ii in g:
        ii = ii.values
        end = _wall(d, key_shift_days * 1440 + end_clock_min)
        ends.append(end.timestamp()); his.append(h[ii].max()); los.append(l[ii].min()); last.append(ii[-1])
    o = np.argsort(ends)
    return np.array(ends)[o], np.array(his)[o], np.array(los)[o], np.array(last, int)[o]


def load():
    if _D:
        return _D
    df = pd.read_csv(os.path.join(REPO, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    t = df["time"].to_numpy(np.int64)
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    et = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
    mod = (et.hour * 60 + et.minute).to_numpy()
    _D.update(t=t, o=o, h=h, l=l, c=c, et=et, mod=mod, tc=t + 300)
    _D["RH"], _D["RL"] = RMQ(h), RMQ(-l)
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    _D["trc"] = np.r_[0.0, np.cumsum(tr)]
    # CME trading day (18:00 -> 17:00 ET) and week
    tday = (et + pd.Timedelta(hours=6)).normalize()
    tdn = tday.tz_localize(None)
    _D["S"] = {}
    for kind, key in (("D", tdn), ("W", tdn.to_period("W-SUN").start_time)):
        frame = pd.DataFrame({"k": key, "i": np.arange(len(t))})
        ends, his, los, last = [], [], [], []
        for k, ii in frame.groupby("k")["i"]:
            ii = ii.values
            if kind == "D":
                end = _wall(k, 17 * 60)
            else:  # week of Monday k: closes Friday 17:00
                end = _wall(k, 4 * 1440 + 17 * 60)
            ends.append(end.timestamp()); his.append(h[ii].max()); los.append(l[ii].min()); last.append(ii[-1])
        _D["S"][kind] = (np.array(ends), np.array(his), np.array(los), np.array(last, int))
    _D["S"]["Asia"] = _sessions(et, t, h, l, mod >= 20 * 60, 24 * 60)
    _D["S"]["London"] = _sessions(et, t, h, l, (mod >= 120) & (mod < 300), 300)
    _D["S"]["NY"] = _sessions(et, t, h, l, (mod >= 570) & (mod < 960), 960)
    _D["S"]["OR"] = _sessions(et, t, h, l, (mod >= 570) & (mod < 600), 600)
    # swing highs / lows (fractal 2)
    i = np.arange(2, len(t) - 2)
    sh = (h[i] > h[i - 1]) & (h[i] > h[i - 2]) & (h[i] >= h[i + 1]) & (h[i] >= h[i + 2])
    sl = (l[i] < l[i - 1]) & (l[i] < l[i - 2]) & (l[i] <= l[i + 1]) & (l[i] <= l[i + 2])
    _D["SH"], _D["SL"] = i[sh], i[sl]
    # 1h bars (clock hours) + FVGs
    hb = t // 3600
    hdf = pd.DataFrame({"hb": hb, "h": h, "l": l}).groupby("hb").agg(h=("h", "max"), l=("l", "min"))
    hk = hdf.index.to_numpy(np.int64)
    hh, hl = hdf["h"].to_numpy(), hdf["l"].to_numpy()
    fv = []
    for k in range(2, len(hk)):
        ft = int((hk[k] + 1) * 3600)
        if hl[k] > hh[k - 2]:
            fv.append((ft, hh[k - 2], hl[k]))
        elif hh[k] < hl[k - 2]:
            fv.append((ft, hh[k], hl[k - 2]))
    fv = np.array(fv) if fv else np.zeros((0, 3))
    # first 5m bar after formation that trades into the zone
    tap = np.full(len(fv), len(t), int)
    for n_, (ft, a, b) in enumerate(fv):
        s = int(np.searchsorted(t, ft))
        while s < len(t):
            e_ = min(len(t), s + 576)
            hit = np.flatnonzero((l[s:e_] <= b) & (h[s:e_] >= a))
            if len(hit):
                tap[n_] = s + hit[0]
                break
            s = e_
    _D["FV"], _D["FVtap"] = fv, tap
    rolls = json.load(open(os.path.join(REPO, "data", "NQ_rolls.json"), encoding="utf-8"))["rolls"]
    _D["rolls"] = [(int(r["switch_t"]), float(r["gap"])) for r in rolls]
    return _D


def roll_off(T):
    return sum(g for st, g in load()["rolls"] if st > T)


def pools(T, e, dr, max_pts=None):
    """Unswept pools beyond e in direction dr (+1 long: highs above; -1 short: lows below), from closed 5m bars at T."""
    D = load()
    n = int(np.searchsorted(D["tc"], T, side="right"))
    if n < 50:
        return []
    RH, RL = D["RH"], D["RL"]
    h, l = D["h"], D["l"]
    out = []

    def add(level, tier, kind):
        dist = (level - e) * dr
        if dist > 0:
            out.append((float(dist), float(level), tier, kind))

    def unswept_hi(a, lvl):
        return RH.q(a, n) <= lvl

    def unswept_lo(a, lvl):
        return -RL.q(a, n) >= lvl

    # periods: prior day / week, sessions, opening range
    for kind, tier in (("D", 1), ("W", 1), ("Asia", 2), ("London", 2), ("NY", 2), ("OR", 2)):
        ends, his, los, last = D["S"][kind]
        j = int(np.searchsorted(ends, T, side="right")) - 1
        if j < 0 or last[j] >= n:
            continue
        if kind == "OR":
            # only today's (ET date of T) range
            if _wall(pd.Timestamp(T, unit="s", tz="UTC").tz_convert("America/New_York").tz_localize(None), 600).timestamp() != ends[j]:
                continue
        elif T - ends[j] > 8 * DAY:
            continue
        nm = {"D": "PD", "W": "PW"}.get(kind, kind)
        if dr > 0 and unswept_hi(last[j] + 1, his[j]):
            add(his[j], tier, nm + "H")
        if dr < 0 and unswept_lo(last[j] + 1, los[j]):
            add(los[j], tier, nm + "L")
    # equal highs / lows
    k14 = max(0, n - 14)
    atr = (D["trc"][n] - D["trc"][k14]) / max(1, n - k14)
    tol = 0.1 * atr
    t0 = T - LOOK
    S = D["SH"] if dr > 0 else D["SL"]
    a0 = int(np.searchsorted(S, int(np.searchsorted(D["t"], t0))))
    a1 = int(np.searchsorted(S, n - 2))  # swing i known once bar i+2 closed: i + 2 <= n - 1
    cand = []
    for i in S[a0:a1]:
        lv = h[i] if dr > 0 else l[i]
        if dr > 0 and RH.q(i + 1, n) <= lv + tol:
            cand.append((int(i), float(lv)))
        if dr < 0 and -RL.q(i + 1, n) >= lv - tol:
            cand.append((int(i), float(lv)))
    seen = set()
    for x in range(len(cand)):
        for y in range(x + 1, len(cand)):
            (i, a), (j, b) = cand[x], cand[y]
            if abs(a - b) > tol:
                continue
            lv = max(a, b) if dr > 0 else min(a, b)
            ok = unswept_hi(i + 1, lv) if dr > 0 else unswept_lo(i + 1, lv)
            if ok and round(lv, 2) not in seen:
                seen.add(round(lv, 2))
                add(lv, 1, "EQH" if dr > 0 else "EQL")
    # most recent untapped 1h FVG beyond e
    FV, tap = D["FV"], D["FVtap"]
    m1 = int(np.searchsorted(FV[:, 0], T, side="right")) if len(FV) else 0
    m0 = int(np.searchsorted(FV[:, 0], t0)) if len(FV) else 0
    for q in range(m1 - 1, m0 - 1, -1):
        ft, a, b = FV[q]
        if tap[q] < n:
            continue
        if dr > 0 and a > e:
            add(a, 2, "FVG")
            break
        if dr < 0 and b < e:
            add(b, 2, "FVG")
            break
    # round numbers (real contract price), up to max_pts
    off = roll_off(T)
    lim = max_pts if max_pts else 2000.0
    u = e - off
    if dr > 0:
        k = math.floor(u / 50.0) + 1
        while (k * 50.0 + off - e) <= lim:
            add(k * 50.0 + off, 3, "RND"); k += 1
    else:
        k = math.ceil(u / 50.0) - 1
        while (e - (k * 50.0 + off)) <= lim:
            add(k * 50.0 + off, 3, "RND"); k -= 1
    out.sort()
    merged = []
    for p in out:
        if merged and p[0] - merged[-1][0] <= TICK + 1e-9:
            if p[2] < merged[-1][2]:
                merged[-1] = p
            continue
        merged.append(p)
    return merged


RULES = {f"{r}{m}": (r, float(m)) for r in "ABCDE" for m in ("1.0", "1.5")}


def choose(P, risk, tl_r, rule, min_r):
    """Pre-registered target rule. P from pools(); tl_r = today's target in R. Returns (t1_R, t2_R|None, info)."""
    Q = [(d / risk, lv, tier, kind) for d, lv, tier, kind in P]
    q = [x for x in Q if x[0] >= min_r - 1e-9]
    if rule == "A":
        q = [x for x in q if x[2] == 1]
    if not q:
        return tl_r, None, {"fb": True, "kind": None, "tier": None}
    p1 = q[0]
    info = {"fb": False, "kind": p1[3], "tier": p1[2], "d1": round(p1[0], 3)}
    nxt = [x for x in Q if x[0] > p1[0] + TICK / risk + 1e-9]
    if rule in ("A", "B"):
        return min(p1[0], CAP_R), None, info
    if rule == "D":
        return min(p1[0], CAP_R, tl_r), None, info
    if rule == "C":
        if p1[0] >= 2.0:
            return min(p1[0], CAP_R), None, info
        if nxt:
            info["kind2"] = nxt[0][3]
            return min(nxt[0][0], CAP_R), None, info
        return (tl_r if tl_r > p1[0] else p1[0]), None, info
    if rule == "E":
        t1 = min(p1[0], CAP_R)
        if nxt:
            info["kind2"] = nxt[0][3]
            t2 = min(nxt[0][0], CAP_R)
        else:
            t2 = tl_r if tl_r > p1[0] else CAP_R
        return t1, max(t1, t2), info
    raise ValueError(rule)
