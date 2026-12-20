"""Re-run LIT + ATLAS through the newest bars with tools/refresh_backtests (read-only: writes only research/quant/edge/replay_*.json)."""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tools import refresh_backtests as RB
OUT = os.path.join(ROOT, "research", "quant", "edge")
t0 = time.time()
L = RB.lit()
print("lit", L["ok"], L["parity"], L["n_new"], L["usd_new"], L["data_to"], f"{time.time()-t0:.0f}s", flush=True)
json.dump(L, open(os.path.join(OUT, "replay_lit.json"), "w"), default=str)
A = RB.atlas(L["trades"])
print("atlas", A["ok"], A["parity"], A["n_new"], A["usd_new"], A["data_to"], f"{time.time()-t0:.0f}s", flush=True)
json.dump(A, open(os.path.join(OUT, "replay_atlas.json"), "w"), default=str)
