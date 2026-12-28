"""The quoter of PREREG.md on real public trades. python sim.py DATADIR [COIN ...]  -> results.json + a table. Paper only."""
import sys, os, glob, json, itertools, math, datetime as D
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
E, L, SRC, ROOM, SIZE, CAP = (.01, .02, .04), (1, 3), ("own", "half"), .01, 10.0, 100.0
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
CELLS = list(itertools.product(E, L, SRC))


def cdf(z):
    return 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))


def fair_path(d):
    """own fair price known at the START of each second of the market (index = seconds since the open)"""
    close = int(d["close"]); op = close - 900; st, sp = d["st"], np.log(d["sp"])
    grid = np.arange(op - 2400, close + 1); i = np.searchsorted(st, grid, side="right") - 1; x = sp[np.clip(i, 0, None)]      # last known second
    a0 = np.log(np.exp(x[(grid >= op - 60) & (grid < op)]).mean())
    k = np.arange(900); now = k + 2400 - 1                                   # at second k only the price of second k-1 is over
    r = x[5:] - x[:-5]; r2 = np.concatenate([[0], np.cumsum(r[::1] ** 2)])    # overlapping 5-second moves, 30 minutes back
    hi = now - 5; lo = hi - 1800; s = np.sqrt((r2[hi + 1] - r2[lo]) / (hi + 1 - lo) / 5); s = np.maximum(s, 1e-6)
    T = np.maximum(900 - k - 40, 1); return cdf((x[now] - a0) / (s * np.sqrt(T)))


def market_path(t, p, y, op):
    """last buyer's / seller's print at the start of each second; nan when older than 5 s"""
    out = []
    for side in (True, False):
        tt, pp = t[y == side], p[y == side]; j = np.searchsorted(tt, op + np.arange(900), side="left") - 1
        v = np.where(j >= 0, pp[np.clip(j, 0, None)], np.nan) if len(tt) else np.full(900, np.nan)
        age = np.where(j >= 0, op + np.arange(900) - tt[np.clip(j, 0, None)], 1e9) if len(tt) else np.full(900, 1e9)
        out.append(np.where(age <= 5, v, np.nan))
    return out                                                                # ask proxy, bid proxy


def one(f, cells=None, detail=False):
    d = np.load(f); t, p, n, y = d["t"], d["p"].astype(float), d["n"].astype(float), d["y"] == 1; op = float(d["close"]) - 900; res = int(d["res"])
    own = fair_path(d); ask, bid = market_path(t, p, y, op); mid = (ask + bid) / 2
    name = os.path.basename(f)[:-4]; tag = name.split("-")[1]; day = D.date(2000 + int(tag[:2]), MONTHS.index(tag[2:5]) + 1, int(tag[5:7])).isoformat()
    sec = np.floor(t - op).astype(int); ok = (sec >= 30) & (sec < 840); t, p, n, y, sec = t[ok], p[ok], n[ok], y[ok], sec[ok]; R = {}
    for e, lat, src in (cells or CELLS):
        q = np.clip(np.arange(900) - lat, 0, None)                            # the quote standing in second k was made from what was known lat seconds before that second began
        fv = own[q] if src == "own" else (own[q] + mid[q]) / 2
        B = np.minimum(fv - e, ask[q] - .001); A = np.maximum(fv + e, bid[q] + .001)
        B = np.where((B >= .03) & (B <= .97), np.floor(B * 1000 + 1e-6) / 1000, np.nan); A = np.where((A >= .03) & (A <= .97), np.ceil(A * 1000 - 1e-6) / 1000, np.nan)
        with np.errstate(invalid="ignore"):
            hb = ~y & (p <= B[sec] - ROOM + 1e-6); ha = y & (p >= A[sec] + ROOM - 1e-6)
        idx = np.flatnonzero(hb | ha); inv = 0.0; last = {True: -1, False: -1}; F = []
        for i in idx:
            buy = bool(hb[i]); s = sec[i]
            if last[buy] == s: continue
            k = min(SIZE, n[i], CAP - inv if buy else CAP + inv)
            if k < 1: continue
            px = B[s] if buy else A[s]; last[buy] = s; inv += k if buy else -k
            F.append((s, 1 if buy else -1, px, k, p[i]))
        a = np.array(F) if F else np.zeros((0, 5)); g = (a[:, 1] * (res - a[:, 2]) * a[:, 3]) if len(a) else np.zeros(0)
        R[f"{e}|{lat}|{src}"] = dict(pnl=float(g.sum()), k=float(a[:, 3].sum()), fills=len(a), legs=[[float(g[(a[:, 0] >= u) & (a[:, 0] < v)].sum()), float(a[(a[:, 0] >= u) & (a[:, 0] < v), 3].sum())] for u, v in ((30, 300), (300, 600), (600, 840))],
                                     cost=float((a[:, 3] * np.where(a[:, 1] > 0, a[:, 2], 1 - a[:, 2])).sum()), net=float((a[:, 1] * a[:, 3]).sum()), paid=float((a[:, 1] * a[:, 2] * a[:, 3]).sum()))
        if detail: R[f"{e}|{lat}|{src}"]["rows"] = F
    k = np.arange(30, 840); m = np.isfinite(mid[k])
    return dict(name=name, coin=name[2:5], day=day, res=res, trades=int(len(t)), brier_own=float(((own[k][m] - res) ** 2).mean()) if m.any() else None, brier_mid=float(((mid[k][m] - res) ** 2).mean()) if m.any() else None, cells=R)


def boot(rows, cell, rng, N=4000):
    days = sorted({r["day"] for r in rows}); P = np.array([sum(r["cells"][cell]["pnl"] for r in rows if r["day"] == d) for d in days]); K = np.array([sum(r["cells"][cell]["k"] for r in rows if r["day"] == d) for d in days])
    if K.sum() == 0: return 0, 0, (0, 0), 1.0
    i = rng.integers(0, len(days), (N, len(days))); m = P[i].sum(1) / np.maximum(K[i].sum(1), 1); return P.sum(), 100 * P.sum() / K.sum(), tuple(100 * np.percentile(m, [5, 95])), float((m <= 0).mean())


def main():
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.npz"))); want = sys.argv[2:]
    if want: files = [f for f in files if os.path.basename(f)[2:5] in want]
    with ProcessPoolExecutor(3) as ex: rows = list(ex.map(one, files, chunksize=4))
    rng = np.random.default_rng(28); out = {"markets": len(rows), "coins": {}}
    for coin in sorted({r["coin"] for r in rows}):
        R = [r for r in rows if r["coin"] == coin]; H = [[r for r in R if r["day"] <= "2026-12-08"], [r for r in R if r["day"] > "2026-12-08"]]; tab = {}
        bo = [np.mean([r[b] for r in R if r[b] is not None]) for b in ("brier_own", "brier_mid")]
        print(f"\n{coin}: {len(H[0])} + {len(H[1])} markets | error of the guess (lower = better): own {bo[0]:.4f}, market {bo[1]:.4f}\n  e  L  fair | first half $ c/contract | second half $ c/contract (90% range) p | contracts/market")
        for c in R[0]["cells"]:
            a, b = boot(H[0], c, rng) if H[0] else None, boot(H[1], c, rng) if H[1] else None
            k = np.mean([r["cells"][c]["k"] for r in R]); tab[c] = {"fit": a, "check": b, "contracts": k}
            print("  " + c.replace("|", "  "), "|", f"{a[0]:9.2f} {a[1]:6.2f}" if a else "-", "|", f"{b[0]:9.2f} {b[1]:6.2f} ({b[2][0]:.1f} to {b[2][1]:.1f}) p {b[3]:.3f}" if b else "-", "|", round(k))
        out["coins"][coin] = {"n": [len(H[0]), len(H[1])], "brier": bo, "cells": tab}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=0, default=float)


if __name__ == "__main__":
    main()
