"""The Data home screen's field of threads (renaissance/data.html): one thread per real NQ session, newest last.

    python -X utf8 tools/threads_build.py            # writes tools/web_public/nq/threads.json
    python -X utf8 tools/threads_build.py --check    # in step with data/NQ_5m.csv? (exit 1 = stale)

A thread is how much NQ traded through the day, 2:30 AM to 5:00 PM ET in 5-minute steps (the same shape the Data film draws,
tools/films/intros/data.py): height 0..250, base64 bytes. A day that stopped early (holiday close, or the bars on file end there) has a
shorter thread, never a made-up tail. Beside it: the full session's open, high, low, close (6 PM the evening before to 5 PM), contracts,
the busiest five minutes and the last bar's time. NQ futures bars only (data/NQ_5m.csv); no account data, imports nothing from the bot.
"""
import base64
import csv
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "NQ_5m.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "threads.json")
ET = ZoneInfo("America/New_York")
KEEP, START, BINS, MIN_BINS = 120, 150, 174, 60        # sessions, 2:30 AM in minutes, 5-minute steps to 5 PM, the shortest day drawn


def read_days(path=SRC, tail=52000):
    """{session date: [(minute of day or minus evening minutes, o, h, l, c, v)]} for the newest bars"""
    with open(path, encoding="utf-8") as fh:
        rows = fh.read().splitlines()[1:][-tail:]
    days = {}
    for r in csv.reader(rows):
        t = dt.datetime.fromtimestamp(int(r[0]), ET)
        d, m = t.date(), t.hour * 60 + t.minute
        if m >= 1080:                                  # 6 PM on belongs to the next session
            d, m = d + dt.timedelta(days=1), m - 1440
        if d.weekday() < 5:
            days.setdefault(d, []).append((m, *map(float, r[1:6])))
    return dict(list(sorted(days.items()))[1:])        # the first one may be cut in half


def build(days):
    out, vol, last = [], [], max(days)
    for d, bars in days.items():
        if d == last and bars[-1][0] < 1015:           # the newest bar on file may be half made: price yes, its volume no
            bars = bars[:-1] + [(*bars[-1][:5], None)]
        v = np.full(BINS, np.nan)
        for m, *_x, q in bars:
            if q is not None and 0 <= m - START < BINS * 5:
                v[(m - START) // 5] = q
        ok = np.nonzero(np.isfinite(v))[0]
        if len(ok) < MIN_BINS:
            continue
        n = int(ok[-1]) + 1
        top = int(np.nanargmax(v)) * 5 + START
        shape = np.interp(np.arange(n), ok, v[ok]) ** .62
        k = np.exp(-np.linspace(-2, 2, 9) ** 2)
        vol.append(np.convolve(np.pad(shape, 4, "edge"), k / k.sum(), "valid"))
        out.append({"d": d.isoformat(), "o": bars[0][1], "h": max(b[2] for b in bars), "l": min(b[3] for b in bars), "c": bars[-1][4],
                    "v": int(sum(b[5] or 0 for b in bars)), "top": top, "end": bars[-1][0] + (5 if bars[-1][5] is not None else 0), "n": n})
    out, vol = out[-KEEP:], vol[-KEEP:]
    flat = np.concatenate(vol)
    lo = np.percentile(flat, 2)
    hi = np.percentile(flat - lo, 99.7)
    for s, v in zip(out, vol):
        s["t"] = base64.b64encode(np.round(np.clip((v - lo) / hi, 0, 1.25) * 200).astype(np.uint8).tobytes()).decode()
    return {"v": 1, "kind": "nq-threads", "src": "data/NQ_5m.csv (NQ futures, 5-minute bars)", "start": START, "step": 5, "bins": BINS,
            "unit": 200, "asof": out[-1]["d"], "days": out}


def main():
    new = json.dumps(build(read_days()), separators=(",", ":")) + "\n"
    try:
        with open(OUT, encoding="utf-8") as fh:
            old = fh.read()
    except OSError:
        old = ""
    if "--check" in sys.argv:
        print("threads.json", "ok" if old == new else "stale: run python -X utf8 tools/threads_build.py")
        return 0 if old == new else 1
    if old != new:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
    d = json.loads(new)
    print(f"threads.json: {len(d['days'])} sessions, {d['days'][0]['d']} to {d['asof']} ({len(new) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
