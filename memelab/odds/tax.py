"""python -m memelab.odds.tax ethereum ethereum2 : could you really have sold? For every v2 / v3 coin that still paid something 1 hour later, ask the old state of the chain:
"if this holder had moved their coins into the pool at that block, how many would have arrived?" None = blocked, fewer = a tax. Same for the way in.

Only a question to a node about the past (eth_call with a pretend program at the holder's address). Nothing is sent, nothing is signed, no account is used.
"""
from __future__ import annotations

import json
import os
import sys

from memelab import costs

from . import base, collect, net, stats
from .base import addr, words

# pretend program: note the balance of B, move `amount` of the token to B, note it again, give back (arrived, balance after, did it work). Input: token, B, amount.
_BAL = "6370a0823160e01b600052602035600452" + "602061%s60246000600035" + "5afa50"
PROGRAM = ("0x" + _BAL % "0100" + "63a9059cbb60e01b600052602035600452604035602452" + "60006000604460006000600035" + "5af1610140526000610160" + "52" + _BAL % "0120"
           + "61010051610120510361010052" + "60606101" + "00f3")
FRESH = "0x00000000000000000000000000000000c0ffee01"


def ask(token, holder, to, amount, block):
    data = "0x" + "%064x%064x%064x" % (int(token, 16), int(to, 16), amount)
    return ("eth_call", [{"from": holder, "to": holder, "data": data, "gas": hex(5_000_000)}, hex(block), {holder: {"code": PROGRAM}}])


# pretend program at the pool: hand coins to a brand new wallet, which then sends them straight back. The stranger's round trip. Input: token, wallet, amount out, amount back.
STRANGER = ("0x63a9059cbb60e01b600052602035600452604035602452" + "60006000604460006000600035" + "5af150" + "600035600052" + "30602052" + "606035604052" + "6060610100606060006000602035" + "5af150" + "6060610100f3")


def ask_stranger(token, pool, out, back, block):
    data = "0x" + "%064x%064x%064x%064x" % (int(token, 16), int(FRESH, 16), out, back)
    return ("eth_call", [{"from": pool, "to": pool, "data": data, "gas": hex(8_000_000)}, hex(block), {pool: {"code": STRANGER}, FRESH: {"code": PROGRAM}}])


def arrived(raw, amount):
    w = words(raw)
    return None if len(w) < 3 or not amount else min(1.0, w[0] / amount) if w[0] < 1 << 255 else 0.0


def one(r, clock, hour):
    kind, pool, token = r["pool"]["dex"][-2:], r["pool"]["address"], r["pool"]["token"]
    t0 = r["pool"]["created"]
    b0, b1 = clock.block(t0 + 60), clock.block(t0 + hour)
    first, last = r["looks"][0], r["looks"][2]
    dec = (words(net.many(base.N["state"], [("eth_call", [{"to": token, "data": base.DEC}, hex(b1)])])[0]) or [18])[0]
    coins = costs.buy(100 - costs.network("ethereum"), first["depth"], first["price"], first["fee"] or 0)
    amount = int(coins * 10 ** dec)
    logs = []
    for a in range(b0 - 10, b1 + 1, 99):
        logs += net.rpc(base.N["logs"], "eth_getLogs", [{"address": pool, "topics": [base.SWAP[kind]], "fromBlock": hex(a), "toBlock": hex(min(a + 98, b1))}])
    seen = []
    for x in reversed(logs):                        # the people who bought last are the likeliest to be plain buyers, not the maker's friends
        who = addr(x["topics"][2])
        if who not in seen and who != pool:
            seen.append(who)
    seen = seen[:12]
    bal = [(words(v) or [0])[0] for v in net.many(base.N["state"], [("eth_call", [{"to": token, "data": base.BAL + "0" * 24 + w[2:]}, hex(b1)]) for w in seen], base.N["batch"])] if seen else []
    own = [(w, b) for w, b in zip(seen, bal) if b > 0][:4]
    q = [ask(token, w, pool, min(b, amount), b1) for w, b in own]
    out = [arrived(v, min(b, amount)) for v, (w, b) in zip(net.many(base.N["state"], q, 4), own)] if q else []
    way_in = arrived(net.many(base.N["state"], [ask(token, pool, FRESH, amount, b0)])[0], amount)
    in1 = arrived(net.many(base.N["state"], [ask(token, pool, FRESH, amount, b1)])[0], amount)
    back = int(amount * in1 * .999) if in1 else 0
    new = arrived(net.many(base.N["state"], [ask_stranger(token, pool, amount, back, b1)])[0], back) if back else None
    return {"stranger": new, "in_1h": in1, "id": r["pool"]["id"], "moment": r["moment"], "kind": kind, "token": token, "holders": len(own), "swaps": len(logs), "out": out, "in": way_in}


def main(names):
    hour = 3900
    for name in names:
        base.use(name)
        clock, p = base.Clock(), os.path.join(collect.DIR, "tax_%s.jsonl" % name)
        done = set()
        if os.path.exists(p):
            with open(p) as f:
                done = {json.loads(x)["id"] for x in f}
        for r in collect.read(name):
            u = {"id": r["pool"]["id"], "chain": "ethereum", "moment": r["moment"], "looks": r["looks"], "ages": [60, 300, 3900, 7500, 90300, 176700, 608700, 695100]}
            if r["pool"]["dex"] not in ("uniswap-v2", "uniswap-v3") or u["id"] in done:
                continue
            x = stats.one(u, 60, 3600)
            if not x["buyable"] or x["state"] in ("dead", "unknown"):
                continue
            try:
                got = one(r, clock, hour)
            except (net.Down, TypeError, IndexError, ValueError) as e:
                got = {"id": u["id"], "moment": r["moment"], "why": "%s %s" % (type(e).__name__, str(e)[:80])}
            got["back_before_tax"] = round(x["back"][100], 2)
            with open(p, "a") as f:
                f.write(json.dumps(got) + "\n")
            print(json.dumps(got), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
