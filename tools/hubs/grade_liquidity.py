"""Grade one past session's liquidity forecast against what happened (for the nightly accuracy job).

    python -X utf8 tools/hubs/grade_liquidity.py                  -> grades the last complete session
    python -X utf8 tools/hubs/grade_liquidity.py 2026-11-20       -> that session (ET trading day, 18:00 prev .. 17:00)
    python -X utf8 tools/hubs/grade_liquidity.py 2026-11-20 --append path.jsonl
    from grade_liquidity import grade; grade("2026-11-20") -> dict

The forecast is rebuilt exactly as build_liquidity made it at the prior 17:00 ET close (bars up to then only, model fitted on
earlier sessions only); the outcome is read from that session's bars. Reports: Brier of P(touch) vs the distance-only model,
whether the named draw level was reached, and every first-touch reaction vs the P(reject) it was given.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import liq_core as C  # noqa: E402
import build_liquidity as BL  # noqa: E402


def grade(day=None, full=None):
    full = full or C.Bars(C.load_bars(), C.load_rolls())
    days = [str(d) for d in full.sday]
    if day is None:
        k = int(np.flatnonzero(full.complete)[-1])
    else:
        day = str(day)[:10]
        if day not in days:
            return {"day": day, "error": "no bars for that session"}
        k = days.index(day)
    if k < 1 or not full.complete[k]:
        return {"day": days[k], "error": "session not complete"}
    import pandas as pd
    end17 = int((pd.Timestamp(full.sday[k - 1]) + pd.Timedelta(hours=17)).tz_localize(C.NY).timestamp())
    asof = max(int(full.t[int(full.s1[k - 1]) - 1] + 300), end17)     # a half day still forecasts from 17:00
    F = BL.forecast(asof, walk=False)
    if F["fday"] != days[k]:
        return {"day": days[k], "error": f"forecast is for {F['fday']} (gap in the data)"}
    f, lv = F["f"], F["levels"]
    y, pm, pb, rj = [], [], [], []
    for x in lv:
        t, r, _ = C.label(full, k, x, f["price"], f["adr"])
        x["touch"], x["reject"] = t, r
        y.append(t)
        pm.append(x["p_touch"])
        pb.append(x["p_touch_base"])
        if r is not None:
            rj.append((x["p_reject"], r))
    y = np.array(y, float)
    mag = BL.magnet(lv, "p_touch")
    a, b = int(full.s0[k]), int(full.s1[k])
    out = {"day": days[k], "asof": BL.et_iso(asof), "price": f["price"], "levels": len(lv),
           "session_high": float(full.h[a:b].max()), "session_low": float(full.l[a:b].min()),
           "touched": int(y.sum()), "expected_touched": round(float(np.sum(pm)), 1),
           "brier": round(C.brier(pm, y), 4) if len(y) else None, "brier_dist_only": round(C.brier(pb, y), 4) if len(y) else None,
           "draw": None, "reactions": len(rj),
           "rejects": int(sum(r for _, r in rj)), "expected_rejects": round(float(sum(p for p, _ in rj)), 1),
           "brier_reject": round(C.brier([p for p, _ in rj], [r for _, r in rj]), 4) if rj else None}
    if mag:
        out["draw"] = {"price": mag["price"], "name": mag["name"], "p": round(mag["p_touch"], 3), "reached": bool(mag["touch"])}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="grade a past liquidity forecast")
    ap.add_argument("day", nargs="?", default=None)
    ap.add_argument("--append", default=None, help="append the result as one JSON line to this file")
    a = ap.parse_args(argv)
    g = grade(a.day)
    line = json.dumps(g, ensure_ascii=False)
    print(line)
    if a.append and "error" not in g:
        os.makedirs(os.path.dirname(os.path.abspath(a.append)), exist_ok=True)
        with open(a.append, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    return 0 if "error" not in g else 1


if __name__ == "__main__":
    sys.exit(main())
