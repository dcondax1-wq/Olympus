"""Polite public Kalshi GET for tonight's research (no key, GET only). Retries 429 / 5xx / network errors with backoff,
so a shared, rate-limited connection slows the harvest down instead of breaking it."""
from __future__ import annotations
import json, random, time, urllib.error, urllib.parse, urllib.request

BASE = "https://api.elections.kalshi.com/trade-api/v2"
UA = "python-research-client/1.0"
_last = [0.0]
GAP = 0.7


def http(url, timeout=15, tries=6):
    """(status, bytes) like engine.kalshi_adapt.Public's http, but 429 / 5xx / errors are retried here with backoff."""
    for i in range(tries):
        w = _last[0] + GAP - time.monotonic()
        if w > 0:
            time.sleep(w)
        _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return e.code, b""
            code = e.code
        except Exception:  # noqa: BLE001
            code = 0
        time.sleep(min(60, 2 * (2 ** i)) * (0.75 + 0.5 * random.random()))
    return code, b""


def get(path, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None}) if params else "")
    st, body = http(url)
    if st != 200:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except ValueError:
        return None
