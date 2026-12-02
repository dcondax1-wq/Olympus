"""Factory round 3 spec: NY-afternoon run of the day's untaken equal highs / lows (NQ 5m). PAPER RESEARCH ONLY."""
import numpy as np

DESIGN = {
    "name": "pm_eqh_run",
    "hypothesis": "Equal highs / lows get run more often than they hold (Market Brain 2026-12-02); when the day's RTH equal highs (lows) "
                  "are still untaken at 13:30-15:15, the day still has range room to reach them and a 5m bar pushes toward them, "
                  "price runs the pool. Stop 1 tick beyond the push's structure low (high), one target = the pool (fills only if "
                  "it trades 1 tick through, i.e. the pool is really run).",
    "new_angle": "Equal highs/lows were only used as TARGETS for LIT/ATLAS (dol-targets / dol-engine 2026-12-01); never as an "
                 "afternoon entry family of their own, and never gated on range room.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"tol": 0.03, "minrr": 1.0}, {"tol": 0.03, "minrr": 2.0}, {"tol": 0.06, "minrr": 1.0}, {"tol": 0.06, "minrr": 2.0}],
    "expect_trades_week": 2,
}
TICK = 0.25


def _pools(h, idx, tol, hi=True):
    """Equal-pivot pools among bars idx (confirmed: 2 bars each side, all inside idx). Returns [(level, k2)]."""
    x = h if hi else -h
    piv = []
    for j in range(2, len(idx) - 2):
        k = idx[j]
        if x[k] > max(x[idx[j - 2]], x[idx[j - 1]]) and x[k] >= max(x[idx[j + 1]], x[idx[j + 2]]):
            piv.append(k)
    out = []
    for a in range(len(piv)):
        for b in range(a + 1, len(piv)):
            k1, k2 = piv[a], piv[b]
            if k2 - k1 < 3 or abs(x[k1] - x[k2]) > tol:
                continue
            if x[k1 + 1:k2].max() >= min(x[k1], x[k2]):
                continue
            out.append((max(x[k1], x[k2]), k2))
    return out


def signals(day_bars, context, params):
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    adr = context.get("atr_d")
    if not adr:
        return []
    tol = params["tol"] * adr
    rth = np.flatnonzero(m >= 570)
    if len(rth) == 0:
        return []
    r0 = int(rth[0])
    for i in np.flatnonzero((m >= 13 * 60 + 30) & (m < 15 * 60 + 15)):
        i = int(i)
        if i < 1:
            continue
        room = adr - (h[:i + 1].max() - l[:i + 1].min())
        idx = np.arange(r0, i + 1)
        best = None
        if c[i] > h[i - 1]:                                   # push up -> equal highs above
            stop = min(l[i - 1], l[i]) - TICK
            risk = c[i] - stop
            for lvl, k2 in _pools(h, idx, tol, True):
                if h[k2 + 1:i + 1].max() >= lvl:            # already run
                    continue
                dist = lvl - c[i]
                if risk > 0 and dist > 0 and dist <= room and dist >= params["minrr"] * risk and (best is None or dist < best[0]):
                    best = (dist, 1, stop, lvl)
        elif c[i] < l[i - 1]:                                 # push down -> equal lows below
            stop = max(h[i - 1], h[i]) + TICK
            risk = stop - c[i]
            for nlvl, k2 in _pools(l, idx, tol, False):
                lvl = -nlvl
                if l[k2 + 1:i + 1].min() <= lvl:
                    continue
                dist = c[i] - lvl
                if risk > 0 and dist > 0 and dist <= room and dist >= params["minrr"] * risk and (best is None or dist < best[0]):
                    best = (dist, -1, stop, lvl)
        if best:
            _, d, stop, lvl = best
            return [{"i": i, "dir": d, "stop": float(stop), "target": float(lvl), "tag": "eqh_run" if d > 0 else "eql_run"}]
    return []
