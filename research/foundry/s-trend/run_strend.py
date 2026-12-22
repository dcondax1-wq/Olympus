"""Foundry wave 2, lane s-trend: CTA trend following held multi-day (PREREG.md, 84f1a39f). Paper research only.

python -X utf8 research/foundry/s-trend/run_strend.py [--data <folder>] [--only C1,C3]
Own 1h-bar multi-day simulator (the harness is 5m day-flat); costs = harness ($1.90 a micro round trip + 1 tick every fill,
+1 round trip per roll seam crossed). Writes results.json, results.md, trades_<id>_<sym>.csv next to this file.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ap = argparse.ArgumentParser()
ap.add_argument("--data")
ap.add_argument("--only")
ap.add_argument("--no-evals", action="store_true")
ARGS = ap.parse_args()
if ARGS.data:
    os.environ["QUANT_DATA"] = os.path.abspath(ARGS.data)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

RISK = 250.0
N_VARIANTS = 64                                         # addendum A: 32 session + 32 multi-day
END = pd.Timestamp(H.END)
PRICES = {"50K": 91.80, "25K": "63 / 43", "Rapid25K": 97.20}
PROP_NOTE_S = "fits MFFU: holds overnight inside one CME session, flat 16:00 ET daily, no weekend (half days not modelled)"
PROP_NOTE = ("needs overnight + weekend holds: no MFFU account allows it (every MFFU plan, eval and sim funded, is intraday "
             "only, flat 16:10 ET)")


# ============================================================================================ data
class Mkt:
    def __init__(self, sym):
        b = H.load_bars(sym, "1h").copy()
        b = b[b["day"] <= END]
        self.sym = sym
        self.b = b
        self.T = b["t"].to_numpy(np.int64)
        self.O, self.Hh, self.L, self.C = (b[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        self.SEG = b["seg"].to_numpy(np.int64)
        self.DAY = b["day"].to_numpy("datetime64[D]")
        self.n = len(b)
        self.pv, self.tick, self.comm = H.pv_of(sym), H.tick_of(sym), H.comm_of(sym)
        self.slip = H.SLIP_TICKS * self.tick
        days, first = np.unique(self.DAY, return_index=True)
        self.days = days
        self.day_last = np.r_[first[1:] - 1, self.n - 1]           # last 1h bar index of each CME day

    def bars(self, tf):
        """tf bars as arrays + (i0, i1) = first / last 1h index of each tf bar."""
        b = self.b
        if tf == "1h":
            key = np.arange(self.n)
        elif tf == "1d":
            key = pd.factorize(self.DAY)[0]
        elif tf == "4h":
            hrs = ((b.index.hour.to_numpy() - 18) % 24) // 4
            key = pd.factorize(pd.Series(self.DAY.astype(str)) + "_" + pd.Series(hrs.astype(str)))[0]
        else:
            raise ValueError(tf)
        chg = np.r_[True, key[1:] != key[:-1]]
        i0 = np.flatnonzero(chg)
        i1 = np.r_[i0[1:] - 1, self.n - 1]
        O = self.O[i0]
        Hh = np.maximum.reduceat(self.Hh, i0)
        L = np.minimum.reduceat(self.L, i0)
        C = self.C[i1]
        return dict(O=O, H=Hh, L=L, C=C, i0=i0, i1=i1)


def true_range(B):
    pc = np.r_[np.nan, B["C"][:-1]]
    tr = np.nanmax(np.vstack([B["H"] - B["L"], np.abs(B["H"] - pc), np.abs(B["L"] - pc)]), axis=0)
    return tr


def wilder(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.mean(x[:n])
    for i in range(n, len(x)):
        out[i] = (out[i - 1] * (n - 1) + x[i]) / n
    return out


def rmax(x, n):
    return pd.Series(x).rolling(n, min_periods=n).max().to_numpy()


def rmin(x, n):
    return pd.Series(x).rolling(n, min_periods=n).min().to_numpy()


# ============================================================================================ trade record
def rec(m, side, j_in, fill_in, j_out, fill_out, risk_pts, kind=""):
    rolls = int(m.SEG[j_out] - m.SEG[j_in])
    pts = (fill_out - fill_in) * side
    cost_usd = m.comm * (1 + rolls) + rolls * 2 * m.slip * m.pv
    usd1 = pts * m.pv - cost_usd
    r = usd1 / (risk_pts * m.pv)
    return dict(j_in=j_in, j_out=j_out, side=side, entry=fill_in, exit=fill_out, risk_pts=risk_pts, rolls=rolls,
                pts=pts, usd1=usd1, r=r, usd=r * RISK, why=kind,
                raw_in=fill_in - side * m.slip, raw_out=fill_out + side * m.slip)


# ============================================================================================ strategies
def turtle(m, tf, n_in, n_out, skip_winner):
    B = m.bars(tf)
    N = wilder(true_range(B), 20)
    hi_in, lo_in = rmax(B["H"], n_in), rmin(B["L"], n_in)
    hi_out, lo_out = rmax(B["H"], n_out), rmin(B["L"], n_out)
    trades, pos = [], 0
    nb = len(B["C"])
    start = max(n_in, 20)
    for k in range(start - 1, nb - 1):                       # levels known at close of tf bar k, used during bar k+1
        if np.isnan(N[k]):
            continue
        for j in range(B["i0"][k + 1], B["i1"][k + 1] + 1):
            if pos != 0:
                lvl = max(stop, lo_out[k]) if pos == 1 else min(stop, hi_out[k])
                if j > j_in and ((pos == 1 and m.L[j] <= lvl) or (pos == -1 and m.Hh[j] >= lvl)):
                    px = (min(lvl, m.O[j]) - m.slip) if pos == 1 else (max(lvl, m.O[j]) + m.slip)
                    trades.append(rec(m, pos, j_in, fill, j, px, risk, "STOP" if lvl == stop else "CHANNEL"))
                    pos = 0
                continue                                     # one change per 1h bar (exit first, entry next bar)
            up, dn = m.Hh[j] >= hi_in[k], m.L[j] <= lo_in[k]
            if up and dn:
                continue                                     # both sides in one 1h bar: ambiguous, no entry
            if up or dn:
                pos = 1 if up else -1
                lvl = hi_in[k] if up else lo_in[k]
                fill = (max(lvl, m.O[j]) + m.slip) if up else (min(lvl, m.O[j]) - m.slip)
                ref = fill - pos * m.slip
                risk = 2 * N[k]
                stop = ref - pos * risk
                j_in = j
    if pos != 0:
        j = m.n - 1
        trades.append(rec(m, pos, j_in, fill, j, m.C[j] - pos * m.slip, risk, "OPEN@END"))
    tr = pd.DataFrame(trades)
    if skip_winner and len(tr):
        prev_win = (tr["pts"] + 0 > 0).shift(1, fill_value=False)   # the last breakout (taken or not) was a winner -> skip
        tr = tr[~prev_win.to_numpy()].reset_index(drop=True)
    return tr


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def clenow(m, mult, n_brk=50, f_fast=50, f_slow=100, n_atr=100):
    B = m.bars("1d")
    C = B["C"]
    atr = pd.Series(true_range(B)).rolling(n_atr, min_periods=n_atr).mean().to_numpy()
    e1, e2 = ema(C, f_fast), ema(C, f_slow)
    hc, lc = rmax(C, n_brk), rmin(C, n_brk)
    trades, pos = [], 0
    nb = len(C)
    for k in range(max(n_atr, f_slow, n_brk) - 1, nb - 1):
        j_next = B["i1"][k] + 1
        if pos != 0:
            ext = max(ext, C[k]) if pos == 1 else min(ext, C[k])
            lvl = ext - pos * mult * atr[k]
            if (pos == 1 and C[k] < lvl) or (pos == -1 and C[k] > lvl):
                trades.append(rec(m, pos, j_in, fill, j_next, m.O[j_next] - pos * m.slip, risk, "TRAIL"))
                pos = 0
            continue
        side = 0
        if e1[k] > e2[k] and C[k] >= hc[k]:
            side = 1
        elif e1[k] < e2[k] and C[k] <= lc[k]:
            side = -1
        if side:
            pos, j_in = side, j_next
            fill = m.O[j_next] + side * m.slip
            risk = mult * atr[k]
            ext = fill - side * m.slip
    if pos != 0:
        j = m.n - 1
        trades.append(rec(m, pos, j_in, fill, j, m.C[j] - pos * m.slip, risk, "OPEN@END"))
    return pd.DataFrame(trades)


def supertrend(m, tf, mult, n_atr=10):
    B = m.bars(tf)
    Hh, L, C = B["H"], B["L"], B["C"]
    atr = wilder(true_range(B), n_atr)
    hl2 = (Hh + L) / 2
    nb = len(C)
    fu, fl = np.full(nb, np.nan), np.full(nb, np.nan)
    dirn = np.zeros(nb, int)
    trades, pos = [], 0
    for k in range(nb):
        if np.isnan(atr[k]):
            continue
        bu, bl = hl2[k] + mult * atr[k], hl2[k] - mult * atr[k]
        if np.isnan(fu[k - 1]) if k else True:
            fu[k], fl[k], dirn[k] = bu, bl, (1 if C[k] > hl2[k] else -1)
            continue
        fu[k] = bu if (bu < fu[k - 1] or C[k - 1] > fu[k - 1]) else fu[k - 1]
        fl[k] = bl if (bl > fl[k - 1] or C[k - 1] < fl[k - 1]) else fl[k - 1]
        d = dirn[k - 1]
        if d == -1 and C[k] > fu[k]:
            d = 1
        elif d == 1 and C[k] < fl[k]:
            d = -1
        dirn[k] = d
        if d != dirn[k - 1] and k < nb - 1:                 # flip on this close -> act at the next 1h open
            j = B["i1"][k] + 1
            if pos != 0:
                trades.append(rec(m, pos, j_in, fill, j, m.O[j] - pos * m.slip, risk, "FLIP"))
            pos, j_in = d, j
            fill = m.O[j] + d * m.slip
            line = fl[k] if d == 1 else fu[k]
            risk = abs((fill - d * m.slip) - line)
            if risk <= 0:
                risk = abs(C[k] - line) or m.tick
    if pos != 0:
        j = m.n - 1
        trades.append(rec(m, pos, j_in, fill, j, m.C[j] - pos * m.slip, risk, "OPEN@END"))
    return pd.DataFrame(trades)


STRATS = {
    "C1": dict(name="Turtle System 1 daily 20/10, 2N, skip-after-winner", source="Faith, Way of the Turtle (2007)",
               tf="1d", main=20, nb=(15, 25), fn=lambda m, p: turtle(m, "1d", p, 10, True), param="entry bars"),
    "C2": dict(name="Turtle System 2 daily 55/20, 2N", source="Faith, Way of the Turtle (2007)",
               tf="1d", main=55, nb=(50, 60), fn=lambda m, p: turtle(m, "1d", p, 20, False), param="entry bars"),
    "C3": dict(name="Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing", tf="1d",
               source="Clenow, Following the Trend (2013)", main=3.0, nb=(2.5, 3.5), fn=lambda m, p: clenow(m, p),
               param="trail ATR multiple"),
    "C4": dict(name="Supertrend(10,3) daily, stop and reverse", source="Seban Supertrend (ATR 10 x 3 default)",
               tf="1d", main=3.0, nb=(2.5, 3.5), fn=lambda m, p: supertrend(m, "1d", p), param="ATR multiple"),
    "C5": dict(name="Supertrend(10,3) 4h, stop and reverse", source="Seban Supertrend (ATR 10 x 3 default)",
               tf="4h", main=3.0, nb=(2.5, 3.5), fn=lambda m, p: supertrend(m, "4h", p), param="ATR multiple"),
    "C6": dict(name="Supertrend(10,3) 1h, stop and reverse", source="Seban Supertrend (ATR 10 x 3 default)",
               tf="1h", main=3.0, nb=(2.5, 3.5), fn=lambda m, p: supertrend(m, "1h", p), param="ATR multiple"),
    "C7": dict(name="Turtle System 1 rules on 4h bars, held multi-day", source="Faith, Way of the Turtle (2007) / Donchian",
               tf="4h", main=20, nb=(15, 25), fn=lambda m, p: turtle(m, "4h", p, 10, True), param="entry bars"),
    "C8": dict(name="Turtle System 1 rules on 1h bars, held multi-day", source="Faith, Way of the Turtle (2007) / Donchian",
               tf="1h", main=20, nb=(15, 25), fn=lambda m, p: turtle(m, "1h", p, 10, True), param="entry bars"),
}


# ============================================================================================ analytics
def finish(m, tr):
    if len(tr) == 0:
        return tr
    tr = tr.copy()
    tr["day"] = pd.to_datetime(m.DAY[tr["j_in"].to_numpy()])
    tr["exit_day"] = pd.to_datetime(m.DAY[tr["j_out"].to_numpy()])
    tr["entry_et"] = m.b.index[tr["j_in"].to_numpy()].astype(str)
    tr["exit_et"] = m.b.index[tr["j_out"].to_numpy()].astype(str)
    tr["hold_days"] = (tr["exit_day"] - tr["day"]).dt.days
    return tr


def mtm_daily(m, tr):
    """Mark-to-market $ per CME day at $250 risk a trade (costs on the entry day, roll costs on the exit day)."""
    pnl = np.zeros(len(m.days))
    if len(tr) == 0:
        return pd.Series(pnl, index=pd.to_datetime(m.days))
    dl = m.day_last
    day_of = np.searchsorted(m.days, m.DAY)
    for t in tr.itertuples():
        qty_usd = RISK / (t.risk_pts * m.pv) * m.pv           # $ per point at $250 risk
        d0, d1 = day_of[t.j_in], day_of[t.j_out]
        prev = t.entry
        for d in range(d0, d1):
            px = m.C[dl[d]]
            pnl[d] += (px - prev) * t.side * qty_usd
            prev = px
        pnl[d1] += (t.exit - prev) * t.side * qty_usd
        cost = (t.pts * m.pv - t.usd1) * qty_usd / m.pv        # = all costs at this size
        pnl[d0] -= m.comm * qty_usd / m.pv
        pnl[d1] -= cost - m.comm * qty_usd / m.pv
    return pd.Series(pnl, index=pd.to_datetime(m.days))


def _pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def _dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def period_rows(m, tr, dly):
    first = pd.Timestamp(m.days[0])
    out = []
    for name, a, z in list(H.PERIODS) + [("ALL", "2021-10-01", H.END), ("2026 all", "2026-01-01", H.END)]:
        A, Z = max(pd.Timestamp(a), first), pd.Timestamp(z)
        if A > Z:
            continue
        t = tr[(tr["day"] >= A) & (tr["day"] <= Z)] if len(tr) else tr
        x = t["usd"].to_numpy() if len(t) else np.array([])
        wk = max((Z - A).days / 7.0, 1e-9)
        mo = max((Z - A).days / 30.4375, 1e-9)
        dd = _dd(dly[(dly.index >= A) & (dly.index <= Z)].to_numpy())
        out.append(dict(name=name, trades=int(len(x)), per_week=round(len(x) / wk, 2),
                        pf=round(_pf(x), 2) if len(x) else None, net=round(float(x.sum()), 0),
                        usd_month=round(float(x.sum()) / mo, 0), max_dd=round(dd, 0),
                        win_pct=round(100 * float((x > 0).mean()), 1) if len(x) else None,
                        net_1micro=round(float(t["usd1"].sum()), 0) if len(t) else 0.0))
    return out


def placebos(m, tr, n=200, seed=7):
    if len(tr) < 3:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    real = tr["r"].sum()
    raw = (tr["raw_out"] - tr["raw_in"]).to_numpy()
    risk = tr["risk_pts"].to_numpy()
    cost = (tr["pts"] * m.pv - tr["usd1"]).to_numpy()                 # comm + roll costs (fill slip added below)
    slip_usd = 2 * m.slip * m.pv
    side = tr["side"].to_numpy()
    # side placebo
    s = rng.choice([-1, 1], size=(n, len(tr)))
    rr = (s * raw * m.pv - slip_usd - cost) / (risk * m.pv)
    p_side = float((rr.sum(1) >= real).mean())
    # time placebo
    hold = (tr["j_out"] - tr["j_in"]).to_numpy()
    w = 24 * 20                                               # skip the first ~20 days (indicator warm-up)
    tot = np.zeros(n)
    for i in range(len(tr)):
        hi = m.n - 1 - hold[i]
        if hi <= w:
            continue
        js = rng.integers(w, hi, size=n)
        mv = (m.O[js + hold[i]] - m.O[js]) * side[i]
        crossed = m.SEG[js + hold[i]] != m.SEG[js]
        mv = np.where(crossed, 0.0, mv)                       # unadjusted jumps never happen (back-adjusted), kept safe
        tot += (mv * m.pv - slip_usd - cost[i]) / (risk[i] * m.pv)
    p_time = float((tot >= real).mean())
    return p_side, p_time


def month_share(tr):
    if len(tr) == 0:
        return None
    t = tr[tr["day"] <= END]
    tot = t["usd"].sum()
    if tot <= 0:
        return None
    g = t.groupby(t["day"].dt.to_period("M"))["usd"].sum()
    return round(float(g.max() / tot), 3)


def evals(dly):
    x = dly[(dly.index >= pd.Timestamp("2021-10-18")) & (dly.index <= END)].to_numpy()
    out = {}
    for key, tgt, dd in (("50k", 3000.0, 2000.0), ("25k", 1500.0, 1000.0)):
        nS = len(x)
        eq = np.zeros(nS)
        hwm = np.zeros(nS)
        state = np.zeros(nS, int)                              # 0 alive, 1 pass, -1 fail, 2 ran out of data
        days = np.full(nS, -1)
        for t in range(nS):
            idx = np.arange(nS - t)                            # starts that still have day s+t
            alive = state[idx] == 0
            if not alive.any():
                break
            ii = idx[alive]
            eq[ii] += x[ii + t]
            hwm[ii] = np.maximum(hwm[ii], eq[ii])
            floor = np.minimum(hwm[ii] - dd, 100.0)
            p = eq[ii] >= tgt
            f = (~p) & (eq[ii] <= floor)
            state[ii[p]], days[ii[p]] = 1, t + 1
            state[ii[f]], days[ii[f]] = -1, t + 1
        dec = state != 0
        out["p" + key] = round(100 * float((state[dec] == 1).mean()), 1) if dec.any() else None
        out["days" + key] = int(np.median(days[state == 1])) if (state == 1).any() else None
    return out



# ============================================================================================ session form (addendum A)
def sess_setup(m):
    if hasattr(m, "slast"):
        return
    hr = m.b.index.hour.to_numpy()
    m.out = (hr == 16) | (hr == 17)                          # bars outside the MFFU session (flat 16:00 -> 18:00)
    m.day_of = np.searchsorted(m.days, m.DAY)
    m.dfirst = np.r_[0, m.day_last[:-1] + 1]
    ins = np.flatnonzero(~m.out)
    m.slast = np.array([ins[np.searchsorted(ins, e, side="right") - 1] for e in m.day_last])   # last in-session bar of each day
    gap = np.zeros(m.n)
    for d in range(1, len(m.days)):
        gap[m.dfirst[d]] = m.O[m.dfirst[d]] - m.C[m.slast[d - 1]]
    m.Gc = np.cumsum(gap)


def session_form(m, tr):
    """System trades -> account trades held only inside a CME session (flat 16:00 ET, re-enter 18:00 if still on)."""
    sess_setup(m)
    piece_cost = m.comm + 2 * m.slip * m.pv
    pnl = np.zeros(len(m.days))
    rows = []
    for t in tr.itertuples():
        qty = RISK / (t.risk_pts * m.pv)
        d0, d1 = m.day_of[t.j_in], m.day_of[t.j_out]
        if m.out[t.j_in]:
            ds, A = d0 + 1, None
        else:
            ds, A = d0, t.raw_in
        if m.out[t.j_out] or t.why == "OPEN@END":
            de, B = d1, m.C[m.slast[d1]]
        else:
            de, B = d1, t.raw_out
        if ds > de or ds >= len(m.days):
            continue
        gross, k = 0.0, 0
        for d in range(ds, de + 1):
            a = A if (d == ds and A is not None) else m.O[m.dfirst[d]]
            b = B if d == de else m.C[m.slast[d]]
            pts = (b - a) * t.side
            gross += pts
            k += 1
            pnl[d] += (pts * m.pv - piece_cost) * qty
        usd1 = gross * m.pv - k * piece_cost
        r = usd1 / (t.risk_pts * m.pv)
        rows.append(dict(j_in=t.j_in, j_out=t.j_out, side=t.side, risk_pts=t.risk_pts, pieces=k, gross_pts=gross,
                         move=gross * t.side, usd1=usd1, r=r, usd=r * RISK, why=t.why, hold_bars=t.j_out - t.j_in))
    st = pd.DataFrame(rows)
    if len(st):
        st = finish(m, st)
    return st, pd.Series(pnl, index=pd.to_datetime(m.days))


def placebos_s(m, tr, n=200, seed=7):
    if len(tr) < 3:
        return float("nan"), float("nan")
    sess_setup(m)
    rng = np.random.default_rng(seed)
    pc = m.comm + 2 * m.slip * m.pv
    real = tr["r"].sum()
    mv, risk, k, side = tr["move"].to_numpy(), tr["risk_pts"].to_numpy(), tr["pieces"].to_numpy(), tr["side"].to_numpy()
    s = rng.choice([-1, 1], size=(n, len(tr)))
    p_side = float((((s * mv * m.pv - k * pc) / (risk * m.pv)).sum(1) >= real).mean())
    hold = np.maximum(tr["hold_bars"].to_numpy(), 1)
    w = 24 * 20
    tot = np.zeros(n)
    for i in range(len(tr)):
        hi = m.n - 1 - hold[i]
        if hi <= w:
            continue
        a = rng.integers(w, hi, size=n)
        b = a + hold[i]
        move = (m.O[b] - m.O[a]) - (m.Gc[b] - m.Gc[a])
        kk = m.day_of[b] - m.day_of[a] + 1
        tot += (move * side[i] * m.pv - kk * pc) / (risk[i] * m.pv)
    return p_side, float((tot >= real).mean())


def run_one(m, sid, p, form="md"):
    tr = finish(m, STRATS[sid]["fn"](m, p))
    if form == "s":
        return session_form(m, tr)
    return tr, mtm_daily(m, tr)


# ============================================================================================ main
def main():
    ids = ARGS.only.split(",") if ARGS.only else list(STRATS)
    mk = {s: Mkt(s) for s in ("NQ", "ES")}
    results = []
    for sid, form in [(i, f) for f in ("s", "md") for i in ids]:
        S = STRATS[sid]
        m = mk["NQ"]
        rid = sid + ("s" if form == "s" else "")
        tr, dly = run_one(m, sid, S["main"], form)
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        per = period_rows(m, tr, dly)
        nbr = []
        for p in S["nb"]:
            t2, d2 = run_one(m, sid, p, form)
            pr = period_rows(m, t2, d2)
            nbr.append(dict(param=p, periods=pr))
        ps, pt = placebos_s(m, tr) if form == "s" else placebos(m, tr)
        x = dly[(dly.index >= pd.Timestamp("2021-10-18")) & (dly.index <= END)]
        ds = H.deflated_sharpe(x.to_numpy(), N_VARIANTS)
        esm = mk["ES"]
        tre, dlye = run_one(esm, sid, S["main"], form)
        tre.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        es_per = period_rows(esm, tre, dlye)
        try:
            corr = H.corr_with_current(x.rename("new"))
        except Exception as e:                                 # ledgers missing on a thin checkout
            corr = {"error": str(e)}
        ev = {} if ARGS.no_evals else evals(dly)
        med_risk_micro = round(float((tr["risk_pts"] * m.pv).median()), 0) if len(tr) else None
        hold_med = float(tr["hold_days"].median()) if len(tr) else None
        row = dict(id=rid, form=("session (MFFU fit, judged)" if form == "s" else "multi-day (reference only, does not fit MFFU)"),
                   name=S["name"] + (" [session form]" if form == "s" else " [multi-day reference]"), source=S["source"], family="s-trend (CTA trend following)",
                   data=f"NQ 1h full session 2021-10-17..{H.END} (TradingView NQ1!, back-adjusted); ES 1h 2025-04-13..",
                   timeframe=S["tf"], params={S["param"]: S["main"]},
                   neighbours=[{S["param"]: n["param"], "periods": n["periods"]} for n in nbr],
                   variants=N_VARIANTS, periods=per, es=dict(periods=es_per, note="ES data starts 2025-04-13"),
                   placebo_p_side=ps, placebo_p_time=pt, dsr=round(float(ds.get("dsr", float("nan"))), 3),
                   sr_annual=round(float(ds.get("sr_annual", float("nan"))), 2) if "sr_annual" in ds else None,
                   month_share_max=month_share(tr), eval=ev, corr_live=corr,
                   median_hold_days=hold_med, median_1micro_risk_usd=med_risk_micro,
                   prop_note=PROP_NOTE_S if form == "s" else PROP_NOTE, prices=PRICES,
                   pieces_per_week=(round(float(tr['pieces'].sum()) / (len(m.days) / 5.0), 2) if form == 's' and len(tr) else None))
        row["verdict"], row["why"] = judge(row)
        if form == "md":
            row["verdict"], row["why"] = "REFERENCE", "multi-day form does not fit MFFU (" + row["verdict"] + "): " + row["why"]
        results.append(row)
        print(sid, row["verdict"], row["why"], flush=True)
        for r in per:
            print("   ", r)
        print("    nb", [(n["param"], n["periods"][0]["net"]) for n in nbr], "p", ps, pt, "dsr", row["dsr"],
              "ES", [(r["name"], r["net"], r["pf"]) for r in es_per], "eval", ev, "corr", corr, flush=True)
    if not ARGS.only:
        with open(os.path.join(HERE, "results.json"), "w") as f:
            json.dump(results, f, indent=1, default=str)
        write_md(results)
    return results


def pget(rows, name):
    return next((r for r in rows if r["name"] == name), None)


def judge(r):
    per = {p["name"]: p for p in r["periods"]}
    four = [per.get(n) for n, _, _ in H.PERIODS]
    why = []
    all_pos = all(p and p["net"] > 0 for p in four)
    pf_ok = all(p and p["pf"] is not None and p["pf"] >= 1.15 for p in four)
    if not all_pos:
        why.append("loses in " + ", ".join(n for (n, _, _), p in zip(H.PERIODS, four) if not (p and p["net"] > 0)))
    if all_pos and not pf_ok:
        why.append("PF < 1.15 in a period")
    ps, pt = r["placebo_p_side"], r["placebo_p_time"]
    if not (ps < 0.05 and pt < 0.05):
        why.append(f"placebo side {ps:.2f} / time {pt:.2f}")
    if not (r["dsr"] >= 0.95):
        why.append(f"DSR {r['dsr']}")
    es = pget(r["es"]["periods"], "2021-10..2025-12")
    es_ok = bool(es and es["net"] > 0)
    if not es_ok:
        why.append(f"ES Apr-Dec 2025 {es['net'] if es else 'no trades'}")
    nb_ok = all(pget(n["periods"], "2021-10..2025-12")["net"] > 0 for n in r["neighbours"])
    if not nb_ok:
        why.append("a neighbour loses 2021-25")
    ms = r["month_share_max"]
    ms_ok = ms is not None and ms <= 0.40
    if ms is not None and not ms_ok:
        why.append(f"one month = {ms:.0%} of profit")
    strong = all_pos and pf_ok and ps < 0.05 and pt < 0.05 and r["dsr"] >= 0.95 and es_ok and nb_ok and ms_ok
    if strong:
        return "STRONG", "passes every gauntlet rule"
    a, y = per.get("2021-10..2025-12"), per.get("2026 all")
    watch = (all_pos and a["pf"] is not None and a["pf"] >= 1.10 and y and y["pf"] is not None and y["pf"] >= 1.10
             and min(ps, pt) < 0.10 and nb_ok)
    return ("WATCH" if watch else "FAIL"), "; ".join(why)


def write_md(results):
    L = ["# s-trend results table (auto, run_strend.py)", "",
         "$ at $250 risk a trade (size follows the stop). Periods 2021-10..2025-12 / 2026H1 / 2026 Jul1-Oct16 / FRESH Oct17-Dec17.", "",
         "| id | rule | tf | trades/wk | PF | net $ | $/month | max DD $ (21-25) | p side / time | DSR | ES Apr-Dec25 / 2026 | neighbours 21-25 | month max | hold (median days) | 1 micro risk $ | 50K / 25K pass (days) | corr LIT / ATLAS | verdict |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        per = [pget(r["periods"], n) for n, _, _ in H.PERIODS]
        f = lambda k: " / ".join("-" if p is None or p[k] is None else f"{p[k]:,.2f}" if k == "pf" else f"{p[k]:,.0f}" for p in per)
        es = r["es"]["periods"]
        e1, e2 = pget(es, "2021-10..2025-12"), pget(es, "2026 all")
        nb = " / ".join(f"{pget(n['periods'], '2021-10..2025-12')['net']:,.0f}" for n in r["neighbours"])
        ev = r["eval"]
        c = r["corr_live"]
        L.append(f"| {r['id']} | {r['name']} | {r['timeframe']} | {per[0]['per_week']} | {f('pf')} | {f('net')} | {f('usd_month')} | "
                 f"{per[0]['max_dd']:,.0f} | {r['placebo_p_side']:.2f} / {r['placebo_p_time']:.2f} | {r['dsr']} | "
                 f"{(e1 or {}).get('net', '-')} / {(e2 or {}).get('net', '-')} | {nb} | {r['month_share_max']} | {r['median_hold_days']} | "
                 f"{r['median_1micro_risk_usd']} | {ev.get('p50k')}% ({ev.get('days50k')}) / {ev.get('p25k')}% ({ev.get('days25k')}) | "
                 f"{c.get('lit_usd')} / {c.get('atlas_usd')} | **{r['verdict']}** |")
    L += ["", "Why each failed:", ""] + [f"- {r['id']}: {r['why']}" for r in results]
    with open(os.path.join(HERE, "results.md"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
