"""ATLAS (account B, Builder 25K) + the hunts, re-scored with TODAY's executor (tools/atlas_v2.score, real account-B rules).
Spans end 2026-10-16 (the executor's member books). Research only. -> atlas_eval.json"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import atlas_v2 as V2
V2.install()
M3 = ["EMA", "MD", "SR"]
VARS = {"ATLAS today": V2.V_(),
        "+ Asia hunt": V2.V_(members=M3 + ["SHA"]),
        "+ Trend hunt": V2.V_(members=M3 + ["SHT"]),
        "+ both hunts": V2.V_(members=M3 + ["SHA", "SHT"]),
        "+ both hunts x0.5 (v2 cand 1)": V2.V_(members=M3 + ["SHA", "SHT"], w={"SHA": 0.5, "SHT": 0.5}),
        "+ Asia hunt x0.5": V2.V_(members=M3 + ["SHA"], w={"SHA": 0.5}),
        "+ Trend hunt x0.5": V2.V_(members=M3 + ["SHT"], w={"SHT": 0.5})}
K = ("tpw", "pf", "dd", "p10", "f10", "dead10", "pass_med", "b2b", "path_net_less_fees", "mp_net_less_fees", "mp_pass_per_month",
     "mp_per_eval", "fund_paid_3m", "fund_lost_3m", "fund_paid_6m", "fund_lost_6m", "p60", "f60", "real_3m", "wk2", "sig_tpw")
out = {}
for nm, V in VARS.items():
    t0 = time.time()
    o = V2.score(V, mp=True)
    out[nm] = {s: {k: o[s].get(k) for k in K} for s in o}
    print(nm, round(time.time() - t0), "s", flush=True)
    for s in o:
        print("  ", s, out[nm][s], flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "atlas_eval.json"), "w"), indent=1)
