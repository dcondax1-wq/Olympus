"""The plugin interface. Put a file in kalshilab/strategies/ with a class that has `id`, `name`, `level` and `scan(ctx)`.

`scan` returns a list of signals. A signal is a dict; the strategy only has to say what it believes, the engine prices it on the real
order book, adds the exact fee, sizes it and decides:
    ticker   market ticker             side   "YES" | "NO"
    fair     chance this SIDE wins     lo, hi its range (without a range the engine watches it but never sizes it)
    why, evidence, fails               plain words
  optional: event, title, contract, category, group (what wins and loses together), level, source, order, cancel, legs (a set, see builtin/ladder.py)
"""
from __future__ import annotations

import importlib
import importlib.util
import inspect
import os
import pkgutil
import traceback
from datetime import datetime, timedelta, timezone

from . import config
from .pricing import Book, fee_model

LEVELS = {0: "speculative", 1: "theoretically valid", 2: "historically supported", 3: "out-of-sample supported", 4: "forward validated", 5: "live validated"}


class Strategy:
    id = ""
    name = ""
    level = 0            # evidence level 0-5 (the brief, section 14)
    info: dict = {}      # hypothesis, edge, evidence, data, risk, capital, scale, competition, fails, verdict, rank, numbers (for the page)

    def scan(self, ctx) -> list:
        raise NotImplementedError


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def when(s):
    """An API time as an aware datetime, or None."""
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


class Ctx:
    """What a strategy gets: api (kalshilab.api.Client), store, cfg, now (aware UTC datetime), events (open events with nested markets)."""

    def __init__(self, api, store, cfg, now=None, events=None, series=None, overrides=None):
        self.api, self.store, self.cfg = api, store, cfg
        self._now = now
        self.events = events or []
        self.series = series or {}
        self.overrides = overrides or {}
        self.books: dict = {}
        self.rejected: dict = {}
        self.by_event = {e["event_ticker"]: e for e in self.events}
        self.by_market = {m["ticker"]: (m, e) for e in self.events for m in e.get("markets") or []}

    @property
    def now(self):
        return self._now or datetime.now(timezone.utc)

    def reject(self, why, n=1):
        self.rejected[why] = self.rejected.get(why, 0) + n

    def quote(self, m):
        """(best YES bid, its size, best YES ask, its size) from the listing; None where nobody quotes a whole contract."""
        b, a = num(m.get("yes_bid_dollars")), num(m.get("yes_ask_dollars"))
        bn, an = num(m.get("yes_bid_size_fp")) or 0.0, num(m.get("yes_ask_size_fp")) or 0.0
        return (b if b and bn >= 1 else None, bn, a if a and a < 1 and an >= 1 else None, an)

    def tradable(self, m) -> bool:
        s = self.cfg["scan"]
        t = when(m.get("close_time"))
        return (m.get("status") == "active" and m.get("market_type", "binary") == "binary" and t is not None
                and self.now + timedelta(minutes=s["min_close_min"]) < t < self.now + timedelta(days=s["max_days"]))

    def fees(self, event):
        """The fee rule for an event dict (its series' type and multiplier, or the event's own override)."""
        st = event.get("series_ticker") or ""
        if st not in self.series:
            key = "series:" + st
            got = self.store.get(key, 86400) if self.store else None
            if got is None:
                got = self.api.series(st)
                if self.store:
                    self.store.put(key, got)
            self.series[st] = got
        # the event's own override (part of the event itself) wins; a market's fee waiver is ignored, which can only overstate our cost
        own = event if event.get("fee_type_override") or event.get("fee_multiplier_override") is not None else None
        return fee_model(self.cfg, self.series[st], self.overrides.get(event.get("event_ticker")) or own)

    def load_books(self, tickers, fresh=False):
        """Fetch books not already held (or all of them again when `fresh`)."""
        import time
        old = self.cfg["scan"]["max_book_age_s"]
        need = [t for t in dict.fromkeys(tickers) if fresh or t not in self.books or time.time() - self.books[t].at > old]
        for i in range(0, len(need), 100):
            part = need[i:i + 100]
            raw = self.api.orderbooks(part)
            at = time.time() - getattr(self.api, "age", 0.0)
            for t in part:
                self.books[t] = Book.parse(raw.get(t) or {}, t, at)
            if self.store:
                self.store.add_books(raw, at)
        return {t: self.books[t] for t in dict.fromkeys(tickers) if t in self.books}

    def book(self, ticker):
        return self.load_books([ticker])[ticker]


def _classes(mod):
    for _, c in inspect.getmembers(mod, inspect.isclass):
        if c.__module__ == mod.__name__ and callable(getattr(c, "scan", None)) and getattr(c, "id", ""):
            yield c


def load_strategies(folder=None):
    """(strategies, problems). Built-ins first, then every plugin file. One broken plugin never stops the others."""
    found, bad = {}, []
    folder = folder or os.path.join(config.PKG, "strategies")
    jobs = [("kalshilab.builtin.ladder", None)]
    if os.path.isdir(folder):
        for m in pkgutil.iter_modules([folder]):
            if not m.name.startswith("_"):
                own = os.path.abspath(folder) == os.path.join(config.PKG, "strategies")
                jobs.append((f"kalshilab.strategies.{m.name}" if own else f"_klplug_{m.name}", None if own else os.path.join(folder, m.name + ".py")))
    for name, path in jobs:
        try:
            if path:
                spec = importlib.util.spec_from_file_location(name, path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            else:
                mod = importlib.import_module(name)
            for c in _classes(mod):
                s = c()
                if s.id in found:
                    bad.append({"id": s.id, "error": f"two strategies use the id {s.id!r}; kept the first"})
                else:
                    found[s.id] = s
        except Exception as e:  # noqa: BLE001  a plugin may fail in any way
            bad.append({"id": name.rsplit(".", 1)[-1], "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc(limit=3)})
    return list(found.values()), bad
