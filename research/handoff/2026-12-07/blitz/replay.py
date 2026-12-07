"""BLITZ: is it worth graduating at all? (helper night-blitz2, 2026-12-07). PAPER RESEARCH ONLY; nothing live is read or written.

Replays today's BLITZ rule over ALL history the repo has, costs in ($1.90 a micro + 1 tick on every market / stop fill), and
scores the old and the new graduation gates (engine/blitz_grad g1 / g2 / g3) on it.
  2026 (Jan 2 .. Dec 3, NQ 1m): engine/blitz.backtest = the live Engine's rule (tests/test_blitz holds it to the research 330/330)
  2021-25 (NQ 5m, no 1m before 2026): tools/scalp_na_lib.run (the research library; parity 2,304 / 2,304 with blitz25k_lib)
  cross-check: scalp_na_lib on the 2026 1m bars must give the same trades as engine/blitz.backtest.

Money at 1 micro (BLITZ's real size: its stop is 60-200 points, so "$150 a trade" is 1 micro almost every trade) and per R.

    python -X utf8 research/handoff/2026-12-07/blitz/replay.py   -> replay.json next to this file (~1-2 min)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)

from tools import scalp_mo_lib as SM  # noqa: E402

SM.CACHE = os.path.join(HERE, "_cache")          # bars pickles out of the repo's research/runs
from tools import scalp_na_lib as N  # noqa: E402

N.lit_trades = lambda: {}     # LIT columns are info-only features, never used by the standalone rule (as night-2026-11-30)
N.lit_armed = lambda: {}
from engine import blitz as BZ  # noqa: E402
from engine import blitz_grad as G  # noqa: E402

TICK, PV, COMM = 0.25, 2.0, 1.90
MLL = {"Builder / Rapid 25K": 1000.0, "Builder / Rapid 50K": 2000.0}
SPANS = {"2026 H1 (Jan-Jun)": ("2026-01-01", "2026-06-30", 1), "2026 H2 (Jul-Dec 3)": ("2026-07-01", "2026-12-31", 1),
         "2021-25 (5m)": ("2021-11-01", "2025-12-31", 5)}
YEARS = {str(y): (f"{y}-01-01", f"{y}-12-31", 5 if y < 2026 else 1) for y in (2022, 2023, 2024, 2025, 2026)}
RNG = np.random.default_rng(7)


def norm(T, tf):
    out = []
    for t in T:
        risk_pts = float(t["risk_pts"])
        rpm = (risk_pts + TICK) * PV + COMM                      # $ at risk for 1 micro (stop fill 1 tick worse + commission)
        pnl = float(t["pts"]) * PV - COMM                        # 1 micro, costs in (fills already carry the tick)
        out.append({"day": str(t["day"]), "entry_t": int(t["entry_t"]), "dir": int(t["dir"]), "risk_pts": risk_pts, "rpm": rpm,
                    "pnl1": pnl, "R": pnl / rpm, "Rs": (pnl - 2 * TICK * PV) / rpm, "kind": t.get("exit_kind"), "tf": tf})
    return out


def sessions(B, a, b):
    return [str(d) for i, d in enumerate(B["dates"]) if a <= str(d) <= b and B["flat_of_day"][i] >= 0]


def dd(x):
    eq = np.cumsum(x)
    return float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(x) else 0.0


def pf(x):
    x = np.asarray(x, float)
    gl = -x[x < 0].sum()
    return float(x[x > 0].sum() / gl) if gl else 99.0


def day_groups(T):
    d = collections.OrderedDict()
    for t in T:
        d.setdefault(t["day"], []).append(t)
    return list(d.values())


def boot_pf_lb(T, key="Rs", n=2000, q=0.05):
    """Day-block bootstrap of PF on per-trade values: the q quantile (lower bound)."""
    g = [np.array([t[key] for t in x]) for x in day_groups(T)]
    if len(g) < 5:
        return None
    idx = RNG.integers(len(g), size=(n, len(g)))
    out = []
    for row in idx:
        out.append(pf(np.concatenate([g[i] for i in row])))
    return round(float(np.quantile(out, q)), 2)


def stats(T, S):
    if not T:
        return {"n": 0}
    p = np.array([t["pnl1"] for t in T])
    ps = p - 2 * TICK * PV
    daily = collections.defaultdict(float)
    for t in T:
        daily[t["day"]] += t["pnl1"]
    nS = len(S)
    R = np.array([t["R"] for t in T])
    return {"n": len(T), "per_week": round(len(T) / (nS / 5), 1), "win_pct": round(100 * float((p > 0).mean()), 1),
            "pf": round(pf(p), 2), "pf_plus1tick": round(pf(ps), 2), "pf_lb90_plus1tick": boot_pf_lb(T),
            "mean_R": round(float(R.mean()), 3), "sd_R": round(float(R.std(ddof=1)), 3),
            "t_stat": round(float(R.mean() / (R.std(ddof=1) / np.sqrt(len(R)))), 2),
            "net_1micro": round(float(p.sum())), "per_month_1micro": round(float(p.sum()) / (nS / 21)),
            "max_dd_1micro": round(dd(p)), "worst_day_1micro": round(min(daily.values())), "best_day_1micro": round(max(daily.values())),
            "median_risk_1micro": round(float(np.median([t["rpm"] for t in T]))), "days_traded_pct": round(100 * len(daily) / nS, 1)}


def account_fit(T, S, months=3, sims=4000):
    """At 1 micro: chance the trailing drawdown from any start passes the max loss within `months` (day-block resampled
    from the span's own sessions, untraded days = $0), and the 95th percentile of that drawdown."""
    daily = collections.defaultdict(float)
    for t in T:
        daily[t["day"]] += t["pnl1"]
    days = np.array([daily.get(d, 0.0) for d in S])
    k = int(round(21 * months))
    paths = days[RNG.integers(len(days), size=(sims, k))]
    eq = np.cumsum(paths, axis=1)
    worst = (eq - np.maximum.accumulate(np.maximum(eq, 0.0), axis=1)).min(axis=1)     # trailing from the start balance
    out = {"dd95_3mo_1micro": round(float(-np.quantile(worst, 0.05)))}
    for nm, m in MLL.items():
        out[f"breach_{nm}"] = round(100 * float((worst <= -m).mean()), 1)
    return out


def gate_replay(pool_T, sims=500, shift=0.0):
    """Graduate / shelve / still collecting % for g1 / g2 / g3 on streams resampled by trading day from pool_T (R shifted).
    g3 is scored twice: on a 25K ($1,000 max loss) and a 50K ($2,000), with the forward stream = its model (perfect plumbing) and
    the proof-protocol prerequisite assumed met, so the numbers show the STATISTICAL part; "g3 edge" = its edge test alone."""
    g = [[{**t, "R": t["R"] - shift, "Rs": t["Rs"] - shift} for t in x] for x in day_groups(pool_T)]
    rng = np.random.default_rng(11)
    res = collections.defaultdict(collections.Counter)
    G.GATE3["boots"] = 400
    for s in range(sims):
        rows, k = [], 0
        d0 = dt.date(2027, 1, 4)
        while len(rows) < 170:
            for t in g[rng.integers(len(g))]:
                rows.append({"id": f"B|{len(rows)}", "day": (d0 + dt.timedelta(days=k)).isoformat(), "status": "closed", "filled": 1,
                             "pnl": round(t["R"] * t["rpm"], 2), "R": round(t["R"], 4), "entry_t": 1_800_000_000 + len(rows) * 60,
                             "fill_px": 20000.0, "stop": 20000.0 - t["risk_pts"], "d": 1, "slip_in": 0.0, "slip_out": 0.0,
                             "p_r": round(t["R"], 4)})
            k += 1
        model = [{"day": x["day"], "entry_t": x["entry_t"], "exit_kind": "time", "r": x["R"]} for x in rows]
        st = "collecting"
        for n in range(G.SHELVE["slip_first"], len(rows) + 1):          # g1 is checked after every trade (as the code)
            v = G.verdict(G.stats(rows[:n]))["state"]
            if v != "collecting":
                st = v
                break
        res["g1 (old, 40 trades)"][st] += 1
        res["g2 (2-look)"][G.verdict_g2([x["R"] for x in rows], 0.0)["state"]] += 1
        for nm, mll in (("25K", 1000.0), ("50K", 2000.0)):
            v = G.verdict_g3(rows, model=model, slip=0.0, cfg={"grad_mll": mll}, backtest_ok=True, seed=s)
            res[f"g3 sound, {nm}"][v["state"]] += 1
            if nm == "25K":
                res["g3 edge test alone"]["edge" if (v["state"] == "graduated" or "edge passed" in v["why"]) else v["state"]] += 1
    return {r: {k: round(100 * v / sims, 1) for k, v in c.items()} for r, c in res.items()}


def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    df1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    T1 = norm(BZ.backtest(df1), 1)
    B1, B5 = N.bars(1), N.bars(5)
    def filtered(B):                                         # the day filter: yesterday's RTH range >= 0.8 x its 14-day mean
        F = N.signals(B, 1.0, 30, (630, 930), 1.5)
        return N.run(B, None, np.nan_to_num(F["prng_ratio"], nan=0.0) >= 0.8, F)
    T1lib = filtered(B1)
    T5 = norm(filtered(B5), 5)
    same = len({t["entry_t"] for t in T1} & {int(t["entry_t"]) for t in T1lib})
    say(f"2026 1m engine {len(T1)} trades, library {len(T1lib)} (same entries {same}); 2021-25 5m {len(T5)}")
    out = {"made": "2026-12-07", "data": {"NQ_1m": f"{B1['dates'][0]} .. {B1['dates'][-1]}", "NQ_5m": f"{B5['dates'][0]} .. {B5['dates'][-1]}"},
           "parity_1m": {"engine": len(T1), "library": len(T1lib), "same_entries": same}, "spans": {}, "years": {}, "fit": {}}
    BB, TT = {1: B1, 5: B5}, {1: T1, 5: T5}
    for nm, (a, b, tf) in SPANS.items():
        S = sessions(BB[tf], a, b)
        T = [t for t in TT[tf] if a <= t["day"] <= b]
        out["spans"][nm] = stats(T, S)
        out["fit"][nm] = account_fit(T, S)
        say(f"{nm}: {out['spans'][nm]} | {out['fit'][nm]}")
    for nm, (a, b, tf) in YEARS.items():
        S = sessions(BB[tf], a, b)
        T = [t for t in TT[tf] if a <= t["day"] <= b]
        out["years"][nm] = {k: v for k, v in stats(T, S).items() if k in ("n", "pf", "pf_plus1tick", "mean_R", "per_month_1micro", "max_dd_1micro")}
    say(f"years {out['years']}")
    # recent: the forward window so far (lane on since Dec 1) and the last 6 weeks
    out["recent"] = {"since 2026-10-19": stats([t for t in T1 if t["day"] >= "2026-10-19"], sessions(B1, "2026-10-19", "2026-12-31")),
                     "last BLITZ trade day": max(t["day"] for t in T1),
                     "Dec 1-3 trades": sum(1 for t in T1 if t["day"] >= "2026-12-01")}
    # the gates on resampled markets
    P26 = [t for t in T1 if t["day"] >= "2026-01-01"]
    m25 = float(np.mean([t["R"] for t in T5]))
    out["gates"] = {"2026 edge": gate_replay(P26), "2021-25 edge": gate_replay(T5), "no edge (2021-25 demeaned)": gate_replay(T5, shift=m25)}
    say(f"gates {out['gates']}")
    with open(os.path.join(HERE, "replay.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    say("wrote replay.json")


if __name__ == "__main__":
    main()
