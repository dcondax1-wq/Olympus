"""Idea found on the Nov 11 - Dec 25 temperature data: when the public forecast calls one side too cheap, buy the OTHER side at its ask. Checked here on data that did not
suggest it: the earlier study's quotes (Jun 1 - Nov 9 2026: 7 cities, 13 other cities, 7 cities' lows). 3 gaps x 5 group-times = 15 cells, all shown."""
import gzip, json, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "kalshi_edge_C"))
import lib_c as L, weather as WX
from harvest_c import GROUPS
from study import stat
mos = json.load(gzip.open(os.path.join(L.DATA, "mos.json.gz"), "rt")); out = {"about": __doc__, "cells": {}}; pool = {}
for g, T in (("weather_main", ["E", "M"]), ("weather_rep", ["E", "M"]), ("weather_low", ["E"])):
    U = WX.units_for(GROUPS[g], mos, T)[0]; r = U.rows; by = {}
    for x in r: by.setdefault((x["series"], x["event"], x["T"], x["nlo"], x["nhi"]), {}).setdefault(x["side"], x)
    for t in T:
        for th in (.05, .10, .15):
            R = [(z["day"], z["p"], z["win"] - z["p"] - .07 * z["p"] * (1 - z["p"]), z["win"]) for k, v in by.items() if k[2] == t and len(v) == 2
                 for s, o in (("yes", "no"), ("no", "yes")) for z in [v[o]] if v[s]["e_mos"] == v[s]["e_mos"] and v[s]["e_mos"] >= th]
            out["cells"][f"{g} {'evening' if t == 'E' else 'morning'} {int(th*100)}c+"] = stat(R); pool.setdefault(f"{'evening' if t == 'E' else 'morning'} {int(th*100)}c+", []).extend(R)
out["pool"] = {k: stat(v) for k, v in pool.items()}
json.dump(out, open(os.path.join(H, "fade_check.json"), "w"), indent=1)
for k, v in {**out["cells"], **out["pool"]}.items(): print(k, v)
