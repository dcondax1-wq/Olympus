"""ALL pump.fun launches, drawn at random from the Solana chain: the fair answer to "what happens if I buy a brand new coin".

Every launch is a transaction of one public address (the mint authority). We pick random moments, take one random launch from the ones just before that moment, and
read its launch curve 1 minute later, 1 hour later, and so on. The state is the one the program itself logged at the last trade before that time.
`liq` = twice the REAL money in the curve (its price also counts pretend money, which nobody can take out). About 1 in 100 graduates to a real pool: then we follow it there.
"""
from __future__ import annotations

import base64
import bisect
import random
import struct
import time
from concurrent.futures import ThreadPoolExecutor

from memelab import loader
from memelab.data import chain, net, store

MAKER = "TSLvdd1pWpHVjahSpsvCXUbgwsL3JAcvokwaKt1eokM"      # every pump.fun coin is minted by this public address
PUMP = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
TRADE, CREATE = bytes.fromhex("bddb7fd34ee661ee"), bytes.fromhex("1b72a94ddeeb6376")
HOW, SRC = "launch_chain", "solana-chain"
AFTER = [0, 3600, 6 * 3600, 86400]                          # 3 and 7 days come from the cheap look at how it stands now
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58(b):
    n, out = int.from_bytes(b, "big"), ""
    while n:
        n, r = divmod(n, 58)
        out = B58[r] + out
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + out


def events(t):
    for x in t["meta"].get("logMessages") or []:
        if x.startswith("Program data: "):
            try:
                yield base64.b64decode(x[14:])
            except ValueError:
                continue


def state(t, token):
    """(pretend SOL, pretend coins, real SOL, real coins left to sell) after the last trade of `token` in this transaction, or right after its creation. None = neither."""
    out = None
    for d in events(t):
        if d[:8] == TRADE and len(d) >= 129 and b58(d[8:40]) == token:
            out = struct.unpack_from("<4Q", d, 97)
        elif d[:8] == CREATE and out is None:
            c = created(d)
            if c and c["token"] == token:
                out = (c["vsol"], c["vtok"], 0, c["rtok"])
    return out and (out[0] / 1e9, out[1] / 1e6, out[2] / 1e9, out[3] / 1e6)


def created(d):
    """The creation note the program logs: names (strangers' text), addresses, opening reserves."""
    try:
        i, words = 8, []
        for _ in range(3):
            n = struct.unpack_from("<I", d, i)[0]
            words.append(d[i + 4:i + 4 + n].decode("utf-8", "replace"))
            i += 4 + n
        vtok, vsol, rtok = struct.unpack_from("<3Q", d, i + 136)
        return dict(symbol=words[1], token=b58(d[i:i + 32]), curve=b58(d[i + 32:i + 64]), t=struct.unpack_from("<q", d, i + 128)[0], vtok=vtok, vsol=vsol, rtok=rtok)
    except (struct.error, IndexError):
        return None


def in_sol(t, curve, token):
    """False when the curve is priced in another coin than SOL."""
    return not (set(chain.held(t, curve)) - {token, chain.WSOL})


def mark(s, px):
    """(price, liq) in USD from a curve state. An empty curve still shows a price, but there is nothing in it to be paid with."""
    return (s[0] / s[1] * px if s[1] else 0.0), 2 * s[2] * px


def mark_book(feed, times, at):
    k = bisect.bisect_right(times, at)
    return feed[k][1] if k < len(feed) else None


def draw(n, t0, t1, feed, seed, workers=5, budget=300):
    """`n` launches at random moments between t0 and t1."""
    end, times, rnd = time.time() + budget, [x[0] for x in feed], random.Random(seed)
    moments = [rnd.uniform(t0, t1) for _ in range(n)]

    def go(z):
        at, u = z
        book = mark_book(feed, times, at)
        if book is None or time.time() > end:
            return None
        old = time.time() - at > chain.OLD
        r = [x for x in chain.sigs(MAKER, book, 20, old) or [] if not x["err"]]
        t = r and chain.tx(r[int(u * len(r))]["signature"], old)
        c = t and next((c for c in (created(d) for d in events(t) if d[:8] == CREATE) if c), None)
        return c and (c, t["blockTime"])
    with ThreadPoolExecutor(workers) as ex:
        got = [g for g in ex.map(go, [(m, rnd.random()) for m in moments]) if g]
    return len(store.add_pools([store.pool("solana", c["curve"], c["token"], c["symbol"], "pumpfun", bt, bt + chain.FIRST, HOW, SRC) for c, bt in got]))


def look(p, at, feed, times, sol):
    book, old = mark_book(feed, times, at), time.time() - at > chain.OLD
    r = book and chain.upto(p["address"], at, book, old)
    if not r:
        return None
    for x in r[:8]:
        t = chain.tx(x["signature"], old)
        if t is None:
            return None
        o = chain.opened(t)
        if o:                                               # it graduated before this look: read the real pool instead
            s = chain.look(o[0], o[1], o[2], at, feed, times, sol) if o[2] in (chain.WSOL, *chain.STABLE) else None
            return s and dict(s, id=p["id"])
        s = state(t, p["token"])
        if s:
            if not in_sol(t, p["address"], p["token"]):
                return None
            if s[3] <= 0:                                   # sold out, on its way to a pool: the pool opens within seconds, look one page newer
                continue
            price, liq = mark(s, sol.at(at))
            return store.snap(p["id"], at, True, price, liq, fdv=price * 1e9, source=SRC)
    return None


def looks(workers=5, budget=600, newest_first=True):
    """Fill missing looks. Order: first look for all, then 1 hour, 6 hours, 1 day. What is left out when time ends is left out at random."""
    end, ps, n, miss = time.time() + budget, loader.pools(HOW), 0, 0
    feed = chain.crawl(1)
    times, by = [x[0] for x in feed], loader.snaps_by_pool()
    sol = chain.Sol(times[0], times[-1])

    def due(p, a):
        at = p["first_seen"] + a
        return times[0] < at < times[-1] and not any(at <= s["t"] <= at + a * loader.SLACK for s in by.get(p["id"], []))
    for a in AFTER:
        todo = [(p, p["first_seen"] + a) for p in ps if due(p, a)]
        random.Random(a).shuffle(todo)
        if newest_first:                                    # the quick node knows the last day only
            todo.sort(key=lambda z: time.time() - z[1] > chain.OLD)
        with ThreadPoolExecutor(workers) as ex:
            for i in range(0, len(todo), 20):
                if time.time() > end:
                    break
                got = [s for s in ex.map(lambda z: look(z[0], z[1], feed, times, sol), todo[i:i + 20]) if s]
                store.add_snaps(got)
                n, miss = n + len(got), miss + len(todo[i:i + 20]) - len(got)
    return n, miss


def now_looks():
    """How every sampled launch stands right now, 90 curves a call; graduates are looked up at DexScreener."""
    ps, t = loader.pools(HOW), int(time.time())
    sol, out, grads = chain.Sol(t - 7200, t), [], []
    for i in range(0, len(ps), 90):
        part = ps[i:i + 90]
        ok, r = net.rpc(chain.DEEP, "getMultipleAccounts", [[p["address"] for p in part], {"encoding": "base64"}])
        if not ok or not r:
            continue
        t = int(time.time())
        for p, a in zip(part, r["value"]):
            if a is None:
                out.append(store.snap(p["id"], t, False, source=SRC + "-now"))
                continue
            d = base64.b64decode(a["data"][0])
            vt, vs, rt, rs, _ = struct.unpack_from("<5Q", d, 8)
            if d[48]:
                grads.append(p)
                continue
            price, liq = mark((vs / 1e9, vt / 1e6, rs / 1e9, rt / 1e6), sol.at(t))
            out.append(store.snap(p["id"], t, True, price, liq, fdv=price * 1e9, source=SRC + "-now"))
    from memelab.data import watch
    for i in range(0, len(grads), 30):
        part = grads[i:i + 30]
        r = net.fetch("%s/tokens/v1/solana/%s" % (watch.DS, ",".join(p["token"] for p in part)))
        if not isinstance(r, list):
            continue
        t = int(time.time())
        for p in part:
            q = [x for x in r if x["baseToken"]["address"] == p["token"] and (x.get("liquidity") or {}).get("usd")]
            q = max(q, key=lambda x: x["liquidity"]["usd"], default=None)
            out.append(watch.to_snap(p["id"], q, t) if q else store.snap(p["id"], t, False, source=watch.SRC))
    return store.add_snaps(out), len(grads)
