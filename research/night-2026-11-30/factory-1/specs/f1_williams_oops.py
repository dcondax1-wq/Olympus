"""Lane factory-1 spec 4: Larry Williams 'Oops' (gap outside yesterday's range, traded back through) (PAPER RESEARCH ONLY)."""
import numpy as np

DESIGN = {
    "name": "f1_williams_oops",
    "hypothesis": "An RTH open outside yesterday's RTH range that trades back inside it (first 5m close back through the prior "
                  "low/high by 11:30) is a failed gap; trade toward the gap fill with the stop 1 tick beyond the day's extreme.",
    "new_angle": "Plain gap fades / gap fill were rejected (E2, popular classic); Oops acts only after price is back inside the "
                 "prior RTH range, with a structural stop at the session extreme so far; cousin of the G1 paper lead.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 1000, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"g": g, "tgt": t} for g in (0.0, 0.1) for t in ("fill", "2R")],
    "expect_trades_week": 0.85,
}
TICK = 0.25


def signals(day_bars, context, params):
    prev = context.get("prev")
    atr = context.get("atr_d")
    if not prev or prev.get("rth_high") is None or not atr:
        return []
    m, o, h, l, c = day_bars["mod"], day_bars["o"], day_bars["h"], day_bars["l"], day_bars["c"]
    b = np.flatnonzero(m == 570)
    if len(b) == 0:
        return []
    b0 = int(b[0])
    op = float(o[b0])
    pl, ph, pc = float(prev["rth_low"]), float(prev["rth_high"]), float(prev["rth_close"])
    if op < pl - params["g"] * atr:
        d = 1
    elif op > ph + params["g"] * atr:
        d = -1
    else:
        return []
    for i in np.flatnonzero((m >= 570) & (m <= 685)):
        if d == 1 and c[i] >= pl + TICK:
            stop = float(l[b0:i + 1].min() - TICK)
        elif d == -1 and c[i] <= ph - TICK:
            stop = float(h[b0:i + 1].max() + TICK)
        else:
            continue
        tgt = pc if params["tgt"] == "fill" else float(c[i] + 2.0 * (c[i] - stop))
        return [{"i": int(i), "dir": d, "stop": stop, "target": float(tgt), "tag": f"oops_{'L' if d > 0 else 'S'}"}]
    return []
