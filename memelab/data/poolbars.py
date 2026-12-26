"""1-minute bars for the first 6 hours of the randomly drawn graduates that had real money in them (GeckoTerminal), so exits can be tested on a fair sample.

Every pool asked for stays in the file, also when no bars came back (`bars: null` = the site did not answer or does not know it). Bars exist only for the
minutes with a trade: a hole means nobody traded. Prices include the pretend cash (see README), so ALSO check there is money in the pool before believing a sale.
"""
from __future__ import annotations

import gzip
import json
import os
import time

from memelab import loader
from memelab.data import net, store
from memelab.data.summary import opening

SPAN = 6 * 3600
URL = "https://api.geckoterminal.com/api/v2/networks/solana/pools/%s/ohlcv/minute?aggregate=1&before_timestamp=%d&limit=370&currency=usd&token=base"


def path():
    return os.path.join(loader.root(), "pool_bars.json.gz")


def load():
    """{pool id: [[t, o, h, l, c, volume USD], ...] oldest first, or None}. t = start of the minute."""
    if not os.path.exists(path()):
        return {}
    with gzip.open(path(), "rt", encoding="utf-8") as f:
        return json.load(f)


def save(d):
    raw = json.dumps(d, separators=(",", ":"), sort_keys=True).encode()
    with open(path() + ".tmp", "wb") as f:
        f.write(gzip.compress(raw, 9, mtime=0))
    os.replace(path() + ".tmp", path())


def run(budget=600):
    end, d, by, n = time.time() + budget, load(), loader.snaps_by_pool(), 0
    todo = [p for p in loader.pools("graduated") if not d.get(p["id"]) and p["created"] + SPAN < time.time() and opening(by.get(p["id"], []), p) == "money"]
    todo.sort(key=lambda p: p["id"] in d)                   # never asked first, unanswered ones again after that
    for p in todo:
        if time.time() > end:
            break
        r = net.fetch(URL % (p["address"], p["created"] + SPAN), tries=3)
        rows = None
        if r and "data" in r:
            rows = sorted([int(x[0])] + [store.sig(v, 5) for v in x[1:6]] for x in r["data"]["attributes"]["ohlcv_list"])
            rows = [x for x in rows if p["created"] - 60 <= x[0] <= p["created"] + SPAN and min(x[1:5]) > 0] or None
        d[p["id"]] = rows
        n += rows is not None
        if n % 10 == 9:
            save(d)
    save(d)
    return n, len(d), sum(v is None for v in d.values())
