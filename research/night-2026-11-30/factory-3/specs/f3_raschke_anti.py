"""Lane factory-3 spec 4: Raschke 'Anti' (slow stochastic pullback hook) on 15m bars. Paper research only."""
import numpy as np

DESIGN = {
    "name": "f3_raschke_anti",
    "hypothesis": "When the slow stochastic line (%D) trends and the fast line (%K) pulls back toward it for 2 bars then hooks, the "
                  "with-trend pullback resumes; a break of the hook bar's high/low catches a short leg (Raschke Anti).",
    "new_angle": "Not in the rejected list: RSI/MACD divergence and RSI(14) extremes were rejected; this is a with-trend stochastic "
                 "hook timing tool on 15m with a 5m trigger.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"exit": "60m"}, {"exit": "1.5R"}],
    "expect_trades_week": 3,
}
TICK = 0.25


def _sma(x, n):
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.r_[0.0, x])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def _bars15(day):
    sm = day["smod"]
    bk = sm // 15
    keys, first = np.unique(bk, return_index=True)
    last = np.r_[first[1:], len(bk)] - 1
    H = np.array([day["h"][a:z + 1].max() for a, z in zip(first, last)])
    L = np.array([day["l"][a:z + 1].min() for a, z in zip(first, last)])
    C = day["c"][last].astype(float)
    return keys, first, last, H, L, C


def _stoch(H, L, C):
    n = len(C)
    raw = np.full(n, np.nan)
    for j in range(6, n):
        hh, ll = H[j - 6:j + 1].max(), L[j - 6:j + 1].min()
        raw[j] = 50.0 if hh == ll else (C[j] - ll) / (hh - ll) * 100.0
    K = np.full(n, np.nan)
    D = np.full(n, np.nan)
    if n > 6:
        K[6:] = _sma(raw[6:], 4)
        ok = np.flatnonzero(~np.isnan(K))
        if len(ok):
            D[ok[0]:] = _sma(K[ok[0]:], 10)
    return K, D


def signals(day_bars, context, params):
    m, c = day_bars["mod"], day_bars["c"]
    n = len(m)
    if n < 2:
        return []
    keys, first, last, H, L, C = _bars15(day_bars)
    K, D = _stoch(H, L, C)
    pos = {int(k): q for q, k in enumerate(keys)}
    bk = day_bars["smod"] // 15
    out, next_ok = [], -1
    for i in range(n):
        if m[i] < 8 * 60 or m[i] >= 15 * 60 or i < next_ok:
            continue
        q = pos[int(bk[i])]
        j = q - 1                       # the completed 15m bar just before the trigger bar's bucket
        if j < 3 or int(keys[j]) != int(keys[q]) - 1:
            continue
        if np.isnan(D[j - 3]):
            continue
        k_, d_ = K, D
        for side in (1, -1):
            if side == 1:
                setup = (d_[j] > d_[j - 1] > d_[j - 2] and k_[j - 3] > k_[j - 2] > k_[j - 1] and k_[j - 3] > d_[j - 3]
                         and k_[j] > k_[j - 1])
                trig = setup and c[i] > H[j]
                stop = L[j] - TICK
            else:
                setup = (d_[j] < d_[j - 1] < d_[j - 2] and k_[j - 3] < k_[j - 2] < k_[j - 1] and k_[j - 3] < d_[j - 3]
                         and k_[j] < k_[j - 1])
                trig = setup and c[i] < L[j]
                stop = H[j] + TICK
            if not trig:
                continue
            r = (c[i] - stop) * side
            if r <= 0:
                continue
            ent_mod = int(m[i]) + 5            # next bar's open time (causal: no peek at bar i+1)
            tgt = float(c[i] + side * 1.5 * r) if params["exit"] == "1.5R" else None
            out.append({"i": i, "dir": side, "stop": float(stop), "target": tgt, "exit_mod": ent_mod + 60,
                        "tag": "anti_long" if side == 1 else "anti_short"})
            next_ok = i + 12
            break
        if len(out) >= 2:
            break
    return out
