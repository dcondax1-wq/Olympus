"""Factory round 3 spec: Sunday-evening (18:00 reopen) gap back to Friday's settle (NQ 5m). PAPER RESEARCH ONLY."""
import numpy as np

DESIGN = {
    "name": "sunday_gap_settle",
    "hypothesis": "Gaps back to the prior settle are forecastable by size (Market Brain 2026-12-02: < 0.1 ADR 91% fill, 0.25-0.5 "
                  "ADR 46%). At the Sunday 18:00 reopen, a gap of g x ADR from Friday's 16:00 settle that has not filled after the "
                  "first 15 / 30 minutes is faded back to the settle. Stop 1 tick beyond the gap-side extreme of the Sunday open so "
                  "far, one target = Friday's settle, time exit 02:00 ET (before LIT's London window).",
    "new_angle": "monday_weekend_gap (rejected) traded Monday's 09:30 RTH gap; third-strategy hunt faded the weekday 16-17 "
                 "post-close move at the 18:00 reopen. The Sunday-evening weekend gap to settle, sized by ADR, was not tested.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"g": [0.05, 0.25], "bars": 3}, {"g": [0.05, 0.25], "bars": 6}, {"g": [0.1, 0.5], "bars": 3},
                 {"g": [0.1, 0.5], "bars": 6}],
    "expect_trades_week": 0.5,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    adr, prev = context.get("atr_d"), context.get("prev")
    if context.get("dow") != 0 or not adr or not prev or prev.get("rth_close") is None:
        return []
    if m[0] != 18 * 60:
        return []
    i = params["bars"] - 1                              # signal at the close of the 3rd / 6th bar (18:15 / 18:30)
    if len(c) <= i or m[i] != 18 * 60 + 5 * i:
        return []
    settle = prev["rth_close"]
    gap = o[0] - settle
    g0, g1 = params["g"]
    if not (g0 * adr <= abs(gap) <= g1 * adr):
        return []
    if gap > 0:
        if l[:i + 1].min() <= settle:                   # already filled
            return []
        stop = h[:i + 1].max() + TICK
        risk, dist = stop - c[i], c[i] - settle
        if risk > 0 and dist >= 0.75 * risk:
            return [{"i": i, "dir": -1, "stop": float(stop), "target": float(settle), "exit_mod": 120, "tag": "gap_up_fade"}]
    else:
        if h[:i + 1].max() >= settle:
            return []
        stop = l[:i + 1].min() - TICK
        risk, dist = c[i] - stop, settle - c[i]
        if risk > 0 and dist >= 0.75 * risk:
            return [{"i": i, "dir": 1, "stop": float(stop), "target": float(settle), "exit_mod": 120, "tag": "gap_dn_fade"}]
    return []
