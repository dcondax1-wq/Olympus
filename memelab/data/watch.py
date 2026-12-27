"""The live watch: meet pools as the public lists show them, look again at fixed ages, and keep the ones that vanish (found: false).

Lists, each its own `how`, never mixed: launch (rugcheck's newest Solana coins, met minutes old), new_pools (GeckoTerminal, often refuses us), profile / boosted /
takeover (DexScreener: people who PAID or asked to be seen, so these are advertised coins, not average ones), big (memes that are large today: survivors).
"""
from __future__ import annotations

import json
import os
import time

from memelab import loader
from memelab.data import net, store

DS, SRC = "https://api.dexscreener.com", "dexscreener"
AGES = [600, 1800, 3600, 2 * 3600, 6 * 3600, 86400, 3 * 86400, 7 * 86400]      # looks after first sight
CHAINS = {"solana", "base", "bsc", "ethereum"}
CAP = {"launch": 60, "profile": 30, "boosted": 30, "takeover": 10, "new_pools": 40, "big": 20}     # new pools per UTC day and list, so the store stays small (the first evening ran with 900 launches)
LISTS = [("boosted", DS + "/token-boosts/latest/v1"), ("boosted", DS + "/token-boosts/top/v1"), ("profile", DS + "/token-profiles/latest/v1"),
         ("takeover", DS + "/community-takeovers/latest/v1")]
BIG = {"WIF": "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm", "BONK": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263", "POPCAT": "7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr",
       "FARTCOIN": "9BB6NFEcjBCtnNLFko2FqVQBq8HHM13kCyYcdQbgpump", "PNUT": "2qEHjDLDLbuBgRYvsxhc5D6uDWAivNFZGan56P1tpump", "GOAT": "CzLSujWBLFsSjncfkh59rUFqvafWcY5tzedWJSuypump",
       "MOODENG": "ED5nyyWEzpPPiWimP8vYm7sD7TD3LAt3Q3gRTWHzPJBY", "TRUMP": "6p6xgHyF7AeE6TZkSmFsko444wqoP15icUSqi2jfGiPN", "MEW": "MEW1gQWJ3nEXg2qgERiKu7FAFj79PHvQVREQUzScPP5"}
BIG_ETH = {"PEPE": "0x6982508145454Ce325dDbE47a25d4ec3d2311933", "SHIB": "0x95aD61b0a150d79219dCF64E1E6Cc01f0B64C4cE", "MOG": "0xaaeE1A9723aaDB7afA2810263653A34bA2C21C7a",
           "FLOKI": "0xcf0C122c6b73ff809C693DB761e7BaeBe62b6a2E", "SPX": "0xE0f63A424a4439cBE457D80E4f4b51aD25b2c56C", "TURBO": "0xA35923162C49cF95e6BF26623385eb431ad920D3"}


def num(x):
    try:
        x = float(x)
        return x if 0 <= x < 1e18 else None
    except (TypeError, ValueError):
        return None


def to_snap(pid, p, t):
    v, h = p.get("volume") or {}, (p.get("txns") or {}).get("h1") or {}
    price, liq = num(p.get("priceUsd")), num((p.get("liquidity") or {}).get("usd"))
    if p.get("dexId") == "pumpswap" and liq is not None:    # the site counts pretend cash (about 1,000 USD) in these pools: use twice the real cash side instead
        cash, nat = num((p.get("liquidity") or {}).get("quote")), num(p.get("priceNative"))
        liq = 2 * cash * price / nat if cash is not None and nat and price else None
    return store.snap(pid, t, True, price, liq, num(p.get("fdv")), num(v.get("h1")) or 0.0, num(v.get("h24")) or 0.0,
                      h.get("buys"), h.get("sells"), SRC)


_sol = None


def fill(rows, dex):
    """DexScreener gives no liquidity for a launch curve. Read the real money in it from the chain (twice the real SOL), so a cost can be worked out."""
    global _sol
    from memelab.data import chain, launches
    want = [r for r in rows if r["found"] and r["liq"] is None and dex.get(r["id"]) == "pumpfun"]
    if want:
        if _sol is None or time.time() - _sol[0] > 1800:
            _sol = (time.time(), chain.Sol(time.time() - 7200, time.time()))
        got, px = launches.curves([r["id"].split(":", 1)[1] for r in want]), _sol[1].at(time.time())
        for r in want:
            c = got.get(r["id"].split(":", 1)[1])
            if c and not c[2]:
                r["liq"] = store.sig(c[1] * px)
                if r["price"] is None:
                    r["price"], r["fdv"] = store.sig(c[0] * px), store.sig(c[0] * px * 1e9)
                r["source"] = SRC + "+chain"
    return rows


def meet(chain, tokens, how):
    """Coins -> their deepest pool right now -> written down with a first look. Returns the coins that have no pool yet."""
    none, room = [], CAP[how] - sum(p["how"] == how and p["first_seen"] // 86400 == time.time() // 86400 for p in loader.pools())
    for i in range(0, len(tokens), 30):
        part = tokens[i:i + 30]
        r = net.fetch("%s/tokens/v1/%s/%s" % (DS, chain, ",".join(part)))
        if not isinstance(r, list):
            continue
        t, best = int(time.time()), {}
        same = {x.lower(): x for x in part} if chain != "solana" else {x: x for x in part}      # 0x addresses come back in another letter case
        for p in r:
            tok = (p.get("baseToken") or {}).get("address") or ""
            tok = same.get(tok.lower() if chain != "solana" else tok)
            q = (num((p.get("liquidity") or {}).get("usd")) or 0, num((p.get("volume") or {}).get("h24")) or 0)
            if tok and (tok not in best or q > best[tok][0]):
                best[tok] = (q, p)
        first, dex = [], {}
        for tok in part:
            if tok not in best:
                none.append(tok)
            elif room > 0:
                p = best[tok][1]
                c = p.get("pairCreatedAt")
                row = store.pool(chain, p["pairAddress"], tok, p["baseToken"].get("symbol"), p.get("dexId"), int(c // 1000) if c else None, t, how, SRC)
                if store.add_pools([row]):
                    room -= 1
                    first.append(to_snap(row["id"], p, t))
                    dex[row["id"]] = row["dex"]
        store.add_snaps(fill(first, dex))
    return none


def again(now=None, slack=0.5):
    """Look again at every pool whose next age has come. One look serves every age it falls inside."""
    now, by, due = now or time.time(), loader.snaps_by_pool(), {}
    for p in loader.pools():
        if p["how"] in ("graduated", "launch_chain", "base_v2_chain"):       # those are read from the chain
            continue
        ls = by.get(p["id"], [])
        t0 = ls[0]["t"] if ls else p["first_seen"]
        tiny = bool(ls) and ls[0]["liq"] is not None and ls[0]["liq"] < loader.DEAD_LIQ       # never held money: no reason to look for a week
        if any((a <= 3600 or not tiny) and t0 + a <= now <= t0 + a * (1 + slack) and not any(t0 + a <= s["t"] for s in ls) for a in AGES):
            due.setdefault(p["chain"], []).append(p)
    n = 0
    for chain, ps in due.items():
        for i in range(0, len(ps), 30):
            part = ps[i:i + 30]
            r = net.fetch("%s/latest/dex/pairs/%s/%s" % (DS, chain, ",".join(p["address"] for p in part)))
            if not isinstance(r, dict) or "schemaVersion" not in r:
                continue                                    # no answer is not "gone"
            t, got = int(time.time()), {p["pairAddress"].lower(): p for p in r.get("pairs") or []}      # one address differing only by case does not happen in a batch of 30
            n += store.add_snaps(fill([to_snap(p["id"], got[p["address"].lower()], t) if p["address"].lower() in got else store.snap(p["id"], t, False, source=SRC) for p in part], {p["id"]: p["dex"] for p in part}))
    return n


def gecko(chain):
    """GeckoTerminal's newest pools. Refuses shared addresses often (429): then None, and the store's sources.json says so."""
    net_id = {"ethereum": "eth"}.get(chain, chain)
    r = net.fetch("https://api.geckoterminal.com/api/v2/networks/%s/new_pools?page=1" % net_id, tries=1)
    return None if not r or "data" not in r else [d["relationships"]["base_token"]["data"]["id"].split("_", 1)[1] for d in r["data"]]


def run(minutes=30):
    from memelab.data import chain as _c
    end, wait, tick, f = time.time() + minutes * 60, {}, 0, os.path.join(_c.cache(), "launch_wait.json")
    if os.path.exists(f):
        wait = json.load(open(f))
    meet("solana", list(BIG.values()), "big")
    meet("ethereum", list(BIG_ETH.values()), "big")
    ok = {}
    while time.time() < end:
        t0 = time.time()
        r = net.fetch("https://api.rugcheck.xyz/v1/stats/new_tokens", tries=1)
        for x in r or []:
            wait.setdefault(x["mint"], t0)
        ok["rugcheck"] = bool(r)
        if tick % 6 == 0:                                   # give a coin a minute to get a pool, keep asking for 20 minutes, then count it as never seen
            ask = [m for m, t in wait.items() if t and 60 <= t0 - t]
            left = set(meet("solana", ask, "launch")) if ask else set()
            for m in ask:
                wait[m] = 0 if m not in left else (wait[m] if t0 - wait[m] < 1200 else -1)      # 0 = met, -1 = never got a pool we could see
            json.dump(wait, open(f, "w"))
            try:
                again()
            except (ValueError, KeyError, TypeError) as e:   # one odd answer does not end an evening of watching; it is printed, not hidden
                print("again:", repr(e)[:200], flush=True)
        if tick % 12 == 3:
            for how, url in LISTS:
                r = net.fetch(url, tries=2)
                ok["dexscreener"] = isinstance(r, list)
                for c in CHAINS:
                    toks = [x["tokenAddress"] for x in r or [] if x.get("chainId") == c]
                    have = {p["token"] for p in loader.pools()}
                    toks = [x for x in dict.fromkeys(toks) if x not in have]
                    if toks:
                        meet(c, toks, how)
        if tick % 40 == 5:
            for c in sorted(CHAINS):
                g = gecko(c)
                ok["geckoterminal"] = ok.get("geckoterminal", False) or g is not None
                if g is None:
                    break
                meet(c, g, "new_pools")
        tick += 1
        time.sleep(max(0, 10 - (time.time() - t0)))
    store.note_source("rugcheck", "https://api.rugcheck.xyz/v1/stats/new_tokens", ok.get("rugcheck"), "newest Solana coins; of %d seen, %d never got a pool we could see within 20 minutes" % (len(wait), sum(v == -1 for v in wait.values())))
    store.note_source("dexscreener", DS, ok.get("dexscreener"), "pool prices, liquidity, volume; the paid lists (profiles, boosts) are adverts, not a fair sample")
    store.note_source("geckoterminal", "https://api.geckoterminal.com/api/v2", ok.get("geckoterminal"), "newest pools" if ok.get("geckoterminal") else "refused us (429 too many requests from this address)")
    return len(wait)
