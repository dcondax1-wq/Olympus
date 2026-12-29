"""Lane momentum engine (paper research only): trend rules on 5m futures bars, cut to the MFFU session (18:00 -> 15:55 ET), 1 micro.

One pass over 5-minute bars. A rule is either
  * a breakout system (levels + ATR from CLOSED bars of its own time frame, orders worked on 5m bars), or
  * a wanted position known at a bar's open (moving averages, time-series momentum, fixed clock), optional ATR stop.
The account copies the system inside a session only: a system still on is closed at 15:55 and re-entered at the next 18:00 open.
Every such piece is one trade: raw prices are stored, costs are added later (`usd`).
"""
import json, os, sys
import numpy as np, pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "quant"), os.path.join(ROOT, "tools"), ROOT]
import harness as H
TICK, COMM = 0.25, 1.90
PV = {"NQ": 2.0, "ES": 5.0}
STOP, SIGNAL, EOD = 1, 2, 3                              # exit kinds
MID, WORST, OLD = (4, 2, 1), (8, 4, 2), (1, 1, 1)        # ticks worse: entry, stop / signal exit, 15:55 exit
SPANS = [("2021", "2021-01-01", "2021-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
         ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2021-25", "2021-01-01", "2025-12-31"),
         ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31"),
         ("2026", "2026-01-01", "2026-12-31"), ("all", "2000-01-01", "2100-01-01")]


class Mkt:
    def __init__(s, sym="NQ"):
        b = H.load_bars(sym, "5m"); s.sym, s.pv, s.idx = sym, PV[sym], b.index
        s.O, s.Hi, s.L, s.C = (b[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        s.T = b["t"].to_numpy(np.int64); s.mod = b["mod"].to_numpy(np.int64); s.seg = b["seg"].to_numpy(np.int64)
        s.since = (s.mod - 1080) % 1440                   # minutes since 18:00
        s.day, u = pd.factorize(b["day"]); s.day = s.day.astype(np.int64); s.days = pd.DatetimeIndex(u)
        s.n, s.nd = len(s.O), len(s.days)
        s.d0 = np.flatnonzero(np.r_[True, s.day[1:] != s.day[:-1]]); s.d1 = np.r_[s.d0[1:] - 1, s.n - 1]
        # out bar: the bar at whose OPEN the account goes flat = the 15:55 bar, or the day's last bar on a short day
        s.out = np.array([s.at(d, 955) for d in range(s.nd)])
        s.trade = (np.arange(s.n) < s.out[s.day])         # bars in which the account may hold

    def at(s, d, m):
        """first bar of day d starting at or after ET minute m (m < 1080), else the day's last bar"""
        a, z = s.d0[d], s.d1[d] + 1; j = a + np.searchsorted(s.since[a:z], (m - 1080) % 1440); return min(j, z - 1)

    def bars(s, tf, clock=0):
        """closed bars of tf minutes (1440 = the CME day), hour start shifted by `clock` minutes. Returns O,H,L,C, i1 = last 5m bar."""
        if tf == 1440: key = s.day.copy()
        elif clock == 0: key = s.day * 10000 + s.since // tf
        else: key = (s.day * 1380 + s.since - clock) // tf    # trading minutes run on over the 17:00 break
        a = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); z = np.r_[a[1:] - 1, s.n - 1]
        return dict(O=s.O[a], H=np.maximum.reduceat(s.Hi, a), L=np.minimum.reduceat(s.L, a), C=s.C[z], i0=a, i1=z)


def atr(B, n=20):
    pc = np.r_[B["C"][0], B["C"][:-1]]; tr = np.maximum(B["H"], pc) - np.minimum(B["L"], pc); out = np.full(len(tr), np.nan)
    if len(tr) < n: return out
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(tr)): out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def spread(m, B, x):
    """value at the close of bar k -> every 5m bar AFTER it (nan before the first): what is known at that 5m bar's open"""
    out = np.full(m.n, np.nan); k = np.searchsorted(B["i1"], np.arange(m.n), side="left") - 1; ok = k >= 0; out[ok] = np.asarray(x, float)[k[ok]]
    return out


roll = lambda x, n, f: getattr(pd.Series(x).rolling(n, min_periods=n), f)().to_numpy()


@njit(cache=True)
def _walk(O, Hi, L, day, d0, out, trade, up, dn, xl, xs, N, mult, want, mode, skip, late, sysd, C, amb):
    """mode 0 = breakout (up/dn entry levels, xl/xs exit levels of longs/shorts, stop mult*N); mode 1 = wanted position `want`.
    Returns pieces: i_in, i_out, side, raw_in, raw_out, kind, worst (points against, <= 0), stop distance, system id; sysd = the system's side at each bar's end.
    amb = what to do when the entry bar of a breakout also touches the stop / exit level: 0 counted as hit (judge), 1 ignored, 2 by the bar's likely path."""
    n = len(O); R = []
    pos = 0; stop = 0.0; dist = 0.0; last_win = False; on = True; sid = -1; sfill = 0.0
    a_side = 0; a_i = 0; a_px = 0.0; a_low = 0.0; pend = -1; blocked = 0
    for i in range(n):
        first = i == d0[day[i]]; ex = 0; px = 0.0
        # account: 15:55 flat at the open
        if a_side != 0 and i >= out[day[i]]:
            R.append((a_i, i, a_side, a_px, O[i], 3, min(a_low, (O[i] - a_px) * a_side), dist, sid)); a_side = 0
        if pend >= 0 and i >= pend and a_side == 0:        # one-bar-late entry
            pend = -1
            if pos != 0 and on and trade[i]: a_side, a_i, a_px, a_low = pos, i, O[i], 0.0
        # ---- system exit
        if pos != 0:
            if mode == 0:
                lvl = max(stop, xl[i]) if pos == 1 else min(stop, xs[i])
                if (pos == 1 and L[i] <= lvl) or (pos == -1 and Hi[i] >= lvl):
                    ex = 1 if lvl == stop else 2; px = min(lvl, O[i]) if pos == 1 else max(lvl, O[i])
            else:
                if want[i] != pos: ex, px = 2, O[i]
                elif mult > 0 and ((pos == 1 and L[i] <= stop) or (pos == -1 and Hi[i] >= stop)):
                    ex, px = 1, (min(stop, O[i]) if pos == 1 else max(stop, O[i])); blocked = pos
            if ex == 0 and first and on and a_side == 0 and trade[i]:      # session open, still on: back in
                if late: pend = i + 1
                else: a_side, a_i, a_px, a_low = pos, i, O[i], 0.0
            elif ex != 0 and px != O[i] and first and on and a_side == 0 and trade[i] and not late:
                a_side, a_i, a_px, a_low = pos, i, O[i], 0.0               # back in at the open, then stopped inside this bar
            if ex != 0:
                if a_side != 0:
                    R.append((a_i, i, a_side, a_px, px, ex, min(a_low, (px - a_px) * a_side), dist, sid)); a_side = 0
                last_win = (px - sfill) * pos > 0; pos = 0; pend = -1
            elif a_side != 0:
                adv = (L[i] - a_px) if a_side == 1 else (a_px - Hi[i])
                if adv < a_low: a_low = adv
        # ---- system entry
        if pos == 0:
            side = 0
            if mode == 0:
                if ex == 0 and not np.isnan(N[i]) and not np.isnan(up[i]) and not np.isnan(dn[i]):
                    a = Hi[i] >= up[i] + .25; b = L[i] <= dn[i] - .25
                    if a != b: side = 1 if a else -1; e = max(up[i] + .25, O[i]) if a else min(dn[i] - .25, O[i])
            else:
                if want[i] != blocked: blocked = 0
                if want[i] != 0 and blocked == 0 and (ex != 1) and not (mult > 0 and np.isnan(N[i])): side = int(want[i]); e = O[i]
            if side != 0:
                pos = side; sid += 1; sfill = e; dist = mult * N[i] if mult > 0 else 0.0; stop = e - side * dist if mult > 0 else (-1e18 * side)
                on = not (skip and last_win)
                if on and trade[i]:
                    if late: pend = i + 1
                    else: a_side, a_i, a_px, a_low = side, i, e, 0.0
                # the entry bar itself: the stop (or the exit level) may be hit after the fill -> counted as hit
                if mode == 0: lvl = max(stop, xl[i]) if side == 1 else min(stop, xs[i])
                else: lvl = stop
                hit = (side == 1 and L[i] <= lvl) or (side == -1 and Hi[i] >= lvl)
                if hit and mode == 0 and amb == 1: hit = False
                if hit and mode == 0 and amb == 2:             # open nearer the high = high came first
                    hf = Hi[i] - O[i] <= O[i] - L[i]
                    hit = (hf or C[i] <= lvl) if side == 1 else ((not hf) or C[i] >= lvl)
                if hit and (mode == 0 and ((side == 1 and lvl < e) or (side == -1 and lvl > e)) or (mode == 1 and mult > 0)):
                    k = 1 if lvl == stop else 2
                    if a_side != 0: R.append((a_i, i, a_side, a_px, lvl, k, (lvl - a_px) * a_side, dist, sid)); a_side = 0
                    pend = -1; last_win = False; pos = 0
                    if mode == 1: blocked = side
                elif a_side != 0:
                    adv = (L[i] - a_px) if a_side == 1 else (a_px - Hi[i])
                    if adv < a_low: a_low = adv
        sysd[i] = pos
    return R


COLS = ["i", "j", "side", "in", "out", "kind", "worst", "dist", "sys"]
def _frame(R): return pd.DataFrame([tuple(r) for r in R], columns=COLS) if len(R) else pd.DataFrame(columns=COLS)


def breakout(m, tf=60, n_in=20, n_out=10, mult=2.0, skip=False, filt=None, clock=0, late=0, state=False, amb=0):
    B = m.bars(tf, clock); N = spread(m, B, atr(B, 20))
    up, dn = spread(m, B, roll(B["H"], n_in, "max")), spread(m, B, roll(B["L"], n_in, "min"))
    if filt:                                               # 50/200 average filter: longs only when fast > slow
        f = spread(m, B, roll(B["C"], filt[0], "mean") - roll(B["C"], filt[1], "mean")); ok = ~np.isnan(f)
        up = np.where(ok, np.where(f > 0, up, 1e18), np.nan); dn = np.where(ok, np.where(f < 0, dn, -1e18), np.nan)
    xl, xs = spread(m, B, roll(B["L"], n_out, "min")), spread(m, B, roll(B["H"], n_out, "max")); s = np.zeros(m.n, np.int64)
    R = _walk(m.O, m.Hi, m.L, m.day, m.d0, m.out, m.trade, up, dn, xl, xs, N, float(mult), np.zeros(m.n, np.int64), 0, skip, late, s, m.C, amb)
    return s if state else _frame(R)


def wanted(m, want, N=None, mult=0.0, late=0):
    z = np.full(m.n, np.nan); s = np.zeros(m.n, np.int64)
    return _frame(_walk(m.O, m.Hi, m.L, m.day, m.d0, m.out, m.trade, z, z, z, z, z if N is None else N, float(mult), np.asarray(want, np.int64), 1, False, late, s, m.C, 0))


def sgn(x): return np.where(np.isnan(x), 0, np.sign(x)).astype(np.int64)
def ma_want(m, tf, f, s, clock=0): B = m.bars(tf, clock); return sgn(spread(m, B, roll(B["C"], f, "mean") - roll(B["C"], s, "mean"))), spread(m, B, atr(B, 20))


def cta_want(m, tf, speeds=((8, 24), (16, 48), (32, 96)), clock=0):
    """Baz et al. 2015: x = EWMA(S) - EWMA(L) (halflife log.5/log(1-1/n)); y = x / 63-bar stdev of price; z = y / 252-bar stdev of y; response u = z exp(-z^2/4)/0.89; average"""
    B = m.bars(tf, clock); p = pd.Series(B["C"]); tot = 0.0
    for a, b in speeds:
        x = p.ewm(alpha=1 / a, adjust=False).mean() - p.ewm(alpha=1 / b, adjust=False).mean()
        y = x / p.rolling(63).std(); z = y / y.rolling(252).std(); tot = tot + z * np.exp(-z ** 2 / 4) / 0.89
    return sgn(spread(m, B, tot.to_numpy()))


def daily_close(m): return m.C[m.d1]
def ts_want(m, looks=(21, 63, 252)):
    c = pd.Series(daily_close(m)); v = sum(np.sign(c - c.shift(k)) for k in looks); return sgn(np.r_[np.nan, v.to_numpy()[:-1]])[m.day]
def d200_want(m, n=200):
    c = pd.Series(daily_close(m)); v = (c > c.rolling(n).mean()).astype(float).where(c.rolling(n).mean().notna()); return sgn(np.r_[np.nan, v.to_numpy()[:-1]])[m.day]
def vote_want(m, clock=0):
    a = breakout(m, 60, 20, 10, clock=clock, state=True); b = breakout(m, 60, 55, 20, clock=clock, state=True); prev = lambda s: np.r_[0, s[:-1]]
    v = prev(a) + prev(b) + cta_want(m, 60, clock=clock); return np.where(v >= 2, 1, np.where(v <= -2, -1, 0))


def clocked(m, a, z, side):
    """side per day, in at the open of the bar at ET minute a, out at the open of the bar at minute z"""
    R = []
    for d in range(m.nd):
        if side[d] == 0 or np.isnan(side[d]): continue
        i = m.d0[d] if a == 1080 else m.at(d, a); j = min(m.at(d, z), m.out[d])
        if (a != 1080 and m.mod[i] != a) or j <= i: continue
        s = int(side[d]); w = (m.L[i:j].min() - m.O[i]) if s == 1 else (m.O[i] - m.Hi[i:j].max())
        R.append((i, j, s, m.O[i], m.O[j], 3 if z >= 955 else 2, min(0.0, w), 0.0, d))
    return _frame(R)


def px_at(m, mod): return np.array([m.O[m.at(d, mod)] if m.mod[m.at(d, mod)] == mod else np.nan for d in range(m.nd)])
def gao(m, second=False):
    o16, o10, o15, o1530 = (px_at(m, x) for x in (960, 600, 900, 930)); s = np.sign(o10 - np.r_[np.nan, o16[:-1]])
    if second: r = np.sign(o1530 - o15); s = np.where(s == r, s, 0)
    return clocked(m, 930, 955, np.nan_to_num(s))


RULES = {
    "T20": lambda m, late=0, clock=0, amb=0: breakout(m, 60, 20, 10, 2, True, clock=clock, late=late, amb=amb),
    "T55": lambda m, late=0, clock=0, amb=0: breakout(m, 60, 55, 20, 2, clock=clock, late=late, amb=amb),
    "DT": lambda m, late=0, clock=0, amb=0: breakout(m, 60, 20, 10, 2, filt=(50, 200), clock=clock, late=late, amb=amb),
    "MA": lambda m, late=0, clock=0: wanted(m, *ma_want(m, 60, 50, 200, clock), 2.0, late),
    "CTA": lambda m, late=0, clock=0: wanted(m, cta_want(m, 60, clock=clock), late=late),
    "VOTE": lambda m, late=0, clock=0: wanted(m, vote_want(m, clock), late=late),
    "TS": lambda m, late=0: wanted(m, ts_want(m), late=late),
    "D200": lambda m, late=0: wanted(m, d200_want(m), late=late),
    "D20": lambda m, late=0: breakout(m, 1440, 20, 10, 2, True, late=late),
    "D55": lambda m, late=0: breakout(m, 1440, 55, 20, 2, late=late),
    "NIGHT": lambda m, late=0: clocked(m, 1080, 570, np.ones(m.nd)),
    "GAO": lambda m, late=0: gao(m), "GAO2": lambda m, late=0: gao(m, True),
    "LONG": lambda m, late=0: clocked(m, 1080, 955, np.ones(m.nd))}


def usd(m, t, fills=MID, comm=COMM):
    e, x, f = fills; k = t["kind"].to_numpy(); worse = np.where(k == EOD, f, x) + e
    return (((t["out"] - t["in"]) * t["side"]).to_numpy(float) - worse * TICK) * m.pv - comm


def dd(x): e = np.r_[0.0, np.cumsum(x)]; return float((np.maximum.accumulate(e) - e).max())
def pf(x): g = -x[x < 0].sum(); return round(float(x[x > 0].sum() / g), 2) if g > 0 else None


def table(m, t, fills=MID):
    p = usd(m, t, fills); dy = m.days[m.day[t["i"].to_numpy(np.int64)]] if len(t) else m.days[:0]; daily = np.bincount(m.day[t["i"].to_numpy(np.int64)], p, m.nd) if len(t) else np.zeros(m.nd); out = {}
    for n, a, z in SPANS:
        a, z = pd.Timestamp(a), pd.Timestamp(z); q = (dy >= a) & (dy <= z); D = (m.days >= a) & (m.days <= z); x = p[q]; nd = int(D.sum())
        if nd == 0: continue
        mo = pd.Series(daily[D], m.days[D]).groupby(m.days[D].to_period("M")).sum() if nd else pd.Series(dtype=float)
        out[n] = dict(trades=int(len(x)), a_week=round(len(x) / (nd / 5), 1), signals_week=round(t["sys"][q].nunique() / (nd / 5), 1), win=round(100 * float((x > 0).mean())) if len(x) else None, pf=pf(x) if len(x) else None,
                      net=round(float(x.sum())), month=round(float(x.sum()) / (nd / 21)), dd=round(dd(daily[D])), losing_months=f"{int((mo < 0).sum())} of {len(mo)}")
    return out
