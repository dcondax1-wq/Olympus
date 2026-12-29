"""What fits an account TODAY (PREREG.md part A, money), before the owner's files: the yearly dollar swing of one micro of each market from
official or our own numbers, against the 10%-a-year risk budget split over 12 markets. ROUGH: gold, copper, corn, soybeans from monthly averages
(World Bank, x root(3/2) because averages hide movement); crude and gas from EIA spot (jumpier than futures). Sizes only, no profit is claimed here.
    sizing.py <folder of rough.py with DCOILWTICO, DHHNGSP> <pink sheet xlsx>   -> results/sizing.json"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rough, run
from specs import ALL, BY
d, x = sys.argv[1:3]; w = pd.read_excel(x, sheet_name="Monthly Prices", header=None); head = [str(v) for v in w.iloc[4]]; S = {}
for k, h, f in (("GC", "Gold", 1), ("HG", "Copper", 1 / 2204.62), ("ZC", "Maize", 100 / 39.368), ("ZS", "Soybeans", 100 / 36.7437)):
    v = pd.to_numeric(w.iloc[6:, head.index(h)], errors="coerce").dropna() * f; S[k] = float(v.diff().iloc[-24:].std() * (12 * 1.5) ** .5) * BY[k].pv
for k, s, inv in (("CL", "DCOILWTICO", 0), ("NG", "DHHNGSP", 0), ("6E", "DEXUSEU", 0), ("6J", "DEXJPUS", 1), ("6B", "DEXUSUK", 0)):
    v = rough.fred(d, s); v = 1 / v if inv else v; q = v.diff().iloc[-252:]; q = q.clip(*q.quantile([.01, .99])) if k == "NG" else q; S[k] = float(q.std() * 261 ** .5) * BY[k].pv
S["ZN"] = float(rough.load(d)[0]["ZN"]["close"].diff().iloc[-252:].std() * 261 ** .5) * 100
for k in ("NQ", "ES"): S[k] = float(run.own(k)["close"].diff().iloc[-252:].std() * 261 ** .5) * BY[k].pv
R = {"swing_of_one_micro_a_year_usd": {m.key: round(S[m.key]) for m in ALL}, "accounts": {}}
for C in (2000, 5000, 10000, 25000, 50000, 100000, 150000, 250000):
    b = C * .10 / 12 ** .5; n = {m.key: int(np.floor(b / S[m.key] + .5)) for m in ALL}; fit = {BY[k].micro: v for k, v in n.items() if v}
    R["accounts"][C] = dict(risk_per_market=round(b), contracts=fit, markets=len(fit), margin=round(sum(BY[k].margin * v for k, v in n.items())))
R["smallest_with_one_contract_in"] = {f"{q} markets": int(np.ceil(sorted(S.values())[q - 1] * .5 / .10 * 12 ** .5 / 1000) * 1000) for q in (4, 8, 10, 12)}
json.dump(R, open(os.path.join(HERE, "results", "sizing.json"), "w"), indent=1); print(json.dumps(R, indent=1))
