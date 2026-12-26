"""Lane m-safe's danger score, attacked: does it know more than the simplest single fact?

    python -m memelab.guard.scorecheck [memelab/safe/test1_coins.jsonl]      # writes research/memelab/guard_score.json

Died = gone, under $100 in the pool, or down 90% or more (memelab.loader.outcome, the same words m-safe uses). Each question gets a number and a yes or no.
"Right pairs" = of all pairs of one coin that died and one that lived, how often the one that died had the higher danger. 50% = a coin toss.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

from memelab import loader
from memelab.guard import house

SRC = os.path.join(house.ROOT, "memelab", "safe", "test1_coins.jsonl")
OUT = os.path.join(house.ROOT, "research", "memelab", "guard_score.json")
SIMPLE = {"liq_usd": ("little money in the pool", -1), "age_min": ("very young", -1), "top10_pct": ("ten wallets hold most", 1), "turnover": ("much trading for its pool", 1), "paper_ratio": ("paper value far above the pool", 1),
          "buys_no_sell": ("buys and no sale yet", 1)}


def pairs(x, died):
    x, died = np.asarray(x, float), np.asarray(died, bool)
    a, b = x[died], x[~died]
    if not len(a) or not len(b):
        return None
    d = a[:, None] - b[None, :]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def boot(rows, f, n=2000, seed=3):
    """Whole makers are redrawn, not coins: ten coins of one maker are one story. Returns the 5% and 95% ends of f."""
    g = {}
    for r in rows:
        g.setdefault(r.get("maker") or r["id"], []).append(r)
    g, rng, out = list(g.values()), np.random.default_rng(seed), []
    for _ in range(n):
        v = f([r for k in rng.integers(0, len(g), len(g)) for r in g[k]])
        if v is not None:
            out.append(v)
    return [round(float(q), 3) for q in np.quantile(out, (0.05, 0.95))] if len(out) > n // 2 else None


def judge(coins, after):
    out = []
    for r in coins:
        o = loader.outcome(r["id"], after, [dict(t=k[0], found=k[1], price=k[2], liq=k[3]) for k in r["looks"]])
        out.append(dict(r, state=o["state"], died=o["state"] in ("dead", "down90"), chain=r["id"].split(":")[0]))
    return out


def attack(coins, after, flag=50):
    now = max((r["looks"][-1][0] for r in coins if r["looks"]), default=0)
    every = [r for r in judge(coins, after) if r["state"] != "unknown" or now - r["t"] >= after * (1 + loader.SLACK)]      # a coin still too young is no answer yet, not a missing one
    rows = [r for r in every if r["state"] != "unknown"]
    sc = lambda R: pairs([r["score"] for r in R], [r["died"] for r in R])
    out = dict(after_s=after, coins=len(coins), ripe=len(every), known=len(rows), died=sum(r["died"] for r in rows), checks=[], enough=min(sum(r["died"] for r in rows), sum(not r["died"] for r in rows)) >= 30)

    def add(k, say, ok, why):
        out["checks"].append(dict(check=k, say=say, ok=None if ok is None else bool(ok), why=why))
    if sc(rows) is None:
        return dict(out, verdict="not proven")
    at = lambda r: next((k for k in r["looks"] if k[0] == r["t"]), None)
    late = [r["id"] for r in every if at(r) is None or loader.is_dead(dict(found=at(r)[1], price=at(r)[2], liq=at(r)[3]))]
    add("alive", "Every coin was alive at the look it was scored on", not late, "%d of %d coins break it" % (len(late), len(every)))
    s, b = sc(rows), boot(rows, sc)
    out["score"], out["score_range"] = round(s, 3), b
    add("toss", "Better than a coin toss", b and b[0] > 0.5, "%d%% right pairs, range %s" % (round(100 * s), "%d%% to %d%%" % tuple(round(100 * v) for v in b) if b else "not known"))
    best = None
    for k, (say, sign) in SIMPLE.items():
        R = [r for r in rows if r["facts"].get(k) is not None]
        if len(R) < 0.6 * len(rows) or sc(R) is None:
            continue
        one = lambda q, k=k, sign=sign: pairs([sign * r["facts"][k] for r in q], [r["died"] for r in q])
        gap = lambda q: None if sc(q) is None else sc(q) - one(q)
        row = dict(fact=k, say=say, n=len(R), alone=round(one(R), 3), score_same_coins=round(sc(R), 3), gap_range=boot(R, gap, 1000))
        out.setdefault("simple", []).append(row)
        best = row if best is None or row["alone"] > best["alone"] else best
    pool = next((r for r in out.get("simple", []) if r["fact"] == "liq_usd"), None)
    for k, row in (("pool", pool), ("best_fact", best)):
        if row:
            add(k, "Beats the pool size alone" if k == "pool" else "Beats the best single fact (%s; chosen after seeing the answer, so a hard test)" % row["say"], row["gap_range"] and row["gap_range"][0] > 0,
                "score %d%%, the fact alone %d%% right pairs on %d coins, range of the difference %s points" % (round(100 * row["score_same_coins"]), round(100 * row["alone"]), row["n"], "%+d to %+d" % tuple(round(100 * v) for v in row["gap_range"]) if row["gap_range"] else "not known"))
    share = lambda R: (sum(r["died"] for r in R) / len(R)) if R else None
    inside, weight = 0.0, 0
    for c in sorted({r["chain"] for r in rows}):
        R = [r for r in rows if r["chain"] == c]
        w = sum(r["died"] for r in R) * sum(not r["died"] for r in R)
        if w:
            inside, weight = inside + w * sc(R), weight + w
        out.setdefault("chains", []).append(dict(chain=c, n=len(R), died=round(share(R), 3), right_pairs=None if not w else round(sc(R), 3)))
    if weight:
        add("chain", "Still works inside one chain (else it only knows which chain is worse)", inside / weight > 0.55, "%d%% right pairs when only coins of the same chain are compared" % round(100 * inside / weight))
    hot, cold = [r for r in rows if r["score"] >= flag], [r for r in rows if r["score"] < flag]
    if hot and cold and pool:
        L = sorted((r for r in rows if r["facts"].get("liq_usd") is not None), key=lambda r: r["facts"]["liq_usd"])
        a, b2 = L[:len(hot)], L[len(hot):]
        g1, g2 = share(hot) - share(cold), share(a) - share(b2) if a and b2 else None
        if g2 is not None:
            add("same_count", "Flagging as many coins by smallest pool would do worse", g1 > g2, "flagged by score: %d%% died against %d%%; the %d smallest pools: %d%% against %d%%" % (round(100 * share(hot)), round(100 * share(cold)), len(a), round(100 * share(a)), round(100 * share(b2))))
    unk = [dict(r, died=True) if r["state"] == "unknown" else r for r in every]
    v = sc(unk)
    add("unknown", "Still better than a toss when every unread coin counts as dead", v and v > 0.5, "%d unread coins, %d%% right pairs" % (len(every) - len(rows), round(100 * (v or 0))))
    bad = [c["check"] for c in out["checks"] if c["ok"] is False]
    out["verdict"] = "not proven" if not out["enough"] else "killed" if {"alive", "toss"} & set(bad) else "adds nothing over one simple fact" if {"pool", "same_count"} & set(bad) else "survived" if not bad else "weak"
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def main(path=SRC):
    C = read(path)
    out = dict(kind="recorded", source="lane m-safe, memelab/safe/test1_coins.jsonl", rows=[attack(C, s) for s in (3600, 1800)])
    for r in out["rows"]:
        print("after %d minutes: %s (%d coins, %d with an answer, %d died)" % (r["after_s"] // 60, r["verdict"].upper(), r["coins"], r["known"], r["died"]))
        for c in r["checks"]:
            print("  %-3s %s: %s" % ("yes" if c["ok"] else "?" if c["ok"] is None else "NO", c["say"], c["why"]))
        print("  ", r.get("chains"), [(s["fact"], s["alone"]) for s in r.get("simple", [])])
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:2])
