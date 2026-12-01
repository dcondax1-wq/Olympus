"""Lane factory-1 spec 1: Larry Williams volatility breakout from the RTH open (PAPER RESEARCH ONLY)."""
import numpy as np

DESIGN = {
    "name": "f1_williams_vbo",
    "hypothesis": "A 5m close more than k x the prior RTH range away from the RTH open marks a trend day on NQ; enter that side "
                  "(first side only, 09:35-12:00) with the stop 1 tick beyond the RTH open and hold to the close (or 3R).",
    "new_angle": "Crabel stretch (popular classic 2026-11-23) used the average open-to-extreme stretch and a fixed target; this "
                 "scales by the prior day's full RTH range (Williams K 0.35-0.6), stops at the open and holds to 15:55.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 1000, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": k, "exit": x} for k in (0.35, 0.5, 0.6) for x in ("close", "3R")],
    "expect_trades_week": 2.5,
}
TICK = 0.25


def signals(day_bars, context, params):
    prev = context.get("prev")
    if not prev or prev.get("rth_high") is None:
        return []
    m, o, c = day_bars["mod"], day_bars["o"], day_bars["c"]
    b0 = np.flatnonzero(m == 570)
    if len(b0) == 0:
        return []
    op = float(o[b0[0]])
    rng = float(prev["rth_high"] - prev["rth_low"])
    if rng <= 0:
        return []
    up, dn = op + params["k"] * rng, op - params["k"] * rng
    for i in np.flatnonzero((m >= 570) & (m <= 715)):
        d = 1 if c[i] >= up else (-1 if c[i] <= dn else 0)
        if d == 0:
            continue
        stop = op - TICK if d == 1 else op + TICK
        tgt = None
        if params["exit"] == "3R":
            tgt = float(c[i] + 3.0 * (c[i] - stop))
        return [{"i": int(i), "dir": d, "stop": float(stop), "target": tgt, "tag": f"wvbo_{'L' if d > 0 else 'S'}"}]
    return []
