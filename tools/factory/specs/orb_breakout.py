"""Example spec: NQ opening-range breakout (factory calibration; ORB variants were rejected in edge-hunt lane A 2026-11-22)."""
import numpy as np

DESIGN = {
    "name": "orb_breakout",
    "hypothesis": "The first 5m close outside the NY opening range (09:30) starts a trend leg; stop 1 tick beyond the "
                  "breakout bar's other extreme, one target in R.",
    "new_angle": "factory example / calibration only: lane A used a stop beyond the whole range and 2R; here the stop is "
                 "the breakout bar and the 1-a-day first break before 11:30",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"or_min": 15, "r": 2.0}, {"or_min": 15, "r": 3.0}, {"or_min": 30, "r": 2.0}, {"or_min": 30, "r": 3.0}],
    "expect_trades_week": 4,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    a, z = 9 * 60 + 30, 9 * 60 + 30 + params["or_min"]
    rng = np.flatnonzero((m >= a) & (m < z))
    if len(rng) == 0:
        return []
    hi, lo = h[rng].max(), l[rng].min()
    for i in np.flatnonzero((m >= z) & (m < 11 * 60 + 30)):
        if c[i] > hi:
            stop = l[i] - TICK
            risk = c[i] - stop
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + params["r"] * risk), "tag": "orb_long"}]
        if c[i] < lo:
            stop = h[i] + TICK
            risk = stop - c[i]
            return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - params["r"] * risk), "tag": "orb_short"}]
    return []
