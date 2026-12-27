"""The made-up world of the bet-size study, and the exact parts of it. Pure numpy, no network, no orders, no account.

World (every number has a source in this repo, nothing is fitted here):
  price 53c      average paid after discovery (research/kalshilab/k8_forward.json); one contract costs 54.75c with Kalshi's exact taker fee
  14 bets a week two-week cycle: 10 morning gold bets and 9 afternoon gold + silver pairs = 28 bets
  pairs agree    98 settled afternoons Aug 3 - Dec 18 2026 (pair_table() counts them): 81 of 98 ended the same way, correlation 0.58
  win rate       unknown: every world from 53% (the price is right = no edge) to 65% (the record so far) is run
What it leaves out: price moves from bet to bet, missed fills, days off, others copying the clock, a win rate that fades. Real life is worse, not better.
"""
import json
import math
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PRICE, PHI = 0.53, 0.58
WON, N = 45, 69                                  # settled after discovery, Nov 19 - Dec 24 2026
RATES = (0.53, 0.55, 0.57, 0.59, 0.61, 0.63, 0.65)
CYCLE = ([1, 2] * 9 + [1])                       # slots of ten weekdays: 1 = the morning bet, 2 = the afternoon pair
WEEK = 14
BOOK = (257, 336, 14)                            # most contracts a bet: a quarter of the usual size on offer at the best ask (book_table():
#                                                  medians 1,031 gold morning, 1,347 gold afternoon, 57 silver; only 8 to 10 days each, so rough)


def fee(n, p=PRICE, step=1e-4):
    """Kalshi's taker fee of one order at one price, rounded up to the account's step (kalshilab.pricing.FeeModel for one fill)."""
    n = np.asarray(n, float)
    trade = np.ceil(0.07 * n * p * (1 - p) * 1e6 - 1e-6) / 1e6
    cost = n * p
    return np.ceil((cost + trade) / step - 1e-6) * step - cost


UNIT = PRICE + float(fee(1))                     # 0.5475


def pair_table():
    """How the afternoon gold and silver markets ended together, from the committed public trade tapes."""
    res = {}
    for d in ("kalshi_k8_cond", "kalshi_k8_day", "kalshi_k8_live"):
        with open(os.path.join(ROOT, "research", d, "data", "tape.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                m = re.match(r"KX(GOLD|SILVER)15M-(\w{7})1700", r["t"])
                if m and r.get("res") in ("yes", "no"):
                    res.setdefault(m[2], {})[m[1]] = r["res"] == "yes"
    x = np.array([(v["GOLD"], v["SILVER"]) for v in res.values() if len(v) == 2])
    a, b = x[:, 0], x[:, 1]
    boot = [np.corrcoef(*x[i].T)[0, 1] for i in np.random.default_rng(1).integers(0, len(x), (2000, len(x)))]
    return {"days": len(x), "both_up": int((a & b).sum()), "both_down": int((~a & ~b).sum()), "split": int((a != b).sum()),
            "phi": round(float(np.corrcoef(a, b)[0, 1]), 3), "phi_range": [round(float(v), 2) for v in np.percentile(boot, [2.5, 97.5])]}


def book_table():
    """Contracts on offer at the best ask 20 s after the open, from the cloud paper record (public data)."""
    with open(os.path.join(ROOT, "research", "kalshi_cloud", "ledger.json"), encoding="utf-8") as fh:
        rows = [r for r in json.load(fh)["rows"] if r["kind"] == "bet" and r["live_leg"]]
    out = {}
    for leg in ("gold_0530_down", "gold_1700_up", "silver_1700_up"):
        d = [r["depth"] for r in rows if r["leg"] == leg]
        out[leg] = {"n": len(d), "least": int(min(d)), "middle": int(np.median(d)), "quarter": int(np.median(d) / 4)}
    return out


def outcomes(w, rng, size, slot, phi=PHI):
    """Wins of one slot: (size, slot) booleans; a pair has correlation exactly phi (with chance phi both copy one draw)."""
    u = rng.random((size, slot))
    if slot == 2:
        same = rng.random(size) < phi
        u[:, 1] = np.where(same, u[:, 0], u[:, 1])
    return u < w


# ------------------------------------------------------------------ what the record is worth
GRID = np.round(np.arange(0.55, 0.6501, 0.01), 2)      # if the edge is real, its win rate is somewhere here, all equally likely
W2 = 1 / (1 + PHI)                                     # one bet of a pair carries this much of a whole bet's news


def news(n_total=N):
    """A record of n bets, two thirds of them in pairs, says as much as this many separate bets."""
    return n_total * (10 + 18 * W2) / 28


def posterior(wins, bets, prior_real=0.5):
    """(chance the edge is real, average win rate to believe). `bets` counted in separate bets. No edge = the price is right (53%)."""
    wins, bets = np.asarray(wins, float)[..., None], np.asarray(bets, float)[..., None]
    ll = lambda q: wins * np.log(q) + (bets - wins) * np.log(1 - q)  # noqa: E731
    d = np.clip(ll(GRID) - ll(PRICE), -700, 700)
    like = np.exp(d) / len(GRID) * prior_real
    tot = like.sum(-1) + (1 - prior_real)
    real = like.sum(-1) / tot
    return real, ((like * GRID).sum(-1) + (1 - prior_real) * PRICE) / tot


# ------------------------------------------------------------------ exact: a fixed number of contracts until doubled or halved
def flat_race(w, start, n, bets, phi=PHI, up=2.0, down=0.5):
    """Exact chances (doubled first, halved first, neither) within `bets` bets, always n contracts. No simulation."""
    c = PRICE + float(fee(n)) / n
    both = w * w + phi * w * (1 - w)
    ways = {1: np.array([1 - w, w]), 2: np.array([1 - 2 * w + both, 2 * (w - both), both])}
    p, t, hit, miss = np.array([1.0]), 0, 0.0, 0.0
    i = 0
    while t < bets:
        slot = CYCLE[i % len(CYCLE)]
        i += 1
        if t + slot > bets:
            slot = 1
        p, t = np.convolve(p, ways[slot]), t + slot
        eq = start + n * (np.arange(len(p)) - c * t)
        a, b = eq >= up * start - 1e-9, eq <= down * start + 1e-9
        hit, miss = hit + p[a].sum(), miss + p[b].sum()
        p = np.where(a | b, 0.0, p)
    return hit, miss, float(p.sum())


def binom_sf(k, n, p):
    """P(X >= k)"""
    if k <= 0:
        return 1.0
    x = np.arange(k, n + 1)
    lg = math.lgamma
    c = np.array([lg(n + 1) - lg(i + 1) - lg(n - i + 1) for i in x])
    return float(np.exp(c + x * math.log(p) + (n - x) * math.log(1 - p)).sum())
