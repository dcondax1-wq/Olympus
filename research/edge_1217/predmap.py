"""Night 1217: the NQ intraday predictability map + cost wall (DESIGN.md "Diagnostic"). Not a strategy.

    python -X utf8 research/edge_1217/predmap.py      # -> predmap.json + predmap.md

Question: how much directional predictability does NQ RTH actually have at each time of day, and is it bigger than the cost
of one trade? For each decision time T and lookback, take the 30% biggest lookback moves (|move| / ADR14) and measure the mean
forward move in the lookback's direction (+ = momentum, - = reversal), in points, per span. Cost of a round trip per micro =
$2.90 = 1.45 pts (minis: 0.734 pts). A LEAD = same sign and |mean| > the cost in all three bar spans.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tpo  # noqa: E402

COST_PTS = 2.90 / 2.0
COST_PTS_MINI = 1.468 / 2.0
TIMES = ["09:45", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00"]
SPANS = tpo.SPANS
BAR = ("2021-25", "2026H1", "2026H2")


def idx(t):
    h, m = map(int, t.split(":"))
    return (h * 60 + m - 570) // 5 - 1          # bar whose CLOSE is at time t


def cell(rows):
    """rows: list of (lookback_pts, forward_pts, adr). Top-30% |lookback|/adr subset, signed mean forward."""
    if len(rows) < 20:
        return None
    a = np.array(rows, dtype=float)
    lb, fw, adr = a[:, 0], a[:, 1], a[:, 2]
    z = np.abs(lb) / adr
    cut = np.quantile(z, 0.70)
    m = z >= cut
    s = np.sign(lb[m]) * fw[m]
    c = float(np.corrcoef(lb / adr, fw / adr)[0, 1]) if lb.std() > 0 and fw.std() > 0 else None
    t = float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))) if len(s) > 2 and s.std() > 0 else None
    return {"n_all": int(len(lb)), "n_top": int(m.sum()), "mean_pts": round(float(s.mean()), 2),
            "mean_pct_adr": round(float((s / adr[m]).mean() * 100), 2), "t": round(t, 2) if t is not None else None,
            "hit": round(float((s > 0).mean() * 100), 1), "corr": round(c, 3) if c is not None else None}


def main():
    days = tpo.load()
    ok = [x for x in days if np.isfinite(x.adr) and len(x.o) == 78]
    out = {"cost_pts": COST_PTS, "cost_pts_mini": COST_PTS_MINI, "cells": {}}
    defs = []
    for T in TIMES:
        b = idx(T)
        defs.append((f"open->{T} => next30", lambda x, b=b: (x.c[b] - x.o[0], x.c[min(b + 6, 77)] - x.c[b])))
        defs.append((f"open->{T} => close", lambda x, b=b: (x.c[b] - x.o[0], x.c[77] - x.c[b])))
        if b >= 6:
            defs.append((f"last30->{T} => next30", lambda x, b=b: (x.c[b] - x.c[b - 6], x.c[min(b + 6, 77)] - x.c[b])))
            defs.append((f"last30->{T} => close", lambda x, b=b: (x.c[b] - x.c[b - 6], x.c[77] - x.c[b])))
    defs.append(("first30 => last30 (Gao)", lambda x: (x.c[5] - x.o[0], x.c[77] - x.c[71])))
    defs.append(("overnight (prior 16:00 -> 09:30) => RTH", lambda x: ((x.o[0] - x.prev.c[-1]) if x.prev is not None else None,
                                                                       x.c[77] - x.o[0])))
    defs.append(("prior RTH => overnight", lambda x: ((x.prev.c[-1] - x.prev.o[0]) if x.prev is not None else None,
                                                     (x.o[0] - x.prev.c[-1]) if x.prev is not None else None)))
    for name, f in defs:
        out["cells"][name] = {}
        for sp, (a, z) in SPANS.items():
            rows = []
            for x in ok:
                if not (a <= x.date <= z):
                    continue
                lb, fw = f(x)
                if lb is None or fw is None:
                    continue
                rows.append((lb, fw, x.adr))
            out["cells"][name][sp] = cell(rows)
    leads = []
    for name, d in out["cells"].items():
        ms = [d[s]["mean_pts"] if d.get(s) else None for s in BAR]
        if None in ms:
            continue
        if all(m > COST_PTS for m in ms) or all(m < -COST_PTS for m in ms):
            leads.append(name)
    out["leads"] = leads
    # cost wall: gross R a trade needs just to pay costs
    out["cost_wall"] = {f"{s} pt stop": {"micro_R": round(COST_PTS / s, 3), "mini_R": round(COST_PTS_MINI / s, 3)}
                        for s in (5, 10, 20, 40, 80)}
    json.dump(out, open(os.path.join(HERE, "predmap.json"), "w"), indent=1)
    # markdown table
    L = ["| cell (30% biggest lookbacks) | " + " | ".join(f"{s} mean pts (t)" for s in SPANS) + " |",
         "|---|" + "---|" * len(SPANS)]
    for name, d in out["cells"].items():
        L.append(f"| {name} | " + " | ".join(
            (f"{d[s]['mean_pts']:+.1f} ({d[s]['t']:+.1f})" if d.get(s) and d[s]['t'] is not None else "-") for s in SPANS) + " |")
    open(os.path.join(HERE, "predmap.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("LEADS:", leads)
    print("cost wall:", out["cost_wall"])
    return out


if __name__ == "__main__":
    main()
