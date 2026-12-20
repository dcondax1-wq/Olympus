"""Scores the variants (PREREG.md) -> research/quant/levels/scores.json + a printed table.

    python -X utf8 research/quant/levels/score.py
LIT $: engine pnl re-costed to $1.90 a micro (engine uses $1.40), base rule size; per 1 micro = (pnl/q + 1.40) - 1.90.
LIT eval: tools/uprisk.Eval (Builder 50K, live two_week sizing, room_f 0.4 kept to session 80), 500 block-bootstrap paths
per period. ATLAS: the 3 members' trades together at $250 a trade (the stored book's $; LIT-opposite skips not applied),
eval = Builder 25K at $250 a trade (target $1,500, $1,000 EOD trailing floor locking at +$100, $600 daily stop).
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools import uprisk as U
from tools import other_markets as OM

PER = {"2021-10..2025-12": ("2021-10-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"),
       "2026 Jul 1-Oct 16": ("2026-07-01", "2026-10-16"), "FRESH Oct 17-Dec 17": ("2026-10-17", "2026-12-17")}
YEARS = {str(y): (f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2026)}
N_MC, LEN = 500, 60
S = U.sessions("2021-11-01", "2026-12-17")


def load(n):
    return json.load(open(os.path.join(HERE, f"trades_{n}.json")))


def dd(x):
    e = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, e])[1:] - e).max()) if len(e) else 0.0


def stats(rows, a, b, usd, one):
    R = [r for r in rows if a <= r["day"] <= b]
    ns = sum(1 for d in S if a <= d <= b)
    u = np.array([usd(r) for r in R]); o = np.array([one(r) for r in R])
    gl = -u[u < 0].sum()
    return {"n": len(R), "tpw": round(len(R) / max(1, ns / 5), 2), "win": round(100 * float((u > 0).mean()), 1) if len(R) else None,
            "pf": round(float(u[u > 0].sum() / gl), 2) if gl > 0 else None, "net": round(float(u.sum())),
            "per_month": round(float(u.sum()) / max(1e-9, ns / 21)), "dd": round(dd(u)), "net_1": round(float(o.sum())),
            "per_month_1": round(float(o.sum()) / max(1e-9, ns / 21)), "dd_1": round(dd(o)), "sum_r": round(float(sum(r["r"] for r in R)), 1)}


def paths(a, b, seed=23):
    ix = [i for i, d in enumerate(S) if a <= d <= b]
    lo, hi = ix[0], ix[-1] + 1
    rng = np.random.default_rng(seed)
    P = []
    for _ in range(N_MC):
        s = []
        while len(s) < LEN:
            k = int(rng.integers(lo, max(lo + 1, hi - 5 + 1)))
            s.extend(range(k, min(hi, k + 5)))
        P.append(s[:LEN])
    return P


def lit_eval(rows, a, b):
    BY = [[] for _ in S]
    pos = {d: i for i, d in enumerate(S)}
    for r in rows:
        if r["day"] in pos:
            pts = (r["pnl"] / r["qty"] + 1.40) / 2.0
            BY[pos[r["day"]]].append({"risk": r["risk_pts"], "tgt": r["tgt_pts"], "pts": pts, "w1": -r["mae"] * r["risk_pts"]})
    e = U.eval_mc(BY, paths(a, b), U.ecfg_of(dict(OM.EVAL_VAR)), "builder50k", horizon=LEN)
    return {k: e[k] for k in ("p10", "f10", "p_ever", "pass_med", "usd_per_pass")} if e["p_ever"] else {**{k: e[k] for k in ("p10", "f10", "p_ever")}, "pass_med": None, "usd_per_pass": None}


def atlas_eval(rows, a, b, usd=250.0):
    day = {}
    for r in rows:
        day.setdefault(r["day"], []).append(r["r"] * usd)
    res = []
    for seq in paths(a, b):
        bal, peak, floor, out, used = 0.0, 0.0, -1000.0, "open", LEN
        for k, i in enumerate(seq):
            cum = 0.0
            for p in day.get(S[i], []):
                if cum <= -600:
                    break
                cum = max(cum + p, -600 - 2.0) if cum + p < -600 else cum + p
            bal += cum
            if bal <= floor:
                out, used = "fail", k + 1; break
            peak = max(peak, bal); floor = min(max(floor, peak - 1000.0), 100.0)
            if bal >= 1500:
                out, used = "pass", k + 1; break
        res.append((out, used))
    pas = [u for o, u in res if o == "pass"]
    pev = 100.0 * len(pas) / len(res)
    return {"p10": round(100.0 * sum(1 for u in pas if u <= 10) / len(res), 1),
            "f10": round(100.0 * sum(1 for o, u in res if o == "fail" and u <= 10) / len(res), 1), "p_ever": round(pev, 1),
            "pass_med": float(np.median(pas)) if pas else None, "usd_per_pass": round(63.0 / (pev / 100), 1) if pev else None}


def main():
    out = {}
    lit_usd = lambda r: r["pnl"] - 0.50 * r["qty"]
    lit_one = lambda r: r["pnl"] / r["qty"] + 1.40 - 1.90
    for v in ("V0-LIT", "V1", "V4", "V3"):
        rows = load(v)
        out[v] = {"periods": {p: {**stats(rows, a, b, lit_usd, lit_one), "eval": lit_eval(rows, a, b)} for p, (a, b) in PER.items()},
                  "years": {y: stats(rows, a, b, lit_usd, lit_one) for y, (a, b) in YEARS.items()}}
    for v in ("V0-ATLAS", "V2"):
        m = load(v)
        rows = sorted([{**r, "member": k} for k, rr in m.items() for r in rr], key=lambda r: r["entry_t"])
        us = lambda r: r["r"] * 250.0
        one = lambda r: r["r"] * r["risk_pts"] * 2.0
        out[v] = {"periods": {p: {**stats(rows, a, b, us, one), "eval": atlas_eval(rows, a, b)} for p, (a, b) in PER.items()},
                  "years": {y: stats(rows, a, b, us, one) for y, (a, b) in YEARS.items()},
                  "members": {k: {p: stats(rr, a, b, us, one) for p, (a, b) in PER.items()} for k, rr in m.items()}}
    json.dump(out, open(os.path.join(HERE, "scores.json"), "w"), indent=1)
    for v, o in out.items():
        print(v)
        for p, s in {**o["periods"], **o["years"]}.items():
            e = s.get("eval") or {}
            print(f"  {p:20s} n={s['n']:4d} tpw={s['tpw']} win={s['win']} PF={s['pf']} net=${s['net']:+,} /mo=${s['per_month']:+,} DD=${s['dd']:,}"
                  f" | 1mic ${s['net_1']:+,} /mo ${s['per_month_1']:+,} | R={s['sum_r']}" + (f" | eval 2wk {e['p10']}% fail {e['f10']}% ever {e['p_ever']}% med {e['pass_med']} ${e['usd_per_pass']}/pass" if e else ""))


if __name__ == "__main__":
    main()
