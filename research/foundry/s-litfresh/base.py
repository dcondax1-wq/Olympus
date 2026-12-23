"""Shared base: live LIT replay (costed, as s-litfilters) + raw candidates. Read-only on engine/."""
from __future__ import annotations
import json, logging, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO); os.chdir(REPO); logging.disable(logging.WARNING)
from engine import lit  # noqa
from tools import lit_final as F  # noqa
LIVE = {**lit.DEFAULTS, **json.load(open(os.path.join(REPO, "live_model.json"), encoding="utf-8"))["lit"]}
TICK, PV = lit.TICK, lit.PV
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-10-16"),
         "FRESH": ("2026-10-17", "2026-12-31"), "REF": ("2021-01-01", "2025-12-31")}
M, C = F.market(LIVE["ref"], LIVE["extra_boxes"])
ALL = [str(d[0]) for d in M.days if str(d[0]) >= F.SESS[0]]

def span_of(day):
    for k, (a, z) in SPANS.items():
        if a <= day <= z:
            return k
    return None

def costed(T):
    out = []
    for t in T:
        q = int(t.get("qty") or 0); x = dict(t)
        extra = q * (PV * TICK * (1 + (t["exit"] != "TARGET")) + 0.50)
        x["pnl"] = round(float(t["pnl"]) - extra, 2)
        out.append(x)
    return out

def live_trades(P=None):
    return costed(F.run({**LIVE, **(P or {})}, sessions=ALL))
