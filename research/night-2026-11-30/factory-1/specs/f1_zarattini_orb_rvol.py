"""Lane factory-1 spec 3: Zarattini/Aziz 5-minute ORB with relative-volume gate, ATR cost floor, 10R / close (PAPER ONLY)."""
import numpy as np

try:
    import core as _core
except ImportError:  # pragma: no cover
    from tools.factory import core as _core

DESIGN = {
    "name": "f1_zarattini_orb_rvol",
    "hypothesis": "The colour of the first RTH 5m bar on NQ carries a direction signal about the size of costs; trading it only "
                  "on high-relative-volume opens, with a stop no tighter than 0.10 ATR_d and a 10R / hold-to-close exit, keeps "
                  "the fat right tail that a 2R cap throws away.",
    "new_angle": "ORB 5 was rejected in edge-hunt lane A with a 2R target and full costs on tiny stops; new: 09:30 RVOL gate "
                 "vs the prior 14 sessions, 0.10 x ATR_d stop floor (costs ~2-4% of R), 10R target else 15:55.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 500, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"r": r, "floor": f} for r in (1.0, 1.15) for f in (0.0, 0.10)],
    "expect_trades_week": 1.5,
}
TICK = 0.25
_V = {}


def _open_vol_table():
    if "dates" not in _V:
        ds, vs = [], []
        for d, day in _core.sessions("NQ", "5m"):
            k = np.flatnonzero(day["mod"] == 570)
            if len(k):
                ds.append(d)
                vs.append(float(day["v"][k[0]]))
        _V["dates"], _V["vols"] = ds, np.array(vs)
    return _V["dates"], _V["vols"]


def _mean_prior(date, n=14):
    import bisect
    ds, vs = _open_vol_table()
    j = bisect.bisect_left(ds, date)        # strictly earlier sessions only
    if j < n:
        return None
    x = vs[j - n:j]
    return float(x.mean()) if x.mean() > 0 else None


def signals(day_bars, context, params):
    m, o, h, l, c, v = day_bars["mod"], day_bars["o"], day_bars["h"], day_bars["l"], day_bars["c"], day_bars["v"]
    b = np.flatnonzero(m == 570)
    if len(b) == 0:
        return []
    i = int(b[0])
    rg = float(h[i] - l[i])
    body = float(c[i] - o[i])
    if rg <= 0 or abs(body) < 0.1 * rg:
        return []
    mv = _mean_prior(context["date"])
    if mv is None or float(v[i]) < params["r"] * mv:
        return []
    d = 1 if body > 0 else -1
    stop = float(l[i] - TICK) if d == 1 else float(h[i] + TICK)
    atr = context.get("atr_d")
    if params["floor"] > 0 and atr:
        fl = float(c[i] - d * params["floor"] * atr)
        if (c[i] - fl) * d > (c[i] - stop) * d:
            stop = fl
    tgt = float(c[i] + 10.0 * (c[i] - stop))
    return [{"i": i, "dir": d, "stop": stop, "target": tgt, "tag": f"orb5rv_{'L' if d > 0 else 'S'}"}]
