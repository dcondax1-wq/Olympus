"""Public chain and price readers. Read calls only (an allow list below): no key, no account. Standard library."""
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request

READ_ONLY = {"eth_blockNumber", "eth_getBlockByNumber", "eth_getLogs", "eth_call", "eth_getCode", "getSlot", "getBlock", "getBlockTime", "getSignaturesForAddress",
             "getTransaction"}
BASE = "https://base-rpc.publicnode.com"
ETH_LOGS, ETH_STATE = "https://eth.drpc.org", "https://eth-mainnet.public.blastapi.io"
SOLANA = "https://api.mainnet-beta.solana.com"
UA = "research-script/1.0"
GAP = {BASE: 0.25, SOLANA: 0.3, ETH_LOGS: 0.4, ETH_STATE: 1.0}
_lock, _next = threading.Lock(), {}
calls = {"n": 0, "429": 0}


class Down(Exception):
    """The source would not answer. The coin becomes `unknown`, never a guess."""


def _wait(url):
    with _lock:
        now = time.time()
        at = max(now, _next.get(url, 0))
        _next[url] = at + GAP.get(url, 0.3)
    time.sleep(max(0, at - now))


def _post(url, body, tries=6):
    why = ""
    for k in range(tries):
        _wait(url)
        calls["n"] += 1
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", "user-agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            why = "HTTP %d" % e.code
            if e.code == 403:
                break
            if e.code == 429:
                calls["429"] += 1
                with _lock:
                    _next[url] = time.time() + 5 * (k + 1)
        except (OSError, ValueError) as e:
            why = type(e).__name__
        time.sleep(1 + k)
    raise Down(why)


def rpc(url, method, params):
    assert method in READ_ONLY, method
    d = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in d:
        raise Down(str(d["error"].get("message"))[:120])
    return d["result"]


def many(url, todo, size=40):
    """[(method, params)] -> results in order. A reverted call = None (the contract has no answer); a source that is down raises."""
    out = []
    for i in range(0, len(todo), size):
        part = todo[i:i + size]
        assert all(m in READ_ONLY for m, _ in part)
        for k in range(5):
            d = _post(url, [{"jsonrpc": "2.0", "id": j, "method": m, "params": p} for j, (m, p) in enumerate(part)])
            if isinstance(d, list) and len(d) == len(part) and not any("error" in r and "revert" not in str(r["error"]).lower() for r in d):
                break
            time.sleep(2 + 2 * k)
        else:
            raise Down("batch: " + str(d)[:120])
        got = {r["id"]: r.get("result") for r in d}
        out += [got[j] for j in range(len(part))]
    return out


_px = {}


def usd(symbol, t):
    """Hourly close on Coinbase just before `t` (closed candles only). None when it has none."""
    day = int(t // 864000)
    key = (symbol, day)
    if key not in _px:
        rows = []
        a = day * 864000 - 7200
        for lo in (a, a + 300 * 3600):
            hi = min(lo + 299 * 3600, int(time.time()))
            if hi <= lo:
                continue
            u = "https://api.exchange.coinbase.com/products/%s-USD/candles?granularity=3600&start=%d&end=%d" % (symbol, lo, hi)
            for k in range(4):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers={"user-agent": UA}), timeout=30) as r:
                        rows += json.load(r)
                    break
                except (OSError, ValueError):
                    time.sleep(1 + k)
        _px[key] = sorted((r[0] + 3600, r[4]) for r in rows)
    best = None
    for c, p in _px[key]:
        if c > t:
            break
        best = (c, p)
    return best[1] if best and t - best[0] < 4 * 3600 else None
