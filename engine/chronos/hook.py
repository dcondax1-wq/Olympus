"""install(bot): CHRONOS on the running bot, without one line changed in engine/live.py.

Wraps, on the bot INSTANCE (the class and every other bot stay as they are):
    poll_once         one {"k": "poll"} waterfall row per poll: why it ran (timer / event), wake_ms (when its wait ended),
                      start_ms, lit [start, end] (engine.lit_live.run: the strategy calculation), route [start, end]
                      (_route_signals: order prepared -> handed to NinjaTrader), atlas [start, end] (_account_b_tick),
                      end_ms, the bars it saw (bar_t = newest 5m bar open, bar1_t = newest 1m bar open), lit_ms / poll_ms, and
                      the entries it routed [{entry_t, t, who}]. Broker send / ack / fill come from the PC's own order logs
                      (engine.datapipe.day_fills) in the report.
    _sleep_s          ONLY with LE_CHRONOS_WAKE=1 (default OFF): the wait for the next poll also ends the moment a new closed
                      1m / 5m bar's journal line lands (at a 5-minute boundary it waits up to 1 s more for the companion bar
                      of the same close), and the +2 s timer poll right after such an event poll is skipped (same bars). The
                      +2 s / +32 s timer stays the fallback; an unhealthy journal (no line for 3 min, the reader stopped) =
                      the timer exactly as before.
Every wrapper is try/except around the bot's own call: a CHRONOS problem never changes what the bot does.
"""
from __future__ import annotations

import threading
import time

from . import trace_enabled, wake_enabled
from .ingest import LOG_DIR, Ingestor

_TL = threading.local()
STATE = {"ing": None, "lit_wrapped": False, "last_ev_close": None, "pending": None}


def _ms() -> int:
    return int(time.time() * 1000)


def _stamp(name):
    """Wrap a bound method: [start_ms, end_ms] of its call inside the current poll's row."""
    def deco(orig):
        def f(*a, **k):
            row = getattr(_TL, "row", None)
            if row is None:
                return orig(*a, **k)
            s = _ms()
            try:
                return orig(*a, **k)
            finally:
                try:
                    row.setdefault(name, [s, _ms()])
                except Exception:
                    pass
        f._chronos = True
        return f
    return deco


def _ledger_len(bot):
    out = []
    for led in (getattr(bot, "ledger", None), getattr(getattr(bot, "acct_b", None), "ledger", None)):
        out.append(len(led) if isinstance(led, list) else 0)
    return out


def _new_entries(bot, before):
    rows = []
    for i, led in enumerate((getattr(bot, "ledger", None), getattr(getattr(bot, "acct_b", None), "ledger", None))):
        if not isinstance(led, list):
            continue
        for r in led[before[i] if i < len(before) else 0:]:
            try:
                if r.get("side") in ("buy", "sell") and r.get("entry_t"):
                    rows.append({"entry_t": int(r["entry_t"]), "t": r.get("t"), "who": "lit" if i == 0 else "atlas",
                                 "ok": (r.get("result") or {}).get("ok")})
            except Exception:
                continue
    return rows


def _poll_wrapper(bot, orig):
    ing = STATE["ing"]

    def poll_once(*a, **k):
        p = STATE.get("pending") or {}
        STATE["pending"] = None
        row = {"k": "poll", "why": p.get("why", "timer"), "wake_ms": p.get("wake_ms"), "start_ms": _ms()}
        if ing is not None:
            STATE["poll_counter"] = ing.counter     # a bar landing after this poll started wakes the next one at once
        if p.get("ev"):
            row["ev"] = p["ev"]
        try:
            before = _ledger_len(bot)
        except Exception:
            before = [0, 0]
        _TL.row = row
        try:
            return orig(*a, **k)
        except Exception as e:
            row["error"] = e.__class__.__name__
            raise
        finally:
            _TL.row = None
            try:
                row["end_ms"] = _ms()
                h = getattr(bot, "health", None) or {}
                row.update({"bar_t": h.get("last_bar_t"), "bar1_t": h.get("last_1m_bar_t"), "lit_ms": h.get("lit_ms"),
                            "poll_ms": h.get("poll_ms"), "blocked": h.get("feed_block")})
                ent = _new_entries(bot, before)
                if ent:
                    row["entries"] = ent
                if ing is not None:
                    ing._log(row)
                    h["chronos"] = ing.status()
            except Exception:
                pass
    poll_once._chronos = True
    return poll_once


def _sleep_wrapper(bot, orig):
    ing = STATE["ing"]

    def _sleep_s(*a, **k):
        w = orig(*a, **k)
        try:
            STATE["pending"] = {"why": "timer"}
            if not wake_enabled() or ing is None or w <= 0.05 or (bot.cfg or {}).get("data_source") != "ninjatrader" \
                    or not ing.healthy():
                return w
            now = float(bot.clock())
            target = now + w
            last = STATE.get("last_ev_close")
            if last is not None and last < target <= last + 10:
                # the timer's +2 s poll of a boundary an event poll already handled (same bars): wait for the next one
                from engine.live import next_wake
                target = next_wake(last + 10, (bot.cfg or {}).get("poll_offsets") or (2.0, 32.0))
            since = STATE.get("poll_counter", ing.counter)
            sym_ok = lambda e: int(e.get("tf") or 0) in (1, 5) and (last is None or _close(e) > last)
            ev = None
            while ev is None and not bot.stop_flag.is_set():
                left = target - float(bot.clock())
                if left <= 0:
                    break
                ev = ing.wait_new(since, min(left, 0.5), pred=sym_ok)
            if ev is None:
                return max(0.0, target - float(bot.clock()))
            close = _close(ev)
            if close % 300 == 0:              # a 5-minute boundary: the 1m and 5m bars of this close come as two lines
                other = 5 if int(ev["tf"]) == 1 else 1
                ing.wait_new(since, 1.0, pred=lambda e: int(e.get("tf") or 0) == other and _close(e) == close)
            STATE["last_ev_close"] = close
            STATE["pending"] = {"why": "event", "wake_ms": _ms(),
                                "ev": {"root": ev.get("root"), "tf": ev.get("tf"), "bar_open": ev.get("bar_open"),
                                       "py_recv_ms": ev.get("py_recv_ms")}}
            return 0.0
        except Exception:
            return w
    _sleep_s._chronos = True
    return _sleep_s


def _close(ev) -> int:
    return int(ev["bar_open"]) + 60 * int(ev["tf"])


def _wrap_lit():
    if STATE["lit_wrapped"]:
        return
    from engine import lit_live
    if not getattr(lit_live.run, "_chronos", False):
        lit_live.run = _stamp("lit")(lit_live.run)
    STATE["lit_wrapped"] = True


def install(bot, folder: str | None = None, log_dir: str | None = LOG_DIR, force: bool = False) -> bool:
    """Start the journal reader and wrap the bot's poll (see the module doc). True when installed. Never raises."""
    try:
        if not (force or trace_enabled()):
            return False
        if getattr(getattr(bot, "poll_once", None), "_chronos", False):
            return True
        ing = STATE["ing"] or Ingestor(folder=folder, log_dir=log_dir).start()
        STATE["ing"] = ing
        bot._chronos = ing
        for name, label in (("_route_signals", "route"), ("_account_b_tick", "atlas")):
            f = getattr(bot, name, None)
            if callable(f) and not getattr(f, "_chronos", False):
                setattr(bot, name, _stamp(label)(f))
        _wrap_lit()
        bot.poll_once = _poll_wrapper(bot, bot.poll_once)
        bot._sleep_s = _sleep_wrapper(bot, bot._sleep_s)
        return True
    except Exception as e:
        try:
            print(f"[chronos] off: {e.__class__.__name__}: {e}", flush=True)
        except Exception:
            pass
        return False
