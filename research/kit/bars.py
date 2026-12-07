"""research/kit/bars.py -- futures bars for research (paper research only; promoted from the 12-07 quant harness).

Data = TradingView NQ1!/ES1! exports (back-adjusted, additive) in <data>/NQ_5m.csv etc. Never Yahoo, never CFD.
The data folder is configurable: env KIT_DATA, or set_data_dir(path); default <repo>/data.

    from research.kit import bars as B
    b = B.load_bars("NQ", "5m")     # ET index (bar start); columns t day rth session mod seg
"""
from __future__ import annotations

import functools
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ET = "America/New_York"
TICK = 0.25
PV = {"NQ": 2.0, "MNQ": 2.0, "ES": 5.0, "MES": 5.0}      # $ per point per MICRO (MNQ / MES)
COMM = 1.90                                              # $ round trip per micro
SLIP_TICKS = 1                                           # per side, every fill (entry and exit)
_DATA = [os.environ.get("KIT_DATA") or os.path.join(ROOT, "data")]


def data_dir() -> str:
    return _DATA[0]


def set_data_dir(path: str) -> None:
    """Point the kit at another data folder (read-only use). Clears the caches."""
    _DATA[0] = path
    load_bars.cache_clear()
    _ARR.clear()


def have_data(sym: str = "NQ", tf: str = "5m") -> bool:
    return os.path.exists(os.path.join(data_dir(), f"{base(sym)}_{tf}.csv"))


def base(sym: str) -> str:
    return {"MNQ": "NQ", "MES": "ES"}.get(sym, sym)


def rolls(sym: str) -> np.ndarray:
    """Roll switch times (epoch s) from <data>/<sym>_rolls.json; empty if the file is missing."""
    p = os.path.join(data_dir(), f"{base(sym)}_rolls.json")
    if not os.path.exists(p):
        return np.zeros(0, np.int64)
    with open(p, encoding="utf-8") as f:
        return np.array(sorted(int(r["switch_t"]) for r in json.load(f)["rolls"]), np.int64)


def frame_from_ohlc(t, o, h, l, c, v=None, roll_ts=()) -> pd.DataFrame:
    """Build a kit bar frame from raw arrays (epoch-s bar starts). Used by load_bars and by tests with synthetic bars."""
    t = np.asarray(t, np.int64)
    idx = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    out = pd.DataFrame({"open": np.asarray(o, float), "high": np.asarray(h, float), "low": np.asarray(l, float),
                        "close": np.asarray(c, float), "volume": np.zeros(len(t)) if v is None else np.asarray(v, float)},
                       index=idx)
    out["t"] = t
    mod = idx.hour * 60 + idx.minute
    out["mod"] = mod
    out["day"] = (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize()   # 18:00 ET -> next trading day
    out["rth"] = (mod >= 570) & (mod < 960)
    out["session"] = np.where(out["rth"], "RTH", "ETH")
    out["seg"] = np.searchsorted(np.asarray(sorted(roll_ts), np.int64), t, side="right")
    out.index.name = "et"
    return out


@functools.lru_cache(maxsize=8)
def load_bars(sym: str = "NQ", tf: str = "5m") -> pd.DataFrame:
    """Bars of <data>/<sym>_<tf>.csv (sym NQ/ES; tf 1m/5m/15m/1h/1d). Index = bar START in America/New_York.
    Columns: open high low close volume t (epoch s), day (CME trading date, 18:00 ET starts the next day),
    rth (09:30 <= start < 16:00 ET), session, mod (minute of day ET), seg (roll segment id).
    Daily files: index = the date, rth True. Cached: .copy() before adding columns."""
    sym = base(sym)
    df = pd.read_csv(os.path.join(data_dir(), f"{sym}_{tf}.csv"))
    t = df["time"].astype(np.int64).to_numpy()
    if tf == "1d":
        idx = pd.DatetimeIndex(pd.to_datetime(t, unit="s").date).tz_localize(ET)
        out = df[["open", "high", "low", "close", "volume"]].set_index(idx)
        out["t"], out["day"] = t, idx.tz_localize(None)
        out["rth"], out["session"], out["mod"] = True, "RTH", 0
        out["seg"] = np.searchsorted(rolls(sym), t, side="right")
        out.index.name = "et"
    else:
        out = frame_from_ohlc(t, df["open"], df["high"], df["low"], df["close"], df["volume"], rolls(sym))
    return out[~out.index.duplicated()].sort_index()


def day_table(sym: str = "NQ") -> pd.DataFrame:
    """One row per trading day from the 5m bars: RTH o/h/l/c, ETH eh/el, prior-day RTH ph/pl/pc."""
    b = load_bars(sym, "5m")
    r = b[b.rth]
    g = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    e = b[~b.rth].groupby("day").agg(eh=("high", "max"), el=("low", "min"))
    g = g.join(e)
    g[["ph", "pl", "pc"]] = g[["h", "l", "c"]].shift(1)
    return g


def context_1d(name: str) -> pd.DataFrame:
    """VIX / VXN / GEX / CBOE_vol daily file as a date-indexed frame. Published after the close: shift(1) for day D."""
    df = pd.read_csv(os.path.join(data_dir(), f"{name}_1d.csv"))
    c = "date" if "date" in df.columns else df.columns[0]
    df[c] = pd.to_datetime(df[c])
    return df.set_index(c)


# ------------------------------------------------------------------ numpy arrays for the simulator
_ARR: dict = {}


def arrays_of(b: pd.DataFrame):
    """(T, O, H, L, C, SEG, MOD, DAY) numpy arrays of a kit bar frame."""
    day = b["day"].values.astype("datetime64[D]").astype(np.int64)
    return (b["t"].to_numpy(np.int64), b["open"].to_numpy(float), b["high"].to_numpy(float), b["low"].to_numpy(float),
            b["close"].to_numpy(float), b["seg"].to_numpy(np.int64), b["mod"].to_numpy(np.int64), day)


def arrays(sym: str):
    s = base(sym)
    if s not in _ARR:
        _ARR[s] = arrays_of(load_bars(s, "5m"))
    return _ARR[s]
