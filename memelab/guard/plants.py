"""Made-up markets with a known answer, to test the red team itself. Nothing here is a real coin or a real price.

    python -m memelab.guard.plants 100     # how often each plant is killed / let through
"""
from __future__ import annotations

import sys

import numpy as np

from memelab.guard import redteam

DAY, T0 = 86400, 1640995200


def market(seed, coins=8, days=1000, push=0.0, vol=0.06, drift=-0.001, hold=3):
    """Random coins. After a 'signal' bar closes, each of the next `hold` days gets `push` extra: push > 0 is a real edge, 0 is none."""
    r, bars, sig = np.random.default_rng(seed), {}, {}
    t = T0 + DAY * np.arange(days)
    every = r.normal(0, vol * 0.5, days)                                   # all coins move together a bit, as real ones do
    for k in range(coins + 1):
        name = "PLANT%d" % k if k < coins else "BTC"
        x = every + r.normal(drift, vol if k < coins else 0.01, days)
        s = r.random(days) < 0.03
        s[-hold - 3:] = False
        if k < coins:
            for i in np.flatnonzero(s):
                x[i + 1:i + 1 + hold] += push
        c = np.exp(np.cumsum(x))
        o = np.concatenate([[1.0], c[:-1]])
        w = np.abs(r.normal(0, vol / 3, (2, days)))
        bars[name] = list(zip(t.tolist(), o, np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) / (1 + w[1]), c, np.ones(days)))
        sig[name] = np.flatnonzero(s)
    return bars, sig, hold


def _trades(bars, idx, hold):
    return [dict(coin=c, t_in=int(bars[c][i][0]), t_out=int(bars[c][i + hold][0]), p_in=float(bars[c][i][1]), p_out=float(bars[c][i + hold][1])) for c, ii in idx.items() if c != "BTC" for i in ii]


def real(seed, push=0.05):
    b, s, h = market(seed, push=push)
    return _trades(b, {c: i + 1 for c, i in s.items()}, h), b              # signal closes, buy at the NEXT open


def giants(seed):
    """BLIND SPOT, shown on purpose: a real edge that lives on rare giants. 1 signal in 25 is followed by a price 6 times higher, the others by nothing."""
    b, s, h = market(seed)
    r = np.random.default_rng(seed + 5)
    for c, ii in s.items():
        up = np.ones(len(b[c]))
        for i in ii:
            if c != "BTC" and r.random() < 0.04:
                up[i + 2:] *= 1.75
                up[i + 3:] *= 1.75
                up[i + 1 + h:] *= 6 / 1.75 ** 2
        o = np.concatenate([[1.0], up[:-1]])
        b[c] = [(t, x * a, max(hi * a, hi * z), min(lo * a, lo * z), y * z, v) for (t, x, hi, lo, y, v), a, z in zip(b[c], o, up)]
    return _trades(b, {c: i + 1 for c, i in s.items()}, h), b


def noise(seed):
    b, s, h = market(seed)
    return _trades(b, {c: i + 1 for c, i in s.items()}, h), b


def peek(seed):
    """Cheats: buys the open of days that will turn out big. Looks superb."""
    b, _, _ = market(seed)
    idx = {c: np.array([i for i in range(5, len(v) - 5) if v[i][4] / v[i][1] > 1.12]) for c, v in b.items()}
    return _trades(b, idx, 1), b


def ghost(seed):
    """Cheats: says it bought 8% under the open, a price that was often never there."""
    t, b = noise(seed)
    return [dict(x, p_in=x["p_in"] * 0.92) for x in t], b


def lucky(seed):
    """No edge, plus one trade that made 60 times the money."""
    t, b = noise(seed)
    t[3] = dict(t[3], p_out=t[3]["p_in"] * 60)
    c, when, p = t[3]["coin"], t[3]["t_out"], t[3]["p_out"]
    b[c] = [(r[0], p, p, r[3], r[4], r[5]) if r[0] == when else r for r in b[c]]
    return t, b


def misprint(seed):
    """No edge, but the price file has wrong prints (a tenth of the price for one day) and the rule buys them."""
    t, b = noise(seed)
    for k, x in enumerate(t[:24:3]):
        c, i = x["coin"], next(j for j, r in enumerate(b[x["coin"]]) if r[0] == x["t_in"])
        r = b[c][i]
        b[c][i] = (r[0],) + tuple(v / 10 for v in r[1:5]) + (r[5],)
        t[k * 3] = dict(x, p_in=x["p_in"] / 10)
    return t, b


def tide(seed):
    """No timing at all: everything went up, any buy won."""
    b, s, h = market(seed, drift=0.03)
    return _trades(b, {c: i + 1 for c, i in s.items()}, h), b


def fluke(seed, tries=40):
    """The best of 40 worthless rules, shown as if it were the only one tried honestly (tried=40 is told to the red team)."""
    b, _, h = market(seed)
    r, best = np.random.default_rng(seed + 10 ** 6), None
    for _ in range(tries):
        t = _trades(b, {c: np.sort(r.choice(np.arange(5, len(v) - 9), 8, False)) for c, v in b.items()}, h)
        m = redteam._nets(t, 100).mean()
        if best is None or m > best[0]:
            best = m, t
    return best[1], b


PLANTS = {"real edge": (real, True, 40), "real edge that lives on rare giants": (giants, True, 1), "no edge": (noise, False, 1), "peeks one day ahead": (peek, False, 1), "prices that were not there": (ghost, False, 1),
          "buys wrong prints": (misprint, False, 1), "one lucky trade": (lucky, False, 1), "everything went up": (tide, False, 1), "best of 40 useless rules": (fluke, False, 40)}


def score(times=20):
    out = {}
    for name, (make, good, tried) in PLANTS.items():
        got = {"survived": 0, "killed": 0, "not proven": 0}
        why = {}
        for s in range(times):
            t, b = make(s)
            r = redteam.attack(t, b, b["BTC"], tried=tried, seed=s)
            got[r["verdict"]] += 1
            for x in r["attacks"]:
                if x["state"] == "killed":
                    why[x["attack"]] = why.get(x["attack"], 0) + 1
        out[name] = dict(should="survive" if good else "be killed", of=times, killed_by=why, **got)
    return out


if __name__ == "__main__":
    for k, v in score(int(sys.argv[1]) if len(sys.argv) > 1 else 20).items():
        print(k, v)
