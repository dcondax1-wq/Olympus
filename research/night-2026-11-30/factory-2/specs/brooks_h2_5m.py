"""Factory spec (lane factory-2, idea 6): Al Brooks High 2 / Low 2 with-trend second-entry pullback, NQ 5m. PAPER RESEARCH ONLY."""
import numpy as np

DESIGN = {
    "name": "brooks_h2_5m",
    "hypothesis": "In a clean 5m NQ trend (rising EMA20, most closes above it) the second leg of a two-legged pullback near the EMA20 "
                  "(Brooks H2/L2, strong signal bar) resumes the trend; stop 1 tick beyond the pullback extreme.",
    "new_angle": "Generic 9/21 EMA and VWAP trend pullbacks were rejected; the H1-skip / H2 two-leg count with a strong signal bar at "
                 "the EMA was never tested (Brooks, Trading Price Action Trends).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 500, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"n": 15, "tgt": "2r"}, {"n": 15, "tgt": "high"}, {"n": 12, "tgt": "2r"}, {"n": 12, "tgt": "high"}],
    "expect_trades_week": 3,
}
TICK = 0.25


def _ema(x, n=20):
    out = np.empty(len(x)); al = 2.0 / (n + 1)
    for k in range(len(x)):
        out[k] = x[k] if k == 0 else al * x[k] + (1 - al) * out[k - 1]
    return out


def _run(H, L, C, E, A, m, N, tgt_mode):
    """Bull state machine on (possibly mirrored) arrays. Returns [(k, stop', target')] in the mirrored domain."""
    out, st = [], 0
    th = pl = None
    for k in range(21, len(H)):
        if np.isnan(A[k]):
            continue
        if st == 0:
            if H[k] < H[k - 1] and E[k - 1] > E[k - 7] and int((C[k - 20:k] > E[k - 20:k]).sum()) >= N:
                st, th, pl = 1, H[k - 20:k].max(), L[k]
            continue
        if C[k] < E[k] - 0.5 * A[k] or H[k] > th:
            st = 0
            continue
        pl = min(pl, L[k])
        if st == 1:
            if H[k] > H[k - 1]:
                st = 2
        elif st == 2:
            if H[k] < H[k - 1]:
                st = 3
        elif st == 3 and H[k] > H[k - 1]:
            st = 0
            rng = H[k] - L[k]
            if rng > 0 and (C[k] - L[k]) >= rng * 2.0 / 3.0 and abs(L[k] - E[k]) <= 0.3 * A[k] and 580 <= m[k] < 900:
                stop = pl - TICK
                risk = C[k] - stop
                tgt = C[k] + 2 * risk if tgt_mode == "2r" else th
                if risk > 0 and tgt > C[k]:
                    out.append((k, stop, tgt))
    return out


def signals(day_bars, context, params):
    h, l, c, m = day_bars["h"], day_bars["l"], day_bars["c"], day_bars["mod"]
    n = len(c)
    if n < 22:
        return []
    E = _ema(c)
    tr = np.empty(n); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    A = np.full(n, np.nan)
    cs = np.cumsum(tr)
    A[13:] = (cs[13:] - np.r_[0.0, cs[:-14]]) / 14.0
    sig = []
    for k, s, t in _run(h, l, c, E, A, m, params["n"], params["tgt"]):
        sig.append({"i": int(k), "dir": 1, "stop": float(s), "target": float(t), "tag": "h2_long"})
    for k, s, t in _run(-l, -h, -c, -E, A, m, params["n"], params["tgt"]):
        sig.append({"i": int(k), "dir": -1, "stop": float(-s), "target": float(-t), "tag": "l2_short"})
    sig.sort(key=lambda x: x["i"])
    return sig[:2]
