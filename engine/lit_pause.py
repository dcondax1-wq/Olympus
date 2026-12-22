"""LIT pause (owner 2026-12-21 05:40 ET, "Make that change"): LIT places NO new live entry on any account until it passes the NQ
1-minute 2021-25 test. LIT keeps running in SHADOW: every signal is still computed by engine/lit_live.py exactly as the backtest
does, logged as "would have traded" with the $ the backtest twin books, and never routed (the 50K lead, the 25K #2 copy, the
Rapids' LIT lanes, lit25, fleet followers: they all take LIT only from the lead's model state / routed position).

What stays exactly as before: ATLAS everywhere (account B, the combo lanes on the 50K and the 25K #2, the Rapids), the 7-day
keep-alive, every account's arming, and an OPEN LIT position at the moment of the switch (its stop / target / exits are still
managed to the end; only NEW entries stop).

The switch: data/lit_pause.json (PC-local, gitignored, never the phrase)
    {"paused": false, ...}   LIT trades again (the owner's resume, typed phrase, flat only)
    anything else            PAUSED: a missing file, an unreadable file, no "paused" key, "paused": true. FAIL-SAFE: a
                             lost / broken file never un-pauses LIT (the owner's 12-21 decision stands until he resumes).
    python -X utf8 -m engine.lit_pause --status
    python -X utf8 -m engine.lit_pause --pause              (always allowed, no phrase: it only stops new entries)
    python -X utf8 -m engine.lit_pause --resume             (types I ACCEPT LIVE RISK; refused while a LIT position is open)
    tools/bat/LIT_PAUSE.bat / tools/bat/LIT_RESUME.bat      (the owner's double-clicks)
Only the real bot (engine/live.LiveBot with the PC's data/live_state.json) reads the file; a test harness (its own state_path)
sets cfg "lit_pause" (True / False) or runs unpaused, so the live = backtest suites keep testing the routing.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "lit_pause.json")
REL = os.path.join("data", "lit_pause.json")
BANNER = "LIT paused (owner 12-21) - ATLAS trading"
TAG = "LIT PAUSED"                      # model_state starts with this while paused (the post's / bot light's / board's marker)
WHY_DEFAULT = "owner 2026-12-21: 0 winners in LIT's last 12 fresh setups; paused until the NQ 1-minute 2021-25 test passes"


def read(path: str | None = None) -> dict:
    """{"paused": bool, "why": str, "since": str | None, "source": "file" | "missing" | "unreadable" | "bad"}. Never raises.
    Only an exact {"paused": false} resumes LIT; everything else (missing, unreadable, odd value) = PAUSED."""
    p = path or PATH
    try:
        with open(p, encoding="utf-8") as fh:
            c = json.load(fh)
    except FileNotFoundError:
        return {"paused": True, "why": WHY_DEFAULT, "since": "2026-12-21", "source": "missing"}
    except Exception as e:  # noqa: BLE001
        return {"paused": True, "why": f"{REL} unreadable ({e.__class__.__name__}): stays paused", "since": None,
                "source": "unreadable"}
    if not isinstance(c, dict) or not isinstance(c.get("paused"), bool):
        return {"paused": True, "why": f"{REL} has no true/false 'paused': stays paused", "since": None, "source": "bad"}
    return {"paused": c["paused"] is not False, "why": str(c.get("why") or (WHY_DEFAULT if c["paused"] else "owner resumed")),
            "since": c.get("since"), "source": "file"}


def paused(path: str | None = None) -> bool:
    return bool(read(path).get("paused", True))


def lit_open(state_path: str | None = None) -> str | None:
    """Why a resume must wait (a LIT position of ours is open today), None = flat. Reads the running bot's saved state
    (data/live_state.json: its routed LIT position, not a second-strategy one; data/live_state_accounts.json: each extra
    account's open LIT copy). An unreadable state = unknown = not flat (fails closed). A missing file = no bot state = flat."""
    sp = state_path or os.path.join(ROOT, "data", "live_state.json")
    try:
        with open(sp, encoding="utf-8") as fh:
            s = json.load(fh)
    except FileNotFoundError:
        s = {}
    except Exception as e:  # noqa: BLE001
        return f"{os.path.basename(sp)} unreadable ({e.__class__.__name__}): cannot prove flat"
    if isinstance(s, dict) and s.get("open_routed") is not None and not s.get("open_src"):
        return "LIT's 50K holds a LIT position"
    base, ext = os.path.splitext(sp)
    ap = base + "_accounts" + (ext or ".json")
    try:
        with open(ap, encoding="utf-8") as fh:
            a = json.load(fh)
    except FileNotFoundError:
        return None
    except Exception as e:  # noqa: BLE001
        return f"{os.path.basename(ap)} unreadable ({e.__class__.__name__}): cannot prove flat"
    rows = (a.get("accounts") if isinstance(a, dict) else None) or []
    if isinstance(rows, dict):
        rows = list(rows.values())
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and r.get("open_t") is not None:
            return f"{r.get('id') or 'an extra account'} holds a LIT copy"
    return None


def _write(c: dict, path: str | None = None) -> str:
    p = path or PATH
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(c, fh, indent=1, ensure_ascii=False)
    from .fsutil import replace as _fs_replace
    _fs_replace(tmp, p)
    return p


def set_paused(on: bool, phrase: str = "", path: str | None = None, state_path: str | None = None,
               today: str | None = None) -> dict:
    """The owner's switch. PAUSE: always (it only stops new LIT entries). RESUME: the typed live phrase + flat (no LIT
    position open on any account). The running bot picks it up at its next poll."""
    day = today or _dt.date.today().isoformat()
    if on:
        p = _write({"paused": True, "since": day, "why": WHY_DEFAULT}, path)
        return {"ok": True, "path": p, "say": f"{BANNER}: no new LIT entry on any account from the next poll (an open LIT trade "
                                              "is still managed to its exit). ATLAS and the keep-alive are unchanged. Check: within 2 minutes the bot's model line starts "
                                              "'LIT PAUSED'; if it does not, the PC runs older code: restart the bot (BOTS_BACK)."}
    from .go import live_phrase_ok
    if not live_phrase_ok(phrase):
        return {"ok": False, "error": "the live phrase was not typed: LIT stays PAUSED"}
    held = lit_open(state_path)
    if held:
        return {"ok": False, "error": f"not flat ({held}): LIT stays PAUSED. Try again after 16:00 ET when flat"}
    p = _write({"paused": False, "since": day, "why": "owner resumed"}, path)
    return {"ok": True, "path": p, "say": "LIT RESUMED: LIT routes its next entry on its accounts again (next poll)."}


def status_line(path: str | None = None) -> str:
    r = read(path)
    if r["paused"]:
        return f"{BANNER} ({r['source']}{', since ' + str(r['since']) if r.get('since') else ''}): {r['why']}"
    return f"LIT trading (resumed {r.get('since') or '?'})"


def in_post(post) -> bool:
    """A PC post / live.json says LIT is paused (its model_state starts with TAG). Pure, never raises."""
    try:
        p = post if isinstance(post, dict) else {}
        for ms in (p.get("model_state"), (p.get("pc") or {}).get("model_state") if isinstance(p.get("pc"), dict) else None):
            # fix wave 12-22: an active entry pause puts "Paused until ... | " in front (engine/entry_pause.headline)
            if isinstance(ms, str) and (ms.startswith(TAG) or f" | {TAG}" in ms[:160]):
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LIT pause switch (owner 2026-12-21)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--status", action="store_true")
    g.add_argument("--pause", action="store_true")
    g.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)
    if a.pause:
        r = set_paused(True)
    elif a.resume:
        print(" LIT will route NEW live entries again on its accounts (the 50K and its copies). Only when flat.")
        try:
            phrase = input(" Type  I ACCEPT LIVE RISK  then Enter (anything else stops here, LIT stays paused): ")
        except EOFError:
            phrase = ""
        r = set_paused(False, phrase)
    else:
        print("  [..]  " + status_line())
        return 0
    print(f"  [{'OK' if r['ok'] else 'FIX'}]  {r.get('say') or r.get('error')}")
    print("  [..]  " + status_line())
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
