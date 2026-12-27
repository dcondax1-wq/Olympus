"""Read the store. The only door to the data, so every lane counts the same coins the same way. No network here."""
from __future__ import annotations

import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEAD_LIQ = 100.0                   # USD in the whole pool: below this nobody gets real money out
SLACK = 0.5                        # a look counts for "after H" when it was taken between H and H * (1 + SLACK)


def root():
    return os.environ.get("MEMELAB_STORE") or os.path.join(HERE, "store")


def _lines(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    yield json.loads(line)
                except ValueError:         # a half-written last line
                    continue


def _json(name, empty):
    p = os.path.join(root(), name)
    if not os.path.exists(p):
        return empty
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def pools(how=None):
    """Every pool ever seen, once, at first sight, dead ones included."""
    seen = {}
    for r in _lines(os.path.join(root(), "pools.jsonl")):
        seen.setdefault(r["id"], r)
    return [r for r in seen.values() if how is None or r["how"] == how]


def snaps(pool_id=None):
    out = [r for p in sorted(glob.glob(os.path.join(root(), "snaps", "*.jsonl"))) for r in _lines(p) if pool_id is None or r["id"] == pool_id]
    return sorted(out, key=lambda r: r["t"])


def snaps_by_pool():
    """{pool id: [looks, oldest first]} in one pass; pass the list to outcome() when you do many."""
    d = {}
    for r in snaps():
        d.setdefault(r["id"], []).append(r)
    return d


def is_dead(s):
    """Gone from the source, or not enough in the pool to pay anybody."""
    return not s["found"] or s["price"] == 0 or (s["liq"] is not None and s["liq"] < DEAD_LIQ)


def outcome(pool_id, after, looks=None):
    """What happened `after` seconds past our first good look. state: up, down (0 to -90%), down90, dead, unknown.
    unknown = nobody looked in the window: never drop it, count it and show it. Mark only: no costs in `x`."""
    looks = snaps(pool_id) if looks is None else looks
    first = next((s for s in looks if s["found"] and s["price"] and not is_dead(s)), None)
    if first is None:
        return {"id": pool_id, "state": "unknown", "why": "no good first look", "first": None, "last": None, "x": None}
    t0 = first["t"]
    last = next((s for s in looks if t0 + after <= s["t"] <= t0 + after * (1 + SLACK)), None)
    out = {"id": pool_id, "first": first, "last": last, "x": None}
    if last is None:
        return dict(out, state="unknown", why="not looked at in time")
    if is_dead(last):
        return dict(out, state="dead", why="gone or empty", x=0.0)
    if last["price"] is None:
        return dict(out, state="unknown", why="no price in the look")
    x = last["price"] / first["price"]
    return dict(out, state="up" if x > 1 else "down90" if x <= 0.1 else "down", why="", x=x)


def bars(symbol, tf="1d"):
    """[(t, o, h, l, c, v)] oldest first; [] when we do not have it."""
    p = os.path.join(root(), "listed", "%s_%s.csv" % (symbol.upper(), tf))
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        rows = [(int(r["t"]),) + tuple(float(r[k]) for k in "ohlcv") for r in csv.DictReader(f)]
    return sorted(rows)


def listed():
    return _json(os.path.join("listed", "index.json"), {})


def sources():
    return _json("sources.json", {})
