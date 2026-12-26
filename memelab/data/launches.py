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


def unb58(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    return b"\0" * (len(s) - len(s.lstrip("1"))) + n.to_bytes((n.bit_length() + 7) // 8, "big")


def events(t):
    """The program's own notes in a transaction: older kinds of trade print them in the log, newer ones (V3) pass them to itself as an inner call."""
    for i in t["meta"].get("innerInstructions") or []:
        for j in i["instructions"]:
            if j.get("programId") == PUMP and len(j.get("accounts") or []) == 1 and len(j.get("data") or "") > 100:
                d = unb58(j["data"])
                if d[:8].hex() == "e445a52e51cb9a1d":
                    yield d[8:]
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
    if r is None or not book:
        return None
    s = read(p, r[:5], at, feed, times, sol, old)
    if s is None and r:                                     # strangers' spam names the curve without trading, but it still shows what the curve held
        s = from_balances(p, r[:3], at, sol, old)
        if s and s["liq"] >= loader.DEAD_LIQ:               # real money in it: dig further for the last real trade, whose price is exact
            s = read(p, r[5:40], at, feed, times, sol, old) or s
    return s


_k = {}
RENT = 0.0038                                               # SOL an account must keep to exist: not money anybody can take out


def from_balances(p, r, at, sol, old):
    """The curve's own balances in any transaction that names it. Price = k / coins^2, with k (pretend SOL x pretend coins) read from the curve; coins = held + 73 million."""
    a = p["address"]
    if a not in _k:
        ok, x = net.rpc(chain.DEEP, "getAccountInfo", [a, {"encoding": "base64"}])
        d = base64.b64decode(x["value"]["data"][0]) if ok and x and x.get("value") else b""
        other = len(d) >= 115 and d[83:115] != bytes(32) and b58(d[83:115]) != chain.WSOL
        _k[a] = None if len(d) < 49 or d[48] or other else (struct.unpack_from("<Q", d, 8)[0] / 1e6) * (struct.unpack_from("<Q", d, 16)[0] / 1e9)
    for x in r if _k[a] else []:
        t = chain.tx(x["signature"], old)
        keys = [z["pubkey"] for z in t["transaction"]["message"]["accountKeys"]] if t else []
        h = chain.held(t, a) if t else {}
        if a in keys and h.get(p["token"]):
            coins = h[p["token"]] + 73e6
            real = max(0.0, t["meta"]["postBalances"][keys.index(a)] / 1e9 - RENT) + h.get(chain.WSOL, 0.0)
            px = sol.at(at)
            price = _k[a] / coins ** 2 * px
            return store.snap(p["id"], at, True, price, 2 * real * px, fdv=price * 1e9, source=SRC + "-balance")
    return None


def read(p, r, at, feed, times, sol, old):
    for x in r:
        t = chain.tx(x["signature"], old)
        if t is None:
            return None
        o = chain.opened(t)
        if o:                                               # it graduated before this look: read the real pool instead
            s = chain.look(o[0], o[1], o[2], at, feed, times, sol, chain.pretend([o[0]])[o[0]]) if o[2] in (chain.WSOL, *chain.STABLE) else None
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
    sol_ones = curves([p["address"] for p in ps])
    ps = [p for p in ps if p["address"] in sol_ones]         # priced in another coin: no USD value, so no use asking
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


def curves(addresses):
    """{address: (price in SOL, liq in SOL, sold out)} for launch curves as they stand now, 90 a call. Not a launch curve, or priced in another coin than SOL = left out. An account that is gone = None."""
    out = {}
    for i in range(0, len(addresses), 90):
        part = addresses[i:i + 90]
        ok, r = net.rpc(chain.DEEP, "getMultipleAccounts", [part, {"encoding": "base64"}])
        if not ok or not r:
            continue
        for a, x in zip(part, r["value"]):
            if x is None:
                out[a] = None
            elif x["owner"] == PUMP:
                d = base64.b64decode(x["data"][0])
                if len(d) >= 115 and d[83:115] != bytes(32) and b58(d[83:115]) != chain.WSOL:
                    continue                                # priced in some other coin: we cannot say what it is worth in USD, so we say nothing
                vt, vs, rt, rs, _ = struct.unpack_from("<5Q", d, 8)
                out[a] = mark((vs / 1e9, vt / 1e6, rs / 1e9, rt / 1e6), 1.0) + (bool(d[48]),)
    return out


def now_looks():
    """How every sampled launch stands right now, 90 curves a call; graduates are looked up at DexScreener."""
    ps, t = loader.pools(HOW), int(time.time())
    if chain.fresh({p["id"] for p in ps}):
        return 0, 0
    sol, out, grads = chain.Sol(t - 7200, t), [], []
    got = curves([p["address"] for p in ps])
    t, px = int(time.time()), sol.at(time.time())
    for p in ps:
        if p["address"] not in got:
            continue
        c = got[p["address"]]
        if c is None:
            out.append(store.snap(p["id"], t, False, source=SRC + "-now"))
        elif c[2]:
            grads.append(p)
        else:
            out.append(store.snap(p["id"], t, True, c[0] * px, c[1] * px, fdv=c[0] * px * 1e9, source=SRC + "-now"))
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
