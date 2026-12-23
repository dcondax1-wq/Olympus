"""Discretion lane d-flow: 12 pre-registered order-flow rules D01-D12 (PREREG.md, commit e43cfa82), loaders for the PC's
export, synthetic files and the NQ_1m volume PROXY. Paper research only: imports nothing that can trade.

Reuses the foundry order-flow lab (research/foundry/orderflow/of_lab.py, READ ONLY) for the Day object, the 1-minute
simulator with costs, the thin-file guard, placebos, eval odds and stats, so D01-D12 are graded exactly like S01-S11.
"""
from __future__ import annotations

import glob
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "orderflow"))
import of_lab as L  # noqa: E402

TICK = L.TICK
PRIV = L.PRIV
NQ1M = os.path.join(ROOT, "data", "NQ_1m.csv")


# ============================================================================================== loaders
def _extras(D, m):
    """Attach buy / sell / trade count from the m1 frame, aligned on the minute open."""
    m = m.drop_duplicates("t").set_index("t").reindex(D.t)
    g = lambda c, dflt: m[c].to_numpy(float) if c in m else dflt
    vol = D.vol
    D.buy = np.nan_to_num(g("buy", (vol + D.d) / 2))
    D.sell = np.nan_to_num(g("sell", (vol - D.d) / 2))
    D.ntr = np.nan_to_num(g("n", vol.copy()))
    D.has_big = "v1b" in m and float(np.abs(D.net_big).sum()) > 0
    D.es = None
    return D


def _read(root, base):
    per = {}
    for p in sorted(glob.glob(os.path.join(base, "ofx", root, "*", f"{root}_*_m1.csv.gz"))):
        day = os.path.basename(p).split("_")[1]
        per[day] = {"m1": pd.read_csv(p)}
        q = p.replace("_m1.csv.gz", "_fp1.csv.gz")
        if os.path.exists(q):
            per[day]["fp1"] = pd.read_csv(q)
    return per


def load(base: str = PRIV, root: str = "NQ", with_es: bool = True) -> list:
    per = _read(root, base)
    days = L._build_days(root, per)
    for D in days:
        _extras(D, per[D.date]["m1"])
    if with_es and root == "NQ":
        pe = _read("ES", base)
        if pe:
            es = {E.date: E for E in L._build_days("ES", {k: {"m1": v["m1"]} for k, v in pe.items()})}
            for D in days:
                E = es.get(D.date)
                if E is None:
                    continue
                ix = pd.Index(E.t)
                pos = ix.get_indexer(D.t)
                ok = pos >= 0
                f = lambda a: np.where(ok, a[np.maximum(pos, 0)], np.nan)
                D.es = {"c": f(E.c), "d": f(E.d), "vol": f(E.vol)}
    return days


def load_proxy(path: str = NQ1M) -> list:
    """PROXY days from TradingView 1-minute OHLCV (volume only). Delta by bulk volume classification (Easley, Lopez de Prado
    & O'Hara 2016): buy share = Phi(dc / sigma), sigma = sd of dc over the 60 previous RTH minutes. NOT order flow."""
    from math import erf
    x = pd.read_csv(path)
    t = x["time"].to_numpy(np.int64)
    hm, dd, wd = L._hm(t)
    keep = L._rth(hm) & (wd < 5)
    x = x[keep].reset_index(drop=True)
    hm, dd, t = hm[keep], dd[keep], t[keep]
    o, h, l, c, v = (x[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    dc = np.r_[c[0] - o[0], np.diff(c)]
    first = np.r_[True, dd[1:] != dd[:-1]]
    dc[first] = (c - o)[first]                                     # no overnight gap in the 09:30 minute
    sig = pd.Series(dc).rolling(60, min_periods=20).std().shift(1).to_numpy()
    phi = np.vectorize(lambda z: 0.5 * (1 + erf(z / math.sqrt(2))))
    share = np.where(np.isfinite(sig) & (sig > 0), phi(dc / np.where(sig > 0, sig, 1.0)), 0.5)
    buy = v * share
    sell = v - buy
    days = []
    for day in pd.unique(dd):
        ix = np.flatnonzero(dd == day)
        tp = (h[ix] + l[ix] + c[ix]) / 3
        k = np.round(tp / TICK).astype(np.int64)
        fp = {j: (np.array([k[j]]), np.array([buy[ix][j]]), np.array([sell[ix][j]])) for j in range(len(ix))}
        D = L.Day(day, "NQ", 1, hm[ix], t[ix], o[ix], h[ix], l[ix], c[ix], v[ix], buy[ix] - sell[ix], tp, np.zeros(len(ix)),
                  None, fp)
        D.buy, D.sell, D.ntr = buy[ix], sell[ix], v[ix].copy()     # trade count := volume (declared)
        D.has_big, D.es = False, None
        days.append(D)
    return L.guard(days)


def write_synthetic(base: str, n_days: int = 60) -> int:
    n = L.write_synthetic(base, "NQ", n_days)
    L.write_synthetic(base, "ES", n_days)
    return n


# ============================================================================================== helpers
def _win(D, i, a, b):
    return a <= D.hm[i] <= b


def _ext(D, i, side, minutes):
    lo = max(0, i - minutes + 1)
    return D.l[lo:i + 1].min() - TICK if side > 0 else D.h[lo:i + 1].max() + TICK


def _csum(a):
    return np.r_[0.0, np.cumsum(a)]


def _wsum(cs, i, w):                     # sum over rows i-w+1..i
    return cs[i + 1] - cs[i + 1 - w]


def _block_end(hm):
    return (hm % 100) in (14, 29, 44, 59)


def _oir30_series(D):
    cd, cv = _csum(D.d), _csum(D.vol)
    out = {}
    for i in range(29, D.n):
        if _block_end(D.hm[i]):
            v = _wsum(cv, i, 30)
            if v > 0:
                out[i] = _wsum(cd, i, 30) / v
    return out


# ============================================================================================== the 12 rules
def d01_oir(D, z=2.0, prev=()):
    hist = [x for P in prev for x in _oir30_series(P).values()]
    if len(hist) < 10:
        return
    sd = float(np.std(hist))
    if sd <= 0:
        return
    vw = D.vwap()
    for i, f in _oir30_series(D).items():
        if not _win(D, i, 1000, 1500):
            continue
        zz = f / sd
        if zz >= z and D.c[i] > vw[i]:
            yield i, 1, _ext(D, i, 1, 15), ("R", 2.0), None
        elif zz <= -z and D.c[i] < vw[i]:
            yield i, -1, _ext(D, i, -1, 15), ("R", 2.0), None


def d02_impr(D, z=2.0, prev=()):
    r = np.r_[0.0, np.diff(D.c)]
    cd = _csum(D.d)
    for i in range(61, D.n):
        if not _win(D, i, 1000, 1500):
            continue
        rr, xx = r[i - 60:i], D.d[i - 60:i]
        if len(rr) < 45 or (xx * xx).sum() <= 0:
            continue
        beta = float((rr * xx).sum() / (xx * xx).sum())
        if beta <= 0:
            continue
        s = float(np.std(rr - beta * xx)) * math.sqrt(15)
        if s <= 0:
            continue
        x15 = _wsum(cd, i, 15)
        e = (D.c[i] - D.c[i - 15]) - beta * x15
        hi, lo = D.h[:i + 1].max(), D.l[:i + 1].min()
        rg = hi - lo
        if rg <= 0:
            continue
        if x15 > 0 and e / s <= -z and D.c[i] >= lo + 0.75 * rg:
            yield i, -1, _ext(D, i, -1, 15), ("R", 2.0), None
        elif x15 < 0 and e / s >= z and D.c[i] <= lo + 0.25 * rg:
            yield i, 1, _ext(D, i, 1, 15), ("R", 2.0), None


def _buckets(D, V):
    """Pour minutes into volume buckets of size V. Returns list of (end_row, B, S, start_row)."""
    out, cap, B, S, start = [], V, 0.0, 0.0, 0
    for i in range(D.n):
        left = float(D.vol[i])
        tot = float(D.buy[i] + D.sell[i])
        bs = D.buy[i] / tot if tot > 0 else 0.5
        while left > 1e-9:
            take = min(left, cap)
            B += take * bs; S += take * (1 - bs)
            left -= take; cap -= take
            if cap <= 1e-9:
                out.append((i, B, S, start))
                B = S = 0.0; cap = V; start = i if left > 1e-9 else i + 1
    return out


def _vpin(bk, V, j):
    return sum(abs(b[1] - b[2]) for b in bk[j - 9:j + 1]) / (10 * V)


def d03_vpin(D, pct=90.0, prev=()):
    if not prev:
        return
    V = float(np.mean([P.vol.sum() for P in prev])) / 50.0
    if V <= 0:
        return
    hist = []
    for P in prev:
        bk = _buckets(P, V)
        hist += [_vpin(bk, V, j) for j in range(9, len(bk))]
    if len(hist) < 20:
        return
    th = float(np.percentile(hist, pct))
    bk = _buckets(D, V)
    for j in range(9, len(bk)):
        i = bk[j][0]
        if j + 1 < len(bk) and bk[j + 1][0] == i:            # several buckets end in this minute: use the last
            continue
        if not _win(D, i, 1000, 1500) or _vpin(bk, V, j) < th:
            continue
        net = sum(b[1] - b[2] for b in bk[j - 9:j + 1])
        mv = D.c[i] - D.o[bk[j - 9][3]]
        if net > 0 and mv > 0:
            yield i, 1, _ext(D, i, 1, 5), ("R", 2.0), None
        elif net < 0 and mv < 0:
            yield i, -1, _ext(D, i, -1, 5), ("R", 2.0), None


def _bigsmall(D):
    cb, cd = _csum(D.net_big), _csum(D.d)
    out = {}
    for i in range(29, D.n):
        if _block_end(D.hm[i]):
            b = _wsum(cb, i, 30)
            out[i] = (b, _wsum(cd, i, 30) - b)
    return out


def d04_smd(D, pct=80.0, prev=()):
    hb, hs = [], []
    for P in prev:
        for b, s in _bigsmall(P).values():
            hb.append(abs(b)); hs.append(abs(s))
    if len(hb) < 10:
        return
    tb, ts = float(np.percentile(hb, pct)), float(np.percentile(hs, pct))
    if tb <= 0 or ts <= 0:
        return
    for i, (b, s) in _bigsmall(D).items():
        if not _win(D, i, 1000, 1500):
            continue
        if b >= tb and s <= -ts:
            yield i, 1, _ext(D, i, 1, 15), ("R", 2.0), None
        elif b <= -tb and s >= ts:
            yield i, -1, _ext(D, i, -1, 15), ("R", 2.0), None


def d05_imomf(D, f=0.05, prev=()):
    hm = D.hm
    a = np.flatnonzero(hm == 930); b = np.flatnonzero(hm == 959); e = np.flatnonzero(hm == 1529)
    if not (len(a) and len(b) and len(e)):
        return
    a, b, e = int(a[0]), int(b[0]), int(e[0])
    r30 = D.c[b] - D.o[a]
    v30 = D.vol[a:b + 1].sum()
    if v30 <= 0 or r30 == 0:
        return
    f30 = D.d[a:b + 1].sum() / v30
    s = int(np.sign(r30))
    if np.sign(f30) != s or abs(f30) < f:
        return
    w = (hm >= 1500) & (hm <= 1529)
    stop = D.l[w].min() - TICK if s > 0 else D.h[w].max() + TICK
    yield e, s, stop, None, None


def d06_meta(D, K=15, prev=()):
    cvd = D.cvd()
    pos, neg = _csum(D.d > 0), _csum(D.d < 0)
    for i in range(20, D.n):
        if not _win(D, i, 1000, 1500):
            continue
        if _wsum(pos, i, 20) >= K and cvd[i] > cvd[i - 20] and D.c[i] > D.c[i - 20]:
            yield i, 1, _ext(D, i, 1, 15), ("R", 2.0), None
        elif _wsum(neg, i, 20) >= K and cvd[i] < cvd[i - 20] and D.c[i] < D.c[i - 20]:
            yield i, -1, _ext(D, i, -1, 15), ("R", 2.0), None


def _shocks(D, Z):
    r = np.r_[0.0, np.diff(D.c)]
    cd, cv = _csum(D.d), _csum(D.vol)
    for i in range(65, D.n):
        if not _win(D, i, 1000, 1500):
            continue
        sg = float(np.std(r[i - 60:i]))
        if sg <= 0:
            continue
        r5 = D.c[i] - D.c[i - 5]
        if abs(r5) / (sg * math.sqrt(5)) < Z:
            continue
        v5 = _wsum(cv, i, 5)
        base = 5.0 * float(D.vol[i - 65:i - 5].mean())     # mean 5-min volume of the 60 minutes before the shock window
        if base <= 0 or v5 < 2.0 * base:
            continue
        yield i, r5, _wsum(cd, i, 5) / v5


def d07_liq(D, Z=3.0, prev=()):
    for i, r5, f in _shocks(D, Z):
        if abs(f) <= 0.10:
            s = -int(np.sign(r5))
            yield i, s, _ext(D, i, s, 5), ("px", D.c[i] - 0.5 * r5), None


def d08_inf(D, Z=3.0, prev=()):
    for i, r5, f in _shocks(D, Z):
        s = int(np.sign(r5))
        if f * s >= 0.30:
            yield i, s, _ext(D, i, s, 5), ("R", 2.0), None


def d09_pocm(D, F=0.50, prev=()):
    if not D.fp:
        return
    ks = np.concatenate([D.fp[i][0] for i in D.fp])
    k0 = int(ks.min())
    prof = np.zeros(int(ks.max()) - k0 + 1)
    vw = D.vwap()
    ib = (D.hm >= 930) & (D.hm <= 1029)
    if not ib.any():
        return
    ibr = D.h[ib].max() - D.l[ib].min()
    poc0 = None
    pocs = np.full(D.n, np.nan)
    for i in range(D.n):
        if i in D.fp:
            k, a, b = D.fp[i]
            np.add.at(prof, k - k0, a + b)
        mx = prof.max()
        if mx <= 0:
            continue
        cand = (np.flatnonzero(prof == mx) + k0) * TICK
        pocs[i] = cand[int(np.argmin(np.abs(cand - vw[i])))]
        if D.hm[i] == 1029:
            poc0 = pocs[i]
    if poc0 is None or ibr <= 0:
        return
    for i in range(30, D.n):
        if not _win(D, i, 1100, 1430) or not np.isfinite(pocs[i]):
            continue
        p = pocs[i]
        if p - poc0 >= F * ibr and vw[i] > vw[i - 30] and D.l[i] <= p + TICK and D.c[i] > p and D.d[i] > 0:
            yield i, 1, _ext(D, i, 1, 5), ("R", 2.0), None
        elif poc0 - p >= F * ibr and vw[i] < vw[i - 30] and D.h[i] >= p - TICK and D.c[i] < p and D.d[i] < 0:
            yield i, -1, _ext(D, i, -1, 5), ("R", 2.0), None


def d10_int(D, M=3.0, prev=()):
    for i in range(30, D.n):
        if not _win(D, i, 1000, 1530) or D.vol[i] <= 0:
            continue
        med = float(np.median(D.ntr[max(0, i - 60):i]))
        if med <= 0 or D.ntr[i] < M * med:
            continue
        f, rg = D.d[i] / D.vol[i], D.h[i] - D.l[i]
        if f >= 0.25 and D.c[i] >= D.h[i] - 0.25 * rg:
            yield i, 1, _ext(D, i, 1, 5), None, 10
        elif f <= -0.25 and D.c[i] <= D.l[i] + 0.25 * rg:
            yield i, -1, _ext(D, i, -1, 5), None, 10


def d11_pbs(D, mult=1.5, prev=()):
    bars = D.fp5()
    for j, B in enumerate(bars):
        if j < 11 or not (1000 <= B["hm"] <= 1500) or len(B["k"]) == 0:
            continue
        rg = B["h"] - B["l"]
        if rg < 8 * TICK:
            continue
        mv = np.mean([x["vol"] for x in bars[j - 6:j]])
        if mv <= 0 or B["vol"] < mult * mv:
            continue
        tot = B["a"] + B["b"]
        mx = tot.max()
        delta = float(B["a"].sum() - B["b"].sum())
        lo12 = min(x["l"] for x in bars[j - 11:j + 1]); hi12 = max(x["h"] for x in bars[j - 11:j + 1])
        poc_lo = float(B["k"][tot == mx].min()) * TICK
        poc_hi = float(B["k"][tot == mx].max()) * TICK
        if B["l"] <= lo12 and poc_lo - B["l"] <= 0.25 * rg and delta < 0:
            yield B["i1"], 1, B["l"] - TICK, ("R", 2.0), None
        elif B["h"] >= hi12 and B["h"] - poc_hi <= 0.25 * rg and delta > 0:
            yield B["i1"], -1, B["h"] + TICK, ("R", 2.0), None


def d12_esl(D, z=2.0, prev=()):
    E = getattr(D, "es", None)
    if E is None:
        return
    ed, ev, ec = (np.nan_to_num(E[k]) for k in ("d", "vol", "c"))
    okE = np.isfinite(E["c"])
    cd, cv = _csum(ed), _csum(ev)
    oir = np.full(D.n, np.nan)
    for i in range(4, D.n):
        v = _wsum(cv, i, 5)
        if v > 0 and okE[i - 4:i + 1].all():
            oir[i] = _wsum(cd, i, 5) / v
    r = np.r_[0.0, np.diff(D.c)]
    for i in range(61, D.n):
        if not _win(D, i, 1000, 1500) or not np.isfinite(oir[i]):
            continue
        h = oir[i - 60:i]
        h = h[np.isfinite(h)]
        if len(h) < 30 or np.std(h) <= 0:
            continue
        zE = oir[i] / float(np.std(h))
        sg = float(np.std(r[i - 60:i]))
        if sg <= 0:
            continue
        zN = (D.c[i] - D.c[i - 5]) / (sg * math.sqrt(5))
        if abs(zN) > 0.5:
            continue
        if zE >= z and ec[i] > ec[i - 5]:
            yield i, 1, _ext(D, i, 1, 5), None, 10
        elif zE <= -z and ec[i] < ec[i - 5]:
            yield i, -1, _ext(D, i, -1, 5), None, 10


# (name, fn, param, main, neighbours, source, needs_book)  -- same tuple shape as of_lab.STRATS
STRATS = {
    "D01": ("OIR 30-min order-imbalance continuation", d01_oir, "z", 2.0, (1.5, 2.5), "Chordia & Subrahmanyam (2004); Chordia, Roll & Subrahmanyam (2002, 2005)", False),
    "D02": ("IMPR impact-residual absorption", d02_impr, "z", 2.0, (1.5, 2.5), "Cont, Kukanov & Stoikov (2014); Hasbrouck (1991)", False),
    "D03": ("VPIN toxic informed flow continues", d03_vpin, "pct", 90.0, (85.0, 95.0), "Easley, Lopez de Prado & O'Hara (2012)", False),
    "D04": ("SMD big lots vs small lots, follow the big", d04_smd, "pct", 80.0, (70.0, 90.0), "Kaniel, Saar & Titman (2008); Barber, Odean & Zhu (2009)", False),
    "D05": ("IMOMF intraday momentum confirmed by flow", d05_imomf, "f", 0.05, (0.0, 0.10), "Gao, Han, Li & Zhou (2018); Baltussen et al. (2021)", False),
    "D06": ("META metaorder persistence", d06_meta, "K", 15, (14, 16), "Lillo & Farmer (2004); Toth et al. (2015)", False),
    "D07": ("LIQ balanced-flow shock fades", d07_liq, "Z", 3.0, (2.5, 3.5), "Llorente-Michaely-Saar-Wang (2002); Grossman & Miller (1988); Nagel (2012)", False),
    "D08": ("INF one-sided-flow shock continues", d08_inf, "Z", 3.0, (2.5, 3.5), "Llorente-Michaely-Saar-Wang (2002); Campbell-Grossman-Wang (1993)", False),
    "D09": ("POCM pullback to a migrating developing POC", d09_pocm, "F", 0.50, (0.35, 0.65), "Dalton, Mind Over Markets; Steidlmayer", False),
    "D10": ("INT trade-intensity burst", d10_int, "M", 3.0, (2.5, 3.5), "Jones, Kaul & Lipson (1994); Bacry, Mastromatteo & Muzy (2015)", False),
    "D11": ("PBS P/b profile bar at a 60-min extreme", d11_pbs, "mult", 1.5, (1.25, 2.0), "Dalton (P / b profiles); ATAS footprint patterns", False),
    "D12": ("ESL ES flow leads NQ", d12_esl, "z", 2.0, (1.5, 2.5), "Hasbrouck (2003); Cont, Cucuringu & Zhang (2023)", False),
}
HIST = {"D01", "D03", "D04"}                       # need >= 3 previous used days
PROXY_NA = {"D02": "BVC delta is computed from price: the impact residual is meaningless",
            "D04": "no big-lot split in volume-only data", "D12": "no ES 1-minute file"}


def run_strategy(days: list, sid: str, val=None) -> pd.DataFrame:
    name, fn, pname, main, nb, src, _ = STRATS[sid]
    val = main if val is None else val
    rows = []
    for di, D in enumerate(days):
        prev = days[max(0, di - 5):di]
        if sid in HIST and len(prev) < 3:
            continue
        for i, side, stop, tgt, hold in fn(D, val, prev):
            tr = L.sim(D, i, side, stop, tgt, hold)
            if tr is not None:
                tr["di"] = di
                rows.append(tr)
                break
    return pd.DataFrame(rows)
