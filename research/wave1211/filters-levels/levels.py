"""Level map for the filters-levels lane (DESIGN.md). PAPER RESEARCH ONLY. Look-ahead free: at decision time T only the
5m bars of data/NQ_5m.csv whose close (open + 300 s) <= T are used.

    ctx(T, e, d, risk)  -> {"ahead": {family: [dist_R ...]}, "behind_any": bool, "feat": {...shared columns...},
                            "br_against": bool, "tier1": [dist_pts], "union": [dist_pts]}
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import dol as DL  # noqa: E402

TICK = 0.25
TIER1 = {"PDH", "PDL", "PWH", "PWL", "EQH", "EQL"}
SESS = {f"{s}{x}" for s in ("Asia", "London", "NY", "OR") for x in "HL"}
VA_BIN, VA_SHARE, BR_N = 2.0, 0.70, 24
_X = {}


def load():
    if _X:
        return _X
    D = DL.load()
    df = pd.read_csv(os.path.join(REPO, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    assert len(df) == len(D["t"]) and (df["time"].to_numpy(np.int64) == D["t"]).all()
    v = df["volume"].to_numpy(float)
    h, l, c, mod, et = D["h"], D["l"], D["c"], D["mod"], D["et"]
    tday = (et + pd.Timedelta(hours=6)).normalize().tz_localize(None)
    code, uniq = pd.factorize(tday)            # sorted ascending (data sorted by time)
    tp = (h + l + c) / 3.0
    # 18:00-anchored VWAP (cumulative within the trading day)
    pv, vv = np.zeros(len(v)), np.zeros(len(v))
    starts = np.r_[0, np.flatnonzero(np.diff(code)) + 1]
    ends = np.r_[starts[1:], len(v)]
    for s, e in zip(starts, ends):
        pv[s:e] = np.cumsum(tp[s:e] * v[s:e])
        vv[s:e] = np.cumsum(v[s:e])
    # ON end (first bar at/after 09:30 within the day) and prior-day RTH value area
    on_end = np.zeros(len(starts), int)
    vah, val = np.full(len(starts), np.nan), np.full(len(starts), np.nan)
    for q, (s, e) in enumerate(zip(starts, ends)):
        mm = mod[s:e]
        rth = np.flatnonzero((mm >= 570) & (mm < 960))
        on_end[q] = s + (rth[0] if len(rth) else e - s)
        if len(rth) < 20:
            continue
        ii = s + rth
        b = np.floor(tp[ii] / VA_BIN).astype(int)
        lo = b.min()
        hist = np.bincount(b - lo, weights=v[ii])
        if hist.sum() <= 0:
            continue
        p = int(np.argmax(hist))
        a, z, acc, tot = p, p, hist[p], hist.sum()
        while acc < VA_SHARE * tot and (a > 0 or z < len(hist) - 1):
            up = hist[z + 1] if z < len(hist) - 1 else -1
            dn = hist[a - 1] if a > 0 else -1
            if up >= dn:
                z += 1; acc += hist[z]
            else:
                a -= 1; acc += hist[a]
        val[q], vah[q] = (lo + a) * VA_BIN, (lo + z + 1) * VA_BIN
    _X.update(code=code, starts=starts, ends=ends, pv=pv, vv=vv, on_end=on_end, vah=vah, val=val, D=D)
    return _X


def raw(T):
    """Raw levels known at T (closed bars only) + n (bars closed) + q (trading-day index of the last closed bar)."""
    X = load()
    D = X["D"]
    n = int(np.searchsorted(D["tc"], T, side="right"))
    if n < 300:
        return None
    k = n - 1
    q = int(X["code"][k])
    s = int(X["starts"][q])
    out = {"n": n, "q": q}
    out["vwap"] = float(X["pv"][k] / X["vv"][k]) if X["vv"][k] > 0 else None
    oe = min(n, int(X["on_end"][q]))
    out["on_done"] = n >= int(X["on_end"][q])
    if oe > s:
        out["onh"], out["onl"] = float(D["h"][s:oe].max()), float(D["l"][s:oe].min())
    if q > 0 and not math.isnan(X["vah"][q - 1]):
        out["vah"], out["val"] = float(X["vah"][q - 1]), float(X["val"][q - 1])
    for kind, nm in (("D", "pd"), ("W", "wk")):
        ends, his, los, last = D["S"][kind]
        j = int(np.searchsorted(ends, T, side="right")) - 1
        if j >= 0 and last[j] < n:
            out[nm + "h"], out[nm + "l"] = float(his[j]), float(los[j])
    for kind in ("Asia", "London", "NY", "OR"):
        ends, his, los, last = D["S"][kind]
        j = int(np.searchsorted(ends, T, side="right")) - 1
        if j >= 0 and last[j] < n and T - ends[j] < 2 * 86400:
            out[kind + "H"], out[kind + "L"] = float(his[j]), float(los[j])
    out["off"] = DL.roll_off(T)
    return out


def _r100(e, d, off, lim):
    u = e - off
    res = []
    if d > 0:
        k = math.floor(u / 100.0) + 1
        while k * 100.0 + off - e <= lim:
            res.append(k * 100.0 + off); k += 1
    else:
        k = math.ceil(u / 100.0) - 1
        while e - (k * 100.0 + off) <= lim:
            res.append(k * 100.0 + off); k -= 1
    return res


def br_against(Rw, d):
    """V09: an accepted break-and-retest of PDH / PWH / ONH (for a short; lows for a long) in the last 24 closed bars."""
    D = load()["D"]
    n = Rw["n"]
    a = n - BR_N
    c, h, l = D["c"], D["h"], D["l"]
    names = ("pdh", "wkh", "onh") if d < 0 else ("pdl", "wkl", "onl")
    for nm in names:
        L = Rw.get(nm)
        if L is None or (nm.startswith("on") and not Rw["on_done"]):
            continue
        if d < 0:
            br = np.flatnonzero(c[a:n] > L + TICK)
            if not len(br) or c[n - 1] <= L:
                continue
            k0 = a + br[0]
            rt = np.flatnonzero((l[k0 + 1:n] <= L + TICK) & (c[k0 + 1:n] > L))
        else:
            br = np.flatnonzero(c[a:n] < L - TICK)
            if not len(br) or c[n - 1] >= L:
                continue
            k0 = a + br[0]
            rt = np.flatnonzero((h[k0 + 1:n] >= L - TICK) & (c[k0 + 1:n] < L))
        if len(rt):
            return True
    return False


def ctx(T, e, d, risk, stop=None):
    """e = planned entry (real price), d = +1/-1, risk in points. Families ahead in R, shared feature columns."""
    Rw = raw(int(T))
    if Rw is None or risk <= 0:
        return None
    lim = 12.0 * risk + 60
    P = DL.pools(int(T), e, d, max_pts=lim)
    fam = {"TIER1": [], "SESS": [], "VWAP": [], "R100": [], "VA": []}
    for dist, lv, tier, kind in P:
        if dist < TICK - 1e-9:
            continue
        if kind in TIER1:
            fam["TIER1"].append(dist)
        elif kind in SESS:
            fam["SESS"].append(dist)
    for nm in ("onh", "onl"):
        x = Rw.get(nm)
        if x is not None and (x - e) * d >= TICK:
            fam["SESS"].append((x - e) * d)
    if Rw.get("vwap") is not None and (Rw["vwap"] - e) * d >= TICK:
        fam["VWAP"].append((Rw["vwap"] - e) * d)
    fam["R100"] = [(x - e) * d for x in _r100(e, d, Rw["off"], lim) if (x - e) * d >= TICK]
    for nm in ("vah", "val"):
        x = Rw.get(nm)
        if x is not None and (x - e) * d >= TICK:
            fam["VA"].append((x - e) * d)
    fam = {k: sorted(v) for k, v in fam.items()}
    union = sorted(sum(fam.values(), []))
    feat = {}
    for nm, key in (("pdh", "pdh"), ("pdl", "pdl"), ("onh", "onh"), ("onl", "onl"), ("wkh", "wkh"), ("wkl", "wkl"),
                    ("vwap", "vwap")):
        x = Rw.get(key)
        feat[f"dist_{nm}_R"] = round((x - e) * d / risk, 3) if x is not None else None
    feat["dist_round100_R"] = round(fam["R100"][0] / risk, 3) if fam["R100"] else None
    feat["room_to_next_level_R"] = round(union[0] / risk, 3) if union else None
    behind = None
    if stop is not None:
        lo, hi = sorted((stop, e))
        cands = [Rw.get(k) for k in ("pdh", "pdl", "wkh", "wkl", "onh", "onl", "vwap", "vah", "val",
                                     "AsiaH", "AsiaL", "LondonH", "LondonL", "NYH", "NYL", "ORH", "ORL")]
        cands += [x for x in _r100(e, -d, Rw["off"], abs(e - stop) + 1)]
        behind = any(x is not None and lo < x < hi for x in cands)
    return {"ahead": {k: [x / risk for x in v] for k, v in fam.items()}, "tier1_pts": fam["TIER1"], "union_pts": union,
            "behind_any": behind, "br_against": br_against(Rw, d), "feat": feat}


def within(cx, fam, r):
    return bool(cx["ahead"][fam] and cx["ahead"][fam][0] <= r + 1e-9)


def union_within(cx, r):
    return bool(cx["union_pts"]) and min(min(v) for v in cx["ahead"].values() if v) <= r + 1e-9


def decide(cx, v):
    """Pre-registered skip / size multiplier for V01-V09, V12 -> m (0 skip, 0.5, 1)."""
    if cx is None:
        return 1.0
    if v == "V01":
        return 0.0 if within(cx, "TIER1", 1.0) else 1.0
    if v == "V02":
        return 0.0 if within(cx, "TIER1", 2.0) else 1.0
    if v == "V03":
        return 0.0 if within(cx, "SESS", 1.0) else 1.0
    if v == "V04":
        return 0.0 if within(cx, "VWAP", 1.0) else 1.0
    if v == "V05":
        return 0.0 if within(cx, "R100", 0.5) else 1.0
    if v == "V06":
        return 0.0 if within(cx, "VA", 1.0) else 1.0
    if v == "V07":
        return 0.0 if union_within(cx, 1.0) else 1.0
    if v == "V08":
        return 0.5 if union_within(cx, 1.0) else 1.0
    if v == "V09":
        return 0.0 if cx["br_against"] else 1.0
    if v == "V12":
        return 0.0 if cx["behind_any"] is False else 1.0
    raise ValueError(v)


def target_cut(cx, v, risk, tgt_pts):
    """V10 / V11: new target distance in points (<= tgt_pts) or None for unchanged."""
    if cx is None:
        return None
    lo_r, pool = (2.0, cx["tier1_pts"]) if v == "V10" else (3.0, cx["union_pts"])
    for dist in pool:
        if lo_r * risk <= dist < tgt_pts - 1e-9:
            return dist - 2 * TICK
    return None
