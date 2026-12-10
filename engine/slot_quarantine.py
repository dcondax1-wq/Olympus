"""A NinjaTrader account that never answers is flagged for the day (night-pcfix 2026-12-10); alert only unless switched to block.

What happened (2026-12-09): the Rapid EOD 50K slot #3 was never bought but is configured and armed (with keep-alive). Its entries
went out and NinjaTrader never wrote a single order state for them ("entry not filled within 5s (state None): cancel sent" at
09:31 and 15:36 ET), while NinjaTrader answered the other accounts. Every new signal sent another order into nothing.

The rule (engine/ninjatrader.NinjaTraderAdapter calls this; one registry per process, keyed by the NinjaTrader account Name):
  * a MISS = an entry of that account reached its fill timeout with NO order state from NinjaTrader at all (state None);
  * an ANSWER = any order state file NinjaTrader wrote for that account (its file time);
  * the account is FLAGGED when, in ONE ET trading day,
      - it has 2 misses (MISSES), and
      - it has had no answer at all that day (an account that answered today is alive: a lag never quarantines it), and
      - NinjaTrader answered ANOTHER account within ALIVE_S (NinjaTrader itself works; a closed / frozen NinjaTrader never
        quarantines anything);
  * FLAGGED = ONE loud line (the adapter's order_problem for the PC status post + one phone alert) telling the owner to remove
    the slot or fix its account Name;
  * MODE (red team 2026-12-10: a NEW PC service observes and reports first, it never changes live execution by default):
      - default / LE_SLOT_QUARANTINE=1 / alert = ALERT ONLY: the line above, entries still go out exactly as before (a real
        account whose own connection drops at 03:00 and comes back at 09:40 would otherwise lose that day's LIT trade);
      - LE_SLOT_QUARANTINE=block = QUARANTINED: engine/ninjatrader._gate also refuses NEW ENTRIES (and adds) on that account only,
        until the account answers again (any order state NinjaTrader writes for it after the quarantine lifts it), the next
        trading day, or a bot restart;
      - LE_SLOT_QUARANTINE=0 = off (no line, no block: the old behaviour exactly).
    Exits, cancels, stop / target placement and flattening are never touched; every other account is never touched;
  * RESET (explicit): the next ET trading day (a new day starts clean), or a bot restart (the registry lives in memory only,
    nothing is saved).
Tests: tests/test_slot_quarantine.py.
"""
from __future__ import annotations

import os
import threading

MISSES = 2
ALIVE_S = 30 * 60

_LOCK = threading.Lock()
_ANS: dict = {}          # account (lower) -> (last answer time, trading day)
_MISS: dict = {}         # account (lower) -> {"day", "n", "q": None | text}


def mode(env=None) -> str:
    """'off' | 'alert' (the default: a loud line, entries still go out) | 'block' (opt-in: new entries refused)."""
    e = os.environ if env is None else env
    v = str(e.get("LE_SLOT_QUARANTINE", "alert")).strip().lower()
    if v in ("0", "off", "false", "no"):
        return "off"
    return "block" if v == "block" else "alert"


def enabled(env=None) -> bool:
    return mode(env) != "off"


def _k(account) -> str:
    return str(account or "").strip().lower()


def reset() -> None:
    """Forget everything (a restart does the same; tests)."""
    with _LOCK:
        _ANS.clear()
        _MISS.clear()


def note_answer(account, t, day) -> None:
    """NinjaTrader wrote an order state for this account at time t (the file's time)."""
    k = _k(account)
    if not k or t is None:
        return
    with _LOCK:
        prev = _ANS.get(k)
        if prev is None or float(t) >= prev[0] or prev[1] != day:
            _ANS[k] = (float(t), str(day))
        rec = _MISS.get(k)                            # it answered AFTER the flag (its connection came back): lift it
        if rec and rec.get("q") and rec.get("day") == str(day) and float(t) > float(rec.get("t_q") or 0):
            rec.update(q=None, n=0, block=False, lifted=float(t))


def _other_alive(k: str, now: float) -> bool:
    return any(a != k and abs(float(now) - t) <= ALIVE_S for a, (t, _d) in _ANS.items())


def note_miss(account, now, day, env=None) -> str | None:
    """An entry of this account got NO answer from NinjaTrader within its timeout. Returns the loud line when this miss flags
    the account (once a day), else None. Blocks new entries only in LE_SLOT_QUARANTINE=block mode."""
    m = mode(env)
    if m == "off":
        return None
    k = _k(account)
    if not k:
        return None
    with _LOCK:
        rec = _MISS.get(k)
        if rec is None or rec.get("day") != str(day):
            rec = {"day": str(day), "n": 0, "q": None}
            _MISS[k] = rec
        rec["n"] += 1
        if rec["q"] is not None or rec["n"] < MISSES:
            return None
        ans = _ANS.get(k)
        if ans is not None and ans[1] == str(day):
            return None                               # it answered today: alive, a lag is not a phantom
        if not _other_alive(k, now):
            return None                               # NinjaTrader itself may be closed / frozen: never quarantine on that
        fix = ("If this account was never bought or was closed, remove its slot (a Rapid: python -X utf8 -m engine.rapid --off "
               "--slot <1|2|3>); else check its Name and its connection in NinjaTrader's Accounts tab")
        if m == "block":
            rec["q"] = (f"QUARANTINED for today: NinjaTrader never answered {rec['n']} entries on this account while it answers "
                        "your other accounts. No new entries on it until it answers again, tomorrow or a bot restart (exits and "
                        "stops are untouched). " + fix)
        else:
            rec["q"] = (f"NO ANSWER: NinjaTrader never answered {rec['n']} entries on this account today while it answers your "
                        "other accounts. Its entries still go out (alert only). " + fix)
        rec["block"], rec["t_q"] = m == "block", float(now)
        return rec["q"]


def quarantined(account, day, env=None) -> str | None:
    """The quarantine text of this account for this trading day when its new entries are BLOCKED (block mode), else None.
    In the default alert-only mode this is always None: nothing is refused."""
    if mode(env) != "block":
        return None
    with _LOCK:
        rec = _MISS.get(_k(account))
        if rec and rec.get("day") == str(day) and rec.get("q") and rec.get("block"):
            return rec["q"]
    return None


def flagged(account, day) -> str | None:
    """The loud line of this account for this trading day (alert or block mode), else None."""
    with _LOCK:
        rec = _MISS.get(_k(account))
        if rec and rec.get("day") == str(day) and rec.get("q"):
            return rec["q"]
    return None


def snapshot() -> dict:
    """{account (lower): {"day", "n", "q"}} for the status page / tests."""
    with _LOCK:
        return {a: dict(r) for a, r in _MISS.items()}
