"""WAVE 1211 lit-autopsy: the 14 pre-registered skip rules (DESIGN.md), Mode A (engine skip_keys, day stays free, fixed point),
pick on 2026 Jan-Jun, check Jul 1-Oct 16 + Oct 17-Dec 3 + 2021-25, placebo vs random skipping. Paper research only.

    python -X utf8 research/wave1211/lit-autopsy/rules.py   -> rules.json
"""
from __future__ import annotations

import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import autopsy as AU  # noqa: E402  (chdir ROOT, loads the live LIT market)

A, FE = AU.A, AU.FE
from engine.analytics import simulate_eval  # noqa: E402

PER = [("Jan-Jun 2026 (pick)", "2026-01-01", "2026-06-30"), ("Jul 1-Oct 16 (check)", "2026-07-01", "2026-10-16"),
       ("Oct 17-Dec 3 (forward)", "2026-10-17", "2026-12-31"), ("2021-25 (5m ref)", "2021-01-01", "2025-12-31"),
       ("12 months Dec 2025-Dec 3 2026", "2025-12-01", "2026-12-31")]
OOS = ("2026-07-01", "2026-12-31")
P25 = {"start": 25000, "target": 1500, "mll": 1000, "lock_above": 100, "min_days_eval": 1}
P50 = {"start": 50000, "target": 3000, "mll": 2000, "lock_above": 100, "min_days_eval": 1}
N_VAR = 14
ALPHA = 0.05 / N_VAR


def side(t):
    return 1 if t["dir"] > 0 else -1


RULES = {
    "S1": lambda f, d: f["news_tier1_within_30m"],
    "S2a": lambda f, d: f["htf_trend_1h"] == -d,
    "S2b": lambda f, d: f["htf_trend_1d"] == -d,
    "S2c": lambda f, d: f["htf_trend_1h"] == -d and f["htf_trend_1d"] == -d,
    "S3a": lambda f, d: f["room_to_next_level_R"] < 0.75,
    "S3b": lambda f, d: f["room_to_next_level_R"] < 1.5,
    "S4a": lambda f, d: f["stop_vs_atr"] < 0.75,
    "S4b": lambda f, d: f["stop_vs_atr"] < 1.25,
    "S5a": lambda f, d: f["mins"] > 45,
    "S5b": lambda f, d: f["mins"] > 90,
    "S6": lambda f, d: f["adx14_5m"] < 18 and f["atr_pct_60"] is not None and f["atr_pct_60"] < 0.33,
    "S7": lambda f, d: f["ema_stack_5m"] == -d,
    "S8": lambda f, d: np.sign(f["macd_hist_15m"]) == -d,
    "S9": lambda f, d: f["ema50_1h_side"] == -d and f["ema200_1h_side"] == -d,
}
DESC = {"S1": "tier-1 news within 30 min", "S2a": "against 1h trend", "S2b": "against daily trend", "S2c": "against 1h AND daily",
        "S3a": "next level < 0.75R away", "S3b": "next level < 1.5R away", "S4a": "stop < 0.75x 5m ATR",
        "S4b": "stop < 1.25x 5m ATR", "S5a": "entry > 45 min after the sweep", "S5b": "entry > 90 min after the sweep",
        "S6": "chop: ADX < 18 and ATR in the bottom third", "S7": "5m EMA 9/21/50 stacked against", "S8": "15m MACD histogram against",
        "S9": "price on the wrong side of the 1h EMA50 and EMA200"}

_FC = {}


def fe(C, t):
    k = (t["day"], int(t["i"]), int(t["dir"]))
    if k not in _FC:
        f = C.feats(t)
        f["mins"] = (int(t["entry_t"]) - int(A.M.t[t["ext_i"]])) / 60
        _FC[k] = f
    return _FC[k]


def run_rule(C, rule):
    skip = set()
    for _ in range(8):
        T, _s = A.run({**A.P_L1, "skip_keys": [list(x) for x in sorted(skip)]})
        new = {(t["day"], int(t["i"]), int(t["dir"])) for t in T if rule(fe(C, t), side(t))}
        if not new - skip:
            return T, skip
        skip |= new
    return T, skip


def days_arr(T, a, z):
    ss = [d for d in A.SESS if a <= d <= z]
    pn = {d: 0.0 for d in ss}
    lo = {d: 0.0 for d in ss}
    for t in T:
        if t["day"] in pn:
            lo[t["day"]] = min(lo[t["day"]], pn[t["day"]] + float(t["low"]))
            pn[t["day"]] += float(t["pnl"])
    return ss, [pn[d] for d in ss], [lo[d] for d in ss]


def ev(T, a, z):
    """Fresh eval started on every session of [a, z], run forward over all later sessions (max 30)."""
    ss, pn, lo = days_arr(T, "2021-01-01", "2026-12-31")
    starts = [k for k, d in enumerate(ss) if a <= d <= z]
    o = {}
    for nm, plan, m in (("25K", P25, 0.5), ("50K", P50, 1.0)):
        res = [simulate_eval([x * m for x in pn[k:k + 30]], plan, [x * m for x in lo[k:k + 30]]) for k in starts]
        n = len(res) or 1
        pas = [r["days"] for r in res if r["result"] == "PASS"]
        o[nm] = {"pass10": round(100 * sum(1 for r in res if r["result"] == "PASS" and r["days"] <= 10) / n, 1),
                 "fail10": round(100 * sum(1 for r in res if r["result"] == "FAIL" and r["days"] <= 10) / n, 1),
                 "pass30": round(100 * len(pas) / n, 1),
                 "fail30": round(100 * sum(1 for r in res if r["result"] == "FAIL") / n, 1),
                 "med_days_pass": float(np.median(pas)) if pas else None}
    return o


def stats(T, a, z, with_eval=True):
    ss, pn, lo = days_arr(T, a, z)
    TT = [t for t in T if a <= t["day"] <= z]
    w = [t["pnl"] for t in TT if t["pnl"] > 0]
    l_ = [t["pnl"] for t in TT if t["pnl"] < 0]
    eq, peak, dd = 0.0, 0.0, 0.0
    for p, lw in zip(pn, lo):
        dd = min(dd, eq + lw - peak)
        eq += p
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    net = sum(t["pnl"] for t in TT)
    o = {"trades": len(TT), "trades_week": round(len(TT) / max(len(ss) / 5, 1e-9), 2),
         "win_pct": round(100 * len(w) / max(len(TT), 1), 1), "pf": round(sum(w) / max(-sum(l_), 1e-9), 2),
         "net": round(net), "usd_month": round(net / max(len(ss) / 21, 1e-9)), "max_dd": round(dd)}
    if with_eval:
        o["eval"] = ev(T, a, z)
    return o


def placebo(T0, rule_C, a, z, C, seed=11, n=5000):
    """Mode B: remove the base trades the rule flags in [a, z] vs removing the same number at random."""
    TT = [t for t in T0 if a <= t["day"] <= z]
    flag = [bool(rule_C(fe(C, t), side(t))) for t in TT]
    k = sum(flag)
    if k == 0 or k == len(TT):
        return {"removed": k, "delta": 0.0, "p": None}
    pn = np.array([t["pnl"] for t in TT])
    d_rule = -float(pn[np.array(flag)].sum())
    rng = random.Random(seed)
    idx = list(range(len(TT)))
    ge = sum(1 for _ in range(n) if -float(pn[rng.sample(idx, k)].sum()) >= d_rule)
    return {"removed": k, "delta": round(d_rule), "p": round((ge + 1) / (n + 1), 4)}


def main():
    C = FE.Ctx()
    T0, _ = A.run(A.P_L1)
    base = {nm: stats(T0, a, z) for nm, a, z in PER}
    out = {"base": base, "variants": {}, "alpha": ALPHA, "n_variants": N_VAR}
    print("base", json.dumps({k: (v["trades"], v["pf"], v["net"]) for k, v in base.items()}), flush=True)
    for vid, rule in RULES.items():
        T, skip = run_rule(C, rule)
        st = {nm: stats(T, a, z) for nm, a, z in PER}
        dl = {nm: st[nm]["net"] - base[nm]["net"] for nm, _a, _z in PER}
        dpm = {nm: st[nm]["usd_month"] - base[nm]["usd_month"] for nm, _a, _z in PER}
        cand = dl[PER[0][0]] > 0 and st[PER[0][0]]["pf"] > base[PER[0][0]]["pf"]
        pl = placebo(T0, rule, *OOS, C)
        passed = (cand and dl[PER[1][0]] > 0 and dl[PER[2][0]] >= 0 and dpm[PER[3][0]] >= 0
                  and pl["p"] is not None and pl["p"] < ALPHA and pl["delta"] > 0)
        out["variants"][vid] = {"rule": DESC[vid], "skipped_setups": len(skip), "stats": st, "delta_net": dl,
                                "delta_usd_month": dpm, "candidate_on_jan_jun": cand, "placebo_oos": pl,
                                "verdict": "PASS" if passed else "REJECT"}
        print(vid, DESC[vid], "skips", len(skip), "dNet", dl, "cand", cand, "placebo", pl,
              "->", out["variants"][vid]["verdict"], flush=True)
    json.dump(out, open(os.path.join(HERE, "rules.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
