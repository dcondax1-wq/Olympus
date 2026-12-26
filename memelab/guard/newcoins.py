"""Buying every brand-new coin, attacked. Reads lane m-odds' record of random births (memelab/odds/cohorts/*.jsonl), where dead coins are in.

    python -m memelab.guard.newcoins        # adds the answer to research/memelab/guard_newcoins.json     (MEMELAB_COHORTS = another folder)

$100 into every coin that has $100 or more in its pool at the buy look; sold at a later look; gone or empty = $0; never more out than the cash the pool holds.
A pool that claims over $5 million minutes after birth is a wrong reading (see research/memelab/guard.md) and is left out; how many is shown.
Not in the sums, so the truth is worse: a coin's own sell tax, being traded ahead of, a coin that refuses your sale.
"""
from __future__ import annotations

import collections
import json
import os
import statistics as st

import numpy as np

from memelab import costs, loader
from memelab.guard import house

DIR = os.environ.get("MEMELAB_COHORTS") or os.path.join(house.ROOT, "memelab", "odds", "cohorts")
OUT = os.path.join(house.ROOT, "research", "memelab", "guard_newcoins.json")
FAKE, MIN_MOMENTS, MIN_COINS = 5e6, 20, 50
NAMES = {"costs": "After normal costs", "app": "Bought in a wallet app (0.85% more a side)", "best1": "Without its best coin", "best5": "Without its best 5%",
         "later": "Bought at the next look", "moment": "Without its best moment", "halves": "Both halves of the time", "boot": "Moments reshuffled",
         "copies": "Copies of one coin program counted as one story", "scripted": "Without coins whose trades are one operator's script"}
COPIES = os.path.join(house.ROOT, "research", "memelab", "guard_copies.json")


def read(path):
    with open(path, encoding="utf-8") as f:
        R = [json.loads(x) for x in f if x.strip().endswith("}")]
    R = [r for r in R if r.get("pool") and len(r["looks"]) == 8]
    for s in (s for r in R for s in r["looks"]):
        for k in ("price", "liq", "fee"):
            s.setdefault(k, None)                   # no readable price, or the default fee
    return R


def ready(s):
    return bool(s["price"]) and (s["liq"] or 0) >= loader.DEAD_LIQ and s["liq"] < FAKE


def pnl(a, b, chain, extra=0.0, usd=100.0):
    dead = not b["price"] or (b["liq"] or 0) < loader.DEAD_LIQ
    fee = a["fee"] if a["fee"] is not None else costs.POOL_FEE
    r = costs.pool_round_trip(usd, a.get("depth") or a["liq"], a["price"], 0 if dead else b.get("depth") or b["liq"], 0 if dead else b["price"], fee + extra, chain)
    return max(-usd, min(r["back"], (b["liq"] or 0) / 2) - usd) if r and not dead else -usd


def attack(rows, i, j, chain, seed=7, copies=None):
    """rows = births, i and j = which look we buy and sell at. A look nobody could take (`why`) is left out and counted, then counted as a full loss."""
    band = None
    fake = sum(bool(r["looks"][i]["price"]) and (r["looks"][i]["liq"] or 0) >= FAKE for r in rows)
    E = [r for r in rows if ready(r["looks"][i])]
    unknown = [r for r in E if r["looks"][j].get("why") and r["looks"][j]["price"] is None]
    E = [r for r in E if r not in unknown]
    if not E:
        return dict(n=0, verdict="not proven", attacks=[], fake=fake)
    f = lambda extra=0.0, k=i: np.array([pnl(r["looks"][k], r["looks"][j], chain, extra) if ready(r["looks"][k]) else np.nan for r in E])
    p, mom = f(), np.array([r["moment"] for r in E])
    ks = sorted(set(mom.tolist()))
    out = []

    def add(name, x, tail=""):
        x = float(x)
        out.append(dict(attack=name, name=NAMES[name], state="ok" if x > 0 else "killed", avg=round(x, 2), why="%s$%.2f a coin%s" % ("-" if x < 0 else "+", abs(x), tail)))
    add("costs", p.mean(), ", middle coin %+.2f, %d%% made money" % (st.median(p), round(100 * (p > 0).mean())))
    add("app", f(0.0085).mean())
    s, cut = np.sort(p), max(1, -(-len(p) * 5 // 100))
    if len(p) > cut:
        add("best1", s[:-1].mean())
        add("best5", s[:-cut].mean(), ", %d coins taken out" % cut)
    if i + 1 < j:
        q = f(0.0, i + 1)
        if np.isfinite(q).any():
            add("later", np.nanmean(q), ", %d coins had nothing left to buy" % int(np.isnan(q).sum()))
    if len(ks) > 3:
        add("moment", min(p[mom != k].mean() for k in ks))
        h = ks[len(ks) // 2]
        a, b = p[mom < h].mean(), p[mom >= h].mean()
        add("halves", min(a, b), " in the worse half (older %+.2f, newer %+.2f)" % (a, b))
        S, C = np.array([p[mom == k].sum() for k in ks]), np.array([(mom == k).sum() for k in ks])
        x = np.random.default_rng(seed).integers(0, len(ks), (4000, len(ks)))
        means = S[x].sum(1) / C[x].sum(1)
        band = [round(float(q), 2) for q in np.quantile(means, (0.025, 0.975))]
        add("boot", np.quantile(means, 0.05), " in the 1-in-20 bad case")
    fam = [(copies or {}).get("family", {}).get(r["pool"]["id"]) if "pool" in r else None for r in E]
    if copies and sum(k is not None for k in fam) >= 0.9 * len(E):
        fam = np.array([k or "alone %d" % n for n, k in enumerate(fam)])
        fs, at = np.unique(fam, return_inverse=True)
        S, C = np.bincount(at, p), np.bincount(at)
        x = np.random.default_rng(seed).integers(0, len(fs), (4000, len(fs)))
        add("copies", np.quantile(S[x].sum(1) / C[x].sum(1), 0.05), " in the 1-in-20 bad case, %d programs behind %d coins" % (len(fs), len(p)))
        own = np.array([k not in copies["scripted"] for k in fam])
        if own.any() and not own.all():
            q = np.sort(p[own])
            add("scripted", q[:-max(1, -(-len(q) * 5 // 100))].mean(), " with the best 5%% out too; %d scripted coins left out, the other %d make %+.2f on average, middle %+.2f" % ((~own).sum(), len(q), q.mean(), np.median(q)))
    dead = any(x["state"] == "killed" for x in out)
    return dict(n=len(p), moments=len(ks), unknown=len(unknown), unknown_as_dead=round(float((p.sum() - 100 * len(unknown)) / (len(p) + len(unknown))), 2), fake=fake, avg=round(float(p.mean()), 2),
                median=round(float(np.median(p)), 2), range95=band, made_money=round(float((p > 0).mean()), 3), attacks=out,
                verdict="killed" if dead else "survived" if len(ks) >= MIN_MOMENTS and len(p) >= MIN_COINS and len(out) >= 8 else "not proven")


def from_store(how, wait, fee=house.PUMP):
    """The shared store's own lists in the same shape: [first look, the look `wait` seconds later]. A moment = one UTC hour. Never mix two lists."""
    by, out = loader.snaps_by_pool(), []
    for p in loader.pools(how):
        o = loader.outcome(p["id"], wait, by.get(p["id"], []))
        if not o["first"]:
            continue
        a, b = o["first"], o["last"]
        gone = dict(price=0.0, liq=0.0, fee=fee)
        z = dict(price=None, liq=None, why=o.get("why") or "unknown", fee=fee) if o["state"] == "unknown" else gone if o["state"] == "dead" else dict(price=b["price"], liq=b["liq"], fee=fee)
        out.append(dict(moment=a["t"] // 3600, chain=p["chain"], looks=[dict(price=a["price"], liq=a["liq"], fee=fee), z]))
    return out


LISTS = (("graduated", "Solana coins that sold out their launch, bought 1 minute after"), ("launch_chain", "random Solana launches, bought 1 minute after"),
         ("launch", "Solana's newest list tonight, bought at first sight"), ("new_pools", "newest pools page tonight, bought at first sight"))


def main():
    out = dict(kind="recorded prices, simulated money", by="births drawn at random by lane m-odds", rows=[])
    copies = json.load(open(COPIES, encoding="utf-8")) if os.path.exists(COPIES) else None
    for chain, names, what in (("solana", ("pump",), ""), ("base", ("base",), ""), ("ethereum", ("ethereum", "ethereum2"), ""), ("ethereum", ("ethereum", "ethereum2"), "plain v2 and v3 pools only")):
        R = {}
        for name in names:                          # a coin drawn in both samples counts once
            if os.path.exists(os.path.join(DIR, name + ".jsonl")):
                R = {**{r["pool"]["id"]: r for r in read(os.path.join(DIR, name + ".jsonl"))}, **R}
        R = [r for r in R.values() if not what or r["pool"]["dex"] != "uniswap-v4"]
        for i, j, say in ((0, 2, "bought at 1 minute, sold after 1 hour"), (1, 2, "bought at 5 minutes, sold after 1 hour"), (1, 4, "bought at 5 minutes, sold after 1 day"), (1, 6, "bought at 5 minutes, sold after 7 days")):
            r = attack(R, i, j, chain, copies=copies)
            if r["n"] < 10:
                continue
            out["rows"].append(dict(chain=chain, births=len(R), pools=what or "all", say=(what + ", " if what else "") + say, **r))
            print("%s, %s: %s, %d of %d births could be bought, %d false pools" % (chain, say, r["verdict"].upper(), r["n"], len(R), r["fake"]))
            for x in r["attacks"]:
                print("  %-7s %s: %s" % (x["state"], x["name"], x["why"]))
    for how, what in LISTS:
        for wait, say in ((3600, "sold after 1 hour"), (86400, "sold after 1 day")):
            for chain in sorted({p["chain"] for p in loader.pools(how)}):
                R = [r for r in from_store(how, wait) if r["chain"] == chain]
                r = attack(R, 0, 1, chain) if R else dict(n=0)
                if r["n"] < 10:
                    continue
                out["rows"].append(dict(chain=chain, list=how, births=sum(p["how"] == how and p["chain"] == chain for p in loader.pools()), say=what + ", " + say, **r))
                print("%s %s, %s: %s, %d bought of %d seen, %d unknown, average %+.2f, middle %+.2f" % (chain, how, say, r["verdict"].upper(), r["n"], out["rows"][-1]["births"], r["unknown"], r["avg"], r["median"]))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
