"""wave1211 of-edge: the pre-registered pack (engine/of_edge.py, DESIGN.md) on the cloud's 53 order-flow days (branch of-days).
IN-SAMPLE SMOKE TEST ONLY (44 RTH sessions, 19 ledger entries inside the window): no verdict here; the PC decides.

    python -X utf8 research/wave1211/of-edge/run.py <days_dir>     # days_dir = <day>/of/NQ_bars5m.csv.gz
Writes research/wave1211/of-edge/smoke.json (summary numbers only, no prices).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))

from engine import of_edge as E  # noqa: E402


def main(days_dir: str) -> dict:
    r = E.run(days_dir, oos_only=False)
    out = {"label": "IN-SAMPLE smoke test (53 cloud days 2026-09-27..11-26), not a verdict", "sessions": r["sessions"],
           "first": r["first"], "last": r["last"], "entries": r["entries"], "variants": {}, "features": {}}
    for k in E.VARS:
        out["variants"][k] = {"trades": r[k]["all"], "base": r[k]["base"]}
    base = {"HC": None, "DF": None}
    for b in base:
        tr = []
        B = E.C.load_bars(days_dir)
        for s in E.sessions(B):
            t = E.C.signal(b, s)
            if t:
                tr.append(t)
        base[b] = E.stats(tr, r["sessions"])
    out["bases"] = base
    ea = r["E_all"]
    out["features"] = {"n": ea["n"], "groups": ea["groups"],
                       **{f: {k: ea["F"][f][k] for k in ("yes", "no", "diff", "p", "p_holm")} | {"LIT_diff": ea["F"][f]["LIT"]["diff"],
                          "ATLAS_diff": ea["F"][f]["ATLAS"]["diff"]} for f in E.FEATS}}
    json.dump(out, open(os.path.join(HERE, "smoke.json"), "w"), indent=1, default=str)
    return out


if __name__ == "__main__":
    o = main(sys.argv[1])
    for k, v in o["variants"].items():
        print(k, v["trades"])
    print("bases", o["bases"])
    for f in E.FEATS:
        print(f, o["features"][f])
