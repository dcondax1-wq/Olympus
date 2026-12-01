"""Look-ahead re-run on today's data: re-derive trades on data CUT at their signal close (tools/stophunt.lookahead: same signal bar,
direction, stop 1 tick beyond the hunt extreme, pool, target, 1h-trend context). 20 random trades per hunt + every forward trade
(after 2026-10-16, i.e. after the research). -> lookahead.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools import stophunt as SH
out = {}
for nm in ("sh_asia_resweep", "sh_trend_idm5"):
    rows = json.load(open(os.path.join(HERE, f"trades_{nm}.json")))
    rng = np.random.default_rng(2026)
    pick = set(rng.choice(len(rows), 20, replace=False).tolist()) | {i for i, r in enumerate(rows) if r["day"] > "2026-10-16"}
    sub = [rows[i] for i in sorted(pick)]
    n, ok, diffs = SH.lookahead(SH.FINAL[nm], sub, n=len(sub), seed=1)
    out[nm] = {"checked": n, "identical": ok, "diffs": diffs}
    print(nm, n, ok, diffs[:3], flush=True)
json.dump(out, open(os.path.join(HERE, "lookahead.json"), "w"), indent=1, default=str)
