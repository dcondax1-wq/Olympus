"""Lane factory-3 spec 3: Raschke 80-20 next-day failure. Paper research only."""
import numpy as np

DESIGN = {
    "name": "f3_raschke_8020",
    "hypothesis": "After an 80-20 one-way RTH day, a next-morning push beyond that day's extreme that fails back inside the range "
                  "is exhaustion; fading it to the prior midpoint pays.",
    "new_angle": "PDH/PDL sweeps and Turtle Soup were rejected unconditioned; this only trades the failed extension the day AFTER an "
                 "80-20 trend day (Raschke & Connors, Street Smarts).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"tgt": "mid"}, {"tgt": "2R"}],
    "expect_trades_week": 0.4,
}
TICK = 0.25


def signals(day_bars, context, params):
    p = context.get("prev")
    atr = context.get("atr_d")
    if not p or not atr or p.get("rth_high") is None or p.get("rth_open") is None:
        return []
    H, L, O, C = p["rth_high"], p["rth_low"], p["rth_open"], p["rth_close"]
    rg = H - L
    if rg <= 0:
        return []
    if (O - L) / rg <= 0.2 and (C - L) / rg >= 0.8:
        side = -1      # bull 80-20 -> short failure today
    elif (H - O) / rg <= 0.2 and (H - C) / rg >= 0.8:
        side = 1
    else:
        return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    mid = (H + L) / 2.0
    ext = 0.03 * atr
    hi, lo, armed = -np.inf, np.inf, False
    for i in range(len(m)):
        if not (570 <= m[i] < 11 * 60 + 30):   # session starts 18:00 (mod 1080): skip overnight, stop scanning after 11:25
            continue
        hi, lo = max(hi, h[i]), min(lo, l[i])
        if side < 0:
            armed = armed or hi >= H + ext
            if armed and c[i] < H:
                stop = hi + TICK
                r = stop - c[i]
                tgt = mid if params["tgt"] == "mid" else c[i] - 2 * r
                if tgt >= c[i]:
                    return []
                return [{"i": i, "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "8020_short"}]
        else:
            armed = armed or lo <= L - ext
            if armed and c[i] > L:
                stop = lo - TICK
                r = c[i] - stop
                tgt = mid if params["tgt"] == "mid" else c[i] + 2 * r
                if tgt <= c[i]:
                    return []
                return [{"i": i, "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "8020_long"}]
    return []
