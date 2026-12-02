"""Context facts at a trade's entry (DESIGN.md next to this file). PAPER RESEARCH ONLY. No look-ahead:
5m facts use bars CLOSED before the entry; daily facts use sessions strictly before the trade's session.

    feats(entry_t, dr, entry_px, target_px, day) -> dict (raw facts) ; X(f) -> model vector
Also used read-only by tools/hubs/build_edge.py for today's read.
"""
from __future__ import annotations

import datetime as dt
import math
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ET = ZoneInfo("America/New_York")
TIER1 = ("FOMC rate decision", "CPI", "PPI", "Non-Farm")
NAMES = ["ldn", "pm", "atr_reg", "on_rng", "move", "pd_dist", "vix", "event", "mon", "fri", "bias", "room"]
_D = {}


def _load():
    if _D:
        return _D
    b = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    _D["t"] = b["time"].to_numpy(np.int64)
    for k in ("open", "high", "low", "close"):
        _D[k[0]] = b[k].to_numpy(float)
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"))
    d["date"] = pd.to_datetime(d["time"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    pc = d["close"].shift(1)
    tr = np.maximum(d["high"] - d["low"], np.maximum((d["high"] - pc).abs(), (d["low"] - pc).abs()))
    d["atr14"] = tr.rolling(14).mean()
    d["atr_med"] = d["atr14"].rolling(100, min_periods=40).median()
    _D["day"] = d.reset_index(drop=True)
    _D["dates"] = d["date"].to_numpy(str)
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))
    _D["vix_d"] = v["date"].to_numpy(str)
    _D["vix_c"] = v["close"].to_numpy(float)
    e = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    e = e[(e["impact"] == "high") & e["event"].apply(lambda s: any(str(s).startswith(k) for k in TIER1))]
    _D["t1"] = set(e["date"])
    return _D


def _et(ts):
    return dt.datetime.fromtimestamp(int(ts), ET)


def sess_open(day: str) -> int:
    """18:00 ET of the calendar day before the session date (Monday: Sunday 18:00)."""
    d = dt.date.fromisoformat(day)
    p = d - dt.timedelta(days=1)
    return int(dt.datetime(p.year, p.month, p.day, 18, 0, tzinfo=ET).timestamp())


def daily_prior(day: str):
    """The last daily row strictly before the session date (None if missing)."""
    D = _load()
    i = int(np.searchsorted(D["dates"], day)) - 1
    if i < 0:
        return None
    r = D["day"].iloc[i]
    if not np.isfinite(r["atr14"]):
        return None
    return r


def vix_prior(day: str):
    D = _load()
    i = int(np.searchsorted(D["vix_d"], day)) - 1
    return float(D["vix_c"][i]) if i >= 0 else float("nan")


def prior_close_1600(day: str):
    """Close of the last 5m bar opening at or before 15:55 ET before the session's 18:00 open."""
    D = _load()
    so = sess_open(day)
    j = int(np.searchsorted(D["t"], so)) - 1
    while j >= 0:
        e = _et(D["t"][j])
        if e.hour * 60 + e.minute <= 955:
            return float(D["c"][j])
        j -= 1
    return float("nan")


def feats(entry_t: int, dr: int, entry_px: float, target_px: float, day: str):
    """Raw context facts for one trade; None if the history is too short."""
    D = _load()
    r = daily_prior(day)
    if r is None:
        return None
    atr = float(r["atr14"])
    so = sess_open(day)
    t = D["t"]
    a = int(np.searchsorted(t, so))
    k = int(np.searchsorted(t, int(entry_t) - 300, side="right"))  # bars with open <= entry-300 are closed at entry
    if k <= a:
        hi = lo = op = float(entry_px)
    else:
        hi, lo, op = float(D["h"][a:k].max()), float(D["l"][a:k].min()), float(D["o"][a])
    e = _et(entry_t)
    mod = e.hour * 60 + e.minute
    # bias: prior close location + overnight inventory at min(entry, 09:30)
    rng = float(r["high"] - r["low"]) or 1.0
    clv = (float(r["close"]) - float(r["low"])) / rng
    cl = 1 if clv >= 0.7 else -1 if clv <= 0.3 else 0
    d0 = dt.date.fromisoformat(day)
    t930 = int(dt.datetime(d0.year, d0.month, d0.day, 9, 30, tzinfo=ET).timestamp())
    kin = int(np.searchsorted(t, min(int(entry_t), t930) - 300, side="right"))
    px_inv = float(D["c"][kin - 1]) if kin > a else float(entry_px)
    pcl = prior_close_1600(day)
    inv_x = (px_inv - pcl) / atr if np.isfinite(pcl) else 0.0
    inv = 1 if inv_x > 0.25 else -1 if inv_x < -0.25 else 0
    bias = (cl + inv) * dr
    # room vs target
    room = (lo + atr - entry_px) if dr > 0 else (entry_px - (hi - atr))
    tdist = abs(float(target_px) - float(entry_px)) or 1e-6
    # prior-day level ahead
    lv = [float(r["high"]), float(r["low"])]
    ahead = [(x - entry_px) * dr for x in lv if (x - entry_px) * dr > 0]
    pd_dist = min(2.0, min(ahead) / atr) if ahead else 2.0
    vix = vix_prior(day)
    return {"mod": mod, "ldn": int(mod < 480 or mod >= 1080), "pm": int(720 <= mod < 1080),
            "atr_reg": math.log(atr / float(r["atr_med"])) if np.isfinite(r["atr_med"]) and r["atr_med"] > 0 else 0.0,
            "on_rng": (hi - lo) / atr, "move": (float(entry_px) - op) * dr / atr, "pd_dist": pd_dist,
            "vix": math.log(vix) if np.isfinite(vix) and vix > 0 else math.log(18.0),
            "event": int(day in D["t1"]), "mon": int(d0.weekday() == 0), "fri": int(d0.weekday() == 4),
            "bias": bias, "cl": cl, "inv": inv, "room": math.log(min(10.0, max(0.1, room / tdist))),
            "room_pts": room, "tdist": tdist, "atr": atr}


def X(f):
    return np.array([float(f[n]) for n in NAMES], float)


# ------------------------------------------------------------------ walk-forward logistic (numpy)
def fit(Xm, y, lam=1.0, iters=60):
    mu, sd = Xm.mean(0), Xm.std(0)
    sd[sd < 1e-9] = 1.0
    Z = np.c_[np.ones(len(Xm)), (Xm - mu) / sd]
    w = np.zeros(Z.shape[1])
    R = np.eye(Z.shape[1]) * lam
    R[0, 0] = 0.0
    for _ in range(iters):  # Newton / IRLS
        p = 1.0 / (1.0 + np.exp(-Z @ w))
        g = Z.T @ (p - y) + R @ w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + R
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return {"w": w, "mu": mu, "sd": sd}


def predict(m, Xm):
    Z = np.c_[np.ones(len(Xm)), (Xm - m["mu"]) / m["sd"]]
    return 1.0 / (1.0 + np.exp(-Z @ m["w"]))


def walk_forward(rows, min_n=80):
    """rows: dicts with day, exit_day, x (vector), y (0/1). Monthly refit on rows whose exit_day < month start.
    Returns per row: p (None before min_n), lo / hi cuts (25th / 75th pct of in-sample P)."""
    out = [None] * len(rows)
    months = sorted({r["day"][:7] for r in rows})
    for mo in months:
        start = mo + "-01"
        tr = [r for r in rows if r["exit_day"] < start]
        idx = [i for i, r in enumerate(rows) if r["day"][:7] == mo]
        if len(tr) < min_n:
            for i in idx:
                out[i] = {"p": None, "lo": None, "hi": None}
            continue
        Xm = np.array([r["x"] for r in tr])
        y = np.array([r["y"] for r in tr], float)
        m = fit(Xm, y)
        pin = predict(m, Xm)
        lo, hi = float(np.quantile(pin, 0.25)), float(np.quantile(pin, 0.75))
        if idx:
            pp = predict(m, np.array([rows[i]["x"] for i in idx]))
            for i, p in zip(idx, pp):
                out[i] = {"p": float(p), "lo": lo, "hi": hi}
    return out


def auc(p, y):
    p, y = np.asarray(p, float), np.asarray(y, int)
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    r = pd.Series(np.r_[pos, neg]).rank().to_numpy()
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))
