"""Factory spec: overnight inventory fade at the 09:30 open (NQ 5m)."""
import numpy as np

DESIGN = {
    "name": "overnight_inventory_fade",
    "hypothesis": "A one-sided overnight (18:00-09:25 ET) move that ends near its extreme leaves globex inventory that day traders "
                  "unload at 09:30; when the first RTH 5m bar closes against the overnight direction, fade it with the stop 1 tick "
                  "beyond that bar.",
    "new_angle": "Gap fills / opening gap fades / overnight-high-low sweep fades were rejected; this conditions on the overnight "
                 "move size (x ATR), where the open sits in the overnight range, and requires the first-bar reversal close, with a "
                 "tight first-bar stop and R target instead of a gap-fill target.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": 0.4, "r": 1.5}, {"k": 0.4, "r": 2.5}, {"k": 0.8, "r": 1.5}, {"k": 0.8, "r": 2.5}],
    "expect_trades_week": 2,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    atr = context.get("atr_d")
    if not atr:
        return []
    on = np.flatnonzero((day_bars["smod"] < 930))      # 18:00 -> 09:29
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(on) < 40 or len(rth) < 1:
        return []
    i = rth[0]
    if m[i] != 9 * 60 + 30 or on[-1] != i - 1:
        return []
    onh, onl, onc, ono = h[on].max(), l[on].min(), c[on][-1], o[on][0]
    rng = onh - onl
    if rng <= 0:
        return []
    mv = onc - ono
    if abs(mv) < params["k"] * atr:
        return []
    r = params["r"]
    if mv > 0 and (onc - onl) / rng >= 0.7 and c[i] < o[i]:       # overnight up, ends high, first bar red -> short
        stop = h[i] + TICK
        risk = stop - c[i]
        if risk > 0:
            return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - r * risk), "tag": "fade_up"}]
    if mv < 0 and (onh - onc) / rng >= 0.7 and c[i] > o[i]:
        stop = l[i] - TICK
        risk = c[i] - stop
        if risk > 0:
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + r * risk), "tag": "fade_dn"}]
    return []
