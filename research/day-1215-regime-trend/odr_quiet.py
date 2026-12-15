"""PAPER module: Opening drive on a quiet overnight (ODR gated by H5). OFF by default. Not imported by server.py,
engine/live.py or engine/lit_live.py; nothing here sends orders. Rule frozen in DESIGN.md (commit 45b7120f1), survivor in
RESULT.md (OOS 2025-01..2026-12-11).

Rule (NQ 5m RTH bars, ET):
  quiet overnight: (overnight high - low) / ADR14 < median of that ratio over the prior 252 sessions (>= 120 needed)
  drive: |close of the 09:40 bar - 09:30 open| >= 0.15 x ADR14, and price went no more than 0.05 x ADR14 against it in 09:30-09:44
  entry: the 09:45 bar's open, with the drive; stop 1 tick beyond the 09:30-09:44 range (far side); one target 2R; flat 15:55
"""
from __future__ import annotations

import numpy as np

ENABLED = False          # paper only; the owner's yes is needed before anything wires this
TICK = 0.25


def quiet_overnight(on_high, on_low, adr, onr_history):
    """onr_history = (overnight range / ADR) of the PRIOR sessions only (most recent last)."""
    if adr is None or not np.isfinite(adr) or adr <= 0 or on_high is None:
        return None
    w = np.asarray(onr_history[-252:], float)
    w = w[np.isfinite(w)]
    if len(w) < 120:
        return None
    return bool((on_high - on_low) / adr < np.median(w))


def plan(o, h, l, c, adr, quiet):
    """o/h/l/c = today's RTH 5m bars so far (needs bars 0..2 closed and bar 3's open). Returns a dict or None."""
    if not quiet or len(o) < 4 or adr is None or not np.isfinite(adr):
        return None
    O, mv = o[0], c[2] - o[0]
    if abs(mv) < 0.15 * adr:
        return None
    d = 1 if mv > 0 else -1
    lo, hi = min(l[:3]), max(h[:3])
    if (O - lo if d > 0 else hi - O) > 0.05 * adr:
        return None
    entry = o[3]
    stop = lo - TICK if d > 0 else hi + TICK
    risk = (entry - stop) * d
    if risk < 4.0:
        return None
    return {"side": "long" if d > 0 else "short", "d": d, "entry": entry, "stop": stop, "target": entry + d * 2 * risk,
            "risk_pts": risk, "flat": "15:55"}


def micros(risk_pts, balance, floor, room_f=0.4, cost=2.90):
    """Owner-approved eval sizing: 0.4 x room per trade; 0 = skip."""
    return max(0, int(room_f * (balance - floor) // (risk_pts * 2.0 + cost)))
