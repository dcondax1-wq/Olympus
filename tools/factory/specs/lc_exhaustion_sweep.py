"""Factory round 3 spec: London-close sweep of the day's extreme once the day's range room is used up (NQ 5m). PAPER ONLY."""
import numpy as np

DESIGN = {
    "name": "lc_exhaustion_sweep",
    "hypothesis": "Day range is forecastable (Market Brain 2026-12-02): once the session (18:00 ->) has already travelled k x the "
                  "14-day ADR, a new session extreme made at 10:30-11:30 (London close, European desks square up) that closes back "
                  "inside is a stop run with no room left to extend; fade it. Stop 1 tick beyond the sweep bar's extreme, one target "
                  "(session midpoint, or 2R).",
    "new_angle": "LIT fades London liquidity sweeps with no range gate (79% of trades 02-08); DAPHNE / ICT sweep fades used prior "
                 "levels. Here the swept level is the day's own extreme and the gate is 'range room used up' (ADR multiple), only "
                 "at the London close.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": 0.7, "tgt": "mid"}, {"k": 0.7, "tgt": "2r"}, {"k": 0.85, "tgt": "mid"}, {"k": 0.85, "tgt": "2r"}],
    "expect_trades_week": 2,
}
TICK = 0.25
WIN = (10 * 60 + 30, 11 * 60 + 30)


def signals(day_bars, context, params):
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    adr = context.get("atr_d")
    if not adr:
        return []
    for i in np.flatnonzero((m >= WIN[0]) & (m < WIN[1])):
        i = int(i)
        if i < 1:
            continue
        hp, lp = h[:i].max(), l[:i].min()
        if hp - lp < params["k"] * adr:
            continue
        if h[i] > hp and c[i] < hp:                         # swept the session high, closed back inside
            stop = h[i] + TICK
            risk = stop - c[i]
            tgt = (h[i] + lp) / 2 if params["tgt"] == "mid" else c[i] - 2 * risk
            if risk > 0 and c[i] - tgt >= risk:
                return [{"i": i, "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "hi_sweep"}]
        elif l[i] < lp and c[i] > lp:
            stop = l[i] - TICK
            risk = c[i] - stop
            tgt = (l[i] + hp) / 2 if params["tgt"] == "mid" else c[i] + 2 * risk
            if risk > 0 and tgt - c[i] >= risk:
                return [{"i": i, "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "lo_sweep"}]
    return []
