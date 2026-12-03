"""Worlds landscape fallback: the last full NQ futures session from data/NQ_5m.csv -> tools/web_public/nq/worlds_bars.json.

    python tools/worlds_bars.py

The page background's ridges (nq/x-worlds-land.js) use the PC's live bars post when it has one; with none (no PC post in ntfy's
12 h window: a weekend, a quiet day) they use this file, labelled with its own session date. Futures data only (NQ1! / NinjaTrader
bars in data/), never Yahoo / CFD. The session = 18:00 ET -> 17:00 ET, the one holding the newest bar.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    ET = timezone(timedelta(hours=-5))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "NQ_5m.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "worlds_bars.json")


def tail_rows(path: str, n: int = 900) -> list[list[float]]:
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - n * 80))
        lines = f.read().decode("utf-8", "replace").splitlines()[1:]
    rows = []
    for r in csv.reader(lines):
        try:
            rows.append([float(x) for x in r[:6]])
        except (ValueError, IndexError):
            continue
    return rows


def session_open(t: float) -> float:
    d = datetime.fromtimestamp(t, ET)
    o = d.replace(hour=18, minute=0, second=0, microsecond=0)
    if d.hour < 18:
        o -= timedelta(days=1)
    return o.timestamp()


def build() -> dict:
    rows = tail_rows(SRC)
    if not rows:
        raise SystemExit("no bars in " + SRC)
    last = rows[-1][0]
    op = session_open(last)
    sess = [r for r in rows if r[0] >= op]
    prev = [r for r in rows if op - 23 * 3600 - 1 <= r[0] < op - 3600 + 1]   # the session before (18:00 -> 17:00 ET the day before)
    lv = {"pdh": max(r[2] for r in prev), "pdl": min(r[3] for r in prev)} if len(prev) > 10 else {}
    return {
        "v": 1, "kind": "worlds-bars", "src": "NQ futures 5-minute bars (data/NQ_5m.csv)", "tf": 300,
        "session": datetime.fromtimestamp(last, ET).strftime("%Y-%m-%d"), "t": int(last),
        "bars": [[int(r[0]), r[1], r[2], r[3], r[4]] for r in sess], "vol": [int(r[5]) for r in sess], "lv": lv,
    }


def main() -> int:
    d = build()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))
    print(f"worlds_bars: {len(d['bars'])} bars, session {d['session']} -> {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
