"""Factory spec: after a WIDE overnight session that opens RTH near one end, fade the first close back through the 09:30 open
toward the overnight midpoint (NQ 5m). Pre-registered 2026-12-07 (night-weird)."""
import numpy as np

DESIGN = {
    "name": "wide_overnight_mid_revert",
    "hypothesis": "A wide overnight range (>= k x daily ATR) that leaves the 09:30 open in its top / bottom quarter is stretched "
                  "globex inventory; once RTH closes a 5m bar back through the 09:30 open (09:45-11:00), price tends to rotate to "
                  "the overnight midpoint.",
    "new_angle": "overnight_inventory_fade (factory 11-30, NO) faded the FIRST RTH bar with a tight first-bar stop on a one-sided "
                 "overnight MOVE; this gates on overnight RANGE width (the 'weird days' feature), waits 15 min, needs a close "
                 "through the 09:30 open, stops 1 tick beyond the RTH extreme and targets the overnight midpoint (or 2R).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": 0.6, "tgt": "mid"}, {"k": 0.6, "tgt": 2.0}, {"k": 0.9, "tgt": "mid"}, {"k": 0.9, "tgt": 2.0}],
    "expect_trades_week": 1,
}
TICK = 0.25


def signals(day_bars, context, params):
    atr = context.get("atr_d")
    if not atr:
        return []
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    on = np.flatnonzero(day_bars["smod"] < 930)
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(on) < 40 or len(rth) == 0 or m[rth[0]] != 9 * 60 + 30:
        return []
    onh, onl = h[on].max(), l[on].min()
    rng = onh - onl
    if rng < params["k"] * atr:
        return []
    op = o[rth[0]]
    loc = (op - onl) / rng
    if 0.25 < loc < 0.75:
        return []
    mid = (onh + onl) / 2.0
    hi, lo = -1e18, 1e18
    for i in rth:
        hi, lo = max(hi, h[i]), min(lo, l[i])
        if m[i] < 9 * 60 + 45:
            continue
        if m[i] >= 11 * 60:
            break
        if loc >= 0.75 and c[i] < op:                       # opened high in a wide overnight, closes back below the open -> short
            stop = hi + TICK
            risk = stop - c[i]
            tgt = mid if params["tgt"] == "mid" else c[i] - params["tgt"] * risk
            if risk > 0 and tgt < c[i]:
                return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "revert_dn"}]
            return []
        if loc <= 0.25 and c[i] > op:
            stop = lo - TICK
            risk = c[i] - stop
            tgt = mid if params["tgt"] == "mid" else c[i] + params["tgt"] * risk
            if risk > 0 and tgt > c[i]:
                return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "revert_up"}]
            return []
    return []
