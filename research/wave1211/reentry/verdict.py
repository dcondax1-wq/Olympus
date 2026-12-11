"""Gates + Holm (DESIGN.md) over lit_results.json and atlas_results.json -> verdict.json + printed tables."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, "lit_results.json")))
A = json.load(open(os.path.join(HERE, "atlas_results.json")))
P = {v: L["variants"][v]["p_oos"] for v in ("L1", "L2")} | {v: A["variants"][v]["p_oos"] for v in A["variants"]}
order = sorted(P, key=P.get)
holm, run = {}, 0.0
for k, v in enumerate(order):
    run = max(run, min(1.0, (len(order) - k) * P[v])); holm[v] = run
out = {}
LP = ("pick Jan-Jun", "check Jul 1-Oct 16")
for v in ("L1", "L2"):
    x = L["variants"][v]; lg, cb = x["ledger"], x["combined"]; b = L["periods"]
    g1 = all(lg[p]["net"] > 0 and (lg[p]["pf"] is None or lg[p]["pf"] >= 1.2) and lg[p]["trades"] > 0 for p in LP) \
        and lg["forward Oct 17-Dec 3"]["net"] >= 0
    g3 = all(cb[p]["eval"][e]["pass10"] >= b[p]["base"]["eval"][e]["pass10"] - 2 and cb[p]["eval"][e]["fail10"] <= b[p]["base"]["eval"][e]["fail10"] + 2
             for p in LP for e in ("25K", "50K"))
    g4 = all(cb[p]["max_dd"] >= 1.15 * b[p]["base"]["max_dd"] for p in b if p != "12 months")
    n26 = sum(lg[p]["trades"] for p in ("pick Jan-Jun", "check Jul 1-Oct 16", "forward Oct 17-Dec 3"))
    g = {"G1": g1, "G2": holm[v] < 0.05, "G3": g3, "G4": g4, "G5": n26 >= 10}
    out[v] = {"gates": g, "p": round(P[v], 3), "holm": round(holm[v], 3), "pass": all(g.values()), "n_2026": n26}
base_of = {"E": "EMA", "M": "MD", "S": "SR", "A": "ATLAS"}
for v, x in A["variants"].items():
    lg, cb, b = x["ledger"], x["combined"], A["base"][base_of[v[0]]]
    g1 = all(lg[s]["n"] > 0 and lg[s]["net"] > 0 and (lg[s]["pf"] or 0) >= 1.2 and lg[s]["meas49"]["net"] > 0 and (lg[s]["meas49"]["pf"] or 0) >= 1.2
             for s in ("H1", "H2", "2021-25"))
    g3 = all(cb[s][e]["p10"] >= b[s][e]["p10"] - 2 and cb[s][e]["f10"] <= b[s][e]["f10"] + 2 for s in ("H1", "H2") for e in ("e25", "e50"))
    g4 = all(cb[s]["dd"] >= 1.15 * b[s]["dd"] for s in ("H1", "H2", "2021-25"))
    n26 = lg["H1"]["n"] + lg["H2"]["n"]
    g = {"G1": g1, "G2": holm[v] < 0.05, "G3": g3, "G4": g4, "G5": n26 >= 10}
    out[v] = {"gates": g, "p": round(P[v], 3), "holm": round(holm[v], 3), "pass": all(g.values()), "n_2026": n26}
json.dump(out, open(os.path.join(HERE, "verdict.json"), "w"), indent=1)
for v, o in out.items():
    print(v, "PASS" if o["pass"] else "REJECT", o["gates"], "p", o["p"], "holm", o["holm"], "n2026", o["n_2026"])
