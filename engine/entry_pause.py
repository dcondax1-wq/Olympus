"""'Pause until' for new entries (competitor-features.md #8; freqtrade /stopentry, Tradesyncer session lockout).

The owner pauses NEW entries until a time; an open trade keeps its stop / target / breakeven / exits untouched. Set from the
phone (engine/remote_ctl.py commands "pause" {"until": "HH:MM" | "tomorrow" | "YYYY-MM-DD"} and "resume_entries") or the
PC dashboard (POST /api/next/pause, engine/presence_api.py). The check sits in engine/guards.entry_problems, so a paused
entry is "NOT routed: GUARD paused by you until ..." with the usual phone push. Only ever blocks; nothing here starts,
arms or sizes anything.

  until "HH:MM"       the next time it is HH:MM in New York (today if still ahead, else tomorrow)
  until "tomorrow"    until 00:00 ET tonight: no new entry for the rest of today, trading resumes tomorrow
  until "YYYY-MM-DD"  until 00:00 ET on that day (at most 14 days ahead)
The file: data/entry_pause.json (gitignored) beside data/live_state.json ({"until", "label", "set_t", "src", "id",
"keepalive"}); a pause that ran out is ignored (and removed on the next check).

  keepalive true      (owner 2026-12-22, "keep the accounts alive with the keep-alive trades"): the pause still blocks EVERY
                      strategy entry (LIT, ATLAS, the extra accounts, BLITZ, the OF lane: they all read problem() / the file and
                      never look at this key), but engine/keepalive.py lets its 7-day 1 MNQ through (allows_keepalive). Only a
                      record whose "keepalive" is exactly true counts; an old file without the key, or any other value = false
                      (the keep-alive is blocked, as before).

  trading_off.json    (repo root, tracked, wave 12-26) his standing word "don't take trades at all" (owner 2026-12-22): {"set", "until",
                      "keepalive"}. The pause was ONE small file on the PC, and a missing, cut or empty one read as "no pause", while
                      START_BOT arms every account (the PC lost power four times on 12-24/25). For the REAL bot's file only: while that word
                      runs and no other pause does, active() answers with it. His own resume (clear) after that word lifts it.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "entry_pause.json"
PATH = os.path.join(ROOT, "data", NAME)
_REAL = PATH                                       # the real bot's pause file: the only one trading_off.json speaks for (never a harness)
OFF_PATH = os.path.join(ROOT, "trading_off.json")
RESUMED = "entry_resumed.json"                     # beside the pause file: when he last lifted a pause himself
MAX_DAYS = 14


def path_for(bot=None) -> str:
    """data/entry_pause.json beside data/live_state.json; another state file (harnesses, extra accounts) gets
    <name>_pause.json beside it. PATH without a bot."""
    sp = getattr(bot, "state_path", None) if bot is not None else None
    if not sp:
        return PATH
    d, n = os.path.split(sp)
    return os.path.join(d, NAME if n == "live_state.json" else os.path.splitext(n)[0] + "_pause.json")


def _fmt(t) -> str:
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%a %d %b %H:%M")


def parse_until(v, now=None) -> tuple:
    """(until_ts, label) or (None, why)."""
    now = float(time.time() if now is None else now)
    e = dt.datetime.fromtimestamp(now, ET)
    s = str(v or "").strip().lower()
    if not s:
        return None, "no 'until' (HH:MM, tomorrow or YYYY-MM-DD)"
    if s == "tomorrow":
        d = (e + dt.timedelta(days=1)).date()
        u = dt.datetime(d.year, d.month, d.day, tzinfo=ET)
        return int(u.timestamp()), f"tomorrow ({_fmt(u.timestamp())} ET)"
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        if h > 23 or mi > 59:
            return None, f"bad time {s!r}"
        u = e.replace(hour=h, minute=mi, second=0, microsecond=0)
        if u.timestamp() <= now:
            u = (e + dt.timedelta(days=1)).replace(hour=h, minute=mi, second=0, microsecond=0)
        u = dt.datetime(u.year, u.month, u.day, h, mi, tzinfo=ET)          # re-anchor (DST-safe)
        return int(u.timestamp()), f"{_fmt(u.timestamp())} ET"
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            u = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=ET)
        except ValueError:
            return None, f"bad date {s!r}"
        if u.timestamp() <= now:
            return None, f"{s} is not in the future"
        if u.timestamp() - now > MAX_DAYS * 86400:
            return None, f"at most {MAX_DAYS} days ahead"
        return int(u.timestamp()), f"{_fmt(u.timestamp())} ET"
    return None, f"bad 'until' {s[:20]!r} (HH:MM, tomorrow or YYYY-MM-DD)"


def load(path: str = PATH) -> dict | None:
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) and isinstance(d.get("until"), (int, float)) and 0 < float(d["until"]) < 4e9 else None
    except Exception:
        return None


def _et_ts(v) -> float:
    return dt.datetime.fromisoformat(str(v)).replace(tzinfo=ET).timestamp()


def standing(now, path: str = PATH) -> dict | None:
    """trading_off.json as a pause record while it runs for this (the real) pause file and he has not resumed since, else None.
    Never raises. Only ever blocks."""
    if os.path.normcase(os.path.abspath(path)) != os.path.normcase(os.path.abspath(_REAL)):
        return None
    if not os.path.exists(OFF_PATH):
        return None                                # no standing word: the PC's own pause file decides alone, as before
    try:
        with open(OFF_PATH, encoding="utf-8-sig") as fh:      # -sig: saved once in Notepad / PowerShell it starts with a BOM
            o = json.load(fh)
        since, until = _et_ts(o["set"]), _et_ts(o["until"])
    except Exception:  # noqa: BLE001  red team 12-26: the word is there but cut / locked / zero bytes (the same power cut): still off
        o, since, until = {"keepalive": True}, 0.0, (int(now) // 86400 + 2) * 86400
    if now >= until or (now < since and time.time() >= since):      # over, or a test / replay of an older day. When the PC's own clock is
        return None                                # behind his word (a dead battery after a power cut) it is still off
    try:
        with open(os.path.join(os.path.dirname(path), RESUMED), encoding="utf-8") as fh:
            if float(json.load(fh)["t"]) >= since:
                return None
    except Exception:  # noqa: BLE001  (no resume on record)
        pass
    return {"until": int(until), "label": f"{_fmt(until)} ET", "set_t": int(since), "src": "repo", "id": None,
            "keepalive": o.get("keepalive") is True}


def active(now=None, path: str = PATH) -> dict | None:
    """The pause that runs now: this PC's own (the file), else his standing word (standing()), else None."""
    now = time.time() if now is None else now
    d = load(path)
    return d if d and now < float(d["until"]) else standing(now, path)


def set_pause(until, now=None, path: str = PATH, src: str = "pc", cid: str | None = None, keepalive: bool = False) -> dict:
    """{"ok", "until", "label", "keepalive"} or {"ok": False, "error"}. keepalive=True (strictly the bool) lets ONLY the
    7-day keep-alive (engine/keepalive.py) through; every strategy entry stays blocked."""
    now = time.time() if now is None else now
    u, label = parse_until(until, now)
    if u is None:
        return {"ok": False, "error": label}
    rec = {"until": int(u), "label": label, "set_t": int(now), "src": str(src)[:12], "id": cid,
           "keepalive": keepalive is True}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1)
    from .fsutil import replace as _fs_replace   # retried: Windows / OneDrive lock the target a moment
    _fs_replace(tmp, path)
    try:                                           # red team 12-26: he resumed and then switched everything off again at least as long as the
        with open(OFF_PATH, encoding="utf-8-sig") as fh:       # standing word: the old resume no longer lifts that word
            if int(u) >= int(_et_ts(json.load(fh)["until"])):
                os.remove(os.path.join(os.path.dirname(path), RESUMED))
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, **rec}


def allows_keepalive(path: str = PATH, now=None) -> bool:
    """True only while a pause is ACTIVE and its record says "keepalive": true (the bool). No pause, an expired one, an old
    file without the key or any other value = False. Read by engine/keepalive._system_block only: no strategy calls this."""
    try:
        d = active(now, path)
        return bool(d) and d.get("keepalive") is True
    except Exception:  # noqa: BLE001
        return False


def clear(path: str = PATH, now=None) -> bool:
    """True when a pause that was still running was lifted (his resume: phone, dashboard, control branch)."""
    now = time.time() if now is None else now
    was = active(now, path=path) is not None
    if was:                                        # his resume beats the standing word: written down first, so a restart knows it too
        try:
            with open(os.path.join(os.path.dirname(path), RESUMED), "w", encoding="utf-8") as fh:
                json.dump({"t": int(now)}, fh)
        except OSError:
            pass
    for i in range(4):                             # Windows: a reader (virus scan, OneDrive) can hold the file a moment
        try:
            os.remove(path)
            break
        except FileNotFoundError:
            break
        except OSError:
            if i < 3:
                time.sleep(0.2)
    return was and active(now, path) is None


def problem(bot, now) -> str | None:
    """guards.entry_problems: the reason while a pause runs, else None (an expired file is removed)."""
    p = path_for(bot)
    d = load(p)
    if d and now >= float(d["until"]):
        try:
            os.remove(p)
        except OSError:
            pass
    d = active(now, p)
    if not d:
        return None
    return f"new entries paused by you until {d.get('label') or _fmt(d['until']) + ' ET'} (resume_entries lifts it)"


def line(now=None, path: str = PATH) -> str | None:
    d = active(now, path)
    return f"entries paused until {d.get('label')}" if d else None


# ---- fix wave 12-22 (f-bot): the pause as the phone / board say it -------------------------------------------------------
# The PC's lite post carries the ACTIVE pause as "ep": {"until": "YYYY-MM-DD", "ka": bool} (absent when no pause). "until" is
# the ET calendar day the pause runs out at 00:00 ET (a "2027-01-05" pause = paused through Mon Jan 4, trading again Tue Jan 5);
# an "HH:MM" pause that ends later in a day keeps that day. "ka" = the 7-day keep-alive may still trade (record "keepalive" true).
# Display only: nothing here decides an entry (problem() / allows_keepalive() above do, unchanged).
HEAD_PREFIX = "Paused until"


def post_block(now=None, path: str = PATH) -> dict | None:
    """{"until": "YYYY-MM-DD", "ka": bool} while a pause is active, else None. Never raises."""
    try:
        d = active(now, path)
        if not d:
            return None
        u = dt.datetime.fromtimestamp(int(d["until"]), ET)
        hm = {"hm": f"{u:%H:%M}"} if (u.hour, u.minute) != (0, 0) else {}    # an "HH:MM" pause keeps its time
        return {"until": u.date().isoformat(), "ka": d.get("keepalive") is True, **hm}
    except Exception:  # noqa: BLE001
        return None


def headline(ep) -> str | None:
    """'Paused until Tue Jan 5 (keep-alive on)' from a post's "ep" block (None when it is not a usable block). Pure."""
    try:
        if not isinstance(ep, dict):
            return None
        d = dt.date.fromisoformat(str(ep.get("until") or "")[:10])
        hm = str(ep.get("hm") or "")
        at = f" {hm} ET" if len(hm) == 5 and hm[2] == ":" and hm.replace(":", "").isdigit() else ""
        return f"{HEAD_PREFIX} {d:%a} {d:%b} {d.day}{at} ({'keep-alive on' if ep.get('ka') is True else 'keep-alive off'})"
    except Exception:  # noqa: BLE001
        return None


def _NEW_REPORTER(p) -> bool:
    """The post came from a reporter that writes "ep" (its reporter block carries "epv": 1). Pure."""
    return isinstance(p.get("reporter"), dict) and p["reporter"].get("epv") == 1


def from_post(post) -> str | None:
    """The pause headline a PC post carries: its "ep" block, else a model_state that starts with HEAD_PREFIX (a post from a PC
    whose reporter predates "ep"), else None. Pure, never raises."""
    try:
        p = post if isinstance(post, dict) else {}
        h = headline(p.get("ep"))
        if h:
            return h
        if p.get("reporter") is not None and "ep" not in p and _NEW_REPORTER(p):
            return None                       # red team: a reporter that knows "ep" left it out = no pause (an old line can lag)
        pc = p.get("pc") if isinstance(p.get("pc"), dict) else {}
        for ms in (p.get("model_state"), pc.get("model_state")):
            if isinstance(ms, str) and ms.startswith(HEAD_PREFIX):
                return ms.split(" | ")[0][:80]
    except Exception:  # noqa: BLE001
        pass
    return None
