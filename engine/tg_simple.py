"""Telegram, simple (night-tgsimple 2026-12-05). Owner, verbatim: "Notifications should be built simply on entries, I don't want
one for each account. I want one notification that tells me which accounts, and how much will win/ loss. Short and simple, then
a result one, nothing else should come through telegram." + "Then also just a weekly result Friday at market close of how much
made/ lost. And a daily recap at market close. I want clear images with each".

Telegram carries ONLY these, each ONE photo (sendPhoto) with a short caption (<= 1024 characters; the text alone when the picture
cannot be drawn within RENDER_S):
  entry    one per signal: every account that filled the same strategy + side within WINDOW_S of the first fill, with its own
           $ at the stop / $ at the target (real fill qty, entry, stop, target, the contract's $ a point: MNQ $2, NQ $20) + the total.
           The first fill waits GATHER_S for the others, then sends; an account that fills later is added by editing that same
           message (editMessageMedia / editMessageCaption / editMessageText), else one short add-on line.
  result   one per signal, when every account of it is closed: the total, the reason, each account's $ (a hand close says so).
           Accounts still open RESULT_WAIT_S after the first close are listed as "still open" (their close later = one short line).
  daily    the recap at the close (tools/pc_guard day_summary, ~16:10 ET weekdays, once a day, also on a no-trade day)
  weekly   the Friday close result (tools/pc_guard weekly_report, Fridays only, once a week)
  asked    the replies to the owner's own commands (engine/tg_cmd answers directly; the bus's kind "remote" answers here)
  alarm    ONE "bot down / disconnected with a trade open" alarm per incident (money at risk, nobody managing it)
  test     TEST_ALERT
Everything else stays on its other channels (engine/alert_bus.route: the private ntfy topic + the Olympus app, or the dashboard's
Updates spot). ATLAS (and the keep-alive) is its own strategy: its own entry / result messages.
Switch: notify_settings.json "tg_simple": false (or LE_TG_SIMPLE=0) = the w8-tgquiet behaviour, exactly.
Only the notification layer: it never places, sizes, arms or changes anything. No account ids or last-4 digits in a message.
Tests: python -X utf8 -m tests.test_tg_simple
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOW_S = 90                 # fills of the same strategy + side within 90 s of the first = one signal
GATHER_S = 6.0                # the first fill waits this long for the other accounts before the one message goes
RENDER_S = 6.0                # a picture that takes longer: the text goes alone (never blocks or delays an alert more)
RESULT_WAIT_S = 20 * 60       # accounts still open this long after the first close: the result goes with them as "still open"
ALARM_REPEAT_S = 4 * 3600     # one alarm per incident; with no open trade on record, at most one per 4 h
KEEP_S = 3 * 86400
CAP_MAX = 1024
STATE_NAME = "tg_simple.json"   # next to engine/alert_bus's state file (data/ on the PC; a test's temp folder)
TYPES = ("entry", "exit", "daily", "weekly", "asked", "test", "alarm")
PT_USD = {"MNQ": 2.0, "MES": 5.0, "NQ": 20.0, "ES": 50.0}
HAND_WORDS = ("hand", "manual", "by hand", "flattened", "flatten")
ALARM_TOPICS = ("bot_down", "nt_down")
ALARM_WORDS = ("bot down", "bot stopped", "bot_down", "bot_stopped", "server_down", "not_running", "server hung", "hang:",
               "nt_down", "ninjatrader closed", "ninjatrader disconnected", "disconnected", "pc silent", "pc_silent",
               "frozen in a trade", ":unmanaged:", "is not managed", "not polling")
OPEN_WORDS = ("in a trade", "trade open", "open trade", "position open", "open position", "still open", "unmanaged",
              "not managed", "is open", "with a trade")

_LOCK = threading.RLock()
_EVENTS: dict = {}            # group id -> threading.Event (the first fill sent the message)
_SLEEP = time.sleep           # tests swap these
_NOW = None


def _now() -> float:
    return float(_NOW()) if callable(_NOW) else time.time()


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


# ------------------------------------------------------------------------------------------------ the switch
def on(s: dict | None = None, env=None) -> bool:
    """True (default) = Telegram carries only the TYPES above. LE_TG_SIMPLE=0 or notify_settings.json tg_simple false = off."""
    e = os.environ if env is None else env
    if str(e.get("LE_TG_SIMPLE", "1")).strip() == "0":
        return False
    try:
        if s is None:
            from . import notify as N
            s = N.settings()
        return _d(s).get("tg_simple", True) is not False
    except Exception:
        return True


# ------------------------------------------------------------------------------------------------ words + money
_ID_RX = re.compile(r"\b[A-Z]{4,}[A-Z0-9]*\d{5,}\b")
_LAST4_RX = re.compile(r"\s*(?:\.\.\.|…|#?x{2,}|\*{2,})\s*\d{3,6}\b", re.I)


def clean(s, n: int = 40) -> str:
    """An account's display name with no account id and no last-4 digits (the owner's own names stay)."""
    t = _ID_RX.sub("", str(s or ""))
    t = _LAST4_RX.sub("", t)
    t = re.sub(r"\(\s*\)", "", t)
    return re.sub(r"\s{2,}", " ", t).strip(" -·:")[:n] or "Account"


def usd(v, sign: bool = True) -> str:
    v = _f(v)
    if v is None:
        return "-"
    s = f"${abs(v):,.0f}"
    if not sign:
        return s
    return ("+" if v > 0 else "−" if v < 0 else "") + s


def px(v) -> str:
    v = _f(v)
    if v is None:
        return "-"
    return f"{v:,.2f}".rstrip("0").rstrip(".") if v % 1 else f"{v:,.0f}"


def pt_usd(contract) -> float:
    return PT_USD.get(str(contract or "MNQ").upper(), 2.0)


def leg_money(leg: dict) -> tuple:
    """(loss at the stop <= 0, win at the target >= 0) in $ of one account's fill: points x qty x the contract's $ a point
    (gross, the same numbers as notify.entry_message). (None, None) when a number is missing."""
    q, e, st, tg = _f(leg.get("qty")), _f(leg.get("entry")), _f(leg.get("stop")), _f(leg.get("target"))
    pv = pt_usd(leg.get("contract"))
    loss = -abs(e - st) * abs(q) * pv if None not in (q, e, st) else None
    win = abs(tg - e) * abs(q) * pv if None not in (q, e, tg) else None
    return loss, win


def strategy(ev: dict) -> str:
    """LIT | ATLAS | KEEP-ALIVE of one trade event (its own grouping: ATLAS never shares LIT's message)."""
    ev = _d(ev)
    web = _d(ev.get("web"))
    words = " ".join(str(x or "") for x in (web.get("strategy"), web.get("bot"), ev.get("account"), web.get("who"))).upper()
    key = str(ev.get("key") or web.get("key") or "")
    if key.startswith(("ka:",)) or "KEEP-ALIVE" in words or "KEEP ALIVE" in words:
        return "KEEP-ALIVE"
    if "ATLAS" in words or key.endswith((":acctb", ":acctr")):
        return "ATLAS"
    return "LIT"


def _hand(reason) -> bool:
    r = str(reason or "").lower()
    return any(w in r for w in HAND_WORDS)


# ------------------------------------------------------------------------------------------------ what Telegram carries
def kind(ev: dict, s: dict | None = None) -> str | None:
    """entry | exit | daily | weekly | asked | test | alarm, or None (= not for Telegram). Pure, never raises."""
    try:
        from . import alert_bus as AB
        ev = _d(ev)
        k = str(ev.get("kind") or "")
        key = str(ev.get("key") or "").lower()
        if k == "test":
            return "test"
        c = AB.chat_class(ev)
        if c == "asked":
            return "asked"
        if c == "entry":
            return "entry"
        if c == "exit":
            return "exit"
        if key.startswith("guard:day:") or (k == "daily" and not key.startswith(("digest:", "research:", "breaker:"))):
            return "daily"
        if key.startswith("guard:week:") or str(ev.get("notify_type") or "") == "weekly_report":
            return "weekly"
        if c == "emergency" and is_alarm(ev):
            return "alarm"
        return None
    except Exception:
        return None


def is_alarm(ev: dict) -> bool:
    """The ONE alarm Telegram keeps: the bot / NinjaTrader / the PC is down or disconnected WHILE a trade is open (an open signal
    on record here, or the alarm's own words say a trade is open). A back-to-normal is never one. Never raises."""
    try:
        ev = _d(ev)
        words = f"{str(ev.get('key') or '')} {str(ev.get('title') or '')} {str(ev.get('body') or '')}".lower()
        if any(w in words for w in ("back to normal", "back:", ":back:", "resolved", "is back", "restarted (flat)")):
            return False
        if not any(w in words for w in ALARM_WORDS):
            return False
        return any(w in words for w in OPEN_WORDS) or bool(open_legs())
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------ state (survives a restart)
def _path() -> str:
    try:
        from . import alert_bus as AB
        return os.path.join(os.path.dirname(AB.STATE_PATH), STATE_NAME)
    except Exception:
        return os.path.join(ROOT, "data", STATE_NAME)


def _load() -> dict:
    try:
        with open(_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(st: dict) -> None:
    try:
        t = _now()
        g = st.setdefault("groups", {})
        for v in g.values():
            if isinstance(v, dict) and "seen" not in v:
                v["seen"] = t                     # wall-clock time the group was last touched (pruned KEEP_S later)
        for gid in [k for k, v in g.items() if t - (_f(_d(v).get("seen")) or t) > KEEP_S]:
            g.pop(gid, None)
        p = _path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        try:
            from . import fsutil
        except ImportError:
            import fsutil  # run from inside engine/ (no package)
        fsutil.replace(tmp, p)
    except Exception:
        pass


def open_legs() -> list:
    """[(strategy, account)] the bot entered and that has no close on record (a restart keeps them)."""
    out = []
    with _LOCK:
        for g in _d(_load().get("groups")).values():
            for name, leg in _d(_d(g).get("legs")).items():
                if not _d(leg).get("closed"):
                    out.append((g.get("strat"), name))
    return out


# ------------------------------------------------------------------------------------------------ Telegram calls
def _api(cfg: dict, method: str, fields: dict, photo: bytes | None = None) -> tuple:
    """(message_id | True | None, why). photo = multipart (sendPhoto / editMessageMedia), else JSON. Never raises."""
    try:
        from . import alert_bus as AB
        c = cfg["telegram"]
        url = f"{AB.TG_API}/bot{c['token']}/{method}"
        fields = dict(fields, chat_id=c["chat_id"])
        if photo is not None:
            ff = {k: (json.dumps(v) if isinstance(v, (dict, list)) else ("true" if v is True else "false" if v is False else v))
                  for k, v in fields.items()}
            body, ctype = AB._multipart(ff, "photo", "olympus.png", photo)
            st, txt = AB._http("POST", url, body, {"Content-Type": ctype}, timeout=max(AB.TIMEOUT_S, 20))
        else:
            st, txt = AB._http("POST", url, json.dumps(fields).encode("utf-8"), {"Content-Type": "application/json"})
        j = AB._json(txt)
        if 200 <= int(st or 0) < 300 and j.get("ok"):
            mid = _d(j.get("result")).get("message_id")
            return (mid if mid is not None else True), "ok"
        return None, f"Telegram {method} answered {st or 'nothing'} {str(j.get('description') or '')[:80]}".strip()
    except Exception as e:  # noqa: BLE001
        return None, f"Telegram {method} failed: {e.__class__.__name__}"


def _timed(fn):
    """fn() on its own thread, at most RENDER_S: its bytes, or None. Never raises."""
    box = {}

    def run():
        try:
            box["v"] = fn()
        except Exception:  # noqa: BLE001
            box["v"] = None

    th = threading.Thread(target=run, name="tg-simple-card", daemon=True)
    th.start()
    th.join(RENDER_S)
    v = box.get("v")
    return v if isinstance(v, (bytes, bytearray)) and len(v) > 100 else None


def post(cfg: dict, text: str, png: bytes | None, silent: bool) -> tuple:
    """ONE message: the picture with the text as its caption; the text alone when there is no picture or it fails.
    -> (receipt "telegram:<id>" | None, why, is_photo)."""
    text = str(text or "").strip()
    if png and len(text) <= CAP_MAX:
        mid, why = _api(cfg, "sendPhoto", {"caption": text, "disable_notification": bool(silent)}, png)
        if mid:
            return f"telegram:{mid}", "ok", True
    mid, why = _api(cfg, "sendMessage", {"text": text[:4000], "disable_notification": bool(silent),
                                         "disable_web_page_preview": True})
    return (f"telegram:{mid}" if mid else None), why, False


def edit(cfg: dict, mid, text: str, png: bytes | None, is_photo: bool) -> bool:
    """The group's one message brought up to date (a late account). True = Telegram took it."""
    text = str(text or "").strip()
    if is_photo:
        if png and len(text) <= CAP_MAX:
            ok, _ = _api(cfg, "editMessageMedia", {"message_id": mid, "media": {"type": "photo", "media": "attach://photo",
                                                                                 "caption": text}}, png)
            if ok:
                return True
        ok, _ = _api(cfg, "editMessageCaption", {"message_id": mid, "caption": text[:CAP_MAX]})
        return bool(ok)
    ok, _ = _api(cfg, "editMessageText", {"message_id": mid, "text": text[:4000], "disable_web_page_preview": True})
    return bool(ok)


# ------------------------------------------------------------------------------------------------ captions
def _who(name) -> str:
    """An account's name for a message: no id, no "Keep-alive on " in front (the message says keep-alive once)."""
    n = clean(name)
    return re.sub(r"^keep-?alive (?:on )?", "", n, flags=re.I).strip() or n


def _accts(names) -> str:
    names = [_who(n) for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " + " + names[-1] if names else "your account"


def _qty(leg: dict) -> str:
    q = _f(leg.get("qty"))
    return f"{int(abs(q)) if q is not None else '?'} {str(leg.get('contract') or 'MNQ').upper()}"


def entry_text(g: dict) -> str:
    """fix wave 12-22 (owner: short, plain, the $ first, the account by its name):
      🟢 +$675 if it wins, −$267 if it loses: LONG on Zlarior 50K + Zlarior 25K #2
      Zlarior 50K +$450 / −$178 (4 MNQ)            (one line per account, only when there are 2+)
      NQ 25,034.25 · stop 25,012 · target 25,090.5
    The keep-alive: 🔄 Keep-alive on Rapid #2: about −$3 (1 MNQ LONG, closed in a few minutes)."""
    legs = list(_d(g.get("legs")).items())
    side = str(g.get("side") or "").upper()
    strat = str(g.get("strat") or "")
    lead = _d(legs[0][1]) if legs else {}
    tl = tw = 0.0
    has_l = has_w = False                          # red team: a missing stop / target is never shown as "$0"
    rows = []
    for name, leg in legs:
        lo, wi = leg_money(leg)
        has_l, has_w = has_l or lo is not None, has_w or wi is not None
        tl += lo or 0.0
        tw += wi or 0.0
        rows.append(f"{_who(name)} {usd(wi)} / {usd(lo) if lo is not None else 'NO STOP'} ({_qty(leg)})")
    if strat == "KEEP-ALIVE":
        return (f"🔄 Keep-alive on {_accts([n for n, _l in legs])}: about {usd(tl) if tl else '−$3'} "
                f"({_qty(lead)} {side}, closed in a few minutes)")[:CAP_MAX]
    who = _accts([n for n, _l in legs])
    money = ", ".join(x for x in (f"{usd(tw)} if it wins" if has_w else "", f"{usd(tl)} if it loses" if has_l else "no stop seen yet")
                      if x)
    head = (f"{'🟢' if side == 'LONG' else '🔴'} {money}: {side}"
            f"{' (ATLAS)' if strat == 'ATLAS' and 'atlas' not in who.lower() else ''} on {who}")
    lines = [head] + (rows if len(legs) > 1 else [])
    lines.append(f"NQ {px(lead.get('entry'))}" + (f" · stop {px(lead.get('stop'))}" if _f(lead.get("stop")) is not None else "")
                 + (f" · target {px(lead.get('target'))}" if _f(lead.get("target")) is not None else ""))
    return "\n".join(lines)[:CAP_MAX]


def _reason_main(legs: list) -> str:
    rs = [str(_d(l).get("reason") or "") for _n, l in legs if _d(l).get("closed")]
    rs = [r for r in rs if r]
    if not rs:
        return ""
    bot = [r for r in rs if not _hand(r)]          # the bot's own exit names the trade; a hand close is marked on its account
    rs = bot or ["closed by hand"]
    return max(sorted(set(rs)), key=rs.count)


def _mark(v) -> str:
    v = _f(v) or 0.0
    return "✅" if v > 0.5 else "❌" if v < -0.5 else "➖"


def result_text(g: dict, names: list | None = None) -> str:
    """fix wave 12-22: the $ first, then what happened, then each account once:
      ✅ +$675 won (target), LONG
      Zlarior 50K +$450 · Zlarior 25K #2 +$225
    One account = one line: ❌ −$80 lost (stop): ATLAS 25K funded, SHORT. An account still open says so ("so far")."""
    legs = [(n, l) for n, l in _d(g.get("legs")).items() if names is None or n in names]
    closed = [(n, l) for n, l in legs if _d(l).get("closed")]
    tot = sum(_f(l.get("usd")) or 0.0 for _n, l in closed)
    main = _reason_main(closed)
    side = str(g.get("side") or "").upper()
    strat = str(g.get("strat") or "")
    if strat == "KEEP-ALIVE":
        return (f"🔄 {usd(tot)}: keep-alive done on {_accts([n for n, _l in legs])}, MFFU's 7-day clock starts again")[:CAP_MAX]
    still = [n for n, l in legs if not _d(l).get("closed")]
    word = "so far" if still else ("won" if tot > 0.5 else "lost" if tot < -0.5 else "even")
    why = f" ({main})" if main else ""
    tag = f"{side}{' (ATLAS)' if strat == 'ATLAS' and not any('atlas' in str(n).lower() for n, _l in legs) else ''}".strip()
    if len(legs) == 1 and not still:
        n, l = legs[0]
        r = str(l.get("reason") or "")
        why = " (closed by hand)" if _hand(r) else why
        return f"{_mark(tot)} {usd(tot)} {word}{why}: {_who(n)}{', ' + tag if tag else ''}"[:CAP_MAX]
    parts = []
    for n, l in legs:
        if not l.get("closed"):
            parts.append(f"{_who(n)} still open")
            continue
        r = str(l.get("reason") or "")
        note = " (closed by hand)" if _hand(r) and main != "closed by hand" else (f" ({r})" if r and r != main and not _hand(r) else "")
        parts.append(f"{_who(n)} {usd(l.get('usd'))}{note}")
    head = f"{_mark(tot)} {usd(tot)} {word}{why}{', ' + tag if tag else ''}"
    return (head + "\n" + " · ".join(parts))[:CAP_MAX]


def late_text(strat: str, name: str, leg: dict) -> str:
    """One account closed after its signal's result already went: one short line, the $ first."""
    r = str(_d(leg).get("reason") or "")
    note = " (closed by hand)" if _hand(r) else (f" ({r})" if r else "")
    if strat == "KEEP-ALIVE":
        return f"🔄 {usd(leg.get('usd'))}: keep-alive done on {_who(name)}"
    return f"{_mark(leg.get('usd'))} {usd(leg.get('usd'))}{note}: {_who(name)}, closed after the others"


def pause_words(now=None) -> str:
    """"trading paused until Tue Jan 5, keep-alive on" while the owner's entry pause is on (engine/entry_pause), else "". Never
    raises: any trouble = "" (the message is then the plain one)."""
    try:
        from . import alert_bus as AB
        return AB.pause_words(now)
    except Exception:
        return ""


def summary_text(ev: dict, what: str) -> str:
    """The daily recap / weekly result caption, the $ first: 📊 +$672 today, 3 trades + one line per account (📅 for the week, with
    wins / losses). A day with no trade says so, and while trading is paused: "trading paused until Tue Jan 5, keep-alive on"."""
    card = _d(ev.get("card"))
    rows = [r for r in card.get("rows") or [] if isinstance(r, dict)]
    pw = pause_words()
    if what == "weekly":
        tot = _f(card.get("total"))
        if tot is None:
            tot = sum(_f(r.get("week")) or 0.0 for r in rows)
        span = str(card.get("title") or "").title().replace("Week ", "").strip()
        head = f"📅 {usd(tot)} this week" + (f" ({span})" if span else "")
        if card.get("wins") is not None or card.get("losses") is not None:
            head += f", {int(card.get('wins') or 0)} won / {int(card.get('losses') or 0)} lost"
        lines = [head]
        accts = [f"{_who(r.get('name'))} {usd(r.get('week'))}" for r in rows if _f(r.get("week")) is not None]
        if accts:
            lines.append(" · ".join(accts))
        if pw:
            lines.append(pw[0].upper() + pw[1:])
        if not rows and _f(card.get("total")) is None:
            title = str(ev.get("title") or "")
            if title:
                lines = [f"📅 {title}"] + ([pw[0].upper() + pw[1:]] if pw else [])
        return "\n".join(lines)[:CAP_MAX]
    tot = _f(card.get("total"))
    if tot is None:
        tot = sum(_f(r.get("today")) or 0.0 for r in rows)
    n = sum(int(_f(r.get("trades")) or 0) for r in rows)
    date = str(card.get("date") or "").title()
    if not rows or (n == 0 and not any(_f(r.get("today")) for r in rows)):
        title = str(ev.get("title") or "").strip()
        m = re.match(r"^day\s+(.+?)(?::.*)?$", title, re.I)
        when = date or (m.group(1).strip() if m else "Today")
        if rows or "no trade" in title.lower() or not title:
            return f"📊 $0 {('on ' + when) if when != 'Today' else 'today'}: no trades" + (f" ({pw})" if pw else "")
        return (f"📊 {title}" + (f"\n{pw[0].upper() + pw[1:]}" if pw else ""))[:CAP_MAX]
    lines = [f"📊 {usd(tot)} {('on ' + date) if date else 'today'}, {n} trade{'s' if n != 1 else ''}"]
    accts = [f"{_who(r.get('name'))} {usd(r.get('today'))}" for r in rows if _f(r.get("today")) is not None]
    if accts:
        lines.append(" · ".join(accts))
    if pw:
        lines.append(pw[0].upper() + pw[1:])
    return "\n".join(lines)[:CAP_MAX]


# ------------------------------------------------------------------------------------------------ pictures
def _bars5(t_from: int, t_to: int) -> list:
    """The NQ 5-minute bars of [t_from, t_to] (engine/trade_card's 1-minute bars, bucketed). [] when none."""
    try:
        from . import trade_card
        if trade_card._test_transport() or not trade_card.enabled():
            return []
        b1 = trade_card.bars(int(t_from), int(t_to))
    except Exception:
        return []
    out = {}
    for t, o, h, l, c in b1 or []:
        k = int(t) // 300 * 300
        if k not in out:
            out[k] = [k, o, h, l, c]
        else:
            r = out[k]
            r[2], r[3], r[4] = max(r[2], h), min(r[3], l), c
    return [tuple(v) for _k, v in sorted(out.items())]


def group_png(g: dict, what: str, bars_fn=None) -> bytes | None:
    """The ONE picture of a signal: 5-minute chart (3 h) + entry / stop / target (+ exit), then each account's $ and the total."""
    try:
        from . import png_chart as PC
        legs = list(_d(g.get("legs")).items())
        if not legs:
            return None
        lead = _d(legs[0][1])
        side = str(g.get("side") or "").upper()
        e, st, tg = _f(lead.get("entry")), _f(lead.get("stop")), _f(lead.get("target"))
        t0 = int(_f(g.get("t0")) or _now())
        t_end = int(max([_f(l.get("t_exit")) or 0 for _n, l in legs] + [t0])) + 600
        bars = (bars_fn or _bars5)(t0 - 3 * 3600, t_end)
        lines = [(tg, PC.GREEN, t0, False, "TARGET"), (e, PC.GOLD, t0, True, "ENTRY"), (st, PC.RED, t0, False, "STOP")]
        marks = [(t0, e, PC.GOLD, "entry")]
        zones = [(e, tg, t0, PC.UP), (e, st, t0, PC.DOWN)]
        rows = []
        try:
            tag = f"{PC._et(t0):%a %b %d %H:%M} ET".upper()
        except Exception:
            tag = ""
        if what == "entry":
            tl = tw = 0.0
            for n, l in legs:
                lo, wi = leg_money(l)
                tl += lo or 0.0
                tw += wi or 0.0
                q = _f(l.get("qty"))
                rows.append({"name": f"{n}  {int(abs(q)) if q is not None else '?'} {str(l.get('contract') or 'MNQ').upper()}",
                             "left": PC.money(lo) if lo is not None else "-", "right": PC.money(wi) if wi is not None else "-"})
            total = {"name": "TOTAL  RISK / TARGET", "left": PC.money(tl), "right": PC.money(tw), "left_col": PC.DOWN,
                     "right_col": PC.UP}
            hero, hc, sub = PC.money(tw), PC.GOLD, f"RISK {PC.money(tl, False)}  ·  {len(legs)} ACCOUNT{'S' if len(legs) != 1 else ''}"
        else:
            tot = 0.0
            for n, l in legs:
                if not l.get("closed"):
                    rows.append({"name": n, "right": "OPEN", "right_col": PC.SOFT})
                    continue
                v = _f(l.get("usd"))
                tot += v or 0.0
                xp, xt = _f(l.get("exit_px")), _f(l.get("t_exit"))
                if xp is not None and xt:
                    marks.append((int(xt), xp, PC.WHITE, "exit"))
                rows.append({"name": n, "right": PC.money(v), "right_col": PC.col_of(v),
                             "note": "BY HAND" if _hand(l.get("reason")) else ""})
            total = {"name": "TOTAL", "right": PC.money(tot), "right_col": PC.col_of(tot)}
            main = _reason_main(legs)
            hero, hc, sub = PC.money(tot), PC.col_of(tot), (main.upper() if main else "CLOSED")
        spec = {"bot": str(g.get("strat") or "TRADE"), "account": f"{g.get('strat')} {side} NQ", "side": side, "hero": hero,
                "hero_col": hc, "sub": sub, "tag": tag, "bars": bars, "lines": lines, "marks": marks, "zones": zones,
                "rows": rows, "total": total}
        return PC.render_group(spec)
    except Exception:
        return None


def summary_png(ev: dict, what: str) -> bytes | None:
    """The daily recap / weekly picture (engine/png_chart render_day / render_week, ids masked). Never raises."""
    try:
        card = _d(ev.get("card"))
        if not card:
            p = ev.get("photo")
            if p and os.path.isfile(str(p)):
                with open(str(p), "rb") as fh:
                    return fh.read()
            return None
        from . import png_chart as PC
        c = json.loads(json.dumps(card, default=str))
        for r in c.get("rows") or []:
            if isinstance(r, dict):
                r["name"] = clean(r.get("name"))
        if what == "weekly":
            return PC.render_week(c)
        if not c.get("rows"):
            c["note"] = c.get("note") or "NO TRADES TODAY"
        return PC.render_day(c)
    except Exception:
        return None


# ------------------------------------------------------------------------------------------------ the groups
def _leg_of(ev: dict) -> dict:
    web = _d(ev.get("web"))
    return {"qty": _f(ev.get("qty")) if _f(ev.get("qty")) is not None else _f(web.get("qty")),
            "contract": str(ev.get("contract") or web.get("contract") or "MNQ").upper(),
            "entry": _f(ev.get("price")) if _f(ev.get("price")) is not None else _f(web.get("entry")),
            "stop": _f(ev.get("stop")) if _f(ev.get("stop")) is not None else _f(web.get("stop")),
            "target": _f(ev.get("target")) if _f(ev.get("target")) is not None else _f(web.get("target")),
            "t": _f(ev.get("t")) or _now(), "closed": False}


def _find_open(st: dict, strat: str, side: str, name: str, t: float, entry: bool) -> str | None:
    best = None
    for gid, g in _d(st.get("groups")).items():
        if g.get("strat") != strat or (side and g.get("side") and g.get("side") != side):
            continue
        legs = _d(g.get("legs"))
        if entry:
            if name in legs and not legs[name].get("closed"):
                return gid                                        # the same fill twice (a retry): the same message
            if g.get("result_sent") or name in legs:
                continue
            if t - (_f(g.get("t0")) or 0) <= WINDOW_S or any(not _d(l).get("closed") for l in legs.values()):
                best = gid if best is None or (_f(g.get("t0")) or 0) > (_f(st["groups"][best].get("t0")) or 0) else best
        else:
            if name in legs and not legs[name].get("closed"):
                return gid
    return best


def entry(cfg: dict, ev: dict, silent: bool) -> tuple:
    """One account's fill -> its signal's ONE message (sent by the first fill after GATHER_S; later fills edit it).
    -> (receipt | None, why)."""
    name = clean(ev.get("account"))
    strat, side = strategy(ev), str(ev.get("side") or "").upper()
    leg = _leg_of(ev)
    t = leg["t"]
    with _LOCK:
        st = _load()
        gid = _find_open(st, strat, side, name, t, True)
        lead = gid is None
        if lead:
            gid = f"{strat}:{side}:{int(t)}"
            st.setdefault("groups", {})[gid] = {"strat": strat, "side": side, "t0": t, "legs": {}, "msg": None}
            _EVENTS[gid] = threading.Event()
        g = st["groups"][gid]
        if name in g["legs"] and g.get("msg"):
            return f"telegram:{g['msg']}", "ok (already in the message)"
        g["legs"][name] = leg
        _save(st)
        evt = _EVENTS.setdefault(gid, threading.Event())
        if g.get("msg"):
            evt.set()                              # sent already (also before a restart): edit it at once
    if lead:
        if GATHER_S > 0:
            _SLEEP(GATHER_S)                       # the other accounts' fills join this one message
        with _LOCK:
            st = _load()
            g = _d(st.get("groups")).get(gid) or g
            snap = json.loads(json.dumps(g))
        png = _timed(lambda: group_png(snap, "entry"))
        rid, why, is_photo = post(cfg, entry_text(snap), png, silent)
        with _LOCK:
            st = _load()
            g = _d(st.get("groups")).get(gid)
            if g is not None and rid:
                g["msg"], g["photo"], g["shown"] = rid.split(":", 1)[1], is_photo, list(snap["legs"])
                _save(st)
        evt.set()
        if rid:
            _catch_up(cfg, gid)                     # a fill that came in while the picture was drawn
        return rid, why
    evt.wait(GATHER_S + RENDER_S + 40)
    with _LOCK:
        g = _d(_load().get("groups")).get(gid) or {}
    if not g.get("msg"):
        return None, "the signal's message did not go (the first fill's send failed)"
    if name in (g.get("shown") or []):
        return f"telegram:{g['msg']}", "ok (in the signal's message)"
    return _catch_up(cfg, gid) or (f"telegram:{g['msg']}", "ok")


def _catch_up(cfg: dict, gid: str):
    """Accounts not in the sent message yet: edit it (one message); if Telegram will not edit, ONE short add-on line."""
    with _LOCK:
        st = _load()
        g = _d(st.get("groups")).get(gid)
        if not g or not g.get("msg"):
            return None
        missing = [n for n in g["legs"] if n not in (g.get("shown") or [])]
        if not missing:
            return None
        g["shown"] = list(g["legs"])
        _save(st)
        snap = json.loads(json.dumps(g))
    png = _timed(lambda: group_png(snap, "entry")) if snap.get("photo") else None
    if edit(cfg, snap["msg"], entry_text(snap), png, bool(snap.get("photo"))):
        return f"telegram:{snap['msg']}", "ok (added to the signal's message)"
    lines = []
    for n in missing:
        lo, wi = leg_money(snap["legs"][n])
        q = _f(snap["legs"][n].get("qty"))
        lines.append(f"➕ {usd(wi)} / {usd(lo)}: {_who(n)} joined the {snap['side']} ({_qty(snap['legs'][n])})")
    rid, why, _p = post(cfg, "\n".join(lines), None, True)
    return rid, why


def exit_(cfg: dict, ev: dict, silent: bool) -> tuple:
    """One account's close. The LAST close of a signal sends its ONE result message; the others are held for it."""
    name = clean(ev.get("account"))
    strat, side = strategy(ev), str(ev.get("side") or "").upper()
    web = _d(ev.get("web"))
    t = _f(ev.get("t")) or _now()
    reason = str(ev.get("reason") or "")
    with _LOCK:
        st = _load()
        gid = _find_open(st, strat, side, name, t, False)
        if gid is None:                            # no entry on record (an old restart, a hand trade): a one-account result
            gid = f"{strat}:{side}:x{int(t)}"
            st.setdefault("groups", {})[gid] = {"strat": strat, "side": side, "t0": _f(web.get("t_entry")) or t, "legs": {
                name: {"qty": _f(web.get("qty")), "contract": str(web.get("contract") or "MNQ"), "entry": _f(web.get("entry")),
                       "stop": _f(web.get("stop")), "target": _f(web.get("target")), "t": t}}, "msg": None}
        g = st["groups"][gid]
        g["legs"][name].update(closed=True, usd=_f(ev.get("usd")), reason=reason, exit_px=_f(web.get("exit_px")), t_exit=t)
        g.setdefault("first_exit", _now())          # wall clock (the RESULT_WAIT_S timer)
        late = bool(g.get("result_sent"))
        done = all(_d(l).get("closed") for l in g["legs"].values())
        if done and not late:
            g["result_sent"] = True
        _save(st)
        snap = json.loads(json.dumps(g))
    if late:                                       # the result went already with this account "still open": one short line
        rid, why, _p = post(cfg, late_text(strat, name, snap["legs"][name]), None, silent)
        return rid, why
    if not done:
        _arm_timer(cfg, gid)
        return f"telegram:held:{gid}", "ok (held for the signal's one result message)"
    png = _timed(lambda: group_png(snap, "exit"))
    rid, why, _p = post(cfg, result_text(snap), png, silent)
    return rid, why


_TIMERS: dict = {}


def _arm_timer(cfg: dict, gid: str) -> None:
    """RESULT_WAIT_S after the first close: the result goes with the accounts still open listed as such (never lost)."""
    with _LOCK:
        if gid in _TIMERS and _TIMERS[gid].is_alive():
            return

        def run():
            _SLEEP(RESULT_WAIT_S)
            flush_overdue(cfg, force_gid=gid)

        th = threading.Thread(target=run, name="tg-simple-result", daemon=True)
        _TIMERS[gid] = th
        th.start()


def flush_overdue(cfg: dict, now=None, force_gid: str | None = None) -> list:
    """Results held longer than RESULT_WAIT_S (also after a restart): send them now, the open accounts as "still open"."""
    sent, t = [], _now() if now is None else now
    with _LOCK:
        st = _load()
        due = []
        for gid, g in _d(st.get("groups")).items():
            if g.get("result_sent") or not g.get("first_exit"):
                continue
            if gid == force_gid or t - (_f(g.get("first_exit")) or t) >= RESULT_WAIT_S:
                g["result_sent"] = True
                due.append(json.loads(json.dumps(g)))
        if due:
            _save(st)
    for g in due:
        png = _timed(lambda g=g: group_png(g, "exit"))
        rid, _why, _p = post(cfg, result_text(g), png, False)
        sent.append(rid)
    return sent


# ------------------------------------------------------------------------------------------------ the one entry point
def telegram(k: str, cfg: dict, ev: dict, title: str, body: str, silent: bool) -> tuple:
    """engine/alert_bus._one's Telegram send when tg_simple is on. -> (receipt | None | "telegram:skipped ...", why)."""
    try:
        try:
            flush_overdue(cfg)
        except Exception:
            pass
        if k in ("entry", "exit") and not ev.get("account"):
            # the 15-minute report's copy of a trade the instant path did not deliver (no per-account numbers): its own words
            rid, why, _p = post(cfg, f"{title}\n{body}" if body else str(title), None, silent)
            return rid, why
        if k == "entry":
            return entry(cfg, ev, silent)
        if k == "exit":
            return exit_(cfg, ev, silent)
        if k in ("daily", "weekly"):
            png = _timed(lambda: summary_png(ev, k))
            rid, why, _p = post(cfg, summary_text(ev, k), png, silent)
            return rid, why
        if k == "alarm":
            gate = _alarm_gate()
            if gate:
                return f"telegram:skipped ({gate})", "ok"
            head = re.sub(r"^[^\w$+\-−]+", "", str(title or "").strip()) or "Bot down with a trade open"   # one 🚨, never two
            txt = f"🚨 {head}\n{str(body or '').strip()}".strip()
            rid, why, _p = post(cfg, txt[:1000], None, False)
            if rid:
                _alarm_mark()
            return rid, why
        # asked / test: the same text as before (engine/alert_bus.tg_text)
        try:
            from . import alert_bus as AB
            txt = AB.tg_text(ev, title, body)
        except Exception:
            txt = f"{title}\n{body}" if body else str(title)
        rid, why, _p = post(cfg, txt, None, silent)
        return rid, why
    except Exception as e:  # noqa: BLE001
        return None, f"telegram failed: {e.__class__.__name__}"


def _incident() -> str:
    legs = sorted(f"{s}|{n}" for s, n in open_legs())
    return ",".join(legs)


def _alarm_gate() -> str | None:
    """None = send the alarm. One per incident (the same open trades); with none on record, one per ALARM_REPEAT_S."""
    with _LOCK:
        a = _d(_load().get("alarm"))
    inc, t = _incident(), _now()
    if a and a.get("inc") == inc and (inc or t - (_f(a.get("t")) or 0) < ALARM_REPEAT_S):
        return "the alarm for this incident went already"
    return None


def _alarm_mark() -> None:
    with _LOCK:
        st = _load()
        st["alarm"] = {"inc": _incident(), "t": _now()}
        _save(st)


# ------------------------------------------------------------------------------------------------ for TEST / the lead
def demo_groups(t0: float | None = None) -> dict:
    """Made-up example signals (the samples the lead shows the owner; the tests)."""
    t0 = t0 or 1764947460.0
    lit = {"strat": "LIT", "side": "LONG", "t0": t0, "legs": {
        "Zlarior 50K": {"qty": 3, "contract": "MNQ", "entry": 21450, "stop": 21430, "target": 21610, "t": t0},
        "Zlarior 25K": {"qty": 2, "contract": "MNQ", "entry": 21450, "stop": 21430, "target": 21610, "t": t0 + 2},
        "Rapid 25K #1": {"qty": 2, "contract": "MNQ", "entry": 21450, "stop": 21430, "target": 21610, "t": t0 + 3},
        "Rapid 25K #2": {"qty": 2, "contract": "MNQ", "entry": 21450.25, "stop": 21430, "target": 21610, "t": t0 + 4}}}
    return {"lit": lit}

