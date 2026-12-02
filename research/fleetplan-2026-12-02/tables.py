"""Print the owner tables of research/fleetplan-2026-12-02/results.json (markdown)."""
import json
import os

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")))


def money(x):
    return ("-$" if x < 0 else "$") + f"{abs(x):,.0f}"


for tag in ("main", "no_overlay", "risk_team_7k"):
    print(f"\n### {tag}\n")
    print("| Plan | Market | 30 d | 60 d | 90 d | 120 d | worst 10% (120 d) | fees mean / max | net < $0 | 3+ dead in 2 wks | buys |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for p, v in D[tag].items():
        for s in ("H2", "H1", "REF"):
            r = v[s]
            print(f"| {p} | {s} | {money(r['d30']['net'])} | {money(r['d60']['net'])} | {money(r['d90']['net'])} | "
                  f"{money(r['d120']['net'])} | {money(r['d120']['p10'])} | {money(r['d120']['fees'])} / {money(r['fees_max'])} | "
                  f"{r['p_net_below0']}% | {r['p_3dead_10s']}% | {r['buys']} |")
print("\n### eval rates (fresh eval bought Dec 3, alone)\n")
for s, v in D["eval_rates"].items():
    for k, r in v.items():
        print(s, k, {n: (r[n]["pass"], r[n]["fail"]) for n in ("d30", "d60", "d120")}, "median sessions", r["median_sessions_to_pass"], "end", r.get("pass_by_end"), r.get("fail_by_end"))
