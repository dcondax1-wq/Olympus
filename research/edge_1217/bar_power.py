"""Night 1217, "look deeper": how strong does a real edge have to be (a) to pass the repo's proof bar and (b) to pass an MFFU eval?

    python -X utf8 research/edge_1217/bar_power.py       # -> bar_power.json + prints two tables

Synthetic strategies with a KNOWN edge: 2R target / 1R stop trades (R = +2 or -1, win chance p, mean edge mu = 3p - 1 R a trade
before costs), N trades a week, a 20-pt NQ stop ($40 a micro + $2.90 costs = the typical structural stop of the families here).
(a) Bar: PF >= 1.15 in each of 2021-25 (~220 weeks), 2026 Jan-Jun (26 weeks), 2026 Jul-Oct (17.6 weeks), net > 0 in each, and a
    one-sided t-test on all trades p < 0.05 / 5 (Holm-like for 5 variants). 2,000 simulated histories per cell.
(b) Eval: MFFU Builder 50K (+$3,000 before the $2,000 EOD trailing floor, floor locks at +$100), risk 0.4 x room a trade (the
    owner-approved sizing), trades spread over sessions at N a week; pass / fail / stuck within 10 and 30 sessions. 4,000 paths.
Not a strategy; it tells what kind of edge the hunt is looking for.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PV, COST, STOP = 2.0, 2.90, 20.0
WEEKS = {"2021-25": 220.0, "2026H1": 26.0, "2026H2": 17.6}


def bar_pass(mu, n_wk, sims=2000, rng=None):
    p = (1.0 + mu) / 3.0
    cost_R = COST / (STOP * PV)
    ok = 0
    for _ in range(sims):
        allr = []
        good = True
        for sp, w in WEEKS.items():
            n = max(1, int(round(n_wk * w)))
            r = np.where(rng.random(n) < p, 2.0, -1.0) - cost_R
            allr.append(r)
            g, l = r[r > 0].sum(), -r[r < 0].sum()
            if not (r.sum() > 0 and l > 0 and g / l >= 1.15):
                good = False
        if not good:
            continue
        a = np.concatenate(allr)
        t = a.mean() / (a.std(ddof=1) / np.sqrt(len(a)))
        # one-sided p < 0.01 (0.05 / 5 variants) <=> t > 2.326
        if t > 2.326:
            ok += 1
    return ok / sims


def eval_pass(mu, n_wk, paths=4000, rng=None, target=3000.0, dd=2000.0, horizon=30):
    p = (1.0 + mu) / 3.0
    per_micro_win = 2 * STOP * PV - COST
    per_micro_loss = -STOP * PV - COST
    risk_micro = STOP * PV + COST
    p_trade_day = min(1.0, n_wk / 5.0)
    res = {"pass10": 0, "fail10": 0, "pass30": 0, "fail30": 0, "stuck30": 0}
    for _ in range(paths):
        bal, hi, out = 0.0, 0.0, None
        for day in range(1, horizon + 1):
            floor = min(hi - dd, 100.0)
            k = 1 if n_wk <= 5 else int(round(n_wk / 5.0))
            for _t in range(k):
                if rng.random() >= p_trade_day and n_wk <= 5:
                    continue
                room = bal - floor
                q = int(0.4 * room // risk_micro)
                q = min(q, 40)
                if q < 1:
                    continue
                if bal + q * per_micro_loss <= floor:
                    out = ("F", day)
                    break
                bal += q * (per_micro_win if rng.random() < p else per_micro_loss)
            if out:
                break
            if bal >= target:
                out = ("P", day)
                break
            hi = max(hi, bal)
            if bal <= floor:
                out = ("F", day)
                break
        if out is None:
            room = bal - min(hi - dd, 100.0)
            if int(0.4 * room // risk_micro) < 1:
                res["stuck30"] += 1
            continue
        kind, day = out
        if kind == "P":
            res["pass30"] += 1
            res["pass10"] += day <= 10
        else:
            res["fail30"] += 1
            res["fail10"] += day <= 10
    return {k: round(100.0 * v / paths, 1) for k, v in res.items()}


def main():
    rng = np.random.default_rng(1217)
    mus = (0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.50)
    nws = (1, 2, 3, 4)
    out = {"assumptions": {"stop_pts": STOP, "cost_per_micro": COST, "cost_R": round(COST / (STOP * PV), 3),
                           "weeks": WEEKS, "bar": "PF >= 1.15 and net > 0 in each span + one-sided t > 2.326 on all trades"},
           "bar_pass_pct": {}, "eval50": {}}
    print("(a) chance a REAL edge passes the repo bar (% of 2,000 histories); rows = edge before costs, cols = trades a week")
    print("mu R/trade | " + " | ".join(f"{n}/wk" for n in nws))
    for mu in mus:
        row = {f"{n}/wk": round(100 * bar_pass(mu, n, rng=rng), 1) for n in nws}
        out["bar_pass_pct"][str(mu)] = row
        print(f"{mu:+.2f} | " + " | ".join(f"{row[f'{n}/wk']}" for n in nws))
    print("(b) MFFU Builder 50K eval, 0.4 x room sizing: pass% in 10 / pass% in 30 / fail% in 30 / stuck% (rows mu, cols trades a week)")
    for mu in mus:
        row = {f"{n}/wk": eval_pass(mu, n, rng=rng) for n in nws}
        out["eval50"][str(mu)] = row
        print(f"{mu:+.2f} | " + " | ".join(f"{r['pass10']}/{r['pass30']}/{r['fail30']}/{r['stuck30']}" for r in row.values()))
    json.dump(out, open(os.path.join(HERE, "bar_power.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    main()
