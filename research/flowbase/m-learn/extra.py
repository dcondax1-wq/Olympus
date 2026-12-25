"""After the fact (logged as such): money of the price-only models and of a no-model rule (fade the 5m move when |5m return / sigma| is in its own trailing top 1% / 10%). python extra.py <scratch>"""
import sys, json, numpy as np
from stats import Lab, HS
S = sys.argv[1]; L = Lab(S); R = {}
for M in ("T", "L"):
    sc = np.load(f"{S}/sc_{M}_P.npz", allow_pickle=True)["sc"]
    for k, h in enumerate(HS):
        s = L.next_year(sc, k)
        for q in (0.9, 0.99): R[f"{M}_P_{h}_{int(q*100)}"] = L.money(s, h, q)
r5 = L.D["P_ret5"].to_numpy(float); s = np.where(L.yr >= 2021, 0.5 - np.clip(r5, -40, 40) / 100, np.nan)
for h in HS:
    for q in (0.9, 0.99): R[f"FADE5_{h}_{int(q*100)}"] = L.money(s, h, q)
json.dump(R, open("extra.json", "w"), indent=1)
for k, v in R.items(): m = v["mnqlike"]; print(k, v["trades"], "gross", v["gross_bp"], "+5s", v["gross_if_late"].get("+5s"), "net", m["net_bp"], "t", float(m["t"]), "p", round(m["p"], 5), list(m["years"].values()), "taker", v["taker"]["net_bp"])
