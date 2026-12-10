"""The bot server's web port never dies silently again (night-pcfix 2026-12-10).

What happened (2026-11-25, 2026-12-08, 2026-12-09 22:28 ET): the server process stayed alive, its event loop kept running, but
nothing answered on the port. On Windows uvicorn runs asyncio's ProactorEventLoop, and in CPython's
asyncio/proactor_events.py `_start_serving` ANY OSError from an accept (e.g. "[WinError 64] The specified network name is no
longer available", a client that vanished mid-handshake: Wi-Fi / Tailscale blip) is logged as "Accept failed on a socket" and
the LISTENING socket is closed for good. The selector loop (selector_events._accept_connection) logs the same error and keeps
listening. Because the loop itself still ran, faulthandler never dumped a stack and the cause looked "unknown"; the hang guard
(engine/hang_guard.py) brought it back by a restart once flat (Dec 9: down 22:28-22:35).

Three small parts, none of them trading:
  * loop_choice(): on Windows the server runs uvicorn with the selector loop ("asyncio:SelectorEventLoop", a loop-factory import
    string uvicorn >= 0.36 accepts; requirements.txt pins 0.54.0). An older uvicorn (no Config.get_loop_factory: a custom string
    would stop the server at start) or LE_SELECTOR_LOOP=0 (the rollback switch) keeps uvicorn's own choice ("auto").
    Nothing in server.py's event loop uses asyncio subprocesses or pipes (the proactor-only features); the server's subprocesses
    are plain subprocess.Popen / run, and engine/tradovate.py runs its own asyncio.run in its own thread (not this loop).
  * install(loop): the server loop's exception handler also writes the accept failure to logs/listener_fault.json
    ({t, loop, msg, exc, closed}; closed = the proactor closed the listener), then hands the context to the previous handler /
    asyncio's default (so the log line stays exactly as before).
  * describe(): "web port closed: Accept failed (OSError: [WinError 64] ...)" for the hang guard's phone line and the dead-man's
    "why" (engine/deadman.why_down), so the next one names its own cause.
Never: an order, arming, a restart of its own. Tests: tests/test_listener_guard.py.
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAULT_REL = os.path.join("logs", "listener_fault.json")
SELECTOR = "asyncio:SelectorEventLoop"
MAX_AGE_S = 6 * 3600
MIN_GAP_S = 60           # red team 2026-12-10: the same fault is written at most once a minute (an accept-error storm on the
_LASTW: dict = {}        # selector loop never turns into a file write + Windows-lock retries on every accept, in the loop thread)


def loop_choice(platform: str | None = None, env=None, config_cls=None) -> tuple:
    """(uvicorn loop=..., one-line note). Windows + a uvicorn with loop factories -> the selector loop; else 'auto' (unchanged)."""
    platform = sys.platform if platform is None else platform
    e = os.environ if env is None else env
    if not str(platform).startswith("win"):
        return "auto", ""
    if str(e.get("LE_SELECTOR_LOOP", "1")).strip().lower() in ("0", "off", "false", "no"):
        return "auto", "LE_SELECTOR_LOOP=0: uvicorn's own loop (proactor)"
    if config_cls is None:
        try:
            import uvicorn
            config_cls = uvicorn.Config
        except Exception:  # noqa: BLE001
            return "auto", "uvicorn not importable"
    if not hasattr(config_cls, "get_loop_factory"):
        return "auto", "uvicorn too old for a loop factory (< 0.36): its own loop (proactor)"
    return SELECTOR, "selector event loop (a failed accept never closes the web port)"


def _is_accept_fault(ctx: dict) -> bool:
    exc = ctx.get("exception")
    if not isinstance(exc, OSError):
        return False
    msg = str(ctx.get("message") or "")
    if msg.startswith("Accept failed") or "accept()" in msg:
        return True
    h = ctx.get("handle")
    return h is not None and "_accept_connection" in repr(h)


def record(ctx: dict, loop_name: str = "", root: str = ROOT, now: float | None = None) -> dict | None:
    """Write the accept failure to logs/listener_fault.json (only accept failures; never raises). Returns the record or None."""
    try:
        if not _is_accept_fault(ctx):
            return None
        exc = ctx.get("exception")
        msg = str(ctx.get("message") or "")
        rec = {"t": int(time.time() if now is None else now), "loop": str(loop_name)[:40], "msg": msg[:80],
               "exc": f"{exc.__class__.__name__}: {exc}"[:160],
               "closed": msg.startswith("Accept failed")}   # proactor_events: the listening socket is closed right after this
        p = os.path.join(root, FAULT_REL)
        prev = _LASTW.get(root)
        if prev and abs(rec["t"] - prev[0]) < MIN_GAP_S and prev[1:] == (rec["closed"], rec["exc"]) and os.path.isfile(p):
            return None                                   # the same fault < 1 min ago is already on file
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(rec, fh)
        from .fsutil import replace as _replace          # Windows / OneDrive lock: retries (tests.test_selfheal rule)
        _replace(p + ".tmp", p)
        _LASTW[root] = (rec["t"], rec["closed"], rec["exc"])
        return rec
    except Exception:  # noqa: BLE001
        return None


def install(loop, root: str = ROOT) -> bool:
    """Chain a recorder in front of the loop's exception handler. The previous handler (or asyncio's default) still runs."""
    try:
        prev = loop.get_exception_handler()
        name = type(loop).__name__

        def _handler(lp, ctx):
            record(ctx, name, root)
            if prev is not None:
                prev(lp, ctx)
            else:
                lp.default_exception_handler(ctx)

        loop.set_exception_handler(_handler)
        return True
    except Exception:  # noqa: BLE001
        return False


def last(root: str = ROOT, now: float | None = None, since: float | None = None) -> dict | None:
    """The last recorded accept failure, if it is newer than `since` (default: MAX_AGE_S ago). None otherwise."""
    try:
        with open(os.path.join(root, FAULT_REL), encoding="utf-8") as fh:
            rec = json.load(fh)
        now = time.time() if now is None else now
        t = float(rec.get("t") or 0)
        if t < (now - MAX_AGE_S if since is None else since):
            return None
        return rec
    except Exception:  # noqa: BLE001
        return None


def describe(root: str = ROOT, now: float | None = None, since: float | None = None) -> str:
    """One short line naming the cause, or ''."""
    rec = last(root, now, since)
    if not rec:
        return ""
    head = "web port closed: Accept failed" if rec.get("closed") else "accept error (port kept)"
    return f"{head} ({rec.get('exc') or '?'})"[:160]
