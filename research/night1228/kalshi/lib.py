"""Shared loaders and maths for lane kalshi (night 2026-12-28)."""
import json, os, math, datetime as D, collections
from zoneinfo import ZoneInfo
from statistics import NormalDist
import numpy as np
K = os.environ.get("K1228", "/tmp/claude-0/s/415891830581/scratchpad/k"); HERE = os.path.dirname(os.path.abspath(__file__))
ET, LD, CN, UTC = ZoneInfo("America/New_York"), ZoneInfo("Europe/London"), ZoneInfo("Asia/Shanghai"), D.timezone.utc; ND = NormalDist()
SER = "GOLD SILVER WTI BRENT NATGAS COPPER PLATINUM PALLADIUM INX".split()
FIND, NEW = ("2026-08-03", "2026-11-18"), ("2026-11-19", "2026-12-28")
ep = lambda s: int(D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
fee = lambda p: .07 * p * (1 - p)
feec = lambda p, n: math.ceil(7 * n * p * (1 - p) - 1e-9) / 100          # one order, rounded up to the cent


def markets(series=SER, weekdays=True):
    """rows: dict(s, t, o epoch, d ET day, h ET hh:mm of the open, up, fs, ev). The K8 morning leg follows London: its window is named 05:15 also in the odd weeks."""
    out = []
    for s in series:
        for l in open(f"{K}/mk_KX{s}15M.jsonl"):
            m = json.loads(l); o = ep(m["o"]); c = ep(m["c"])
            if c - o != 900: continue
            e = D.datetime.fromtimestamp(o, ET)
            if weekdays and e.weekday() > 4: continue
            h = e.strftime("%H:%M")
            if D.datetime.fromtimestamp(o, LD).strftime("%H:%M") == "10:15": h = "05:15"
            elif h == "05:15": h = "05:15x"
            try: fs, ev = float(m["fs"]), float(m["ev"])
            except (TypeError, ValueError): fs = ev = float("nan")
            out.append(dict(s=s, t=m["t"], o=o, d=str(e.date()), h=h, up=m["r"] == "yes", fs=fs, ev=ev))
    return out


def new_quotes():
    """ticker -> {seconds after open (end of minute): (yes bid, yes ask, low ask, high bid)}"""
    q = {}
    for l in open(f"{K}/new_candles.jsonl"):
        for t, c in json.loads(l)["m"].items(): q[t] = c
    return q


def ask(c, o, minute, side):
    """ask of our side at the end of that minute, or None (no quote / wide)"""
    for k in c:
        if k[0] == o + 60 * minute:
            b, a = k[3], k[6]
            if b is None or a is None or a - b > .1001 or a <= b: return None
            return a if side else round(1 - b, 4)
    return None


def boot(pnl, cost, days, B=10000, seed=28):
    """profit per $1, 95% range (whole days redrawn), one-sided chance that it is zero or less"""
    if not len(pnl): return None
    ds = sorted(set(days)); ix = {d: i for i, d in enumerate(ds)}; a, c = np.zeros(len(ds)), np.zeros(len(ds))
    for x, y, d in zip(pnl, cost, days): a[ix[d]] += x; c[ix[d]] += y
    r = np.random.default_rng(seed); w = r.multinomial(len(ds), [1 / len(ds)] * len(ds), B); e = (w @ a) / (w @ c)
    return dict(n=len(pnl), days=len(ds), per1=round(float(a.sum() / c.sum()), 4), lo=round(float(np.percentile(e, 2.5)), 4), hi=round(float(np.percentile(e, 97.5)), 4), p=round(float((e <= 0).mean()), 4))


def stat(B):
    """B rows (day, price, won) of one contract each"""
    if not B: return dict(n=0)
    x = [(1.0 if w else 0.0) - p - fee(p) for _, p, w in B]; r = boot(x, [p + fee(p) for _, p, _ in B], [b[0] for b in B])
    return dict(r, won=round(float(np.mean([b[2] for b in B])), 4), price=round(float(np.mean([b[1] for b in B])), 4), cents=round(100 * float(np.mean(x)), 2))
