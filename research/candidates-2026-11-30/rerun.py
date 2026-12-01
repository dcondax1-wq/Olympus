"""Re-run sh_asia / sh_trend with today's code and data (research only). -> research/candidates-2026-11-30/trades_<name>.json"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import stophunt as SH
OUT = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()
g = SH.base()
print("base", round(time.time() - t0), "s, last day", g["B"]["days"][-1], flush=True)
for nm in ("sh_asia_resweep", "sh_trend_idm5"):
    st, rows = SH.one(g, SH.FINAL[nm])
    rows = [r for r in rows if r["day"] >= "2021-11-01"]
    json.dump(SH.common(rows) if "--lean" in sys.argv else rows, open(os.path.join(OUT, f"trades_{nm}.json"), "w"), default=str)
    print(nm, len(rows), "trades", round(time.time() - t0), "s", flush=True)
