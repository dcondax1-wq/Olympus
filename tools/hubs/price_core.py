"""Shared by the skyline and magnets hubs (wave 12-26, lane d-profile): NQ 5-minute futures bars -> sessions, true printed prices.

data/NQ_5m.csv is the NQ1! chart: contract rolls joined, so an old bar sits above what was printed that day. data/NQ_rolls.json holds each
roll's gap; printed = chart - the gaps of every roll after that bar. After 2026-10-16 the volume is the micro contract's (data/SEAMS.md: 5.5
times the big contract's per bar), so it is divided by 5.5 here and called an estimate on the page.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
SEAM = pd.Timestamp("2026-10-16 17:00", tz="America/New_York")
MICRO = 5.5


def load(path: str | None = None) -> pd.DataFrame:
    """5-minute bars with et, sess (the date a 6 PM ET session belongs to), x (minutes of the ET clock), off (chart minus printed), vol (big contracts)."""
    b = pd.read_csv(path or os.path.join(DATA, "NQ_5m.csv")).drop_duplicates("time").sort_values("time", ignore_index=True)
    et = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    b["et"], b["x"] = et, et.dt.hour * 60 + et.dt.minute
    wall = et.dt.tz_localize(None)
    b["sess"] = (wall + pd.Timedelta(hours=6)).dt.normalize()
    off = np.zeros(len(b))
    for r in json.load(open(os.path.join(DATA, "NQ_rolls.json"), encoding="utf-8"))["rolls"]:
        off[b["time"].values < r["switch_t"]] += r["gap"]
    b["off"] = off
    b["vol"] = np.where(et > SEAM, b["volume"] / MICRO, b["volume"])
    return b


def sessions(b: pd.DataFrame) -> pd.DataFrame:
    """one row a session: o h l c and the New York part (9:30 to 4 PM ET): ro rh rl rc. Sessions under 60 bars (holidays) are left out."""
    g = b.groupby("sess")
    d = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(), "n": g.size(), "off": g["off"].last()})
    r = b[(b["x"] >= 570) & (b["x"] < 960)].groupby("sess")
    d = d.join(pd.DataFrame({"ro": r["open"].first(), "rh": r["high"].max(), "rl": r["low"].min(), "rc": r["close"].last(), "rn": r.size()}))
    d = d[(d["n"] >= 60) & (d["rn"] >= 30)].copy()
    d["adr"] = (d["h"] - d["l"]).rolling(20, min_periods=10).mean().shift(1)
    return d


def write(name: str, doc: dict, check: bool = False) -> str:
    p = os.path.join(OUT, name + ".json")
    s = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
    if len(s.encode()) > 200_000:
        raise SystemExit(f"{name}.json is over 200 KB")
    if not check:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(s)
        os.replace(tmp, p)
    return s
