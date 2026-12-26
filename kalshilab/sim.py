"""Monte Carlo: what a sizing rule does to a bankroll in a MADE-UP world with stated rules. Not a forecast of anything Kalshi will pay.

Each day a few chances appear at a price c. The true chance of winning is c + fee + the true edge; the model sees it with error and only bets when it
likes what it sees (so it picks its own mistakes, as in real life). Bets on one day share a common shock (Gaussian copula), so they lose together.
"""
from __future__ import annotations

import math

import numpy as np

BASE = {"days": 250, "paths": 4000, "seed": 7, "bets": 3, "price_lo": 0.15, "price_hi": 0.85, "edge": 0.02, "edge_after": None, "err": 0.05,
        "rho": 0.25, "fee": 0.07, "miss": 0.10, "surprise": 0.0}

SCENARIOS = [
    ("base", "A small real edge (2c a contract), read with error", {}),
    ("noedge", "No edge at all: the model only thinks it has one", {"edge": 0.0}),
    ("fades", "The edge disappears halfway", {"edge_after": 0.0}),
    ("backwards", "The model gets worse: 2c wrong on average in the second half", {"edge_after": -0.02}),
    ("together", "Bets on one day mostly lose together", {"rho": 0.7}),
    ("fees", "Fees double", {"fee": 0.14}),
    ("thin", "A third of the chances, and half the orders miss", {"bets": 1, "miss": 0.5}),
    ("rules", "One result in fifty settles against you by surprise", {"surprise": 0.02}),
]

POLICIES = [("full", "Full Kelly"), ("half", "Half Kelly"), ("quarter", "Quarter Kelly"), ("house", "House rule (careful quarter Kelly, capped, shrinks in a drawdown)"),
            ("fixed2", "2% on every bet"), ("fixed10", "10% on every bet")]


def _phi(x):
    """Normal CDF, vectorised without scipy (Abramowitz-Stegun 7.1.26, error under 2e-7)."""
    z = np.abs(x) / math.sqrt(2)
    t = 1 / (1 + 0.3275911 * z)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return np.where(x >= 0, 0.5 + 0.5 * y, 0.5 - 0.5 * y)


def fractions(pid, p, lo, c, dd, pol):
    """The same rules as kalshilab.risk, on arrays (tests hold the two together)."""
    k = lambda q: np.clip((q - c) / (1 - c), 0, None)  # noqa: E731
    if pid == "full":
        return k(p)
    if pid == "half":
        return 0.5 * k(p)
    if pid == "quarter":
        return 0.25 * k(p)
    if pid == "house":
        q = p - pol["uncertainty"] * np.clip(p - lo, 0, None)
        s = np.clip((pol["dd_stop"] - dd) / (pol["dd_stop"] - pol["dd_start"]), 0, 1)
        return np.minimum(pol["max_trade"], pol["kelly_fraction"] * k(q) * s[:, None])
    return np.where(p > c, 0.02 if pid == "fixed2" else 0.10, 0.0)


def run(cfg, pol, marks=(60, 125, 250)):
    """{policy id: stats}. Every policy meets exactly the same days."""
    a = {**BASE, **cfg}
    rng = np.random.default_rng(a["seed"])
    n, k, days = a["paths"], a["bets"], a["days"]
    eq = {i: np.ones(n) for i, _ in POLICIES}
    pk = {i: np.ones(n) for i, _ in POLICIES}
    mdd = {i: np.zeros(n) for i, _ in POLICIES}
    low = {i: np.ones(n) for i, _ in POLICIES}
    under = {i: np.zeros(n) for i, _ in POLICIES}
    longest = {i: np.zeros(n) for i, _ in POLICIES}
    halt = np.zeros(n, bool)
    twice = {i: np.zeros(n, bool) for i, _ in POLICIES}
    at = {i: {} for i, _ in POLICIES}
    for d in range(days):
        price = rng.uniform(a["price_lo"], a["price_hi"], (n, k))
        c = price + a["fee"] * price * (1 - price)
        edge = a["edge"] if a["edge_after"] is None or d < days // 2 else a["edge_after"]
        # the model always believes in the normal edge, plus its own error; `true` is what really happens. A higher fee raises c, not the chance
        true = np.clip(price + BASE["fee"] * price * (1 - price) + edge, 0.001, 0.999)
        seen = np.clip(price + BASE["fee"] * price * (1 - price) + a["edge"] + rng.normal(0, a["err"], (n, k)), 0.001, 0.999)
        z = math.sqrt(a["rho"]) * rng.standard_normal((n, 1)) + math.sqrt(1 - a["rho"]) * rng.standard_normal((n, k))
        won = _phi(z) < true
        won &= rng.random((n, k)) >= a["surprise"]
        there = rng.random((n, k)) >= a["miss"]
        for i, _ in POLICIES:
            dd = 1 - eq[i] / pk[i]
            f = fractions(i, seen, seen - 1.645 * a["err"], c, dd, pol) * there
            tot = f.sum(1, keepdims=True)
            cap = 0.95
            if i == "house":
                halt = np.where(halt, dd >= pol["dd_resume"], dd >= pol["dd_stop"])
                f = f * ~halt[:, None]
                cap = min(pol["max_group"], pol["max_total"])       # one day's bets count as one correlated group
            f = f * np.minimum(1, cap / np.maximum(tot, 1e-12))
            eq[i] = eq[i] * (1 + (f * np.where(won, (1 - c) / c, -1.0)).sum(1))
            pk[i] = np.maximum(pk[i], eq[i])
            low[i] = np.minimum(low[i], eq[i])
            mdd[i] = np.maximum(mdd[i], 1 - eq[i] / pk[i])
            under[i] = np.where(eq[i] < pk[i], under[i] + 1, 0)
            longest[i] = np.maximum(longest[i], under[i])
            twice[i] |= eq[i] >= 2
            if d + 1 in marks:
                at[i][str(d + 1)] = [round(float(x), 4) for x in np.percentile(eq[i], [5, 50, 95])]
    out = {}
    for i, name in POLICIES:
        q = np.percentile(eq[i], [5, 10, 50, 90, 95])
        out[i] = {"id": i, "name": name, "median": q[2], "mean": float(eq[i].mean()), "p5": q[0], "p10": q[1], "p90": q[3], "p95": q[4],
                  "dd": {str(x): 100 * float((mdd[i] >= x / 100).mean()) for x in (10, 25, 50, 75, 90)}, "ddMedian": 100 * float(np.median(mdd[i])),
                  "ruin": 100 * float((low[i] <= 0.10).mean()), "double": 100 * float(twice[i].mean()), "underwater": float(np.median(longest[i])), "horizons": at[i]}
        out[i]["dd"] = {x: round(v, 2) for x, v in out[i]["dd"].items()}
        out[i] = {a_: (round(float(b), 4) if isinstance(b, (float, np.floating)) else b) for a_, b in out[i].items()}
    return out


def report(cfg, paths=4000, scenarios=SCENARIOS) -> dict:
    pol = cfg["policy"]
    sc = [{"id": i, "name": nm, "policies": list(run({**ch, "paths": paths}, pol).values())} for i, nm, ch in scenarios]
    return {"kind": "simulated", "policies": sc[0]["policies"], "scenarios": sc, "assumptions": {**BASE, "paths": paths},
            "units": "median, mean and percentiles are bankroll multiples after 250 days; dd, ruin and double are chances in percent; ruin = ever under 10% of the start",
            "note": "Simulated, not a forecast: a made-up world with a 2c edge the paper record has NOT shown yet. It compares sizing rules, nothing else."}
