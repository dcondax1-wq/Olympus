"""Live LIT trades (live_model.json lit through engine/lit.run_x, as research/atomic/nemesis.py) to the newest bars
-> research/runs/_cache/w1211_lit_trades.pkl (local cache, gitignored)."""
import json, os, pickle, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from engine import lit
t0 = time.time()
lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
P = {**lit.DEFAULTS, **lm["lit"]}
M = lit.Market(extra_boxes=P["extra_boxes"])
C = lit.candidates(M, ref=P["ref"])
B1 = lit.bars_1m(M) if P["tf"] == "1m" else None
B5 = lit.bars_5m(M)
T = lit.run_x(M, C, P, None, B1=B1, B5=B5)
T = [{k: v for k, v in t.items() if not k.startswith("_") and k not in ("size_why", "vec")} for t in T if t["day"] >= "2021-11-09"]
pickle.dump(T, open(os.path.join(ROOT, "research", "runs", "_cache", "w1211_lit_trades.pkl"), "wb"))
print(len(T), T[0]["day"], T[-1]["day"], round(time.time() - t0), "s", sorted(T[0].keys()))
