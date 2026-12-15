"""Card alloc-lit-funded25 (helper research 2026-12-15, PAPER ONLY): the funded ATLAS Builder 25K from TODAY's board state
(MFFU profit $635, floor -$117 -> peak $883), 6 months (126 sessions), ATLAS only vs LIT + ATLAS (first-come, one position),
same engine and paths as propspeed.py (fleet.spec P4: closed after payout 4, never the 5th). No re-buy: what this one
account pays and how often it is lost.
    python -X utf8 research/night-1215/propspeed/funded_now.py   -> results_funded_now.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import propspeed as P  # noqa: E402

out = {}
for bk in ("ATLAS", "BOTH"):
    sp = P.spec("B25", bk)
    for span in ("H1", "H2", "REF"):
        rows = []
        for seq in P.paths("mc", span, 1000):
            f = sp["fund"]()
            f.bal, f.peak, f.floor = 635.0, 883.0, -117.0
            P.B.CFG.clear(); P.B.CFG.update(sp["knobs"])
            owner, fp, st = 0.0, None, "open"
            for k, si in enumerate(seq):
                ev, x, _ = f.step(sp["BYf"][si])
                if ev in ("paid", "grad"):
                    owner += x; fp = fp or k + 1
                if ev in ("lost", "grad"):
                    st = ev
                    break
            rows.append((owner, fp, st))
        o = np.array([r[0] for r in rows]); fps = [r[1] for r in rows if r[1]]
        out[f"{bk}:{span}"] = {"owner_6m": round(float(o.mean())), "owner_p10": round(float(np.percentile(o, 10))),
                               "lost": round(100.0 * sum(r[2] == "lost" for r in rows) / len(rows), 1),
                               "no_pay": round(100.0 * sum(r[0] == 0 for r in rows) / len(rows), 1),
                               "first_pay_med": float(np.median(fps)) if fps else None}
        print(bk, span, out[f"{bk}:{span}"], flush=True)
json.dump(out, open(os.path.join(HERE, "results_funded_now.json"), "w"), indent=1)
