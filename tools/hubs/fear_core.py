"""Shared by storm_build.py and bubble_build.py (wave 12-26, lane d-fear): FRED csv in, one small json out. Free official source, no key.
A failed fetch or a broken file never replaces the last good json. Never reads an account file."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")


def fred(sid: str) -> pd.Series:
    """One csv from the St. Louis Fed, fetched with the machine's own curl (Windows 10 and up and Linux have it): the site leaves Python's client hanging."""
    raw = ""
    for i in range(3):
        try:
            raw = subprocess.run(["curl", "-sS", "-f", "--max-time", "15", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + sid], capture_output=True, timeout=20, check=True).stdout.decode()
            break
        except (OSError, subprocess.SubprocessError):
            time.sleep(1 + 2 * i)
    if not raw.startswith("observation_date"):
        raise RuntimeError("FRED did not answer for " + sid)
    return parse(raw)


def parse(raw: str) -> pd.Series:
    rows = [r.split(",") for r in raw.strip().splitlines()[1:]]
    s = pd.Series({pd.Timestamp(a): float(b) for a, b in rows if b not in ("", ".")}).sort_index()
    if len(s) < 100:
        raise RuntimeError("FRED sent too few rows")
    return s


def nq_daily() -> pd.Series:
    """NQ futures daily closes of this repo (back-adjusted). Never Yahoo, never CFD."""
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"))
    return pd.Series(d.close.to_numpy(float), index=pd.to_datetime(d.time, unit="s").dt.normalize())


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save(name: str, o: dict) -> str:
    p = os.path.join(OUT, name + ".json")
    s = json.dumps(o, separators=(",", ":"), allow_nan=False)
    if len(s) > 200_000:
        raise RuntimeError(f"{name}.json is {len(s)} bytes, over 200 KB")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(s)
    os.replace(p + ".tmp", p)
    return f"{name}.json {len(s) // 1024} KB"


def shift_p(flag: np.ndarray, r: np.ndarray, n=2000, seed=26) -> float:
    """Chance that the same on / off pattern, slid to a random place, has an average at least as far from the plain average."""
    ok = np.isfinite(r); base = r[ok].mean(); obs = abs(r[ok & flag].mean() - base)
    g = np.random.default_rng(seed).integers(252, len(r) - 252, n); hit = 0
    for s in g:
        f = np.roll(flag, s) & ok
        hit += abs(r[f].mean() - base) >= obs if f.any() else 0
    return round((1 + hit) / (n + 1), 3)


def run(name: str, build, argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true", help="no network: keep the last good file")
    a = ap.parse_args(argv); p = os.path.join(OUT, name + ".json")
    if a.offline:
        print("offline: kept", p if os.path.exists(p) else "nothing (no file yet)"); return 0
    try:
        print(save(name, build()))
    except Exception as e:                                                     # the last good file stays
        print(f"{name}: {e}. Kept the last good file."); return 0 if os.path.exists(p) else 1
    return 0
