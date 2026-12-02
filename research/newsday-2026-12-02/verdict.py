"""Judge per DESIGN.md -> verdict.json. PAPER RESEARCH ONLY."""
import json, os
import cal
H = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(H, "atlas_results.json"))); L = json.load(open(os.path.join(H, "lit_results.json")))
ps = {**A["p"], **{k: v["p"] for k, v in L["variants"].items()}}
hp = cal.holm(ps)
out = {}
for nm in A["p"]:
    m, b = A["money_500"][nm], A["money_500"]["live"]
    n, nb = A["money_500_news"][nm], A["money_500_news"]["live"]
    e, eb = A["atlas_25k"][nm], A["atlas_25k"]["live"]
    s = ("Jan-Jun 2026", "Jul-Nov 2026")
    chk = {"picked_H1": m[s[0]]["per_month"] > b[s[0]]["per_month"], "H2": m[s[1]]["per_month"] > b[s[1]]["per_month"],
           "2021-25_not_lower": m["2021-25"]["per_month"] >= b["2021-25"]["per_month"],
           "news_stress_both": all(n[x]["per_month"] > nb[x]["per_month"] for x in s),
           "eval_2w_not_lower": all(e[x]["p10"] >= eb[x]["p10"] for x in s), "holm_lt_05": hp[nm] < 0.05}
    out[nm] = {"pass": all(chk.values()), "checks": chk, "p": ps[nm], "holm": hp[nm]}
for nm, v in L["variants"].items():
    b = L["live"]; s = ("H1", "H2")
    chk = {"picked_H1": v["lit"]["H1"]["per_month"] > b["lit"]["H1"]["per_month"], "H2": v["lit"]["H2"]["per_month"] > b["lit"]["H2"]["per_month"],
           "2021-25_not_lower": v["lit"]["2021-25"]["per_month"] >= b["lit"]["2021-25"]["per_month"],
           "news_stress_both": all(v["news_stress"][x]["per_month"] > b["news_stress"][x]["per_month"] for x in s),
           "eval_2w_not_lower": all(v["eval"][x]["p10"] >= b["eval"][x]["p10"] for x in s),
           "tpw_2_4": all(2 <= v["lit"][x]["tpw"] <= 4 for x in s), "holm_lt_05": hp[nm] < 0.05}
    out[nm] = {"pass": all(chk.values()), "checks": chk, "p": ps[nm], "holm": hp[nm]}
json.dump(out, open(os.path.join(H, "verdict.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v["pass"], v["p"], v["holm"], {a: b for a, b in v["checks"].items() if not b})
