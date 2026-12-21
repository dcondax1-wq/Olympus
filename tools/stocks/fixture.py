"""A small, deterministic, SYNTHETIC market for tests and for running the pipeline before real prices arrive.
Not real data: results on it are never published as evidence (status stays "pending_prices").
A slow-moving drift per stock is planted so momentum has something to find (the tests check the engine finds it)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from tools.stocks.signals import Data


def make(n=40, start="2009-01-02", end="2026-12-18", seed=7) -> Data:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    T = len(idx)
    mkt = rng.normal(0.0004, 0.011, T)
    tick = [f"T{i:02d}" for i in range(n)]
    px, raw, hi, lo, facts, subs, ciks = {}, {}, {}, {}, {}, {}, {}
    drift = np.zeros((T, n))
    mu = rng.normal(0, 0.0006, n)
    for t in range(T):                                  # AR(1) drift: persistent -> momentum is real here
        mu = 0.997 * mu + rng.normal(0, 0.00004, n)
        drift[t] = mu
    beta = rng.uniform(0.6, 1.4, n)
    for j, t in enumerate(tick):
        r = beta[j] * mkt + drift[:, j] + rng.normal(0, 0.015, T)
        p = 50 * np.exp(np.cumsum(r))
        px[t] = p
        raw[t] = p
        hi[t] = p * (1 + np.abs(rng.normal(0, 0.006, T)))
        lo[t] = p * (1 - np.abs(rng.normal(0, 0.006, T)))
        cik = 900000 + j
        ciks[t] = cik
        shares = 1e9 * rng.uniform(0.5, 3)
        fx = {"rev": [], "cogs": [], "gp": [], "ni": [], "assets": [], "eps": [], "shares": []}
        er = []
        qends = pd.date_range(start, end, freq="QE")
        base = rng.uniform(5e9, 50e9)
        margin = rng.uniform(0.2, 0.7)
        for k, qe in enumerate(qends):
            qs = (qe - pd.offsets.QuarterBegin(startingMonth=1)).normalize()
            filed = qe + pd.Timedelta(days=35)
            if filed > pd.Timestamp(end):
                break
            rev = base * (1 + 0.01 * k) * rng.uniform(0.95, 1.05)
            gp = rev * margin
            ni = gp * 0.3 * rng.uniform(0.7, 1.3)
            E, S, F = qe.date().isoformat(), qs.date().isoformat(), filed.date().isoformat()
            fx["rev"].append([E, S, rev, F, "10-Q"])
            fx["gp"].append([E, S, gp, F, "10-Q"])
            fx["ni"].append([E, S, ni, F, "10-Q"])
            fx["eps"].append([E, S, round(ni / shares, 2), F, "10-Q"])
            fx["assets"].append([E, None, rev * 6, F, "10-Q"])
            fx["shares"].append([E, None, shares, F, "10-Q"])
            er.append([(qe + pd.Timedelta(days=25)).date().isoformat(), f"fixture-{t}-{k}"])
        facts[t] = fx
        subs[t] = {"er": er, "periodic": []}
    px = pd.DataFrame(px, index=idx)
    spy = pd.Series(100 * np.exp(np.cumsum(mkt)), index=idx)
    qqq = pd.Series(100 * np.exp(np.cumsum(mkt * 1.15 + 0.00005)), index=idx)
    bench = pd.DataFrame({"SPY": spy, "QQQ": qqq})
    ins = []
    for k in range(60):                                 # a few insider clusters
        t = tick[int(rng.integers(0, n))]
        d = idx[int(rng.integers(300, T - 5))]
        for o in range(int(rng.integers(1, 4))):
            ins.append([d, d, ciks[t], f"owner{o}", 1000.0, 50.0, float(rng.uniform(1e5, 5e6)), f"fx-{k}-{o}", 1])
    insiders = pd.DataFrame(ins, columns=["filed", "trans_date", "cik", "owner", "shares", "price", "value", "accn", "officer"])
    return Data(px, pd.DataFrame(raw, index=idx), pd.DataFrame(hi, index=idx), pd.DataFrame(lo, index=idx),
                bench, facts, subs, insiders, ciks)
