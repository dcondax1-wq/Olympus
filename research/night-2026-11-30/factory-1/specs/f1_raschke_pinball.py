"""Lane factory-1 spec 2: Raschke & Connors Momentum Pinball (PAPER RESEARCH ONLY)."""
import numpy as np

DESIGN = {
    "name": "f1_raschke_pinball",
    "hypothesis": "After 2-day momentum exhaustion (LBR/RSI = RSI(3) of the 2-day RTH close change < 30 or > 70) the next "
                  "session's break of its first-hour range in the reversal direction (10:30-13:00) carries to the close.",
    "new_angle": "Not in TESTED_AND_REJECTED (Connors RSI(2) is a different oscillator on intraday bars, entered on the "
                 "oscillator itself); this is a daily 2-day-ROC RSI that only sets the side, entered on a first-hour break.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 1000, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"lo": lo, "hi": hi, "exit": x} for (lo, hi) in ((30, 70), (25, 75)) for x in ("close", "2R")],
    "expect_trades_week": 1.1,
}
TICK = 0.25


def _wilder_rsi(x, n=3):
    d = np.diff(np.asarray(x, float))
    if len(d) < n + 5:
        return None
    up, dn = np.clip(d, 0, None), np.clip(-d, 0, None)
    au, ad = up[:n].mean(), dn[:n].mean()
    for k in range(n, len(d)):
        au = (au * (n - 1) + up[k]) / n
        ad = (ad * (n - 1) + dn[k]) / n
    if ad == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + au / ad)


def lbr_rsi(daily):
    cl = np.array([s["rth_close"] for s in daily if s.get("rth_close") is not None], float)
    if len(cl) < 12:
        return None
    roc = cl[2:] - cl[:-2]
    return _wilder_rsi(roc, 3)


def signals(day_bars, context, params):
    r = lbr_rsi(context.get("daily") or [])
    if r is None:
        return []
    side = 1 if r < params["lo"] else (-1 if r > params["hi"] else 0)
    if side == 0:
        return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    fh = np.flatnonzero((m >= 570) & (m < 630))
    if len(fh) < 6 or m[fh[0]] != 570:
        return []
    hi, lo = float(h[fh].max()), float(l[fh].min())
    for i in np.flatnonzero((m >= 630) & (m <= 775)):
        if side == 1 and c[i] > hi:
            stop = lo - TICK
        elif side == -1 and c[i] < lo:
            stop = hi + TICK
        else:
            continue
        tgt = float(c[i] + 2.0 * (c[i] - stop)) if params["exit"] == "2R" else None
        return [{"i": int(i), "dir": side, "stop": float(stop), "target": tgt, "tag": f"pinball_{'L' if side > 0 else 'S'}"}]
    return []
