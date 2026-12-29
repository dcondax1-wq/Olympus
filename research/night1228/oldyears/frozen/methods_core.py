"""Lane methods, shared kit (paper research only): RTH day matrix, one trade walker, costs, stats, evals.
Costs (as research/noise27): entry 4 ticks worse, stop 2 ticks worse, close / timed exit 1 tick, $1.90 a micro round trip.
WORST = 8 / 4. Entry = the open of the 5m bar after the signal bar closes. Stop checked before target in the same bar."""
from __future__ import annotations
import math, os, sys
from statistics import NormalDist
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "research", "ideamill")):
    if p not in sys.path:
        sys.path.insert(0, p)
import div_search as S  # noqa: E402  (Days: full 78-bar RTH sessions; run_na: the noise-area rule)

TICK, PV, COMM, NB = 0.25, 2.0, 1.90, 78
REAL, WORST, TEST = (4, 2), (8, 4), (1, 1)
SPANS = [("2021-25", "2021-10-01", "2025-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
         ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("26H1", "2026-01-01", "2026-06-30"),
         ("26H2", "2026-07-01", "2026-12-31"), ("2026", "2026-01-01", "2026-12-31"), ("all", "2021-10-01", "2026-12-31")]
_N = NormalDist()
_C = {}


def days(sym="NQ"):
    """div_search.Days for NQ or ES + session range, 14-day average range, overnight high / low, prior-day H / L / C."""
    if sym in _C:
        return _C[sym]
    if sym == "NQ":
        B = S.Days()
    else:
        rd = pd.read_csv
        S.pd.read_csv = lambda p, *a, **k: rd(p.replace("NQ_5m", f"{sym}_5m") if isinstance(p, str) else p, *a, **k)
        try:
            B = S.Days()
        finally:
            S.pd.read_csv = rd
    n = len(B.days)
    B.rng = B.H.max(1) - B.L.min(1)
    B.adr = np.array([B.rng[k - 14:k].mean() if k >= 14 else np.nan for k in range(n)])
    B.dc = B.C[:, -1]
    B.ph = np.r_[np.nan, B.H.max(1)[:-1]]; B.pl = np.r_[np.nan, B.L.min(1)[:-1]]
    d = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    m = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    day = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
    on = (m >= 1080) | (m < 570)
    g = pd.DataFrame({"d": day[on], "h": d.high.to_numpy()[on], "l": d.low.to_numpy()[on]}).groupby("d").agg(h=("h", "max"), l=("l", "min"))
    B.onh = g.h.reindex(B.days).to_numpy(); B.onl = g.l.reindex(B.days).to_numpy()
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()))
    a = tr.rolling(14).mean().to_numpy()                          # ATR14 on 5m bars, known at the bar's close
    B.atr5 = pd.Series(a, index=d.time).reindex(B.t.ravel()).to_numpy().reshape(B.t.shape)
    B.arr = np.array(B.days)
    _C[sym] = B
    return B


def walk(B, k, j, d, stop, tgt=None, out=NB - 1):
    """Signal at the close of column j -> in at the open of j+1. Raw prices (no costs). None = no trade possible.
    out = column whose OPEN is the timed exit (77 = 15:55)."""
    e0 = j + 1
    if e0 >= out:
        return None
    O, H, L = B.O[k], B.H[k], B.L[k]
    e = O[e0]
    risk = (e - stop) * d
    if not risk > 0:
        return None
    for x in range(e0, out):
        if (d == 1 and L[x] <= stop) or (d == -1 and H[x] >= stop):
            px = min(O[x], stop) if d == 1 else max(O[x], stop)
            return dict(k=k, j=j, d=d, e=e, x=px, why="STOP", jx=x, risk=risk, pts=(px - e) * d, mae=_mae(H, L, e, d, e0, x))
        if tgt is not None and ((d == 1 and H[x] > tgt) or (d == -1 and L[x] < tgt)):
            px = max(tgt, O[x]) if d == 1 else min(tgt, O[x])
            return dict(k=k, j=j, d=d, e=e, x=px, why="TARGET", jx=x, risk=risk, pts=(px - e) * d, mae=_mae(H, L, e, d, e0, x))
    px = O[out]
    return dict(k=k, j=j, d=d, e=e, x=px, why="TIME", jx=out, risk=risk, pts=(px - e) * d, mae=_mae(H, L, e, d, e0, out - 1))


def _mae(H, L, e, d, a, z):
    return float((L[a:z + 1].min() - e) if d == 1 else (e - H[a:z + 1].max()))


def usd(t, cost=REAL, pv=PV, comm=COMM):
    """$ of one micro after costs. Stop exits pay the stop ticks, a target limit nothing, a timed exit 1 tick."""
    out = {"STOP": cost[1], "TARGET": 0, "TIME": 1}[t["why"]]
    return (t["pts"] - (cost[0] + out) * TICK) * pv - comm


def pf(x):
    x = np.asarray(x, float); g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (99.0 if g > 0 else 0.0)


def daily(B, T, v):
    x = np.zeros(len(B.days))
    for t, u in zip(T, v):
        x[t["k"]] += u
    return x


def dd(x):
    e = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, e])[1:] - e).max()) if len(x) else 0.0


def tval(x):
    s = x.std(ddof=1)
    return float(x.mean() / s * math.sqrt(len(x))) if s > 0 else 0.0


def mask(B, a, z):
    return (B.arr >= a) & (B.arr <= z)


def table(B, T, v):
    """Per span: trades, trades a week, win %, PF, net $, $ a month (21 sessions), worst drop, t of the daily $."""
    v = np.asarray(v, float); D = daily(B, T, v); o = sorted(range(len(T)), key=lambda i: (T[i]["k"], T[i].get("jx", 0)))   # drops in the order trades closed
    T, v = [T[i] for i in o], v[o]; ks = np.array([t["k"] for t in T], int); out = {}
    for nm, a, z in SPANS:
        m = mask(B, a, z); nd = int(m.sum())
        if not nd:
            continue
        s = m[ks] if len(ks) else np.zeros(0, bool); y = v[s]
        out[nm] = dict(n=int(s.sum()), wk=round(5 * s.sum() / nd, 2), win=round(100 * float((y > 0).mean()), 1) if len(y) else None,
                       pf=round(pf(y), 2), net=round(float(y.sum())), mo=round(float(y.sum()) / (nd / 21)), dd=round(dd(y)), t=round(tval(D[m]), 2))
    mon = pd.Series(D, index=[d[:7] for d in B.days]).groupby(level=0).sum()
    out["losing_months"] = f"{int((mon < 0).sum())}/{len(mon)}"
    return out


def norm_sf(z):
    return 1 - _N.cdf(z)
