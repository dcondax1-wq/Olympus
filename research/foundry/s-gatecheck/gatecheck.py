"""Gate check (lane s-gatecheck, night 12-23, research only): can the foundry gauntlet see a real edge at all?

    python -X utf8 research/foundry/s-gatecheck/universe.py         (once: exact outcome table on real NQ / ES 5m bars)
    python -X utf8 research/foundry/s-gatecheck/gatecheck.py [--reps 300] [--seed 1]   -> sims.csv.gz, power.json

How (see GATE_PREREG.md):
  * A "strategy" trades k = 1 / 3 / 10 times a week on real 15-minute slots of real NQ days (random slots; 1 or 2 a day).
  * A KNOWN edge is planted in the side: with probability q the trade takes the side that really won on that bar, else a coin
    flip. q is solved so the TRUE profit factor over the whole 2021-10..2026-12 universe (after costs) is 1.00 / 1.10 / 1.20 /
    1.30 / 1.50. q = 0 is a pure random-entry strategy (true PF ~0.93 after costs).
  * ES copy: same k and q on real ES slots. Neighbours: the same trades and sides at stop 1.2x / 1.8x ATR (the strategy: 1.5x).
  * Every gauntlet rule of tools/foundry/run.py is applied exactly: 4 periods net > 0 and PF >= 1.15; placebo side and time
    (n = 200, p = (1 + #null >= actual) / 201, harness.placebo's rules) Holm-adjusted together with the REAL wave's 125 / 124
    p values (research/foundry/leaderboard.json); deflated Sharpe on the daily series with n = 1405 (the wave total) >= 0.95;
    ES net 2021-25 > 0; both neighbours net 2021-25 > 0; best month <= 40% of profit.
  * Every raw number is kept per simulated strategy, so any other gate is scored on the same draws (gates.py).
"""
import argparse
import json
import math
import os
import sys
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.foundry.run import holm  # noqa: E402  (the foundry's own Holm)

_N = NormalDist()
PERIODS = [("P1", "2021-10-01", "2025-12-31"), ("P2", "2026-01-01", "2026-06-30"),
           ("P3", "2026-07-01", "2026-10-16"), ("P4", "2026-10-17", "2026-12-17")]
N_WAVE = 1405
N_PLACEBO = 200
TARGET_PF = [1.00, 1.10, 1.20, 1.30, 1.50]
TPW = [1, 3, 10]
B = "1.5"


def load(sym):
    u = pd.read_csv(os.path.join(HERE, f"universe_{sym}.csv.gz"), parse_dates=["day"])
    days = np.array(sorted(u["day"].unique()), dtype="datetime64[ns]")
    di = {pd.Timestamp(d): i for i, d in enumerate(days)}
    u["di"] = u["day"].map(di).astype(int)
    slots = sorted(u["mod"].unique())
    u["si"] = u["mod"].map({m: i for i, m in enumerate(slots)}).astype(int)
    grid = -np.ones((len(days), len(slots)), int)
    grid[u["di"].to_numpy(), u["si"].to_numpy()] = np.arange(len(u))
    ords = pd.DatetimeIndex(days).map(pd.Timestamp.toordinal).to_numpy()
    o2d = -np.ones(ords.max() + 40, int)
    o2d[ords] = np.arange(len(days))
    pid = np.full(len(days), -1)
    for k, (_, a, z) in enumerate(PERIODS):
        pid[(days >= np.datetime64(a)) & (days <= np.datetime64(z))] = k
    mon = pd.DatetimeIndex(days).to_period("M").astype(str).to_numpy()
    return {"u": u, "days": days, "grid": grid, "ords": ords, "o2d": o2d, "pid": pid, "mon": mon,
            "uL": {k: u[f"uL{k}"].to_numpy() for k in ("1.2", "1.5", "1.8")},
            "uS": {k: u[f"uS{k}"].to_numpy() for k in ("1.2", "1.5", "1.8")},
            "risk": u[f"risk{B}"].to_numpy(), "di": u["di"].to_numpy(), "si": u["si"].to_numpy()}


def true_pf(U, q, k=B):
    """Expected PF over the whole universe when the winning side (at the base stop) is taken with prob q + (1-q)/2."""
    L, S = U["uL"][k], U["uS"][k]
    wl = U["uL"][B] >= U["uS"][B]
    w, l = np.where(wl, L, S), np.where(wl, S, L)
    pw = q + (1 - q) / 2
    g = pw * np.clip(w, 0, None) + (1 - pw) * np.clip(l, 0, None)
    ls = pw * np.clip(-w, 0, None) + (1 - pw) * np.clip(-l, 0, None)
    return g.sum() / ls.sum()


def solve_q(U, pf):
    lo, hi = 0.0, 1.0
    if true_pf(U, 0.0) >= pf:
        return 0.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if true_pf(U, m) < pf else (lo, m)
    return (lo + hi) / 2


def pick(U, tpw, rng):
    nd, ns = U["grid"].shape
    rows = []
    if tpw <= 5:
        on = np.flatnonzero(rng.random(nd) < tpw / 5)
        sl = rng.integers(0, ns, len(on))
        rows = U["grid"][on, sl]
    else:
        per = tpw // 5
        for _ in range(1):
            r = np.argsort(rng.random((nd, ns)), axis=1)[:, :per]
            rows = U["grid"][np.repeat(np.arange(nd), per), r.ravel()]
    rows = np.asarray(rows)
    return np.sort(rows[rows >= 0])


def sides(U, rows, q, rng):
    win = np.where(U["uL"][B][rows] >= U["uS"][B][rows], 1, -1)
    rnd = rng.choice([-1, 1], len(rows))
    return np.where(rng.random(len(rows)) < q, win, rnd)


def pnl(U, rows, sd, k=B):
    return np.where(sd == 1, U["uL"][k][rows], U["uS"][k][rows])


def pf_(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return g / l if l > 0 else (np.inf if g > 0 else np.nan)


def placebo_side(U, rows, sd, act, rng):
    rs = rng.choice([-1, 1], (N_PLACEBO, len(rows)))
    null = np.where(rs == 1, U["uL"][B][rows], U["uS"][B][rows]).sum(1)
    # exact null mean / sd of the random-side sum (independent coin per trade): the n -> infinity placebo
    a, b = U["uL"][B][rows], U["uS"][B][rows]
    z = (act - ((a + b) / 2).sum()) / max(1e-9, math.sqrt((((a - b) / 2) ** 2).sum()))
    return (1 + (null >= act).sum()) / (N_PLACEBO + 1), z


def placebo_time(U, rows, sd, act, rng):
    n = len(rows)
    di, si = U["di"][rows], U["si"][rows]
    o = U["ords"][di]
    out = np.tile(rows, (N_PLACEBO, 1))
    todo = np.ones((N_PLACEBO, n), bool)
    for _ in range(12):
        k = rng.integers(1, 21, (N_PLACEBO, n)) * rng.choice([-1, 1], (N_PLACEBO, n))
        oc = o[None, :] + k
        ok = (oc >= 0) & (oc < len(U["o2d"]))
        d2 = np.where(ok, U["o2d"][np.clip(oc, 0, len(U["o2d"]) - 1)], -1)
        r2 = np.where(d2 >= 0, U["grid"][np.clip(d2, 0, None), np.broadcast_to(si, d2.shape)], -1)
        good = todo & (r2 >= 0)
        out[good] = r2[good]
        todo &= ~good
        if not todo.any():
            break
    null = np.where(sd[None, :] == 1, U["uL"][B][out], U["uS"][B][out]).sum(1)
    z = (act - null.mean()) / max(1e-9, null.std(ddof=1))
    return (1 + (null >= act).sum()) / (N_PLACEBO + 1), z


def dsr(daily, n):
    x = np.asarray(daily, float)
    T, sdv = len(x), x.std(ddof=1)
    if sdv == 0:
        return 0.0, 0.0
    sr = x.mean() / sdv
    z = (x - x.mean()) / sdv
    sk, ku = (z ** 3).mean(), (z ** 4).mean()
    g = 0.5772156649
    sr0 = 0.0 if n <= 1 else math.sqrt(1 / T) * ((1 - g) * _N.inv_cdf(1 - 1 / n) + g * _N.inv_cdf(1 - 1 / (n * math.e)))
    den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    return _N.cdf((sr - sr0) * math.sqrt(T - 1) / den), sr


def one(U, E, wave_ps, wave_pt, q, tpw, rng):
    rows = pick(U, tpw, rng)
    sd = sides(U, rows, q, rng)
    x = pnl(U, rows, sd)
    di = U["di"][rows]
    per = U["pid"][di]
    rec = {"trades": len(rows)}
    for k, (nm, _, _) in enumerate(PERIODS):
        y = x[per == k]
        rec[f"{nm}_n"], rec[f"{nm}_net"], rec[f"{nm}_pf"] = len(y), y.sum(), pf_(y) if len(y) else np.nan
    y26 = x[per >= 1]
    rec["Y26_net"], rec["Y26_pf"], rec["Y26_n"] = y26.sum(), pf_(y26), len(y26)
    rec["ALL_pf"], rec["ALL_net"] = pf_(x), x.sum()
    rec["p_side"], rec["z_side"] = placebo_side(U, rows, sd, x.sum(), rng)
    rec["p_time"], rec["z_time"] = placebo_time(U, rows, sd, x.sum(), rng)
    rec["holm_side"] = holm(list(wave_ps) + [rec["p_side"]])[-1]
    rec["holm_time"] = holm(list(wave_pt) + [rec["p_time"]])[-1]
    daily = np.bincount(di, weights=x, minlength=len(U["days"]))
    for n in (1, 11, 128, N_WAVE):
        rec[f"dsr{n}"] = dsr(daily, n)[0]
    rec["sr_ann"] = dsr(daily, 1)[1] * math.sqrt(252)
    # ES copy (same rate, same planted edge, real ES slots)
    re_ = pick(E, tpw, rng)
    se = sides(E, re_, q, rng)
    xe = pnl(E, re_, se)
    pe = E["pid"][E["di"][re_]]
    rec["es_net_2125"], rec["es_n_2125"] = xe[pe == 0].sum(), int((pe == 0).sum())
    rec["es_net_all"], rec["es_pf_all"] = xe.sum(), pf_(xe)
    for k in ("1.2", "1.8"):
        xn = pnl(U, rows, sd, k)
        rec[f"nb{k}_2125"] = xn[per == 0].sum()
        rec[f"nb{k}_all"] = xn.sum()
    tot = x.sum()
    mons = pd.Series(x).groupby(U["mon"][di]).sum()
    rec["month_share"] = float(mons.max() / tot) if tot > 0 else np.nan
    # $ at $250 risk a trade (size follows the stop)
    r250 = x / U["risk"][rows] * 250
    months = (pd.Timestamp("2026-12-17") - pd.Timestamp("2021-10-18")).days / 30.44
    rec["usd_month_250"] = r250.sum() / months
    eq = np.cumsum(r250)
    rec["maxdd_250"] = float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())
    return rec


def foundry_rules(r):
    """The exact tools/foundry/run.py gauntlet (minus prop_fit = numbers shown, and trades/week = shown only)."""
    per = all(r[f"{p}_n"] > 0 and r[f"{p}_net"] > 0 and r[f"{p}_pf"] >= 1.15 for p, _, _ in PERIODS)
    return {"periods": per, "placebo_side": r["holm_side"] < 0.05, "placebo_time": r["holm_time"] < 0.05,
            "dsr": r[f"dsr{N_WAVE}"] >= 0.95, "es": r["es_net_2125"] > 0,
            "neighbours": r["nb1.2_2125"] > 0 and r["nb1.8_2125"] > 0,
            "month_share": (r["month_share"] == r["month_share"]) and r["month_share"] <= 0.40}


def wave_ps():
    lb = json.load(open(os.path.join(ROOT, "research", "foundry", "leaderboard.json"), encoding="utf-8"))
    rows = lb["survivors"] + lb["misses"]
    return ([r["placebo_p_side"] for r in rows if r["placebo_p_side"] is not None],
            [r["placebo_p_time"] for r in rows if r["placebo_p_time"] is not None])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="sims.csv.gz")
    a = ap.parse_args(argv)
    U, E = load("NQ"), load("ES")
    ps, pt = wave_ps()
    rng = np.random.default_rng(a.seed)
    cells = [("random", 0.0)] + [(f"PF{p:.2f}", solve_q(U, p)) for p in TARGET_PF]
    meta = {}
    recs = []
    for name, q in cells:
        meta[name] = {"q": round(q, 4), "true_pf_nq": round(true_pf(U, q), 3), "true_pf_es": round(true_pf(E, q), 3),
                      "true_pf_nb1.2": round(true_pf(U, q, "1.2"), 3), "true_pf_nb1.8": round(true_pf(U, q, "1.8"), 3)}
        for tpw in TPW:
            for i in range(a.reps):
                r = one(U, E, ps, pt, q, tpw, rng)
                r.update({"cell": name, "q": q, "tpw": tpw, "rep": i})
                r.update({f"rule_{k}": v for k, v in foundry_rules(r).items()})
                recs.append(r)
            print(name, meta[name], "tpw", tpw, "done", flush=True)
    df = pd.DataFrame(recs)
    df.to_csv(os.path.join(HERE, a.out), index=False)
    json.dump({"cells": meta, "reps": a.reps, "seed": a.seed, "n_wave": N_WAVE, "m_holm_side": len(ps) + 1,
               "m_holm_time": len(pt) + 1}, open(os.path.join(HERE, "sims_meta.json"), "w"), indent=1)
    print("wrote sims.csv.gz", len(df))


if __name__ == "__main__":
    main()
