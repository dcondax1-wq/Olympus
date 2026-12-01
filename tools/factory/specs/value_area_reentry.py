"""Factory spec: prior-day value area re-entry (NQ 5m)."""
import numpy as np

try:
    import core as _core
except ImportError:  # pragma: no cover
    from tools.factory import core as _core

DESIGN = {
    "name": "value_area_reentry",
    "hypothesis": "When NQ opens the RTH session outside the prior day's 70% value area and the first 5m close back inside it "
                  "confirms acceptance, price tends to travel to the far side of the value area (Market Profile 80% rule); stop 1 tick "
                  "beyond the day's extreme so far.",
    "new_angle": "ICT lab tested 'Market Profile 80% rule / VAH-VAL fades' as ICT-style level fades inside LIT/ATLAS confluences, "
                 "not as a stand-alone, volume-built value area with an acceptance close and a far-side/POC target.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"tgt": "far", "until": 11 * 60 + 30}, {"tgt": "far", "until": 14 * 60}, {"tgt": "poc", "until": 11 * 60 + 30},
                 {"tgt": "poc", "until": 14 * 60}],
    "expect_trades_week": 1.5,
}
TICK = 0.25
_IDX = {}


def _prior(date):
    S = _core.sessions("NQ", "5m")
    if "pos" not in _IDX:
        _IDX["pos"] = {d: k for k, (d, _) in enumerate(S)}
    k = _IDX["pos"].get(date)
    if not k:
        return None
    return S[k - 1][1]


_VA = {}


def _value_area(day):
    key = day["date"]
    if key in _VA:
        return _VA[key]
    m = day["mod"]
    ix = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    out = None
    if len(ix) > 20:
        tp = (day["h"][ix] + day["l"][ix] + day["c"][ix]) / 3.0
        bk = np.round(tp / 2.5).astype(int)           # 2.5 pt price buckets, volume at the bar's typical price
        vol = np.maximum(day["v"][ix], 1.0)
        lo, hi = bk.min(), bk.max()
        prof = np.zeros(hi - lo + 1)
        np.add.at(prof, bk - lo, vol)
        poc = int(np.argmax(prof))
        a = z = poc
        tot, got = prof.sum(), prof[poc]
        while got < 0.7 * tot and (a > 0 or z < len(prof) - 1):
            up = prof[z + 1] if z + 1 < len(prof) else -1
            dn = prof[a - 1] if a - 1 >= 0 else -1
            if up >= dn:
                z += 1; got += up
            else:
                a -= 1; got += dn
        out = ((lo + a) * 2.5 - 1.25, (lo + z) * 2.5 + 1.25, (lo + poc) * 2.5)
    _VA[key] = out
    return out


def signals(day_bars, context, params):
    pd_ = _prior(day_bars["date"])
    if pd_ is None:
        return []
    va = _value_area(pd_)
    if va is None:
        return []
    val, vah, poc = va
    m, h, l, c, o = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["o"]
    rth = np.flatnonzero((m >= 9 * 60 + 30) & (m < 16 * 60))
    if len(rth) < 2:
        return []
    op = o[rth[0]]
    if val <= op <= vah:
        return []
    side = 1 if op < val else -1          # +1 opened below the area (long back in), -1 above
    ext = None
    for q in range(len(rth)):
        i = rth[q]
        if m[i] >= params["until"]:
            break
        ext = l[i] if q == 0 and side > 0 else (h[i] if q == 0 else (min(ext, l[i]) if side > 0 else max(ext, h[i])))
        if q == 0:
            continue
        if side > 0 and val < c[i] < vah:
            stop = ext - TICK
            tgt = vah if params["tgt"] == "far" else poc
            if tgt > c[i] and c[i] - stop > 0:
                return [{"i": int(i), "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "va_long"}]
            return []
        if side < 0 and val < c[i] < vah:
            stop = ext + TICK
            tgt = val if params["tgt"] == "far" else poc
            if tgt < c[i] and stop - c[i] > 0:
                return [{"i": int(i), "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "va_short"}]
            return []
    return []
