"""pump.fun graduations read straight from the Solana chain: the one free source where nothing can be missing.

A coin launched on pump.fun that sells its whole launch curve is moved ("graduates") into a real pool by one fixed public address. Every graduation is a
transaction of that address, so listing its transactions lists every graduate, the dead ones too. We draw a random sample per UTC day, then read each pool's
own cash and coins as they stood 1 minute, 1 hour, 1 day, 3 days, 7 days ... after it opened: the last transaction that touched the pool before that moment.
Read only: public nodes, no key, nothing is ever written to a chain.
"""
from __future__ import annotations

import bisect
import gzip
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor

from memelab import loader
from memelab.data import net, store

FAST, DEEP = "https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"      # the first is quick but forgets after about a day
MOVER = "39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg"      # pump.fun's public address that opens the pools
AMM = "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA"
WSOL = "So11111111111111111111111111111111111111112"
STABLE = {"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": 1.0, "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": 1.0}
FIRST = 60                                                  # nobody by hand is in before one minute: that is the first look
AFTER = [0, 240, 3600, 6 * 3600, 86400, 3 * 86400, 7 * 86400]
SRC = "solana-chain"
OLD = 0.9 * 86400                                           # older than this: ask the deep node straight away


def cache():
    d = os.environ.get("MEMELAB_CACHE") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache")
    os.makedirs(d, exist_ok=True)
    return d


def sigs(addr, before=None, limit=1000, old=False):
    p = {"limit": limit}
    if before:
        p["before"] = before
    for u in ((DEEP,) if old else (FAST, DEEP)):
        ok, r = net.rpc(u, "getSignaturesForAddress", [addr, p])
        if ok and r:
            return r
    return r if ok else None


def tx(sig, old=False):
    for u in ((DEEP, FAST) if old else (FAST, DEEP)):
        ok, r = net.rpc(u, "getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1}])
        if ok and r:
            return r
    return None


def crawl(days):
    """Every transaction of the mover for the last `days`, oldest first: [t, signature, failed]. Kept in a local cache, only the new part is asked for."""
    p = os.path.join(cache(), "mover.json.gz")
    have = json.load(gzip.open(p, "rt")) if os.path.exists(p) else []
    stop, before, new = time.time() - days * 86400, None, []
    newest = have[-1][1] if have else None
    deep = bool(have) and have[0][0] <= stop + 3600
    while True:
        r = sigs(MOVER, before)
        if r is None:
            raise RuntimeError("the chain node stopped answering, nothing saved")
        if not r:
            break
        cut = next((i for i, x in enumerate(r) if x["signature"] == newest), None)
        if cut is not None:
            new += r[:cut]
            if deep:
                break
            before, newest = have[0][1], None               # joined up: now go further back than last time
            new_part, new = new, []
            have = have + [[x["blockTime"], x["signature"], 1 if x["err"] else 0] for x in reversed(new_part)]
            continue
        new += r
        before = r[-1]["signature"]
        if r[-1]["blockTime"] < stop:
            break
    rows = [[x["blockTime"], x["signature"], 1 if x["err"] else 0] for x in reversed(new)]
    have = sorted({x[1]: x for x in have + rows}.values(), key=lambda x: x[0])
    with gzip.open(p, "wt") as f:
        json.dump(have, f)
    return have


def opened(t):
    """(pool, coin, quote coin) when this transaction opened a pump.fun pool, else None."""
    if not t or t["meta"]["err"] or not any("Instruction: CreatePool" in x for x in t["meta"].get("logMessages") or []):
        return None
    for i in t["meta"].get("innerInstructions") or []:
        for j in i["instructions"]:
            if j.get("programId") == AMM and len(j.get("accounts") or []) >= 11:
                a = j["accounts"]
                return a[0], a[3], a[4]
    return None


def held(t, owner):
    """{coin: amount} the pool held after this transaction (only the coins the transaction touched)."""
    out = {}
    for b in t["meta"].get("postTokenBalances") or []:
        if b.get("owner") == owner:
            u = b["uiTokenAmount"]
            out[b["mint"]] = out.get(b["mint"], 0.0) + int(u["amount"]) / 10 ** u["decimals"]
    return out


class Sol:
    """SOL in USD at a moment: Binance hourly closes, the last closed bar."""
    def __init__(self, t0, t1):
        from memelab.data import listed
        rows = listed.binance("SOLUSDT", "1h", int(t0) // 3600 * 3600 - 7200, int(t1) + 3600)
        if not rows:
            raise RuntimeError("no SOL price, so no USD value")
        self.t, self.c = [r[0] + 3600 for r in rows], [r[4] for r in rows]

    def at(self, t):
        return self.c[max(0, bisect.bisect_right(self.t, t) - 1)]


def usd(quote, t, sol):
    return sol.at(t) if quote == WSOL else STABLE.get(quote)


def look(pool, token, quote, at, feed, times, sol):
    """The pool's own cash and coins as of `at`. feed / times = the mover's transactions: the first one after `at` is the bookmark the node counts back from."""
    k = bisect.bisect_right(times, at)
    if k >= len(feed):
        return None
    pid, old = "solana:" + pool, time.time() - at > OLD
    px = usd(quote, at, sol)
    r = sigs(pool, feed[k][1], 12, old)
    if r is None or px is None:
        return None
    base = cash = None
    for x in [x for x in r if not x["err"]][:5]:             # newest first: the first one that shows both sides
        if x["blockTime"] > at:
            continue
        t = tx(x["signature"], old)
        if t is None:
            return None
        h = held(t, pool)
        if token in h and quote in h:
            base, cash = h[token], h[quote]
            break
    if base is None:
        return None
    return store.snap(pid, at, True, cash / base * px if base > 0 else 0.0, 2 * cash * px, fdv=cash / base * px * 1e9 if base > 0 else 0.0, source=SRC)


def sample(per_day=40, days=8, workers=6, budget=600):
    """Add up to `per_day` random graduates for each of the last `days` full UTC days, plus today."""
    t_end = time.time() + budget
    feed = crawl(days + 0.2)
    good, now = [x for x in feed if not x[2]], time.time()
    by = {}
    for x in good:
        by.setdefault(x[0] // 86400, []).append(x)
    have = {}
    for p in loader.pools("graduated"):
        have[p["created"] // 86400] = have.get(p["created"] // 86400, 0) + 1
    p = os.path.join(cache(), "drawn.json")
    drawn = json.load(open(p)) if os.path.exists(p) else {}
    added = 0
    for day in sorted(by):
        rows = by[day][:]
        random.Random(day).shuffle(rows)                    # a fixed shuffle per day: running it again goes on where it stopped, it never picks
        if day == now // 86400:
            rows = [x for x in by[day]]                     # today still grows: take it in order, a shuffle would change under us
        i, need = drawn.get(str(day), 0), per_day - have.get(day, 0)
        while need > 0 and i < len(rows) and time.time() < t_end:
            batch = rows[i:i + 4 * workers]
            with ThreadPoolExecutor(workers) as ex:
                ts = list(ex.map(lambda x: tx(x[1], now - x[0] > OLD), batch))
            for x, t in zip(batch, ts):
                if need <= 0:
                    break
                i += 1
                o = opened(t)
                if o:
                    n = store.add_pools([store.pool("solana", o[0], o[1], None, "pumpswap", x[0], x[0] + FIRST, "graduated", SRC)])
                    added += len(n)
                    need -= len(n)
                    quotes(o[0], o[2])
            drawn[str(day)] = i
            json.dump(drawn, open(p, "w"))
    return added


_q = None


def quotes(pool=None, quote=None):
    """What each sampled pool is priced in, kept beside the store (store/quotes.json): {pool: quote coin}, only when it is not SOL."""
    global _q
    f = os.path.join(loader.root(), "quotes.json")
    if _q is None:
        _q = json.load(open(f)) if os.path.exists(f) else {}
    if pool and quote != WSOL:
        _q[pool] = quote
        json.dump(_q, open(f, "w"), indent=0, sort_keys=True)
    return _q


def looks(workers=6, budget=600):
    """Fill every look that is due and missing. A look the node could not answer stays missing (= unknown), it is not guessed."""
    end = time.time() + budget
    ps = loader.pools("graduated")
    if not ps:
        return 0, 0
    days = (time.time() - min(p["created"] for p in ps)) / 86400 + 0.1
    feed = crawl(days)
    times, done = [x[0] for x in feed], {(s["id"], s["t"]) for s in loader.snaps() if s["source"] == SRC}
    sol = Sol(times[0], times[-1])
    due = [(p, p["first_seen"] + a) for a in AFTER for p in ps if p["first_seen"] + a < times[-1] and (p["id"], p["first_seen"] + a) not in done]
    q, n, miss = quotes(), 0, 0

    def go(z):
        p, at = z
        return None if time.time() > end else look(p["address"], p["token"], q.get(p["address"], WSOL), at, feed, times, sol)
    with ThreadPoolExecutor(workers) as ex:
        for i in range(0, len(due), 60):
            if time.time() > end:
                break
            got = [s for s in ex.map(go, due[i:i + 60])]
            store.add_snaps([s for s in got if s])
            n, miss = n + sum(s is not None for s in got), miss + sum(s is None for s in got)
    return n, miss
