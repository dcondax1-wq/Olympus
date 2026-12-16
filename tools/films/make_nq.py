"""Build nq.json for the intro films from the repo's own NQ1! futures 5-minute bars (data/NQ_5m.csv).

terrain = the last 48 full regular sessions (78 five-minute closes each, 9:30-16:00 ET); ring = the last 600 closes.
Usage: python tools/films/make_nq.py [--until YYYY-MM-DD]   (writes tools/films/nq.json, which is not committed)
"""
import csv, json, sys
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
ET = ZoneInfo("America/New_York")


def build(until=None):
    rows = list(csv.DictReader(open(ROOT / "data" / "NQ_5m.csv")))
    days = OrderedDict()
    closes = []
    for r in rows:
        t = datetime.fromtimestamp(int(r["time"]), ET)
        d = t.strftime("%Y-%m-%d")
        if until and d > until:
            continue
        closes.append(float(r["close"]))
        if (t.hour, t.minute) >= (9, 30) and t.hour < 16:
            days.setdefault(d, []).append(float(r["close"]))
    full = [(d, v) for d, v in days.items() if len(v) == 78]
    last = full[-48:]
    return {"from": "data/NQ_5m.csv (NQ1! futures 5-min closes)", "terrain_days": [d for d, _ in last],
            "terrain": [v for _, v in last], "ring": closes[-600:]}


if __name__ == "__main__":
    until = sys.argv[sys.argv.index("--until") + 1] if "--until" in sys.argv else None
    out = Path(__file__).with_name("nq.json")
    json.dump(build(until), open(out, "w"))
    print("wrote", out)
