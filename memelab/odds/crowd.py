"""python -m memelab.odds.crowd ethereum ethereum2 : who bought in the first hour? The same wallets buying coin after coin is one operator's script, not a crowd.
Saves, per v2 / v3 coin that could be bought at 1 minute, the first 8 signs of each buyer (enough to compare, not to look anybody up)."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from . import base, collect, net
from .base import addr, words


def buyers(r, clock):
    pool, token, kind = r["pool"]["address"], r["pool"]["token"], r["pool"]["dex"][-2:]
    quote = next(k for k, v in base.QUOTES.items() if v[0] == r["quote"] and k != base.ZERO)
    # token order in the pool is address order; the money side may be one of several dollar coins, all of them handled by sign for v3 and by "coin came out" for v2
    b0 = clock.block(r["pool"]["created"])
    seen, n = {}, 0
    for a in range(b0 - 3, b0 + 300, 99):
        for x in net.rpc(base.N["logs"], "eth_getLogs", [{"address": pool, "topics": [base.SWAP[kind]], "fromBlock": hex(a), "toBlock": hex(a + 98)}]):
            w = words(x["data"])
            coin0 = int(token, 16) < int(quote, 16)
            out = (w[2] if coin0 else w[3]) if kind == "v2" else (w[0] if coin0 else w[1]) >> 255
            if out:
                n += 1
                seen[addr(x["topics"][2])[2:10]] = 1
    return {"buys": n, "wallets": list(seen)}


def same_hands(books, need=10, part=.5):
    """Coins where at least half of 10 or more buyers also bought another coin of the samples: one operator walking from coin to coin."""
    count = {}
    for b in books.values():
        for w in b["wallets"]:
            count[w] = count.get(w, 0) + 1
    common = len(books) * .5                        # a wallet in half of all coins is a shared doorway (a router), not a hand
    out = set()
    for i, b in books.items():
        ws = [w for w in b["wallets"] if count[w] <= max(3, common)]
        if len(ws) >= need and sum(count[w] > 1 for w in ws) >= part * len(ws):
            out.add(i)
    return out


def main(names):
    for name in names:
        base.use(name)
        clock = base.Clock()
        rows = [r for r in collect.read(name) if r["pool"]["dex"] != "uniswap-v4" and (r["looks"][0]["liq"] or 0) >= 100]
        for r in rows:
            clock.block(r["pool"]["created"])

        def job(r):
            try:
                return r["pool"]["id"], buyers(r, clock)
            except net.Down as e:
                print("skip", e)
                return None
        with ThreadPoolExecutor(6) as ex:
            got = dict(x for x in ex.map(job, rows) if x)
        with open(os.path.join(collect.DIR, "crowd_%s.json" % name), "w") as f:
            json.dump(got, f, separators=(",", ":"))
        print(name, len(got), "of", len(rows), net.calls, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
