"""research/kit/stats.py -- the measuring stick (paper research only; promoted from the 12-07 quant harness).

    stats(tr)                      per-period table: trades, trades/wk, win%, PF, net $, $/month, max DD $, avg R (+ survivor flag)
    daily(tr)                      daily $ over every trading day (zeros on no-trade days)
    deflated_sharpe(dly, n)        Bailey & Lopez de Prado (2014) DSR on daily P&L, n = honest variant count
    holm(pvals)                    Holm-Bonferroni step-down: adjusted p and reject flags (family-wise error control)
    block_bootstrap(x, ...)        moving-block bootstrap CI / P(stat <= 0) of a daily series (5-day blocks by default)
    placebo(sig, ...)              random-direction / random-day null on the SAME simulator
    verdict(sig, n_variants)       all of it: SURVIVOR = every period net > 0 and PF >= 1.15 + both placebo p < 0.05 + DSR >= 0.95
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

from . import bars as B
from .sim import _ts, simulate

PERIODS = [("2021-10..2024-12", "2021-10-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"),
           ("2026H1", "2026-01-01", "2026-06-30"), ("2026Jul-Dec4", "2026-07-01", "2026-12-04")]
SURVIVE_PF = 1.15
DATA_START = "2021-10-18"
_N = NormalDist()


def pf(x) -> float:
    x = np.asarray(x, float)
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def max_dd(x) -> float:
    """Max closed-trade drawdown in $ of a P&L sequence (starts from 0)."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def stats(tr: pd.DataFrame, col: str = "usd", periods=PERIODS, all_end: str = "2026-12-04") -> pd.DataFrame:
    """Per-period table + ALL row; attrs: by_year, worst_year, worst_year_usd, survivor_periods."""
    if len(tr) == 0:
        return pd.DataFrame()
    d = pd.to_datetime(pd.Series(tr["day"]).astype(str))
    out = []
    for name, a, z in list(periods) + [("ALL", "2021-10-01", all_end)]:
        A, Z = max(pd.Timestamp(a), pd.Timestamp(DATA_START)), pd.Timestamp(z)
        m = ((d >= A) & (d <= Z)).to_numpy()
        x = tr.loc[m, col].to_numpy(float)
        days = (Z - A).days + 1
        out.append({"period": name, "trades": int(m.sum()), "tr_wk": round(m.sum() / (days / 7), 2),
                    "win%": round(100 * (x > 0).mean(), 1) if len(x) else np.nan, "PF": round(pf(x), 2) if len(x) else np.nan,
                    "net$": round(x.sum(), 0), "$/mo": round(x.sum() / (days / 30.44), 0), "maxDD$": round(max_dd(x), 0),
                    "avgR": round(tr.loc[m, "r"].mean(), 3) if "r" in tr and m.any() else np.nan})
    df = pd.DataFrame(out).set_index("period")
    yr = tr.groupby(d.dt.year.values)[col].sum()
    df.attrs["by_year"] = yr.round(0).to_dict()
    df.attrs["worst_year"] = int(yr.idxmin())
    df.attrs["worst_year_usd"] = round(float(yr.min()), 0)
    p = df.loc[[n for n, _, _ in periods]]
    df.attrs["survivor_periods"] = bool(((p["net$"] > 0) & (p["PF"] >= SURVIVE_PF)).all())
    return df


def report(tr, col="usd", title=""):
    s = stats(tr, col)
    if s.empty:
        return f"{title}: no trades"
    return (f"{title}\n{s.to_string()}\nby year: {s.attrs['by_year']}  worst year {s.attrs['worst_year']} "
            f"({s.attrs['worst_year_usd']:+.0f}$)  all-periods net>0 & PF>={SURVIVE_PF}: {s.attrs['survivor_periods']}")


def daily(tr, col="usd", sym="NQ", start=DATA_START, end="2026-12-04", days=None):
    """Daily P&L over EVERY trading day (zeros on no-trade days). days = explicit trading-day index (else from the 5m bars)."""
    if days is None:
        b = B.load_bars(sym, "5m")
        days = pd.Index(sorted(set(b["day"])))
    days = pd.Index(days)
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    s = tr.groupby("day")[col].sum() if len(tr) else pd.Series(dtype=float)
    return s.reindex(days, fill_value=0.0)


# ------------------------------------------------------------------ multiple testing
def deflated_sharpe(dly, n_variants: int, sr_var_trials: float | None = None) -> dict:
    """Bailey & Lopez de Prado (2014) deflated Sharpe on a DAILY P&L series (zeros included).
    n_variants = every variant tried (honest count). sr_var_trials = variance of per-day Sharpe across trials (default 1/T).
    dsr = P(true SR > 0 after selecting the best of n_variants)."""
    x = np.asarray(dly, float)
    T = len(x)
    sd = x.std(ddof=1) if T > 1 else 0.0
    if T < 30 or sd == 0:
        return {"dsr": float("nan")}
    sr = x.mean() / sd
    z = (x - x.mean()) / sd
    sk, ku = float((z ** 3).mean()), float((z ** 4).mean())
    V = sr_var_trials if sr_var_trials is not None else 1.0 / T
    N = max(int(n_variants), 1)
    g = 0.5772156649
    sr0 = 0.0 if N == 1 else math.sqrt(V) * ((1 - g) * _N.inv_cdf(1 - 1 / N) + g * _N.inv_cdf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    dsr = _N.cdf((sr - sr0) * math.sqrt(T - 1) / den)
    return {"sr_daily": round(float(sr), 4), "sr_annual": round(float(sr) * math.sqrt(252), 2), "sr0_daily": round(sr0, 4),
            "skew": round(sk, 2), "kurt": round(ku, 2), "T": T, "n_variants": N, "dsr": round(dsr, 4)}


def holm(pvals, alpha: float = 0.05) -> dict:
    """Holm-Bonferroni step-down. Returns {"p_adj": [...], "reject": [...]} in the input order.
    p_adj(i) = max over the first i sorted of (m - k) * p_(k), capped at 1."""
    p = np.asarray(list(pvals), float)
    m = len(p)
    if m == 0:
        return {"p_adj": [], "reject": []}
    order = np.argsort(p, kind="stable")
    adj_sorted = np.minimum(1.0, np.maximum.accumulate((m - np.arange(m)) * p[order]))
    adj = np.empty(m)
    adj[order] = adj_sorted
    return {"p_adj": [float(a) for a in adj], "reject": [bool(a <= alpha) for a in adj]}


# ------------------------------------------------------------------ bootstrap
def block_indices(n_out: int, n_src: int, rng, block: int = 5) -> list:
    """Moving-block resample: random start, `block` consecutive days (wrapping), repeated to n_out. Same draw order as the
    12-07 combine MC, so the MC engine reproduces it with the same seed."""
    idx = []
    while len(idx) < n_out:
        s = rng.integers(0, n_src)
        idx += [(s + i) % n_src for i in range(block)]
    return idx[:n_out]


def block_bootstrap(x, stat=np.mean, n: int = 2000, block: int = 5, seed: int = 1, ci: float = 0.8) -> dict:
    """Moving-block bootstrap of a daily series: stat estimate, the central `ci` interval, and P(stat <= 0)."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    vals = np.array([stat(x[block_indices(len(x), len(x), rng, block)]) for _ in range(n)])
    lo, hi = np.percentile(vals, [50 * (1 - ci), 100 - 50 * (1 - ci)])
    return {"stat": float(stat(x)), "lo": float(lo), "hi": float(hi), "ci": ci, "p_le_0": float((vals <= 0).mean()),
            "n": n, "block": block}


# ------------------------------------------------------------------ placebo
def placebo(sig: pd.DataFrame, sym="NQ", n=200, mode="direction", seed=7, col="usd", sim_kw=None, metric="net"):
    """Null tests on the SAME simulator. Stops/targets become distances from the original entry bar open.
    mode "direction": same times, random side. mode "time": same side/distances, entry moved to the same time of day on a
    random other day within +-20 calendar days. p = (1 + #null >= actual) / (n + 1)."""
    sim_kw = sim_kw or {}
    rng = np.random.default_rng(seed)
    T, O, *_ = B.arrays(sym)
    base = simulate(sig, sym, **sim_kw)

    def met(tr):
        if len(tr) == 0:
            return 0.0
        x = tr[col].to_numpy(float)
        return float(x.sum()) if metric == "net" else pf(x)
    act = met(base)
    s = sig.reset_index(drop=True).copy()
    times = np.array([_ts(x) for x in s["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    ref = O[ii]
    if "stop" in s and s["stop"].notna().any():
        s["stop_pts"] = np.abs(ref - s["stop"].to_numpy(float))
    if "target" in s and s["target"].notna().any():
        s["target_pts"] = np.abs(s["target"].to_numpy(float) - ref)
    s = s.drop(columns=[c for c in ("stop", "target", "limit", "limit_until") if c in s])
    if "exit_time" in s:
        s["hold"] = np.array([_ts(x) for x in s["exit_time"]]) - times
    rth = B.load_bars(sym, "5m")["rth"].to_numpy()
    null = []
    for _ in range(n):
        p = s.copy()
        if mode == "direction":
            p["side"] = rng.choice([-1, 1], len(p))
        else:
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _try in range(12):
                k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
                cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
                ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
                if not todo.any():
                    break
            p["time"] = T[j]
            if "exit_time" in p:
                p["exit_time"] = T[j] + p["hold"].to_numpy()
        null.append(met(simulate(p.drop(columns=["hold"], errors="ignore"), sym, **sim_kw)))
    null = np.array(null)
    return {"mode": mode, "metric": metric, "actual": round(act, 2), "null_mean": round(float(null.mean()), 2),
            "null_p95": round(float(np.percentile(null, 95)), 2), "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4), "n": n}


def is_survivor(periods_ok: bool, p_dir: float, p_time: float, dsr: float) -> bool:
    """The 12-07 survivor rule in one place."""
    return bool(periods_ok) and p_dir < 0.05 and p_time < 0.05 and (dsr if dsr == dsr else 0) >= 0.95


def verdict(sig, sym="NQ", n_variants=1, n_placebo=200, sim_kw=None, title="", quiet=False):
    """sim + period table + both placebos + deflated Sharpe + survivor flag."""
    sim_kw = sim_kw or {}
    tr = simulate(sig, sym, **sim_kw)
    st = stats(tr)
    pd_ = placebo(sig, sym, n_placebo, "direction", sim_kw=sim_kw)
    pt_ = placebo(sig, sym, n_placebo, "time", sim_kw=sim_kw)
    ds = deflated_sharpe(daily(tr, sym=sym), n_variants)
    ok = is_survivor(st.attrs.get("survivor_periods", False), pd_["p"], pt_["p"], ds.get("dsr", float("nan")))
    if not quiet:
        print(report(tr, title=title))
        print("placebo direction", pd_, "\nplacebo time", pt_, "\ndeflated Sharpe", ds, "\nSURVIVOR:", ok)
    return {"trades": tr, "stats": st, "placebo_dir": pd_, "placebo_time": pt_, "dsr": ds, "survivor": ok}
