"""No command prompt (owner 2026-12-03 night: "I must never touch a command prompt / .bat again").

ONE small module behind the phone page /add-account/ (Accounts + Control list) and the Telegram commands (engine/tg_cmd.py), so both
do exactly the same thing with the same checks. Everything reuses existing code: engine/account_cli (list / remove), engine/keepalive,
engine/alert_bus + tools/alerts_setup (test / on / off), engine/go.sync_clock + engine/self_heal.clock_drift, and the running
engine/remote_ctl.RemoteControl for the control commands (same gates: flat, update / restart window, each id once).

Never here: arming, a start, an order. keep-alive ON lets the bot place a REAL 1-MNQ order, so it needs the owner's typed phrase
(KEEP ALIVE ON, the .bat's own phrase) and is only reachable from the private page, never from Telegram. Remove is refused while any
position or armed setup is open. No account id or secret is ever put in a reply: Names are masked to the last 4.
Tests: python -X utf8 -m tests.test_nocmd
"""
from __future__ import annotations

import contextlib
import io
import os
import re
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEPALIVE_PHRASE = "KEEP ALIVE ON"
CONTROL_OPS = ("status", "update", "restart", "pause", "resume", "flatten", "stop", "kill", "keepalive_off", "keepalive_on",
               "alerts_test", "alerts_on", "alerts_off", "clock_status", "clock_sync")
CONFIRM_OPS = ("restart", "flatten", "stop", "kill", "keepalive_on")          # the page asks "sure?" first
TO_RC = {"status": "status", "update": "update", "restart": "restart", "resume": "resume_entries", "flatten": "flatten",
         "stop": "stop", "kill": "kill"}


def mask(name) -> str:
    s = str(name or "").strip()
    return s if len(s) <= 4 else ".." + s[-4:]


# ------------------------------------------------------------------------------------------------ accounts
def rows() -> list:
    from engine import account_cli as ac
    return list(ac.inventory())


def accounts_view(inv=None) -> list:
    """[{n, id, name (masked), plan, stage, bots, armed, sim, text}] numbered from 1, in inventory order."""
    from engine import account_cli as ac
    inv = rows() if inv is None else inv
    out = []
    for i, r in enumerate(inv, 1):
        plan = ac.PLANS.get(r.get("plan"), {}).get("label", str(r.get("plan")))
        arm = "practice" if r.get("sim") else "armed" if r.get("armed") else "not armed"
        out.append({"n": i, "id": str(r.get("id") or ""), "name": mask(r["name"]), "plan": plan, "stage": r.get("stage"),
                    "bots": r.get("bots"), "armed": r.get("armed"), "sim": bool(r.get("sim")),
                    "text": f"{i}. {plan} {r.get('stage')} {mask(r['name'])} - {arm}"})
    return out


def accounts_text(inv=None) -> str:
    from engine import account_cli as ac
    inv = rows() if inv is None else inv
    v = accounts_view(inv)
    if not v:
        return "No accounts yet. Add one on the Add account page."
    return "\n".join([x["text"] for x in v] + [ac.slots_text(inv), "Remove one: /remove 2 (the number), then tap /removeyes."])


def resolve(token, inv=None) -> tuple:
    """(row | None, why). token = the list number, the account id, or the last 4 of the Name (case free). Exactly one must match."""
    inv = rows() if inv is None else inv
    raw = str(token or "").strip().lower()
    t = raw.lstrip(".")
    if not t:
        return None, "say which one: its number from /accounts (for example /remove 2)"
    # a bare 1-2 digit number (no leading zero, no dots) is the list number; anything else ("..0001", "0001") is the Name's last digits,
    # so the last 4 of a Name can never be mistaken for row 1
    if raw.isdigit() and len(raw) <= 2 and raw[0] != "0":
        return (inv[int(raw) - 1], None) if 1 <= int(raw) <= len(inv) else (None, "no such number: see /accounts")
    hit = [r for r in inv if t == str(r.get("id") or "").lower() or (len(t) >= 3 and r["name"].lower().endswith(t))]
    if len(hit) == 1:
        return hit[0], None
    if len(hit) > 1:
        return None, "more than one account ends like that: use its number from /accounts"
    return None, "no such account: see /accounts"


def flat_why(bot=None, flat_fn=None) -> str | None:
    """None = flat (or no bot in this process); else why remove must wait. An unknown answer blocks (never guess)."""
    try:
        if flat_fn is not None:
            return flat_fn()
        if bot is None:
            from engine import remote_ctl
            bot = getattr(remote_ctl.LAST, "bot", None)
        if bot is None:
            return None
        from engine.autoupdate import bot_flat_reason
        return bot_flat_reason(bot)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"


def remove(token, inv=None, flat_fn=None, remove_fn=None) -> dict:
    """Take one account off (engine/account_cli.remove = `engine.accounts remove`). Refused while a position / armed setup is open.
    {ok, say}. It takes effect at the next START; nothing here arms anything."""
    inv = rows() if inv is None else inv
    r, why = resolve(token, inv)
    if r is None:
        return {"ok": False, "say": f"[NOT REMOVED] {why}"}
    busy = flat_why(flat_fn=flat_fn)
    if busy:
        return {"ok": False, "say": f"[NOT REMOVED] the bot is not flat ({busy}). Nothing changed; try again when flat."}
    from engine import account_cli as ac
    out = (remove_fn or ac.remove)(r["name"])
    if not out.get("ok"):
        return {"ok": False, "say": f"[NOT REMOVED] {out.get('error') or 'it did not work'}"}
    say = str(out.get("say") or "no new trades on it after the next START.").replace(r["name"], mask(r["name"]))
    return {"ok": True, "say": f"[OK] removed {mask(r['name'])}: " + say}


# ------------------------------------------------------------------------------------------------ keep-alive / alerts / clock
def keepalive_status() -> str:
    try:
        from engine import keepalive as ka
        c = ka.load_config(None)
        on = sorted(k for k, v in (c.get("accounts") or {}).items() if v is True)
        return f"7-day keep-alive is ON for {len(on)} account(s)." if on else "7-day keep-alive is OFF for every account."
    except Exception as e:  # noqa: BLE001
        return f"keep-alive: could not read ({e.__class__.__name__})"


def keepalive_set(on: bool, phrase=None, run=None) -> dict:
    """OFF = always allowed (it only stops orders). ON = real 1-MNQ orders: only with the exact typed phrase (the .bat's own)."""
    if on and re.sub(r"\s+", " ", str(phrase or "").strip()).upper() != KEEPALIVE_PHRASE:
        return {"ok": False, "say": f"Keep-alive ON can place a real 1-MNQ order. Type {KEEPALIVE_PHRASE} exactly in the box first. Nothing changed."}
    from engine import keepalive as ka
    args = ["--on", "all", "--yes"] if on else ["--off", "all"]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = (run or ka.main)(args)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "say": f"[NOT DONE] keep-alive did not change ({e.__class__.__name__})"}
    first = (buf.getvalue().strip().splitlines() or [""])[0][:200]
    return {"ok": code == 0, "say": ("[OK] " if code == 0 else "[NOT DONE] ") + first}


def alerts_test() -> dict:
    from engine import alert_bus as AB
    res = AB.test_all(AB.config())
    chans = {ch: bool(r and r[0]) for ch, r in res.items()}
    if not chans:
        return {"ok": False, "say": "No alert channel is set up yet: open the Phone alerts page and connect Telegram."}
    txt = ", ".join(f"{ch} {'delivered' if ok else 'FAILED'}" for ch, ok in sorted(chans.items()))
    return {"ok": any(chans.values()), "say": f"Test alert: {txt}."}


def alerts_switch(on: bool, switch=None) -> dict:
    """ALERTS_ON.bat / ALERTS_OFF.bat (tools/alerts_setup.switch)."""
    try:
        if switch is None:
            import sys
            if ROOT not in sys.path:
                sys.path.insert(0, ROOT)
            from tools import alerts_setup as S
            switch = S.switch
        lines = []
        switch(on, say=lines.append)
        return {"ok": True, "say": "[OK] " + (lines[0] if lines else "done")}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "say": f"[NOT DONE] alerts switch failed ({e.__class__.__name__})"}


def clock_status(now=None, drift=None) -> dict:
    d = drift
    if d is None:
        try:
            from engine import self_heal as sh
            d = sh.clock_drift(ROOT, time.time() if now is None else now)
        except Exception:  # noqa: BLE001
            d = None
    if d is None:
        return {"ok": True, "say": "PC clock: no fresh reading yet (the bot checks it every few minutes). Try Sync clock."}
    bad = abs(d) > 5.0
    return {"ok": not bad, "say": f"PC clock is {abs(d):.1f} s {'behind' if d > 0 else 'ahead of'} internet time"
                                  + (": over the bot's 5 s limit, tap Sync clock." if bad else ": fine.")}


def clock_sync(fn=None) -> dict:
    """go.sync_clock: w32tm, else the OlympusClock task. The one-time FIX_CLOCK (administrator) stays on the PC."""
    try:
        from engine import go
        r = (fn or go.sync_clock)()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "say": f"[NOT DONE] clock sync failed ({e.__class__.__name__})"}
    return {"ok": bool(r.get("ok")), "say": str(r.get("say") or r.get("error") or "")[:240]}


# ------------------------------------------------------------------------------------------------ control list (page)
def control(op: str, body: dict | None = None, rc=None, now=None) -> dict:
    """The page's Control list. rc = the running RemoteControl (default remote_ctl.LAST). {ok, say}. Never raises."""
    body = body or {}
    op = str(op or "")
    if op not in CONTROL_OPS:
        return {"ok": False, "say": "[NOT DONE] no such control"}
    try:
        simple = {"keepalive_off": lambda: keepalive_set(False), "keepalive_on": lambda: keepalive_set(True, body.get("phrase")),
                  "alerts_test": alerts_test, "alerts_on": lambda: alerts_switch(True), "alerts_off": lambda: alerts_switch(False),
                  "clock_status": lambda: clock_status(now), "clock_sync": clock_sync}
        if op in simple:
            return simple[op]()
        if rc is None:
            from engine import remote_ctl
            rc = remote_ctl.LAST
        if rc is None:
            return {"ok": False, "say": "[NOT DONE] the bot server is not running here: open this page on the PC's bot server."}
        now = time.time() if now is None else now
        c = {"cmd": "pause" if op == "pause" else TO_RC[op], "id": f"pg-{int(now * 1000)}-{op}", "ts": int(now)}
        if op == "pause":
            c["until"] = "tomorrow"
        if op == "stop":
            c["now"] = False                      # stop once flat: never flattens by itself
        replies = []
        got = rc.run_external([c], now, reply=replies.append)
        if replies:
            return {"ok": True, "say": str(replies[-1])[:300]}
        if got:
            return {"ok": got[0][2] in ("done", "pending"), "say": f"{got[0][1]}: {got[0][2]}: {got[0][3]}"[:300]}
        return {"ok": False, "say": "[NOT DONE] the bot was busy with another command: tap again in a minute."}
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "say": f"[NOT DONE] {op} failed ({e.__class__.__name__})"}
