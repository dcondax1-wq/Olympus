"""Side test 2: is there ANYTHING in the first look that tells the dying coins apart? One small model, learned on the older coins, checked once on the newer ones.

Written down before use: README.md, "Side test 2". No library: plain logistic regression by gradient steps, with a pull towards zero.
"""
from __future__ import annotations

import math

COLS = ["money in the pool", "sales as a share of trades", "trades in the hour", "traded against pool size", "ten biggest wallets", "biggest wallet", "locked share of the pool", "red flag points",
        "holders not checked", "lock not checked", "is on Solana"]


def row(f, chain):
    n = lambda k, d: d if f.get(k) is None else float(f[k])
    buys, sells = n("buys", 0), n("sells", 0)
    return [math.log10(n("liq_usd", 0) + 1), sells / (buys + sells) if buys + sells else 0.0, math.log10(1 + buys + sells), math.log10(1 + n("turnover", 0)), n("top10_pct", 0) / 100, n("top1_pct", 0) / 100,
            n("lp_locked_pct", 0) / 100, n("points", 0) / 100, float(f.get("top10_pct") is None), float(f.get("lp_locked_pct") is None), float(chain == "solana")]


def fit(xs, ys, pull=1.0, steps=3000, rate=0.3):
    n, k = len(xs), len(xs[0])
    mean = [sum(x[j] for x in xs) / n for j in range(k)]
    sd = [math.sqrt(sum((x[j] - mean[j]) ** 2 for x in xs) / n) or 1.0 for j in range(k)]
    z = [[(x[j] - mean[j]) / sd[j] for j in range(k)] for x in xs]
    w, b = [0.0] * k, 0.0
    for _ in range(steps):
        e = [1 / (1 + math.exp(-max(-30, min(30, b + sum(a * c for a, c in zip(w, x)))))) - y for x, y in zip(z, ys)]
        b -= rate * sum(e) / n
        w = [w[j] - rate * (sum(e[i] * z[i][j] for i in range(n)) + pull * w[j]) / n for j in range(k)]
    return {"w": w, "b": b, "mean": mean, "sd": sd}


def danger(m, x):
    return m["b"] + sum(w * (v - a) / s for w, v, a, s in zip(m["w"], x, m["mean"], m["sd"]))
