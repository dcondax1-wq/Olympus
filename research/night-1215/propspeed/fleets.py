"""Fleets (helper research 2026-12-15, PAPER ONLY): add up slots from propspeed.py on the SAME market paths (every cell used
paths seed 23, so path i is the same market for every account: copies win and lose together). Respects MFFU's sim-funded caps
(Builder 50K x1, Builder 25K x2, Rapid EOD 25K x3, Rapid EOD 50K x3, 5 in all). Each slot re-buys on death.
    python -X utf8 research/night-1215/propspeed/fleets.py [tag]   -> fleets[_tag].json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
tag = sys.argv[1] if len(sys.argv) > 1 else ""
Z = np.load(os.path.join(HERE, f"cum_paths{'_' + tag if tag else ''}.npz"))
if tag:   # cells not re-run under the tag come from the main run
    Z0 = np.load(os.path.join(HERE, "cum_paths.npz"))
    Z = {**{k: Z0[k] for k in Z0.files}, **{k: Z[k] for k in Z.files}}
FLEETS = {
    "F0 today's 5 as they run (50K LIT + half ATLAS, 25K ATLAS, 25K #2 LIT, 2 Rapid 25K both)":
        ["B50:HALF", "B25:ATLAS", "B25:LIT", "R25:BOTH", "R25:BOTH"],
    "F1 today's 5, both bots on both 25Ks": ["B50:HALF", "B25:BOTH", "B25:BOTH", "R25:BOTH", "R25:BOTH"],
    "F2 swap the 2 Builder 25Ks for Rapid 50Ks (as they die / close)": ["B50:HALF", "R50:BOTH", "R50:BOTH", "R25:BOTH", "R25:BOTH"],
    "F3 50K + 3 Rapid 50K + 1 Rapid 25K": ["B50:HALF", "R50:BOTH", "R50:BOTH", "R50:BOTH", "R25:BOTH"],
    "F4 3 Rapid 50K + 2 Rapid 25K (no Builders)": ["R50:BOTH", "R50:BOTH", "R50:BOTH", "R25:BOTH", "R25:BOTH"],
    "F5 50K + 1 Rapid 50K + 25K both + 2 Rapid 25K": ["B50:HALF", "R50:BOTH", "B25:BOTH", "R25:BOTH", "R25:BOTH"],
    "F6 small: 50K + 2 Rapid 25K (3 accounts)": ["B50:HALF", "R25:BOTH", "R25:BOTH"],
}
SP = {"mc:H1": "Jan-Jun 2026-like", "mc:H2": "Jul-Oct 2026-like", "mc:REF": "2021-25-like", "start:2026": "real 2026 starts",
      "start:REF": "real 2021-25 starts"}
out = {}
for name, cells in FLEETS.items():
    r = {}
    for s in SP:
        tot = sum(Z[f"{c}:{s}"] for c in cells)
        net = tot[:, -1]
        r[s] = {"net_6m": round(float(net.mean())), "per_month": round(float(net.mean()) / 6), "p10": round(float(np.percentile(net, 10))),
                "p_below_0": round(100.0 * float((net < 0).mean()), 1), "worst": round(float(net.min())),
                "deepest_dip_med": round(float(np.median(tot.min(axis=1))))}
    out[name] = {"cells": cells, **r}
    print(f"{name[:60]:60s} " + " | ".join(f"{s} ${r[s]['per_month']}/mo p10 ${r[s]['p10']} <0 {r[s]['p_below_0']}%" for s in SP))
json.dump(out, open(os.path.join(HERE, f"fleets{'_' + tag if tag else ''}.json"), "w"), indent=1)
