"""w1211 of-live: eval speed of POSEIDON's HC / DF on an MFFU Builder eval (DESIGN.md "Eval speed", pre-registered).
Monte Carlo, reporting only (nothing is picked from it). Win prob matched to the PC's full-year PF ($, costs in) at each rule's
53-day risk-point distribution; trade rate from the year (HC 96 / DF 69 trades in ~265 sessions); 2R wins, -1R losses (+ costs);
EOD trailing floor (open losses count: a full stop-out that crosses the floor fails), floor stops trailing at start + $100.
    python -X utf8 research/wave1211/of-live/eval_speed.py <days_dir>
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
from engine import of_candidates as C  # noqa: E402

YEAR = {"HC": {"n": 96, "pf": 1.22, "net": 1973}, "DF": {"n": 69, "pf": 1.44, "net": 1650}}
SESS = 265
COST, PV = C.COST, C.PV
ACCTS = {"25K": (1500.0, 1000.0), "50K": (3000.0, 2000.0)}
SIZES = (100.0, 200.0, 400.0)
PATHS, DAYS = 5000, 60


def qty(risk_pts, usd, maxq=3):                     # = engine/poseidon_eval DEFAULTS max_micros
    l1 = risk_pts * PV + COST
    return 0 if l1 > usd else min(maxq, int(usd // l1))


def p_for_pf(risks, pf):
    """Win prob p with sum over a 1-micro risk mix: PF = p*E[2R$ - c] / ((1-p)*E[R$ + c])."""
    w = np.mean([2 * r * PV - COST for r in risks])
    l = np.mean([r * PV + COST for r in risks])
    return pf * l / (w + pf * l)


def sim(rule_mix, usd, target, dd, rng):
    """rule_mix: list of (rate per session, risks list, p). One trade a day max (first rule that fires)."""
    passed, failed = np.full(PATHS, -1), np.full(PATHS, -1)
    for k in range(PATHS):
        bal, peak = 0.0, 0.0
        floor = -dd
        for day in range(1, DAYS + 1):
            for rate, risks, p in rule_mix:
                if rng.random() < rate:
                    r = float(risks[rng.integers(len(risks))])
                    q = qty(r, usd)
                    if q < 1:
                        break                                  # the day's event, skipped for size
                    if rng.random() < p:
                        bal += q * (2 * r * PV - COST)
                    else:
                        bal -= q * (r * PV + COST)
                    break
            if bal <= floor:
                failed[k] = day
                break
            if bal >= target:
                passed[k] = day
                break
            peak = max(peak, bal)
            floor = min(peak - dd, 100.0)
    return passed, failed


def summ(passed, failed):
    pd_ = passed[passed > 0]
    return {"median_days_to_pass": int(np.median(pd_)) if len(pd_) else None,
            "pass10": round(100 * np.mean((passed > 0) & (passed <= 10)), 1), "fail10": round(100 * np.mean((failed > 0) & (failed <= 10)), 1),
            "pass30": round(100 * np.mean((passed > 0) & (passed <= 30)), 1), "fail30": round(100 * np.mean((failed > 0) & (failed <= 30)), 1),
            "pass60": round(100 * np.mean(passed > 0), 1), "fail60": round(100 * np.mean(failed > 0), 1)}


def main(days_dir):
    S = C.sessions(C.load_bars(days_dir))
    risks = {nm: [t["risk_pts"] for t in (C.signal(nm, s) for s in S) if t] for nm in ("HC", "DF")}
    P = {nm: p_for_pf(risks[nm], YEAR[nm]["pf"]) for nm in risks}
    rate = {nm: YEAR[nm]["n"] / SESS for nm in YEAR}
    rng = np.random.default_rng(1211)
    out = {"risk_pts_53d": {k: sorted(round(x) for x in v) for k, v in risks.items()},
           "p_win": {k: round(v, 3) for k, v in P.items()}, "rate_per_session": {k: round(v, 3) for k, v in rate.items()},
           "per_micro_year": {nm: {"trades_week": round(YEAR[nm]["n"] / (SESS / 5), 2), "pf": YEAR[nm]["pf"], "net": YEAR[nm]["net"],
                                   "usd_month": round(YEAR[nm]["net"] / (SESS / 21))} for nm in YEAR},
           "runs": []}
    mixes = {"HC": [(rate["HC"], risks["HC"], P["HC"])], "DF": [(rate["DF"], risks["DF"], P["DF"])],
             "HC+DF": [(rate["HC"], risks["HC"], P["HC"]), (rate["DF"] / (1 - rate["HC"]) * (1 - rate["HC"]), risks["DF"], P["DF"])]}
    for nm, mix in mixes.items():
        for acct, (tgt, dd) in ACCTS.items():
            for usd in SIZES:
                pa, fa = sim(mix, usd, tgt, dd, rng)
                fits = {r: qty(r, usd) for r in sorted(set(round(x) for m in mix for x in m[1]))}
                out["runs"].append({"rule": nm, "acct": acct, "risk_usd": usd,
                                    "share_of_trades_that_fit": round(np.mean([qty(x, usd) >= 1 for m in mix for x in m[1]]), 2),
                                    **summ(pa, fa)})
    return out


if __name__ == "__main__":
    r = main(sys.argv[1])
    with open(os.path.join(HERE, "eval_speed.json"), "w") as fh:
        json.dump(r, fh, indent=1)
    for x in r["runs"]:
        print(x)
    print(r["p_win"], r["per_micro_year"])
