"""Factory spec (lane factory-2, idea 5): Raschke Holy Grail on 15m bars built from 5m. PAPER RESEARCH ONLY."""
import numpy as np

DESIGN = {
    "name": "holy_grail_15m",
    "hypothesis": "After an ADX>30 thrust makes a 20-bar extreme on NQ 15m, the FIRST pullback to the 15m EMA20 is bought/sold back "
                  "into the trend once price takes out the touch bar; stop 1 tick beyond the pullback extreme.",
    "new_angle": "Rejected 9/21 EMA and VWAP trend pullbacks had no ADX thrust gate and no first-pullback-only rule (Raschke & "
                 "Connors, Street Smarts 1995).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 500, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"adx": 30, "tgt": "swing"}, {"adx": 30, "tgt": "2r"}, {"adx": 25, "tgt": "swing"}, {"adx": 25, "tgt": "2r"}],
    "expect_trades_week": 2,
}
TICK = 0.25


def _bars15(day):
    m = day["mod"]
    sm = (np.asarray(m) - 1080) % 1440
    b = sm // 15
    ends = np.flatnonzero(sm % 15 == 10)          # a 15m bar exists only once its 3rd 5m bar is in
    starts = np.searchsorted(b, b[ends], side="left")
    H = np.array([day["h"][s:e + 1].max() for s, e in zip(starts, ends)], float)
    L = np.array([day["l"][s:e + 1].min() for s, e in zip(starts, ends)], float)
    C = np.array([day["c"][e] for e in ends], float)
    return b, ends, b[ends], H, L, C


def _adx(H, L, C, n=14):
    N = len(H)
    adx = np.full(N, np.nan)
    if N < 2 * n + 1:
        return adx
    tr = np.zeros(N); pdm = np.zeros(N); mdm = np.zeros(N)
    for k in range(1, N):
        tr[k] = max(H[k] - L[k], abs(H[k] - C[k - 1]), abs(L[k] - C[k - 1]))
        up, dn = H[k] - H[k - 1], L[k - 1] - L[k]
        pdm[k] = up if (up > dn and up > 0) else 0.0
        mdm[k] = dn if (dn > up and dn > 0) else 0.0
    st, sp, sm_ = tr[1:n + 1].sum(), pdm[1:n + 1].sum(), mdm[1:n + 1].sum()
    dx = np.full(N, np.nan)
    for k in range(n, N):
        if k > n:
            st, sp, sm_ = st - st / n + tr[k], sp - sp / n + pdm[k], sm_ - sm_ / n + mdm[k]
        if st > 0:
            pdi, mdi = 100 * sp / st, 100 * sm_ / st
            dx[k] = 100 * abs(pdi - mdi) / (pdi + mdi) if (pdi + mdi) > 0 else 0.0
    a = np.nanmean(dx[n:2 * n])
    adx[2 * n - 1] = a
    for k in range(2 * n, N):
        a = (a * (n - 1) + dx[k]) / n
        adx[k] = a
    return adx


def _ema(x, n=20):
    out = np.empty(len(x)); al = 2.0 / (n + 1)
    for k in range(len(x)):
        out[k] = x[k] if k == 0 else al * x[k] + (1 - al) * out[k - 1]
    return out


def signals(day_bars, context, params):
    if len(day_bars["t"]) < 3:
        return []
    b5, ends, b15, H, L, C = _bars15(day_bars)
    if len(H) < 30:
        return []
    adx, ema = _adx(H, L, C), _ema(C)
    h5, l5, c5, m5 = day_bars["h"], day_bars["l"], day_bars["c"], day_bars["mod"]
    thr, out = params["adx"], []
    arm, swing = 0, None
    for k in range(len(H)):
        if np.isnan(adx[k]):
            continue
        if arm and adx[k] < 20:
            arm = 0
        if arm:
            touched = (L[k] <= ema[k]) if arm > 0 else (H[k] >= ema[k])
            if touched:
                d, tb_h, tb_l, ext = arm, H[k], L[k], swing
                arm = 0                                  # first pullback only, one attempt
                win = (b5 > b15[k]) & (b5 <= b15[k] + 2) & (np.arange(len(b5)) > ends[k])
                pl = tb_l if d > 0 else tb_h
                for j in np.flatnonzero(win):
                    pl = min(pl, l5[j]) if d > 0 else max(pl, h5[j])
                    trig = c5[j] > tb_h if d > 0 else c5[j] < tb_l
                    if not trig:
                        continue
                    if 480 <= m5[j] < 900 and len(out) < 2:
                        stop = pl - TICK if d > 0 else pl + TICK
                        risk = (c5[j] - stop) * d
                        tgt = ext if params["tgt"] == "swing" else c5[j] + 2 * risk * d
                        if risk > 0 and (tgt - c5[j]) * d > 0:
                            out.append({"i": int(j), "dir": d, "stop": float(stop), "target": float(tgt),
                                        "tag": f"hg_{'long' if d > 0 else 'short'}"})
                    break
                continue
            swing = max(swing, H[k]) if arm > 0 else min(swing, L[k])
        if k >= 19 and k >= 2 and not np.isnan(adx[k - 2]) and adx[k] > thr and adx[k] > adx[k - 1] > adx[k - 2]:
            if H[k] >= H[k - 19:k + 1].max():
                if arm <= 0:
                    arm, swing = 1, H[k]
            elif L[k] <= L[k - 19:k + 1].min():
                if arm >= 0:
                    arm, swing = -1, L[k]
    return out
