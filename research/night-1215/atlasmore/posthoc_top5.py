"""POST-HOC (not pre-registered): F1/F4 vs F0 with ATLAS's 5 best days of the split removed. -> posthoc_top5.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fleet as F
from kit.stats import block_indices
out = {}
for sp in ("2026H1", "2026H2"):
    t, sess, medw = F.load()
    a, z = F.SPLITS[sp]
    x = t[(t.bot == "atlas") & (t.day >= a) & (t.day <= z)]
    top = x.assign(b=x.usd_1mnq * x.qty_base).groupby("day").b.sum().nlargest(5).index
    t = t[~((t.bot == "atlas") & (t.day.isin(top)))]
    days, ss = F.day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(F.SEED)
    IX = [block_indices(F.H, len(ss), rng, 5) for _ in range(2000)]
    nets = {c: F.summarize([F.fleet_path(days, ix, c) for ix in IX])[1] for c in ("F0", "F1", "F4")}
    out[sp] = {"top5_days": [str(d.date()) for d in top]}
    for c in ("F1", "F4"):
        d = nets[c] - nets["F0"]
        out[sp][c] = {"gain_month": round(float(d.mean()) / 6), "p": round(F.ES.pval(d), 5), "F0_month": round(float(nets["F0"].mean()) / 6)}
json.dump(out, open(os.path.join(HERE, "posthoc_top5.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
