"""ORDER FLOW DAYS (h8-ofpage 2026-12-02) -> tools/web_public/nq/of_days.json: one small row per recorded order-flow day for the
phone page nq/orderflow-live.html (daily delta bars + the multi-day CVD line). Market data only: no account, no trade, no name.

Source: the cloud's order-flow days (data/pc_days/<day>/of + logs/datapipe/days/<day>/of; restore them first with
`python tools/of_backfill.py --restore-only`), read with engine.ofsum.read, the same days and the same 50,000-row floor as the
footprint strip (tools/build_of_room.strip_for). RTH only (09:30-16:00 ET 5-minute bars).

Row = [day, delta (buy - sell lots), volume (lots), RTH open, RTH close, cvd (running sum of the daily deltas through that day)].
Newest MAX_DAYS days, < 12 KB. Runs by itself or from tools/build_of_room.py (the nightly nqsite step), so it reaches the site
with the room.
    python -X utf8 tools/build_of_days.py [--out PATH] [--root DIR]
Test: python -X utf8 -m tests.test_orderflow_live (part b).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "of_days.json")
MAX_DAYS = 260
MIN_ROWS = 50_000          # tools/build_of_room.strip_for: a thinner day is a partial recording
COLS = ["day", "d", "v", "o", "c", "cvd"]
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def day_dirs(root: str) -> dict:
    """{day: folder} of every pulled order-flow day (data/pc_days wins over logs/datapipe/days)."""
    out = {}
    for base in (os.path.join(root, "data", "pc_days"), os.path.join(root, "logs", "datapipe", "days")):
        if os.path.isdir(base):
            for d in sorted(os.listdir(base)):
                if _DAY.match(d) and os.path.exists(os.path.join(base, d, "of", "NQ_meta.json")):
                    out.setdefault(d, os.path.join(base, d))
    return out


def day_row(R: dict, day: str) -> list | None:
    """One summary (engine.ofsum.read) -> [day, delta, volume, open, close] of its RTH bars, or None (no RTH bar)."""
    import pandas as pd
    b = R["bars"]
    if b is None or not len(b):
        return None
    et = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    mod = et.dt.hour * 60 + et.dt.minute
    rth = b[(mod >= 570) & (mod < 960)]
    if not len(rth):
        return None
    return [day, int((rth.buy - rth.sell).sum()), int(rth.vol.sum()), float(rth.o.iloc[0]), float(rth.c.iloc[-1])]


def build(root: str = ROOT, now: float | None = None) -> dict:
    from engine import ofsum
    rows = []
    for d, path in sorted(day_dirs(root).items()):
        R = ofsum.read(path)
        if not R or int((R.get("meta") or {}).get("rows", 0)) < MIN_ROWS:
            continue
        r = day_row(R, d)
        if r:
            rows.append(r)
    rows = rows[-MAX_DAYS:]
    cvd = 0
    for r in rows:
        cvd += r[1]
        r.append(cvd)
    return {"v": 1, "made": int(now if now is not None else time.time()), "cols": COLS, "days": rows, "paper": True,
            "what": "NQ order flow by recorded day (RTH 09:30-16:00 ET): delta = aggressive buy minus sell lots, cvd = running total of "
                    "the daily deltas from the first day shown. Market data only."}


def write(obj: dict, path: str = OUT) -> int:
    raw = json.dumps(obj, separators=(",", ":"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(raw)
    os.replace(path + ".tmp", path)
    return len(raw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    o = build(a.root)
    if not o["days"]:
        print("of_days.json: no order-flow day here (run python tools/of_backfill.py --restore-only first); file left as it was")
        sys.exit(0)
    n = write(o, a.out)
    print(f"of_days.json: {len(o['days'])} days {o['days'][0][0]} .. {o['days'][-1][0]}, {n} bytes")
