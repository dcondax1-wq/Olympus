"""Half-day halt backstop from OUTSIDE the bot server (night-pcfix 2026-12-10). Alert only: never an order, never arming.

Why: on a CME half day (2026-12-24: halt 13:15 ET; Thanksgiving Friday 13:15; Thanksgiving 13:00) MFFU counts a position held
past the halt as a breach (it does NOT close it for you: research/lit/mffu_rules.json, docs/ACCOUNT_RULES.md). Today every
protection lives INSIDE the server: the adapter's flat at halt - 5 min and engine/fast_alarm.halt_open (CLOSE THE TRADE NOW). A
hung / stopped / crashed server = no flatten and no alarm; engine/deadman acts only when flat and engine/hang_guard never kills
with a trade open. So this runs in the processes that live outside the server:
  * the 15-minute report task (tools/pc_report.main, every full run, before its lock / 5-minute gap), and
  * the 5-minute helper task LiquidityEngineOps (engine/ops_checks --tick), when it is installed,
sharing one de-dup file (logs/halfday_guard.json), so the two never send the same alert twice.

Each run: only on an early-close day (engine/cme_calendar.early_close), only inside two slots before the halt:
  a  [halt - 20, halt - 10) min   (13:15 halt: 12:55-13:05)  "a trade is open, the halt is at 13:15"
  b  [halt - 10, halt)            (13:15 halt: 13:05-13:15)  "CLOSE THE TRADE NOW"
it reads NinjaTrader's own position files (outgoing/<instrument>_<account>_Position.txt of every real, non-Sim account, written
in the last 4 days) and the bot's own NinjaTrader leg files (data/ninjatrader_state*.json of real accounts, last 24 h).
Anything open = ONE loud alert per slot per day (engine/alert_bus.send_critical, key cond:halt_open:...: an emergency that
rings in quiet hours; Telegram / Discord when set up, else the private ntfy topic + the Olympus app). Flat = nothing.
Red team 2026-12-10: while the bot server ANSWERS (127.0.0.1:<PORT>/api/health/alive) it flattens at halt - 5 by itself and its
own alarm (engine/fast_alarm.halt_open) rings from halt - 10 when the bot is stopped, so this backstop waits until halt - 4
(= fast_alarm.HALT_LATE_MIN: still open after the bot's own flat) - never a "CLOSE THE TRADE NOW" at 13:05 for a trade the
running bot closes at 13:10. A server that does not answer = the slots above, as they are.
Any other day / time = nothing is read. Off: LE_HALFDAY_GUARD=0. Windows only (LE_HALFDAY_GUARD=1 forces it elsewhere); never in
a PC self-test's child. Tests: tests/test_halfday_guard.py (fake files, fake clock, fake sender).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_REL = os.path.join("logs", "halfday_guard.json")
SLOTS = (("a", 20, 10), ("b", 10, 0))      # (id, from minutes before the halt, to minutes before the halt)
LATE_MIN = 4                                # = engine/fast_alarm.HALT_LATE_MIN: the running bot's own flat is at halt - 5
POS_FRESH_S = 4 * 86400                     # an older position file is a leftover of an account no longer traded (as deadman)


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    sw = str(e.get("LE_HALFDAY_GUARD", "")).strip().lower()
    if sw in ("0", "off", "false", "no"):
        return False
    if e.get("LE_SELFTEST_CHILD") == "1":
        return False
    return os.name == "nt" or sw in ("1", "on", "true", "yes")


def slot(now: float) -> tuple | None:
    """(slot id, halt minute, ET date iso) when `now` is inside a backstop slot of an early-close day, else None."""
    try:
        from . import cme_calendar as C
        e = dt.datetime.fromtimestamp(float(now), ET)
        if e.weekday() >= 5 or e.hour >= 18:
            return None
        ec = C.early_close(e.date())
        if ec is None:
            return None
        m = e.hour * 60 + e.minute
        for sid, a, b in SLOTS:
            if ec - a <= m < ec - b:
                return sid, int(ec), e.date().isoformat()
        return None
    except Exception:  # noqa: BLE001
        return None


def nt_positions(folder, now: float) -> list:
    """['SHORT 2 MNQ 12-26 on account ..1234'] of every open NinjaTrader position of a real (non-Sim) account. Never raises."""
    out = []
    if not folder:
        return out
    try:
        from .ninjatrader import is_sim, parse_position
        og = os.path.join(folder, "outgoing")
        for n in sorted(os.listdir(og)):
            if not n.lower().endswith("_position.txt"):
                continue
            parts = n[:-len("_position.txt")].rsplit("_", 1)
            if len(parts) != 2 or not parts[0] or is_sim(parts[1]):
                continue
            p = os.path.join(og, n)
            try:
                if now - os.path.getmtime(p) > POS_FRESH_S:
                    continue
                with open(p, encoding="utf-8-sig", errors="replace") as fh:
                    pos = parse_position(fh.read())
            except OSError:
                continue
            if pos and pos.get("side") in ("LONG", "SHORT") and int(pos.get("qty") or 0) > 0:
                out.append(f"{pos['side']} {pos['qty']} {parts[0]} on account ..{parts[1][-4:]}")
    except Exception:  # noqa: BLE001
        pass
    return out


def legs_open(root: str, now: float) -> list:
    """The bot's own NinjaTrader leg files (data/ninjatrader_state*.json: LIT, ATLAS, the combo / extra accounts, the Rapid lanes)
    with an open leg on a real (non-Sim) account, written in the last 24 h: ['MNQ 12-26 protected (acctb)']. A file that cannot be
    read counts as open (fails loud). Never raises."""
    import glob
    out = []
    try:
        from .autoupdate import OPEN_LEG, SKIP_STATE
        from .ninjatrader import is_sim
    except Exception:  # noqa: BLE001
        return out
    for p in sorted(glob.glob(os.path.join(root, "data", "ninjatrader_state*.json"))):
        name = os.path.basename(p)
        if name in SKIP_STATE or name.startswith("_"):
            continue
        tag = name[len("ninjatrader_state"):-len(".json")].strip("_") or "lit"
        try:
            if now - os.path.getmtime(p) > 24 * 3600:
                continue
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
        except FileNotFoundError:
            continue
        except Exception:  # noqa: BLE001
            out.append(f"data/{name} cannot be read ({tag})")
            continue
        if not isinstance(d, dict) or (d.get("account") and is_sim(str(d.get("account")))):
            continue
        for lg in d.get("legs") or []:
            if isinstance(lg, dict) and lg.get("status") in OPEN_LEG:
                out.append(f"{lg.get('instrument') or 'MNQ'} {lg.get('status')} ({tag})")
                break
    return out


def _folder():
    try:
        from .self_heal import nt_folder
        return nt_folder()
    except Exception:  # noqa: BLE001
        return None


def _load(p) -> dict:
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _save(p, d) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        from .fsutil import replace as _replace          # Windows / OneDrive lock: retries (tests.test_selfheal rule)
        _replace(p + ".tmp", p)
    except OSError:
        pass


def _server_up(port=None) -> bool:
    """The bot server answers its health ping (engine/hang_guard.ping, 5 s). Never raises: any error = not up."""
    try:
        from .hang_guard import ping
        return bool(ping(int(port or os.environ.get("PORT") or 8765), timeout=5))
    except Exception:  # noqa: BLE001
        return False


def _send(ev: dict) -> str:
    from . import alert_bus
    return alert_bus.send_critical(ev, wait=True)


def message(sid: str, ec: int, pos: list, files_why: str | None) -> tuple:
    hm = f"{ec // 60:02d}:{ec % 60:02d}"
    what = []
    if pos:
        what.append("NinjaTrader shows " + "; ".join(pos[:3]) + (f" (+{len(pos) - 3} more)" if len(pos) > 3 else ""))
    if files_why:
        what.append(f"the bot's own files say: {str(files_why)[:120]}")
    head = "CLOSE THE TRADE NOW" if sid == "b" else f"Trade open, CME halts at {hm} ET"
    body = (f"CME closes early today at {hm} ET and MFFU does NOT close trades on a half day: a position held past the halt FAILS "
            f"the account. {'. '.join(what)}. " +
            ("Close it in NinjaTrader NOW (right-click the position > Close)." if sid == "b" else
             f"The bot flattens by itself at {(ec - 5) // 60:02d}:{(ec - 5) % 60:02d} ET only while it runs: if you cannot see that "
             "it runs, close it in NinjaTrader now (right-click the position > Close).") +
            " (Backstop from outside the bot server; alert only, it never sends an order.)")
    return head, body


def check(now: float | None = None, root: str = ROOT, folder=..., send=None, by: str = "?", up=None) -> dict:
    """One look. {"act": "none" | "flat" | "wait" | "sent" | "dup" | "failed", ...}. up: () -> the bot server answers
    (default: its health ping). Never raises."""
    try:
        now = time.time() if now is None else float(now)
        s = slot(now)
        if not s:
            return {"act": "none"}
        sid, ec, day = s
        pos = nt_positions(_folder() if folder is ... else folder, now)
        legs = legs_open(root, now)
        fw = "; ".join(legs[:3]) if legs else None
        if not pos and not fw:
            return {"act": "flat", "slot": sid}
        e = dt.datetime.fromtimestamp(now, ET)
        if e.hour * 60 + e.minute < ec - LATE_MIN:
            try:
                alive = bool((up or _server_up)())
            except Exception:  # noqa: BLE001
                alive = False
            if alive:                                 # the running server flattens at halt - 5 and rings its own alarm
                return {"act": "wait", "slot": sid, "why": "the bot server answers: its own flat at halt - 5 / its own alarm"}
        sp = os.path.join(root, STATE_REL)
        st = _load(sp)
        sent = st.get("sent") if st.get("day") == day and isinstance(st.get("sent"), dict) else {}
        if sid in sent:
            return {"act": "dup", "slot": sid}
        title, body = message(sid, ec, pos, fw)
        ev = {"kind": "problem", "key": f"cond:halt_open:outside:{day}:{sid}", "title": title, "body": body,
              "notify_type": "problems", "dual": True, "report": True}
        try:
            res = (send or _send)(ev)
        except Exception as e:  # noqa: BLE001
            res = f"error {e.__class__.__name__}"
        ok = res in ("queued", "sent", "dup", "ok") or (isinstance(res, str) and res.startswith("sent"))
        if ok:
            sent = {**sent, sid: int(now)}
        _save(sp, {"day": day, "sent": sent, "last": {"t": int(now), "slot": sid, "by": str(by)[:12], "res": str(res)[:40],
                                                      "n_pos": len(pos), "files": bool(fw)}})
        return {"act": "sent" if ok else "failed", "slot": sid, "res": res, "title": title, "body": body}
    except Exception as e:  # noqa: BLE001
        return {"act": "error", "why": f"{e.__class__.__name__}: {e}"[:160]}


def maybe_run(by: str = "?", env=None, **kw) -> dict | None:
    """The report task / the ops tick: one look when enabled (Windows), else None. Never raises."""
    try:
        if not enabled(env):
            return None
        return check(by=by, **kw)
    except Exception:  # noqa: BLE001
        return None


if __name__ == "__main__":
    print(json.dumps(check(by="cli"), indent=1))
