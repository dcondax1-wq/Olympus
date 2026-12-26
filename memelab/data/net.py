"""One polite way out: a pause per host, back off on 429, and a clear None when a source will not answer (never a guess)."""
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; research-reader/1.0)"
GAP = {                            # seconds between two calls to the same host
    "api.dexscreener.com": 0.35, "api.rugcheck.xyz": 1.0, "api.geckoterminal.com": 6.0, "api.coingecko.com": 8.0, "api.exchange.coinbase.com": 0.2,
    "api.kraken.com": 1.1, "data-api.binance.vision": 0.12, "coins.llama.fi": 0.5, "api.mainnet-beta.solana.com": 0.45, "solana-rpc.publicnode.com": 0.12,
    "mainnet.base.org": 0.25, "base-rpc.publicnode.com": 0.2,
}
_next, _lock, log = {}, threading.Lock(), {}


def _wait(host):
    with _lock:
        now = time.time()
        at = max(now, _next.get(host, 0))
        _next[host] = at + GAP.get(host, 1.0)
    if at > now:
        time.sleep(at - now)


def _hold(host, secs):
    with _lock:
        _next[host] = max(_next.get(host, 0), time.time() + secs)


def fetch(url, body=None, tries=4, timeout=25):
    """Parsed JSON, or None after the last try. A 403 / 404 is an answer: not retried. log[host] = last status, for sources.json."""
    host = urllib.parse.urlsplit(url).netloc
    data = None if body is None else json.dumps(body).encode()
    for n in range(tries):
        _wait(host)
        try:
            rq = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"})
            with urllib.request.urlopen(rq, timeout=timeout) as r:
                out = json.loads(r.read())
            log[host] = (200, int(time.time()))
            return out
        except urllib.error.HTTPError as e:
            log[host] = (e.code, int(time.time()))
            if e.code in (400, 401, 403, 404, 451):
                return None
            _hold(host, min(60, (5 if e.code == 429 else 2) * 2 ** n))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            log[host] = (0, int(time.time()))
            _hold(host, 2 * 2 ** n)
    return None


def rpc(url, method, params, tries=4):
    """A read from a public chain node. (ok, result): ok False = the node did not answer, which is not the same as 'nothing there'."""
    for n in range(tries):
        r = fetch(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=2)
        if isinstance(r, dict) and "result" in r:
            return True, r["result"]
        if isinstance(r, dict) and "error" in r and "limit" not in str(r["error"]).lower():
            return False, r["error"]
        time.sleep(1 + n)
    return False, None
