"""Read-only client for Kalshi's public market data. GET only: no key, no login, no way to send an order from here."""
from __future__ import annotations

import email.utils
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config


class ApiError(Exception):
    def __init__(self, status, msg):
        super().__init__(f"{status}: {msg}")
        self.status = status


class OutOfTime(ApiError):
    def __init__(self):
        super().__init__(0, "the time budget for this run is used")


def _http(url, headers, timeout):
    """(status, headers, bytes). The one place that touches the network; tests replace it."""
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read()


def _sec(x):
    """A header's seconds as a sane number; anything else is 0."""
    try:
        return min(60.0, max(0.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


class Client:
    def __init__(self, cfg=None, http=_http, clock=time.monotonic, sleep=time.sleep, wall=time.time):
        c = (cfg or config.load())["api"]
        self.base, self.gap = c["base"].rstrip("/"), 1.0 / c["per_second"]
        self.timeout, self.retries = c["timeout"], c["retries"]
        self.headers = {"Accept": "application/json", "User-Agent": c["user_agent"]}
        self.http, self.clock, self.sleep, self.wall = http, clock, sleep, wall
        self.deadline = None                    # clock() value after which no new request starts
        self.stats = {"requests": 0, "ok": 0, "throttled": 0, "errors": 0}
        self.skew = None                        # Kalshi's clock minus ours, seconds
        self.age = 0.0
        self.last_ok = None                     # wall time of the last good answer
        self._next, self._slow = 0.0, 1.0

    # -------------------------------------------------------------- transport
    def _wait(self, extra=0.0):
        t = max(self._next, self.clock() + extra)
        if self.deadline is not None and t > self.deadline:
            raise OutOfTime()
        if t > self.clock():
            self.sleep(t - self.clock())
        self._next = max(self.clock(), t) + self.gap * self._slow

    def get(self, path, params=None, **kw):
        """GET one public path. Lists become repeated parameters. Backs off on 429 and 5xx, honours Retry-After."""
        q = {**(params or {}), **kw}
        q = [(k, x) for k, v in q.items() if v is not None for x in (v if isinstance(v, (list, tuple)) else [v])]
        q = [(k, str(v).lower() if isinstance(v, bool) else v) for k, v in q]
        url = self.base + "/" + path.lstrip("/") + ("?" + urllib.parse.urlencode(q) if q else "")
        extra, last = 0.0, "no answer"
        status = 0
        for n in range(self.retries + 1):
            self._wait(extra)
            self.stats["requests"] += 1
            try:
                status, hdr, body = self.http(url, self.headers, self.timeout)
            except (OSError, TimeoutError) as e:
                status, hdr, body = 0, {}, str(e).encode()
            hdr = {k.lower(): v for k, v in hdr.items()}
            if status == 200:
                try:
                    out = json.loads(body)
                except ValueError:
                    status, last = 0, "the answer was not JSON"
                else:
                    self.stats["ok"] += 1
                    self._slow = max(1.0, self._slow * 0.8)
                    self.last_ok = self.wall()
                    self.age = _sec(hdr.get("age"))         # Kalshi's CDN may answer from a cache: how old this answer already was
                    if hdr.get("date"):
                        try:
                            self.skew = email.utils.parsedate_to_datetime(hdr["date"]).timestamp() - self.last_ok
                        except (ValueError, TypeError):
                            pass
                    return out
            elif status == 429:
                self.stats["throttled"] += 1
                self._slow = min(2.5, self._slow * 1.4)
                last = "too many requests"
            elif status and status < 500:
                self.stats["errors"] += 1
                raise ApiError(status, body[:200].decode("utf-8", "replace"))
            else:
                last = body[:200].decode("utf-8", "replace")
            ra = max(_sec(hdr.get("retry-after")), _sec(hdr.get("x-ratelimit-reset")))
            extra = max(ra, min(30.0, 0.8 * 2 ** n) * (0.75 + random.random() / 2))
        self.stats["errors"] += 1
        raise ApiError(status, last)

    def pages(self, path, key, params=None, limit=200, max_pages=None, **kw):
        """Every row of a cursor-paged list, one at a time."""
        q, n = {**(params or {}), **kw, "limit": limit}, 0
        while True:
            d = self.get(path, q)
            yield from d.get(key) or []
            n += 1
            if not d.get("cursor") or (max_pages and n >= max_pages):
                return
            q["cursor"] = d["cursor"]

    # -------------------------------------------------------------- the calls we use
    def status(self):
        return self.get("exchange/status")

    def events(self, status="open", nested=True, **kw):
        return self.pages("events", "events", status=status, with_nested_markets=nested, **kw)

    def event(self, ticker, nested=True):
        return self.get(f"events/{ticker}", with_nested_markets=nested)["event"]

    def market(self, ticker):
        return self.get(f"markets/{ticker}")["market"]

    def markets(self, tickers=None, **kw):
        """All markets for a filter, or up to any number of tickers (asked 100 at a time)."""
        if tickers is None:
            yield from self.pages("markets", "markets", **kw)
            return
        tickers = list(tickers)
        for i in range(0, len(tickers), 100):
            yield from self.get("markets", tickers=",".join(tickers[i:i + 100]), limit=1000).get("markets") or []

    def series_list(self, **kw):
        return self.get("series", **kw).get("series") or []

    def series(self, ticker):
        return self.get(f"series/{ticker}")["series"]

    def event_fee_changes(self, **kw):
        return self.get("events/fee_changes", **kw)

    def orderbook(self, ticker):
        return self.get(f"markets/{ticker}/orderbook")

    def orderbooks(self, tickers):
        """{ticker: raw book} for any number of tickers, 100 a request."""
        out, tickers = {}, list(dict.fromkeys(tickers))
        for i in range(0, len(tickers), 100):
            for b in self.get("markets/orderbooks", tickers=tickers[i:i + 100]).get("orderbooks") or []:
                out[b["ticker"]] = b
        return out

    def candles(self, series, ticker, start_ts, end_ts, period=60):
        return self.get(f"series/{series}/markets/{ticker}/candlesticks", start_ts=int(start_ts), end_ts=int(end_ts),
                        period_interval=period).get("candlesticks") or []

    def trades(self, ticker=None, **kw):
        return self.pages("markets/trades", "trades", ticker=ticker, **kw)
