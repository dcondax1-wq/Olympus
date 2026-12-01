"""Lane factory-3 spec 2: Valentini auction-market trend model (continuation out of the prior value area). Paper research only."""
import numpy as np

try:
    import core as _core
except ImportError:  # pragma: no cover
    from tools.factory import core as _core

DESIGN = {
    "name": "f3_valentini_trend",
    "hypothesis": "Once NQ is accepted outside the prior day's 70% value area (2 closes, volume on the break), the first shallow "
                  "pullback that holds outside value continues toward the prior day's extreme (auction out of balance).",
    "new_angle": "Value-area RE-ENTRY / 80% rule / VAH-VAL fades were rejected (the fade back into value); this is the opposite, "
                 "continuation after acceptance OUT of value with a pullback entry (Fabio Valentini trend model).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"vol_gate": True}, {"vol_gate": False}],
    "expect_trades_week": 1.25,
}
TICK = 0.25
BIN = 2.0
_IDX, _VA = {}, {}


def _prior(date):
    S = _core.sessions("NQ", "5m")
    if "pos" not in _IDX:
        _IDX["pos"] = {d: k for k, (d, _) in enumerate(S)}
    k = _IDX["pos"].get(date)
    if not k:
        return None
    return S[k - 1][1]


def _value_area(day):
    """of_lvn.py day_profile method: 2-pt bins, each bar's volume spread evenly over the bins it touched; 70% VA around the POC."""
    key = day["date"]
    if key in _VA:
        return _VA[key]
    m = day["mod"]
    ix = np.flatnonzero((m >= 570) & (m < 960))
    out = None
    if len(ix) >= 30:
        b0 = np.floor(day["l"][ix] / BIN).astype(int)
        b1 = np.floor(day["h"][ix] / BIN).astype(int)
        lo = int(b0.min()); n = int(b1.max()) - lo + 2
        diff = np.zeros(n)
        w = np.maximum(day["v"][ix], 1.0) / (b1 - b0 + 1)
        np.add.at(diff, b0 - lo, w); np.add.at(diff, b1 - lo + 1, -w)
        prof = np.cumsum(diff)[:-1]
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
        out = ((lo + a) * BIN, (lo + z + 1) * BIN)
    _VA[key] = out
    return out


def signals(day_bars, context, params):
    p = context.get("prev")
    pd_ = _prior(day_bars["date"])
    if pd_ is None or not p or p.get("rth_high") is None:
        return []
    va = _value_area(pd_)
    if va is None:
        return []
    val, vah = va
    PH, PL = p["rth_high"], p["rth_low"]
    m, h, l, c, v = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["v"]
    n = len(m)
    acc = {1: None, -1: None}     # index k-1 of the breakout bar once accepted
    ext = {1: None, -1: None}     # high (long) / low (short) since acceptance, through the previous bar
    for i in range(n):
        if not (570 <= m[i] < 12 * 60):        # session starts 18:00 (mod 1080): RTH 09:30-12:00 only
            continue
        # 1) pullback signals on sides already accepted (acceptance decided at an earlier bar's close)
        for d in (1, -1):
            if acc[d] is None:
                continue
            e = ext[d]
            if d == 1:
                lvl = vah + 0.25 * (e - vah)
                if l[i] <= lvl and c[i] > vah:
                    stop = l[i] - TICK
                    if stop < val:
                        return []
                    r = c[i] - stop
                    tgt = PH if PH - c[i] >= r else c[i] + 2 * r
                    return [{"i": i, "dir": 1, "stop": float(stop), "target": float(tgt), "tag": "vt_long"}]
                ext[d] = max(e, h[i])
            else:
                lvl = val - 0.25 * (val - e)
                if h[i] >= lvl and c[i] < val:
                    stop = h[i] + TICK
                    if stop > vah:
                        return []
                    r = stop - c[i]
                    tgt = PL if c[i] - PL >= r else c[i] - 2 * r
                    return [{"i": i, "dir": -1, "stop": float(stop), "target": float(tgt), "tag": "vt_short"}]
                ext[d] = min(e, l[i])
        # 2) acceptance at the close of bar i (pair i-1, i, both RTH)
        k1 = i - 1
        if k1 < 0 or not (570 <= m[k1] < 12 * 60):
            continue
        for d in (1, -1):
            if acc[d] is not None:
                continue
            out = (c[k1] > vah and c[i] > vah) if d == 1 else (c[k1] < val and c[i] < val)
            if not out:
                continue
            if params["vol_gate"]:
                past = v[max(0, k1 - 20):k1]
                if len(past) < 20 or v[k1] < 1.5 * float(np.median(past)):
                    continue
            acc[d] = k1
            ext[d] = float(h[k1:i + 1].max()) if d == 1 else float(l[k1:i + 1].min())
    return []
