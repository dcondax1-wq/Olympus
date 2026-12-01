"""Factory spec: Monday weekend gap, fade once the first half hour fails to extend (NQ 5m)."""
import numpy as np

DESIGN = {
    "name": "monday_weekend_gap",
    "hypothesis": "Monday's 09:30 open that gaps from Friday's RTH close by a meaningful share of ATR fills more often than weekday "
                  "gaps because weekend news is already priced in the Sunday session; once the first 30 minutes stop extending the "
                  "gap, fade toward Friday's close.",
    "new_angle": "Gap fill / gap fade (G1) was tested on all weekdays with the 09:30-10:00 range in its half away; this is Monday "
                 "only (weekend gap), requires the 30-min range NOT to extend beyond the first bar's extreme in the gap direction, "
                 "and targets Friday's RTH close.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"g": 0.1, "stop": "range"}, {"g": 0.25, "stop": "range"}, {"g": 0.1, "stop": "bar1"}, {"g": 0.25, "stop": "bar1"}],
    "expect_trades_week": 0.5,
}
TICK = 0.25


def signals(day_bars, context, params):
    if context["dow"] != 0 or not context.get("prev") or not context.get("atr_d"):
        return []
    pc = context["prev"].get("rth_close")
    if pc is None:
        return []
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(rth) < 6 or m[rth[0]] != 9 * 60 + 30:
        return []
    gap = o[rth[0]] - pc
    if abs(gap) < params["g"] * context["atr_d"]:
        return []
    i = rth[5]                                  # 09:55 bar close = first 30 min
    if m[i] != 9 * 60 + 55:
        return []
    first = rth[0]
    d = -1 if gap > 0 else 1
    if gap > 0:
        ext30, ext1 = h[rth[:6]].max(), h[first]
        if ext30 > ext1:                        # the gap kept extending after bar 1
            return []
        stop = (ext30 if params["stop"] == "range" else ext1) + TICK
        risk = stop - c[i]
        tgt = pc
        if risk > 0 and tgt < c[i]:
            return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "mon_gap_dn"}]
    else:
        ext30, ext1 = l[rth[:6]].min(), l[first]
        if ext30 < ext1:
            return []
        stop = (ext30 if params["stop"] == "range" else ext1) - TICK
        risk = c[i] - stop
        tgt = pc
        if risk > 0 and tgt > c[i]:
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "mon_gap_up"}]
    return []
