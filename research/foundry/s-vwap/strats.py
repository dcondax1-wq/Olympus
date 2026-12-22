"""Foundry wave 2 lane s-vwap: the 6 pre-registered VWAP / anchored-VWAP strategies (PREREG.md, commit 74335410).

Each builder takes (ctx, **params) and returns a signal frame for tools/quant/harness.simulate(_1m):
time (epoch s = the signal bar's CLOSE), side, stop, target, qty ($250 risk, size follows the stop).
ctx = context(sym, fine) holds the signal bars (5m) and the VWAP / AVWAP lines computed from the "fine" bars (5m, or 1m for the
2026 second check). Rules are exactly PREREG.md; never change them after a result.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

RISK_USD = 250.0
QTY_MAX = 40
T0, T1 = 9 * 60 + 35, 15 * 60          # signal bar CLOSE window (ET minutes)
RTH0, RTH1 = 570, 960
N_VARIANTS = 18


# ----------------------------------------------------------------------------------------------- bars / lines
def resample_5m(m1: pd.DataFrame) -> pd.DataFrame:
    """5m signal bars from 1m bars (one price basis for the 1m second check)."""
    k = (m1["t"].to_numpy() // 300) * 300
    g = m1.assign(k=k).groupby("k", sort=True)
    b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
              volume=("volume", "sum"), day=("day", "first"), seg=("seg", "last"))
    b["t"] = b.index.to_numpy()
    idx = pd.to_datetime(b["t"].to_numpy(), unit="s", utc=True).tz_convert(H.ET)
    b.index = idx
    b["mod"] = idx.hour * 60 + idx.minute
    b["rth"] = (b["mod"] >= RTH0) & (b["mod"] < RTH1)
    return b


def context(sym: str, fine: str = "5m", start=None):
    """Signal bars + lines. fine='5m': everything from the 5m bars. fine='1m': lines from 1m bars, signal bars resampled from 1m."""
    if fine == "5m":
        f = H.load_bars(sym, "5m")
        b = f
        step = 300
    else:
        f = H.load_bars(sym, "1m")
        b = resample_5m(f)
        step = 60
    if start is not None:
        f = f[f["day"] >= pd.Timestamp(start)]
        b = b[b["day"] >= pd.Timestamp(start)]
    Hh, L, C, V = (f[c].to_numpy(float) for c in ("high", "low", "close", "volume"))
    tp = (Hh + L + C) / 3
    v = np.maximum(V, 1e-9)
    FT, FMOD = f["t"].to_numpy(np.int64), f["mod"].to_numpy()
    FDAY = f["day"].to_numpy()
    rth = (FMOD >= RTH0) & (FMOD < RTH1)
    n = len(f)
    # session (RTH) VWAP / SD per fine bar
    vw = np.full(n, np.nan); sd = np.full(n, np.nan)
    key = np.where(rth, FDAY.astype("datetime64[D]").astype(np.int64), -1)
    s = pd.DataFrame({"k": key, "pv": tp * v, "v": v, "pv2": tp * tp * v})
    s = s[s.k >= 0]
    cs = s.groupby("k")[["pv", "v", "pv2"]].cumsum()
    w = cs["pv"] / cs["v"]
    vw[s.index] = w.to_numpy()
    sd[s.index] = np.sqrt(np.maximum(cs["pv2"] / cs["v"] - w * w, 0)).to_numpy()
    # anchored VWAP helpers
    CPV = np.r_[0.0, np.cumsum(tp * v)]
    CV = np.r_[0.0, np.cumsum(v)]
    days = pd.unique(FDAY)
    dpos = {}
    for d, g in pd.Series(np.arange(n)).groupby(FDAY):
        dpos[pd.Timestamp(d)] = g.to_numpy()
    anchors = {}                                           # day -> dict(pdh, pdl, onh, onl) fine positions
    prev = None
    for d in sorted(dpos):
        g = dpos[d]
        r = g[rth[g]]
        on = g[(~rth[g]) & ((FMOD[g] >= 1080) | (FMOD[g] < RTH0))]
        a = {}
        if prev is not None and len(prev):
            a["pdh"] = int(prev[np.argmax(Hh[prev])]); a["pdl"] = int(prev[np.argmin(L[prev])])
        if len(on):
            a["onh"] = int(on[np.argmax(Hh[on])]); a["onl"] = int(on[np.argmin(L[on])])
        anchors[d] = a
        if len(r):
            prev = r
    # map each signal bar to the fine bar ending at its close
    BT = b["t"].to_numpy(np.int64)
    j = np.searchsorted(FT, BT + 300 - step, side="right") - 1
    return {"sym": sym, "b": b, "j": j, "vw": vw[j], "sd": sd[j], "CPV": CPV, "CV": CV, "anchors": anchors,
            "fine_t": FT}


def avwap_at(ctx, anchor_pos, sig_idx):
    """AVWAP from fine bar anchor_pos to the fine bar of signal bar sig_idx (array)."""
    j = ctx["j"][sig_idx]
    num = ctx["CPV"][j + 1] - ctx["CPV"][anchor_pos]
    den = ctx["CV"][j + 1] - ctx["CV"][anchor_pos]
    out = num / den
    out[j < anchor_pos] = np.nan
    return out


def qty_for(sym, dist):
    pv = H.pv_of(sym)
    if not dist > 0:
        return 0
    return int(min(QTY_MAX, max(1, math.floor(RISK_USD / (dist * pv)))))


def mk(rows, sym):
    out = []
    for t, d, ref, st, tg in rows:
        if (ref - st) * d <= 0:
            continue
        if not np.isnan(tg) and (tg - ref) * d <= 0:
            continue
        out.append((int(t), int(d), float(st), float(tg), qty_for(sym, abs(ref - st))))
    return pd.DataFrame(out, columns=["time", "side", "stop", "target", "qty"])


def rth_days(b):
    pos = np.flatnonzero(b["rth"].to_numpy())
    days = b["day"].to_numpy()[pos]
    cut = np.flatnonzero(days[1:] != days[:-1]) + 1
    return {pd.Timestamp(days[c0]): g for c0, g in zip(np.r_[0, cut], np.split(pos, cut)) if len(g)}


def _arr(ctx):
    b = ctx["b"]
    return (b["open"].to_numpy(float), b["high"].to_numpy(float), b["low"].to_numpy(float), b["close"].to_numpy(float),
            b["mod"].to_numpy(), b["t"].to_numpy(np.int64) + 300)


# ----------------------------------------------------------------------------------------------- V1 trend-day VWAP pullback
def v1_trend_pullback(ctx, W=60, R=2.0):
    sym, tick = ctx["sym"], H.tick_of(ctx["sym"])
    O, Hh, L, C, MOD, TC = _arr(ctx)
    vw = ctx["vw"]
    rows = []
    for day, g in rth_days(ctx["b"]).items():
        if MOD[g[0]] != RTH0:
            continue
        first = [i for i in g if MOD[i] + 5 <= RTH0 + W]
        if len(first) < W // 5:
            continue
        above = all(C[i] > vw[i] for i in first)
        below = all(C[i] < vw[i] for i in first)
        if not (above or below):
            continue
        d = 1 if above else -1
        for i in g:
            if MOD[i] + 5 <= RTH0 + W or MOD[i] + 5 < T0:
                continue
            if MOD[i] + 5 > T1:
                break
            if d == 1:
                if C[i] <= vw[i]:
                    break
                if L[i] <= vw[i]:
                    st = L[i] - tick
                    rows.append((TC[i], 1, C[i], st, C[i] + R * (C[i] - st))); break
            else:
                if C[i] >= vw[i]:
                    break
                if Hh[i] >= vw[i]:
                    st = Hh[i] + tick
                    rows.append((TC[i], -1, C[i], st, C[i] - R * (st - C[i]))); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- V2 VWAP band re-entry fade
def v2_band_reentry(ctx, k=2.0):
    sym, tick = ctx["sym"], H.tick_of(ctx["sym"])
    O, Hh, L, C, MOD, TC = _arr(ctx)
    vw, sd = ctx["vw"], ctx["sd"]
    rows = []
    for day, g in rth_days(ctx["b"]).items():
        for i in g:
            if MOD[i] < 600 or MOD[i] + 5 < T0:
                continue
            if MOD[i] + 5 > T1:
                break
            if not sd[i] > 0:
                continue
            up, dn = vw[i] + k * sd[i], vw[i] - k * sd[i]
            if Hh[i] >= up and vw[i] < C[i] < up:
                rows.append((TC[i], -1, C[i], Hh[i] + tick, vw[i])); break
            if L[i] <= dn and dn < C[i] < vw[i]:
                rows.append((TC[i], 1, C[i], L[i] - tick, vw[i])); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- A1-A4 anchored VWAP
def _anchored(ctx, long_anchor, short_anchor, mode, R):
    """mode 'break': long = open below AVWAP(long_anchor), first close above; short = open above AVWAP(short_anchor), first close below.
    mode 'hold': long = open above AVWAP(long_anchor), low touches + close above; short = open below AVWAP(short_anchor), high touches + close below."""
    sym, tick = ctx["sym"], H.tick_of(ctx["sym"])
    O, Hh, L, C, MOD, TC = _arr(ctx)
    rows = []
    for day, g in rth_days(ctx["b"]).items():
        a = ctx["anchors"].get(day, {})
        if long_anchor not in a or short_anchor not in a or MOD[g[0]] != RTH0:
            continue
        la = avwap_at(ctx, a[long_anchor], g)
        sa = avwap_at(ctx, a[short_anchor], g)
        op = O[g[0]]
        lok = (op < la[0]) if mode == "break" else (op > la[0])
        sok = (op > sa[0]) if mode == "break" else (op < sa[0])
        if np.isnan(la[0]): lok = False
        if np.isnan(sa[0]): sok = False
        for n_, i in enumerate(g):
            if MOD[i] + 5 < T0:
                continue
            if MOD[i] + 5 > T1:
                break
            if mode == "break":
                gl = lok and C[i] > la[n_]
                gs = sok and C[i] < sa[n_]
            else:
                gl = lok and L[i] <= la[n_] and C[i] > la[n_]
                gs = sok and Hh[i] >= sa[n_] and C[i] < sa[n_]
            if gl and gs:                                        # both on one bar (rare): no trade that bar, keep looking
                continue
            if gl:
                st = L[i] - tick
                rows.append((TC[i], 1, C[i], st, C[i] + R * (C[i] - st))); break
            if gs:
                st = Hh[i] + tick
                rows.append((TC[i], -1, C[i], st, C[i] - R * (st - C[i]))); break
    return mk(rows, sym)


def a1_pd_break(ctx, R=2.0):
    return _anchored(ctx, "pdh", "pdl", "break", R)


def a2_pd_hold(ctx, R=2.0):
    return _anchored(ctx, "pdl", "pdh", "hold", R)


def a3_on_break(ctx, R=2.0):
    return _anchored(ctx, "onh", "onl", "break", R)


def a4_on_hold(ctx, R=2.0):
    return _anchored(ctx, "onl", "onh", "hold", R)


SRC_SHANNON = "Brian Shannon, Maximum Trading Gains with Anchored VWAP (2023)"
# (id, name, source, fn, main, (down, up), retest)
STRATS = [
    ("V1", "VWAP pullback on a trend day (one-sided first hour)",
     "Dalton, Mind over Markets (trend day); Shannon / SMB VWAP pullback", v1_trend_pullback, {"W": 60}, ({"W": 30}, {"W": 90}), True),
    ("V2", "VWAP 2-SD band re-entry fade",
     "VWAP SD bands (TradingView / Sierra Chart) + Bollinger re-entry rule", v2_band_reentry, {"k": 2.0}, ({"k": 1.5}, {"k": 2.5}), False),
    ("A1", "AVWAP from prior-day high/low: acceptance break", SRC_SHANNON, a1_pd_break, {"R": 2.0}, ({"R": 1.5}, {"R": 3.0}), False),
    ("A2", "AVWAP from prior-day low/high: support/resistance hold", SRC_SHANNON, a2_pd_hold, {"R": 2.0}, ({"R": 1.5}, {"R": 3.0}), False),
    ("A3", "AVWAP from overnight high/low: acceptance break", SRC_SHANNON, a3_on_break, {"R": 2.0}, ({"R": 1.5}, {"R": 3.0}), False),
    ("A4", "AVWAP from overnight low/high: support/resistance hold", SRC_SHANNON, a4_on_hold, {"R": 2.0}, ({"R": 1.5}, {"R": 3.0}), False),
]
