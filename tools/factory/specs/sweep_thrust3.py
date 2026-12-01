"""Factory spec: 3-bar thrust after a 2-hour liquidity sweep (NQ 5m RTH)."""
import numpy as np

DESIGN = {
    "name": "sweep_thrust3",
    "hypothesis": "A 5m bar that takes out the prior 2-hour low (high) and is followed by three consecutive closes up (down) with a "
                  "total thrust larger than normal shows displacement away from the swept liquidity; enter the thrust's close with "
                  "the stop 1 tick beyond the sweep extreme.",
    "new_angle": "LIT itself waits for a CISD and an FVG after the sweep; here the trigger is a bare 3-bar displacement (no CISD / "
                 "FVG / inducement) measured against the median bar, a cheaper cousin never tested stand-alone (idea mill used "
                 "3-bar reversal, not thrust-after-sweep).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": 0.6, "r": 2.0}, {"k": 0.6, "r": 3.0}, {"k": 0.9, "r": 2.0}, {"k": 0.9, "r": 3.0}],
    "expect_trades_week": 3,
}
TICK = 0.25
LOOK = 24


def signals(day_bars, context, params):
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    n = len(c)
    out = []
    last = -99
    for i in range(LOOK + 4, n):
        if m[i] < 9 * 60 + 45 or m[i] >= 15 * 60:
            continue
        if i - last < 6:
            continue
        bars = np.arange(i - 3, i + 1)               # j = i-3 is the sweep bar, i-2..i the thrust
        j = i - 3
        prior = slice(j - LOOK, j)
        m20 = float(np.mean(h[j - 20:j] - l[j - 20:j]))
        if m20 <= 0:
            continue
        if l[j] < l[prior].min() and c[i] > c[i - 1] > c[i - 2] > c[j] and c[i] - c[j] >= params["k"] * 3 * m20:
            stop = l[j] - TICK
            risk = c[i] - stop
            if risk > 0:
                out.append({"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + params["r"] * risk), "tag": "sweep_up"})
                last = i
                continue
        if h[j] > h[prior].max() and c[i] < c[i - 1] < c[i - 2] < c[j] and c[j] - c[i] >= params["k"] * 3 * m20:
            stop = h[j] + TICK
            risk = stop - c[i]
            if risk > 0:
                out.append({"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - params["r"] * risk), "tag": "sweep_dn"})
                last = i
    return out
