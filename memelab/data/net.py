"""One polite way out: a pause per host, back off on 429, and a clear None when a source will not answer (never a guess)."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    import fcntl
except ImportError:                # Windows: one collector at a time there
    fcntl = None

UA = "Mozilla/5.0 (compatible; research-reader/1.0)"
GAP = {                            # seconds between two calls to the same host
    "api.dexscreener.com": 0.35, "api.rugcheck.xyz": 1.0, "api.geckoterminal.com": 6.0, "api.coingecko.com": 8.0, "api.exchange.coinbase.com": 0.2,
    "api.kraken.com": 1.1, "data-api.binance.vision": 0.12, "coins.llama.fi": 0.5, "api.mainnet-beta.solana.com": 0.5, "solana-mainnet.gateway.tatum.io": 0.3, "solana.api.pocket.network": 0.25, "solana-rpc.publicnode.com": 0.12,
    "mainnet.base.org": 0.25, "base-rpc.publicnode.com": 0.12,
}
SHORT = {"solana-mainnet.gateway.tatum.io": 2}           # a node that counts per second: two seconds off is enough
_lock, log = threading.Lock(), {}


def _slot(host, gap, hold=0.0):
    """Take the next free moment for this host, shared by every collector on this machine (a small locked file): two of them never go twice as fast."""
    p = os.path.join(tempfile.gettempdir(), "memelab-pace-" + "".join(c if c.isalnum() else "-" for c in host))
    with _lock, open(p, "a+") as f:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            nxt = float(f.read() or 0)
        except ValueError:
            nxt = 0.0
        now = time.time()
        at = max(now, min(nxt, now + 90))
        f.seek(0)
        f.truncate()
        f.write(repr(max(at, now + hold) if hold else at + gap))
    return at - now


def _wait(host):
    s = _slot(host, GAP.get(host, 1.0))
    if s > 0:
        time.sleep(s)


def _hold(host, secs):
    _slot(host, 0, secs)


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
            _hold(host, min(60, (SHORT.get(host, 5) if e.code == 429 else 2) * 2 ** n))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            log[host] = (0, int(time.time()))
            _hold(host, 2 * 2 ** n)
    return None


def rpc(url, method, params, tries=4):
    """A read from a public chain node. (ok, result): ok False = the node did not answer, which is not the same as 'nothing there'."""
    for n in range(tries):
        r = fetch(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=1, timeout=15)
        if isinstance(r, dict) and "result" in r:
            return True, r["result"]
        if isinstance(r, dict) and "error" in r and "limit" not in str(r["error"]).lower():
            return False, r["error"]
        time.sleep(1 + n)
    return False, None
