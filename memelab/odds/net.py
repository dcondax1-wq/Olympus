"""Public chain and price readers. Read calls only (an allow list below): no key, no account. Standard library."""
from __future__ import annotations

import http.client
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

READ_ONLY = {"eth_blockNumber", "eth_getBlockByNumber", "eth_getLogs", "eth_call", "eth_getCode", "getSlot", "getBlock", "getBlockTime", "getSignaturesForAddress",
             "getTransaction", "getMultipleAccounts"}
BASE = "https://base-rpc.publicnode.com"
ETH_LOGS, ETH_STATE = "https://eth.drpc.org", "https://eth-mainnet.public.blastapi.io"
SOLANA = "https://api.mainnet-beta.solana.com"
UA = "research-script/1.0"
GAP = {BASE: 0.25, SOLANA: 0.07, ETH_LOGS: 0.4, ETH_STATE: 1.0}
_lock, _next = threading.Lock(), {}
calls = {"n": 0, "429": 0}


class Down(Exception):
    """The source would not answer. The coin becomes `unknown`, never a guess."""


def _gate(url, body):
    """Solana's free node counts each kind of question on its own; the others count the whole."""
    m = body["method"] if url == SOLANA and isinstance(body, dict) else None
    return (url, m), {"getTransaction": 1.02, "getSignaturesForAddress": 1.02, "getBlockTime": 1.02, "getBlock": 1.8}.get(m, GAP.get(url, 0.3))


def _wait(key, gap):
    with _lock:
        now = time.time()
        at = max(now, _next.get(key, 0))
        _next[key] = at + gap
    time.sleep(max(0, at - now))


_kept = threading.local()


def _send(url, body):
    """One request on a line that stays open: these nodes count new connections, not only requests."""
    host = url.split("/")[2]
    c = _kept.__dict__.get(host)
    if c is None:
        via = urllib.request.getproxies().get("https")
        if via:
            at = urllib.parse.urlsplit(via)
            c = http.client.HTTPSConnection(at.hostname, at.port, timeout=60)
            head = {}
            if at.username:
                import base64
                head["Proxy-Authorization"] = "Basic " + base64.b64encode(("%s:%s" % (at.username, at.password or "")).encode()).decode()
            c.set_tunnel(host, 443, head)
        else:
            c = http.client.HTTPSConnection(host, timeout=60)
        _kept.__dict__[host] = c
    c.request("POST", "/", body, {"content-type": "application/json", "user-agent": UA})
    r = c.getresponse()
    data = r.read()
    if r.status != 200:
        raise urllib.error.HTTPError(url, r.status, r.reason, r.headers, None)
    return json.loads(data)


def _post(url, body, tries=6):
    why, (key, gap) = "", _gate(url, body)
    for k in range(tries):
        _wait(key, gap)
        calls["n"] += 1
        try:
            return _send(url, json.dumps(body).encode())
        except urllib.error.HTTPError as e:
            why = "HTTP %d" % e.code
            if e.code == 403:
                break
            if e.code == 429:
                calls["429"] += 1
                with _lock:
                    wait = e.headers.get("Retry-After") or ""
                    _next[key] = time.time() + (min(60, int(wait)) if wait.isdigit() else 2 + 3 * k)
        except (OSError, ValueError, http.client.HTTPException) as e:
            why = type(e).__name__
            _kept.__dict__.clear()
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
