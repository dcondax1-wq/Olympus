"""Cohort `pump`: every coin born on Solana's biggest launch site at random past moments, then what the chain says it was worth later. Looks only.

The launch site stamps one fixed address on every birth, so that address's history IS the birth list, dead coins included. A coin's later price is read from the
last trade on or before each look time: the trade record carries the exact pool state. After a coin "graduates" its new pool's own balances are read instead.
"""
from __future__ import annotations

import base64
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import net
from .net import SOLANA as S, rpc

PROGRAM = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
BIRTHS = "TSLvdd1pWpHVjahSpsvCXUbgwsL3JAcvokwaKt1eokM"
TRADE = bytes.fromhex("bddb7fd34ee661ee")
BORN = bytes.fromhex("1b72a94ddeeb6376")
MOVED = bytes.fromhex("bde95db95c94ea94")
WSOL = "So11111111111111111111111111111111111111112"
A58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58(b):
    n, s = int.from_bytes(b, "big"), ""
    while n:
        n, r = divmod(n, 58)
        s = A58[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + s


def _u(b, i):
    return int.from_bytes(b[i:i + 8], "little")


def read_trade(b):
    """One trade record -> pool state right after it. Sizes in SOL and whole coins."""
    if b[:8] != TRADE or len(b) < 217:
        return None
    return {"mint": b58(b[8:40]), "sol": _u(b, 40) / 1e9, "t": _u(b, 89), "vsol": _u(b, 97) / 1e9, "vtok": _u(b, 105) / 1e6, "rsol": _u(b, 113) / 1e9,
            "fee": (_u(b, 161) + _u(b, 209)) / 1e4}


def events(tx):
    for line in (tx.get("meta") or {}).get("logMessages") or []:
        if line.startswith("Program data: "):
            try:
                yield base64.b64decode(line[14:])
            except ValueError:
                continue


def get_tx(sig):
    for k in range(4):
        try:
            tx = rpc(S, "getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "finalized"}])
            if tx and tx.get("meta"):
                return tx
        except net.Down as e:
            if "storage" not in str(e):             # the old records' store is slow and says so: ask again
                raise
        time.sleep(3 * k)
    raise net.Down("no record")


def pretend(pool):
    """Newer pools of this site count some SOL in their price that is not in the pool (found by m-data). It moves the price, but can never be paid out."""
    d = rpc(S, "getMultipleAccounts", [[pool], {"encoding": "base64"}])["value"][0]
    b = base64.b64decode(d["data"][0]) if d else b""
    return max(0, int.from_bytes(b[245:261], "little", signed=True)) / 1e9 if len(b) >= 261 else 0.0


def sigs(addr, before=None, limit=1000):
    o = {"limit": limit}
    if before:
        o["before"] = before
    return rpc(S, "getSignaturesForAddress", [addr, o])


class Clock:
    """time -> slot, by walking towards it; keeps what it learned."""

    def __init__(self):
        s = rpc(S, "getSlot", [{"commitment": "finalized"}]) - 50
        self.pts = {s: self.time(s)}
        self.anchors, self.lock = {}, threading.Lock()

    def time(self, slot):
        for k in range(12):
            try:
                t = rpc(S, "getBlockTime", [slot + k])
                if t:
                    return t
            except net.Down:
                continue
        raise net.Down("no block time")

    def slot(self, t, near=40):
        s0, t0 = min(self.pts.items(), key=lambda p: abs(p[1] - t))
        rate = 0.25
        for _ in range(12):
            if abs(t0 - t) <= near:
                return s0
            s1 = int(s0 + (t - t0) / rate)
            t1 = self.time(s1)
            self.pts[s1] = t1
            if s1 != s0 and t1 != t0:
                rate = min(1.0, max(0.1, (t1 - t0) / (s1 - s0)))
            s0, t0 = s1, t1
        raise net.Down("slot search")

    def anchor(self, t):
        """Any transaction from a block at time t or a little later: `everything before this` is then a clean cut."""
        with self.lock:
            return self._anchor(t)

    def _anchor(self, t):
        if t not in self.anchors:
            s = self.slot(t + 45)
            for k in range(12):
                try:
                    b = rpc(S, "getBlock", [s + k, {"transactionDetails": "signatures", "maxSupportedTransactionVersion": 1, "rewards": False}])
                    if b and b.get("signatures"):
                        self.anchors[t] = b["signatures"][0]
                        break
                except net.Down:
                    continue
            else:
                raise net.Down("no anchor")
        return self.anchors[t]


def birth(sig):
    tx = get_tx(sig)
    lists = [tx["transaction"]["message"]["instructions"]] + [x["instructions"] for x in (tx["meta"].get("innerInstructions") or [])]
    for ins in lists:
        for i in ins:
            a = i.get("accounts") or []
            if i.get("programId") == PROGRAM and len(a) > 7 and a[1] == BIRTHS:
                money = "SOL"                       # a few are paid for in some other coin: say so, put no dollars on them
                for b in events(tx):
                    if b[:8] == BORN and len(b) > 200:
                        q = b58(b[-49:-17])
                        money = "SOL" if not any(b[-49:-17]) or q == WSOL else q
                return {"mint": a[0], "curve": a[2], "born": tx["blockTime"], "sig": sig, "money": money}
    return None


def curve_state(c, hist, t, cache):
    """Last trade at or before t. -> state dict, ('moved', pool) or None (no trade yet)."""
    n = 0
    for x in hist:
        if x["blockTime"] > t or x["err"]:
            continue
        n += 1
        if n > 12:
            raise net.Down("12 records and no trade")
        if x["signature"] not in cache:
            tx = get_tx(x["signature"])
            got = None
            for b in events(tx):
                if b[:8] == MOVED and len(b) >= 168 and b58(b[40:72]) == c["mint"]:
                    got = ("moved", b58(b[136:168]))
                    break
                e = read_trade(b)
                if e and e["mint"] == c["mint"]:
                    got = e
            cache[x["signature"]] = got
        if cache[x["signature"]]:
            return cache[x["signature"]]
    return None


def pool_state(pool, mint, clock, t):
    """A graduated coin: what the new pool held after its last transaction at or before t."""
    tried = 0
    for x in sigs(pool, clock.anchor(t), 1000):
        if x["blockTime"] > t or x["err"]:
            continue
        tried += 1
        if tried > 6:
            break
        m = get_tx(x["signature"])["meta"]
        have = {b["mint"]: float(b["uiTokenAmount"]["uiAmountString"]) for b in m.get("postTokenBalances") or [] if b.get("owner") == pool}
        if mint in have and WSOL in have:
            return {"sol": have[WSOL], "tok": have[mint], "t": x["blockTime"]}
    return None


def look(c, t, hist, cache, clock):
    s = {"id": "solana:" + c["curve"], "t": t, "found": True, "price": None, "liq": None, "fdv": None, "vol_h1": None, "vol_h24": None, "buys_h1": None, "sells_h1": None,
         "source": "chain", "depth": None, "fee": None}
    if c["money"] != "SOL":
        return dict(s, why="not paid in SOL")
    px = net.usd("SOL", t)
    if px is None:
        return dict(s, why="no SOL price")
    st = curve_state(c, hist, t, cache)
    if st is None:                                  # born and never traded: the site's fixed opening state
        return dict(s, price=30 / 1.073e9 * px, liq=0.0, depth=60 * px, fee=0.0125, last=c["born"])
    if isinstance(st, tuple):
        p = pool_state(st[1], c["mint"], clock, t)
        if p is None:
            return dict(s, why="graduated, pool not readable")
        if not p["tok"] or not p["sol"]:
            return dict(s, price=0.0, liq=0.0, depth=0.0, grad=True)
        key = "pretend " + st[1]
        if key not in cache:
            cache[key] = pretend(st[1])
        cash = p["sol"] + cache[key]
        return dict(s, price=cash / p["tok"] * px, liq=2 * p["sol"] * px, depth=2 * cash * px, fee=0.0125, last=p["t"], grad=True)
    if not st["vtok"]:
        return dict(s, why="empty record")
    return dict(s, price=st["vsol"] / st["vtok"] * px, liq=2 * st["rsol"] * px, depth=2 * st["vsol"] * px, fee=st["fee"], last=st["t"])


def one(c, grid, clock):
    out = {"pool": {"id": "solana:" + c["curve"], "chain": "solana", "address": c["curve"], "token": c["mint"], "symbol": None, "dex": "launch-site", "created": c["born"],
                    "first_seen": c["born"], "how": "chain_births", "source": "chain"}, "moment": c["moment"], "quote": c["money"], "looks": [], "early": None}
    try:
        whole = sigs(c["curve"], clock.anchor(c["last_cut"]))
        full, cache = len(whole) < 1000, {}
        for g in grid:
            t = c["born"] + g
            hist = whole if full else sigs(c["curve"], clock.anchor(c["cuts"][g]))
            if g == 300:
                out["early"] = sum(1 for x in hist if not x["err"] and x["blockTime"] <= t) - 1
            out["looks"].append(look(c, t, hist, cache, clock))
    except (net.Down, KeyError, TypeError, IndexError, AttributeError) as e:
        out["why"] = "%s %s" % (type(e).__name__, str(e)[:80])
    if os.environ.get("ODDS_TALK"):
        print(int(time.time()), "done", c["mint"], out.get("why"), out["early"], len(out["looks"]), dict(net.calls), flush=True)
    return out


def draw(plan, now):
    p = plan["cohorts"]["pump"]
    rnd = random.Random(plan["seed"])
    a, b = p["days_ago"]
    return sorted(int(now - 86400 * rnd.uniform(a, b)) for _ in range(p["moments"])), rnd


def run(plan, now, save, done=(), workers=14):
    p, grid = plan["cohorts"]["pump"], plan["looks_after_birth_s"]
    moments, rnd = draw(plan, now)
    clock = Clock()
    order = moments[:]
    random.Random(plan["seed"]).shuffle(order)      # stopped early, what we have is still spread over the whole month
    for m in order:
        pick = random.Random(m)
        if m in done:
            continue
        born = [x for x in sigs(BIRTHS, clock.anchor(m)) if not x["err"]][:p["stretch"]]
        chosen = pick.sample(born, min(len(born), p["coins_per_moment"]))
        last = max(x["blockTime"] for x in born)
        cuts = {g: last + g for g in grid}
        with ThreadPoolExecutor(workers) as ex:
            def job(x):
                try:
                    c = birth(x["signature"])
                except (net.Down, TypeError, KeyError, AttributeError) as e:
                    return {"pool": None, "moment": m, "looks": [], "why": "birth not readable: " + str(e)[:60], "sig": x["signature"]}
                if c is None:
                    return {"pool": None, "moment": m, "looks": [], "why": "not a birth", "sig": x["signature"]}
                return one(dict(c, moment=m, cuts=cuts, last_cut=cuts[grid[-1]]), grid, clock)
            rows = list(ex.map(job, chosen))
        save(rows)
        print("pump", m, len(born), "births in", last - min(x["blockTime"] for x in born), "s;", sum(len(r["looks"]) == len(grid) for r in rows), "of", len(rows), "read",
              dict(net.calls), flush=True)
