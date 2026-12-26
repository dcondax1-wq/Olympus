"""Shared by the cryptopulse and dollar hubs (wave 12-26, lane d-crypto): NQ marks at one New York clock time, honest little tests, safe writes.

A daily comparison only means something when both closes are read at the same minute. nq_marks() reads NQ futures at any ET clock time from
data/NQ_5m.csv (bars carry their START time, so the 4:00 PM mark is the close of the 3:55 bar). The file is back-adjusted for contract rolls:
a move in points is right as it stands, and it is divided by the price really printed that day (chart minus the later roll gaps).
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
UA = {"User-Agent": "curl/8.5.0"}


def bars() -> pd.DataFrame:
    b = pd.read_csv(os.path.join(DATA, "NQ_5m.csv"), usecols=["time", "open", "close"]).drop_duplicates("time").sort_values("time", ignore_index=True)
    et = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    b["day"], b["m"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 60 + et.dt.minute
    off = np.zeros(len(b))
    for r in json.load(open(os.path.join(DATA, "NQ_rolls.json"), encoding="utf-8"))["rolls"]:
        off[b["time"].values < r["switch_t"]] += r["gap"]
    b["off"] = off
    return b


def nq_marks(b: pd.DataFrame, minute: int) -> pd.DataFrame:
    """index = date, c = chart price at that ET minute, p = the price printed then. A day without that exact bar (holiday, half day) is left out."""
    x = b[b["m"] == minute - 5].drop_duplicates("day").set_index("day")
    return pd.DataFrame({"c": x["close"], "p": x["close"] - x["off"]})


def nq_ret(c: pd.Series, p: pd.Series) -> pd.Series:
    """fractional move from the mark before, on the printed price"""
    return c.diff() / p.shift(1)


def corr(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else float("nan")


def corr_ci(r: float, n: int) -> list:
    """95% range of a correlation (Fisher)"""
    z, s = np.arctanh(r), 1.96 / max(1, n - 3) ** 0.5
    return [round(float(np.tanh(z - s)), 2), round(float(np.tanh(z + s)), 2)]


def same_way(a, b) -> dict:
    """how often two moves had the same sign, and how often they would by luck given how often each one rises"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    k = (a != 0) & (b != 0)
    a, b = a[k] > 0, b[k] > 0
    n, hit, base = len(a), float((a == b).mean()), float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    return {"n": n, "hit": round(hit, 4), "base": round(base, 4), "pm": round(1.96 * (0.25 / n) ** 0.5, 4)}


def after(sel, r) -> dict:
    """the share of up moves and the average move of r on the chosen days, next to every day"""
    r = np.asarray(r, float)
    sel = np.asarray(sel, bool) & np.isfinite(r)
    al = r[np.isfinite(r)]
    x = r[sel]
    n = len(x)
    if not n:
        return {"n": 0}
    return {"n": n, "up": round(float((x > 0).mean()), 4), "avg": round(float(x.mean()) * 100, 3), "base": round(float((al > 0).mean()), 4),
            "bavg": round(float(al.mean()) * 100, 3), "bn": len(al), "pm": round(1.96 * (0.25 / n) ** 0.5, 4),
            "se": round(1.96 * float(x.std(ddof=1)) / n ** 0.5 * 100, 3) if n > 1 else None}


def get(url: str, tries: int = 3) -> bytes:
    """a free, keyless public file. 403 = stop, 429 = back off."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 403 or i == tries - 1:
                raise
            time.sleep(8 * (i + 1) if e.code == 429 else 2)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))
    raise RuntimeError(url)


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def write(path: str, doc: dict) -> None:
    s = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if len(s.encode()) > 200_000:
        raise SystemExit(f"{path} is over 200 KB")
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(s)
    os.replace(path + ".tmp", path)
    print(f"{os.path.basename(path)}: {len(s) // 1024} KB, as of {doc['asof']}. {doc['one']}")
