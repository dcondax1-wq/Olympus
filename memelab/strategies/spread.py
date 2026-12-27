"""python -m memelab.strategies.spread : what $100 in and straight out costs on Kraken's order books right now, small memes (exchange fee NOT included). -> spread.json
One look at one moment on a holiday Saturday. It is not used in any result, it says how kind the 0.1% a side in the cost model is."""
from __future__ import annotations

import json
import os
import statistics as st
import time

from . import fetch
from .engine import HERE


def eat(levels, usd=None, coins=None):
    """Walk the book: coins for `usd`, or usd for `coins`. None = not deep enough."""
    got = 0.0
    for p, v, *_ in levels:
        p, v = float(p), float(v)
        if usd is not None:
            take = min(v, usd / p)
            got, usd = got + take, usd - take * p
            if usd <= 1e-9:
                return got
        else:
            take = min(v, coins)
            got, coins = got + take * p, coins - take
            if coins <= 1e-12:
                return got
    return None


def main():
    rows = []
    for c in json.load(open(os.path.join(HERE, "universe.json"), encoding="utf-8"))["coins"]:
        if c["source"] != "kraken" or c["coin"] in json.load(open(os.path.join(HERE, "universe.json"), encoding="utf-8"))["left_exchange"]["coins"]:
            continue
        r = json.loads(fetch.get("https://api.kraken.com/0/public/Depth?pair=%s&count=100" % c["pair"]))
        time.sleep(1.1)
        if r["error"]:
            continue
        b = next(iter(r["result"].values()))
        n = eat(b["asks"], usd=100.0)
        back = eat(b["bids"], coins=n) if n else None
        rows.append(dict(coin=c["coin"], cost=None if back is None else round(100 - back, 2)))
    got = sorted(r["cost"] for r in rows if r["cost"] is not None)
    out = dict(at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), n=len(rows), too_thin=sum(r["cost"] is None for r in rows), middle=round(st.median(got), 2), low=got[0], high=got[-1], charged=0.20, rows=rows)
    json.dump(out, open(os.path.join(HERE, "spread.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "rows"})


if __name__ == "__main__":
    main()
