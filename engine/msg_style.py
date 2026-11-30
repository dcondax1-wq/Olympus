"""ONE message style for every phone channel (day-notify2 2026-11-30, owner: "I need better notifications, all of the stuff it gives
me is very confusing. Executions should be e.g. Long 1 MNQ @ 25000. +300 if won. -200 if loses, then the result should give me a
clear result. Other notifications way easier too.").

lines(ev, title, body) -> (line1, line2): at most 2 short lines, emoji first, $ on every trade line, no ids, no jargon. Used by
Telegram (engine/tg_pretty.fmt), the bus's Discord / ntfy / Olympus app copies (engine/alert_bus.deliver), the Olympus app's own
trade notices (engine/push.app_payload / report_payload) and the private ntfy alerts (engine/notify.entry_message / exit_message /
problem_message / _post). The same event reads the same everywhere.

  entry   "🟢 LONG 1 MNQ @ 25,000 · Zlarior 50K"      "✅ +$300 if it wins · 🛑 -$200 if it loses"
  win     "✅ WON +$300 · Zlarior 50K"                "LONG 1 MNQ 25,000 → 25,150 · today +$300"
  loss    "🛑 LOST -$200 · Zlarior 50K"               "LONG 1 MNQ 25,000 → 24,900 · today -$200"
  even    "⚪ EVEN $0 · Zlarior 50K"                  "LONG 1 MNQ 25,000 → 25,000 · today +$0"
  day     "📊 Today +$608 · 2 wins 1 loss"            "Zlarior 50K +$660 · ATLAS 25K -$52"
  other   "<emoji> one plain sentence"                "what to do (or: Nothing to do.)"
Pure (reads only notify's small instant-state file for the day's wins / losses and trade_card's saved entry); never raises: any
trouble = the title and the first sentence, cut, with an emoji. Tests: python -X utf8 -m tests.test_msg_style
"""
from __future__ import annotations

import re

LINE_MAX = 120                  # line 1 (the title)
L2_MAX = 170                    # line 2 (the body: the reason + what to do)
MINUS = "-"
E = {"entry": "\U0001F7E2", "win": "✅", "loss": "\U0001F6D1", "even": "⚪", "day": "\U0001F4CA", "week": "\U0001F5D3️",
     "alarm": "\U0001F6A8", "warn": "⚠️", "pause": "⏸️", "money": "\U0001F4B0", "cal": "\U0001F4C5", "hand": "✋",
     "sun": "☀️", "upd": "\U0001F504", "goal": "\U0001F3C6", "up": "\U0001F4C8", "back": "\U0001F49A", "dish": "\U0001F4E1",
     "info": "ℹ️", "test": "\U0001F9EA", "setup": "\U0001F440", "armed": "\U0001F3AF", "cancel": "✖️"}
EMOJIS = tuple(E.values())
NOTHING = "Nothing to do."

# words the owner should never have to decode (engine/notify, the Brain, ATLAS, the guards): plain words instead, or gone
JARGON = [
    (r"\bCISD\b", "confirmation"), (r"\bATR\b", "average move"), (r"\blobes?\b", "zone"), (r"\bFVGs?\b", "gap"),
    (r"\bIFVGs?\b", "gap"), (r"\bOB\b", "level"), (r"\bBOS\b", "break"), (r"\bMSS\b", "turn"), (r"\bdisplacement\b", "strong move"),
    (r"\bliquidity sweep\b", "a run past a level"), (r"\bswept\b", "ran past"), (r"\bsweep\b", "run past a level"),
    (r"\bOIF\b", "order file"), (r"\bDLL\b", "daily loss limit"), (r"\bMLL\b", "max loss limit"), (r"\bRTH\b", "the main session"), (r"\bETH\b", "overnight"), (r"\bhb\b", "report"), (r"\bheartbeat\b", "report"),
    (r"\bwatchdog\b", "safety check"), (r"\bself-heal(ed)?\b", "auto-fix"), (r"\breconcile[d]?\b", "check"),
]
JARGON_RX = [(re.compile(a, re.I), b) for a, b in JARGON]
R_RX = re.compile(r"\s*\(?[+\-−]?\d+(?:\.\d+)?\s?R\b\)?(?:\s*multiple)?")         # "+1.6R", "(-1.0R)", "5.5R": the owner reads $
# account numbers / firm ids: letters + a 5+ digit run (MFFUEVBLDR1234567, FFN12345678) or a bare 7+ digit number. red team #51:
# was any 5+ digit run, which also ate prices and $ ("Stop at 25630.25" -> "Stop at.25", "$10000" -> "$")
ID_RX = re.compile(r"(?<![$\d.,])(?:[A-Za-z][\w-]*\d{5,}[\w-]*|\d{7,})(?![\d.,])")
KEY_RX = re.compile(r"\b(?:cond|guard|fill|out|crit|back|auto|rep|ka|setup):[\w:.-]+")  # internal keys / codes
ACTION_RX = re.compile(r"\b(place|press|request|run|wait|check|open|type|restart|start bot|stop bot|trade by|call|log in|tap|"
                       r"reply|send|do not|don't|double-click|click|install|buy|turn on|turn off|switch|connect|plug|"
                       r"right-click|trade small|go to)\b", re.I)
CALM = (E["info"], E["back"], E["goal"], E["up"], E["money"], E["upd"], E["sun"], E["test"])   # "Nothing to do." only on these
MONEY_RX = re.compile(r"[+\-−]?\$\d")
_WS = re.compile(r"\s+")
_LEAD = re.compile(r"^[\W_]+", re.UNICODE)


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def usd(x, sign: bool = True) -> str:
    v = _f(x)
    if v is None:
        return ""
    a = abs(v)
    s = f"${a:,.2f}" if (a < 100 and abs(a - round(a)) >= 0.005) else f"${a:,.0f}"     # "$2.50" stays exact; "$1,240" whole
    if v < -0.004:
        return MINUS + s
    return ("+" + s) if sign and v > 0.004 else s


def px(x) -> str:
    v = _f(x)
    if v is None:
        return ""
    return f"{v:,.0f}" if abs(v - round(v)) < 0.001 else f"{v:,.2f}"


def scrub(s, n: int = LINE_MAX) -> str:
    """Plain words: ids out, internal keys out, R multiples out, jargon replaced, one line, cut at n."""
    s = str(s or "")
    try:
        from . import notify
        s = notify.mask_ids(s)
    except Exception:
        pass
    s = re.sub(r"\.\.\.\d{2,}", "", s)
    s = ID_RX.sub("", s)
    s = KEY_RX.sub("", s)
    s = R_RX.sub("", s)
    for rx, b in JARGON_RX:
        s = rx.sub(b, s)
    s = s.replace("−", MINUS)
    s = re.sub(r"\(\s*[,·]?\s*\)", "", s)
    s = re.sub(r"\s+([,.;:])", r"\1", _WS.sub(" ", s)).strip(" ,;·")
    s = re.sub(r"[,;]\s*\.", ".", s)
    return s if len(s) <= n else s[: n - 1].rstrip(" ,;:·-") + "…"


def _plain(s, n: int = LINE_MAX) -> str:
    """A producer's title without its own leading emoji / bullets (never two emojis), scrubbed."""
    s = _WS.sub(" ", str(s or "")).strip()
    if s and not s[0].isalnum() and s[0] not in "+-$(":
        s = _LEAD.sub("", s).strip()
    return scrub(s, n)


def _join(*parts) -> str:
    return " · ".join(p for p in (str(x or "").strip() for x in parts) if p)


_SENT_RX = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9$(+\-])")


def sentences(body) -> list:
    out = []
    for ln in str(body or "").splitlines():
        ln = ln.strip(" -*•\t")
        if not ln:
            continue
        for part in re.split(r";\s+(?=[A-Z])", ln):
            out += [x.strip() for x in _SENT_RX.split(part) if x.strip()]
    return out


def _repeats(x: str, title: str) -> bool:
    w = set(re.findall(r"[a-z0-9]+", x.lower()))
    t = set(re.findall(r"[a-z0-9]+", str(title or "").lower()))
    return bool(w) and len(w & t) / len(w) >= 0.5


# ------------------------------------------------------------------------------------------------ trades
def _acct(ev) -> str:
    return scrub(ev.get("account") or _d(ev.get("web")).get("account") or "", 40)


def _saved_entry(ev) -> dict:
    """trade_card's saved entry (logs/cards/<entry_t>.json: entry / stop / target / qty / side), for an exit without its prices."""
    try:
        from . import trade_card
        et_ = trade_card.entry_time(_d(ev.get("web")) or ev)
        return trade_card._load(et_) if et_ else {}
    except Exception:
        return {}


def _today_from(ev) -> float | None:
    m = re.search(r"today\s*([+\-−]?)\$([\d,]+(?:\.\d+)?)", str(ev.get("after") or ""))
    if m:
        v = float(m.group(2).replace(",", ""))
        return -v if m.group(1) in ("-", "−") else v
    return _f(ev.get("today"))


def entry_lines(ev) -> tuple:
    w = _d(ev.get("web"))
    side = str(ev.get("side") or w.get("side") or "").upper() or "TRADE"
    q = _f(ev.get("qty") if ev.get("qty") is not None else w.get("qty"))
    c = str(ev.get("contract") or "MNQ")
    p = _f(ev.get("price") if ev.get("price") is not None else w.get("entry"))
    l1 = _join(f"{E['entry']} {side}" + (f" {int(q)}" if q else "") + f" {c}" + (f" @ {px(p)}" if p is not None else ""), _acct(ev))
    gain, risk = _f(ev.get("gain")), _f(ev.get("risk"))
    if gain is None or risk is None:                      # from the prices when the event has no $ yet (the app / ntfy payloads)
        e_, st, tg = p, _f(ev.get("stop") if ev.get("stop") is not None else w.get("stop")), _f(ev.get("target") if ev.get("target") is not None else w.get("target"))
        pv = 20.0 if c.upper().startswith("NQ") else 2.0
        if risk is None and None not in (e_, st, q):
            risk = abs(e_ - st) * pv * q
        if gain is None and None not in (e_, tg, q):
            gain = abs(tg - e_) * pv * q
    parts = []
    if gain is not None:
        parts.append(f"{E['win']} +${abs(gain):,.0f} if it wins")
    if risk is not None:
        parts.append(f"{E['loss']} -${abs(risk):,.0f} if it loses")
    return l1, (" · ".join(parts) if parts else "No stop / target in this notice: check the trade on the NQ page.")


EXIT_PLAIN = {"target": "", "stop": "", "breakeven": "", "time exit": "closed at the time limit", "day's end": "closed at the day's end",
              "before the close": "closed before the market close", "kill switch": "closed by the kill switch", "flattened": "closed by hand",
              "for a lit entry": "closed for a Zlarior entry", "no-hedge rule": "closed: no-hedge rule", "news": "closed for the news",
              "cut early": "cut early", "15-min rule": "closed by the 15-minute rule", "time stop": "closed at the time limit",
              "banked": "profit banked", "mffu price-limit rule": "closed by MFFU's price-limit rule"}


def exit_lines(ev) -> tuple:
    w = _d(ev.get("web"))
    v = _f(ev.get("usd") if ev.get("usd") is not None else w.get("usd"))
    who = _acct(ev)
    if v is None:
        head = f"{E['info']} Trade closed"
    elif v > 0.5:
        head = f"{E['win']} WON {usd(v)}"
    elif v < -0.5:
        head = f"{E['loss']} LOST {usd(v)}"
    else:
        head = f"{E['even']} EVEN $0"
    l1 = _join(head, who)
    saved = _saved_entry(ev)
    side = str(ev.get("side") or w.get("side") or saved.get("side") or "").upper()
    q = _f(ev.get("qty") if ev.get("qty") is not None else w.get("qty")) or _f(saved.get("qty"))
    e_ = _f(w.get("entry")) if _f(w.get("entry")) is not None else _f(saved.get("entry"))
    x_ = _f(w.get("exit_px"))
    if e_ is not None and x_ is not None and abs(x_ - e_) > max(500.0, e_ * 0.05):
        x_ = None                                         # a price that cannot be this trade's: leave it out
    move = ""
    if e_ is not None and x_ is not None:
        move = f"{px(e_)} → {px(x_)}"
    elif e_ is not None:
        move = f"in at {px(e_)}"
    what = " ".join(x for x in (side, f"{int(q)} MNQ" if q else "", move) if x)
    why = str(ev.get("reason") or w.get("exit") or "").strip().lower()
    try:
        from . import notify
        why = notify.EXIT_WORDS.get(why.upper(), why).lower()
    except Exception:
        pass
    note = EXIT_PLAIN.get(why, "") if why else ""
    today = _today_from(ev)
    return l1, _join(what, note, f"today {usd(today) if abs(today or 0) > 0.5 else '$0'}" if today is not None else "") or NOTHING


# ------------------------------------------------------------------------------------------------ day / week summaries
def _wins_losses(day: str | None = None) -> tuple:
    """(wins, losses) of today's real closes the phone got (engine/notify instant state). (None, None) when unknown."""
    try:
        import datetime as dt
        from zoneinfo import ZoneInfo
        from . import notify
        st = notify._instant_state()
        et = ZoneInfo("America/New_York")
        d = day or dt.datetime.now(et).date().isoformat()
        cl = [c for c in st.get("closes") or [] if isinstance(c, dict)
              and dt.datetime.fromtimestamp(float(c.get("t") or 0), et).date().isoformat() == d]
        if not cl:
            return None, None
        return sum(1 for c in cl if (_f(c.get("usd")) or 0) > 0.5), sum(1 for c in cl if (_f(c.get("usd")) or 0) < -0.5)
    except Exception:
        return None, None


def _rows_line(rows) -> str:
    out = []
    for r in rows or []:
        if not isinstance(r, dict) or r.get("sim"):
            continue
        try:
            from . import tg_pretty
            if tg_pretty._paper_words(r.get("name")):
                continue
        except Exception:
            pass
        nm = scrub(r.get("name"), 28) or "Account"
        out.append(f"{nm} {usd(r.get('today')) or '$0'}")
    return " · ".join(out[:4])


def day_lines(ev, title, body) -> tuple:
    card = _d(ev.get("card"))
    rows = card.get("rows")
    tot = None
    if rows:
        real = [r for r in rows if isinstance(r, dict) and not r.get("sim")]
        tot = sum(_f(r.get("today")) or 0 for r in real)
    if tot is None:
        m = re.search(r"([+\-−]?)\$([\d,]+)", str(title or ""))
        if m:
            tot = float(m.group(2).replace(",", "")) * (-1 if m.group(1) in ("-", "−") else 1)
    day = str(ev.get("key") or "").split(":")[-1] if str(ev.get("key") or "").startswith("guard:day:") else None
    w, l = _wins_losses(day if day and re.match(r"^\d{4}-\d{2}-\d{2}$", day) else None)
    n = sum(int(_f(r.get("trades")) or 0) for r in rows or [] if isinstance(r, dict) and not r.get("sim")) if rows else None
    if w is not None:
        score = f"{w} win{'s' if w != 1 else ''} {l} loss{'es' if l != 1 else ''}"
    elif n is not None:
        score = "no trades" if n == 0 else f"{n} trade{'s' if n != 1 else ''}"
    else:
        score = ""
    l1 = _join(f"{E['day']} Today {usd(tot) if abs(tot or 0) > 0.5 else '$0'}" if tot is not None else f"{E['day']} {_plain(title)}", score)
    l2 = _rows_line(rows) if rows else ""
    if not l2:
        acc = [s for s in sentences(body) if MONEY_RX.search(s)]
        l2 = scrub(" · ".join(re.sub(r":\s*", " ", re.split(r",", s)[0]) for s in acc[:3])) if acc else NOTHING
    return l1, l2


def week_lines(ev, title, body) -> tuple:
    card = _d(ev.get("card"))
    m = re.search(r"([+\-−]?)\$([\d,]+)", str(title or ""))
    tot = (float(m.group(2).replace(",", "")) * (-1 if m.group(1) in ("-", "−") else 1)) if m else _f(card.get("total"))
    l1 = f"{E['week']} This week {usd(tot) if abs(tot or 0) > 0.5 else '$0'}" if tot is not None else f"{E['week']} {_plain(title)}"
    rows = card.get("rows") if isinstance(card.get("rows"), list) else None
    if rows:
        l2 = " · ".join(f"{scrub(r.get('name'), 28) or 'Account'} {usd(r.get('total', r.get('week', r.get('usd')))) or '$0'}"
                        for r in rows if isinstance(r, dict) and not r.get("sim"))[:LINE_MAX]
    else:
        acc = [s for s in sentences(body) if MONEY_RX.search(s)]
        l2 = scrub(acc[0]) if acc else NOTHING
    return l1, l2 or NOTHING


# ------------------------------------------------------------------------------------------------ everything else
def emoji_for(ev, title, body) -> str:
    k = str(ev.get("key") or "")
    nt = str(ev.get("notify_type") or "")
    t = f"{title} {body}".lower()
    tl = str(title or "").lower()
    if ev.get("kind") == "test" or tl.startswith("test"):
        return E["test"]
    if k.startswith(("pc_back:", "back:")) or "is back" in tl or "back to normal" in tl or "resolved" in tl:
        return E["back"]
    if k.startswith("pc_silent:") or nt == "pc_silent" or "silent" in tl:
        return E["alarm"]
    if ev.get("kind") == "bot_stopped" or ev.get("dual") or "no stop" in t or "stop missing" in t or "not running" in tl \
            or re.search(r"\b(bot|server|ninjatrader|pc)\b.*\b(stopped|down|closed|crashed)\b", tl):
        return E["alarm"]
    if k.startswith("guard:goal:") or "target reached" in tl or "passed" in tl:
        return E["goal"] if ("reached" in tl or "passed" in tl or k.endswith(":100")) else E["up"]
    if k.startswith(("payout", "life:")) or "payout" in tl:
        return E["money"]
    if k.startswith("guard:quiet:") or "no trade for" in tl:
        return E["cal"]
    if "missed trade" in tl:
        return E["warn"]                                  # a fault cost a trade: a real problem
    if "no trade today" in t or "held back" in tl or "missed" in t or "skipped" in tl or "paused" in tl or "not placed" in tl:
        return E["pause"]
    if re.search(r"did not go through|not confirmed|refused|rejected|failed|stuck", tl):
        return E["warn"]
    if k.startswith("guard:brief:") or nt == "morning_brief" or "brief" in tl or "good morning" in tl:
        return E["sun"]
    if "update" in tl:
        return E["upd"]
    if "hand trade" in tl or "hedge" in t:
        return E["hand"]
    if k.startswith(("guard:dd:", "guard:dll:", "guard:risk:", "rapid10k:", "risk:", "cond:")) or nt in ("room_low", "problems") \
            or ev.get("kind") == "problem" or "limit" in tl or "warn" in tl or "fail" in tl or "error" in tl or "problem" in tl:
        return E["warn"]
    return E["info"]


def _jargony(s: str) -> bool:
    return any(rx.search(s) for rx, _b in JARGON_RX) or bool(ID_RX.search(s))      # an R multiple scrubs out cleanly


def _end(s: str) -> str:
    s = s.rstrip()
    return s if not s or s[-1] in ".!?)" else s + "."


def _action_or_money(body, title, have: str = "", calm: bool = True) -> str:
    """Line 2 of a notice: the $ (when the title has none) or the one sentence that explains it, then what to do, or
    'Nothing to do.' when there is nothing to do (and it fits)."""
    ss = [s for s in sentences(body) if scrub(s) and scrub(s) not in have and not _repeats(s, title)]
    act = next((s for s in ss if ACTION_RX.match(s.strip())), "") or next((s for s in ss if ACTION_RX.search(s)), "")
    mon = ""
    if not MONEY_RX.search(str(title or "")):
        mon = next((s for s in ss if MONEY_RX.search(s) and re.search(r"\b(at most|max|worst|up to|left|limit)\b", s, re.I)), "") \
            or next((s for s in ss if MONEY_RX.search(s)), "")
    rest = [s for s in ss if s not in (act, mon)]
    expl = next((s for s in rest if not _jargony(s)), "") or (rest[0] if rest else "")    # the plain-word sentence first
    lead = scrub(mon, L2_MAX) if mon and mon != act else scrub(expl, L2_MAX) if expl else ""
    tail = scrub(act, L2_MAX) if act else (NOTHING if calm else "")
    both = f"{_end(lead)} {tail}".strip() if lead else tail
    if both and len(both) <= L2_MAX:
        return both
    return scrub(act, L2_MAX) if act else (_end(lead) if lead else (NOTHING if calm else "See the PC."))


def notice_lines(ev, title, body) -> tuple:
    e = emoji_for(ev, title, body)
    t = _plain(title) or scrub((sentences(body) or [""])[0])
    if not t:
        t = "Olympus notice"
    return f"{e} {t}", _action_or_money(body, t, calm=e in CALM)


def special_lines(ev, title, body):
    k = ev.get("kind")
    if k == "pc_silent":
        mins = _f(ev.get("minutes"))
        return f"{E['alarm']} Your PC has not reported" + (f" for {int(mins)} min" if mins else ""), "Check the PC: press STOP BOT, then START BOT."
    if k == "bot_stopped" and not str(title or "").strip():
        return (f"{E['alarm']} {scrub(ev.get('bot') or 'Zlarior', 30)} stopped in trading hours",
                "Open the PC and press START BOT.")
    if k in ("dll_near", "dd_near"):
        lim, left = _f(ev.get("limit")), _f(ev.get("left"))
        what = "the daily loss limit" if k == "dll_near" else "the max loss limit"
        who = scrub(ev.get("account") or "Your account", 40)
        return (f"{E['warn']} {who}: {usd(left, False)} left before {what}" + (f" ({usd(lim, False)})" if lim else ""),
                "The bot trades smaller. No hand trades today." if k == "dll_near" else "Trade small or not at all until it recovers.")
    if k == "seven_day":
        who = scrub(ev.get("account") or "Your account", 40)
        n = int(_f(ev.get("day")) or 5)
        return f"{E['cal']} {who}: {n} days with no trade (MFFU closes it after 7)", f"Trade by {ev.get('deadline') or 'day 7'}: the bot will if it gets a setup."
    if k == "payout_ready":
        who = scrub(ev.get("account") or "Your account", 40)
        return f"{E['money']} {who}: payout ready, {usd(ev.get('amount') or 1000, False)}", "Request it on MFFU today."
    if k == "hedge_risk":
        nf = [scrub(x, 30) for x in ev.get("not_flat") or []]
        if nf:
            return f"{E['hand']} Hand trade: wait", f"Not flat yet: {', '.join(nf)}. Wait until every account is flat."
        return f"{E['hand']} {_plain(title) or 'Hand trade risk'}", _action_or_money(body, title)
    if k == "channel_down":
        nm = {"telegram": "Telegram", "discord": "Discord", "ntfy": "ntfy", "webpush": "the Olympus app"}.get(ev.get("channel"), "One alert channel")
        return f"{E['dish']} Alerts: {nm} is not delivering", "Your alerts come here instead. Run TEST_ALERT on the PC to check."
    if k == "setup":
        t = str(title or "")
        if "cancel" in t.lower():
            return f"{E['cancel']} The possible trade was cancelled", NOTHING
        if "armed" in t.lower():
            return f"{E['armed']} {_plain(t)}: ready to enter", "Nothing to do: the bot enters by itself."
        m = re.search(r"(\d{1,2})/10", t)
        side = re.search(r"\b(LONG|SHORT)\b", t)
        return (f"{E['setup']} Possible {side.group(1) + ' ' if side else ''}trade forming" + (f" ({m.group(1)} of 10 steps)" if m else ""),
                "Nothing to do: the bot enters by itself if it completes.")
    return None


def lines(ev: dict, title: str = "", body: str = "") -> tuple:
    """(line1, line2) for one event, every channel. Never raises."""
    try:
        ev = ev if isinstance(ev, dict) else {}
        k = ev.get("kind")
        key = str(ev.get("key") or "")
        if k == "test":
            return scrub(title, 140) or f"{E['test']} Test", scrub(body, 140) or NOTHING
        if k == "entry" and not ev.get("report"):
            l1, l2 = entry_lines(ev)
        elif k == "exit" and not ev.get("report"):
            l1, l2 = exit_lines(ev)
        elif key.startswith("guard:day:") or (k == "daily" and not ev.get("report")) or str(ev.get("notify_type")) == "daily_summary" and str(title or "").lower().startswith("day "):
            if k == "daily" and ev.get("rows") is not None:
                ev = dict(ev, card={"rows": [dict(r, today=_d(r).get("usd")) for r in ev.get("rows") or []]})
            l1, l2 = day_lines(ev, title, body)
        elif key.startswith("guard:week:") or str(ev.get("notify_type")) == "weekly_report":
            l1, l2 = week_lines(ev, title, body)
        else:
            sp = special_lines(ev, title, body)
            l1, l2 = sp if sp else notice_lines(ev, title, body)
        l1 = _keep_emoji(l1)
        l2 = scrub(l2, L2_MAX) or NOTHING
        return l1, l2
    except Exception:
        return f"{E['info']} {scrub(title, 100) or 'Olympus notice'}", NOTHING


def _keep_emoji(l1: str) -> str:
    """Scrub line 1 but keep its leading emoji (and an emoji used as a label inside, e.g. the entry's ✅ / 🛑)."""
    for e in sorted(EMOJIS, key=len, reverse=True):
        if l1.startswith(e):
            return e + " " + scrub(l1[len(e):], LINE_MAX)
    return f"{E['info']} " + scrub(l1, LINE_MAX)


def text(ev: dict, title: str = "", body: str = "") -> str:
    a, b = lines(ev, title, body)
    return f"{a}\n{b}"


# ------------------------------------------------------------------------------------------------ the Olympus app / ntfy payloads
def from_payload(p: dict) -> dict:
    """A bus-like event from an engine/push payload (fill / outcome / report / risk / text) for lines()."""
    p = _d(p)
    k = p.get("kind")
    if k in ("fill", "outcome"):
        try:
            from . import notify
            name = notify.display_name(p)
        except Exception:
            name = str(p.get("account") or "")
        ev = {"kind": "entry" if k == "fill" else "exit", "key": str(p.get("key") or ""), "account": name, "side": p.get("side"),
              "qty": p.get("qty"), "web": p}
        if k == "fill":
            ev.update(price=p.get("entry"), stop=p.get("stop"), target=p.get("target"), contract=p.get("contract") or "MNQ")
        else:
            ev.update(usd=p.get("usd"), reason=p.get("exit"))
            try:
                from . import notify
                c = notify.exit_context(p)
                if _f(c.get("day")) is not None:
                    ev["today"] = c["day"]
            except Exception:
                pass
        return ev
    return {"kind": "report" if k == "report" else ("problem" if k in ("risk", "problem", "system") else str(k or "report")),
            "key": str(p.get("key") or "").replace("rep:", "", 1), "notify_type": p.get("notify_type"), "dual": bool(p.get("dual"))}


def styled(p: dict) -> dict:
    """The payload with title / body in the one style (Olympus app + ntfy). A test notice keeps its words. Never raises."""
    try:
        q = dict(_d(p))
        if q.get("kind") == "test" or q.get("styled"):
            return q
        a, b = lines(from_payload(q), q.get("title") or "", q.get("body") or "")
        q.update(title=a, body=b, styled=True)
        return q
    except Exception:
        return dict(_d(p))


def header(s, n: int = 160) -> str:
    """An HTTP header value for ntfy's Title: plain ASCII as it is, else RFC 2047 UTF-8 (ntfy decodes it), so the emoji shows."""
    s = str(s or "")[:n]
    try:
        s.encode("ascii")
        return s
    except UnicodeEncodeError:
        import base64
        return "=?UTF-8?B?" + base64.b64encode(s.encode("utf-8")).decode("ascii") + "?="
