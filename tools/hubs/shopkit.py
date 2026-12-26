"""Shared by the data hubs "Wallet" and "Barrel" (wave 12-26, lane d-consumer): one polite fetch, NQ prices, honest odds, a safe write.

NQ futures only (data/NQ_5m.csv, data/NQ_1d.csv, both start Oct 2021). Moves are points over the price that really traded (roll gaps off)."""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
NY = ZoneInfo("America/New_York")
DBN = "https://api.db.nomics.world/v22/series/%s?observations=1"


def fetch(url: str, timeout: int = 40) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def dbnomics(code: str) -> dict:
    """{period: value} of one series; DBnomics republishes official statistics, free and without a key"""
    d = json.loads(fetch(DBN % urllib.parse.quote(code)))["series"]["docs"][0]
    return {p: float(v) for p, v in zip(d["period"], d["value"]) if isinstance(v, (int, float))}


def rolls() -> list:
    return [(int(x["switch_t"]), float(x["gap"])) for x in json.load(open(os.path.join(ROOT, "data", "NQ_rolls.json"), encoding="utf-8"))["rolls"]]


class Bars:
    """NQ 5-minute bars by New York day and minute"""

    def __init__(self):
        rl, self.day = rolls(), {}
        off, last = 0, None
        with open(os.path.join(ROOT, "data", "NQ_5m.csv"), encoding="utf-8") as f:
            rd = csv.reader(f); h = next(rd); ix = [h.index(k) for k in ("time", "open", "high", "low", "close")]
            for r in rd:
                t = int(r[ix[0]]); hr = t // 3600
                if hr != last:                                # the zone and the roll gap can only change on the hour
                    z = dt.datetime.fromtimestamp(hr * 3600, NY); d, base, last = z.date().isoformat(), z.hour * 60, hr
                    off = sum(g for s, g in rl if t < s)
                m = base + (t % 3600) // 60
                if 480 <= m < 960:
                    self.day.setdefault(d, {})[m] = tuple(float(r[i]) for i in ix[1:]) + (off,)
        self.days = sorted(self.day)

    def move(self, d: str, a: int, b: int):
        """% from the open of minute a to the close of the bar that ends at minute b"""
        x = self.day.get(d, {})
        if a not in x or b - 5 not in x:
            return None
        return 100 * (x[b - 5][3] - x[a][0]) / (x[a][0] - x[a][4])

    def size(self, d: str, a: int, b: int):
        """high to low of the minutes a to b, in points"""
        x = self.day.get(d, {}); q = [x[m] for m in range(a, b, 5) if m in x]
        return max(v[1] for v in q) - min(v[2] for v in q) if len(q) == (b - a) // 5 else None


def daily() -> tuple:
    rl, d, c, raw = rolls(), [], [], []
    with open(os.path.join(ROOT, "data", "NQ_1d.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = int(r["time"]); d.append(dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat())
            c.append(float(r["close"])); raw.append(c[-1] - sum(g for s, g in rl if t < s))
    return d, c, raw


def hold(px: tuple, a: str, b: str):
    """NQ % from the first close on or after day a to the first close on or after day b"""
    i, j = bisect.bisect_left(px[0], a), bisect.bisect_left(px[0], b)
    return None if a < px[0][0] or j >= len(px[0]) else 100 * (px[1][j] - px[1][i]) / px[2][i]


def part(y) -> dict:
    y = np.asarray(y, float)
    return {"n": int(len(y)), "up": round(100 * float(np.mean(y > 0))), "avg": round(float(np.mean(y)), 3)} if len(y) else {"n": 0, "up": None, "avg": None}


def split(pairs: list, runs: int = 5000) -> dict:
    """pairs = [(figure up?, NQ %)]: both sides, every day together, and how often a shuffled figure separates them as well"""
    s, y = np.array([bool(p[0]) for p in pairs]), np.array([p[1] for p in pairs], float)
    out = {"up": part(y[s]), "dn": part(y[~s]), "all": part(y)}
    if s.sum() < 3 or (~s).sum() < 3:
        return {**out, "p": None}
    gap, rng = abs(y[s].mean() - y[~s].mean()), np.random.default_rng(1226)
    hit = 0
    for _ in range(runs):
        q = rng.permutation(s); hit += abs(y[q].mean() - y[~q].mean()) >= gap - 1e-12
    return {**out, "p": round(float(hit + 1) / (runs + 1), 3)}


def bigger(pairs: list, runs: int = 5000) -> dict:
    """pairs = [(size on the day, size on the days around it)]: typical sizes and a sign-flip test on the log ratio"""
    a = np.array(pairs, float); r = np.log(a[:, 0] / a[:, 1]); rng = np.random.default_rng(1226)
    hit = sum(abs((r * rng.choice((-1, 1), len(r))).mean()) >= abs(r.mean()) - 1e-12 for _ in range(runs))
    return {"n": len(r), "day": round(float(np.median(a[:, 0])), 1), "near": round(float(np.median(a[:, 1])), 1), "ratio": round(float(np.exp(r.mean())), 2),
            "more": round(100 * float(np.mean(r > 0))), "p": round(float(hit + 1) / (runs + 1), 4)}


def holm(ps: list) -> list:
    ix = sorted((i for i, p in enumerate(ps) if p is not None), key=lambda i: ps[i]); out, top = [None] * len(ps), 0.0
    for k, i in enumerate(ix):
        top = max(top, min(1.0, ps[i] * (len(ix) - k))); out[i] = round(top, 3)
    return out


def load(name: str) -> dict:
    p = os.path.join(HUBS, name)
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}


def save(name: str, out: dict) -> int:
    p = os.path.join(HUBS, name)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(p + ".tmp", p)
    return os.path.getsize(p)
