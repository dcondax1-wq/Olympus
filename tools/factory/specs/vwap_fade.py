"""Example spec: NQ RTH VWAP band fade (sweep outside the band, close back inside, target VWAP)."""
import numpy as np

DESIGN = {
    "name": "vwap_fade",
    "hypothesis": "A 5m bar that pokes outside the RTH VWAP +-k sd band and the next close back inside is a failed "
                  "extension; fade it to VWAP with the stop 1 tick beyond the poke's extreme.",
    "new_angle": "factory example: idea mill v2/v3 tested VWAP sd bands as MOMENTUM (rejected); this is the fade with a "
                 "structural stop at the sweep extreme and VWAP as the single target",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"k": 2.0, "max_day": 1}, {"k": 2.5, "max_day": 1}, {"k": 2.0, "max_day": 2}, {"k": 2.5, "max_day": 2}],
    "expect_trades_week": 3,
}
TICK = 0.25


def signals(day_bars, context, params):
    m, h, l, c, v = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["v"]
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(rth) < 7:
        return []
    tp = (h[rth] + l[rth] + c[rth]) / 3.0
    w = np.maximum(v[rth], 1.0)
    cw = np.cumsum(w)
    vwap = np.cumsum(tp * w) / cw
    var = np.maximum(np.cumsum(w * tp * tp) / cw - vwap ** 2, 0.0)
    sd = np.sqrt(var)
    k = params["k"]
    out = []
    for n in range(6, len(rth)):          # from 10:00
        i, p = rth[n], rth[n - 1]
        if m[i] >= 15 * 60:
            break
        up, dn = vwap[n - 1] + k * sd[n - 1], vwap[n - 1] - k * sd[n - 1]
        if h[p] > up and c[p] > up and c[i] < up and c[i] > vwap[n]:
            ext = max(h[p], h[i])
            out.append({"i": int(i), "dir": -1, "stop": float(ext + TICK), "target": float(vwap[n]), "tag": "fade_high"})
        elif l[p] < dn and c[p] < dn and c[i] > dn and c[i] < vwap[n]:
            ext = min(l[p], l[i])
            out.append({"i": int(i), "dir": 1, "stop": float(ext - TICK), "target": float(vwap[n]), "tag": "fade_low"})
        if len(out) >= params["max_day"]:
            break
    return out
