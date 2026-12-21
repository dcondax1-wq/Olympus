"""Foundry lane REVERT: the 10 pre-registered mean-reversion / VWAP strategies (PREREG.md, commit b701e5b4).

Each builder takes (sym, p) and returns a signal frame for tools/quant/harness.simulate:
time (epoch s, the signal bar's CLOSE = next bar's open), side, stop, target (NaN = none), qty ($250 risk, size follows the stop).
Rules are exactly PREREG.md; do not change them after a result.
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


# ----------------------------------------------------------------------------------------------- helpers
def bars(sym):
    b = H.load_bars(sym, "5m").copy()
    b["cmod"] = b["mod"] + 5                                   # close minute of the bar
    b["tclose"] = b["t"] + 300
    return b


def qty_for(sym, dist):
    pv = H.pv_of(sym)
    if not dist > 0:
        return 0
    return int(min(QTY_MAX, max(1, math.floor(RISK_USD / (dist * pv)))))


def mk(rows, sym):
    """rows: (tclose, side, ref_close, stop, target). Drops setups whose stop / target sit on the wrong side of the signal close
    (mechanical validity only, the harness does the same for stops)."""
    out = []
    for t, d, ref, st, tg in rows:
        if (ref - st) * d <= 0:
            continue
        if not np.isnan(tg) and (tg - ref) * d <= 0:
            continue
        out.append((int(t), int(d), float(st), float(tg), qty_for(sym, abs(ref - st))))
    return pd.DataFrame(out, columns=["time", "side", "stop", "target", "qty"])


def rth_days(b):
    """{day: positional index array of the RTH bars} in time order."""
    pos = np.flatnonzero(b["rth"].to_numpy())
    days = b["day"].to_numpy()[pos]
    cut = np.flatnonzero(days[1:] != days[:-1]) + 1
    return {pd.Timestamp(days[c0]): g for c0, g in zip(np.r_[0, cut], np.split(pos, cut)) if len(g)}


def day_ohlc(b, rth=True):
    x = b[b.rth] if rth else b
    return x.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


# ----------------------------------------------------------------------------------------------- S1 VWAP band fade
def s1_vwap(sym, k=2.0):
    b = bars(sym)
    tick = H.tick_of(sym)
    O, Hh, L, C, V = (b[c].to_numpy(float) for c in ("open", "high", "low", "close", "volume"))
    MOD, TC = b["mod"].to_numpy(), b["tclose"].to_numpy()
    rows = []
    for day, g in rth_days(b).items():
        tp = (Hh[g] + L[g] + C[g]) / 3
        v = np.maximum(V[g], 1e-9)
        cv = np.cumsum(v)
        vw = np.cumsum(v * tp) / cv
        sd = np.sqrt(np.maximum(np.cumsum(v * tp * tp) / cv - vw * vw, 0))
        for j, i in enumerate(g):
            if MOD[i] < 600 or MOD[i] + 5 > T1 or sd[j] <= 0:
                continue
            if C[i] > vw[j] + k * sd[j]:
                rows.append((TC[i], -1, C[i], vw[j] + (k + 1) * sd[j], vw[j])); break
            if C[i] < vw[j] - k * sd[j]:
                rows.append((TC[i], 1, C[i], vw[j] - (k + 1) * sd[j], vw[j])); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S2 / S3 gap fill
def _gap(sym, hi_edge, frac):
    b = bars(sym)
    O, C, T = b["open"].to_numpy(float), b["close"].to_numpy(float), b["t"].to_numpy()
    rows, prev_close = [], None
    for day, g in rth_days(b).items():
        i0, i1 = g[0], g[-1]
        if prev_close is not None and b["mod"].iat[i0] == 570:
            op = O[i0]
            gap = op - prev_close
            pct = abs(gap) / prev_close
            if 0.0010 <= pct < hi_edge:
                d = -1 if gap > 0 else 1
                stop = op - d * abs(gap)
                tgt = op + d * frac * abs(gap)
                # signal at 09:30: entry = the 09:30 bar open; qty from the gap size
                rows.append((T[i0], d, op, stop, tgt))
        prev_close = C[i1] if b["mod"].iat[i1] >= 955 else None
    return mk(rows, sym)


def s2_gapfull(sym, hi=0.0050):
    return _gap(sym, hi, 1.0)


def s3_gaphalf(sym, hi=0.0050):
    return _gap(sym, hi, 0.5)


# ----------------------------------------------------------------------------------------------- S4 Bollinger Method III
def s4_boll(sym, k=2.0, n=20):
    b = bars(sym)
    tick = H.tick_of(sym)
    c = b["close"]
    mid = c.rolling(n).mean().to_numpy()
    sd = c.rolling(n).std(ddof=0).to_numpy()
    up, lo = mid + k * sd, mid - k * sd
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    CM, TC = b["cmod"].to_numpy(), b["tclose"].to_numpy()
    rows = []
    for day, g in rth_days(b).items():
        sig = None
        # state per side: [A index, extreme since A, B seen, R]
        Ls = Ss = None
        for i in g:
            if np.isnan(lo[i]):
                continue
            # ---- long (W bottom)
            if C[i] < lo[i]:
                Ls = [i, L[i], False, -np.inf, -np.inf]          # A, lowest, B seen, R (reaction high), max high since A
            elif Ls is not None:
                if i - Ls[0] > n:
                    Ls = None
                else:
                    if L[i] < Ls[1] and C[i] > lo[i]:
                        Ls[3] = Ls[4] if Ls[4] > -np.inf else Hh[Ls[0]]   # R = highest high between A and B
                        Ls[2] = True
                    elif Ls[2] and C[i] > Ls[3] and T0 <= CM[i] <= T1:
                        sig = (TC[i], 1, C[i], Ls[1] - tick, up[i]); break
                    Ls[1] = min(Ls[1], L[i])
                    Ls[4] = max(Ls[4], Hh[i])
            # ---- short (M top)
            if C[i] > up[i]:
                Ss = [i, Hh[i], False, np.inf, np.inf]
            elif Ss is not None:
                if i - Ss[0] > n:
                    Ss = None
                else:
                    if Hh[i] > Ss[1] and C[i] < up[i]:
                        Ss[3] = Ss[4] if Ss[4] < np.inf else L[Ss[0]]
                        Ss[2] = True
                    elif Ss[2] and C[i] < Ss[3] and T0 <= CM[i] <= T1:
                        sig = (TC[i], -1, C[i], Ss[1] + tick, lo[i]); break
                    Ss[1] = max(Ss[1], Hh[i])
                    Ss[4] = min(Ss[4], L[i])
        if sig:
            rows.append(sig)
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S5 overnight H/L fade
def s5_onfade(sym, win=60):
    b = bars(sym)
    tick = H.tick_of(sym)
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    CM, TC = b["cmod"].to_numpy(), b["tclose"].to_numpy()
    on = b[(~b.rth) & (b["mod"] < 570) | (~b.rth) & (b["mod"] >= 18 * 60)]
    onr = on.groupby("day").agg(h=("high", "max"), l=("low", "min"))
    rows = []
    for day, g in rth_days(b).items():
        if day not in onr.index:
            continue
        onh, onl = onr.at[day, "h"], onr.at[day, "l"]
        mid = (onh + onl) / 2
        hi, lo = -np.inf, np.inf
        for i in g:
            if CM[i] > 570 + win:
                break
            hi, lo = max(hi, Hh[i]), min(lo, L[i])
            if hi > onh and C[i] < onh:
                rows.append((TC[i], -1, C[i], hi + tick, mid)); break
            if lo < onl and C[i] > onl:
                rows.append((TC[i], 1, C[i], lo - tick, mid)); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S6 Holy Grail
def s6_grail(sym, adx_min=30, n=14, ema_n=20, swing=20):
    b = bars(sym)
    tick = H.tick_of(sym)
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    pc = np.r_[np.nan, C[:-1]]
    ph, pl = np.r_[np.nan, Hh[:-1]], np.r_[np.nan, L[:-1]]
    tr = np.nanmax(np.vstack([Hh - L, np.abs(Hh - pc), np.abs(L - pc)]), axis=0)
    up, dn = Hh - ph, pl - L
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = wilder(np.nan_to_num(tr), n)
    pdi = 100 * wilder(np.nan_to_num(pdm), n) / np.maximum(atr, 1e-9)
    mdi = 100 * wilder(np.nan_to_num(mdm), n) / np.maximum(atr, 1e-9)
    dx = 100 * np.abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
    adx = wilder(dx, n)
    ema = b["close"].ewm(span=ema_n, adjust=False).mean().to_numpy()
    CM, TC = b["cmod"].to_numpy(), b["tclose"].to_numpy()
    rows = []
    for day, g in rth_days(b).items():
        stL = stS = None                                     # [trigger, swing extreme, swing bar index]
        for i in g:
            if adx[i] <= adx_min:
                stL = stS = None
                continue
            if T0 <= CM[i] <= T1:
                if stL is not None and Hh[i] > stL[0]:
                    stop = L[stL[2]:i + 1].min() - tick
                    rows.append((TC[i], 1, C[i], stop, stL[1])); break
                if stS is not None and L[i] < stS[0]:
                    stop = Hh[stS[2]:i + 1].max() + tick
                    rows.append((TC[i], -1, C[i], stop, stS[1])); break
            if pdi[i] > mdi[i] and L[i] <= ema[i]:
                if stL is None:
                    w = slice(max(0, i - swing), i)
                    k = w.start + int(np.argmax(Hh[w]))
                    stL = [Hh[i], Hh[k], k]
                else:
                    stL[0] = Hh[i]
                stS = None
            elif mdi[i] > pdi[i] and Hh[i] >= ema[i]:
                if stS is None:
                    w = slice(max(0, i - swing), i)
                    k = w.start + int(np.argmin(L[w]))
                    stS = [L[i], L[k], k]
                else:
                    stS[0] = L[i]
                stL = None
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S7 / S8 Turtle Soup
def _prior_extremes(dd, look):
    """prior `look`-day low / high (excluding today) and its age in days (1 = yesterday)."""
    lows, highs = dd["l"].to_numpy(), dd["h"].to_numpy()
    n = len(dd)
    L20 = np.full(n, np.nan); La = np.zeros(n, int); H20 = np.full(n, np.nan); Ha = np.zeros(n, int)
    for i in range(look, n):
        wl, wh = lows[i - look:i], highs[i - look:i]
        kl, kh = int(np.argmin(wl)), int(np.argmax(wh))
        L20[i], La[i] = wl[kl], look - kl
        H20[i], Ha[i] = wh[kh], look - kh
    return L20, La, H20, Ha


def s7_soup(sym, look=20, min_age=4, off_ticks=8):
    b = bars(sym)
    tick = H.tick_of(sym)
    dd = day_ohlc(b, rth=False)
    L20, La, H20, Ha = _prior_extremes(dd, look)
    di = {d: k for k, d in enumerate(dd.index)}
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    CM, TC, DAY = b["cmod"].to_numpy(), b["tclose"].to_numpy(), b["day"].to_numpy()
    rows = []
    # walk each CME day from 18:00 (running extremes include the overnight)
    pos_day = pd.Series(np.arange(len(b))).groupby(DAY).agg(["first", "last"])
    for day, (a, z) in pos_day.iterrows():
        k = di.get(day)
        if k is None or np.isnan(L20[k]):
            continue
        lowL, hiS = (La[k] >= min_age), (Ha[k] >= min_age)
        if not (lowL or hiS):
            continue
        lo, hi = np.inf, -np.inf
        for i in range(a, z + 1):
            lo, hi = min(lo, L[i]), max(hi, Hh[i])
            if not (T0 <= CM[i] <= T1) or not b["rth"].iat[i]:
                continue
            if lowL and lo < L20[k] and Hh[i] >= L20[k] + off_ticks * tick:
                rows.append((TC[i], 1, C[i], lo - tick, np.nan)); break
            if hiS and hi > H20[k] and L[i] <= H20[k] - off_ticks * tick:
                rows.append((TC[i], -1, C[i], hi + tick, np.nan)); break
    return mk(rows, sym)


def s8_soup1(sym, look=20, min_age=3):
    b = bars(sym)
    tick = H.tick_of(sym)
    dd = day_ohlc(b, rth=False)
    rc = day_ohlc(b, rth=True)["c"].reindex(dd.index)
    L20, La, H20, Ha = _prior_extremes(dd, look)
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    CM, TC, DAY = b["cmod"].to_numpy(), b["tclose"].to_numpy(), b["day"].to_numpy()
    pos_day = pd.Series(np.arange(len(b))).groupby(DAY).agg(["first", "last"])
    days = list(dd.index)
    rows = []
    for k in range(1, len(days)):
        y = k - 1                                              # yesterday
        if np.isnan(L20[y]) or np.isnan(rc.iat[y]) or days[k] not in pos_day.index:
            continue
        lg = rc.iat[y] <= L20[y] and La[y] >= min_age
        sh = rc.iat[y] >= H20[y] and Ha[y] >= min_age
        if not (lg or sh):
            continue
        a, z = pos_day.loc[days[k]]
        lo, hi = dd["l"].iat[y], dd["h"].iat[y]
        for i in range(a, z + 1):
            lo, hi = min(lo, L[i]), max(hi, Hh[i])
            if not (T0 <= CM[i] <= T1) or not b["rth"].iat[i]:
                continue
            if lg and Hh[i] >= L20[y]:
                rows.append((TC[i], 1, C[i], lo - tick, np.nan)); break
            if sh and L[i] <= H20[y]:
                rows.append((TC[i], -1, C[i], hi + tick, np.nan)); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S9 80-20
def s9_8020(sym, q=0.20, ticks=10):
    b = bars(sym)
    tick = H.tick_of(sym)
    dd = day_ohlc(b, rth=True)
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    CM, TC = b["cmod"].to_numpy(), b["tclose"].to_numpy()
    rd = rth_days(b)
    days = list(dd.index)
    rows = []
    for k in range(1, len(days)):
        o, h, l, c = dd.iloc[k - 1][["o", "h", "l", "c"]]
        r = h - l
        if r <= 0 or days[k] not in rd:
            continue
        lg = o >= l + (1 - q) * r and c <= l + q * r
        sh = o <= l + q * r and c >= l + (1 - q) * r
        if not (lg or sh):
            continue
        lo, hi, armL, armS = np.inf, -np.inf, False, False
        for i in rd[days[k]]:
            lo, hi = min(lo, L[i]), max(hi, Hh[i])
            armL |= lg and lo <= l - ticks * tick
            armS |= sh and hi >= h + ticks * tick
            if not (T0 <= CM[i] <= T1):
                continue
            if armL and Hh[i] >= l:
                rows.append((TC[i], 1, C[i], lo - tick, np.nan)); break
            if armS and L[i] <= h:
                rows.append((TC[i], -1, C[i], hi + tick, np.nan)); break
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- S10 prior close magnet
def s10_magnet(sym, katr=0.5):
    b = bars(sym)
    tick = H.tick_of(sym)
    dd = day_ohlc(b, rth=True)
    atr = (dd["h"] - dd["l"]).rolling(14).mean().shift(1)
    pc = dd["c"].shift(1)
    Hh, L, C = (b[x].to_numpy(float) for x in ("high", "low", "close"))
    MOD, TC = b["mod"].to_numpy(), b["tclose"].to_numpy()
    rows = []
    for day, g in rth_days(b).items():
        if np.isnan(atr.get(day, np.nan)) or np.isnan(pc.get(day, np.nan)):
            continue
        f = [i for i in g if MOD[i] < 600]
        if len(f) != 6 or MOD[f[-1]] != 595:
            continue
        hi, lo, px, p = Hh[f].max(), L[f].min(), C[f[-1]], pc[day]
        if lo <= p <= hi or abs(px - p) > katr * atr[day]:
            continue
        if p > hi:
            rows.append((TC[f[-1]], 1, px, lo - tick, p))
        else:
            rows.append((TC[f[-1]], -1, px, hi + tick, p))
    return mk(rows, sym)


# ----------------------------------------------------------------------------------------------- registry
STRATS = [
    # id, name, source, builder, main kw, (down, up) neighbours, retest-on-new-data flag
    ("S1", "VWAP 2-SD band fade", "Standard VWAP SD-band reversion (platform VWAP band docs): fade 2 SD, target VWAP, stop 3 SD",
     s1_vwap, {"k": 2.0}, ({"k": 1.5}, {"k": 2.5}), True),
    ("S2", "Opening gap full fill", "Scott Andrews, Understanding Gaps (fill odds by gap size)",
     s2_gapfull, {"hi": 0.0050}, ({"hi": 0.0035}, {"hi": 0.0075}), True),
    ("S3", "Opening gap 50% fill", "Scott Andrews, Understanding Gaps (partial-fill odds)",
     s3_gaphalf, {"hi": 0.0050}, ({"hi": 0.0035}, {"hi": 0.0075}), False),
    ("S4", "Bollinger Method III W-bottom / M-top", "John Bollinger, Bollinger on Bollinger Bands (2001), 20 / 2.0",
     s4_boll, {"k": 2.0}, ({"k": 1.5}, {"k": 2.5}), False),
    ("S5", "Overnight high/low fade at the open", "Dalton, Mind over Markets / Markets in Profile (overnight inventory)",
     s5_onfade, {"win": 60}, ({"win": 30}, {"win": 90}), True),
    ("S6", "Raschke Holy Grail", "Raschke & Connors, Street Smarts (1995)",
     s6_grail, {"adx_min": 30}, ({"adx_min": 25}, {"adx_min": 35}), False),
    ("S7", "Raschke Turtle Soup", "Raschke & Connors, Street Smarts (1995)",
     s7_soup, {"look": 20}, ({"look": 15}, {"look": 25}), False),
    ("S8", "Raschke Turtle Soup Plus One", "Raschke & Connors, Street Smarts (1995)",
     s8_soup1, {"look": 20}, ({"look": 15}, {"look": 25}), False),
    ("S9", "Raschke 80-20", "Raschke & Connors, Street Smarts (1995)",
     s9_8020, {"q": 0.20}, ({"q": 0.15}, {"q": 0.25}), False),
    ("S10", "Prior-day close magnet", "First-principles: the prior close is the next session's most-referenced price",
     s10_magnet, {"katr": 0.5}, ({"katr": 0.35}, {"katr": 0.65}), False),
]
N_VARIANTS = 3 * len(STRATS)
