"""WAVE 1211 reentry, LIT part (DESIGN.md L1 / L2). python -X utf8 research/wave1211/reentry/lit_reentry.py -> lit_results.json"""
from __future__ import annotations
import collections, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from tools import aegis_litbase as A  # noqa: E402
from engine.analytics import simulate_eval  # noqa: E402

PER = [("pick Jan-Jun", "2026-01-01", "2026-06-30"), ("check Jul 1-Oct 16", "2026-07-01", "2026-10-16"),
       ("forward Oct 17-Dec 3", "2026-10-17", "2026-12-31"), ("2021-25 (5m ref)", "2021-01-01", "2025-12-31"),
       ("12 months", "2025-12-01", "2026-12-31")]
P25 = {"start": 25000, "target": 1500, "mll": 1000, "lock_above": 100, "min_days_eval": 1}
P50 = {"start": 50000, "target": 3000, "mll": 2000, "lock_above": 100, "min_days_eval": 1}


def days_arr(T, a, z):
    ss = [d for d in A.SESS if a <= d <= z]
    pn = {d: 0.0 for d in ss}; lo = {d: 0.0 for d in ss}
    for t in T:
        if t["day"] in pn:
            lo[t["day"]] = min(lo[t["day"]], pn[t["day"]] + float(t["low"]))
            pn[t["day"]] += float(t["pnl"])
    return ss, [pn[d] for d in ss], [lo[d] for d in ss]


def ev(T, a, z):
    ss, pn, lo = days_arr(T, "2021-01-01", "2026-12-31")
    starts = [k for k, d in enumerate(ss) if a <= d <= z]
    o = {}
    for nm, plan, m in (("25K", P25, 0.5), ("50K", P50, 1.0)):
        res = [simulate_eval([x * m for x in pn[k:k + 30]], plan, [x * m for x in lo[k:k + 30]]) for k in starts]
        n = len(res) or 1
        pas = [r["days"] for r in res if r["result"] == "PASS"]
        o[nm] = {"pass10": round(100 * sum(1 for r in res if r["result"] == "PASS" and r["days"] <= 10) / n, 1),
                 "fail10": round(100 * sum(1 for r in res if r["result"] == "FAIL" and r["days"] <= 10) / n, 1),
                 "pass30": round(100 * len(pas) / n, 1), "fail30": round(100 * sum(1 for r in res if r["result"] == "FAIL") / n, 1),
                 "med_days_pass": float(np.median(pas)) if pas else None}
    return o


def stats(T, a, z, with_eval=True):
    ss, pn, lo = days_arr(T, a, z)
    TT = [t for t in T if a <= t["day"] <= z]
    w = [t["pnl"] for t in TT if t["pnl"] > 0]; l_ = [t["pnl"] for t in TT if t["pnl"] < 0]
    eq = peak = dd = 0.0
    for p, lw in zip(pn, lo):
        dd = min(dd, eq + lw - peak); eq += p; peak = max(peak, eq); dd = min(dd, eq - peak)
    net = sum(t["pnl"] for t in TT)
    o = {"trades": len(TT), "trades_week": round(len(TT) / max(len(ss) / 5, 1e-9), 2),
         "win_pct": round(100 * len(w) / max(len(TT), 1), 1), "pf": round(sum(w) / max(-sum(l_), 1e-9), 2) if l_ else None,
         "net": round(net), "usd_month": round(net / max(len(ss) / 21, 1e-9)), "max_dd": round(dd)}
    if with_eval:
        o["eval"] = ev(T, a, z)
    return o


def tp(x):
    """one-sided t-test p (mean > 0)"""
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return 1.0
    t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    return t_sf(t, len(x) - 1)


def t_sf(t, df):
    """Student t upper tail by numerical integration (no scipy here)."""
    xs = np.linspace(t, t + 200, 400001)
    lg = math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - 0.5 * math.log(df * math.pi)
    pdf = np.exp(lg - (df + 1) / 2 * np.log1p(xs ** 2 / df))
    return float(np.trapezoid(pdf, xs)) if t > -200 else 1.0


def main():
    T0, _ = A.run(A.P_L1)
    T2, _ = A.run({**A.P_L1, "max_per_day": 2, "second": {"after": ["STOP"], "side": "same"}})
    k0 = {(t["day"], int(t["entry_t"])) for t in T0}
    by = collections.defaultdict(list)
    for t in sorted(T2, key=lambda t: t["entry_t"]):
        by[t["day"]].append(t)
    firsts = [L[0] for L in by.values()]
    mism = sum((t["day"], int(t["entry_t"])) not in k0 for t in firsts) + abs(len(firsts) - len(T0))
    extras = []
    for day, L in by.items():
        for i in range(1, len(L)):
            t, p = L[i], L[i - 1]
            assert p["exit"] == "STOP" and p["dir"] == t["dir"]
            t = dict(t); t["_prev"] = p
            t["same_level"] = bool(set(map(str, t.get("swept") or [])) & set(map(str, p.get("swept") or [])))
            t["mins_after_stop"] = (int(t["entry_t"]) - int(p["exit_t"])) / 60
            extras.append(t)
    print("base", len(T0), "widened", len(T2), "first-trade mismatches", mism, "extras", len(extras), flush=True)
    V = {"L1": [t for t in extras if t["same_level"] and t["mins_after_stop"] <= 120], "L2": extras}
    res = {"base_trades": len(T0), "first_trade_mismatch": mism, "extras_all": len(extras), "periods": {}, "variants": {}}
    for nm, a, z in PER:
        res["periods"][nm] = {"base": stats(T0, a, z, nm != "12 months")}
    for v, X in V.items():
        out = {"ledger": {}, "combined": {}, "trades": []}
        TC = sorted(T0 + X, key=lambda t: t["entry_t"])
        for nm, a, z in PER:
            out["ledger"][nm] = stats(X, a, z, False)
            out["combined"][nm] = stats(TC, a, z, nm != "12 months")
        oos = [t["pnl"] for t in X if "2026-07-01" <= t["day"] <= "2026-12-31"]
        out["p_oos"] = tp(oos)
        out["trades"] = [{"day": t["day"], "dir": t["dir"], "exit": t["exit"], "pnl": t["pnl"], "r": t["r"],
                          "risk_pts": t["risk_pts"], "same_level": t["same_level"], "mins_after_stop": round(t["mins_after_stop"]),
                          "prev_pnl": t["_prev"]["pnl"]} for t in X if t["day"] >= "2025-12-01"]
        out["exits_2026"] = dict(collections.Counter(t["exit"] for t in X if t["day"] >= "2026"))
        res["variants"][v] = out
        print(v, {k: (s["trades"], s["pf"], s["net"]) for k, s in out["ledger"].items()}, "p", round(out["p_oos"], 3), flush=True)
    # cross-bot overlap (info): LIT re-entries vs opposite ATLAS trades, filled by atlas_reentry.py if present
    json.dump(res, open(os.path.join(HERE, "lit_results.json"), "w"), indent=1, default=float)
    # small trade list for the hedge check
    json.dump([{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": int(t["dir"]), "v": v}
               for v, X in V.items() for t in X] + [{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]),
                                                     "dir": int(t["dir"]), "v": "base"} for t in T0],
              open(os.path.join(HERE, "lit_times.json"), "w"))


if __name__ == "__main__":
    main()
