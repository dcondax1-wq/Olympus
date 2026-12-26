"""Cohort `base`: every coin whose first Uniswap pool (v2, v3, v4) opened on Base in random past half hours, then its real pool state at each later moment.

The factories write a line for every pool ever opened, and the public node still answers "what did this pool hold at block N". So nothing is missing because it died.
"""
from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor

from . import net
from .net import BASE as B, many, rpc

V2, V3 = "0x8909dc15e40173ff4699343b6eb8132c65e18ec6", "0x33128a8fc17869897dce68ed026d694621f6fdfd"
V4, VIEW = "0x498581ff718922c3f8e6a244956af099b2652b2b", "0xa3c0c9b65bad0b08107aa264b0f3db444b867a71"
OPENED = {"v2": (V2, "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9"),
          "v3": (V3, "0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118"),
          "v4": (V4, "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438")}
SWAP = {"v2": "0xd78ad95fa46c994b6551d0da85fc275fe613ce37657fb8d5e3d130840159d822", "v3": "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67",
        "v4": "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"}
QUOTES = {"0x" + "0" * 40: ("ETH", 18), "0x4200000000000000000000000000000000000006": ("ETH", 18), "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": ("USDC", 6),
          "0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b": ("VIRTUAL", 18), "0x1111111111166b7fe7bd91427724b487980afc69": ("ZORA", 18)}
KNOWN = set(QUOTES)
RESERVES, SLOT0, LIQ, DEC, BAL = "0x0902f1ac", "0x3850c7bd", "0x1a686502", "0x313ce567", "0x70a08231"
VSLOT0, VLIQ = "0xc815641c", "0xfa6793d5"          # getSlot0(bytes32), getLiquidity(bytes32)
Q96 = 2 ** 96


def words(h):
    h = (h or "0x")[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def addr(w):
    return "0x" + w[-40:].lower()


def parse(kind, x):
    d, t = x["data"][2:], x["topics"]
    r = {"kind": kind, "block": int(x["blockNumber"], 16), "a": addr(t[1]), "b": addr(t[2]), "fee": .003}
    if kind == "v2":
        r["pool"] = addr(d[:64])
    elif kind == "v3":
        r.update(pool=addr(d[64:128]), fee=int(t[3], 16) / 1e6)
    else:
        w = words(x["data"])
        f = w[0]
        r.update(pool=t[1], a=addr(t[2]), b=addr(t[3]), fee=None if f & 0x800000 else f / 1e6, hook=addr(d[128:192]), sqrt0=w[3])
    return r


def split(r):
    """Which side is the money, which is the coin. None when we cannot put dollars on it."""
    if r["a"] in KNOWN and r["b"] in KNOWN:
        return None
    if r["a"] in QUOTES:
        return dict(r, quote=r["a"], token=r["b"], coin_is0=False)
    if r["b"] in QUOTES:
        return dict(r, quote=r["b"], token=r["a"], coin_is0=True)
    return None


def state(r, t, rawa, rawb, bal, dec):
    """Raw chain words -> price, money in the pool, depth, all in USD."""
    s = {"id": "base:" + r["pool"], "t": t, "found": True, "price": None, "liq": None, "fdv": None, "vol_h1": None, "vol_h24": None, "buys_h1": None, "sells_h1": None,
         "source": "chain", "depth": None, "fee": r["fee"]}
    sym, qd = QUOTES[r["quote"]]
    px = 1.0 if sym == "USDC" else net.usd(sym, t)
    if px is None:
        return dict(s, why="no %s price" % sym)
    a, b = words(rawa), words(rawb)
    if r["kind"] == "v2":
        if len(a) < 2:
            return dict(s, why="no answer")
        coin, cash = (a[0], a[1]) if r["coin_is0"] else (a[1], a[0])
        coin, cash = coin / 10 ** dec, cash / 10 ** qd * px
        if not coin or not cash:
            return dict(s, price=0.0, liq=0.0, depth=0.0)
        return dict(s, price=cash / coin, liq=2 * cash, depth=2 * cash)
    if not a or not b or not a[0]:
        return dict(s, why="no answer")
    q, L = a[0] / Q96, b[0]
    if r["kind"] == "v4" and r["fee"] is None and len(a) > 3 and a[3]:
        s["fee"] = a[3] / 1e6                       # a moving fee: what it was at that moment (the hook may add more)
    raw = q * q if r["coin_is0"] else 1 / (q * q)
    price = raw * 10 ** (dec - qd) * px
    if not L:
        return dict(s, price=price, liq=0.0, depth=0.0)
    side = (L * q if r["coin_is0"] else L / q) / 10 ** qd * px
    if r["kind"] == "v3":
        cash = (words(bal) or [0])[0] / 10 ** qd * px
    else:                                          # v4 keeps all pools' cash in one place: ESTIMATE, cash that came in since the opening price
        q0 = r["sqrt0"] / Q96
        cash = side * max(0.0, 1 - (q0 / q if r["coin_is0"] else q / q0))
    return dict(s, price=price, liq=2 * cash, depth=2 * side, liq_note="estimate" if r["kind"] == "v4" else None)


def calls_for(r, block):
    h = hex(block)
    if r["kind"] == "v2":
        return [("eth_call", [{"to": r["pool"], "data": RESERVES}, h])]
    if r["kind"] == "v3":
        return [("eth_call", [{"to": r["pool"], "data": SLOT0}, h]), ("eth_call", [{"to": r["pool"], "data": LIQ}, h]),
                ("eth_call", [{"to": r["quote"], "data": BAL + "0" * 24 + r["pool"][2:]}, h])]
    return [("eth_call", [{"to": VIEW, "data": VSLOT0 + r["pool"][2:]}, h]), ("eth_call", [{"to": VIEW, "data": VLIQ + r["pool"][2:]}, h])]


def early(r, blocks):
    f = {"fromBlock": hex(r["block"]), "toBlock": hex(r["block"] + blocks)}
    f.update({"address": V4, "topics": [SWAP["v4"], r["pool"]]} if r["kind"] == "v4" else {"address": r["pool"], "topics": [SWAP[r["kind"]]]})
    return ("eth_getLogs", [f])


class Clock:
    def __init__(self):
        h = int(rpc(B, "eth_blockNumber", []), 16) - 100
        self.pts = {h: self.time(h)}

    def time(self, n):
        return int(rpc(B, "eth_getBlockByNumber", [hex(n), False])["timestamp"], 16)

    def block(self, t, near=2):
        """Last known block near time t. Walks towards it with the local pace."""
        n0, t0 = min(self.pts.items(), key=lambda p: abs(p[1] - t))
        pace = 0.2
        for _ in range(16):
            if abs(t0 - t) <= near:
                return n0
            n1 = int(n0 + (t - t0) / pace)
            t1 = self.time(n1)
            self.pts[n1] = t1
            if n1 != n0 and t1 != t0:
                pace = min(4.0, max(0.05, (t1 - t0) / (n1 - n0)))
            n0, t0 = n1, t1
        raise net.Down("block search")


def draw(plan, now):
    p = plan["cohorts"]["base"]
    rnd = random.Random(plan["seed"] + 1)
    a, b = p["days_ago"]
    return sorted(int(now - 86400 * rnd.uniform(a, b)) for _ in range(p["moments"]))


def one_moment(plan, m, clock):
    p, grid = plan["cohorts"]["base"], plan["looks_after_birth_s"]
    n0, n1 = clock.block(m), clock.block(m + 60 * p["minutes_per_moment"])
    opened = []
    for kind, (f, topic) in OPENED.items():
        for a in range(n0, n1, 5000):
            opened += [parse(kind, x) for x in rpc(B, "eth_getLogs", [{"address": f, "topics": [topic], "fromBlock": hex(a), "toBlock": hex(min(a + 4999, n1 - 1))}])]
    opened.sort(key=lambda r: r["block"])
    count = {"opened": len(opened)}
    good, seen = [], set()
    for r in opened:
        s = split(r)
        if s and s["token"] not in seen:
            seen.add(s["token"])
            good.append(s)
    count["priced_coins"] = len(good)
    day = clock.block(m - 86400)
    old = many(B, [("eth_getCode", [r["token"], hex(day)]) for r in good])
    good = [r for r, c in zip(good, old) if c in ("0x", None)]
    count["new_coins"] = len(good)
    chosen = random.Random(m).sample(good, min(len(good), p["coins_per_moment"]))
    count["chosen"] = len(chosen)
    if not chosen:
        return [], count
    pace = (clock.pts[n1] - clock.pts[n0]) / (n1 - n0)
    t_birth = [int(clock.pts[n0] + (r["block"] - n0) * pace) for r in chosen]
    late = {g: clock.block(m + g) for g in grid}
    todo, back = [], []
    for i, r in enumerate(chosen):
        todo.append(("eth_call", [{"to": r["token"], "data": DEC}, hex(late[grid[0]] + (r["block"] - n0))]))
        back.append((i, "dec"))
        todo.append(early(r, int(300 / pace)))
        back.append((i, "early"))
        for g in grid:
            blk = late[g] + r["block"] - n0         # same distance after ITS birth, to within seconds
            for j, c in enumerate(calls_for(r, blk)):
                todo.append(c)
                back.append((i, (g, j)))
    got = {}
    for k, v in zip(back, many(B, todo)):
        got[k] = v
    rows = []
    for i, r in enumerate(chosen):
        dec = (words(got[(i, "dec")]) or [18])[0]
        dec = dec if dec < 40 else 18
        looks = [state(r, t_birth[i] + g, got.get((i, (g, 0))), got.get((i, (g, 1))), got.get((i, (g, 2))), dec) for g in grid]
        ev = got[(i, "early")]
        rows.append({"pool": {"id": "base:" + r["pool"], "chain": "base", "address": r["pool"], "token": r["token"], "symbol": None, "dex": "uniswap-" + r["kind"], "created": t_birth[i],
                              "first_seen": t_birth[i], "how": "chain_births", "source": "chain"}, "moment": m, "quote": QUOTES[r["quote"]][0], "hook": r.get("hook"),
                     "looks": looks, "early": None if ev is None else len(ev)})
    return rows, count


def run(plan, now, save, done=(), workers=4):
    clock = Clock()

    def job(m):
        try:
            rows, count = one_moment(plan, m, clock)
        except (net.Down, KeyError, TypeError) as e:
            print("base", m, "not read:", type(e).__name__, str(e)[:100], flush=True)
            return
        save(rows, {"moment": m, **count})
        print("base", m, count, dict(net.calls), flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, [m for m in draw(plan, now) if m not in done]))
