"""hcmaster 2026-12-09: shared pieces for the HC (first-hour CVD continuation) study. Paper research only.

- bar_sessions(): HP sessions on the TradingView NQ1! 5m futures export (data/NQ_5m.csv via research/kit), in the exact
  engine/of_candidates.sessions shape (delta = 0, so only HP can run on them), plus context for the anatomy.
- of_sessions(): the 44 real order-flow sessions (engine/of_candidates.load_bars on the per-day summaries).
- sim(): engine/of_candidates.trade generalised with the exit knobs studied here (base knobs reproduce trade() exactly,
  checked in run_anatomy.py); also records MFE / MAE / time-to-exit for the anatomy.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research"))

from engine import of_candidates as C  # noqa: E402
from kit import bars as KB  # noqa: E402

TICK, PV, COST = C.TICK, C.PV, C.COST
OF_DAYS = os.path.join(ROOT, "research", "ofcont-2026-12-09", "_scratch", "pc_days")
PERIODS = (("2021-24", "2021-10-18", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"),
           ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31"))


def _hm(idx):
    return (idx.hour * 100 + idx.minute).to_numpy()


def bar_sessions():
    """RTH 09:30-15:55 weekday sessions from the 5m futures bars, of_candidates.sessions shape + context dict 'x'."""
    b = KB.load_bars("NQ", "5m")
    hm = _hm(b.index)
    wd = b.index.weekday.to_numpy()
    date = b.index.strftime("%Y-%m-%d").to_numpy()
    T = b["t"].to_numpy(np.int64)
    O, H, L, Cc, V = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    rth = (wd < 5) & (hm >= 930) & (hm <= 1555)
    vix = KB.context_1d("VIX")["close"]
    vix.index = vix.index.strftime("%Y-%m-%d")
    S, prev, hist = [], None, []
    idx = np.flatnonzero(rth)
    # group by date
    br = np.flatnonzero(np.diff(idx) > 1) + 1
    for grp in np.split(idx, br):
        if len(grp) == 0:
            continue
        # a grp may still hold two dates only if bars are missing in between; split on date as well
        for d in pd.unique(date[grp]):
            g = grp[date[grp] == d]
            if len(g) < 40:
                continue
            t0 = T[g[0]]
            j0 = np.searchsorted(T, t0 - int(15.5 * 3600))
            on = slice(j0, g[0])
            s = {"o": O[g], "h": H[g], "l": L[g], "c": Cc[g], "vol": V[g], "delta": np.zeros(len(g)), "b20": np.zeros(len(g)),
                 "date": d, "hm": hm[g].astype(int), "rh": float(H[g].max()), "rl": float(L[g].min())}
            onh = float(H[on].max()) if g[0] > j0 else None
            onl = float(L[on].min()) if g[0] > j0 else None
            s["lv"] = {"onh": onh, "onl": onl, "pdh": prev["rh"] if prev else None, "pdl": prev["rl"] if prev else None}
            pv = vix[vix.index < d]
            s["x"] = {"wd": int(pd.Timestamp(d).weekday()), "onh": onh, "onl": onl,
                      "pc": float(prev["c"][-1]) if prev else None, "po": float(prev["o"][0]) if prev else None,
                      "atr": float(np.mean(hist[-14:])) if len(hist) >= 5 else None,
                      "c5": float(S[-5]["c"][-1]) if len(S) >= 5 else None, "c20": float(S[-20]["c"][-1]) if len(S) >= 20 else None,
                      "vix": float(pv.iloc[-1]) if len(pv) else None}
            hist.append(s["rh"] - s["rl"])
            S.append(s)
            prev = s
    return S


def of_sessions(days_dir=OF_DAYS):
    B = C.load_bars(days_dir)
    return C.sessions(B)


def news_days():
    p = os.path.join(ROOT, "data", "news", "events.csv")
    e = pd.read_csv(p)
    e = e[e.impact.str.lower() == "high"]
    return {"am": set(e[e.time_et < "10:30"].date), "pm": set(e[e.time_et >= "10:30"].date)}


def sim(s, j, d, stop, cap=200.0, tgt_r=2.0, be_r=None, exit_hm=None, name="x", risk_ref=None):
    """of_candidates.trade + knobs. tgt_r None = no target. be_r: once a bar's extreme reaches entry + be_r*risk, the stop moves to
    entry (+ cost cover 1 tick) from the NEXT bar. exit_hm: out at that bar's close (else the session's last close).
    Same conventions as trade(): entry s.o[j], a bar touching both = stop, $2.90 a trade. risk_ref: R unit (defaults to risk)."""
    o, h, l, c, hm = s["o"], s["h"], s["l"], s["c"], s["hm"]
    if j >= len(o):
        return None
    e = float(o[j])
    risk = (e - stop) * d
    if not (3 <= risk <= cap):
        return None
    R = risk_ref or risk
    tgt = e + d * tgt_r * risk if tgt_r else None
    last = len(o) - 1
    if exit_hm is not None:
        k = np.flatnonzero(hm <= exit_hm)
        last = int(k[-1]) if len(k) else last
        last = max(last, j)
    px, how, xi = float(c[last]), "close", last
    st = stop
    mfe = mae = 0.0
    up1 = False
    for i in range(j, last + 1):
        hit_stop = (l[i] <= st) if d > 0 else (h[i] >= st)
        fav = (h[i] - e) * d if d > 0 else (e - l[i])
        adv = (e - l[i]) if d > 0 else (h[i] - e)
        if hit_stop:
            mae = max(mae, adv)
            px, how, xi = st, ("be" if st != stop else "stop"), i
            break
        mfe, mae = max(mfe, fav), max(mae, adv)
        if tgt is not None and ((h[i] >= tgt) if d > 0 else (l[i] <= tgt)):
            px, how, xi = tgt, "target", i
            mfe = max(mfe, tgt_r * risk)
            break
        if fav >= risk:
            up1 = True
        if be_r is not None and fav >= be_r * risk and st == stop:
            st = e + d * TICK
    usd = (px - e) * d * PV - COST
    # what happened after the exit, to the session close (left on the table / never worked)
    post = slice(j, len(o))
    mfe_day = float(((h[post].max() - e) if d > 0 else (e - l[post].min())))
    return dict(c=name, date=s["date"], dir=d, entry=e, stop=stop, risk_pts=risk, exit=how, usd=usd, R=usd / (R * PV),
                mfe_R=mfe / R, mae_R=mae / R, bars=xi - j + 1, up1=up1, mfe_day_R=mfe_day / R, exit_hm=int(hm[xi]))


def per(tr, lo, hi):
    return [t for t in tr if lo <= t["date"] <= hi]


def stats(tr, n_sessions):
    """trades/week, PF, net $, $/month, max DD, win %, mean R, avg win / loss $ (per 1 MNQ)."""
    if not tr:
        return dict(n=0, tpw=0.0, pf=None, net=0, per_month=0, max_dd=0, win=None, mean_R=None, avg_win=None, avg_loss=None)
    u = np.array([t["usd"] for t in tr])
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())
    wk = max(n_sessions / 5, 1e-9)
    return dict(n=len(u), tpw=round(len(u) / wk, 2), pf=round(gw / gl, 2) if gl else None, net=round(float(u.sum())),
                per_month=round(float(u.sum()) / wk * 52 / 12), max_dd=-round(dd), win=round(float((u > 0).mean()), 3),
                mean_R=round(float(np.mean([t["R"] for t in tr])), 3),
                avg_win=round(float(u[u > 0].mean())) if (u > 0).any() else None,
                avg_loss=round(float(u[u < 0].mean())) if (u < 0).any() else None)


def period_stats(tr, S):
    out = {}
    for nm, lo, hi in PERIODS:
        ns = sum(1 for s in S if lo <= s["date"] <= hi)
        out[nm] = stats(per(tr, lo, hi), ns)
    out["all"] = stats(tr, len(S))
    return out
