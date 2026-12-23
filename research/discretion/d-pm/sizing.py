"""d-pm part 3: risk per strategy like a PM (PREREG part 3), fitted to MFFU's rules. Research only, nothing live.

    python -X utf8 research/discretion/d-pm/sizing.py [--paths 1000]     -> sizing.json (+ printed table)

Variants (PREREG, fixed before running): FLAT, VOL (vol target sigma_tgt = MLL/8 a day), KELLY (0.25 x Kelly, capped 0.25-2x),
BOOK-FLAT and BOOK-RB (risk parity scaled to sigma_tgt, capped by each member's KELLY and 2x) for ALL6 and PAIR (ATLAS + IBX).
Multipliers use only days BEFORE the trade (trailing 250 trading days, >= 60). Sized days are built in real time, then
block-bootstrapped (5 days, seed 7) inside each pool. MFFU = s-funded's corrected sim (P0).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import streams as S  # noqa: E402

WIN, MINW = 250, 60
CAPLO, CAPHI = 0.25, 2.0
POOLS = {"2021-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "Jul1-Oct16": ("2026-07-01", "2026-10-16"), "2026": ("2026-01-01", "2026-12-17")}
SINGLE = ["ATLAS", "IBX", "A-", "RG", "PBIB", "PBOD"]
BOOKS = {"ALL6": SINGLE, "PAIR": ["ATLAS", "IBX"]}
STRESS = ["ATLAS-R", "ATLAS-6T", "IBX-R", "IBX-6T"]
SIX_MONTHS = 126
SIG_TGT_250 = 125.0          # MLL/8 on a 25K in $250-risk units (the 50K's $250 at $500 base is the same ratio)
MLL_250 = 1000.0


# ------------------------------------------------------------------------------------------------ stress streams
def stress_rows(name):
    if name.startswith("ATLAS"):
        import json as J
        adj = J.load(open(os.path.join(HERE, "atlas_adj.json")))
        R = J.load(open(os.path.join(S.ROOT, "research", "anatomy", "trades_atlas.json")))
        kind = {int(r[R["cols"].index("entry_t")]): str(r[R["cols"].index("exit")]).upper() for r in R["rows"]}
        A = J.load(open(os.path.join(S.FOUNDRY, "s-book", "atlas_refresh", "atlas.json")))
        kind.update({int(x["entry_t"]): str(x["exit_kind"]).upper() for x in A["trades"]})
        out = []
        for r in S.load("ATLAS"):
            dp = float(adj.get(str(int(r["entry_t"])), 0.0))
            if name == "ATLAS-6T":
                dp -= 5 * 0.25 + (0.0 if kind.get(int(r["entry_t"])) == "TARGET" else 5 * 0.25)
            out.append(dict(r, r=r["r"] + dp / r["pts"]))
        return out
    t = pd.read_csv(os.path.join(HERE, "ibx_real_trades.csv"))
    out = []
    for d, e, x, u, q, rp, why in zip(t.day, t.entry_t, t.exit_t, t.usd, t.qty, t.risk_pts, t.reason):
        r = float(u) / (float(q) * float(rp) * 2.0)
        if name == "IBX-6T":
            r -= (5 * 0.25 + (0.0 if why == "TARGET" else 5 * 0.25)) / float(rp)
        out.append({"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": r, "pts": float(rp), "mae_r": None})
    base = {int(r["entry_t"]): r["mae_r"] for r in S.load("IBX")}
    for r in out:
        r["mae_r"] = base.get(r["entry_t"])
    return [r for r in out if S.START <= r["day"] <= S.END]


def rows_of(name):
    return stress_rows(name) if name in STRESS else S.load(name)


# ------------------------------------------------------------------------------------------------ multipliers
def trailing(daily: pd.DataFrame):
    """per day: trailing mean / std (prior days only) per column and the trailing covariance (for books)"""
    X = daily.to_numpy()
    n, k = X.shape
    mu = np.full((n, k), np.nan)
    sd = np.full((n, k), np.nan)
    cov = [None] * n
    for i in range(n):
        a = max(0, i - WIN)
        if i - a < MINW:
            continue
        W = X[a:i]
        mu[i] = W.mean(axis=0)
        sd[i] = W.std(axis=0, ddof=1)
        cov[i] = np.cov(W.T, ddof=1) if k > 1 else None
    return mu, sd, cov


def mult_single(kind, mu, sd):
    if kind == "FLAT" or not np.isfinite(sd) or sd <= 0:
        return 1.0
    if kind == "VOL":
        return float(np.clip(SIG_TGT_250 / sd, CAPLO, CAPHI))
    if kind == "KELLY":
        if mu <= 0:
            return CAPLO
        return float(np.clip(0.25 * MLL_250 * mu / sd ** 2, CAPLO, CAPHI))
    raise KeyError(kind)


def multipliers(names, kind, cal):
    """{name: np.array(len(cal))} multiplier per day"""
    daily = pd.DataFrame({n: S.usd_daily(rows_of(n), cal) for n in names})
    mu, sd, cov = trailing(daily)
    out = {n: np.ones(len(cal)) for n in names}
    if kind in ("FLAT", "BOOK-FLAT"):
        return out
    for i in range(len(cal)):
        if kind in ("VOL", "KELLY"):
            for j, n in enumerate(names):
                out[n][i] = mult_single(kind, mu[i, j], sd[i, j]) if np.isfinite(sd[i, j]) else 1.0
        elif kind == "BOOK-RB":
            if cov[i] is None or not np.all(np.isfinite(sd[i])) or np.any(sd[i] <= 0):
                continue
            w = 1.0 / sd[i]
            w = w / w.sum()
            sb = math.sqrt(float(w @ cov[i] @ w))
            k = SIG_TGT_250 / sb if sb > 0 else 1.0
            for j, n in enumerate(names):
                kel = mult_single("KELLY", mu[i, j], sd[i, j])
                out[n][i] = float(np.clip(k * w[j], 0.1, min(CAPHI, kel)))
    return out


def sized_days(names, kind, cal, base, cap):
    """per day (calendar order): list of (pnl, mae, mfe, q) in entry order, and the average risk $ a trade"""
    M = multipliers(names, kind, cal)
    pos = {d: i for i, d in enumerate(cal)}
    allr = []
    for n in names:
        for r in rows_of(n):
            allr.append((r["entry_t"], n, r))
    allr.sort(key=lambda x: x[0])
    by, risks = {}, []
    for _, n, r in allr:
        i = pos[r["day"]]
        risk = base * M[n][i]
        q = max(1, min(cap, math.floor(risk / (r["pts"] * 2.0))))
        u = q * r["pts"] * 2.0
        p = r["r"] * u
        mae = (r["mae_r"] if r.get("mae_r") is not None else min(r["r"], S.MAE_DEFAULT)) * u
        by.setdefault(r["day"], []).append((p, min(mae, 0.0), max(p, 0.0), q))
        risks.append(u)
    mavg = {n: round(float(np.mean(M[n])), 3) for n in names}
    return [by.get(d, []) for d in cal], float(np.mean(risks)), mavg


# ------------------------------------------------------------------------------------------------ MFFU
def business(D, rng, F, ev, fu):
    """one seat, 126 sessions, a new eval after every blow-up / after the funded account closes; owner $ net of fees"""
    it = (D[i] for i in F.SP.boot_idx(len(D), SIX_MONTHS + 5, rng))
    fees, owner, blow, paid = ev.price, 0.0, 0, False
    a, f, t = F.mk(ev, "P0"), None, 0
    while t < SIX_MONTHS:
        day = next(it)
        t += 1
        if f is None:
            a.day(day)
            if a.blown:
                blow += 1
                fees += ev.price
                a = F.mk(ev, "P0")
            elif a.passed():
                f = F.mk(fu, "P0")
                next(it)
                t += 1                                   # activation day (as run_chain)
        else:
            f.day(day)
            if f.blown:
                blow += 1
                fees += ev.price
                f, a = None, F.mk(ev, "P0")
                continue
            amt = f.payout()
            if amt:
                owner += amt * fu.split
                paid = True
            if f.done:
                fees += ev.price
                f, a = None, F.mk(ev, "P0")
    return owner - fees, blow, paid


def cell(args):
    label, names, kind, pool, paths = args
    F = S.funded()
    cal = S.calendar()
    a, z = POOLS[pool]
    res = {}
    for acc in ("B50", "B25", "R25", "F25"):
        ev, fu, base = F.ACCTS[acc]
        cap = (ev or fu).micros
        Dall, avg_risk, mavg = sized_days(names, kind, cal, base, cap)
        D = [x for x, d in zip(Dall, cal) if a <= d <= z]
        rng = np.random.default_rng(F.SEED)
        o = [F.run_chain((D[i] for i in F.SP.boot_idx(len(D), F.EVAL_DAYS + F.FUND_DAYS + 2, rng)), ev, fu, "P0")
             for _ in range(paths)]
        fp = [x["first_pay_day"] for x in o if x["first_pay_day"] is not None]
        r = {"avg_risk": round(avg_risk, 0), "mult_avg": mavg,
             "eval_pass": None if ev is None else round(float(np.mean([x["passed"] for x in o])), 3),
             "first_payout": round(len(fp) / paths, 3), "first_payout_days": float(np.median(fp)) if fp else None,
             "blown_before_payout": round(float(np.mean([x["blown_first"] for x in o])), 3)}
        if ev is not None and acc in ("B50", "B25", "R25"):
            rng2 = np.random.default_rng(F.SEED + 1)
            b = [business(D, rng2, F, ev, fu) for _ in range(paths)]
            r["biz_usd_month"] = round(float(np.mean([x[0] for x in b])) / 6.0, 0)
            r["biz_blowups_6m"] = round(float(np.mean([x[1] for x in b])), 2)
            r["biz_p_paid"] = round(float(np.mean([x[2] for x in b])), 3)
            r["biz_p_loss"] = round(float(np.mean([x[0] < 0 for x in b])), 3)
        res[acc] = r
    return (label, kind, pool), res


def jobs(paths):
    J = []
    for pool in POOLS:
        for n in SINGLE:
            for kind in ("FLAT", "VOL", "KELLY"):
                J.append((n, [n], kind, pool, paths))
        for b, mem in BOOKS.items():
            for kind in ("BOOK-FLAT", "BOOK-RB"):
                J.append((b, mem, kind, pool, paths))
        for n in STRESS:
            J.append((n, [n], "FLAT", pool, paths))
            J.append((n, [n], "KELLY", pool, paths))
    return J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=1000)
    ap.add_argument("--only", default=None, help="label filter for a quick look")
    a = ap.parse_args()
    J = [j for j in jobs(a.paths) if a.only is None or j[0] == a.only]
    with ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(cell, J))
    out = {"paths": a.paths, "variants_tested": len({(k[0], k[1]) for k in res}), "cells": {"|".join(k): v for k, v in res.items()}}
    json.dump(out, open(os.path.join(HERE, "sizing.json" if a.only is None else f"sizing_{a.only}.json"), "w"), indent=1)
    for (lab, kind, pool), v in sorted(res.items()):
        print(f"{lab:9s} {kind:9s} {pool:10s} " + " ".join(
            f"{acc}: pay {x['first_payout']:.0%} blow {x['blown_before_payout']:.0%} risk ${x['avg_risk']:.0f}"
            + (f" biz ${x['biz_usd_month']:.0f}/mo b{x['biz_blowups_6m']}" if 'biz_usd_month' in x else "") for acc, x in v.items()))


if __name__ == "__main__":
    main()
