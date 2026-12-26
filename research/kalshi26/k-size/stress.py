"""The same sizes when life is worse than the study: nobody knows the win rate, prices move from bet to bet, orders miss, the edge fades or gets copied.
python research/kalshi26/k-size/stress.py     (about a minute) -> stress.json. Simulated, not a forecast.

An edge is counted in cents over the price paid (0 = the price is right). `doubt` is the chance, before the 69 settled bets, that there is an edge at all; each run draws its
own true edge from what the record then allows, so the results are averages over everything that could be true today."""
import csv
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world as W  # noqa: E402

EDGE = np.r_[0.0, np.round(W.GRID - W.PRICE, 2)]                 # 0c, then 2c to 12c
RULES = [("one", "1 contract, always"), ("unit", "1 contract for every $100, stop at -20%"), ("guard", "Proposed rule"), ("pct2", "2% of what is left"), ("quarter", "Quarter Kelly that believes the 65% record")]
WORLDS = [
    ("steady", "One price, every order fills", {}),
    ("prices", "Prices as they really varied", {"prices": True}),
    ("misses", "Prices vary and one order in ten misses", {"prices": True, "miss": 0.10}),
    ("fades", "The same, and the edge is gone after half a year", {"prices": True, "miss": 0.10, "fade": 26}),
    ("copied", "The same, and others copy it: the price takes 1c of the edge every 8 weeks", {"prices": True, "miss": 0.10, "copied": 8}),
    ("alike", "The same as misses, and gold and silver always end alike", {"prices": True, "miss": 0.10, "phi": 1.0}),
]
START_NEWS = W.WON / W.N * W.news(), W.news()


def real_prices():
    """What the three clock bets cost 15 to 30 s after the open, Aug 4 on (research/kalshi_edge_K8/data/legs_bets.csv), as steps around their own average."""
    with open(os.path.join(W.ROOT, "research", "kalshi_edge_K8", "data", "legs_bets.csv"), encoding="utf-8") as fh:
        p = np.array([float(r["entry_15_30s"]) for r in csv.DictReader(fh) if r["entry_15_30s"] and r["leg"][0] in "AB"])
    p = p[(p >= .30) & (p <= .70)]
    return np.round(p - p.mean(), 2)


def weights(prior):
    k, n = START_NEWS
    q = W.PRICE + EDGE
    base = np.r_[1 - prior, np.full(len(EDGE) - 1, prior / (len(EDGE) - 1))]
    x = np.log(base) + k * np.log(q) + (n - k) * np.log(1 - q)
    x = np.exp(x - x.max())
    return x / x.sum()


def play(start, prior=0.5, prices=False, miss=0.0, fade=None, copied=None, phi=W.PHI, weeks=156, paths=5000, seed=3, true=None):
    rng = np.random.default_rng(seed)
    w0 = weights(prior)
    edge0 = EDGE[rng.choice(len(EDGE), paths, p=w0)] if true is None else np.full(paths, true)
    steps = real_prices() if prices else np.zeros(1)
    log = np.tile(np.log(weights(0.5)), (paths, 1))              # the proposed rule always starts from 50 / 50 and the 69 bets
    R = [r for r, _ in RULES]
    eq, pk, mdd, race = ({r: np.full(paths, v) for r in R} for v in (float(start), float(start), 0.0, 0.0))
    off = {r: np.zeros(paths, bool) for r in R}
    out, t, i = {r: {} for r in R}, 0, 0
    while t < weeks * W.WEEK:
        slot = W.CYCLE[i % len(W.CYCLE)]
        i += 1
        week = t / W.WEEK
        gone = np.minimum(edge0, 0.01 * (week // copied)) if copied else 0.0
        price = np.clip(np.round(W.PRICE + rng.choice(steps, (paths, slot)), 2), .3, .7)
        edge = np.where(fade is not None and week >= fade, 0.0, edge0 - gone)
        u = rng.random((paths, slot))
        if slot == 2:
            u[:, 1] = np.where(rng.random(paths) < phi, u[:, 0], u[:, 1])
        won, there = u < price + edge[:, None], rng.random((paths, slot)) >= miss
        c = price + 0.07 * price * (1 - price)
        p = np.exp(log - log.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        worth, sure = p @ EDGE, 1 - p[:, 0]
        for r in R:
            e = eq[r].copy()
            off[r] |= (1 - e / pk[r] >= .2 - 1e-9) if r in ("unit", "guard") else False
            for j in range(slot):
                room = np.floor(eq[r] / slot / c[:, j])
                if r == "one":
                    n = np.ones(paths)
                elif r == "unit":
                    n = np.maximum(1, np.floor(eq[r] / 100 + 1e-9))
                elif r == "guard":
                    n = np.maximum(1, np.floor(eq[r] / 100 + 1e-9)) * np.where(sure >= .95, 2, 1) * (price[:, j] + worth > c[:, j])
                else:
                    f = 0.02 if r == "pct2" else 0.25 * np.clip((price[:, j] + .122 - c[:, j]) / (1 - c[:, j]), 0, None)
                    n = np.floor(f * eq[r] / c[:, j] + 1e-9)
                n = np.where(off[r], 0, np.minimum(np.minimum(n, room), (W.BOOK[:1] if slot == 1 else W.BOOK[1:])[j])) * there[:, j]
                cost = n * price[:, j] + np.ceil(0.07 * n * price[:, j] * (1 - price[:, j]) * 1e4 - 1e-6) / 1e4
                e += won[:, j] * n - cost
            eq[r] = e
            pk[r] = np.maximum(pk[r], e)
            mdd[r] = np.maximum(mdd[r], 1 - e / pk[r])
            race[r] = np.where(race[r] == 0, np.where(e >= 2 * start, 1, np.where(e <= start / 2, -1, 0)), race[r])
        for j in range(slot):                                    # the outcome is public: it teaches even when no bet was made
            q = np.clip(price[:, j, None] + EDGE, .01, .99)
            log += (W.W2 if slot == 2 else 1.0) * np.where(won[:, j, None], np.log(q), np.log(1 - q))
        t += slot
        if t in (52 * W.WEEK, weeks * W.WEEK):
            for r in R:
                a = np.percentile(eq[r], [5, 50, 95])
                out[r][str(t // W.WEEK)] = dict(p5=a[0], mid=a[1], p95=a[2], mean=eq[r].mean(), down=100 * (eq[r] < start - 1e-9).mean(), dd20=100 * (mdd[r] >= .2 - 1e-9).mean(),
                                                dd50=100 * (mdd[r] >= .5).mean(), doubled=100 * (race[r] == 1).mean(), halved=100 * (race[r] == -1).mean(), stopped=100 * off[r].mean())
    return out


def answers(r):
    P, d = r["play"], lambda v: f"${v:,.0f}"  # noqa: E731
    a, b, z = P["0.5"]["100"]["misses"], P["0.1"]["100"]["misses"], r["no_edge"]["100"]
    f, c = P["0.5"]["100"]["fades"], P["0.5"]["100"]["copied"]
    worst = max(w[x]["guard"]["156"]["halved"] for q in P.values() for w in q.values() for x in w)
    return [
        ["Is the clock's edge real?", f"Unknown. If you gave it a 50% chance before the {W.N} newest bets, it is {r['belief']['0.5']:.0f}% now. If you gave it 10% (sensible after 146 looks), it is {r['belief']['0.1']:.0f}%."],
        ["Which size when nobody knows?", f"$100, one year, every possible edge weighed by the record, 1 order in 10 missed. Proposed rule: {d(a['guard']['52']['p5'])} / {d(a['guard']['52']['mid'])} / {d(a['guard']['52']['p95'])} (bad 5% / middle / good 5%). "
         f"2% of what is left: {d(a['pct2']['52']['p5'])} / {d(a['pct2']['52']['mid'])} / {d(a['pct2']['52']['p95'])}. Quarter Kelly: {d(a['quarter']['52']['p5'])} / {d(a['quarter']['52']['mid'])} / {d(a['quarter']['52']['p95'])}."],
        ["Halved before doubled, three years", f"Proposed rule {a['guard']['156']['halved']:.0f}%, 2% a bet {a['pct2']['156']['halved']:.0f}%, quarter Kelly {a['quarter']['156']['halved']:.0f}%. For a doubter: {b['guard']['156']['halved']:.0f}%, {b['pct2']['156']['halved']:.0f}%, "
         f"{b['quarter']['156']['halved']:.0f}%. Doubled first: {a['guard']['156']['doubled']:.0f}%, {a['pct2']['156']['doubled']:.0f}%, {a['quarter']['156']['doubled']:.0f}%; doubter {b['guard']['156']['doubled']:.0f}%, {b['pct2']['156']['doubled']:.0f}%, {b['quarter']['156']['doubled']:.0f}%."],
        ["If the edge dies after half a year", f"From $100 after three years, middle result: proposed rule {d(f['guard']['156']['mid'])}, 2% a bet {d(f['pct2']['156']['mid'])}, quarter Kelly {d(f['quarter']['156']['mid'])}. "
         f"If others copy it (1c gone every 8 weeks): {d(c['guard']['156']['mid'])}, {d(c['pct2']['156']['mid'])}, {d(c['quarter']['156']['mid'])}."],
        ["If there never was an edge", f"From $100 after three years, middle result: proposed rule {d(z['guard']['156']['mid'])}, 1 contract always {d(z['one']['156']['mid'])}, 2% a bet {d(z['pct2']['156']['mid'])}, quarter Kelly {d(z['quarter']['156']['mid'])}. "
         "All of them lose. The best size for no edge is zero."],
        ["Does the proposed rule ever halve the money?", "Not in any run of any world here, because it stops for good at -20%. Start again after that and the risk starts again too." if worst == 0 else f"At worst in {worst:.1f}% of the runs of one world."],
    ]


def save(res):
    res["answers"] = answers(res)
    with open(os.path.join(W.HERE, "stress.json"), "w") as fh:
        fh.write(json.dumps(res, separators=(",", ":")).replace('"answers":', '\n"answers":'))


def main():
    from study import clean
    t0, s = time.time(), real_prices()
    res = {"kind": "simulated", "prices": {"n": len(s), "spread": float(s.std())}, "belief": {str(q): 100 * float(1 - weights(q)[0]) for q in (.1, .25, .5)},
           "rules": RULES, "worlds": [[a, b] for a, b, _ in WORLDS], "play": {}}
    for prior in (0.5, 0.1):
        res["play"][str(prior)] = {str(st): {k: play(st, prior, **kw) for k, _, kw in (WORLDS if prior == .5 else WORLDS[2:3])} for st in (100, 1000)}
    res["no_edge"] = {str(st): play(st, true=0.0, prices=True, miss=.1) for st in (100, 1000)}
    res["seconds"] = round(time.time() - t0)
    save(clean(res))


if __name__ == "__main__":
    if sys.argv[1:] == ["answers"]:                              # only write the sentences again
        with open(os.path.join(W.HERE, "stress.json")) as f_:
            save(json.load(f_))
    else:
        main()
