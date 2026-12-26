"""python -m memelab.odds.check base|ethereum [n] : a second opinion. Asks Uniswap's own quote contract, at the same old blocks, what $100 bought and what those coins sold for,
and compares with our sums. Only v4 pools (that is where our depth is an estimate). A quote is a question, not a trade."""
from __future__ import annotations

import json
import os
import random
import sys

from . import base, collect, net, stats
from .base import words

QUOTER = {"base": "0x0d5e0f971ed27fbff6c2837bf31316121532048d", "ethereum": "0x52f0e24d1c21c8a0cb1e5a5dd6198556bd9e1203"}
ASK = "0xaa9d21cb"                                 # quoteExactInputSingle(((address,address,uint24,int24,address),bool,uint128,bytes))


def pad(n):
    return "%064x" % (n % (1 << 256))


def ask(key, zero_for_one, amount):
    return ASK + pad(32) + key + pad(int(zero_for_one)) + pad(amount) + pad(256) + pad(0)


def quote(chain, block, key, z, amount):
    if not amount or amount >= 1 << 127:
        return None
    r = net.many(base.N["state"], [("eth_call", [{"to": QUOTER[chain], "data": ask(key, z, amount)}, hex(block)])])[0]
    w = words(r)
    return w[0] if w else None


def main(chain, n=40):
    base.use(chain)
    with open(os.path.join(collect.HERE, "plan.json"), encoding="utf-8") as f:
        grid = json.load(f)["looks_after_birth_s"]
    rows = [r for r in collect.read(chain) if r["pool"]["dex"] == "uniswap-v4" and (r["looks"][1]["liq"] or 0) >= 100]
    random.Random(3).shuffle(rows)
    clock, out = base.Clock(), []
    for r in rows:
        if len(out) >= n:
            break
        try:
            t0 = r["pool"]["created"]
            b0 = clock.block(t0)
            log = []
            for a in range(b0 - 98, b0 + 99, 98):
                log = log or net.rpc(base.N["logs"], "eth_getLogs", [{"address": base.N["v4"], "topics": [base.T4, r["pool"]["address"]], "fromBlock": hex(a), "toBlock": hex(a + 97)}])
            if not log:
                continue
            x = log[0]
            w = words(x["data"])
            key = x["topics"][2][2:] + x["topics"][3][2:] + pad(w[0]) + pad(w[1]) + pad(w[2])
            p = base.split(base.parse("v4", x))
            sym, qd = base.QUOTES[p["quote"]]
            in0 = not p["coin_is0"]                 # money in: is the money currency0?
            blk = [clock.block(t0 + g) for g in grid]
            px = [1.0 if sym == "USDC" else net.usd(sym, t0 + g) for g in grid]
            got = quote(chain, blk[1], key, in0, int(100 / px[1] * 10 ** qd))
            row = {"id": r["pool"]["id"], "buy_works": bool(got), "sells": []}
            for i, g in ((2, "1h"), (4, "1d"), (6, "7d")):
                s = r["looks"][i]
                model = stats.payout(100, r["looks"][1], s, "none")
                back = quote(chain, blk[i], key, not in0, got) if got else None
                row["sells"].append([g, None if model is None else round(model, 2), round((back or 0) / 10 ** qd * px[i], 2), round(s["depth"] or 0)])
            out.append(row)
            print(json.dumps(row), flush=True)
        except (net.Down, TypeError, IndexError) as e:
            print("skip", type(e).__name__, str(e)[:80])
    with open(os.path.join(collect.DIR, "check_%s.json" % chain), "w") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40)
