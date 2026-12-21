"""Walk-forward test of each signal: rank at each rebalance (monthly; weekly for short-horizon signals), buy the top
bucket equal-weight, hold to the next rebalance, pay costs on every change. No look-ahead: a signal at date d uses data
public by d and earns the return from d's close to the next rebalance close.

Costs: 10 bps per side commission/slippage + a 5 bps half-spread estimate for large caps = 15 bps per side on turnover.
Split: in-sample 2010-2018 (fit), out-of-sample 2019-today (judge). Also by calendar year.
Haircut: deflated Sharpe ratio (Bailey & Lopez de Prado 2014) on the out-of-sample excess return vs SPY, with the number
of variants tried (every signal x bucket size x frequency we ran) as the trial count.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

COST_SIDE = 0.0010 + 0.0005
IS_END = pd.Timestamp("2018-12-31")
OOS_START = pd.Timestamp("2019-01-01")


def run(sig: pd.DataFrame, px: pd.DataFrame, univ: pd.DataFrame, top_frac=0.2, min_names=5, max_names=None,
        cost_side=COST_SIDE, absolute=False) -> pd.DataFrame:
    """-> DataFrame per rebalance period: date (formation), end, ret_gross, ret, turnover, n, names.
    absolute=True: hold every name with a score (event signals like insider buying), else the top `top_frac`."""
    dates = sig.index
    p = px.reindex(px.index.union(dates)).ffill(limit=5)
    rows, prev = [], {}
    for i in range(len(dates) - 1):
        d, nx = dates[i], dates[i + 1]
        s = sig.loc[d].where(univ.loc[d].fillna(False).astype(bool)).dropna()
        if absolute:
            pick = list(s.sort_values(ascending=False).index)
        else:
            k = max(min_names, int(round(len(s) * top_frac))) if len(s) >= min_names * 2 else 0
            pick = list(s.sort_values(ascending=False).index[:k])
        if max_names:
            pick = pick[:max_names]
        if len(pick) < (1 if absolute else min_names):
            w = {}
        else:
            w = {t: 1.0 / len(pick) for t in pick}
        r0, r1 = p.loc[d], p.loc[nx]
        gross = 0.0
        for t, wt in w.items():
            a, b = r0.get(t), r1.get(t)
            if a and b and a == a and b == b:
                gross += wt * (b / a - 1)
            else:                                     # delisted / no print: last known price (0 return beyond)
                last = px[t].loc[:nx].dropna()
                gross += wt * ((last.iloc[-1] / a - 1) if len(last) and a and a == a else 0.0)
        names = set(w) | set(prev)
        turn = sum(abs(w.get(t, 0) - prev.get(t, 0)) for t in names)
        rows.append({"date": d, "end": nx, "ret_gross": gross, "ret": gross - turn * cost_side,
                     "turnover": turn / 2, "n": len(w), "names": ",".join(pick[:60]), "invested": bool(w)})
        prev = w
    return pd.DataFrame(rows)


def bench_returns(bench: pd.Series, res: pd.DataFrame) -> pd.Series:
    b = bench.reindex(bench.index.union(res["date"]).union(res["end"])).ffill()
    return pd.Series([b[e] / b[d] - 1 for d, e in zip(res["date"], res["end"])], index=res.index)


def max_dd(r: pd.Series) -> float:
    if r.empty:
        return 0.0
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())


def stats(res: pd.DataFrame, spy: pd.Series, qqq: pd.Series, ew: pd.Series | None, per_year: float) -> dict:
    """Numbers for one window. Excess = annualized (portfolio - benchmark) mean return."""
    if res.empty:
        return {"n_periods": 0}
    r = res["ret"].where(res["invested"], spy)       # not invested (no names) = sit in SPY
    ex_spy, ex_qqq = r - spy, r - qqq
    sd = r.std(ddof=1)
    out = {
        "n_periods": int(len(r)),
        "avg_names": round(float(res.loc[res["invested"], "n"].mean() or 0), 1) if res["invested"].any() else 0,
        "invested_pct": round(100 * float(res["invested"].mean()), 1),
        "cagr_pct": round(float(100 * ((1 + r).prod() ** (per_year / len(r)) - 1)), 2),
        "annual_excess_spy_pct": round(100 * per_year * float(ex_spy.mean()), 2),
        "annual_excess_qqq_pct": round(100 * per_year * float(ex_qqq.mean()), 2),
        "hit_rate_vs_spy": round(float((ex_spy > 0).mean()), 3),
        "sharpe": round(float(r.mean() / sd * math.sqrt(per_year)), 2) if sd > 0 else 0.0,
        "ir_vs_spy": round(float(ex_spy.mean() / ex_spy.std(ddof=1) * math.sqrt(per_year)), 2) if ex_spy.std(ddof=1) > 0 else 0.0,
        "max_dd_pct": round(100 * max_dd(r), 1),
        "spy_max_dd_pct": round(100 * max_dd(spy), 1),
        "turnover_pct": round(100 * float(res["turnover"].mean()), 1),
    }
    if ew is not None:
        ex_ew = r - ew
        se = ex_ew.std(ddof=1) / math.sqrt(len(ex_ew)) if len(ex_ew) > 1 else float("nan")
        out["annual_excess_ew_pct"] = round(100 * per_year * float(ex_ew.mean()), 2)
        out["t_vs_ew"] = round(float(ex_ew.mean() / se), 2) if se and se == se and se > 0 else 0.0
    return out


def by_year(res: pd.DataFrame, spy: pd.Series) -> dict:
    r = res["ret"].where(res["invested"], spy)
    yrs = pd.to_datetime(res["end"]).dt.year
    out = {}
    for y in sorted(yrs.unique()):
        m = yrs == y
        out[int(y)] = {"ret_pct": round(100 * float((1 + r[m]).prod() - 1), 1),
                       "spy_pct": round(100 * float((1 + spy[m]).prod() - 1), 1)}
    return out


def _norm_ppf(p):
    # Acklam's rational approximation (no scipy needed)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl, ph = 0.02425, 1 - 0.02425
    if p < pl:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > ph:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def deflated_sharpe(x: pd.Series, n_trials: int, sr_var: float | None = None) -> float:
    """Probability the true per-period Sharpe of `x` beats the best Sharpe expected from `n_trials` noise strategies
    (Bailey & Lopez de Prado 2014, skew/kurtosis corrected)."""
    x = pd.Series(x).dropna()
    T = len(x)
    if T < 12 or x.std(ddof=1) == 0:
        return 0.0
    sr = x.mean() / x.std(ddof=1)
    g3 = float(((x - x.mean()) ** 3).mean() / x.std(ddof=0) ** 3)
    g4 = float(((x - x.mean()) ** 4).mean() / x.std(ddof=0) ** 4)
    v = sr_var if sr_var is not None else 1.0 / T
    N = max(int(n_trials), 2)
    emc = 0.5772156649
    sr0 = math.sqrt(v) * ((1 - emc) * _norm_ppf(1 - 1.0 / N) + emc * _norm_ppf(1 - 1.0 / (N * math.e)))
    den = math.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr * sr))
    return round(_norm_cdf((sr - sr0) * math.sqrt(T - 1) / den), 3)


def verdict(is_s: dict, oos_s: dict, dsr: float) -> str:
    """works: beat SPY after costs in BOTH halves and the out-of-sample edge survives the multiple-testing haircut
    (DSR >= 0.5: better than the best of the noise variants); weak: positive out-of-sample but not both; no edge: else."""
    if not oos_s.get("n_periods"):
        return "no edge"
    o, i = oos_s.get("annual_excess_spy_pct", 0), is_s.get("annual_excess_spy_pct", 0)
    if o > 0 and i > 0 and dsr >= 0.5:
        return "works"
    if o > 0:
        return "weak"
    return "no edge"


def split(res, spy, qqq, ew):
    m_is = pd.to_datetime(res["end"]) <= IS_END
    m_oos = pd.to_datetime(res["date"]) >= OOS_START
    return (res[m_is], spy[m_is], qqq[m_is], None if ew is None else ew[m_is]), \
           (res[m_oos], spy[m_oos], qqq[m_oos], None if ew is None else ew[m_oos])


def ew_returns(px: pd.DataFrame, univ: pd.DataFrame, dates) -> pd.Series:
    """Equal-weight return of the whole universe each period (the 'average big stock' baseline)."""
    p = px.reindex(px.index.union(dates)).ffill(limit=5)
    out = []
    for i in range(len(dates) - 1):
        d, nx = dates[i], dates[i + 1]
        u = univ.loc[d].fillna(False).astype(bool)
        a, b = p.loc[d][u], p.loc[nx][u]
        r = (b / a - 1).dropna()
        out.append(float(r.mean()) if len(r) else 0.0)
    return pd.Series(out)


def combine_scores(sigs: dict, weights: dict, univ: pd.DataFrame) -> pd.DataFrame:
    """Weighted average of cross-sectional percentile ranks (inside the universe). Missing factor = neutral 0.5."""
    tot = None
    wsum = sum(weights.values()) or 1.0
    for k, w in weights.items():
        r = sigs[k].where(univ).rank(axis=1, pct=True).fillna(0.5).where(univ)
        tot = r * w if tot is None else tot + r * w
    return tot / wsum
