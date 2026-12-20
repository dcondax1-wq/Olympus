"""Market-native rules of research/quant/markets/PREREG.md that no earlier tool has (paper research only).

The crude EIA rules (C03) and the gold COMEX-open breakout (C02 orb25_hv) are research/edge_1217/xmarket.py's own code (run by
tools/other_markets_battery.py); this file only adds the bonds rule:

  release_bar(sym, mode)   08:30 ET Tier-1 release (CPI / Employment Report, data/news/events.csv, impact high): the 08:30-08:35
                           5m bar's direction. mode "momentum": enter 08:35 that way; "fade": enter 08:35 against it. Stop 1 tick
                           beyond the bar's other / own extreme, no target, out 10:00 ET. Pre-registered for ZN (research only:
                           MFFU does not offer Treasuries). Returns harness signals (tools/quant/harness.simulate).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from tools.quant import harness as H

EVENTS = os.path.join(H.ROOT, "data", "news", "events.csv")
TIER1 = ("CPI", "Non-Farm Payrolls")


def release_days(path: str = EVENTS) -> set:
    e = pd.read_csv(path)
    m = (e["time_et"] == "08:30") & (e["impact"] == "high") & e["event"].str.contains("|".join(TIER1), regex=True)
    return set(e.loc[m, "date"])


def release_bar(sym: str, mode: str = "momentum", days: set | None = None) -> pd.DataFrame:
    if mode not in ("momentum", "fade"):
        raise ValueError(mode)
    b = H.load_bars(sym, "5m")
    tick = H.tick_of(sym)
    days = release_days() if days is None else days
    x = b[(b["mod"] == 510) & b.index.strftime("%Y-%m-%d").isin(sorted(days))]
    x = x[x["close"] != x["open"]]
    up = np.where(x["close"] > x["open"], 1, -1)
    side = up if mode == "momentum" else -up
    stop = np.where(side == 1, x["low"] - tick, x["high"] + tick)
    ext = x.index.normalize() + pd.Timedelta(hours=10)
    return pd.DataFrame({"time": (x["t"] + 300).values, "side": side, "stop": stop,
                         "exit_time": [int(t.timestamp()) for t in ext]})
