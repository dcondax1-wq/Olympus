"""Lane factory-3 spec 1: Hougaard Advanced School Run (4th 5m bar breakout). Paper research only."""
import numpy as np

DESIGN = {
    "name": "f3_school_run",
    "hypothesis": "Skipping the first 15 minutes of opening noise and trading the first break of the 09:45 5m bar's range (09:50 bar "
                  "if the 09:45 bar is tiny) catches the morning trend leg with a stop a third of an ORB30 stop.",
    "new_angle": "ORB 5/15/30 and IB breaks (anchored at 09:30) were rejected; this anchors on ONE later bar (Hougaard ASRS), stop "
                 "beyond that bar only, entry window to 11:00.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"exit": "2R", "cpr": False}, {"exit": "close", "cpr": False}, {"exit": "2R", "cpr": True}],
    "expect_trades_week": 4,
}
TICK = 0.25


def _cpr_w(s):
    if not s or s.get("rth_high") is None:
        return None
    H, L, C = s["rth_high"], s["rth_low"], s["rth_close"]
    P = (H + L + C) / 3.0
    BC = (H + L) / 2.0
    return abs(2 * P - BC - BC)


def signals(day_bars, context, params):
    m, o, h, l, c = day_bars["mod"], day_bars["o"], day_bars["h"], day_bars["l"], day_bars["c"]
    atr = context.get("atr_d")
    if not atr:
        return []
    if params["cpr"]:
        ws = [_cpr_w(s) for s in (context.get("daily") or [])[-21:-1]]
        ws = [w for w in ws if w is not None]
        w0 = _cpr_w(context.get("prev"))
        if w0 is None or len(ws) < 10 or w0 > np.percentile(ws, 33):
            return []
    first = [np.flatnonzero(m == t) for t in (570, 575, 580, 585, 590)]
    if any(len(x) == 0 for x in first[:4]):
        return []
    b = [int(x[0]) for x in first[:3]]
    mean3 = float(np.mean([h[k] - l[k] for k in b]))
    s = int(first[3][0])
    if h[s] - l[s] < 0.3 * mean3:
        if len(first[4]) == 0:
            return []
        s = int(first[4][0])
    hi, lo = float(h[s]), float(l[s])
    for i in range(s + 1, len(m)):
        if m[i] >= 11 * 60:
            break
        if c[i] > hi + TICK:
            stop = lo - TICK
            stop = min(stop, c[i] - 0.05 * atr)
            r = c[i] - stop
            tgt = float(c[i] + 2 * r) if params["exit"] == "2R" else None
            return [{"i": i, "dir": 1, "stop": float(stop), "target": tgt, "tag": "asrs_long"}]
        if c[i] < lo - TICK:
            stop = hi + TICK
            stop = max(stop, c[i] + 0.05 * atr)
            r = stop - c[i]
            tgt = float(c[i] - 2 * r) if params["exit"] == "2R" else None
            return [{"i": i, "dir": -1, "stop": float(stop), "target": tgt, "tag": "asrs_short"}]
    return []
