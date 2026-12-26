"""pump.fun graduations read straight from the Solana chain: the one free source where nothing can be missing.

A coin launched on pump.fun that sells its whole launch curve is moved ("graduates") into a real pool by one fixed public address. Every graduation is a
transaction of that address, so listing its transactions lists every graduate, the dead ones too. We draw a random sample per UTC day, then read each pool's
own cash and coins as they stood 1 minute, 1 hour, 1 day, 3 days, 7 days ... after it opened: the last transaction that touched the pool before that moment.
Read only: public nodes, no key, nothing is ever written to a chain.
"""
from __future__ import annotations

import base64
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
OLD_TX, OLD_SIGS = "https://solana-mainnet.gateway.tatum.io", "https://solana.api.pocket.network"      # two more open nodes: one keeps old transactions, one old lists
MOVER = "39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg"      # pump.fun's public address that opens the pools
AMM = "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA"
WSOL = "So11111111111111111111111111111111111111112"
STABLE = {"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": 1.0, "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": 1.0}
FIRST = 60                                                  # nobody by hand is in before one minute: that is the first look
AFTER = [0, 3600, 86400, 7 * 86400, 6 * 3600, 3 * 86400, 240]      # in the order they get filled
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
    for u in ((OLD_SIGS, DEEP) if old else (FAST, OLD_SIGS, DEEP)):
        ok, r = net.rpc(u, "getSignaturesForAddress", [addr, p], tries=2)
        if ok and r:
            return r
    return r if ok else None


def block_mark(slot, t, at):
    """A bookmark right at the moment `at`: a transaction of a block 1 to 6 seconds after it. (slot, t) = a known block nearby. Blocks come about every 0.21 seconds
    (measured 12-26); every guess is checked against the real block time, so a change of pace only costs a call."""
    pace, s1, t1 = 0.213, slot, t
    for _ in range(5):
        goal = round(s1 - (t1 - at - 3) / pace)
        for k in range(4):                                  # some slots hold no block: take the next one
            ok, bt = net.rpc(OLD_SIGS, "getBlockTime", [goal + k], tries=1)
            if ok and bt:
                break
        else:
            return None
        goal += k
        if 1 <= bt - at <= 6:
            for u in (OLD_SIGS, OLD_TX, DEEP):
                ok, r = net.rpc(u, "getBlock", [goal, {"transactionDetails": "signatures", "rewards": False, "maxSupportedTransactionVersion": 1}], tries=1)
                if ok and r and r.get("signatures"):
                    return r["signatures"][0]
            return None
        if abs(goal - slot) > 200 and bt != t:
            pace = min(0.6, max(0.1, (t - bt) / (slot - goal)))
        s1, t1 = goal, bt
    return None


def upto(addr, at, book, old=False, pages=5):
    """Good transactions of `addr` at or before the moment `at`, newest first. The first minutes of a coin are crowded (4,000 trades in a few minutes happens): when one
    page does not reach back far enough, jump to the block of that moment instead of leaving the busiest coins out. None = no answer."""
    for n in range(pages):
        r = sigs(addr, book, 40 if n == 0 else 1000, old)
        if r is None:
            return None
        good = [x for x in r if not x["err"] and x["blockTime"] <= at]
        if good or not r:
            return good
        jump = block_mark(r[-1]["slot"], r[-1]["blockTime"], at) if n == 0 and r[-1]["blockTime"] - at > 3 else None
        book = jump or r[-1]["signature"]
    return None


def tx(sig, old=False):
    for u in ((OLD_TX, DEEP) if old else (FAST, OLD_TX, DEEP)):
        ok, r = net.rpc(u, "getTransaction", [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1}], tries=2)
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
    with gzip.open(p + ".%d" % os.getpid(), "wt") as f:
        json.dump(have, f)
    os.replace(p + ".%d" % os.getpid(), p)
    return have


def opened(t):
    """(pool, coin, quote coin, pool's coin account, pool's cash account) when this transaction opened a pump.fun pool, else None."""
    if not t or t["meta"]["err"] or not any("Instruction: CreatePool" in x for x in t["meta"].get("logMessages") or []):
        return None
    for i in t["meta"].get("innerInstructions") or []:
        for j in i["instructions"]:
            if j.get("programId") == AMM and len(j.get("accounts") or []) >= 11:
                a = j["accounts"]
                return a[0], a[3], a[4], a[9], a[10]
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
    """SOL (or another coin) in USD at a moment: Binance hourly closes, the last closed bar."""
    def __init__(self, t0, t1, pair="SOLUSDT"):
        from memelab.data import listed
        rows = listed.binance(pair, "1h", int(t0) // 3600 * 3600 - 7200, int(t1) + 3600)
        if not rows:
            raise RuntimeError("no SOL price, so no USD value")
        self.t, self.c = [r[0] + 3600 for r in rows], [r[4] for r in rows]

    def at(self, t):
        return self.c[max(0, bisect.bisect_right(self.t, t) - 1)]


def usd(quote, t, sol):
    return sol.at(t) if quote == WSOL else STABLE.get(quote)


def look(pool, token, quote, at, feed, times, sol, ghost, account=None):
    """The pool's own cash and coins as of `at`. feed / times = the mover's transactions: the first one after `at` is the bookmark the node counts back from."""
    k = bisect.bisect_right(times, at)
    if k >= len(feed):
        return None
    pid, old = "solana:" + pool, time.time() - at > OLD
    px = usd(quote, at, sol)
    r = upto(account or pool, at, feed[k][1], old)           # the pool's coin account: only trades touch it, spam names the pool itself
    if r is None or px is None:
        return None
    base = cash = None
    for x in r[:6]:                                         # newest first: the first one that shows both sides
        t = tx(x["signature"], old)
        if t is None:
            return None
        h = held(t, pool)
        if token in h and quote in h:
            base, cash = h[token], h[quote]
            break
    if base is None:
        return None
    price, liq = value(base, cash, ghost / (1e9 if quote == WSOL else 1e6), px)
    return store.snap(pid, at, True, price, liq, fdv=price * 1e9, source=SRC)


def sample(per_day=40, days=10, workers=6, budget=600):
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
    added, new = 0, []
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
                    new.append(o)
            vaults(new)
            new = []
            drawn[str(day)] = i
            json.dump(drawn, open(p, "w"))
    return added


_v = None


def vaults(new=()):
    """store/vaults.json: {pool: [its coin account, its cash account, what the cash is]}."""
    global _v
    f = os.path.join(loader.root(), "vaults.json")
    if _v is None:
        _v = json.load(open(f)) if os.path.exists(f) else {}
    if new:
        _v.update({o[0]: [o[3], o[4], o[2]] for o in new})
        _save_vaults()
    return _v


def _save_vaults():
    f = os.path.join(loader.root(), "vaults.json")
    with open(f + ".tmp", "w") as h:
        json.dump(_v, h, separators=(",", ":"), sort_keys=True)
    os.replace(f + ".tmp", f)


def value(coins, cash, ghost, px):
    """(price, liq) in USD. price counts the pretend cash as the pool itself does; liq = twice the REAL cash, so an emptied pool reads as empty."""
    return ((cash + ghost) / coins * px if coins > 0 else 0.0), 2 * cash * px


def pretend(pools):
    """{pool: pretend cash in the pool's own quote coin}. Newer pump.fun pools add a fixed amount (about 17.58 SOL) to their price that is NOT in the pool: the price is
    (real + pretend) / coins, but nobody can be paid with the pretend part. Read from the pool account; older, shorter accounts have none."""
    out = {}
    for i in range(0, len(pools), 90):
        ok, r = net.rpc(DEEP, "getMultipleAccounts", [pools[i:i + 90], {"encoding": "base64"}])
        if not ok or not r:
            raise RuntimeError("no answer about the pools' pretend cash, so no price")
        for a, x in zip(pools[i:i + 90], r["value"]):
            d = base64.b64decode(x["data"][0]) if x and x["owner"] == AMM else b""
            out[a] = max(0, int.from_bytes(d[245:261], "little", signed=True)) if len(d) >= 261 else 0
    return out


def fill_pretend():
    """Keep the pretend cash of every sampled pool beside its accounts (4th value in vaults.json, in the coin's smallest unit)."""
    v = vaults()
    for a, x in pretend([a for a in v if len(v[a]) < 4]).items():
        v[a].append(x)
    _save_vaults()


def find_vaults():
    """For pools written down without their accounts: ask the chain which accounts the pool owns."""
    new = []
    for p in loader.pools("graduated"):
        if p["address"] in vaults():
            continue
        acc = {}
        for prog in ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"):
            ok, r = net.rpc(DEEP, "getTokenAccountsByOwner", [p["address"], {"programId": prog}, {"encoding": "jsonParsed"}])
            for x in (r or {}).get("value", []) if ok else []:
                acc[x["account"]["data"]["parsed"]["info"]["mint"]] = x["pubkey"]
        q = WSOL if WSOL in acc else next((m for m in acc if m in STABLE), None)
        if p["token"] in acc and q:
            new.append((p["address"], p["token"], q, acc[p["token"]], acc[q]))
    vaults(new)
    return len(new)


def fresh(ids, minutes=30):
    """True when these pools had a now-look a moment ago: another one would only fill the file."""
    return max((s["t"] for s in loader.snaps() if s["source"] == SRC + "-now" and s["id"] in ids), default=0) > time.time() - minutes * 60


def now_looks(pools=None):
    """One look at every pool as it stands right now, 50 pools a call. An account that no longer exists = the pool is gone (found: false)."""
    fill_pretend()
    if pools is None and fresh({p["id"] for p in loader.pools("graduated")}):
        return 0
    v, t = vaults(), int(time.time())
    ps = [p for p in (pools or loader.pools("graduated")) if p["address"] in v and (v[p["address"]][2] == WSOL or v[p["address"]][2] in STABLE)]
    sol, out = Sol(t - 7200, t), []
    for i in range(0, len(ps), 50):
        part = ps[i:i + 50]
        ok, r = net.rpc(DEEP, "getMultipleAccounts", [[a for p in part for a in v[p["address"]][:2]], {"encoding": "jsonParsed"}])
        if not ok or not r:
            continue
        t = int(time.time())
        for p, b, c in zip(part, r["value"][::2], r["value"][1::2]):
            if b is None or c is None:
                out.append(store.snap(p["id"], t, False, source=SRC + "-now"))
                continue
            x, y = [int(z["data"]["parsed"]["info"]["tokenAmount"]["amount"]) / 10 ** z["data"]["parsed"]["info"]["tokenAmount"]["decimals"] for z in (b, c)]
            px = usd(v[p["address"]][2], t, sol)
            q = v[p["address"]]
            price, liq = value(x, y, q[3] / (1e9 if q[2] == WSOL else 1e6), px)
            out.append(store.snap(p["id"], t, True, price, liq, fdv=price * 1e9, source=SRC + "-now"))
    return store.add_snaps(out)


def looks(workers=6, budget=600, days=11):
    """Fill the looks that are due and missing: the first one for everybody, then the later ones, pools with real money in them before the tiny ones.
    A look already covered by a now_look in the loader's window is skipped. No answer from the node = no line (= unknown), never a guess."""
    end = time.time() + budget
    ps = [p for p in loader.pools("graduated") if p["address"] in vaults() and (vaults()[p["address"]][2] == WSOL or vaults()[p["address"]][2] in STABLE)]
    if not ps:
        return 0, 0
    fill_pretend()
    feed = crawl(days)
    times, by = [x[0] for x in feed], loader.snaps_by_pool()
    sol = Sol(times[0], times[-1])
    n, miss = 0, 0

    def due(p, a):
        at, have = p["first_seen"] + a, by.get(p["id"], [])
        return times[0] < at < times[-1] and not any(at <= s["t"] <= at + a * loader.SLACK for s in have)

    def rich(p):
        f = next((s for s in by.get(p["id"], []) if s["t"] == p["first_seen"]), None)
        return f is not None and f["liq"] is not None and f["liq"] >= loader.DEAD_LIQ

    def go(z):
        p, a = z
        return None if time.time() > end else look(p["address"], p["token"], vaults()[p["address"]][2], p["first_seen"] + a, feed, times, sol, vaults()[p["address"]][3], vaults()[p["address"]][0])
    for a in AFTER:
        todo = [(p, a) for p in ps if due(p, a) and (a == 0 or rich(p))]
        random.Random(a).shuffle(todo)                      # when time runs out, what is missing is missing at random
        with ThreadPoolExecutor(workers) as ex:
            for i in range(0, len(todo), 24):
                if time.time() > end:
                    break
                part = todo[i:i + 24]
                got = [s for s in ex.map(go, part) if s]
                store.add_snaps(got)
                for s in got:
                    by.setdefault(s["id"], []).append(s)
                n, miss = n + len(got), miss + len(part) - len(got)
    return n, miss
