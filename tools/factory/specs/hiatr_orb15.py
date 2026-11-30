"""Factory spec: EMPIRE breakout V2 (research/empire/breakout, branch empire-breakout). PAPER RESEARCH ONLY.
Opening-range (15 min) breakout, traded only when NQ's recent range is >= 1.25x normal (LIT's starved weeks)."""
import numpy as np

DESIGN = {
    "name": "hiatr_orb15",
    "hypothesis": "When NQ ranges ~1.5-2x normal, LIT's 80-pt stop cap starves it; 15-min opening-range breaks follow through "
                  "more in those weeks, so a gated ORB fills the LIT-idle days.",
    "new_angle": "ORB 15/30 was rejected ungated (TESTED_AND_REJECTED: textbook / edge-hunt lanes). New: a causal high-range "
                 "gate (mean RTH range of the last 5 sessions >= 1.25x the 30-session median). The 250-session 5m-ATR gate of "
                 "research/empire/breakout/DESIGN.md is approximated with the 30 sessions the factory context gives.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 400, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"gate": 1.25, "tgt_r": 2.0}],
    "expect_trades_week": 1.5,
}


def signals(day_bars, context, params):
    daily = context.get("daily") or []
    if len(daily) < 30:
        return []
    rng = np.array([d["rth_high"] - d["rth_low"] for d in daily], float)
    if rng[-5:].mean() < params["gate"] * np.median(rng):
        return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    orb = np.where((m >= 570) & (m < 585))[0]
    if len(orb) < 3:
        return []
    hi, lo = h[orb].max(), l[orb].min()
    for i in np.where((m >= 585) & (m <= 715))[0]:
        if c[i] > hi or c[i] < lo:
            d = 1 if c[i] > hi else -1
            stop = (l[i] - 0.25) if d > 0 else (h[i] + 0.25)
            risk = (c[i] - stop) * d              # target set off the signal close (entry is the next open)
            return [{"i": int(i), "dir": d, "stop": float(stop), "target": float(c[i] + params["tgt_r"] * risk * d),
                     "tag": "hiatr_orb15_long" if d > 0 else "hiatr_orb15_short"}]
    return []
