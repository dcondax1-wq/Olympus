"""Day plan forecaster core (hub `dayplan`, team Market Brain 2026-12-02). Read-only research: nothing here trades.

Pre-registered design: research/dayplan/DESIGN.md. Two cut-offs per trading day D (18:00 ET D-1 .. 17:00 ET D):
    L = 01:55 ET (before London / LIT's 02-08 window)      N = 09:25 ET (before the NY open)
Features use only 5m bars that CLOSED by the cut (bar open + 5 min <= cut), daily data = prior close. Every model is
walk-forward: refit at each month start on the days before it (expanding window), so every score is out-of-sample.

    from dayplan_model import load_bars, day_table, walk_forward, PIECES
    bars = load_bars(until=None)          # until = unix seconds: drop every bar that is not closed by then
    days = day_table(bars)                # one row per trading day: features (cut-safe) + hindsight labels
    oos  = walk_forward(days)             # {piece: DataFrame(day, pred..., y)} out-of-sample forecasts
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ET = ZoneInfo("America/New_York")
BAR = 5
# session minutes since 18:00 ET of the prior evening
CUT_L, CUT_N = 475, 925            # 01:55, 09:25
LON0, LON1 = 480, 840               # London window for LIT 02:00-08:00
PRE0 = 840                          # 08:00
RTH0, RTH1 = 930, 1320              # 09:30-16:00
MNQ_PER_PT = 2.0
MIN_TRAIN = 250
L2 = 1.0
QS = (0.25, 0.5, 0.75)
TIME_BUCKETS = [("09:30-10:00", 930, 960), ("10:00-11:00", 960, 1020), ("11:00-12:00", 1020, 1080),
                ("12:00-14:00", 1080, 1200), ("14:00-16:00", 1200, 1320)]

BASE_FEATS = ["p_rng", "p_loc", "atr_reg", "vix", "wk_rng", "er5", "event", "mon", "fri", "mend", "opex", "roll"]
FEATS = {
    "L": BASE_FEATS + ["L_inv", "L_pos", "L_dh", "L_dl", "L_sess"],
    "N": BASE_FEATS + ["N_inv", "N_pos", "N_dh", "N_dl", "N_sess", "N_lon", "N_pre", "N_onpos", "N_pdh_done",
                       "N_pdl_done", "N_doh", "N_dol"],
}
# piece -> (cut, kind, label column, condition column or None, plain name)
PIECES = {
    "L_lon_range":  ("L", "range", "y_lon_rng", None, "London 02-08 range"),
    "L_lon_asiah":  ("L", "bin", "y_lon_asiah", None, "London takes the Asia high"),
    "L_lon_asial":  ("L", "bin", "y_lon_asial", None, "London takes the Asia low"),
    "L_pdh":        ("L", "bin", "y_L_pdh", "c_L_pdh", "PDH taken 02:00-16:00"),
    "L_pdl":        ("L", "bin", "y_L_pdl", "c_L_pdl", "PDL taken 02:00-16:00"),
    "L_rth_range":  ("L", "range", "y_rth_rng", None, "NY RTH range (from London)"),
    "L_trend":      ("L", "bin", "y_trend", None, "Trend day (from London)"),
    "N_rth_range":  ("N", "range", "y_rth_rng", None, "NY RTH range"),
    "N_trend":      ("N", "bin", "y_trend", None, "Trend day"),
    "N_pdh":        ("N", "bin", "y_N_pdh", "c_N_pdh", "PDH taken in RTH"),
    "N_pdl":        ("N", "bin", "y_N_pdl", "c_N_pdl", "PDL taken in RTH"),
    "N_onh":        ("N", "bin", "y_N_onh", None, "Overnight high taken in RTH"),
    "N_onl":        ("N", "bin", "y_N_onl", None, "Overnight low taken in RTH"),
    "N_hod_first":  ("N", "bin", "y_hod_first", "c_hod_first", "High of day before low of day"),
    "N_gapfill":    ("N", "bin", "y_gapfill", "c_gapfill", "Gap fill (touch prior close)"),
    "N_hod_time":   ("N", "multi", "y_hod_b", None, "Time of the RTH high"),
    "N_lod_time":   ("N", "multi", "y_lod_b", None, "Time of the RTH low"),
}
SPANS = [("2022-25", "2021-01-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"),
         ("2026 Jul-Nov", "2026-07-01", "2026-11-30")]


# ----------------------------------------------------------------------------------------------------------- data
def load_bars(until: float | None = None, path: str | None = None) -> pd.DataFrame:
    """NQ 5m bars (futures, back-adjusted). until = unix seconds: keep only bars CLOSED by then (open + 300 <= until)."""
    b = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    b = b[["time", "open", "high", "low", "close"]].dropna()
    if until is not None:
        b = b[b["time"] + BAR * 60 <= until]
    return b.sort_values("time").drop_duplicates("time").reset_index(drop=True)


def _vix() -> pd.Series:
    p = os.path.join(ROOT, "data", "VIX_1d.csv")
    if not os.path.exists(p):
        return pd.Series(dtype=float)
    v = pd.read_csv(p)
    return pd.Series(v["close"].values, index=pd.to_datetime(v["date"]).dt.date)


def _events() -> set:
    p = os.path.join(ROOT, "data", "news", "events.csv")
    if not os.path.exists(p):
        return set()
    e = pd.read_csv(p)
    e = e[e["impact"].astype(str).str.lower() == "high"]
    return set(pd.to_datetime(e["date"]).dt.date)


def _roll_days() -> set:
    p = os.path.join(ROOT, "data", "NQ_rolls.json")
    out = set()
    try:
        for r in json.load(open(p, encoding="utf-8")).get("rolls", []):
            d = dt.date.fromisoformat(r["switch_day"])
            mon = d - dt.timedelta(days=d.weekday())
            out |= {mon + dt.timedelta(days=i) for i in range(5)}
    except (OSError, ValueError, KeyError):
        pass
    return out


def _third_friday(d: dt.date) -> bool:
    return d.weekday() == 4 and 15 <= d.day <= 21


def _month_end(d: dt.date) -> bool:
    """last 2 weekdays of the month (known in advance)."""
    nxt = d + dt.timedelta(days=1)
    left = 0
    while nxt.month == d.month:
        if nxt.weekday() < 5:
            left += 1
        nxt += dt.timedelta(days=1)
    return left <= 1


# --------------------------------------------------------------------------------------------------- day table
def day_table(bars: pd.DataFrame) -> pd.DataFrame:
    """One row per trading day with RTH. Feature columns use only bars closed by the cut (L or N) and prior days;
    y_* / c_* columns are hindsight labels (NaN when the day is not finished in `bars`)."""
    t = pd.to_datetime(bars["time"], unit="s", utc=True).dt.tz_convert(ET)
    s = t + pd.Timedelta(hours=6)                                   # 18:00 -> 00:00 of the session date
    b = bars.assign(day=s.dt.date, smin=(s.dt.hour * 60 + s.dt.minute).astype(int))
    b = b[b["smin"] < 1380]
    rows = []
    for day, g in b.groupby("day", sort=True):
        sm = g["smin"].values
        h, l, c, o = g["high"].values, g["low"].values, g["close"].values, g["open"].values
        r = {"day": day}
        rth = (sm >= RTH0) & (sm < RTH1)
        r["rth_n"] = int(rth.sum())
        mL = sm + BAR <= CUT_L
        mN = sm + BAR <= CUT_N
        r["L_ok"] = bool(mL.any() and sm[mL].max() + BAR >= CUT_L - 30)
        r["N_ok"] = bool(mN.any() and sm[mN].max() + BAR >= CUT_N - 30)
        r["asia_h"] = h[mL].max() if mL.any() else np.nan
        r["asia_l"] = l[mL].min() if mL.any() else np.nan
        r["px_L"] = c[mL][-1] if mL.any() else np.nan
        r["on_h"] = h[mN].max() if mN.any() else np.nan
        r["on_l"] = l[mN].min() if mN.any() else np.nan
        r["px_N"] = c[mN][-1] if mN.any() else np.nan
        ls = (sm >= LON0) & mN
        r["lon_sofar"] = h[ls].max() - l[ls].min() if ls.any() else np.nan
        pre = (sm >= PRE0) & mN
        r["pre_open"] = o[pre][0] if pre.any() else np.nan
        # ---- hindsight (labels)
        lon = (sm >= LON0) & (sm < LON1)
        full_lon = lon.sum() >= 66
        r["lon_h"] = h[lon].max() if full_lon else np.nan
        r["lon_l"] = l[lon].min() if full_lon else np.nan
        full_rth = r["rth_n"] >= 75
        aL = (sm >= CUT_L) & (sm < RTH1)
        aN = (sm >= CUT_N) & (sm < RTH1)
        r["aL_h"] = h[aL].max() if full_rth else np.nan
        r["aL_l"] = l[aL].min() if full_rth else np.nan
        r["aN_h"] = h[aN].max() if full_rth else np.nan
        r["aN_l"] = l[aN].min() if full_rth else np.nan
        if r["rth_n"]:
            hh, ll, cc, oo, ss = h[rth], l[rth], c[rth], o[rth], sm[rth]
            r.update(rth_o=oo[0], rth_h=hh.max(), rth_l=ll.min(), rth_c=cc[-1])
            ih, il = int(np.argmax(hh)), int(np.argmin(ll))
            r["hod_s"], r["lod_s"] = int(ss[ih]), int(ss[il])
            r["hod_first"] = np.nan if ih == il else float(ih < il)
        rows.append(r)
    d = pd.DataFrame(rows)
    # partial last day (only cut info) must survive; drop holiday / broken sessions that are finished and have no RTH
    last = d["day"].max()
    d = d[(d["rth_n"] >= 30) | (d["day"] == last)].reset_index(drop=True)
    for c in ("rth_h", "rth_l", "rth_c"):
        d[c + "_any"] = d[c]                                  # half days still set the prior-day levels
    d.loc[d["rth_n"] < 75, ["rth_h", "rth_l", "rth_c", "hod_s", "lod_s", "hod_first"]] = np.nan
    return _features(d)


def _features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    # prior full RTH day (shifted): values known before 18:00 of D
    rng = d["rth_h"] - d["rth_l"]
    d["pdh"], d["pdl"], d["pdc"] = d["rth_h_any"].shift(1), d["rth_l_any"].shift(1), d["rth_c_any"].shift(1)
    d["ratr"] = rng.shift(1).rolling(14, min_periods=10).mean()
    ratr60 = rng.shift(1).rolling(60, min_periods=30).mean()
    p_rng = rng.shift(1)
    d["p_rng"] = np.log(p_rng / d["ratr"])
    d["p_loc"] = (d["pdc"] - d["pdl"]) / (d["pdh"] - d["pdl"]).replace(0, np.nan)
    d["atr_reg"] = np.log(d["ratr"] / ratr60)
    wk_h = d["rth_h_any"].shift(1).rolling(5, min_periods=4).max()
    wk_l = d["rth_l_any"].shift(1).rolling(5, min_periods=4).min()
    d["wk_rng"] = (wk_h - wk_l) / (5 * d["ratr"])
    cl = d["rth_c_any"]
    path = cl.diff().abs().shift(1).rolling(5, min_periods=4).sum()
    d["er5"] = (cl.shift(1) - cl.shift(6)).abs() / path.replace(0, np.nan)
    vix = _vix()
    vk = sorted(vix.index)
    vv = []
    for day in d["day"]:
        i = np.searchsorted(vk, day) - 1                      # strictly before D
        vv.append(math.log(vix[vk[i]]) if i >= 0 else np.nan)
    d["vix"] = vv
    ev, rolls = _events(), _roll_days()
    d["event"] = [float(x in ev) for x in d["day"]]
    d["mon"] = [float(x.weekday() == 0) for x in d["day"]]
    d["fri"] = [float(x.weekday() == 4) for x in d["day"]]
    d["mend"] = [float(_month_end(x)) for x in d["day"]]
    d["opex"] = [float(_third_friday(x)) for x in d["day"]]
    d["roll"] = [float(x in rolls) for x in d["day"]]
    R = d["ratr"]
    asia_rng = d["asia_h"] - d["asia_l"]
    on_rng = d["on_h"] - d["on_l"]
    for cut, px, sess in (("L", "px_L", asia_rng), ("N", "px_N", on_rng)):
        d[f"{cut}_inv"] = (d[px] - d["pdc"]) / R
        d[f"{cut}_pos"] = (d[px] - d["pdl"]) / (d["pdh"] - d["pdl"]).replace(0, np.nan)
        d[f"{cut}_dh"] = ((d["pdh"] - d[px]).clip(lower=0)) / R
        d[f"{cut}_dl"] = ((d[px] - d["pdl"]).clip(lower=0)) / R
        d[f"{cut}_sess"] = np.log(sess / sess.shift(1).rolling(14, min_periods=10).mean())
    d["N_lon"] = d["lon_sofar"] / R
    d["N_pre"] = (d["px_N"] - d["pre_open"]) / R
    d["N_onpos"] = (d["px_N"] - d["on_l"]) / on_rng.replace(0, np.nan)
    d["N_pdh_done"] = (d["on_h"] >= d["pdh"]).astype(float)
    d["N_pdl_done"] = (d["on_l"] <= d["pdl"]).astype(float)
    d["N_doh"] = (d["on_h"] - d["px_N"]) / R
    d["N_dol"] = (d["px_N"] - d["on_l"]) / R
    # ---- labels (hindsight)
    nan = np.nan
    def lab(cond, val):
        return np.where(cond, val, nan)
    d["y_lon_rng"] = d["lon_h"] - d["lon_l"]
    d["y_rth_rng"] = rng
    d["y_lon_asiah"] = lab(d["lon_h"].notna(), (d["lon_h"] > d["asia_h"]).astype(float))
    d["y_lon_asial"] = lab(d["lon_l"].notna(), (d["lon_l"] < d["asia_l"]).astype(float))
    d["c_L_pdh"] = (d["asia_h"] < d["pdh"]).astype(float)
    d["c_L_pdl"] = (d["asia_l"] > d["pdl"]).astype(float)
    d["y_L_pdh"] = lab(d["aL_h"].notna(), (d["aL_h"] >= d["pdh"]).astype(float))
    d["y_L_pdl"] = lab(d["aL_l"].notna(), (d["aL_l"] <= d["pdl"]).astype(float))
    d["c_N_pdh"] = (d["on_h"] < d["pdh"]).astype(float)
    d["c_N_pdl"] = (d["on_l"] > d["pdl"]).astype(float)
    d["y_N_pdh"] = lab(d["aN_h"].notna(), (d["aN_h"] >= d["pdh"]).astype(float))
    d["y_N_pdl"] = lab(d["aN_l"].notna(), (d["aN_l"] <= d["pdl"]).astype(float))
    d["y_N_onh"] = lab(d["aN_h"].notna(), (d["aN_h"] > d["on_h"]).astype(float))
    d["y_N_onl"] = lab(d["aN_l"].notna(), (d["aN_l"] < d["on_l"]).astype(float))
    body = (d["rth_c"] - d["rth_o"]).abs()
    loc = (d["rth_c"] - d["rth_l"]) / rng.replace(0, np.nan)
    trend = (rng >= 0.8 * R) & (body >= 0.5 * rng) & ((loc >= 0.75) | (loc <= 0.25))
    d["y_trend"] = lab(rng.notna(), trend.astype(float))
    d["c_hod_first"] = 1.0
    d["y_hod_first"] = d["hod_first"]
    gap = d["px_N"] - d["pdc"]
    d["gap"] = gap
    d["c_gapfill"] = (gap.abs() >= 0.05 * R).astype(float)
    filled = np.where(gap > 0, d["aN_l"] <= d["pdc"], d["aN_h"] >= d["pdc"])
    d["y_gapfill"] = lab(d["aN_h"].notna(), filled.astype(float))
    def bucket(x):
        if pd.isna(x):
            return nan
        for i, (_, a, z) in enumerate(TIME_BUCKETS):
            if a <= x < z:
                return float(i)
        return nan
    d["y_hod_b"] = d["hod_s"].map(bucket)
    d["y_lod_b"] = d["lod_s"].map(bucket)
    return d


# ------------------------------------------------------------------------------------------------------ models
def _std(X):
    mu = np.nanmean(X, 0)
    sd = np.nanstd(X, 0)
    sd[~np.isfinite(sd) | (sd < 1e-9)] = 1.0
    mu[~np.isfinite(mu)] = 0.0
    return mu, sd


def _prep(X, mu, sd):
    Z = (X - mu) / sd
    Z = np.where(np.isfinite(Z), Z, 0.0)                     # missing -> the training mean
    return np.clip(Z, -5, 5)


def fit_logit(X, y, lam=L2, iters=25):
    mu, sd = _std(X)
    Z = np.c_[np.ones(len(X)), _prep(X, mu, sd)]
    w = np.zeros(Z.shape[1])
    w[0] = math.log((y.mean() + 1e-3) / (1 - y.mean() + 1e-3))
    P = np.eye(Z.shape[1]) * lam
    P[0, 0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (p - y) + P @ w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + P
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-7:
            break
    return {"kind": "bin", "mu": mu, "sd": sd, "w": w, "base": float(y.mean())}


def pred_logit(m, X):
    Z = np.c_[np.ones(len(X)), _prep(X, m["mu"], m["sd"])]
    return 1 / (1 + np.exp(-Z @ m["w"]))


def fit_range(X, y, lam=L2):
    ly = np.log(np.maximum(y, 1e-3))
    mu, sd = _std(X)
    Z = np.c_[np.ones(len(X)), _prep(X, mu, sd)]
    P = np.eye(Z.shape[1]) * lam
    P[0, 0] = 0
    w = np.linalg.solve(Z.T @ Z + P, Z.T @ ly)
    res = ly - Z @ w
    return {"kind": "range", "mu": mu, "sd": sd, "w": w, "rq": np.quantile(res, QS)}


def pred_range(m, X):
    Z = np.c_[np.ones(len(X)), _prep(X, m["mu"], m["sd"])]
    c = Z @ m["w"]
    return np.exp(c[:, None] + m["rq"][None, :])


def fit_multi(X, y, k=len(TIME_BUCKETS), lam=L2, iters=400, lr=0.5):
    mu, sd = _std(X)
    Z = np.c_[np.ones(len(X)), _prep(X, mu, sd)]
    Y = np.eye(k)[y.astype(int)]
    W = np.zeros((Z.shape[1], k))
    W[0] = np.log(Y.mean(0) + 1e-3)
    n = len(Z)
    for _ in range(iters):
        S = Z @ W
        S -= S.max(1, keepdims=True)
        P = np.exp(S)
        P /= P.sum(1, keepdims=True)
        G = Z.T @ (P - Y) / n
        G[1:] += lam * W[1:] / n
        W -= lr * G
    return {"kind": "multi", "mu": mu, "sd": sd, "W": W, "base": Y.mean(0)}


def pred_multi(m, X):
    Z = np.c_[np.ones(len(X)), _prep(X, m["mu"], m["sd"])]
    S = Z @ m["W"]
    S -= S.max(1, keepdims=True)
    P = np.exp(S)
    return P / P.sum(1, keepdims=True)


def _train_rows(days, piece, before):
    cut, kind, ycol, ccol, _ = PIECES[piece]
    m = (days["day"] < before) & days[ycol].notna() & days["ratr"].notna() & days[f"{cut}_ok"]
    if ccol:
        m &= days[ccol] == 1
    return days[m]


def fit_piece(days, piece, before):
    """model for `piece` trained on labelled days strictly before `before` (a date). None when < MIN_TRAIN days."""
    cut, kind, ycol, _, _ = PIECES[piece]
    tr = _train_rows(days, piece, before)
    if len(tr) < MIN_TRAIN:
        return None
    X = tr[FEATS[cut]].to_numpy(float)
    y = tr[ycol].to_numpy(float)
    if kind == "bin":
        return fit_logit(X, y)
    if kind == "range":
        m = fit_range(X, y / tr["ratr"].to_numpy(float))  # model range in ATR units (price level drifts)
        m["clim"] = np.quantile(y[-60:], QS)                 # naive baseline: last 60 days' quantiles in points
        return m
    return fit_multi(X, y)


def predict_piece(m, days_rows, piece):
    cut, kind, _, _, _ = PIECES[piece]
    X = days_rows[FEATS[cut]].to_numpy(float)
    if kind == "bin":
        return pred_logit(m, X)
    if kind == "range":
        return pred_range(m, X) * days_rows["ratr"].to_numpy(float)[:, None]
    return pred_multi(m, X)


def month_start(d: dt.date) -> dt.date:
    return d.replace(day=1)


def walk_forward(days: pd.DataFrame, pieces=None) -> dict:
    """{piece: DataFrame} of out-of-sample forecasts: each month's days are forecast by a model fit on days before it."""
    pieces = pieces or list(PIECES)
    days = days.reset_index(drop=True)
    months = sorted({month_start(x) for x in days["day"]})
    out = {}
    for piece in pieces:
        cut, kind, ycol, ccol, _ = PIECES[piece]
        parts = []
        for ms in months:
            m = fit_piece(days, piece, ms)
            if m is None:
                continue
            nxt = (ms + dt.timedelta(days=32)).replace(day=1)
            te = days[(days["day"] >= ms) & (days["day"] < nxt) & days[ycol].notna() & days["ratr"].notna()
                      & days[f"{cut}_ok"]]
            if ccol:
                te = te[te[ccol] == 1]
            if te.empty:
                continue
            p = predict_piece(m, te, piece)
            f = pd.DataFrame({"day": te["day"].values, "y": te[ycol].values})
            if kind == "bin":
                f["p"] = p
                f["clim"] = m["base"]
            elif kind == "range":
                for i, q in enumerate(QS):
                    f[f"q{int(q * 100)}"] = p[:, i]
                    f[f"c{int(q * 100)}"] = m["clim"][i]
            else:
                for i in range(p.shape[1]):
                    f[f"p{i}"] = p[:, i]
                    f[f"b{i}"] = m["base"][i]
            parts.append(f)
        out[piece] = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    return out


# ------------------------------------------------------------------------------------------------------ scoring
def _losses(f: pd.DataFrame, kind: str):
    """per-day (model loss, baseline loss)"""
    y = f["y"].to_numpy(float)
    if kind == "bin":
        return (f["p"] - y) ** 2, (f["clim"] - y) ** 2
    if kind == "range":
        lm = np.zeros(len(f))
        lc = np.zeros(len(f))
        for q in QS:
            k = int(q * 100)
            for col, acc in ((f"q{k}", lm), (f"c{k}", lc)):
                e = y - f[col].to_numpy(float)
                acc += np.maximum(q * e, (q - 1) * e) / len(QS)
        return pd.Series(lm), pd.Series(lc)
    k = len(TIME_BUCKETS)
    yi = y.astype(int)
    P = f[[f"p{i}" for i in range(k)]].to_numpy(float)
    B = f[[f"b{i}" for i in range(k)]].to_numpy(float)
    r = np.arange(len(f))
    return pd.Series(-np.log(np.clip(P[r, yi], 1e-6, 1))), pd.Series(-np.log(np.clip(B[r, yi], 1e-6, 1)))


def _p_one_sided(d: np.ndarray) -> float:
    """P(mean loss difference <= 0) under a normal approximation (Newey-West lag 5 for day-to-day dependence)."""
    n = len(d)
    if n < 30:
        return 1.0
    x = d - d.mean()
    v = (x @ x) / n
    for lag in range(1, 6):
        v += 2 * (1 - lag / 6) * (x[lag:] @ x[:-lag]) / n
    se = math.sqrt(max(v, 1e-18) / n)
    z = d.mean() / se
    return 0.5 * math.erfc(z / math.sqrt(2))


def score(oos: dict) -> dict:
    """per piece: spans (n, model loss, baseline loss, skill, hit rates, coverage), reliability buckets, p, Holm, edge."""
    res = {}
    for piece, f in oos.items():
        cut, kind, _, _, name = PIECES[piece]
        if f.empty:
            res[piece] = {"name": name, "cut": cut, "kind": kind, "n": 0, "edge": False, "spans": {}}
            continue
        lm, lc = _losses(f, kind)
        f = f.assign(lm=lm.values, lc=lc.values)
        spans = {}
        for sname, a, z in SPANS:
            g = f[(f["day"] >= dt.date.fromisoformat(a)) & (f["day"] <= dt.date.fromisoformat(z))]
            if g.empty:
                continue
            s = {"n": int(len(g)), "loss": round(float(g["lm"].mean()), 5), "base": round(float(g["lc"].mean()), 5)}
            s["skill"] = round(1 - s["loss"] / s["base"], 4) if s["base"] > 0 else 0.0
            if kind == "bin":
                s["hit"] = round(float(((g["p"] >= 0.5) == (g["y"] == 1)).mean()), 4)
                s["hit_base"] = round(float(((g["clim"] >= 0.5) == (g["y"] == 1)).mean()), 4)
                s["rate"] = round(float(g["y"].mean()), 4)
            elif kind == "range":
                s["cover"] = round(float(((g["y"] >= g["q25"]) & (g["y"] <= g["q75"])).mean()), 4)
                s["cover_base"] = round(float(((g["y"] >= g["c25"]) & (g["y"] <= g["c75"])).mean()), 4)
                s["mae50"] = round(float((g["y"] - g["q50"]).abs().mean()), 1)
                s["mae50_base"] = round(float((g["y"] - g["c50"]).abs().mean()), 1)
            else:
                k = len(TIME_BUCKETS)
                P = g[[f"p{i}" for i in range(k)]].to_numpy(float)
                B = g[[f"b{i}" for i in range(k)]].to_numpy(float)
                s["hit"] = round(float((P.argmax(1) == g["y"].to_numpy(int)).mean()), 4)
                s["hit_base"] = round(float((B.argmax(1) == g["y"].to_numpy(int)).mean()), 4)
            spans[sname] = s
        r = {"name": name, "cut": cut, "kind": kind, "n": int(len(f)), "spans": spans,
             "p": _p_one_sided((f["lc"] - f["lm"]).to_numpy(float)),
             "skill_all": round(1 - float(f["lm"].mean()) / float(f["lc"].mean()), 4)}
        if kind == "bin":
            rel = []
            edges = [0, 0.2, 0.4, 0.6, 0.8, 1.0001]
            for a, z in zip(edges[:-1], edges[1:]):
                g = f[(f["p"] >= a) & (f["p"] < z)]
                if len(g):
                    rel.append({"bin": f"{int(a * 100)}-{min(100, int(z * 100))}%", "n": int(len(g)),
                                "pred": round(float(g["p"].mean()), 3), "real": round(float(g["y"].mean()), 3)})
            r["reliability"] = rel
        res[piece] = r
    # Holm across all pieces
    order = sorted(res, key=lambda k: res[k].get("p", 1.0))
    m = len(order)
    ok = True
    for i, k in enumerate(order):
        thr = 0.05 / (m - i)
        ok = ok and res[k].get("p", 1.0) <= thr
        res[k]["holm"] = bool(ok)
    for k, r in res.items():
        allpos = len(r["spans"]) == len(SPANS) and all(s["skill"] > 0 for s in r["spans"].values())
        r["edge"] = bool(allpos and r["holm"])
    return res
