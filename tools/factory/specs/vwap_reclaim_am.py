"""Factory spec: first-hour RTH VWAP reclaim (NQ 5m)."""
import numpy as np

DESIGN = {
    "name": "vwap_reclaim_am",
    "hypothesis": "After NQ spends several 5m closes on the wrong side of the RTH VWAP in the first two hours, the first close back "
                  "through VWAP is the market accepting the opening-drive side again; trade the reclaim with the stop 1 tick beyond "
                  "the pullback extreme.",
    "new_angle": "VWAP was only tested as 2-SD band fade/momentum and trend pullback (popular_classic, idea mill, vwap_fade). A "
                 "time-boxed reclaim of the VWAP LINE itself after a sustained excursion was never tested.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"n": 3, "r": 1.5}, {"n": 3, "r": 2.5}, {"n": 6, "r": 1.5}, {"n": 6, "r": 2.5}],
    "expect_trades_week": 2,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c, v = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["v"]
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(rth) < 3:
        return []
    tp = (h[rth] + l[rth] + c[rth]) / 3.0
    w = np.maximum(v[rth], 1.0)
    vw = np.cumsum(tp * w) / np.cumsum(w)
    n_need, r = params["n"], params["r"]
    side, run, ext = 0, 0, None          # side of the current run vs VWAP, its length, its extreme (low for below, high for above)
    for q in range(len(rth)):
        i = rth[q]
        if m[i] >= 11 * 60 + 30:
            break
        sd = 1 if c[i] > vw[q] else (-1 if c[i] < vw[q] else 0)
        if sd == 0:
            continue
        if sd == side:
            run += 1
            ext = min(ext, l[i]) if sd < 0 else max(ext, h[i])
            continue
        if side != 0 and run >= n_need:
            if sd > 0:
                stop = ext - TICK
                risk = c[i] - stop
                if risk > 0:
                    return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + r * risk), "tag": "reclaim_long"}]
            else:
                stop = ext + TICK
                risk = stop - c[i]
                if risk > 0:
                    return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - r * risk), "tag": "reclaim_short"}]
        side, run = sd, 1
        ext = l[i] if sd < 0 else h[i]
    return []
