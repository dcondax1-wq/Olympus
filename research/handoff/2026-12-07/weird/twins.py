import sys, json, os
sys.path.insert(0, os.getcwd())
from tools import livegap as G
lt, ss = G.lit_twin(since="2026-10-27")
at = G.atlas_twin(since="2026-10-27")
out = {"lit": lt, "atlas": at, "sessions": ss}
json.dump(out, open(sys.argv[1], "w"), indent=0, default=str)
for t in lt: print("LIT", t["day"], G._hm(t["entry_t"]), t["dir"], t["entry"], t["stop"], t["target"], t["exit"], t["r"], t["lit_qty"], t["lit_usd"])
for t in at: print("ATL", t["member"], t["day"], G._hm(t["entry_t"]), t["dir"], t["entry"], t["stop"], t["exit"], t["r"], t["one_position_skip"])
