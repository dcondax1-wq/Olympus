"""Turn a file of 1-minute or 5-minute futures bars into session rows with the same columns as sessions.json.

    python -m deepfield.market import bars.csv [--tz America/New_York] [--stamp open|close] [--out rows.json]
Nothing is uploaded and no bar is stored: only the rows are written, and only when --out is given.
"""
from __future__ import annotations

import io
import json
import re

import numpy as np
import pandas as pd

from . import sessions as S

NAMES = dict(time=("time", "datetime", "timestamp", "date time", "date_time", "ts", "bar time"), date=("date", "day"), clock=("time", "clock"), open=("open", "o"), high=("high", "h"), low=("low", "l"),
             close=("close", "c", "last", "settle"), volume=("volume", "vol", "v", "volume ma"))


class BadFile(ValueError):
    pass


def read(src, tz="America/New_York", stamp="open"):
    """-> (5-minute bars in the house format, notes). src = path or text."""
    text = src
    if "\n" not in str(src):
        with open(src, encoding="utf-8-sig", errors="replace") as f:
            text = f.read()
    if len(text) > 400_000_000:
        raise BadFile("the file is over 400 MB; split it")
    head = text.lstrip().split("\n", 1)[0]
    sep = max(",;\t", key=head.count)
    if not re.search(r"[A-Za-z]{3,}", head):                     # NinjaTrader export: yyyyMMdd HHmmss;o;h;l;c;v without a header
        n = head.count(sep) + 1
        if n not in (6, 7):
            raise BadFile("no header row and not the 6 or 7 columns of a NinjaTrader / date, time, open, high, low, close, volume file")
        cols = ["datetime"] if n == 6 else ["date", "time"]
        df = pd.read_csv(io.StringIO(text), sep=sep, header=None, names=cols + ["open", "high", "low", "close", "volume"], dtype=str)
    else:
        df = pd.read_csv(io.StringIO(text), sep=sep, dtype=str)
    low = {c.strip().strip("<>").lower(): c for c in df.columns}
    pick = lambda k: next((low[n] for n in NAMES[k] if n in low), None)
    need = {k: pick(k) for k in ("open", "high", "low", "close")}
    if None in need.values():
        raise BadFile("missing column: " + ", ".join(k for k, v in need.items() if v is None))
    d, t = pick("date"), pick("time")
    if d and t and d != t:
        when = df[d].str.strip() + " " + df[t].str.strip()
    elif t or d:
        when = df[t or d].str.strip()
    else:
        raise BadFile("missing column: time")
    notes = []
    num = pd.to_numeric(when, errors="coerce")
    if num.notna().mean() > .95 and num.median() > 1e8 and not when.iloc[0].startswith(("19", "20")):
        ts = (num / (1000 if num.median() > 1e11 else 1)).round()
    else:
        w = when.str.replace(r"^(\d{4})(\d{2})(\d{2})[ T](\d{2})(\d{2})(\d{2})$", r"\1-\2-\3 \4:\5:\6", regex=True)
        p = pd.to_datetime(w, errors="coerce", utc=bool(w.str.contains(r"(?:Z|[+-]\d{2}:?\d{2})$").mean() > .5), format="mixed")
        if p.dt.tz is None:
            p = p.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")
            notes.append(f"times without a zone were read as {tz}")
        ts = (p - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()
    v = pick("volume")
    b = pd.DataFrame({"time": ts, **{k: pd.to_numeric(df[c].str.replace(",", ""), errors="coerce") for k, c in need.items()}, "volume": pd.to_numeric(df[v], errors="coerce").fillna(0) if v else 0.0})
    bad = b.isna().any(axis=1) | (b["high"] < b[["open", "close"]].max(axis=1)) | (b["low"] > b[["open", "close"]].min(axis=1)) | (b["low"] <= 0)
    if bad.mean() > .02:
        raise BadFile(f"{bad.mean() * 100:.0f}% of the rows cannot be read as bars")
    if bad.any():
        notes.append(f"{int(bad.sum())} unreadable rows left out")
    b = b[~bad].astype({"time": "int64"})
    dup = int(b["time"].duplicated().sum())
    if dup:
        notes.append(f"{dup} repeated bars left out")
    b = b.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    if len(b) < 50:
        raise BadFile("fewer than 50 bars")
    step = int(np.median(np.diff(b["time"])))
    if step not in (60, 300):
        raise BadFile(f"the bars are {step} seconds long; 1-minute or 5-minute bars are needed")
    if stamp == "close":
        b["time"] -= step
        notes.append("times mark the end of each bar, moved to the start")
    if step == 60:
        g = b.groupby(b["time"] // 300 * 300)
        b = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()}).rename_axis("time").reset_index()
        notes.append("1-minute bars joined into 5-minute bars")
    return b, notes


def rows(src, **kw):
    b, notes = read(src, **kw)
    r = S.build(b, daily=S.load_daily())
    notes.append("prices are used as they are in the file: if it is not back-adjusted, facts that span a contract roll are off by the roll gap")
    return r, notes


def main(argv):
    import argparse
    a = argparse.ArgumentParser(prog="python -m " + __package__ + " import")
    a.add_argument("file")
    a.add_argument("--tz", default="America/New_York")
    a.add_argument("--stamp", choices=("open", "close"), default="open")
    a.add_argument("--out")
    a = a.parse_args(argv)
    try:
        r, notes = rows(a.file, tz=a.tz, stamp=a.stamp)
    except (BadFile, OSError) as e:
        print("Not imported:", e)
        return 1
    print(f"{len(r)} sessions, {r[0]['date']} to {r[-1]['date']}, {sum(x['ret_pts'] is not None for x in r)} complete")
    for n in notes:
        print(" -", n)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"cols": S.COLS, "rows": [[x.get(c) for c in S.COLS] for x in r]}, f, separators=(",", ":"))
        print("written:", a.out)
    return 0
