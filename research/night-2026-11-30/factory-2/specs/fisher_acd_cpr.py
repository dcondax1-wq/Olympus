"""Factory spec (lane factory-2, idea 8): Mark Fisher ACD (A-up / A-down acceptance) with pivot-range side + narrow-CPR gate. PAPER RESEARCH ONLY."""
import numpy as np

DESIGN = {
    "name": "fisher_acd_cpr",
    "hypothesis": "Two 5m closes beyond the 15-min opening range plus A (0.10-0.15 daily ATR), on the same side of the prior day's "
                  "pivot range, mark accepted value and a trend day; hold to the close with the stop past the OR midpoint.",
    "new_angle": "ORB 5/15/30 and IB breaks were rejected ungated; new = acceptance (2 closes past OR + A), pivot-range side, and a "
                 "narrow-CPR pre-open gate (Fisher, The Logical Trader; Ochoa, Secrets of a Pivot Boss).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 500, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"a": 0.10, "gate": "any"}, {"a": 0.10, "gate": "narrow"}, {"a": 0.15, "gate": "any"}, {"a": 0.15, "gate": "narrow"}],
    "expect_trades_week": 2,
}
TICK = 0.25


def _band(s):
    H, L, C = s.get("rth_high"), s.get("rth_low"), s.get("rth_close")
    if H is None or L is None or C is None:
        return None
    P, M = (H + L + C) / 3.0, (H + L) / 2.0
    return min(M, 2 * P - M), max(M, 2 * P - M), C


def signals(day_bars, context, params):
    prev, atr = context.get("prev"), context.get("atr_d")
    if not prev or not atr:
        return []
    bd = _band(prev)
    if bd is None:
        return []
    lo_b, hi_b, _ = bd
    if params["gate"] == "narrow":
        daily = context.get("daily") or []
        if len(daily) < 21:
            return []
        ref = []
        for s in daily[-21:-1]:
            x = _band(s)
            if x:
                ref.append((x[1] - x[0]) / x[2])
        if len(ref) < 15 or (hi_b - lo_b) / bd[2] >= np.percentile(ref, 25):
            return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    orb = np.flatnonzero((m >= 570) & (m < 585))
    if len(orb) < 3:
        return []
    orh, orl = h[orb].max(), l[orb].min()
    mid, A = (orh + orl) / 2.0, params["a"] * atr
    idx = np.flatnonzero((m >= 585) & (m < 690))
    for q in range(1, len(idx)):
        i, p = idx[q], idx[q - 1]
        if p != i - 1:
            continue
        if c[p] >= orh + A and c[i] >= orh + A and c[i] > hi_b:
            return [{"i": int(i), "dir": 1, "stop": float(mid - TICK), "target": None, "tag": "acd_a_up"}]
        if c[p] <= orl - A and c[i] <= orl - A and c[i] < lo_b:
            return [{"i": int(i), "dir": -1, "stop": float(mid + TICK), "target": None, "tag": "acd_a_down"}]
    return []
