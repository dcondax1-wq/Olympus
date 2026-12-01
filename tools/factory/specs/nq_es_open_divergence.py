"""Factory spec: NQ vs ES divergence in the first 25 minutes (NQ trades, ES is the reference)."""
import numpy as np

DESIGN = {
    "name": "nq_es_open_divergence",
    "hypothesis": "When NQ and ES move apart in the first 25 minutes of RTH (one up, the other flat/down, or a big relative gap), the "
                  "laggard/leader spread closes; trade NQ toward ES's direction at 09:55 with the stop 1 tick beyond NQ's opening "
                  "range extreme.",
    "new_angle": "SMT in the lab was a sweep-based trigger (ICT) and 'NQ/ES relative strength at 10:00' was tested as a continuation "
                 "of the stronger index inside BLITZ/e2; this fades the spread toward ES's direction with a spread z in %, 1 trade a day.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "other_symbols": ["ES"],
    "variants": [{"bp": 10, "r": 1.5}, {"bp": 10, "r": 2.5}, {"bp": 20, "r": 1.5}, {"bp": 20, "r": 2.5}],
    "expect_trades_week": 2,
}
TICK = 0.25


def signals(day_bars, context, params):
    es = (context.get("other") or {}).get("ES")
    if es is None:
        return []
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    a = np.flatnonzero((m >= 9 * 60 + 30) & (m < 9 * 60 + 55))
    if len(a) < 5 or m[a[0]] != 9 * 60 + 30:
        return []
    i = a[4]
    if m[i] != 9 * 60 + 50:            # 5th bar of RTH (09:50 bar closes 09:55)
        return []
    t0, t1 = day_bars["t"][a[0]], day_bars["t"][i]
    et = es["t"]
    j0, j1 = np.searchsorted(et, t0), np.searchsorted(et, t1)
    if j0 >= len(et) or j1 >= len(et) or et[j0] != t0 or et[j1] != t1:
        return []
    nq_ret = (c[i] / o[a[0]] - 1) * 1e4
    es_ret = (es["c"][j1] / es["o"][j0] - 1) * 1e4
    gap = es_ret - nq_ret                  # >0 : NQ lags ES
    if abs(gap) < params["bp"]:
        return []
    r = params["r"]
    if gap > 0:                            # NQ lags ES up -> long NQ
        stop = l[a[:5]].min() - TICK
        risk = c[i] - stop
        if risk > 0:
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(c[i] + r * risk), "tag": "nq_lags_es"}]
    else:
        stop = h[a[:5]].max() + TICK
        risk = stop - c[i]
        if risk > 0:
            return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(c[i] - r * risk), "tag": "nq_leads_es"}]
    return []
