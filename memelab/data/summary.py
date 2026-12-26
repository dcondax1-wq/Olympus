"""Coverage: how many coins each list holds, how many had real money in them, and how many looks came back. Written to store/summary.json so no lane has to guess."""
from __future__ import annotations

import json
import os
import time

from memelab import costs, loader

HORIZONS = {"1h": 3600, "6h": 21600, "1d": 86400, "3d": 3 * 86400, "7d": 7 * 86400}


def med(v):
    v = sorted(v)
    return None if not v else v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


def opening(looks, p):
    """What the first look said: money (100 USD or more in it), tiny, gone, other_coin (no USD value) or not_looked."""
    if not looks:
        return "not_looked"
    f = looks[0]
    if p["how"] in ("graduated", "launch_chain", "base_v2_chain") and f["t"] > p["first_seen"] + 60:
        return "not_looked"                                 # the 1-minute look is missing: a later one is not the same thing
    if not f["found"]:
        return "gone"
    if f["price"] is None or f["liq"] is None:
        return "no_value"
    return "money" if f["liq"] >= loader.DEAD_LIQ else "tiny"


def famous(wait=7):
    """100 USD into every listed meme `wait` days after its first day here, held to its last bar, costs in, beside bitcoin over the same days. A survivor list: life was worse."""
    btc, rows = {b[0]: b[4] for b in loader.bars("BTC")}, []
    for sym, v in loader.listed().items():
        b = loader.bars(sym)
        if v["kind"] == "meme" and len(b) > wait and b[wait][0] in btc and b[-1][0] in btc:
            rows.append((costs.listed_round_trip(100, b[wait][4], b[-1][4])["back"], costs.listed_round_trip(100, btc[b[wait][0]], btc[b[-1][0]])["back"], sym))
    if not rows:
        return None
    rows.sort()
    v, hi = [r[0] for r in rows], [x["from_high"] for x in loader.listed().values() if x["kind"] == "meme"]
    return dict(n=len(v), usd100_median=round(med(v), 2), usd100_mean=round(sum(v) / len(v), 2), usd100_mean_without_best=round(sum(v[:-1]) / (len(v) - 1), 2),
                ended_ahead=sum(x > 100 for x in v), beat_bitcoin=sum(r[0] > r[1] for r in rows), bitcoin_median=round(med([r[1] for r in rows]), 2), best=rows[-1][2],
                median_from_high=round(med(hi), 4), down_95_or_more=sum(x <= -0.95 for x in hi), down_80_or_more=sum(x <= -0.80 for x in hi),
                note="tested on recorded prices; coins findable in Dec 2026, so it leans to coins that got famous; first day = first day at the source, not the launch")


def run():
    by, now, out = loader.snaps_by_pool(), time.time(), {}
    groups = {}
    for p in loader.pools():                                # FluxBeam pools nearly all end at the same liquidity (cause not checked): shown on their own
        groups.setdefault(p["how"] + ("_fluxbeam" if p["how"] == "launch" and p["dex"] == "fluxbeam" else ""), []).append(p)
    for how, ps in sorted(groups.items()):
        c, res = {}, {}
        for p in ps:
            k = opening(by.get(p["id"], []), p)
            c[k] = c.get(k, 0) + 1
        good = [p for p in ps if opening(by.get(p["id"], []), p) == "money"]
        for name, h in HORIZONS.items():
            old = [p for p in good if by[p["id"]][0]["t"] + h * (1 + loader.SLACK) < now or loader.outcome(p["id"], h, by[p["id"]])["last"]]      # its window is over, or it was looked at
            o = [loader.outcome(p["id"], h, by[p["id"]]) for p in old]
            if not o:
                continue
            known, st = [x for x in o if x["state"] != "unknown"], {}
            for x in o:
                st[x["state"]] = st.get(x["state"], 0) + 1
            back = []
            for x in known:
                r = costs.pool_round_trip(100, x["first"]["liq"], x["first"]["price"], x["last"]["liq"], x["last"]["price"], chain=x["id"].split(":")[0])
                if r:
                    back.append(r["back"])
            res[name] = dict(n=len(o), states=st, median_price_x=None if not known else round(med([x["x"] for x in known]), 4), n_costed=len(back),
                             usd100_median=None if not back else round(med(back), 2), usd100_mean=None if not back else round(sum(back) / len(back), 2),
                             usd100_mean_without_best=None if len(back) < 2 else round((sum(back) - max(back)) / (len(back) - 1), 2),
                             ended_ahead=sum(b > 100 for b in back))
        out[how] = dict(pools=len(ps), first_look=c, after=res)
    path, fam = os.path.join(loader.root(), "summary.json"), famous()
    if fam is None and os.path.exists(path):                # a fresh copy has no price bars: keep the last famous-coin numbers
        with open(path, encoding="utf-8") as f:
            fam = json.load(f).get("famous")
    d = dict(at=int(now), note="Only coins with 100 USD or more in the pool at the first look are followed. usd100 = what 100 USD became after costs (memelab/costs.py). "
             "The lists are different samples: never add them together.", lists=out, famous=fam)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
    return d
