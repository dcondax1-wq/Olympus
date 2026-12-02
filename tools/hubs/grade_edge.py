"""Grade the `edge` hub's pre-session reads for one past session (team Market Brain hub contract, 2026-12-02).
Read only, futures data only (data/NQ_5m.csv + NQ_1d.csv). No look-ahead: the forecast part uses only data before 09:30 ET.

    python -X utf8 tools/hubs/grade_edge.py 2026-11-25        -> one JSON line
    from tools.hubs.grade_edge import grade; grade("2026-11-25")

What is graded:
  bias   = HTF bias at 09:30 (prior close location + overnight inventory, -2..+2); hit = the 09:30 -> 16:00 move has the bias's sign
  range  = expected session range (ATR14 of prior sessions) vs the real 18:00 -> 16:00 range (ratio; 'inside' = 0.6-1.4x)
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CTX = os.path.join(ROOT, "research", "edge-context-2026-12-02", "ctx.py")


def ctx():
    m = sys.modules.get("edge_ctx")
    if m is None:
        spec = importlib.util.spec_from_file_location("edge_ctx", _CTX)
        m = importlib.util.module_from_spec(spec)
        sys.modules["edge_ctx"] = m
        spec.loader.exec_module(m)
    return m


def _ts(day, h, mi):
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, h, mi, tzinfo=ctx().ET).timestamp())


def bias_at(day, t_cut=None):
    """Bias facts for a session using bars closed before t_cut (default 09:30 ET). None when history is missing."""
    C = ctx()
    D = C._load()
    t930 = _ts(day, 9, 30) if t_cut is None else int(t_cut)
    r = C.daily_prior(day)
    if r is None:
        return None
    k = int(np.searchsorted(D["t"], t930 - 300, side="right"))
    a = int(np.searchsorted(D["t"], C.sess_open(day)))
    if k <= a:
        return None
    px = float(D["c"][k - 1])
    f = C.feats(t930, 1, px, px + 1.0, day)
    if f is None:
        return None
    return {"cl": f["cl"], "inv": f["inv"], "score": f["cl"] + f["inv"], "atr": float(r["atr14"]), "px": px,
            "sess_hi": float(D["h"][a:k].max()), "sess_lo": float(D["l"][a:k].min())}


def grade(day: str):
    """Score the pre-session read of a finished session. Returns None if the session is not in the data (holiday / future)."""
    C = ctx()
    D = C._load()
    b = bias_at(day)
    if b is None:
        return None
    t930, t1600 = _ts(day, 9, 30), _ts(day, 16, 0)
    a = int(np.searchsorted(D["t"], C.sess_open(day)))
    k930 = int(np.searchsorted(D["t"], t930))
    k16 = int(np.searchsorted(D["t"], t1600))     # bars opening before 16:00
    if k16 - k930 < 60:                           # not a full RTH session in the data
        return None
    move = float(D["c"][k16 - 1]) - float(D["o"][k930])
    rng = float(D["h"][a:k16].max() - D["l"][a:k16].min())
    s = int(np.sign(b["score"]))
    return {"day": day, "bias": b["score"], "dir": s, "move_pts": round(move, 2), "up": bool(move > 0),
            "dir_hit": (bool(np.sign(move) == s) if s else None),
            "atr": round(b["atr"], 2), "range": round(rng, 2), "range_ratio": round(rng / b["atr"], 3),
            "range_inside": bool(0.6 <= rng / b["atr"] <= 1.4)}


def track(days):
    """Walk-forward record over sessions: bias hit rate vs 'always up' on the same days, range inside rate."""
    G = [g for g in (grade(d) for d in days) if g]
    called = [g for g in G if g["dir"]]
    hits = sum(1 for g in called if g["dir_hit"])
    up = sum(1 for g in called if g["up"])
    return {"sessions": len(G), "called": len(called), "hits": hits, "always_up_hits": up,
            "range_inside": sum(1 for g in G if g["range_inside"]),
            "first": G[0]["day"] if G else None, "last": G[-1]["day"] if G else None}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[1] if len(sys.argv) > 1 else (dt.date.today() - dt.timedelta(days=1)).isoformat())))
