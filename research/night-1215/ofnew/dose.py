"""Descriptive dose-response (night-1215-ofnew, round-1 'why'): mean R of LIT / ATLAS trades by tercile of each round-1 read
(VPIN rank, EX share, OR imbalance x dir) on real flow (cloud days) and on the bar proxy 2021-25. Not a test: it shows whether ANY
cut-off on these reads could have helped. -> dose.json
    python -X utf8 research/night-1215/ofnew/dose.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from engine import of_new as O

def terc(rows, key):
    out = {}
    for b in O.BOTS:
        v = [(x["f"]["raw"][key], x["R"]) for x in rows if x["strat"] == b and key in x["f"].get("raw", {})]
        if len(v) < 9:
            continue
        v.sort()
        n = len(v)
        cuts = [v[: n // 3], v[n // 3: 2 * n // 3], v[2 * n // 3:]]
        out[b] = [{"lo": round(c[0][0], 3), "hi": round(c[-1][0], 3), "n": len(c), "meanR": round(float(np.mean([r for _, r in c])), 3),
                   "sumR": round(float(np.sum([r for _, r in c])), 1)} for c in cuts]
    return out

def main():
    E = O.load_entries()
    old = [e for e in O.load_entries(os.path.join(HERE, "entries_2021_25.json")) if e["day"] < "2025-11-01"]
    A = O.load_real(os.path.join(ROOT, "data", "pc_days"))
    b = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    P = O.proxy_from_bars(b.time.values, b.open.values, b.high.values, b.low.values, b.close.values, b.volume.values)
    real = [x for x in O.score(A, E) if x["f"].get("raw")]
    prox = [x for x in O.score(P, old) if x["f"].get("raw")]
    for x in real + prox:
        r = x["f"]["raw"]
        if "or" in r:
            r["or_dir"] = r["or"] * x["dir"]
    out = {}
    for nm, rows in (("real_cloud_days", real), ("proxy_2021_25", prox)):
        out[nm] = {k: terc(rows, k) for k in ("vp_rank", "ex", "or_dir")}
    json.dump(out, open(os.path.join(HERE, "dose.json"), "w"), indent=1)
    for nm in out:
        for k in out[nm]:
            for bt, t in out[nm][k].items():
                print(nm, k, bt, " | ".join(f"{c['lo']}..{c['hi']}: n{c['n']} {c['meanR']:+.2f}R" for c in t))

main()
