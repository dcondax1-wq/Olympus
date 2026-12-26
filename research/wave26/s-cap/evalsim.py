"""s-cap's own prop-account simulator (separate from the lanes'), to check their $ and odds. MFFU Builder rules, docs/ACCOUNT_RULES.md.

    python -X utf8 research/wave26/s-cap/evalsim.py       # ATLAS on a Builder 25K, 1 to 5 micros, three markets

Daily results are drawn in blocks of 5 trading days. The floor trails the best CLOSE and locks at start + $100; the day's soft loss
limit caps a red day. Days are closed results only: a dip inside the day that would have failed the account is not seen, so real odds are a
little WORSE than these. Funded: first payout at $1,350 ($250 out), then $1,000 at $2,100, 5 payouts at most, 80% to him.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

import audit as A

PLANS = {"Builder 25K": dict(fee=63.0, target=1500.0, dd=1000.0, dll=600.0, first=(1350.0, 250.0), later=(2100.0, 1000.0)),
         "Builder 50K": dict(fee=91.8, target=3000.0, dd=2000.0, dll=1000.0, first=None, later=None)}


def draw(day_usd, paths, days, block=5, seed=26):
    rng, x = np.random.default_rng(seed), np.asarray(day_usd, float)
    st = rng.integers(0, len(x), (paths, -(-days // block)))
    return x[((st[:, :, None] + np.arange(block)).reshape(paths, -1) % len(x))][:, :days]


def evaluate(X, p):
    """pass / fail / open share and median days to pass."""
    n, D = X.shape
    bal, peak, done, when = np.zeros(n), np.zeros(n), np.zeros(n, int), np.zeros(n, int)
    for k in range(D):
        live = done == 0
        bal[live] += np.maximum(X[live, k], -p["dll"])
        floor = np.minimum(peak - p["dd"], 100.0)
        done[live & (bal <= floor)], when[live & (bal <= floor)] = -1, k + 1
        won = live & (done == 0) & (bal >= p["target"])
        done[won], when[won] = 1, k + 1
        peak = np.maximum(peak, bal)
    return done, when


def funded(X, p):
    """$ to him per funded account, and the share that ever gets paid."""
    n, D = X.shape
    bal, peak, alive, cnt, paid = np.zeros(n), np.zeros(n), np.ones(n, bool), np.zeros(n, int), np.zeros(n)
    best, cyc = np.zeros(n), np.zeros(n)
    for k in range(D):
        x = np.where(alive, np.maximum(X[:, k], -p["dll"]), 0.0)
        bal, cyc, best = bal + x, cyc + x, np.maximum(best, x)
        alive &= bal > np.minimum(peak - p["dd"], 100.0)
        peak = np.maximum(peak, bal)
        need = np.where(cnt == 0, p["first"][0], p["later"][0])
        ask = np.where(cnt == 0, p["first"][1], p["later"][1])
        ok = alive & (cnt < 5) & (bal >= need) & (best <= 0.5 * cyc)
        bal, paid, cnt = bal - ask * ok, paid + 0.8 * ask * ok, cnt + ok
        best, cyc = np.where(ok, 0.0, best), np.where(ok, 0.0, cyc)
        alive &= cnt < 5
    return paid, cnt


def main():
    L = pd.read_csv(os.path.join(A.ROOT, "research", "handoff", "2026-10-25", "ATLAS_TRADE_LEDGER.csv"))
    L = L[L["book"] == "ALONE_USD500"].copy()
    L["day"], L["u"] = pd.to_datetime(L["day"]), L["pnl"] / L["qty"]
    out, p = [], PLANS["Builder 25K"]
    for name, a, z in [("2021-25", "2021-10-19", "2025-12-31"), ("2026", "2026-01-01", "2026-10-13"), ("all years", "2021-10-19", "2026-10-13")]:
        d = L.groupby("day")["u"].sum().reindex(pd.bdate_range(a, z), fill_value=0.0).to_numpy()
        for q in (1, 2, 3, 5):
            X = draw(d * q, 10000, 250)
            done, when = evaluate(X, p)
            paid, cnt = funded(draw(d * q, 10000, 250, seed=27), p)
            ps = float((done == 1).mean())
            out.append({"days_from": name, "micros": q, "pass%": round(100 * ps, 1), "fail%": round(100 * float((done == -1).mean()), 1),
                        "days_to_pass": int(np.median(when[done == 1])) if ps else None, "funded_ever_paid%": round(100 * float((cnt > 0).mean()), 1),
                        "usd_per_funded": round(float(paid.mean())), "usd_per_eval_after_fee": round(ps * float(paid.mean()) - p["fee"])})
    json.dump(out, open(os.path.join(A.HERE, "evalsim.json"), "w"), indent=1)
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    main()
