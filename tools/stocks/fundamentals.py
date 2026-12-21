"""Point-in-time fundamentals from the compact SEC extracts: quarterly values (Q4 = fiscal year minus Q1-Q3), trailing
twelve months, and the date each number became public (the filing date; for EPS the 8-K 2.02 earnings release if one came
first). Nothing is used before the day it was filed."""
from __future__ import annotations

import datetime as dt

import pandas as pd


def _d(s):
    return dt.date.fromisoformat(s) if s else None


def _first_filed(rows):
    """[[end, start, val, filed, form]] -> {(start, end): (val, filed)} keeping the FIRST filing of each period."""
    out = {}
    for end, start, val, filed, form in rows:
        if val is None or not filed:
            continue
        k = (start, end)
        if k not in out or filed < out[k][1]:
            out[k] = (float(val), filed)
    return out


def quarterly(rows) -> pd.DataFrame:
    """Duration concept -> DataFrame [end, start, val, filed] of 3-month values (derived Q4 included), sorted by end."""
    per = _first_filed(rows)
    q, fy = {}, []
    for (start, end), (val, filed) in per.items():
        if not start:
            continue
        days = (_d(end) - _d(start)).days
        if 80 <= days <= 100:
            if end not in q or filed < q[end][2]:
                q[end] = (start, val, filed)
        elif 350 <= days <= 380:
            fy.append((start, end, val, filed))
    for start, end, val, filed in fy:
        if end in q:
            continue
        s0, e0 = _d(start) - dt.timedelta(days=6), _d(end) + dt.timedelta(days=6)
        inside = [(e, v) for e, v in q.items() if _d(v[0]) >= s0 and _d(e) <= e0]
        if len(inside) == 3:
            q4_start = max(e for e, _ in inside)
            q[end] = ((_d(q4_start) + dt.timedelta(days=1)).isoformat(), val - sum(v[1] for _, v in inside), filed)
    df = pd.DataFrame([(e, v[0], v[1], v[2]) for e, v in q.items()], columns=["end", "start", "val", "filed"])
    return df.sort_values("end").reset_index(drop=True)


def ttm(qdf: pd.DataFrame) -> pd.DataFrame:
    """Quarterly -> trailing-twelve-month sums [end, val, filed] where 4 consecutive quarters exist (span <= 380 days)."""
    out = []
    if len(qdf) < 4:
        return pd.DataFrame(columns=["end", "val", "filed"])
    ends = list(qdf["end"])
    for i in range(3, len(qdf)):
        span = (_d(ends[i]) - _d(qdf["start"].iloc[i - 3])).days
        if 350 <= span <= 380:
            out.append((ends[i], float(qdf["val"].iloc[i - 3:i + 1].sum()), max(qdf["filed"].iloc[i - 3:i + 1])))
    return pd.DataFrame(out, columns=["end", "val", "filed"])


def instant(rows) -> pd.DataFrame:
    per = {}
    for end, start, val, filed, form in rows:
        if val is None or not filed:
            continue
        if end not in per or filed < per[end][1]:
            per[end] = (float(val), filed)
    df = pd.DataFrame([(e, v[0], v[1]) for e, v in per.items()], columns=["end", "val", "filed"])
    return df.sort_values("end").reset_index(drop=True)


MAX_AGE_DAYS = 500          # a figure older than this (a company that stopped filing) is treated as unknown


def _asof_series(df: pd.DataFrame, dates: pd.DatetimeIndex, col="val", max_age=MAX_AGE_DAYS) -> pd.Series:
    """Value known on each date (latest filed <= date; among those the latest period end); unknown once stale."""
    if df is None or df.empty:
        return pd.Series(float("nan"), index=dates)
    d = df.copy()
    d["filed"] = pd.to_datetime(d["filed"])
    d = d.sort_values(["filed", "end"]).drop_duplicates("filed", keep="last")
    # a later filing about an OLDER period must not overwrite a newer period: keep the running newest end
    d["end_max"] = d["end"].cummax()
    d = d[d["end"] == d["end_max"]]
    s = pd.Series(d[col].values, index=d["filed"].values)
    when = pd.Series(d["filed"].values, index=d["filed"].values)
    v = s.reindex(s.index.union(dates)).ffill().reindex(dates)
    age = (pd.Series(dates, index=dates) - when.reindex(when.index.union(dates)).ffill().reindex(dates)).dt.days
    return v.where(age <= max_age)


def company_panel(facts: dict, dates: pd.DatetimeIndex) -> dict:
    """-> {name: Series over `dates`}: ttm_rev, ttm_gp, ttm_ni, assets, shares (+ the filing refs for evidence)."""
    out = {}
    rev_q, cogs_q, gp_q, ni_q = (quarterly(facts.get(k, [])) for k in ("rev", "cogs", "gp", "ni"))
    out["ttm_rev"] = _asof_series(ttm(rev_q), dates)
    gp_t = ttm(gp_q)
    if gp_t.empty and not rev_q.empty and not cogs_q.empty:
        m = rev_q.merge(cogs_q, on=["end", "start"], suffixes=("_r", "_c"))
        if not m.empty:
            m = pd.DataFrame({"end": m["end"], "start": m["start"], "val": m["val_r"] - m["val_c"],
                              "filed": m[["filed_r", "filed_c"]].max(axis=1)})
            gp_t = ttm(m)
    out["ttm_gp"] = _asof_series(gp_t, dates)
    out["ttm_ni"] = _asof_series(ttm(ni_q), dates)
    out["assets"] = _asof_series(instant(facts.get("assets", [])), dates)
    out["shares"] = _asof_series(instant(facts.get("shares", [])), dates)
    return out


def eps_events(facts: dict, er_dates: list) -> pd.DataFrame:
    """Quarterly diluted EPS -> [end, eps, known, sue, accn_or_form] with standardized unexpected earnings
    (seasonal random walk: EPS_q - EPS_q-4, scaled by the std of the last 8 such changes; Bernard & Thomas 1989).
    known = the 8-K item 2.02 release date between quarter end and the 10-Q/10-K filing, else the filing date."""
    q = quarterly(facts.get("eps", []))
    if len(q) < 6:
        return pd.DataFrame(columns=["end", "eps", "known", "sue", "ref"])
    er = sorted(er_dates)
    rows = []
    for i in range(len(q)):
        end, filed = q["end"].iloc[i], q["filed"].iloc[i]
        cands = [d for d, a in er if end < d <= filed]
        known, ref = (cands[0], [a for d, a in er if d == cands[0]][0]) if cands else (filed, "10-Q/10-K")
        rows.append([end, q["val"].iloc[i], known, ref])
    df = pd.DataFrame(rows, columns=["end", "eps", "known", "ref"])
    ch = df["eps"] - df["eps"].shift(4)
    sd = ch.shift(1).rolling(8, min_periods=4).std()
    df["sue"] = ch / sd.replace(0, float("nan"))
    return df.dropna(subset=["sue"])
