"""Factory spec: lunch-range break in the direction of the morning (NQ 5m)."""
import numpy as np

DESIGN = {
    "name": "midday_range_break",
    "hypothesis": "After a directional morning (09:30-11:30), the 11:30-13:00 lunch range is a pause; a 5m close beyond it in the "
                  "morning's direction between 13:00 and 15:00 restarts the trend. Stop 1 tick beyond the lunch range's other side "
                  "or its midpoint; target in R.",
    "new_angle": "ORB / IB / opening range breaks were tested; the lunch-hour range as the base and the morning direction as the "
                 "filter was not (grep midday / lunch: only one unrelated mention).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"stop": "other", "r": 1.5}, {"stop": "other", "r": 2.5}, {"stop": "mid", "r": 1.5}, {"stop": "mid", "r": 2.5}],
    "expect_trades_week": 2,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    am = np.flatnonzero((m >= 9 * 60 + 30) & (m < 11 * 60 + 30))
    lu = np.flatnonzero((m >= 11 * 60 + 30) & (m < 13 * 60))
    if len(am) < 20 or len(lu) < 16:
        return []
    move = c[am[-1]] - o[am[0]]
    hi, lo = h[lu].max(), l[lu].min()
    for i in np.flatnonzero((m >= 13 * 60) & (m < 15 * 60)):
        if move > 0 and c[i] > hi:
            stop = (lo if params["stop"] == "other" else (hi + lo) / 2) - TICK
            risk = c[i] - stop
            if risk > 0:
                return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + params["r"] * risk), "tag": "mid_long"}]
            return []
        if move < 0 and c[i] < lo:
            stop = (hi if params["stop"] == "other" else (hi + lo) / 2) + TICK
            risk = stop - c[i]
            if risk > 0:
                return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - params["r"] * risk), "tag": "mid_short"}]
            return []
    return []
