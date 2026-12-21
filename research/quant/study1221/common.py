"""Shared daily frame for study1221: targets (day D) and signals (known at the close of D-1). Paper research only."""
from __future__ import annotations

import functools
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import true_levels as TL  # noqa: E402

DATA = os.path.join(ROOT, "data")
PERIODS = H.PERIODS
SIGNALS = ["gex_z", "gex_neg", "gex_chg", "dix", "vix", "vix_chg", "vxn_vix", "vix9d_vix", "vix_vix3m", "vvix", "skew",
           "vix1d_vix", "cot_lev_chg", "cot_am_chg", "es_rel", "y10_chg", "curve", "nq_ret1", "range_ratio", "on_share"]


def period_of(day) -> str | None:
    d = pd.Timestamp(day).strftime("%Y-%m-%d")
    for name, a, z in PERIODS:
        if a <= d <= z:
            return name
    return None


def _ctx(name):
    df = pd.read_csv(os.path.join(DATA, f"{name}_1d.csv"))
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _true_close(sym):
    b = H.load_bars(sym, "1d")
    off = TL.offsets(b["t"].to_numpy(np.int64), "true") if sym == "NQ" else 0.0
    out = pd.DataFrame({"o": b["open"].values, "h": b["high"].values, "l": b["low"].values, "c": b["close"].values},
                       index=pd.DatetimeIndex(b["day"].values))
    out["tc"] = out["c"] - off
    return out


@functools.lru_cache(maxsize=1)
def daily() -> pd.DataFrame:
    nq = _true_close("NQ")
    d = pd.DataFrame(index=nq.index)
    rng_pct = (nq["h"] - nq["l"]) / nq["tc"]
    ret = nq["c"].diff() / nq["tc"].shift(1)           # point change (exact) over the true prior close
    d["ret"] = ret
    d["rng_pct"] = rng_pct
    d["rng_pts"] = nq["h"] - nq["l"]
    d["xrng"] = np.log(rng_pct / rng_pct.shift(1).rolling(20).mean())
    # ---- signals as of D-1 close: build at D (value known at close of D) then shift(1)
    s = pd.DataFrame(index=d.index)
    g = _ctx("GEX").reindex(d.index, method="ffill", limit=3)
    s["gex_z"] = (g["gex"] - g["gex"].rolling(252, min_periods=120).mean()) / g["gex"].rolling(252, min_periods=120).std()
    s["gex_neg"] = (g["gex"] < 0).astype(float)
    s["gex_chg"] = s["gex_z"].diff()
    s["dix"] = g["dix"]
    v = _ctx("VIX").reindex(d.index, method="ffill", limit=3)["close"]
    vx = _ctx("VXN").reindex(d.index, method="ffill", limit=3)["close"]
    cb = _ctx("CBOE_vol").reindex(d.index, method="ffill", limit=3)
    s["vix"] = v
    s["vix_chg"] = v.pct_change()
    s["vxn_vix"] = vx - v
    s["vix9d_vix"] = cb["vix9d"] / v
    s["vix_vix3m"] = v / cb["vix3m"]
    s["vvix"] = cb["vvix"]
    s["skew"] = cb["skew"]
    s["vix1d_vix"] = cb["vix1d"] / v
    # COT: as-of Tuesday, released Friday -> usable from the next Monday close (+6 days), weekly change of net / OI
    c = pd.DataFrame(json.load(open(os.path.join(DATA, "cot", "nq_tff.json")))["rows"])
    c["date"] = pd.to_datetime(c["date"]) + pd.Timedelta(days=6)
    c = c.set_index("date").sort_index()
    lev = ((c["lev_l"] - c["lev_s"]) / c["oi"]).diff()
    am = ((c["am_l"] - c["am_s"]) / c["oi"]).diff()
    s["cot_lev_chg"] = lev.reindex(d.index, method="ffill", limit=10)
    s["cot_am_chg"] = am.reindex(d.index, method="ffill", limit=10)
    es = _true_close("ES")
    es_ret = es["c"].diff() / es["c"].shift(1)
    s["es_rel"] = ret - es_ret.reindex(d.index)
    rates = json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "rates.json")))
    rc = pd.DataFrame(rates["curve"], columns=["date"] + rates["mats"])
    rc["date"] = pd.to_datetime(rc["date"])
    rc = rc.set_index("date").sort_index()
    s["y10_chg"] = rc["10 Yr"].diff().reindex(d.index, limit=3, method="ffill")
    s["curve"] = (rc["10 Yr"] - rc["2 Yr"]).reindex(d.index, limit=3, method="ffill")
    s["nq_ret1"] = ret
    s["range_ratio"] = rng_pct / rng_pct.rolling(20).mean()
    # overnight share from 5m bars: 18:00->09:30 range / full-day range
    b = H.load_bars("NQ", "5m")
    on = b[(b["mod"] >= 18 * 60) | (b["mod"] < 570)]
    onr = (on.groupby("day")["high"].max() - on.groupby("day")["low"].min())
    full = b.groupby("day")["high"].max() - b.groupby("day")["low"].min()
    s["on_share"] = (onr / full).reindex(d.index)
    s = s.shift(1)                                       # known at the close of D-1
    d = d.join(s)
    d["period"] = [period_of(x) for x in d.index]
    return d[(d.index >= "2021-10-19") & (d.index <= H.END)]
