"""Factory round 3 spec: NY-afternoon break toward an untaken prior level that the day still has range room to reach. PAPER ONLY."""
import numpy as np

DESIGN = {
    "name": "pm_room_level_draw",
    "hypothesis": "Day range is forecastable and which prior levels get taken is forecastable (Market Brain 2026-12-02), direction "
                  "is not: so trade only TOWARD the nearest untaken level (prior-day high/low, overnight high/low) when the day "
                  "still has range room (14-day ADR minus range so far) to reach it. At 13:30-15:15 a 5m close beyond the "
                  "12:30-13:30 range toward that level starts the draw; stop 1 tick beyond the base range's other side (or its "
                  "middle), one target = the level.",
    "new_angle": "midday_range_break (rejected) traded the lunch break in the MORNING's direction with an R target; here direction "
                 "and target come only from the nearest untaken level inside the remaining range room (no trend guess).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"stop": "other", "minrr": 1.0}, {"stop": "other", "minrr": 1.5}, {"stop": "mid", "minrr": 1.0},
                 {"stop": "mid", "minrr": 1.5}],
    "expect_trades_week": 2,
}
TICK = 0.25
BASE = (12 * 60 + 30, 13 * 60 + 30)
WIN = (13 * 60 + 30, 15 * 60 + 15)


def signals(day_bars, context, params):
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    adr, prev = context.get("atr_d"), context.get("prev")
    if not adr or not prev:
        return []
    sm = (m - 1080) % 1440
    on = np.flatnonzero(sm < 930)
    base = np.flatnonzero((m >= BASE[0]) & (m < BASE[1]))
    rth = np.flatnonzero((m >= 570) & (m < 960))
    if len(on) == 0 or len(base) < 6 or len(rth) == 0:
        return []
    onh, onl = h[on].max(), l[on].min()
    bh, bl = h[base].max(), l[base].min()
    r0 = int(rth[0])
    for i in np.flatnonzero((m >= WIN[0]) & (m < WIN[1])):
        i = int(i)
        hi, lo = h[:i + 1].max(), l[:i + 1].min()
        room = adr - (hi - lo)
        rh, rl = h[r0:i + 1].max(), l[r0:i + 1].min()
        if c[i] > bh:
            ups = [x for x, taken in ((prev["high"], hi >= prev["high"]), (onh, rh >= onh)) if not taken and x > c[i]]
            if not ups:
                continue
            lvl = min(ups)
            stop = (bl if params["stop"] == "other" else (bh + bl) / 2) - TICK
            risk, dist = c[i] - stop, lvl - c[i]
            if risk > 0 and dist <= room and dist >= params["minrr"] * risk:
                return [{"i": i, "dir": 1, "stop": float(stop), "target": float(lvl), "tag": "draw_up"}]
        elif c[i] < bl:
            dns = [x for x, taken in ((prev["low"], lo <= prev["low"]), (onl, rl <= onl)) if not taken and x < c[i]]
            if not dns:
                continue
            lvl = max(dns)
            stop = (bh if params["stop"] == "other" else (bh + bl) / 2) + TICK
            risk, dist = stop - c[i], c[i] - lvl
            if risk > 0 and dist <= room and dist >= params["minrr"] * risk:
                return [{"i": i, "dir": -1, "stop": float(stop), "target": float(lvl), "tag": "draw_dn"}]
    return []
