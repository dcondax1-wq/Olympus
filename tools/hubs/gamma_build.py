"""Gamma field data (day-1219-hubs): data/GEX_1d.csv -> tools/web_public/nq/hubs/gamma.json for the Data hub 'Gamma field'.

    python -X utf8 tools/hubs/gamma_build.py                  # last 250 days
    python -X utf8 tools/hubs/gamma_build.py --days 250 --out path/gamma.json

The site cannot read data/, so this copies the last ~250 days of dealer gamma (GEX, $ of S&P 500 gamma per 1% move, SqueezeMetrics
free file) and the dark-pool index (DIX) into one small JSON: {"id": "gamma", "asof", "rows": [[date, gex_bn, dix], ...], ...}.
Only those three columns (no index price), GEX in $ billions, 2 decimals; DIX as a fraction, 4 decimals. Market data only: never an
account file. Run by tools/hubs/nightly.py (step "datahubs") so it stays fresh; checked by tests/test_hub_gamma_build.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "data", "GEX_1d.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "gamma.json")


def read_rows(path: str) -> list:
    """-> [(date, gex, dix)] sorted by date, bad / empty rows dropped, one row per date (the last one wins)."""
    by = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                d = dt.date.fromisoformat((r.get("date") or "").strip()[:10]).isoformat()
                g, x = float(r["gex"]), float(r["dix"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isfinite(g) and math.isfinite(x) and 0 < x < 1:
                by[d] = (d, g, x)
    return [by[k] for k in sorted(by)]


def build(rows: list, days: int = 250) -> dict:
    rows = rows[-days:]
    if not rows:
        raise ValueError("no GEX rows")
    gs = sorted(r[1] for r in rows)
    last = rows[-1]
    pct = sum(1 for g in gs if g <= last[1]) / len(gs)
    neg = sum(1 for r in rows if r[1] < 0)
    return {
        "id": "gamma", "v": 1, "asof": last[0], "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "src": "data/GEX_1d.csv (SqueezeMetrics free GEX / DIX)", "unit": {"gex": "$bn per 1% move", "dix": "fraction"},
        "cols": ["date", "gex", "dix"],
        "rows": [[d, round(g / 1e9, 2), round(x, 4)] for d, g, x in rows],
        "last": {"date": last[0], "gex": round(last[1] / 1e9, 2), "dix": round(last[2], 4), "pct": round(pct, 3),
                 "sign": "positive" if last[1] >= 0 else "negative"},
        "neg_days": neg, "days": len(rows),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="GEX / DIX -> nq/hubs/gamma.json")
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--days", type=int, default=250)
    a = ap.parse_args(argv)
    try:
        d = build(read_rows(a.src), a.days)
    except (OSError, ValueError) as e:
        print(f"gamma: not built ({e})")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"gamma: {d['days']} days to {d['asof']}, GEX {d['last']['gex']} bn ({d['last']['sign']}), DIX {d['last']['dix']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
