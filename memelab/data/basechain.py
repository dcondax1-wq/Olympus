"""New Uniswap v2 pairs on Base, drawn at random from the chain: the same question as chain.py on a second network.

The factory logs every pair it opens, so nothing can be missing. We open random slices of the last days, take every pair in them, and read each pair's own reserves
as they stood 1 minute, 1 hour, 6 hours, 1, 3 and 7 days later (the node keeps all history). Only v2 pairs against ETH or USDC: most Base launches use other pool
types, so say "new Uniswap v2 pairs on Base", never "all new coins on Base". A sell tax or a blocked sale does NOT show in reserves: real results are worse or equal.
"""
from __future__ import annotations

import random
import time
from concurrent.futures import ThreadPoolExecutor

from memelab import loader
from memelab.data import chain, net, store

URL = "https://base-rpc.publicnode.com"
FACTORY = "0x8909Dc15e40173Ff4699343b6eB8132c65e18eC6"
OPENED = "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9"
WETH, USDC = "0x4200000000000000000000000000000000000006", "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
HOW, SRC = "base_v2_chain", "base-chain"
AFTER = [0, 3600, 86400, 7 * 86400, 6 * 3600, 3 * 86400]
SLICE = 1500                                                # blocks, 5 minutes


def call(to, data, block="latest"):
    ok, r = net.rpc(URL, "eth_call", [{"to": to, "data": data}, block])
    return bytes.fromhex(r[2:]) if ok and isinstance(r, str) else None


class Clock:
    """Base makes a block every 0.2 seconds sharp; checked against two real blocks every time."""
    def __init__(self):
        self.h = int(net.rpc(URL, "eth_blockNumber", [])[1], 16)
        self.t = self.stamp(self.h)
        back = self.stamp(self.h - 3000000)
        self.s = (self.t - back) / 3000000

    def stamp(self, n):
        return int(net.rpc(URL, "eth_getBlockByNumber", [hex(n), False])[1]["timestamp"], 16)

    def block(self, t):
        return int(self.h - (self.t - t) / self.s)

    def time(self, n):
        return int(self.t - (self.h - n) * self.s)


def text(b):
    try:
        n = int.from_bytes(b[32:64], "big")
        return b[64:64 + n].decode("utf-8", "replace") if len(b) >= 64 and n < 200 else b[:32].rstrip(b"\0").decode("utf-8", "replace")
    except (ValueError, TypeError):
        return None


def sample(per_day=40, days=10, seed=1, workers=6, budget=300):
    end, ck, new, today = time.time() + budget, Clock(), 0, int(time.time() // 86400)
    have = {}
    for p in loader.pools(HOW):
        have[p["created"] // 86400] = have.get(p["created"] // 86400, 0) + 1
    for day in range(today - days, today):
        rnd = random.Random(day * 1000 + seed)
        while have.get(day, 0) < per_day and time.time() < end:
            b = ck.block(day * 86400 + rnd.random() * (86400 - SLICE * ck.s))
            ok, r = net.rpc(URL, "eth_getLogs", [{"address": FACTORY, "topics": [OPENED], "fromBlock": hex(b), "toBlock": hex(b + SLICE - 1)}])
            rows = []
            for x in r if ok else []:
                a, c = ["0x" + z[26:] for z in x["topics"][1:3]]
                q = next((z for z in (a, c) if z in (WETH, USDC)), None)
                if q and not (a in (WETH, USDC) and c in (WETH, USDC)):
                    rows.append(("0x" + x["data"][26:66], c if q == a else a, ck.time(int(x["blockNumber"], 16))))
            with ThreadPoolExecutor(workers) as ex:
                names = list(ex.map(lambda z: call(z[1], "0x95d89b41"), rows))
            n = len(store.add_pools([store.pool("base", p, tok, text(s) if s else None, "uniswap_v2", t, t + 60, HOW, SRC) for (p, tok, t), s in zip(rows, names)]))
            have[day] = have.get(day, 0) + n                 # a slice is taken whole or not at all, so nobody picks
            new += n
    return new


def look(p, at, ck, eth, info):
    t0, dec, q = info
    r = call(p["address"], "0x0902f1ac", hex(ck.block(at)))
    if r is None or len(r) < 64 or dec is None:
        return None
    a, b = int.from_bytes(r[:32], "big"), int.from_bytes(r[32:64], "big")
    coins, cash = ((b, a) if t0 == q else (a, b))
    coins, cash = coins / 10 ** dec, cash / (1e18 if q == WETH else 1e6)
    px = eth.at(at) if q == WETH else 1.0
    return store.snap(p["id"], at, True, cash / coins * px if coins else 0.0, 2 * cash * px, source=SRC)


def looks(workers=6, budget=300):
    end, ps, by, n, miss = time.time() + budget, loader.pools(HOW), loader.snaps_by_pool(), 0, 0
    if not ps:
        return 0, 0
    ck, now, info = Clock(), time.time(), {}
    eth = chain.Sol(min(p["created"] for p in ps) - 3600, now, "ETHUSDT")

    def about(p):
        if p["id"] not in info:
            t0, d = call(p["address"], "0x0dfe1681"), call(p["token"], "0x313ce567")
            t0 = "0x" + t0[-20:].hex() if t0 else None
            t1 = call(p["address"], "0xd21220a7") if t0 == p["token"] else None
            q = t0 if t0 != p["token"] else "0x" + t1[-20:].hex() if t1 else None
            info[p["id"]] = (t0, int.from_bytes(d[:32], "big") if d and int.from_bytes(d[:32], "big") < 40 else None, q)
        return info[p["id"]]

    def go(z):
        p, a = z
        return None if time.time() > end else look(p, p["first_seen"] + a, ck, eth, about(p))
    for a in AFTER:
        todo = [(p, a) for p in ps if p["first_seen"] + a < now - 60 and not any(p["first_seen"] + a <= s["t"] <= p["first_seen"] + a * (1 + loader.SLACK) for s in by.get(p["id"], []))]
        random.Random(a).shuffle(todo)
        with ThreadPoolExecutor(workers) as ex:
            for i in range(0, len(todo), 30):
                got = [s for s in ex.map(go, todo[i:i + 30]) if s]
                store.add_snaps(got)
                n, miss = n + len(got), miss + len(todo[i:i + 30]) - len(got)
                if time.time() > end:
                    return n, miss
    return n, miss
