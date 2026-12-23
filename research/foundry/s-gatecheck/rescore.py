"""Re-score every foundry strategy under the PRE-REGISTERED calibrated gate CG-1 (GATE_PREREG.md, commit 0a82588d).
Reads the lanes' own results.json numbers; no re-runs, no tuning.

    python -X utf8 research/foundry/s-gatecheck/rescore.py     -> RESCORE.md, rescore.json
"""
import json
import math
import os
import sys
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.foundry.run import PERIODS, _sr0, load_lanes, net_2125, num, period  # noqa: E402

_N = NormalDist()
T_DEFAULT = 1290


def dsr_n1(s):
    d = s.get("dsr_detail") if isinstance(s.get("dsr_detail"), dict) else None
    if d and num(d.get("sr_daily")) is not None and num(d.get("T")):
        sr, T = num(d["sr_daily"]), int(num(d["T"]))
        sk, ku = num(d.get("skew")) or 0.0, num(d.get("kurt")) or 3.0
        den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
        return _N.cdf(sr * math.sqrt(T - 1) / den), "exact", sr
    lane = num(s.get("dsr"))
    if lane is None:
        return None, None, None
    n = int(num(s.get("variants")) or 3)
    lane = min(max(lane, 1e-9), 1 - 1e-9)
    sr = _N.inv_cdf(lane) / math.sqrt(T_DEFAULT - 1) + _sr0(n, T_DEFAULT)
    return _N.cdf(sr * math.sqrt(T_DEFAULT - 1)), "approx", sr


def es_all(s):
    e = s.get("es")
    if not isinstance(e, dict):
        return None
    if num(e.get("net_all")) is not None:
        return num(e["net_all"])
    ps = [num(p.get("net")) for p in (e.get("periods") or []) if isinstance(p, dict)]
    ps = [x for x in ps if x is not None]
    return sum(ps) if ps else net_2125(e)


def cg1(s):
    r = {}
    pp = [period(s, n) or {} for n in PERIODS]
    nets = [num(p.get("net")) for p in pp]
    trades = [num(p.get("trades")) or 0 for p in pp]
    first3 = all(trades[i] > 0 and nets[i] is not None and nets[i] > 0 for i in range(3))
    y26 = sum(x for x in nets[1:] if x is not None)
    r["periods"] = (first3 and y26 > 0, f"nets {', '.join('?' if x is None else f'${x:,.0f}' for x in nets)}; all 2026 ${y26:,.0f}")
    ps, pt = num(s.get("placebo_p_side")), num(s.get("placebo_p_time"))
    r["placebo"] = (ps is not None and pt is not None and ps <= 0.05 and pt <= 0.05, f"side {ps}, time {pt}")
    d1, how, sr = dsr_n1(s)
    r["sharpe"] = (d1 is not None and d1 >= 0.95,
                   f"DSR(n=1) {d1:.3f} ({how}), annual Sharpe {sr * math.sqrt(252):.2f}" if d1 is not None else "missing")
    ea = es_all(s)
    r["es"] = (ea is not None and ea > 0, f"ES all ${ea:,.0f}" if ea is not None else "missing")
    nb = s.get("neighbours") or []
    nn = [net_2125(x) for x in nb] if isinstance(nb, list) else []
    r["neighbours"] = (len(nn) >= 2 and all(v is not None and v > 0 for v in nn),
                       ", ".join("?" if v is None else f"${v:,.0f}" for v in nn) or "missing")
    ms = num(s.get("month_share_max"))
    if ms is not None and ms > 1:
        ms /= 100
    r["month_share"] = (ms is not None and ms <= 0.40, f"{ms:.0%}" if ms is not None else "missing / total <= 0")
    return r


def main():
    strats, _ = load_lanes()
    strats = [s for s in strats if not s.get("pending")]
    rows = []
    for s in strats:
        r = cg1(s)
        failed = [k for k, (ok, _) in r.items() if not ok]
        p0 = period(s, PERIODS[0]) or {}
        rows.append({"id": s.get("id"), "name": s.get("name"), "lane": s["lane"], "failed": failed,
                     "pass": not failed, "rules": {k: {"ok": ok, "why": w} for k, (ok, w) in r.items()},
                     "periods": s.get("periods"), "eval": s.get("eval"), "corr_live": s.get("corr_live"),
                     "per_week": num(p0.get("per_week")), "pf_2125": num(p0.get("pf")), "net_2125": num(p0.get("net")),
                     "usd_month_2125": num(p0.get("usd_month")), "max_dd_2125": num(p0.get("max_dd")),
                     "variants": int(num(s.get("variants")) or 3), "role": s.get("role"), "prop_note": s.get("prop_note")})
    rows.sort(key=lambda r: (len(r["failed"]), -(r["net_2125"] or -1e12)))
    out = {"gate": "CG-1 (research/foundry/s-gatecheck/GATE_PREREG.md, commit 0a82588d)", "tested": len(rows),
           "variants": sum(r["variants"] for r in rows), "passed": sum(r["pass"] for r in rows),
           "fail_counts": {k: sum(k in r["failed"] for r in rows) for k in rows[0]["rules"]}, "rows": rows}
    json.dump(out, open(os.path.join(HERE, "rescore.json"), "w"), indent=1, default=str)
    L = [f"# Re-score under the calibrated gate CG-1 ({out['tested']} strategies, {out['variants']} variants)", "",
         f"**{out['passed']} pass.** Rule fail counts: " + ", ".join(f"{k} {v}" for k, v in out["fail_counts"].items()), "",
         "| # | strategy | lane | /wk | PF 21-25 | net 21-25 | $/mo (1 micro) | max DD | failed | why (first failed) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows[:30], 1):
        f0 = r["failed"][0] if r["failed"] else None
        L.append(f"| {i} | {r['name']} | {r['lane']} | {r['per_week']} | {r['pf_2125']} | {r['net_2125']} | {r['usd_month_2125']} | "
                 f"{r['max_dd_2125']} | {len(r['failed'])} ({', '.join(r['failed']) or 'PASS'}) | "
                 f"{r['rules'][f0]['why'] if f0 else 'all six hold'} |")
    for r in [r for r in rows if r["pass"]]:
        L += ["", f"## PASS: {r['name']} ({r['lane']})", "", "| period | trades | /wk | PF | net $ | $/month | max DD |", "|---|---|---|---|---|---|---|"]
        for p in r["periods"] or []:
            L.append(f"| {p.get('name')} | {p.get('trades')} | {p.get('per_week')} | {p.get('pf')} | {p.get('net')} | "
                     f"{p.get('usd_month')} | {p.get('max_dd')} |")
        L += ["", "; ".join(f"{k}: {v['why']}" for k, v in r["rules"].items()), f"eval: {r['eval']}; corr live: {r['corr_live']}"]
    open(os.path.join(HERE, "RESCORE.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(out["passed"], "pass of", out["tested"], out["fail_counts"])
    for r in rows[:8]:
        print(len(r["failed"]), r["name"], r["lane"], r["failed"], {k: v["why"] for k, v in r["rules"].items()})


if __name__ == "__main__":
    main()
