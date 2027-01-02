"""Market Brain hub `intermarket`: cross-market + regime brain for the NEXT NQ session.

    python -X utf8 tools/hubs/build_intermarket.py [--asof YYYY-MM-DD] [--out PATH]
    (importable: build(asof=None) -> dict, forecast(asof) -> dict, daily(asof) -> DataFrame)

Reads only futures / official data in the repo (read-only):
  data/NQ_5m.csv, data/ES_5m.csv (TradingView NQ1!/ES1! + NinjaTrader bars; ES only from 2025-04-14),
  data/VIX_1d.csv, data/VXN_1d.csv, data/CBOE_vol_1d.csv (CBOE official closes), data/NQ_rolls.json.
Writes tools/web_public/nq/hubs/intermarket.json (<= 40 KB, no ids).

What it does (all walk-forward, no look-ahead: the forecast for session D uses data through D-1's 17:00 ET close only):
  * regime of the next session: trend / rotation / shock (definitions fixed below), multinomial logistic refit each month on
    the past only; scored out-of-sample against "same as yesterday" and "always the most common type";
  * next-session range (points) with an 80 % band, scored against "yesterday's range" and "the 20-day average";
  * direction lean (P up), scored against the base rate (honest: about a coin flip);
  * signal table: each cross-market / calendar signal's forward NQ behaviour in 2021-25, 2026 Jan-Jun, 2026 Jul-Nov,
    verdict "adds info" only if the effect has the same sign in every span and Holm p < 0.05 over all 58 tests;
  * ES-NQ: relative strength, NQ/ES ratio trend, SMT divergence at prior-session high / low sweeps, gap-fill odds.
Research behind it: research/intermarket-2026-12-02/RESULT.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "intermarket.json")
SRC = "tools/hubs/build_intermarket.py"
ET = "America/New_York"

# ---- fixed definitions (set before looking at results; do not tune) ----
SHOCK_RATIO = 1.6      # session range >= 1.6 x the prior 20 sessions' mean range -> "shock"
TREND_EFF = 0.55       # |close - open| / range >= 0.55 (and not shock) -> "trend"; else "rotation"
REGIMES = ("trend", "rotation", "shock")
MIN_TRAIN = 250        # sessions before the first walk-forward forecast
REG_L2 = 50.0          # regime softmax ridge (variants l2 1 / 50 / small-set 10 all reported in research RESULT.md)
SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"),
         "2026 Jul-Nov": ("2026-07-01", "2026-12-31")}


# ============================================================ calendar (deterministic, from the date alone)
def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    mo = (h + ll - 7 * m + 114) // 31
    da = ((h + ll - 7 * m + 114) % 31) + 1
    return dt.date(y, mo, da)


def _nth_wd(y, mo, wd, n):
    d = dt.date(y, mo, 1)
    d += dt.timedelta((wd - d.weekday()) % 7)
    return d + dt.timedelta(7 * (n - 1))


def _last_wd(y, mo, wd):
    d = dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(1)
    return d - dt.timedelta((d.weekday() - wd) % 7)


def _observed(d):
    return d - dt.timedelta(1) if d.weekday() == 5 else d + dt.timedelta(1) if d.weekday() == 6 else d


def holidays(y):
    """US equity-futures full holidays (CME equity: RTH closed) for year y."""
    h = {_observed(dt.date(y, 1, 1)), _nth_wd(y, 1, 0, 3), _nth_wd(y, 2, 0, 3), _easter(y) - dt.timedelta(2),
         _last_wd(y, 5, 0), _observed(dt.date(y, 7, 4)), _nth_wd(y, 9, 0, 1), _nth_wd(y, 11, 3, 4),
         _observed(dt.date(y, 12, 25))}
    if y >= 2022:
        h.add(_observed(dt.date(y, 6, 19)))
    return {d for d in h if d.year == y}


def is_trading_day(d):
    return d.weekday() < 5 and d not in holidays(d.year)


def next_session(d):
    d = d + dt.timedelta(1)
    while not is_trading_day(d):
        d += dt.timedelta(1)
    return d


def calendar(d):
    """Calendar flags for session date d (a date). Pure function of the date."""
    y, mo = d.year, d.month
    tdays = [x for x in (dt.date(y, mo, k) for k in range(1, 32) if _valid(y, mo, k)) if is_trading_day(x)]
    idx = tdays.index(d) if d in tdays else -1
    opex = _nth_wd(y, mo, 4, 3)
    if not is_trading_day(opex):
        opex -= dt.timedelta(1)
    mon = d - dt.timedelta(d.weekday())
    week = [mon + dt.timedelta(k) for k in range(5)]
    quarterly = mo in (3, 6, 9, 12)
    q_opex_mon = opex - dt.timedelta(opex.weekday())
    roll_week = quarterly and mon == q_opex_mon - dt.timedelta(7)        # week of the 2nd-Thursday roll (8 days before expiry)
    hol_week = any(x in holidays(x.year) for x in week)
    early = (d.month == 11 and d == _nth_wd(y, 11, 3, 4) + dt.timedelta(1)) or (d.month == 12 and d.day == 24) or \
            (d.month == 7 and d.day == 3 and d.weekday() < 5)
    return {"dow": d.weekday(), "month_end": idx >= 0 and idx >= len(tdays) - 2, "month_start": 0 <= idx < 3,
            "opex_week": mon <= opex <= mon + dt.timedelta(4), "opex_day": d == opex,
            "quad_week": quarterly and mon <= opex <= mon + dt.timedelta(4), "roll_week": bool(roll_week),
            "holiday_week": bool(hol_week or early), "early_close": bool(early)}


def _valid(y, mo, k):
    try:
        dt.date(y, mo, k)
        return True
    except ValueError:
        return False


# ============================================================ data -> one row per session
def _bars(sym, asof=None):
    df = pd.read_csv(os.path.join(DATA, f"{sym}_5m.csv"))
    t = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET)
    df["sess"] = (t + pd.Timedelta(hours=6)).dt.date
    df["mod"] = t.dt.hour * 60 + t.dt.minute
    df["dow"] = pd.to_datetime(df["sess"]).dt.weekday
    df = df[df["dow"] < 5]
    if asof is not None:
        df = df[df["sess"] <= asof]
    return df


def _sessions(df):
    g = df.groupby("sess", sort=True)
    out = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(),
                        "nbar": g["open"].size()})
    r = df[(df["mod"] >= 570) & (df["mod"] < 960)]
    gr = r.groupby("sess")
    out = out.join(pd.DataFrame({"ro": gr["open"].first(), "rh": gr["high"].max(), "rl": gr["low"].min(),
                                 "rc": gr["close"].last(), "rlast": gr["mod"].max(), "rn": gr["open"].size()}))
    on = df[(df["mod"] >= 1080) | (df["mod"] < 570)]
    go = on.groupby("sess")
    out = out.join(pd.DataFrame({"onh": go["high"].max(), "onl": go["low"].min()}))
    out.index = pd.Index([x for x in out.index], name="sess")
    return out


def _vix(asof=None):
    def rd(name, cols):
        x = pd.read_csv(os.path.join(DATA, name))
        x["date"] = pd.to_datetime(x["date"]).dt.date
        if asof is not None:
            x = x[x["date"] <= asof]
        return x.set_index("date")[cols]
    v = rd("VIX_1d.csv", ["close"]).rename(columns={"close": "vix"})
    n = rd("VXN_1d.csv", ["close"]).rename(columns={"close": "vxn"})
    c = rd("CBOE_vol_1d.csv", ["vix3m", "vix9d"])
    return v.join(n, how="left").join(c, how="left")


def label_regime(rng, eff, atr_prev):
    if not (atr_prev > 0) or not np.isfinite(rng):
        return None
    if rng >= SHOCK_RATIO * atr_prev:
        return "shock"
    return "trend" if eff >= TREND_EFF else "rotation"


def daily(asof=None):
    """One row per NQ session through `asof` (a date, inclusive). Every column on row D uses data of D or earlier."""
    nq = _sessions(_bars("NQ", asof))
    nq = nq[(nq["nbar"] >= 60) & nq["rn"].notna()]                      # skip stub / holiday-only sessions
    es = _sessions(_bars("ES", asof)).add_prefix("es_")
    es = es[es["es_nbar"] >= 60]
    d = nq.join(es, how="left")
    vx = _vix(asof)
    d = d.join(vx, how="left")
    d[["vix", "vxn", "vix3m", "vix9d"]] = d[["vix", "vxn", "vix3m", "vix9d"]].ffill(limit=2)
    d["rng"] = d["h"] - d["l"]
    d["rrng"] = d["rh"] - d["rl"]
    d["atr20"] = d["rng"].rolling(20, min_periods=15).mean()
    d["atr5"] = d["rng"].rolling(5, min_periods=4).mean()
    d["atr_prev"] = d["atr20"].shift(1)
    d["eff"] = (d["c"] - d["o"]).abs() / d["rng"].replace(0, np.nan)
    d["reff"] = (d["rc"] - d["ro"]).abs() / d["rrng"].replace(0, np.nan)
    d["regime"] = [label_regime(a, b, c) for a, b, c in zip(d["rng"], d["eff"], d["atr_prev"])]
    d["chg"] = d["c"].diff()                                           # back-adjusted: point changes are exact
    d["ret"] = d["chg"] / d["c"].shift(1)
    d["up"] = (d["chg"] > 0).astype(float).where(d["chg"].notna())
    d["rup"] = (d["rc"] > d["ro"]).astype(float)
    d["gap"] = d["ro"] - d["rc"].shift(1)
    d["gap_atr"] = d["gap"] / d["atr_prev"]
    d["prev_rc"] = d["rc"].shift(1)
    d["fill"] = np.where(d["gap"] > 0, d["rl"] <= d["prev_rc"], np.where(d["gap"] < 0, d["rh"] >= d["prev_rc"], np.nan))
    d["fill"] = d["fill"].where(d["gap"].notna())
    # ES
    d["es_ret"] = d["es_c"].diff() / d["es_c"].shift(1)
    d["rs1"] = d["ret"] - d["es_ret"]
    d["rs5"] = d["rs1"].rolling(5, min_periods=5).sum()
    d["ratio"] = np.log(d["c"] / d["es_c"])
    d["ratio_tr20"] = d["ratio"] - d["ratio"].shift(20)
    d["diverge"] = np.sign(d["ret"]) * np.sign(d["es_ret"]) < 0
    d["diverge"] = d["diverge"].where(d["es_ret"].notna())
    # vol
    d["dvix"] = np.log(d["vix"] / d["vix"].shift(1))
    d["term"] = d["vix"] / d["vix3m"]
    d["spread"] = d["vxn"] - d["vix"]
    d["spread_med"] = d["spread"].rolling(252, min_periods=120).median()
    d["vix_band"] = pd.cut(d["vix"], [0, 15, 20, 25, 1e9], labels=["<15", "15-20", "20-25", "25+"], right=False).astype(str)
    cal = [calendar(x) for x in d.index]
    for k in cal[0]:
        d["cal_" + k] = [c[k] for c in cal]
    return d


# ============================================================ SMT divergence at prior-session high / low sweeps (intraday)
def smt_events(asof=None):
    """For every session with ES data: the FIRST 5m bar where NQ or ES trades through its own prior-session low (high).
    SMT = only one of the two did it by that bar. Forward = NQ move from that bar's close to the RTH close (16:00).
    Uses bars up to the event for the signal; the outcome is the rest of the same session."""
    nq, es = _bars("NQ", asof), _bars("ES", asof)
    m = nq.merge(es[["time", "high", "low", "close"]], on="time", suffixes=("", "_es"))
    S = m.groupby("sess").agg(h=("high", "max"), l=("low", "min"), eh=("high_es", "max"), el=("low_es", "min"))
    prev = S.shift(1)
    rows = []
    for sess, g in m.groupby("sess", sort=True):
        if sess not in prev.index or pd.isna(prev.loc[sess, "h"]):
            continue
        p = prev.loc[sess]
        g = g[g["mod"] < 960]
        rth = g[(g["mod"] >= 570)]
        if rth.empty:
            continue
        close = float(rth["close"].iloc[-1])
        for side, sign in (("low", 1), ("high", -1)):
            if side == "low":
                nq_hit = (g["low"] < p["l"]).to_numpy(); es_hit = (g["low_es"] < p["el"]).to_numpy()
            else:
                nq_hit = (g["high"] > p["h"]).to_numpy(); es_hit = (g["high_es"] > p["eh"]).to_numpy()
            anyh = nq_hit | es_hit
            if not anyh.any():
                continue
            i = int(np.argmax(anyh))
            nq_by, es_by = bool(nq_hit[: i + 1].any()), bool(es_hit[: i + 1].any())
            kind = "both" if nq_by and es_by else "nq_only" if nq_by else "es_only"
            px = float(g["close"].iloc[i])
            fwd = (close - px) * sign                                   # + = reversal away from the swept side
            rows.append({"sess": sess, "side": side, "kind": kind, "mod": int(g["mod"].iloc[i]), "fwd": fwd,
                         "rev": float(fwd > 0)})
    return pd.DataFrame(rows)


# ============================================================ models (numpy, walk-forward)
FEATS = ["lr1", "lr5", "latr", "lvix", "dvix", "term", "spr", "eff", "rret1", "rret5", "p_trend", "p_shock",
         "n_mon", "n_fri", "n_thu", "n_mend", "n_opex", "n_hol", "n_roll"]
ES_FEATS = ["rs1n", "rs5n", "ratio_tr", "div"]


def design(d):
    """Feature matrix for forecasting the session AFTER each row (row D -> forecast D+1)."""
    X = pd.DataFrame(index=d.index)
    X["lr1"] = np.log(d["rng"] / d["atr20"])
    X["lr5"] = np.log(d["atr5"] / d["atr20"])
    X["latr"] = np.log(d["atr20"] / d["atr20"].rolling(252, min_periods=120).median())
    X["lvix"] = np.log(d["vix"])
    X["dvix"] = d["dvix"]
    X["term"] = d["term"]
    X["spr"] = (d["spread"] - d["spread_med"]) / 5.0
    X["eff"] = d["eff"]
    X["rret1"] = d["chg"] / d["atr20"]
    X["rret5"] = d["c"].diff(5) / d["atr20"]
    X["p_trend"] = (d["regime"] == "trend").astype(float)
    X["p_shock"] = (d["regime"] == "shock").astype(float)
    nxt = [next_session(x) for x in d.index]
    nc = [calendar(x) for x in nxt]
    X["n_mon"] = [float(c["dow"] == 0) for c in nc]
    X["n_thu"] = [float(c["dow"] == 3) for c in nc]
    X["n_fri"] = [float(c["dow"] == 4) for c in nc]
    X["n_mend"] = [float(c["month_end"] or c["month_start"]) for c in nc]
    X["n_opex"] = [float(c["opex_week"]) for c in nc]
    X["n_hol"] = [float(c["holiday_week"]) for c in nc]
    X["n_roll"] = [float(c["roll_week"]) for c in nc]
    X["rs1n"] = d["rs1"] * 100
    X["rs5n"] = d["rs5"] * 100
    X["ratio_tr"] = d["ratio_tr20"] * 100
    X["div"] = d["diverge"].astype(float)
    X["next"] = nxt
    return X


def targets(d):
    """Outcome of the NEXT session for each row (shift -1). Only used for training on past rows / scoring."""
    T = pd.DataFrame(index=d.index)
    T["regime"] = d["regime"].shift(-1)
    T["lrng"] = np.log(d["rng"].shift(-1) / d["atr20"])
    T["rng"] = d["rng"].shift(-1)
    T["up"] = d["up"].shift(-1)
    T["next_sess"] = pd.Series(list(d.index[1:]) + [None], index=d.index)
    return T


def _std(X):
    mu = X.mean(0); sd = X.std(0); sd[sd == 0] = 1.0
    return mu, sd


def softmax_fit(X, y, k, l2=1.0, it=400, lr=0.5):
    n, p = X.shape
    W = np.zeros((p + 1, k))
    Xb = np.c_[np.ones(n), X]
    Y = np.eye(k)[y]
    for _ in range(it):
        Z = Xb @ W
        Z -= Z.max(1, keepdims=True)
        P = np.exp(Z); P /= P.sum(1, keepdims=True)
        G = Xb.T @ (P - Y) / n
        G[1:] += l2 * W[1:] / n
        W -= lr * G
    return W


def softmax_pred(W, X):
    Z = np.c_[np.ones(len(X)), X] @ W
    Z -= Z.max(1, keepdims=True)
    P = np.exp(Z)
    return P / P.sum(1, keepdims=True)


def ridge_fit(X, y, l2=5.0):
    Xb = np.c_[np.ones(len(X)), X]
    A = Xb.T @ Xb + l2 * np.diag([0.0] + [1.0] * X.shape[1])
    return np.linalg.solve(A, Xb.T @ y)


class Models:
    """Fitted on rows whose OUTCOME is known (row index < cut). fit() never sees rows at or after `cut`."""

    def __init__(self, X, T, feats):
        self.feats = feats
        ok = X[feats].notna().all(axis=1) & T["regime"].notna() & T["lrng"].notna() & T["up"].notna()
        Xf = X.loc[ok, feats].to_numpy(float)
        self.mu, self.sd = _std(Xf)
        Z = (Xf - self.mu) / self.sd
        y = np.array([REGIMES.index(r) for r in T.loc[ok, "regime"]])
        self.prior = np.bincount(y, minlength=3) / len(y)
        self.W = softmax_fit(Z, y, 3, l2=REG_L2)
        lr = T.loc[ok, "lrng"].to_numpy(float)
        self.b = ridge_fit(Z, lr)
        res = lr - np.c_[np.ones(len(Z)), Z] @ self.b
        self.q10, self.q90 = np.quantile(res, [0.10, 0.90])
        up = T.loc[ok, "up"].to_numpy(int)
        self.base_up = float(up.mean())
        Wd = softmax_fit(Z, up, 2, l2=20.0)
        self.Wd = Wd
        self.n = int(ok.sum())

    def predict(self, Xrow):
        z = (Xrow[self.feats].to_numpy(float) - self.mu) / self.sd
        z = np.atleast_2d(z)
        p = softmax_pred(self.W, z)[0]
        lr = float((np.c_[np.ones(1), z] @ self.b)[0])
        pu = float(softmax_pred(self.Wd, z)[0, 1])
        return {"p": p, "lr": lr, "lo": lr + self.q10, "hi": lr + self.q90, "pup": pu}


def walk_forward(d, feats=FEATS, start=None):
    """Monthly refits on the past only. Returns a DataFrame of out-of-sample forecasts, one per session that has an outcome."""
    X, T = design(d), targets(d)
    rows = []
    idx = list(d.index)
    months = sorted({(x.year, x.month) for x in idx})
    for (y, mo) in months:
        first = dt.date(y, mo, 1)
        tr = [i for i, x in enumerate(idx) if T["next_sess"].iloc[i] is not None and T["next_sess"].iloc[i] < first]
        te = [i for i, x in enumerate(idx) if x >= first and (x.year, x.month) == (y, mo)]
        if start is not None:
            te = [i for i in te if idx[i] >= start]
        if len(tr) < MIN_TRAIN or not te:
            continue
        M = Models(X.iloc[tr], T.iloc[tr], feats)
        for i in te:
            xr = X.iloc[i]
            if xr[feats].isna().any() or pd.isna(T["regime"].iloc[i]):
                continue
            f = M.predict(xr)
            rows.append({"asof": idx[i], "sess": T["next_sess"].iloc[i], "pred": REGIMES[int(np.argmax(f["p"]))],
                         "p_trend": f["p"][0], "p_rot": f["p"][1], "p_shock": f["p"][2],
                         "prior": REGIMES[int(np.argmax(M.prior))], "yday": d["regime"].iloc[i],
                         "actual": T["regime"].iloc[i], "lr": f["lr"], "lo": f["lo"], "hi": f["hi"],
                         "atr20": d["atr20"].iloc[i], "rng": T["rng"].iloc[i], "rng_yday": d["rng"].iloc[i],
                         "pup": f["pup"], "base_up": M.base_up, "up": T["up"].iloc[i]})
    return pd.DataFrame(rows)


def score(W):
    """Out-of-sample scores of a walk_forward frame."""
    if W.empty:
        return {}
    n = len(W)
    acc = float((W["pred"] == W["actual"]).mean())
    per = float((W["yday"] == W["actual"]).mean())
    maj = float((W["prior"] == W["actual"]).mean())
    P = W[["p_trend", "p_rot", "p_shock"]].to_numpy()
    y = np.array([REGIMES.index(a) for a in W["actual"]])
    ll = float(-np.mean(np.log(np.clip(P[np.arange(n), y], 1e-6, 1))))
    clim = np.array([np.mean(y[:max(1, i)] == k) if i else 1 / 3 for i in range(n) for k in range(3)]).reshape(n, 3)
    ll_c = float(-np.mean(np.log(np.clip(clim[np.arange(n), y], 1e-3, 1))))
    pr = np.exp(W["lr"]) * W["atr20"]
    mae = float(np.mean(np.abs(pr - W["rng"])))
    mae_y = float(np.mean(np.abs(W["rng_yday"] - W["rng"])))
    mae_a = float(np.mean(np.abs(W["atr20"] - W["rng"])))
    lo, hi = np.exp(W["lo"]) * W["atr20"], np.exp(W["hi"]) * W["atr20"]
    cov = float(((W["rng"] >= lo) & (W["rng"] <= hi)).mean())
    rwin = int((np.abs(pr - W["rng"]) < np.abs(W["atr20"] - W["rng"])).sum())
    dhit = float(((W["pup"] > 0.5) == (W["up"] > 0.5)).mean())
    bhit = float(((W["base_up"] > 0.5) == (W["up"] > 0.5)).mean())
    brier = float(np.mean((W["pup"] - W["up"]) ** 2))
    brier_b = float(np.mean((W["base_up"] - W["up"]) ** 2))
    shock_calls = W[W["pred"] == "shock"]
    return {"n": n, "regime_acc": round(acc, 3), "persist_acc": round(per, 3), "majority_acc": round(maj, 3),
            "logloss": round(ll, 3), "logloss_clim": round(ll_c, 3),
            "range_mae": round(mae, 1), "range_mae_yday": round(mae_y, 1), "range_mae_avg20": round(mae_a, 1),
            "range_cov80": round(cov, 3), "range_wins": rwin, "dir_hit": round(dhit, 3), "dir_base_hit": round(bhit, 3),
            "brier": round(brier, 4), "brier_base": round(brier_b, 4),
            "shock_calls": int(len(shock_calls)),
            "shock_call_hit": round(float((shock_calls["actual"] == "shock").mean()), 3) if len(shock_calls) else None,
            "actual_share": {r: round(float((W["actual"] == r).mean()), 3) for r in REGIMES}}


def score_by_span(W):
    out = {}
    for nm, (a, b) in SPANS.items():
        s = W[(W["sess"] >= dt.date.fromisoformat(a)) & (W["sess"] <= dt.date.fromisoformat(b))]
        out[nm] = score(s)
    return out


# ============================================================ signal table (forward NQ behaviour, by span)
def _span_mask(idx, nm):
    a, b = SPANS[nm]
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    return np.array([a <= x <= b for x in idx])


def signal_table(d):
    """Each signal is known at row D's close (or, for calendar, is a date fact of D+1). Outcome = session D+1:
    range ratio (range / prior 20-day mean) and up-share. Verdict per signal: 'adds info' if, for the range or the
    direction effect, the sign vs the rest of the days is the same in all three spans and Holm p < 0.05 (all tests)."""
    X, T = design(d), targets(d)
    rr = T["rng"] / d["atr20"]
    up = T["up"]
    nc = {k: np.array([calendar(n)[k] for n in X["next"]]) for k in ("dow", "month_end", "month_start", "opex_week",
                                                                       "opex_day", "roll_week", "quad_week", "holiday_week")}
    med_spr = d["spread"] > d["spread_med"]
    sig = {
        "VIX up > 10% today": d["dvix"] > math.log(1.10),
        "VIX down > 10% today": d["dvix"] < math.log(0.90),
        "VIX < 15": d["vix"] < 15, "VIX 15-20": (d["vix"] >= 15) & (d["vix"] < 20),
        "VIX 20-25": (d["vix"] >= 20) & (d["vix"] < 25), "VIX 25+": d["vix"] >= 25,
        "VIX above VIX3M (inverted)": d["term"] > 1.0,
        "VXN-VIX spread above its 1-yr median": med_spr.where(d["spread_med"].notna()),
        "today a shock day": d["regime"] == "shock", "today a trend day": d["regime"] == "trend",
        "today a rotation day": d["regime"] == "rotation",
        "today range > 1.3x its 20-day mean": d["rng"] > 1.3 * d["atr20"],
        "today range < 0.7x its 20-day mean": d["rng"] < 0.7 * d["atr20"],
        "NQ beat ES today": (d["rs1"] > 0).where(d["rs1"].notna()),
        "NQ beat ES over 5 days": (d["rs5"] > 0).where(d["rs5"].notna()),
        "NQ/ES ratio up over 20 days": (d["ratio_tr20"] > 0).where(d["ratio_tr20"].notna()),
        "NQ and ES closed opposite ways": d["diverge"],
        "next day Monday": pd.Series(nc["dow"] == 0, index=d.index),
        "next day Tuesday": pd.Series(nc["dow"] == 1, index=d.index),
        "next day Wednesday": pd.Series(nc["dow"] == 2, index=d.index),
        "next day Thursday": pd.Series(nc["dow"] == 3, index=d.index),
        "next day Friday": pd.Series(nc["dow"] == 4, index=d.index),
        "next day month-end (last 2)": pd.Series(nc["month_end"], index=d.index),
        "next day month-start (first 3)": pd.Series(nc["month_start"], index=d.index),
        "next day in OPEX week": pd.Series(nc["opex_week"], index=d.index),
        "next day OPEX Friday": pd.Series(nc["opex_day"], index=d.index),
        "next day in roll week": pd.Series(nc["roll_week"], index=d.index),
        "next day in quad-witching week": pd.Series(nc["quad_week"], index=d.index),
        "next day in a holiday week": pd.Series(nc["holiday_week"], index=d.index),
    }
    ok = rr.notna() & up.notna() & d["atr20"].notna()
    rows = []
    for name, s in sig.items():
        s = s.astype("float").where(s.notna())
        m = ok & s.notna()
        on = m & (s > 0.5)
        off = m & (s < 0.5)
        if on.sum() < 10:
            continue
        r = {"signal": name, "n": int(on.sum())}
        signs_r, signs_u = [], []
        for nm in SPANS:
            sm = _span_mask(d.index, nm)
            a, b = on & sm, off & sm
            if a.sum() >= 5 and b.sum() >= 5:
                dr = float(rr[a].mean() - rr[b].mean()); du = float(up[a].mean() - up[b].mean())
                r[nm] = {"n": int(a.sum()), "range_x": round(float(rr[a].mean()), 2), "up": round(float(up[a].mean()), 3),
                         "d_range": round(dr, 3), "d_up": round(du, 3)}
                signs_r.append(np.sign(dr)); signs_u.append(np.sign(du))
            else:
                r[nm] = {"n": int(a.sum())}
        x, y = rr[on], rr[off]
        tr = float((x.mean() - y.mean()) / math.sqrt(x.var() / len(x) + y.var() / len(y))) if len(x) > 2 else 0.0
        pu, qu = up[on], up[off]
        tu = float((pu.mean() - qu.mean()) / math.sqrt(max(pu.var(), 1e-9) / len(pu) + max(qu.var(), 1e-9) / len(qu)))
        r["t_range"], r["t_up"] = round(tr, 2), round(tu, 2)
        r["range_x"], r["up"] = round(float(x.mean()), 2), round(float(pu.mean()), 3)
        full = len(signs_r) == 3
        r["_stable_r"] = bool(full and len(set(signs_r)) == 1)
        r["_stable_u"] = bool(full and len(set(signs_u)) == 1)
        r["spans_tested"] = len(signs_r)
        rows.append(r)
    # Holm over every test in the table (2 per signal): a signal 'adds info' only if same sign in all 3 spans AND Holm p < 0.05
    ps = [(_p2(r["t_range"]), i, "range") for i, r in enumerate(rows)] + [(_p2(r["t_up"]), i, "up") for i, r in enumerate(rows)]
    ps.sort()
    m, run = len(ps), 0.0
    for j, (p, i, kind) in enumerate(ps):
        run = max(run, min(1.0, (m - j) * p))
        rows[i]["holm_" + kind] = round(run, 4)
    for r in rows:
        r["range_info"] = bool(r.pop("_stable_r") and r["holm_range"] < 0.05)
        r["dir_info"] = bool(r.pop("_stable_u") and r["holm_up"] < 0.05)
    return rows


def _p2(t):
    return math.erfc(abs(t) / math.sqrt(2))


def gap_table(d):
    """RTH gap (09:30 open vs prior 16:00 close) in units of the prior 20-day range: fill odds + continuation, by span."""
    g = d[d["gap_atr"].notna() & d["fill"].notna()].copy()
    g["b"] = pd.cut(g["gap_atr"].abs(), [0, 0.05, 0.15, 0.30, 99], labels=["tiny", "small", "medium", "large"], right=False)
    g["cont"] = np.sign(g["rc"] - g["ro"]) == np.sign(g["gap"])
    out = []
    for b in ["tiny", "small", "medium", "large"]:
        s = g[g["b"] == b]
        row = {"gap": b, "n": int(len(s)), "fill": round(float(s["fill"].mean()), 3), "cont": round(float(s["cont"].mean()), 3)}
        for nm in SPANS:
            ss = s[_span_mask(s.index, nm)]
            row[nm] = {"n": int(len(ss)), "fill": round(float(ss["fill"].mean()), 3) if len(ss) else None}
        out.append(row)
    return out


def smt_table(E):
    if E.empty:
        return []
    E = E.copy()
    E["span"] = ["2025" if x.year == 2025 else "2026 Jan-Jun" if x <= dt.date(2026, 6, 30) else "2026 Jul-Nov" for x in E["sess"]]
    out = []
    for kind, lab in (("both", "both indexes swept"), ("nq_only", "only NQ swept (ES held)"), ("es_only", "only ES swept (NQ held)")):
        s = E[E["kind"] == kind]
        row = {"kind": lab, "n": int(len(s)), "rev": round(float(s["rev"].mean()), 3) if len(s) else None,
               "fwd_pts": round(float(s["fwd"].mean()), 1) if len(s) else None}
        for sp in ("2025", "2026 Jan-Jun", "2026 Jul-Nov"):
            ss = s[s["span"] == sp]
            row[sp] = {"n": int(len(ss)), "rev": round(float(ss["rev"].mean()), 3) if len(ss) else None}
        out.append(row)
    return out


# ============================================================ forecast + hub
def forecast(asof=None, d=None):
    """The next-session forecast made with data through `asof` only (models fitted on outcomes known by then)."""
    if d is None:
        d = daily(asof)
    asof = d.index[-1]
    X, T = design(d), targets(d)
    M = Models(X.iloc[:-1], T.iloc[:-1], FEATS)
    xr = X.iloc[-1]
    if xr[FEATS].isna().any():
        xr = xr.copy()
        xr[FEATS] = xr[FEATS].astype(float).fillna(0.0)
    f = M.predict(xr)
    atr = float(d["atr20"].iloc[-1])
    nxt = next_session(asof)
    c = float(d["c"].iloc[-1])
    vxn = float(d["vxn"].iloc[-1]) if pd.notna(d["vxn"].iloc[-1]) else float(d["vix"].iloc[-1])
    return {"asof": asof.isoformat(), "for": nxt.isoformat(), "p": {r: round(float(p), 3) for r, p in zip(REGIMES, f["p"])},
            "regime": REGIMES[int(np.argmax(f["p"]))], "range": round(math.exp(f["lr"]) * atr),
            "range_lo": round(math.exp(f["lo"]) * atr), "range_hi": round(math.exp(f["hi"]) * atr),
            "pup": round(f["pup"], 3), "base_up": round(M.base_up, 3), "close": c, "atr20": round(atr, 1),
            "vxn_move": round(c * vxn / 100 / math.sqrt(252)), "train_n": M.n, "cal": calendar(nxt)}


def _f(x, nd=1):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), nd)


def build(asof=None, write=False, out=OUT):
    if isinstance(asof, str):
        asof = dt.date.fromisoformat(asof)
    d = daily(asof)
    asof = d.index[-1]
    F = forecast(d=d)
    W = walk_forward(d)
    sc = score(W)
    spans = score_by_span(W)
    # does ES add information? same window (ES era) with vs without the ES features
    es_era = d[d["es_c"].notna()].index
    es_ab = {}
    if len(es_era) > 300:
        dd = d[d.index >= es_era[0]]
        start = es_era[0] + dt.timedelta(days=200)
        Wa = walk_forward(dd, FEATS, start=start)
        Wb = walk_forward(dd, FEATS + ES_FEATS, start=start) if len(Wa) else Wa
        if len(Wa) and len(Wb):
            sa, sb = score(Wa), score(Wb)
            es_ab = {"n": sa["n"], "without_es": {k: sa[k] for k in ("regime_acc", "logloss", "range_mae", "dir_hit", "brier")},
                     "with_es": {k: sb[k] for k in ("regime_acc", "logloss", "range_mae", "dir_hit", "brier")}}
    sig = signal_table(d)
    gaps = gap_table(d)
    E = smt_events(asof)
    smt = smt_table(E)
    last = d.iloc[-1]
    cal = F["cal"]
    dow = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"][cal["dow"]]
    flags = [k for k, lab in (("month_end", "month-end"), ("month_start", "month-start"), ("opex_day", "OPEX Friday"),
                              ("opex_week", "OPEX week"), ("roll_week", "roll week"), ("holiday_week", "holiday week"),
                              ("early_close", "early close")) if cal[k]]
    flag_lab = {"month_end": "month-end", "month_start": "month-start", "opex_day": "OPEX Friday", "opex_week": "OPEX week",
                "roll_week": "roll week", "holiday_week": "holiday week", "early_close": "early close"}
    sig_by = {s["signal"]: s for s in sig}
    adds_r = [s["signal"] for s in sig if s["range_info"]]
    adds_d = [s["signal"] for s in sig if s["dir_info"]]
    reg = F["regime"]
    p = F["p"]
    lean = "up" if F["pup"] > 0.5 else "down"
    edge_pts = abs(F["pup"] - 0.5)
    lean_txt = f"lean {lean} {max(F['pup'], 1 - F['pup']):.0%}" if edge_pts >= 0.04 else "coin flip"
    hit_dir = sc.get("dir_hit")
    # ES today
    rs1 = last.get("rs1")
    es_txt, es_why = "no ES bar", "ES missing for this session"
    if pd.notna(rs1):
        es_txt = f"NQ {'led' if rs1 > 0 else 'lagged'} ES by {abs(rs1) * 100:.2f}%"
        es_why = (f"5-day {'NQ ahead' if last['rs5'] > 0 else 'ES ahead'} {abs(last['rs5']) * 100:.2f}%; NQ/ES ratio 20-day "
                  f"{'rising' if last['ratio_tr20'] > 0 else 'falling'}" if pd.notna(last.get("rs5")) and pd.notna(last.get("ratio_tr20"))
                  else "short ES history")
    smt_last = E[E["sess"] == asof] if not E.empty else E
    smt_txt = "none"
    if len(smt_last):
        bits = [f"{'low' if r.side == 'low' else 'high'}: {'NQ only' if r.kind == 'nq_only' else 'ES only' if r.kind == 'es_only' else 'both'}"
                for r in smt_last.itertuples()]
        smt_txt = "; ".join(bits)
    shock_n = sc.get("shock_calls", 0)
    today = [
        {"k": "Next session", "v": f"{dow} {F['for']}" + (" (" + ", ".join(flag_lab[k] for k in flags) + ")" if flags else ""),
         "why": "calendar from the date alone"},
        {"k": "Regime call", "v": f"{reg} {p[reg]:.0%}",
         "why": f"trend {p['trend']:.0%} / rotation {p['rotation']:.0%} / shock {p['shock']:.0%}; today was {last['regime']}; "
                f"type calls do NOT beat always-{W['prior'].mode()[0]} ({sc['regime_acc']:.0%} vs {sc['majority_acc']:.0%})"},
        {"k": "Expected range", "v": f"{F['range']} pts (80%: {F['range_lo']}-{F['range_hi']})",
         "why": f"20-day mean {F['atr20']:.0f} pts; VXN-implied 1-sigma move {F['vxn_move']} pts"},
        {"k": "Direction", "v": lean_txt,
         "why": f"the model says {F['pup']:.0%} up, a normal day is {F['base_up']:.0%}; on days it had not seen it was right {hit_dir:.0%} of the time, always saying up {sc.get('dir_base_hit', 0):.0%}: no real edge"},
        {"k": "VIX", "v": f"{last['vix']:.2f} ({last['vix_band']})" + (f", {math.expm1(last['dvix']) * 100:+.1f}% today" if pd.notna(last['dvix']) else ""),
         "why": (f"VIX/VIX3M {last['term']:.2f}" + (" inverted = stress" if last['term'] > 1 else "") if pd.notna(last['term']) else "no VIX3M")
                + (f"; VXN-VIX {last['spread']:.1f}" if pd.notna(last['spread']) else "")},
        {"k": "NQ vs ES", "v": es_txt, "why": es_why},
        {"k": "SMT today", "v": smt_txt, "why": "first sweep of the prior session's high / low; 'only one swept' = SMT"},
    ]
    gl = {g["gap"]: g for g in gaps}
    today.append({"k": "Gap odds", "v": f"small gap fills {gl['small']['fill']:.0%}, large {gl['large']['fill']:.0%}",
                  "why": "09:30 open vs prior 16:00 close, sized by the 20-day range; fill = touches the prior close in RTH"})
    stats = []
    for s in sig:
        if s["range_info"] or s["dir_info"] or s["signal"] in ("next day Thursday", "next day Monday", "NQ beat ES today", "VIX above VIX3M (inverted)",
                                                               "next day in OPEX week", "next day in roll week",
                                                               "next day month-end (last 2)", "next day in a holiday week",
                                                               "NQ and ES closed opposite ways", "VIX up > 10% today"):
            verdict = "range info" if s["range_info"] else "direction info" if s["dir_info"] else "noise"
            es = " (ES since 2025-04)" if "ES" in s["signal"] else ""
            stats.append({"k": s["signal"] + es, "v": f"range x{s['range_x']}, up {s['up']:.0%} -> {verdict}", "n": s["n"]})
    for row in smt:
        if row["n"]:
            stats.append({"k": f"Sweep: {row['kind']}", "v": f"reverses by 16:00 {row['rev']:.0%}, avg {row['fwd_pts']:+.0f} pts", "n": row["n"]})
    stats.append({"k": "Range model MAE", "v": f"{sc['range_mae']} pts vs {sc['range_mae_yday']} yesterday-copy, {sc['range_mae_avg20']} 20-day mean; 80% band holds {sc['range_cov80']:.0%}",
                  "n": sc["n"]})
    stats.append({"k": "Regime model", "v": f"{sc['regime_acc']:.0%} right vs {sc['persist_acc']:.0%} same-as-yesterday, {sc['majority_acc']:.0%} always-{W['prior'].mode()[0] if len(W) else '?'}",
                  "n": sc["n"]})
    if es_ab:
        stats.append({"k": "ES features added (ES era)", "v": f"regime {es_ab['without_es']['regime_acc']:.0%} -> {es_ab['with_es']['regime_acc']:.0%}, "
                      f"direction {es_ab['without_es']['dir_hit']:.0%} -> {es_ab['with_es']['dir_hit']:.0%}", "n": es_ab["n"]})
    levels = [{"price": round(float(last["h"]), 2), "name": "prior session high", "kind": "liquidity"},
              {"price": round(float(last["l"]), 2), "name": "prior session low", "kind": "liquidity"},
              {"price": round(float(last["rc"]), 2), "name": "RTH close (gap-fill level)", "kind": "gap"},
              {"price": round(F["close"] + F["vxn_move"], 2), "name": "VXN 1-sigma up", "kind": "band"},
              {"price": round(F["close"] - F["vxn_move"], 2), "name": "VXN 1-sigma down", "kind": "band"}]
    better_range = sc["range_mae"] < min(sc["range_mae_yday"], sc["range_mae_avg20"])
    head = (f"{dow}: expect {reg.upper()} ({p[reg]:.0%}), range about {F['range']} pts; "
            f"direction {'is a coin flip' if lean_txt == 'coin flip' else lean_txt + ' (weak)'}. Range forecasts {'work' if better_range else 'do not beat the 20-day average'}, "
            f"regime calls {'beat' if sc['regime_acc'] > max(sc['persist_acc'], sc['majority_acc']) else 'do not beat'} the naive guess.")
    hub = {"id": "intermarket", "title": "Cross-market & regime",
           "asof": dt.datetime.combine(asof, dt.time(17, 0)).isoformat() + " ET",
           "headline": head, "today": today, "stats": stats,
           "score": {"hits": sc["range_wins"], "tries": sc["n"],
                     "what": (f"range forecast closer than the 20-day average on {sc['range_wins']} of {sc['n']} sessions "
                              f"(walk-forward, out-of-sample); regime calls (monthly refit, past only) {sc['regime_acc']:.0%} vs same-as-yesterday "
                              f"{sc['persist_acc']:.0%} / always-{W['prior'].mode()[0]} {sc['majority_acc']:.0%}; log-loss {sc['logloss']} vs "
                              f"{sc['logloss_clim']} climatology; range MAE {sc['range_mae']} vs {sc['range_mae_avg20']} pts (20-day mean), "
                              f"80% band holds {sc['range_cov80']:.0%}; direction {sc['dir_hit']:.0%} vs {sc['dir_base_hit']:.0%} always-up"),
                     "by_span": {k: {kk: v.get(kk) for kk in ("n", "regime_acc", "persist_acc", "majority_acc", "range_mae",
                                                               "range_mae_avg20", "range_cov80", "dir_hit", "dir_base_hit")}
                                 for k, v in spans.items() if v},
                     "es_test": es_ab},
           "levels": levels,
           "forecast": {k: F[k] for k in ("for", "regime", "p", "range", "range_lo", "range_hi", "pup", "base_up", "train_n")},
           "signals_adding_info": {"range": adds_r, "direction": adds_d},
           "src": SRC,
           "method": (f"regime = trend (|C-O|/range >= {TREND_EFF}) / rotation / shock (range >= {SHOCK_RATIO}x 20-day mean); "
                      "numpy softmax + ridge on 19 facts at the prior close, refit monthly on the past only; signals judged by "
                      "same sign in 2021-25 + both 2026 halves and Holm p < 0.05 over all 58 tests")}
    if write:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(hub, fh, separators=(",", ":"), default=_json_default)
        os.replace(tmp, out)
    return hub


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (dt.date,)):
        return o.isoformat()
    raise TypeError(type(o))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--asof")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    h = build(a.asof, write=True, out=a.out)
    print(json.dumps({"headline": h["headline"], "score": h["score"]["what"]}, indent=1, default=_json_default))


if __name__ == "__main__":
    main()
