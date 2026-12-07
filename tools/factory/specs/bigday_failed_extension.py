"""Factory spec: the day after an outsized RTH range day, fade a failed push beyond that day's RTH high / low (NQ 5m).
Pre-registered 2026-12-07 (night-weird, owner: "we have been having weird days, we need more")."""
import numpy as np

DESIGN = {
    "name": "bigday_failed_extension",
    "hypothesis": "After an outsized RTH range day (>= g x the 20-day median range) the next morning tends to balance inside it: a "
                  "push beyond the big day's RTH high / low that closes back inside on 5m is trapped breakout flow; fade it with the "
                  "stop 1 tick beyond the push extreme.",
    "new_angle": "PDH/PDL sweeps live inside LIT (with inducement / displacement gates); size rules 'the day after' were rejected. "
                 "This is a stand-alone, regime-gated (only after a wide day) failed-extension fade in the NY morning 09:35-12:00 "
                 "with a mean target (the big day's RTH midpoint) or 2.5R; not tested before.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"g": 1.5, "tgt": "mid"}, {"g": 1.5, "tgt": 2.5}, {"g": 1.8, "tgt": "mid"}, {"g": 1.8, "tgt": 2.5}],
    "expect_trades_week": 1,
}
TICK = 0.25


def signals(day_bars, context, params):
    prev, daily = context.get("prev"), context.get("daily") or []
    if not prev or len(daily) < 21 or prev.get("rth_high") is None:
        return []
    rngs = [d["rth_high"] - d["rth_low"] for d in daily[-21:-1] if d.get("rth_high") is not None]
    if len(rngs) < 15:
        return []
    ph, pl = prev["rth_high"], prev["rth_low"]
    if ph - pl < params["g"] * float(np.median(rngs)):
        return []
    mid = (ph + pl) / 2.0
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(rth) == 0:
        return []
    hi, lo = -1e18, 1e18
    for i in rth:
        hi, lo = max(hi, h[i]), min(lo, l[i])
        if m[i] < 9 * 60 + 35:
            continue
        if m[i] >= 12 * 60:
            break
        if hi > ph and c[i] < ph and h[i] >= ph:           # pushed above the big day's high, 5m close back inside -> short
            stop = hi + TICK
            risk = stop - c[i]
            tgt = mid if params["tgt"] == "mid" else c[i] - params["tgt"] * risk
            if risk > 0 and tgt < c[i]:
                return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "fade_high"}]
        if lo < pl and c[i] > pl and l[i] <= pl:
            stop = lo - TICK
            risk = c[i] - stop
            tgt = mid if params["tgt"] == "mid" else c[i] + params["tgt"] * risk
            if risk > 0 and tgt > c[i]:
                return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "fade_low"}]
    return []
