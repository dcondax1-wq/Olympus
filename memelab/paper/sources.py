"""Public prices for the paper desk. READ ONLY: chain nodes through memelab/odds (an allow list of read calls), Coinbase's public market data. No key, no account."""
from __future__ import annotations

import json
import os
import random
import time
import urllib.error
import urllib.request

import memelab

CHAIN = "ethereum"


class Down(Exception):
    """The source did not answer. Never turned into a price."""


def odds():
    """(net, base) of the odds lane, or Down("not available ..."). MEMELAB_EXTRA = another memelab folder that holds odds/ while the branches are not merged."""
    try:
        from memelab.odds import base, net
    except ImportError:
        extra = os.environ.get("MEMELAB_EXTRA")
        if not extra or not os.path.isdir(os.path.join(extra, "odds")):
            raise Down("not available: memelab/odds is not here yet") from None
        if extra not in memelab.__path__:
            memelab.__path__.append(extra)
        from memelab.odds import base, net
    return net, base


class Public:
    def __init__(self):
        self._b, self.head_n = {}, None

    now = staticmethod(time.time)
    sleep = staticmethod(time.sleep)

    # --- the chain
    def _odds(self):
        net, base = odds()
        if base.NAME != CHAIN:
            base.use(CHAIN)
        return net, base

    def _do(self, fn):
        net, base = self._odds()
        try:
            return fn(net, base)
        except (net.Down, KeyError, TypeError, ValueError, OSError) as e:
            raise Down("%s: %s" % (type(e).__name__, str(e)[:80])) from None

    def _time(self, net, base, n):
        if n not in self._b:
            r = net.rpc(base.N["state"], "eth_getBlockByNumber", [hex(n), False])
            if not r:
                raise Down("block %d not there yet" % n)
            self._b[n] = int(r["timestamp"], 16)
        return self._b[n]

    def _head(self, net, base):
        n = int(net.rpc(base.N["state"], "eth_blockNumber", []), 16)
        return n, self._time(net, base, n)

    def _times(self, net, base, ns):
        """Reads the clock of many blocks in few questions."""
        ns = sorted(set(ns) - set(self._b))
        for n, r in zip(ns, net.many(base.N["state"], [("eth_getBlockByNumber", [hex(n), False]) for n in ns], base.N["batch"]) if ns else []):
            if not r:
                raise Down("block %d not there yet" % n)
            self._b[n] = int(r["timestamp"], 16)

    def _blocks(self, net, base, ts):
        """{t: (block, its time)}: the first block at or after each moment. Down when there is none yet."""
        ts, out = set(ts), {}
        if ts and (not self._b or max(self._b.values()) < max(ts)):
            if self._head(net, base)[1] < max(ts):
                raise Down("no block after that moment yet")
        for _ in range(30):
            todo = []
            for t in ts - set(out):
                n, tn = min(list(self._b.items()), key=lambda p: abs(p[1] - t))
                if tn < t:
                    if self._b.get(n + 1, 0) >= t:
                        out[t] = (n + 1, self._b[n + 1])
                    else:
                        k = max(1, int((t - tn) / 12.1))
                        todo += [n + k] + ([n + 2] if k == 1 and self._b.get(n + 1) is None and max(self._b) > n + 1 else [])
                elif self._b.get(n - 1, t) < t:
                    out[t] = (n, tn)
                else:
                    todo.append(n - max(1, int((tn - t) / 12.1)))
            if len(out) == len(ts):
                return out
            self._times(net, base, todo)
        raise Down("block search")

    def _block(self, net, base, t):
        return self._blocks(net, base, [t])[t]

    def _births(self, net, base, n0, n1):
        out = []
        kinds = {base.N["v2"]: "v2", base.N["v3"]: "v3"}
        for a in range(n0, n1 + 1, base.N["span"]):
            q = {"address": list(kinds), "topics": [[base.T2, base.T3]], "fromBlock": hex(a), "toBlock": hex(min(a + base.N["span"] - 1, n1))}
            for x in net.rpc(base.N["logs"], "eth_getLogs", [q]):
                kind = kinds.get(x["address"].lower())
                if kind:
                    out.append(base.parse(kind, x))
        out.sort(key=lambda r: r["block"])
        good, seen = [], set()
        for r in out:                                   # as the odds lane does: priced in ETH or dollars, the coin's first pool, a contract younger than a day
            s = base.split(r)
            if s and s["token"] not in seen:
                seen.add(s["token"])
                good.append(s)
        if good:
            old = net.many(base.N["state"], [("eth_getCode", [r["token"], hex(n0 - 7200)]) for r in good], base.N["batch"])
            good = [r for r, c in zip(good, old) if c in ("0x", None)]
        if good:
            dec = net.many(base.N["state"], [("eth_call", [{"to": r["token"], "data": base.DEC}, "latest"]) for r in good], base.N["batch"])
            for r, d in zip(good, dec):
                w = (base.words(d) or [18])[0]
                r["dec"] = w if w < 40 else 18
        self._times(net, base, [r["block"] for r in good])
        return [dict(r, born=self._b[r["block"]]) for r in good]

    def births(self, t0, t1=None):
        """Every new v2 / v3 coin born in (t0, t1]; t1 None = up to the newest block. -> (coins, the moment read up to)"""
        def go(net, base):
            n0 = self._block(net, base, t0 + 1)[0]
            n1, tn = self._head(net, base) if t1 is None else self._block(net, base, t1 + 1)
            n1, end = (n1, tn) if t1 is None else (n1 - 1, t1)
            return self._births(net, base, n0, n1), end
        return self._do(go)

    def drawn(self, seed, k, days):
        """`k` coins by lot from those born `days` ago. The draw comes from the ledger's last hash, so nobody can pick it."""
        def go(net, base):
            rnd, got = random.Random(seed), []
            stop = self.now() + 30
            for _ in range(8):
                t = self.now() - 86400 * rnd.uniform(*days)
                n = self._block(net, base, t)[0]
                got += self._births(net, base, n, n + base.N["span"] - 1)
                if len(got) >= k or self.now() > stop:
                    break
            return rnd.sample(got, min(k, len(got)))
        return self._do(go)

    def looks(self, coins, t=None):
        """What each pool held at the first block at or after `t` (one moment for all, or a list). t None = now. Each look says when and which block."""
        def go(net, base):
            when = t if isinstance(t, list) else [t] * len(coins)
            at = self._blocks(net, base, [x for x in when if x is not None])
            if None in when:
                at[None] = self._head(net, base)
            todo, cut = [], []
            for c, x in zip(coins, when):
                q = base.calls_for(c, at[x][0])
                cut.append((len(todo), len(q)))
                todo += q
            raw = net.many(base.N["state"], todo, base.N["batch"]) if todo else []
            out = []
            for c, x, (i, n) in zip(coins, when, cut):
                s = base.state(c, at[x][1], *(raw[i:i + n] + [None] * 3)[:3], c["dec"])
                ok = s.get("why") is None and s["price"] is not None and s["liq"] is not None
                out.append({"t": at[x][1], "block": at[x][0], "ok": ok, "why": s.get("why"), "price": s["price"], "liq": s["liq"], "fee": s["fee"], "source": "chain"})
            return out
        return self._do(go)

    def buyers(self, coin):
        """Who bought in the coin's first hour, by the odds lane's own count: {buys, wallets (first 8 signs only)}."""
        def go(net, base):
            crowd = self._crowd()
            row = {"pool": {"address": coin["pool"], "token": coin["token"], "dex": "uniswap-" + coin["kind"], "created": coin["born"]}, "quote": base.QUOTES[coin["quote"]][0]}
            at = type("Birth", (), {"block": staticmethod(lambda t: coin["block"])})
            return crowd.buyers(row, at)
        return self._do(go)

    def _crowd(self):
        self._odds()
        try:
            from memelab.odds import crowd
        except ImportError:
            raise Down("not available: memelab/odds/crowd.py is not here yet") from None
        return crowd

    def same_hands(self, books, need, part):
        return self._crowd().same_hands(books, need, part)

    # --- the exchange
    def _get(self, path):
        u = "https://api.exchange.coinbase.com/products/" + path
        for k in range(3):
            self.sleep(0.35)
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"user-agent": "research-script/1.0"}), timeout=15) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code == 403:
                    break
                self.sleep((5 if e.code == 429 else 1) * (k + 1))
            except (OSError, ValueError):
                self.sleep(1 + k)
        raise Down("Coinbase did not answer")

    def bars(self, sym):
        """Closed daily bars, oldest first: [t, o, h, l, c, v]. None = no such pair."""
        d = self._get(sym + "-USD/candles?granularity=86400")
        day = int(self.now() // 86400) * 86400
        return None if d is None else sorted([r[0], r[3], r[2], r[1], r[4], r[5]] for r in d if r[0] < day)

    def quote(self, sym):
        """The best offer and bid right now. gone = the exchange says it no longer trades."""
        d = self._get(sym + "-USD/ticker")
        t = int(self.now())
        if d is None or not float(d.get("bid") or 0) or not float(d.get("ask") or 0):
            s = self._get(sym + "-USD")
            if s is not None and not s.get("trading_disabled") and s.get("status") == "online":
                raise Down("no price")
            return {"t": t, "gone": True, "bid": 0.0, "ask": None, "source": "Coinbase"}
        return {"t": t, "gone": False, "bid": float(d["bid"]), "ask": float(d["ask"]), "source": "Coinbase"}
