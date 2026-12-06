"""The dashboard's Updates spot (w8-tgquiet 2026-12-03, owner: "I want the Telegram to only tell me when we enter and when we exit,
and then results ... I want a little spot on the dashboard ... where I can see updates. So if something's wrong").

Every alert engine/alert_bus keeps OFF Telegram / Discord (feed stale, bot restarted, clock, update, readiness, "back to normal",
the emergencies that went to the private ntfy topic / the Olympus app instead) lands here as ONE short line. The PC's status post
(tools/pc_report.full -> "upd") carries the newest 15, newest first, with an 'ok' heartbeat line on top when nothing is wrong.

  file   data/updates_feed.json (gitignored): {"items": [{"t", "lvl", "k", "txt"}]}, newest last, at most KEEP lines
  line   {t: epoch s, lvl: ok | info | warn | bad, k: short key (no digits, no account), txt: plain words <= 120 chars}
  same k + level inside SAME_S = the line is refreshed (newest time, newest words), never a second line (a problem and its
  "back to normal" are two lines: what went wrong stays readable)

Private here (the PC only); public() is what may leave it: account ids out, the hidden bots out (engine/hidden_bots), BLITZ never.
Read-only for trading: nothing here sends, places or arms anything. Never raises. Tests: python -X utf8 -m tests.test_updates_feed
"""
from __future__ import annotations

import json
import os
import re
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "updates_feed.json")
KEEP = 40                     # lines kept on the PC
SHOW = 15                     # lines in the status post
TXT_MAX = 120
SAME_S = 30 * 60              # the same key again inside this = one line, refreshed
LEVELS = ("ok", "info", "warn", "bad")
OK_KEY = "all_ok"
_LOCK = threading.RLock()
_ID_RX = re.compile(r"\b[A-Z]{4,}[A-Z0-9]*\d{5,}\b")
_MASKED_RX = re.compile(r"(?:\b[A-Za-z][A-Za-z0-9-]{1,20})?(?:…|\.\.\.|··)\s?\d{4}\b")
_LONG_NUM_RX = re.compile(r"(?<![\d$,.])\d{5,}(?![\d,.])")       # a bare run of 5+ digits (an id, a chat id), never a $ / price
_LEAD_RX = re.compile(r"^[^\w($+\-]+")                             # a styled line's leading emoji / symbols


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _load(path=None) -> dict:
    try:
        with open(path or PATH, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict, path=None) -> None:
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"), ensure_ascii=False)
    try:
        from . import fsutil
    except ImportError:
        import fsutil  # run from inside engine/ (no package)
    fsutil.replace(tmp, path)


def short_key(k) -> str:
    """A short key for a line: lowercase words only (no digits = no id, no time), <= 24 chars."""
    parts = [p for p in re.split(r"[^a-z_]+", str(k or "").lower()) if p and p not in ("cond", "fast", "guard", "crit", "auto")]
    out = "_".join(parts)[:24].strip("_")
    return out or "note"


def clean(txt, n: int = TXT_MAX) -> str:
    """Plain words, one line, <= n chars: no emoji lead, no account id (whole or masked), no long number."""
    s = " ".join(str(txt or "").split())
    s = _LEAD_RX.sub("", s)
    s = _ID_RX.sub("an account", s)
    s = _MASKED_RX.sub("an account", s)
    s = _LONG_NUM_RX.sub("", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    if len(s) > n:
        s = s[: n - 1].rstrip(" ,;:.") + "…"
    return s


def add(lvl: str, k: str, txt: str, t=None, path=None) -> bool:
    """One line in the Updates spot. Same k + level inside SAME_S = that line refreshed. Never raises."""
    try:
        lvl = lvl if lvl in LEVELS else "info"
        k = short_key(k)
        txt = clean(txt)
        if not txt:
            return False
        try:
            from . import alert_bus as AB
            txt = clean(AB.redact(txt))
        except Exception:
            pass
        t = int(_f(t) or time.time())
        with _LOCK:
            d = _load(path)
            items = [i for i in d.get("items") or [] if isinstance(i, dict)]
            for i in items:
                if i.get("k") == k and i.get("lvl") == lvl and t - int(_f(i.get("t")) or 0) < SAME_S:
                    items.remove(i)
                    break
            items.append({"t": t, "lvl": lvl, "k": k, "txt": txt})
            items.sort(key=lambda i: int(_f(i.get("t")) or 0))
            d["items"] = items[-KEEP:]
            _save(d, path)
        return True
    except Exception:
        return False


def read(n: int = SHOW, path=None) -> list:
    """The newest n lines, newest first. Never raises."""
    try:
        items = [i for i in _load(path).get("items") or [] if isinstance(i, dict) and i.get("txt")]
        items.sort(key=lambda i: int(_f(i.get("t")) or 0), reverse=True)
        return [{"t": int(_f(i.get("t")) or 0), "lvl": i.get("lvl") if i.get("lvl") in LEVELS else "info",
                 "k": short_key(i.get("k")), "txt": clean(i.get("txt"))} for i in items[:max(0, int(n))]]
    except Exception:
        return []


def _hidden_ok(txt: str) -> str:
    """'' when the line is about a hidden bot (engine/hidden_bots) or BLITZ (never public), else the line cleaned of it."""
    if re.search(r"blitz", txt, re.I):
        return ""
    try:
        from . import hidden_bots as HB
        hide = HB.hidden()
        if hide and HB.mentions(txt, hide):
            return HB.clean_text(txt, hide) or ""
    except Exception:
        pass
    return txt


def public(items, now=None, problems=None, n: int = SHOW) -> list:
    """The status post's "upd": newest first, <= n lines, each through the privacy pass. problems = {code: sentence} the reporter
    sees right now (tools/pc_report.conditions): each is a line on top; none = an 'ok' heartbeat line on top. Never raises."""
    out = []
    try:
        t = int(_f(now) or time.time())
        top = []
        for code, sentence in sorted((problems or {}).items()):
            top.append({"t": t, "lvl": "bad" if code in ("bot_down", "bot_stopped", "no_stop") else "warn",
                        "k": short_key(code), "txt": str(sentence)})
        if not top:
            top = [{"t": t, "lvl": "ok", "k": OK_KEY, "txt": "All clear: the bot, the data feed and NinjaTrader look fine."}]
        seen = set()
        for i in top + [x for x in items or [] if isinstance(x, dict)]:
            txt = _hidden_ok(clean(i.get("txt")))
            k = short_key(i.get("k"))
            if not txt or (k, txt) in seen or re.search(r"blitz", k):
                continue
            seen.add((k, txt))
            out.append({"t": int(_f(i.get("t")) or t), "lvl": i.get("lvl") if i.get("lvl") in LEVELS else "info", "k": k, "txt": txt})
            if len(out) >= n:
                break
        try:
            from . import hidden_bots as HB
            out = HB.scrub_public(out) or out
        except Exception:
            pass
    except Exception:
        pass
    return out[:n]


def cut(v, n: int) -> None:
    """The status post's trimmer: keep the newest n lines (in place)."""
    if isinstance(v, list):
        del v[n:]
