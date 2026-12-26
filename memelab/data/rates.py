"""How many coins are launched, and how many ever graduate. Written to store/rates.json."""
from __future__ import annotations

import json
import math
import os
import random
import time

from memelab import loader
from memelab.data import chain, launches


def run(moments=24, days=7):
    """Launch speed at random moments of the last `days` full days (1,000 launch transactions each), times graduates counted from the mover's own list."""
    feed, now, rnd = chain.crawl(days + 1), time.time(), random.Random(1226)
    times, rows = [x[0] for x in feed], []
    d1 = int(now // 86400) * 86400
    d0 = d1 - days * 86400
    for i in range(moments):
        at = d0 + (d1 - d0) * (i + rnd.random()) / moments          # one in every equal slice, so all hours of the day count
        r = chain.sigs(launches.MAKER, launches.mark_book(feed, times, at), 1000, True)
        if r and len(r) > 100:
            span = r[0]["blockTime"] - r[-1]["blockTime"]
            good = sum(not x["err"] for x in r)
            if span > 0:
                rows.append(dict(t=r[0]["blockTime"], per_hour=round(good / span * 3600)))
    ps, drawn = loader.pools("graduated"), json.load(open(os.path.join(chain.cache(), "drawn.json")))
    seen = {}
    for p in ps:
        seen[p["created"] // 86400] = seen.get(p["created"] // 86400, 0) + 1
    ks = [int(k) for k in drawn if d0 <= int(k) * 86400 < d1 and drawn[k] >= 30]
    tried, hit = sum(drawn[str(k)] for k in ks), sum(seen.get(k, 0) for k in ks)
    moves = sum(1 for x in feed if d0 <= x[0] < d1 and not x[2]) / days
    v = [x["per_hour"] for x in rows]
    mean = sum(v) / len(v)
    se = (sum((x - mean) ** 2 for x in v) / (len(v) - 1) / len(v)) ** .5
    share = hit / tried
    out = dict(at=int(now), from_day=time.strftime("%Y-%m-%d", time.gmtime(d0)), to_day=time.strftime("%Y-%m-%d", time.gmtime(d1 - 1)), moments=len(v),
               launches_per_day=round(mean * 24), launches_per_day_low=round((mean - 2 * se) * 24), launches_per_day_high=round((mean + 2 * se) * 24),
               mover_ok_per_day=round(moves), share_that_open_a_pool=round(share, 3), share_n=tried, graduates_per_day=round(moves * share),
               graduates_per_100_launches=round(100 * moves * share / (mean * 24), 2), graduates_se_pct=round(100 * math.sqrt(share * (1 - share) / tried) / share, 1),
               note="estimate from random moments on the public chain: launches = good transactions of pump.fun's mint address, graduates = pools its mover opened", rows=rows)
    with open(os.path.join(loader.root(), "rates.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
    return out
