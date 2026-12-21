"""Shared bits of the stock lab: paths, polite HTTP for SEC + Tiingo, small cache helpers.

SEC: plain User-Agent, < 10 requests/second (we pace at ~8/s). Tiingo: header "Authorization: Token PROXY" (the
network proxy swaps in the real key; this file never holds a key). Never Yahoo / Stooq / FRED, never a browser UA.
"""
from __future__ import annotations

import gzip
import json
import os
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.environ.get("STOCKS_CACHE", os.path.join(ROOT, "data", "stocks_cache"))   # gitignored
RESEARCH = os.path.join(ROOT, "research", "stocks")
OUT_JSON = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "stock_factors.json")   # money/ is private (gitignored)
UA = "Olympus-research/1.0 research@olympus.invalid"
TIINGO = "https://api.tiingo.com"

_lock = threading.Lock()
_last = [0.0]


class HttpError(Exception):
    def __init__(self, code, msg=""):
        super().__init__(f"HTTP {code} {msg}"[:200])
        self.code = code


def _pace(min_gap: float):
    with _lock:
        wait = _last[0] + min_gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()


def http_get(url: str, headers: dict | None = None, timeout: int = 60, tries: int = 3, min_gap: float = 0.0) -> bytes:
    """GET with retries on network errors / 429 / 5xx. Raises HttpError on a final HTTP error."""
    err = None
    for i in range(tries):
        if min_gap:
            _pace(min_gap)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip", **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return body
        except urllib.error.HTTPError as e:
            err = HttpError(e.code, (e.read() or b"")[:200].decode("utf-8", "replace"))
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (i + 1) * (5 if e.code == 429 else 1))
                continue
            raise err
        except Exception as e:  # noqa: BLE001  network hiccup
            err = e
            time.sleep(2 * (i + 1))
    raise err if isinstance(err, HttpError) else HttpError(None, str(err))


def sec_get(url: str) -> bytes:
    return http_get(url, min_gap=0.125)          # <= 8 requests/second


def sec_json(url: str):
    return json.loads(sec_get(url).decode("utf-8"))


def tiingo_get(path: str):
    """Tiingo JSON. The proxy injects the real key in place of PROXY."""
    return json.loads(http_get(TIINGO + path, headers={"Authorization": "Token PROXY", "Content-Type": "application/json"},
                               timeout=60, tries=2).decode("utf-8"))


def tiingo_ok() -> tuple[bool, str]:
    """One cheap request: does Tiingo answer with data? -> (ok, why)."""
    try:
        d = tiingo_get("/tiingo/daily/spy")
        return (bool(d.get("ticker")), "ok")
    except HttpError as e:
        return False, str(e)
    except Exception as e:  # noqa: BLE001
        return False, f"{e.__class__.__name__}: {e}"[:200]


def cpath(*parts) -> str:
    p = os.path.join(CACHE, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def read_json(path, default=None):
    try:
        if path.endswith(".gz"):
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                return json.load(fh)
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def write_json(path, obj, indent=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    if path.endswith(".gz"):
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"))
    else:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=indent, separators=(",", ": ") if indent else (",", ":"))
            fh.write("\n")
    os.replace(tmp, path)
