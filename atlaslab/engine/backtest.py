"""DNA -> signals -> the kit's simulator (research/kit/sim.py: next bar's open, 1 tick on every fill, $1.90 a micro round trip,
stop before target inside one bar, gaps fill at the open, never across a contract roll). Per 1 MNQ."""
from __future__ import annotations

import functools
import math

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from . import relate
from . import table as T
from .dna import WIN, check, start
from kit import bars as B
from kit import sim

TICK = 0.25
FLAT = T.slot("15:55")


def _prev(X, n, how):
    """max / min / mean of the n bars BEFORE each slot (this bar not included)."""
    P = np.concatenate([np.full((X.shape[0], n), np.nan), X], 1)[:, :-1]
    W = sliding_window_view(P, n, axis=1)
    return W.max(-1) if how == "max" else W.min(-1) if how == "min" else W.mean(-1)


@functools.lru_cache(maxsize=None)
def prev(k, n, how):
    M = T.load().M
    return _prev(M["H"] - M["L"] if k == "R" else M[k], n, how)


@functools.lru_cache(maxsize=1)
def vwap():
    M = T.load().M
    s = T.slot("09:30")
    out = np.full_like(M["C"], np.nan)
    v = np.nan_to_num(M["V"][:, s:])
    p = np.nan_to_num((M["H"] + M["L"] + M["C"])[:, s:] / 3)
    with np.errstate(all="ignore"):
        out[:, s:] = np.cumsum(p * v, 1) / np.cumsum(v, 1)
    return out


def _lag(X, k=1):
    r = np.full_like(X, np.nan)
    r[:, k:] = X[:, :-k]
    return r


def raw(s):
    """(long, short) boolean day x slot matrices: the setup is complete at the CLOSE of that 5m bar."""
    t = T.load()
    O, H, L, C = (t.M[k] for k in "OHLC")
    A = t.atr[:, None]
    k = s["k"]
    z = np.zeros(C.shape, bool)
    o = T.slot("09:30")
    if k in ("orb", "orfail"):
        n = s["n"]
        hi, lo = np.max(H[:, o:o + n], 1)[:, None], np.min(L[:, o:o + n], 1)[:, None]
        c1 = _lag(C)
        c1[:, :o + n] = np.nan
        if k == "orb":
            up, dn = (C > hi) & (c1 <= hi), (C < lo) & (c1 >= lo)
            up[:, :o + n] = dn[:, :o + n] = False
        else:
            up, dn = (C >= lo) & (C < hi) & (c1 < lo), (C <= hi) & (C > lo) & (c1 > hi)
        return up, dn
    if k in ("break", "sweep", "shift"):
        hk, lk = {"pd": ("pdh", "pdl"), "on": ("onh", "onl"), "as": ("ash", "asl"), "ld": ("ldh", "ldl")}[s["lv"]]
        hi, lo = t.lv[hk][:, None], t.lv[lk][:, None]
        j = 0 if t.lv_known[hk] == "18:00" else T.slot(t.lv_known[hk])
        if k == "break":
            up, dn = (C > hi) & (_lag(C) <= hi), (C < lo) & (_lag(C) >= lo)
        elif k == "sweep":
            up, dn = (L < lo) & (C > lo) & (O > lo), (H > hi) & (C < hi) & (O < hi)
        else:
            sl, sh = L < lo, H > hi
            sl[:, :j] = sh[:, :j] = False
            rec = lambda X: sliding_window_view(np.concatenate([np.zeros((len(X), 11), bool), X], 1), 12, axis=1).any(-1)   # noqa: E731
            up = rec(sl) & (C > lo) & (C > prev("H", s["n"], "max"))
            dn = rec(sh) & (C < hi) & (C < prev("L", s["n"], "min"))
        up[:, :j] = dn[:, :j] = False
        return up, dn
    if k in ("clock", "drift"):
        j = T.slot(s["t"]) - 1
        up, dn = z.copy(), z.copy()
        if k == "drift":
            (up if s["sd"] == 1 else dn)[:, j] = np.isfinite(C[:, j])
            return up, dn
        ref = O[:, T.slot(s["ref"])]
        up[:, j], dn[:, j] = C[:, j] > ref, C[:, j] < ref
        return up, dn
    if k == "gap":
        pc = t.lv["pdc"]
        g = (O[:, o] - pc) / t.atr
        up, dn = z.copy(), z.copy()
        up[:, o], dn[:, o] = g >= s["x"], g <= -s["x"]
        return up, dn
    if k == "fvg":
        big = _lag(H - L) >= s["x"] * _lag(prev("R", 24, "mean"))
        return (L > _lag(H, 2)) & big, (H < _lag(L, 2)) & big
    if k == "box":
        n = s["n"]
        hi, lo = prev("H", n, "max"), prev("L", n, "min")
        quiet = hi - lo <= s["x"] * np.sqrt(n) * prev("R", 48, "mean")
        return quiet & (C > hi), quiet & (C < lo)
    if k == "stretch":
        d = (C - vwap()) / A
        d1 = _lag(d)
        return (d >= s["x"]) & ~(d1 >= s["x"]), (d <= -s["x"]) & ~(d1 <= -s["x"])
    if k == "vwap":
        w = vwap()
        ab = np.where(np.isfinite(w), C - w, np.nan)
        W = sliding_window_view(np.concatenate([np.full((len(C), s["n"]), np.nan), ab], 1)[:, :-1], s["n"], axis=1)
        return (W > 0).all(-1) & (L <= w) & (C > w), (W < 0).all(-1) & (H >= w) & (C < w)
    if k == "bigbar":
        R = H - L
        b = R >= s["x"] * prev("R", 24, "mean")
        pos = np.where(R > 0, (C - L) / np.where(R > 0, R, 1), 0.5)
        return b & (pos >= 0.8), b & (pos <= 0.2)
    if k == "run":
        up, dn = np.ones(C.shape, bool), np.ones(C.shape, bool)
        for i in range(s["n"]):
            a, b = (C if i == 0 else _lag(C, i)), _lag(C, i + 1)
            up &= a > b
            dn &= a < b
        return up, dn
    if k == "high":
        hi, lo = prev("H", s["n"], "max"), prev("L", s["n"], "min")
        return C > hi, C < lo
    raise KeyError(k)


def signals(d, a, z, delay=0):
    """the first legal signal of each session between dates a and z, as the kit's signal frame."""
    why = check(d)
    if why:
        raise ValueError(why)
    t = T.load()
    M = t.M
    with np.errstate(all="ignore"):
        up, dn = raw(d["setup"])
        if d["setup"]["dir"] == "against":
            up, dn = dn, up
        if d["confirm"] == "vwap":
            w = vwap()
            up, dn = up & (M["C"] > w), dn & (M["C"] < w)
        elif d["confirm"] == "volume":
            v = M["V"] > prev("V", 12, "mean")
            up, dn = up & v, dn & v
        elif d["confirm"] == "trend":
            q = M["C"] - prev("C", 24, "mean")
            up, dn = up & (q > 0), dn & (q < 0)
    if d["side"] == "long":
        dn = np.zeros_like(dn)
    elif d["side"] == "short":
        up = np.zeros_like(up)
    x = up | dn
    if d["setup"]["k"] not in ("clock", "drift", "gap"):
        p, q = T.slot(WIN[d["win"]][0]), T.slot(WIN[d["win"]][1])
        x[:, :p - 1] = False                                    # entry (next bar) no earlier than the window start
        x[:, q:] = False
    day = (t.iso >= a) & (t.iso <= z) & np.isfinite(t.atr)
    if d["env"]:
        day &= relate.mask(t.cols, d["env"], len(day))[0]
    i = np.flatnonzero(day & x.any(1))
    j = x[i].argmax(1)
    side = np.where(up[i, j], 1, -1)
    C, H, L, TT = M["C"][i, j], M["H"][i, j], M["L"][i, j], M["T"][i, j]
    st, atr = d["stop"], t.atr[i]
    if st["k"] == "atr":
        dist = st["x"] * atr
    else:
        if st["k"] == "swing":
            H, L = np.fmax(H, prev("H", 11, "max")[i, j]), np.fmin(L, prev("L", 11, "min")[i, j])
        dist = np.where(side == 1, C - L, H - C) + TICK
        dist = np.clip(dist, 0.03 * atr, 0.6 * atr)
    dist = np.maximum(np.round(dist / TICK) * TICK, 2.0)
    end = np.array([np.nanmax(r[:FLAT]) for r in M["T"][i]]) if len(i) else np.zeros(0)   # last bar start before 15:55 (13:00 on short days)
    if t.flip is not None:
        side = side * t.flip[i]
    ent = TT + 300 * (1 + delay)
    hold = d["exit"]["hold"]
    ex = np.minimum(ent + hold * 60 if hold else np.inf, end + 300 if len(i) else 0)
    ex = np.where(ex > end, np.where(end >= M["T"][i, FLAT - 1], end + 300, end), ex)     # short day: out at its last bar's open
    s = pd.DataFrame({"time": ent.astype(np.int64), "side": side, "stop_pts": dist, "exit_time": ex.astype(np.int64)})
    if d["exit"]["r"]:
        s["target_pts"] = dist * d["exit"]["r"]
    if d["entry"]["k"] == "retrace":
        rng = np.maximum(M["H"][i, j] - M["L"][i, j], 4 * TICK)
        s["limit"] = np.round((C - side * d["entry"]["x"] * rng) / TICK) * TICK
        s["limit_until"] = np.minimum(s["time"] + 1800, s["exit_time"] - 600)
    return s[s["exit_time"] > s["time"]].reset_index(drop=True)


def trades(d, a, z, delay=0, slip=B.SLIP_TICKS, comm=B.COMM):
    s = signals(d, a, z, delay)
    tr = sim.simulate(s, "NQ", slip_ticks=slip, comm=comm) if len(s) else pd.DataFrame()
    if len(tr):
        tr["nr"] = tr["usd"] / (tr["risk_pts"] * B.PV["NQ"])        # R after ALL costs
    return tr


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (99.0 if g > 0 else 0.0)


def dd(x):
    e = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, e])[1:] - e).max()) if len(x) else 0.0


def measure(tr, a, z) -> dict:
    t = T.load()
    nd = int(T.between(t, a, z).sum())
    if not len(tr):
        return {"n": 0, "days": nd}
    r, u = tr["nr"].to_numpy(), tr["usd"].to_numpy()
    n = len(r)
    sd = r.std(ddof=1) if n > 1 else 0
    # one trade a day at most, so the daily series is the trades plus zeros: its moments come straight from the sums
    m = r.sum() / nd
    q = np.r_[r, np.zeros(max(nd - n, 0))]
    s1 = q.std(ddof=1)
    zz = (q - m) / s1 if s1 > 0 else q * 0
    down = math.sqrt((np.minimum(q, 0) ** 2).mean())
    y = tr["et"].dt.year.to_numpy()
    return {"n": n, "days": nd, "perWeek": round(n / nd * 5, 2), "win": round(float((u > 0).mean()), 3), "pf": round(pf(r), 3), "pfUsd": round(pf(u), 3),
            "avgR": round(float(r.mean()), 4), "netR": round(float(r.sum()), 2), "net": round(float(u.sum()), 0), "avgPts": round(float(tr["pts"].mean()), 2),
            "t": round(float(r.mean() / sd * math.sqrt(n)), 3) if sd > 0 else 0.0, "ddR": round(dd(r), 2), "dd": round(dd(u), 0),
            "sr": round(m / s1, 5) if s1 > 0 else 0.0, "skew": round(float((zz ** 3).mean()), 3), "kurt": round(float((zz ** 4).mean()), 3),
            "sharpe": round(m / s1 * math.sqrt(252), 2) if s1 > 0 else 0.0, "sortino": round(m / down * math.sqrt(252), 2) if down > 0 else 0.0,
            "risk": round(float(tr["risk_pts"].mean() * B.PV["NQ"]), 0),
            "years": [{"y": int(k), "n": int((y == k).sum()), "netR": round(float(r[y == k].sum()), 2), "net": round(float(u[y == k].sum()), 0)} for k in np.unique(y)]}


def score(m, cx) -> float:
    """evolution's fitness: the t value on the search years less a price for every extra part."""
    return -9.0 if m["n"] < 40 else round(m["t"] - 0.2 * cx, 3)


def test(d, period, **kw):
    tr = trades(d, *period, **kw)
    return measure(tr, *period)
