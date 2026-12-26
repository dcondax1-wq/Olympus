"""Tomorrow's NQ range: how many points between the high and the low (lane s-range, research/wave26/s-range/). Research and information
only: reads data/, writes one small JSON, imports nothing from the bot, says nothing about up or down.

    python -X utf8 tools/range_forecast.py                 # print it and write tools/web_public/nq/hubs/range.json
    python -X utf8 tools/range_forecast.py --print         # print only

The model: ridge on log(range / mean of the last 20 sessions). Facts at the prior evening: yesterday, 5-day and 20-day means, VXN's one-day
move, VIX, VIX change, VIX / VIX3M, weekday, release days, half days. At 02:00 and 09:29 the range already made is added. Refit each month
on the past only. Futures bars only (data/NQ_5m.csv).
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "range.json")
L2, MIN_TRAIN = 5.0, 250
MEM = ["m1", "m5", "m20"]
VOL = ["vxn", "vix", "vix_chg", "term"]
CAL = ["mon", "fri", "cpi", "nfp", "ppi", "fomc", "half", "holiday"]
MODELS = {"M1": MEM, "M2": MEM + VOL, "M3": MEM + VOL + CAL, "M4": MEM + VOL + CAL + ["a_rng", "a_move"], "M5": MEM + VOL + CAL + ["o_rng", "o_move"]}
SOFAR = {"M4": "a_hl", "M5": "o_hl"}
TARGETS = ("full", "rth")


def _daily(name, cols):
    d = pd.read_csv(os.path.join(DATA, f"{name}_1d.csv"))
    d.index = pd.to_datetime(d["date"])
    return d[cols].apply(pd.to_numeric, errors="coerce")


def _prior(s, days, max_age=6):
    """Last value dated strictly before each day."""
    s = s.dropna()
    k = np.searchsorted(s.index.to_numpy(), days.to_numpy(), side="left") - 1
    age = (days.to_numpy() - s.index.to_numpy()[np.maximum(k, 0)]) / np.timedelta64(1, "D")
    return np.where((k >= 0) & (age <= max_age), s.to_numpy(float)[np.maximum(k, 0)], np.nan)


def releases():
    """{kind: set of dates}: the bar-checked history, then the official schedule for later dates."""
    out = {k: set() for k in ("cpi", "nfp", "ppi", "fomc")}
    c = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    c = c[c["use"].astype(str).str.lower() == "true"]
    for d, k in zip(c["date"], c["kind"]):
        if k in out:
            out[k].add(d)
    last = max(max(v) for v in out.values())
    e = pd.read_csv(os.path.join(DATA, "news", "events.csv"))
    for d, n in zip(e["date"], e["event"]):
        if d > last:
            for k, w in (("cpi", "CPI"), ("nfp", "Non-Farm"), ("ppi", "PPI"), ("fomc", "FOMC rate")):
                if n.startswith(w):
                    out[k].add(d)
    return out


def is_half(d, trading):
    """Early closes known from the calendar: day after Thanksgiving, Dec 24, Jul 3."""
    return bool((d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29) or (d.month == 12 and d.day == 24) or
                (d.month == 7 and d.day == 3 and trading(dt.date(d.year, 7, 4) + dt.timedelta(days=0)) is False and d.weekday() < 4))


def bars():
    b = pd.read_csv(os.path.join(DATA, "NQ_5m.csv"), usecols=["time", "open", "high", "low", "close"])
    et = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    b["mod"] = et.dt.hour * 60 + et.dt.minute
    b["day"] = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    return b[b["day"].dt.dayofweek < 5]


@functools.lru_cache(maxsize=2)
def frame(extra=True):
    """One row per session (+ the next one when extra): targets and facts. Every fact is known at its clock."""
    from tools.hubs import build_intermarket as IM
    b = bars()
    m = b["mod"]

    def win(k, pre):
        g = b[k].groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("open", "size"))
        return pd.DataFrame({pre + "hl": g.h - g.l, pre + "mv": (g.c - g.o).abs(), pre + "n": g.n, pre + "open": g.o})
    d = win(m >= 0, "f_").join(win((m >= 570) & (m < 960), "r_")).join(win((m >= 1080) | (m < 120), "a_")).join(win((m >= 1080) | (m < 570), "o_"))
    d = d[(d.r_n >= 30) & (d.f_n >= 60)].drop(columns=["r_open", "a_open", "o_open"])
    if extra:
        now = dt.datetime.now(dt.timezone.utc).astimezone(ZoneInfo("America/New_York"))
        nx = max(IM.next_session(d.index[-1].date()), now.date() + dt.timedelta(days=int(now.hour >= 17)))
        while not IM.is_trading_day(nx):                     # tonight's session even when the last bars are a day or two old
            nx = IM.next_session(nx)
        d.loc[pd.Timestamp(nx)] = np.nan
    days = d.index
    f = pd.DataFrame({"full": d.f_hl, "rth": d.r_hl, "a_hl": d.a_hl, "o_hl": d.o_hl, "open18": d.f_open}, index=days)
    from tools.quant import true_levels as TL
    off = TL.offsets((days.tz_localize("America/New_York").as_unit("s").asi8 - 6 * 3600), "true")
    px = (f.open18 - off).fillna((b.groupby("day")["close"].last().reindex(days).ffill() - off))      # next session: the last close
    vxn, vix = _prior(_daily("VXN", ["close"])["close"], days), _daily("VIX", ["close"])["close"]
    f["vxn_move"], f["vix_move"] = px * vxn / 100 / math.sqrt(252), px * _prior(vix, days) / 100 / math.sqrt(252)
    f["vix"], f["vix_chg"] = np.log(_prior(vix, days)), _prior(np.log(vix).diff(), days)
    f["term"] = _prior(vix.reindex(_daily("CBOE_vol", ["vix3m"]).index) / _daily("CBOE_vol", ["vix3m"])["vix3m"], days)
    for t in TARGETS:
        y = f[t]
        a20 = y.shift(1).rolling(20, min_periods=20).mean()
        f[t + "_a20"], f[t + "_y"] = a20, np.log(y / a20)
        f[t + "_m1"], f[t + "_m5"] = np.log(y.shift(1) / a20), np.log(y.shift(1).rolling(5).mean() / a20)
        f[t + "_m20"] = np.log(a20 / a20.rolling(250, min_periods=60).median())
        f[t + "_vxn"] = np.log(f.vxn_move / a20)
    for p in ("a", "o"):
        f[p + "_rng"] = np.log(d[p + "_hl"] / d[p + "_hl"].shift(1).rolling(20, min_periods=15).mean())
        f[p + "_move"] = d[p + "_mv"] / d[p + "_hl"].shift(1).rolling(20, min_periods=15).mean()
    f["mon"], f["fri"] = (days.dayofweek == 0) * 1.0, (days.dayofweek == 4) * 1.0
    iso = days.strftime("%Y-%m-%d")
    for k, s in releases().items():
        f[k] = [float(x in s) for x in iso]
    f["half"] = [float(is_half(x.date(), IM.is_trading_day)) for x in days]
    f["holiday"] = [float(any(z.weekday() < 5 and not IM.is_trading_day(z) for z in _around(x.date()))) for x in days]
    return f


def _around(d):
    a, b = d - dt.timedelta(days=1), d + dt.timedelta(days=1)
    while a.weekday() > 4:
        a -= dt.timedelta(days=1)
    while b.weekday() > 4:
        b += dt.timedelta(days=1)
    return a, b


def _cols(t, model):
    return [f"{t}_{c}" if c in MEM + ["vxn"] else c for c in MODELS[model]]


def fit(X, y):
    mu, sd = X.mean(0), X.std(0)
    sd = np.where(sd > 1e-9, sd, 1.0)
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]
    b = np.linalg.solve(Z.T @ Z + L2 * np.diag([0.0] + [1.0] * X.shape[1]), Z.T @ y)
    r = y - Z @ b
    return mu, sd, b, np.quantile(r, [.1, .9])


def predict(P, X):
    mu, sd, b, _ = P
    return np.c_[np.ones(len(X)), (X - mu) / sd] @ b


def walk(f, t="full", model="M3"):
    """Out of sample: each month fitted on the sessions before it. Columns pred, lo, hi (points)."""
    X, y, a20 = f[_cols(t, model)].to_numpy(float), f[t + "_y"].to_numpy(float), f[t + "_a20"].to_numpy(float)
    okx = np.isfinite(X).all(1)
    ok = okx & np.isfinite(y)
    mo = f.index.to_period("M")
    out = np.full((len(f), 3), np.nan)
    for m in mo.unique():
        te = np.flatnonzero(mo == m)
        tr = np.flatnonzero(ok[:te[0]])
        te = te[okx[te]]
        if len(tr) < MIN_TRAIN or not len(te):
            continue
        P = fit(X[tr], y[tr])
        z = predict(P, X[te])
        out[te] = np.exp(np.c_[z, z + P[3][0], z + P[3][1]]) * a20[te, None]
    if model in SOFAR and t == "full":
        out = np.fmax(out, np.where(np.isfinite(out), f[SOFAR[model]].to_numpy(float)[:, None], np.nan))
    return pd.DataFrame(out, index=f.index, columns=["pred", "lo", "hi"])


def nightly():
    f = frame(True)
    d = f.index[-1]
    r = {"id": "range", "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "for": str(d.date()), "source": "NQ futures 5-minute bars, CBOE VIX / VXN daily, official release dates",
         "data_to": str(f.index[-2].date())}
    from tools.hubs import build_intermarket as IM
    x, miss = IM.next_session(f.index[-2].date()), 0
    while x < d.date():
        x, miss = IM.next_session(x), miss + 1
    r["sessions_missing"] = miss                                # > 0: the newest bars are not here yet, the number is older than it looks
    for t in TARGETS:
        w = walk(f, t, "M3")
        p, o = w.iloc[-1], w.iloc[:-1].dropna().index[-250:]
        e, e0 = (w.pred[o] - f[t][o]).abs(), (f[t + "_a20"][o] - f[t][o]).abs()
        r[t] = {"points": round(float(p.pred)), "low": round(float(p.lo)), "high": round(float(p.hi)), "usual": round(float(f[t + "_a20"].iloc[-1])),
                "last_250": {"n": len(o), "miss": round(float(e.mean())), "miss_usual": round(float(e0.mean())), "inside_band_pct": round(100 * float(((f[t][o] >= w.lo[o]) & (f[t][o] <= w.hi[o])).mean()))}}
    why = [n for k, n in (("cpi", "inflation report"), ("nfp", "jobs report"), ("ppi", "producer prices"), ("fomc", "Fed day"), ("half", "half day"), ("holiday", "next to a holiday")) if f[k].iloc[-1]]
    q = r["full"]["points"] / r["full"]["usual"]
    size = "a bigger day than usual" if q >= 1.1 else "a smaller day than usual" if q <= 0.9 else "about a usual day"
    r["known"] = why
    r["headline"] = (f"{d:%A} looks like {size}: about {r['full']['points']} NQ points high to low (usual {r['full']['usual']}). "
                     f"Between {r['full']['low']} and {r['full']['high']} on {r['full']['last_250']['inside_band_pct']} of 100 days. It does not say up or down.")
    return r


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--print", action="store_true")
    a.add_argument("--out", default=OUT)
    a = a.parse_args()
    r = nightly()
    print(json.dumps(r, indent=1))
    if not a.print:
        json.dump(r, open(a.out, "w", encoding="utf-8"), indent=1)
