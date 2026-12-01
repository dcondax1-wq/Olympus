"""ONE message style for every phone channel (day-notify2 2026-11-30, owner: "I need better notifications, all of the stuff it gives
me is very confusing. Executions should be e.g. Long 1 MNQ @ 25000. +300 if won. -200 if loses, then the result should give me a
clear result. Other notifications way easier too."). day-onesentence (same day, owner: "Notifications should be a sentence only.
They are coming like paragraphs, and as soon as I close trades I should get a notification."): ONE sentence, <= CAP (110) characters.

sentence(ev, title, body) -> one line, emoji first, $ on every trade message, no ids / e-mails / jargon. lines() = (sentence, "") is
what every channel calls: Telegram (engine/tg_pretty.fmt), the bus's Discord / ntfy / Olympus app copies (engine/alert_bus.deliver),
the Olympus app's own notices (engine/push.app_payload / report_payload), the private ntfy alerts (engine/notify entry_message /
exit_message / problem_message) and tools/pc_report's ntfy alert. one() is THE cap they all end in (word boundary, never mid-number).
ntfy gets the sentence as its message with no Title (ntfy_parts); the app gets it as the title with an empty body.

  entry   "🟢 Short 1 MNQ @ 27,127 on ATLAS 25K: +$636 if it wins, -$80 if it loses."
  win     "✅ Won +$300 on Zlarior 50K (Long 1 MNQ 25,000 → 25,150)."
  loss    "🛑 Lost -$200 on Zlarior 50K (Long 1 MNQ 25,000 → 24,900)."
  hand    "✋ You closed Short 1 MNQ on ATLAS 25K: about +$180."           (engine/live + account_b 'HAND CLOSE'; the market estimate)
          "✋ You closed Long 2 MNQ on MFFU 50K: +$662 (NinjaTrader)."     (NinjaTrader's own $: engine/hand_truth pnl_src)
  day     "📊 Today +$100: 1 win 1 loss (Zlarior 50K +$300, ATLAS 25K -$200)."
  other   "<emoji> <plain title>: <what to do, or the $, or the one fact>."
Pure (reads only notify's small instant-state file for the day's wins / losses and trade_card's saved entry); never raises.
Tests: python -X utf8 -m tests.test_msg_style
"""
from __future__ import annotations

import re

LINE_MAX = 120                  # line 1 (the title)
L2_MAX = 170                    # line 2 (the body: the reason + what to do)
MINUS = "-"
E = {"entry": "\U0001F7E2", "win": "✅", "loss": "\U0001F6D1", "even": "⚪", "day": "\U0001F4CA", "week": "\U0001F5D3️",
     "alarm": "\U0001F6A8", "warn": "⚠️", "pause": "⏸️", "money": "\U0001F4B0", "cal": "\U0001F4C5", "hand": "✋",
     "sun": "☀️", "upd": "\U0001F504", "goal": "\U0001F3C6", "up": "\U0001F4C8", "back": "\U0001F49A", "dish": "\U0001F4E1",
     "info": "ℹ️", "test": "\U0001F9EA", "setup": "\U0001F440", "armed": "\U0001F3AF", "cancel": "✖️",
     "call": "\U0001F4E3"}   # call: the "your call" alert (engine/tp_alert, day-tpalert)
EMOJIS = tuple(E.values())
NOTHING = "Nothing to do."

# words the owner should never have to decode (engine/notify, the Brain, ATLAS, the guards): plain words instead, or gone
JARGON = [
    (r"\bCISD\b", "confirmation"), (r"\bATR\b", "average move"), (r"\blobes?\b", "zone"), (r"\bFVGs?\b", "gap"),
    (r"\bIFVGs?\b", "gap"), (r"\bOB\b", "level"), (r"\bBOS\b", "break"), (r"\bMSS\b", "turn"), (r"\bdisplacement\b", "strong move"),
    (r"\bliquidity sweep\b", "a run past a level"), (r"\bswept\b", "ran past"), (r"\bsweep\b", "run past a level"),
    (r"\bOIF\b", "order file"), (r"\bDLL\b", "daily loss limit"), (r"\bMLL\b", "max loss limit"), (r"\bRTH\b", "the main session"), (r"\bETH\b", "overnight"), (r"\bhb\b", "report"), (r"\bheartbeat\b", "report"),
    (r"\bwatchdog\b", "safety check"), (r"\bself-heal(ed)?\b", "auto-fix"), (r"\breconcile[d]?\b", "check"),
    # day-notify-fix 2026-12-01 (owner: "I want notifications fixed"): code words that still reached the phone
    (r"\bZEUS not polling\b", "Bot not responding"), (r"\bZEUS breaker\b", "Safety brake"), (r"\bZEUS learned\b", "Bot learned"),
    (r"\bbacktest twin\b", "test results"), (r"\bdid not route\b", "did not place"), (r"\brout(?:ed|es)\b", "placed"),
    (r"\broute\b", "place"), (r"\(\s*guards?:\s*clock\s*\)", "(PC clock off)"), (r"\(\s*guards?:[^)]*\)", ""), (r"\bguards?:\s*", ""),
    (r"\bSTARTUP DISARMED\b", "not armed at start"), (r"\s*\(?\bCLOSEPOSITION\b\)?", ""), (r"\bmicros\b", "MNQ"),
    (r"\bLE_(?:Bar)?Feed\b", "the bar feed"), (r"\bLE_TickRec\b", "the tick recorder"), (r"\bLE_\w+", "the NinjaTrader add-on"),
]
BAT_WORDS = {"GO_LIVE_EVAL": "START BOT", "GO_LIVE": "START BOT", "START_BOT": "START BOT", "STOP_BOT": "STOP BOT",
             "START": "START BOT", "STOP": "STOP BOT"}
BAT_RX = re.compile(r"(?:\b[\w.-]+[/\\])*([A-Za-z][A-Za-z0-9_]*)\.bat\b")   # tools/bat/GO_LIVE_EVAL.bat -> START BOT
CODE_RX = re.compile(r"\b(?:git|python|pip|cmd|powershell)\s+\S|[\w/\\.-]+\.(?:py|json|jsonl|txt|log|csv|cs|ps1|md)\b|&&|"
                     r"\bTraceback\b|\bStuck at\b|\b\w+Error\b")   # a sentence a phone cannot use
ACCT_RX = re.compile(r"(?:zlarior|atlas|rapid|blitz|\blit\b|\d+\s?k\b|#\d|funded|eval)", re.I)  # a "<who>:" prefix that names an account
JARGON_RX = [(re.compile(a, re.I), b) for a, b in JARGON]
R_RX = re.compile(r"\s*\(?[+\-−]?\d+(?:\.\d+)?\s?R\b\)?(?:\s*multiple)?")         # "+1.6R", "(-1.0R)", "5.5R": the owner reads $
# account numbers / firm ids: letters + a 5+ digit run (MFFUEVBLDR1234567, FFN12345678) or a bare 7+ digit number. red team #51:
# was any 5+ digit run, which also ate prices and $ ("Stop at 25630.25" -> "Stop at.25", "$10000" -> "$")
ID_RX = re.compile(r"(?<![$\d.,])(?:[A-Za-z][\w-]*\d{5,}[\w-]*|\d{7,})(?![\d.,])")
EMAIL_RX = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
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
    s = EMAIL_RX.sub("", s)                                     # day-onesentence: an e-mail address never reaches the phone
    s = ID_RX.sub("", s)
    s = KEY_RX.sub("", s)
    s = R_RX.sub("", s)
    s = BAT_RX.sub(lambda m: BAT_WORDS.get(m.group(1).upper(), m.group(1).replace("_", " ").title()), s)
    s = re.sub(r"\bLIT\b(?!_)", "Zlarior", s)                    # the owner's name for the bot (LIT = Zlarior)
    s = re.sub(r"\b[a-z]+(?:_[a-z]+)+\b", lambda m: m.group(0).replace("_", " "), s)     # feed_stale -> feed stale
    for rx, b in JARGON_RX:
        s = rx.sub(b, s)
    s = s.replace("−", MINUS)
    s = re.sub(r"\(\s*[,·]?\s*\)", "", s)
    s = re.sub(r"\s+(?:on|for|of)\s*(?=[:;,.)]|$)", "", s)          # "NO stop on <id>:" -> "NO stop:" (the id is gone)
    s = re.sub(r"\s+([,.;:])", r"\1", _WS.sub(" ", s)).strip(" ,;·")
    s = re.sub(r"[,;]\s*\.", ".", s)
    return s if len(s) <= n else one(s, n)                     # day-onesentence: the same word-boundary cut as the cap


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
              "before the close": "closed before the market close", "kill switch": "closed by the kill switch", "flattened": "closed by Flatten",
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


def _paper(name) -> bool:
    try:
        from . import tg_pretty
        return bool(tg_pretty._paper_words(name))
    except Exception:
        return False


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
    n = sum(int(_f(r.get("trades")) or 0) for r in rows or [] if isinstance(r, dict) and not r.get("sim")) \
        if rows and any(isinstance(r, dict) and r.get("trades") is not None for r in rows) else None
    if w is not None:
        score = f"{w} win{'s' if w != 1 else ''} {l} loss{'es' if l != 1 else ''}"
    elif n is not None:
        score = "no trades" if n == 0 else f"{n} trade{'s' if n != 1 else ''}"
    else:
        score = ""
    l1 = _join(f"{E['day']} Today {usd(tot) if abs(tot or 0) > 0.5 else '$0'}" if tot is not None else f"{E['day']} {_plain(title)}", score)
    l2 = _rows_line(rows) if rows else ""
    if not l2:
        acc = [s for s in sentences(body) if MONEY_RX.search(s) and not _paper(s)]
        # day-notify-fix: "Zlarior 50K: +$900 today, +$900 week." -> "Zlarior 50K +$900" (was "+$900 today." inside the ( ))
        parts = [re.sub(r"\s+today\b", "", re.sub(r":\s*", " ", re.split(r",", s)[0])).rstrip(" .") for s in acc[:4]]
        l2 = " · ".join(scrub(x, 40) for x in parts) if acc else NOTHING
    return l1, l2


def week_lines(ev, title, body) -> tuple:
    card = _d(ev.get("card"))
    m = re.search(r"([+\-−]?)\$([\d,]+)", str(title or ""))
    tot = (float(m.group(2).replace(",", "")) * (-1 if m.group(1) in ("-", "−") else 1)) if m else _f(card.get("total"))
    l1 = f"{E['week']} This week {usd(tot) if abs(tot or 0) > 0.5 else '$0'}" if tot is not None else f"{E['week']} {_plain(title)}"
    rows = card.get("rows") if isinstance(card.get("rows"), list) else None
    if rows:
        l2 = " · ".join(f"{scrub(r.get('name'), 28) or 'Account'} {usd(r.get('total', r.get('week', r.get('usd')))) or '$0'}"
                        for r in rows if isinstance(r, dict) and not r.get("sim"))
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
    if re.search(r"\b(failed|lost|locked|closed the account|not ready|needs you|drift|behind|something to fix)\b", tl) and "back" not in tl:
        return E["warn"]                                  # day-notify-fix: "ATLAS 25K failed" was 💰, "NOT READY" / clock drift were ℹ️
    if k.startswith("guard:goal:") or "target reached" in tl or "passed" in tl:
        return E["goal"] if ("reached" in tl or "passed" in tl or k.endswith(":100")) else E["up"]
    if k.startswith(("payout", "life:", "money:")) or "payout" in tl:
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
    return s if not s or s[-1] in ".!?…" else s + "."


def _is_day(ev, title) -> bool:
    k, key = ev.get("kind"), str(ev.get("key") or "")
    return key.startswith("guard:day:") or (k == "daily" and not ev.get("report")) or \
        (str(ev.get("notify_type")) == "daily_summary" and str(title or "").lower().startswith("day "))


def _day_ev(ev) -> dict:
    if ev.get("kind") == "daily" and ev.get("rows") is not None:
        return dict(ev, card={"rows": [dict(r, today=_d(r).get("usd"), name=_d(r).get("name") or _d(r).get("account"))
                                       for r in ev.get("rows") or []]})
    return ev


# ------------------------------------------------------------------------------------------------ ONE sentence (day-onesentence)
# Owner 2026-11-30: "Notifications should be a sentence only. They are coming like paragraphs." Every phone message is now ONE
# line, emoji first, at most CAP characters. one() is THE cap: lines() (every channel's styling) ends in it.
CAP = 110
_TRIM_END = " ,;:·-–→(/&+"
_NAMES = {"Zlarior", "Telegram", "Discord", "Olympus", "Tradovate", "Windows", "Atlas", "Zeus", "Insta", "Kalshi", "Rapid", "Builder",
          "Apex", "Lucid", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Jan", "Feb", "Mar", "Apr",
          "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "I"}
HAND_WORDS = ("hand close", "closed by hand", "hand closed")


def one(s, n: int = CAP) -> str:
    """THE cap every channel's text passes through: one line, at most n characters, cut at a word boundary (a price or $ amount is
    never split: '25,0…' cannot happen), an unclosed '(' part dropped, '…' when cut."""
    s = _WS.sub(" ", str(s or "")).strip()
    if len(s) <= n:
        return s
    cut = s[: n - 1]
    if s[n - 1] != " ":                                   # cut inside a word / number: back to the last space
        sp = cut.rfind(" ")
        cut = cut[:sp] if sp > 0 else re.sub(r"[\d$,.+\-]+$", "", cut)
    cut = cut.rstrip(_TRIM_END + ".")
    if cut.count("(") > cut.count(")"):
        cut = cut[: cut.rfind("(")].rstrip(_TRIM_END + ".")
    return cut + "…"


def _fit(*cands) -> str:
    """The first candidate (most complete first) that fits CAP, else the last one, cut."""
    cs = [_end(c) for c in cands if c]
    for c in cs:
        if len(c) <= CAP:
            return c
    return one(cs[-1]) if cs else ""


def _side(s) -> str:
    s = str(s or "").strip().upper()
    return s.capitalize() if s in ("LONG", "SHORT") else ""


def _on(who: str) -> str:
    return f" on {who}" if who else ""


def _lc(s: str) -> str:
    """'Check the PC' after a colon reads 'check the PC'; names (NinjaTrader, MFFU, Zlarior) keep their capital."""
    w = s.split(" ", 1)[0]
    core = re.sub(r"[^A-Za-z]", "", w)
    if core and core[0].isupper() and (len(core) == 1 or core[1:].islower()) and core not in _NAMES and core != "I":
        return w[0].lower() + s[1:]
    return s


_KEEP_CAPS = {"MNQ", "NQ", "LIT", "ATLAS", "MFFU", "PC", "ZEUS", "BLITZ", "ET", "LONG", "SHORT", "BUY", "SELL", "CPI", "FOMC",
              "STOP", "START", "BOT", "TEST", "OK", "AI", "VWAP", "ORB", "VIX", "NFP", "PCE", "GDP", "EMA", "MACD", "USA", "MES",
              "POSEIDON", "OLYMPUS", "MNQZ", "MNQH"}


_CAPS_RX = re.compile(r"\b[A-Z]{2,}(?:\s+[A-Z]{2,})*\b")


def calm(t: str) -> str:
    """day-notify-fix: no shouting anywhere ('Zlarior 50K: NOT READY at 09:00' -> 'not ready', 'TRADE HAS NO STOP' -> 'Trade has no
    stop'); names, buttons and sizes ('ATLAS 25K', 'START BOT', 'MNQ') stay. A run of one short word ('OK', 'ET') stays."""
    def low(m):
        ws = m.group(0).split()
        if len(ws) == 1 and (len(ws[0]) < 4 or ws[0] in _KEEP_CAPS):
            return m.group(0)
        if all(w in _KEEP_CAPS for w in ws):
            return m.group(0)
        out = [w if w in _KEEP_CAPS and w not in ("STOP", "START", "TEST", "BOT", "LONG", "SHORT") or (w in ("START", "STOP") and
               i + 1 < len(ws) and ws[i + 1] == "BOT") or (w == "BOT" and i and ws[i - 1] in ("START", "STOP")) else w.lower()
               for i, w in enumerate(ws)]
        return " ".join(out)
    s = _CAPS_RX.sub(low, str(t or ""))
    return (s[0].upper() + s[1:]) if s and s[0].islower() and str(t or "")[:1].isupper() else s


def _calm_title(t: str) -> str:
    """'MISSED TRADE' / 'FEED STALE: bars 6 min old' -> 'Missed trade' / 'Feed stale: bars 6 min old' (no shouting); names and
    sizes ('ATLAS 25K') stay as they are."""
    t = calm(t)
    head, sep, rest = t.partition(":")
    ws = head.split()
    alpha = [w for w in ws if w.isalpha()]
    if len(alpha) >= 2 and all(w.isupper() for w in alpha) and any(w not in _KEEP_CAPS for w in alpha):
        out = []
        for i, w in enumerate(ws):
            if not w.isalpha() or w in _KEEP_CAPS:
                out.append(w)
            else:
                out.append(w.capitalize() if i == 0 else w.lower())
        head = " ".join(out)
    return head + sep + rest


def entry_sentence(ev) -> str:
    w = _d(ev.get("web"))
    side = _side(ev.get("side") or w.get("side")) or "Trade"
    q = _f(ev.get("qty") if ev.get("qty") is not None else w.get("qty"))
    c = str(ev.get("contract") or "MNQ")
    p = _f(ev.get("price") if ev.get("price") is not None else w.get("entry"))
    what = f"{side}" + (f" {int(q)}" if q else "") + f" {c}" + (f" @ {px(p)}" if p is not None else "")
    who = _acct(ev)
    _l1, l2 = entry_lines(ev)
    m_win = re.search(r"\+\$[\d,.]+ if it wins", l2)
    m_loss = re.search(r"-\$[\d,.]+ if it loses", l2)
    money = ", ".join(m.group(0) for m in (m_win, m_loss) if m)
    head = f"{E['entry']} {what}{_on(who)}"
    return _fit(f"{head}: {money}" if money else f"{head}: no stop or target in this notice, check the NQ page",
                f"{E['entry']} {what}: {money}" if money else "", head)


def exit_sentence(ev) -> str:
    w = _d(ev.get("web"))
    v = _f(ev.get("usd") if ev.get("usd") is not None else w.get("usd"))
    who = _acct(ev)
    saved = _saved_entry(ev)
    side = _side(ev.get("side") or w.get("side") or saved.get("side"))
    q = _f(ev.get("qty") if ev.get("qty") is not None else w.get("qty")) or _f(saved.get("qty"))
    size = " ".join(x for x in (side, f"{int(q)} MNQ" if q else "") if x)
    raw = " ".join(str(x or "") for x in (w.get("exit"), ev.get("reason"))).strip().lower()
    if any(h in raw for h in HAND_WORDS):                 # day-handclose: the owner closed it at the broker himself
        what = f"{E['hand']} You closed {size or 'the trade'}{_on(who)}"
        if v is not None and str(w.get("pnl_src") or ev.get("pnl_src") or "") in ("fill", "nt_realized"):
            return _fit(f"{what}: {usd(v) if abs(v) > 0.5 else '$0'} (NinjaTrader)", f"{what}: {usd(v)}", what)   # handclose-truth
        return _fit(f"{what}: about {usd(v) if abs(v) > 0.5 else '$0'}" if v is not None else what, what)
    _l1, l2 = exit_lines(ev)
    move = ""
    e_ = _f(w.get("entry")) if _f(w.get("entry")) is not None else _f(saved.get("entry"))
    x_ = _f(w.get("exit_px"))
    if e_ is not None and x_ is not None and abs(x_ - e_) <= max(500.0, e_ * 0.05):
        move = f"{px(e_)} → {px(x_)}"
    elif e_ is not None:
        move = f"in at {px(e_)}"
    why = str(ev.get("reason") or w.get("exit") or "").strip().lower()
    try:
        from . import notify
        why = notify.EXIT_WORDS.get(why.upper(), why).lower()
    except Exception:
        pass
    note = EXIT_PLAIN.get(why, "") if why else ""
    ka = who.lower().startswith("keep-alive on ")       # "🛑 Keep-alive lost -$2.40 on Zlarior 50K", not "Lost … on Keep-alive on …"
    if ka:
        who = who[len("keep-alive on "):]
    if v is None:
        head = f"{E['info']} {'Keep-alive' if ka else 'Trade'} closed{_on(who)}"
    elif v > 0.5:
        head = f"{E['win']} {'Keep-alive won' if ka else 'Won'} {usd(v)}{_on(who)}"
    elif v < -0.5:
        head = f"{E['loss']} {'Keep-alive lost' if ka else 'Lost'} {usd(v)}{_on(who)}"
    else:
        head = f"{E['even']} {'Keep-alive even' if ka else 'Even'} $0{_on(who)}"
    full = " ".join(x for x in (size, move) if x)
    par = lambda *xs: (f" ({', '.join(x for x in xs if x)})" if any(xs) else "")
    return _fit(head + par(full, note), head + par(full), head + par(size, note), head + par(size), head)


def day_sentence(ev, title, body) -> str:
    l1, l2 = day_lines(_day_ev(ev), title, body)
    head = l1.replace(" · ", ": ", 1)                     # "📊 Today +$100: 1 win 1 loss"
    accts = [] if l2 == NOTHING else [x for x in l2.split(" · ") if x]
    cands = [f"{head} ({', '.join(accts[:i])})" for i in range(len(accts), 0, -1)]
    return _fit(*cands, head)


def week_sentence(ev, title, body) -> str:
    l1, l2 = week_lines(ev, title, body)
    card = _d(ev.get("card"))
    if isinstance(card.get("rows"), list) and l2 != NOTHING:
        accts = [x for x in l2.split(" · ") if x]
        return _fit(*[f"{l1} ({', '.join(accts[:i])})" for i in range(len(accts), 0, -1)], l1)
    accts = []
    for x in sentences(body):
        m = re.match(r"^(.{2,40}?):\s*([+\-−]?\$[\d,]+(?:\.\d+)?)", scrub(x))
        if m:
            accts.append(f"{m.group(1)} {m.group(2)}")
    if accts:
        return _fit(*[f"{l1} ({', '.join(accts[:i])})" for i in range(len(accts), 0, -1)], l1)
    return _fit(f"{l1}: {_lc(l2)}" if l2 != NOTHING else "", l1)


def special_sentence(ev, title, body):
    k = ev.get("kind")
    who = scrub(ev.get("account") or "Your account", 40)
    if k == "pc_silent":
        mins = _f(ev.get("minutes"))
        return _end(f"{E['alarm']} Your PC has not reported" + (f" for {int(mins)} min" if mins else "")
                    + ": press STOP BOT, then START BOT")
    if k == "bot_stopped" and not str(title or "").strip():
        return _fit(f"{E['alarm']} {scrub(ev.get('bot') or 'Zlarior', 30)} stopped in trading hours: open the PC and press START BOT",
                    f"{E['alarm']} {scrub(ev.get('bot') or 'Zlarior', 30)} stopped: press START BOT on the PC")
    if k in ("dll_near", "dd_near"):
        lim, left = _f(ev.get("limit")), _f(ev.get("left"))
        what = "its daily loss limit" if k == "dll_near" else "its max loss limit"
        tail = "the bot trades smaller" if k == "dll_near" else "trade small or not at all"
        base = f"{E['warn']} {who} has {usd(left, False) or 'little'} left before {what}"
        return _fit(base + (f" ({usd(lim, False)})" if lim else "") + f"; {tail}", base + f"; {tail}", base)
    if k == "seven_day":
        n = int(_f(ev.get("day")) or 5)
        by = str(ev.get("deadline") or "").strip()
        base = f"{E['cal']} {who}: {n} days with no trade, MFFU closes it after 7"
        return _fit(base + (f", trade by {by}" if by else ""), base)
    if k == "payout_ready":
        return _fit(f"{E['money']} {who} payout ready: {usd(ev.get('amount') or 1000, False)}, request it on MFFU today")
    if k == "hedge_risk":
        nf = [scrub(x, 30) for x in ev.get("not_flat") or []]
        if nf:
            return _fit(f"{E['hand']} Hand trade: wait until every account is flat ({', '.join(nf)} still open)",
                        f"{E['hand']} Hand trade: wait until every account is flat")
        return None
    if k == "channel_down":
        nm = {"telegram": "Telegram", "discord": "Discord", "ntfy": "ntfy", "webpush": "Olympus app"}.get(ev.get("channel"), "One channel's")
        return _end(f"{E['dish']} {nm} alerts are not delivering, so they come here instead")
    if k == "setup":
        t = str(title or "")
        if "cancel" in t.lower():
            return f"{E['cancel']} The possible trade was cancelled."
        if "armed" in t.lower():
            return _fit(f"{E['armed']} {_plain(t)}: ready, the bot enters by itself", f"{E['armed']} {_plain(t)}: ready to enter")
        m = re.search(r"(\d{1,2})/10", t)
        side = re.search(r"\b(LONG|SHORT)\b", t)
        return _end(f"{E['setup']} Possible {side.group(1).capitalize() + ' ' if side else ''}trade forming"
                    + (f" ({m.group(1)} of 10 steps)" if m else "") + ", the bot enters by itself")
    key = str(ev.get("key") or "")
    tl = str(title or "")
    if key.startswith("heal:") or tl.lower().startswith("pc self-heal"):          # day-notify-fix: tools self_heal "needs you"
        b = re.sub(r"^\s*self-heal could not fix:\s*", "", str(body or ""), flags=re.I)
        what, _, nxt = b.partition(". Next: ")
        what, nxt = scrub(what.rstrip(". "), 80), scrub(re.sub(r"\s*\([^)]*\)", "", nxt).rstrip(". "), 70)
        if what:
            return _fit(f"{E['warn']} PC needs you: {what}; {_lc(nxt)}" if nxt else "", f"{E['warn']} PC needs you: {what}")
    if key.startswith("hang:") or tl.lower().startswith(("pc server hung", "pc server hangs")):   # engine/hang_guard
        m = re.search(r"did not answer for (\d+) min", str(body or ""))
        mins = f" for {m.group(1)} min" if m else ""
        low = tl.lower()
        if "again" in low:
            return _end(f"{E['alarm']} The bot keeps freezing: on the PC press STOP BOT, then START BOT")
        if "failed" in low:
            return _end(f"{E['alarm']} The bot froze{mins} and could not restart: on the PC press STOP BOT, then START BOT")
        if "not restarted" in low:
            return _end(f"{E['alarm']} The bot froze with a trade open: it restarts by itself once flat, your stop is at the broker")
        if "restarted" in low:
            return _end(f"{E['upd']} The bot froze{mins} and restarted itself; it comes back armed on its own")
    m = re.match(r"^\s*(MISSED TRADE|Missed trade|Held back by a rule)\s*·\s*([^·]+?)(?:\s*·\s*(LONG|SHORT))?\s*(\d{1,2}:\d{2})?(?:\s*ET)?\s*$", tl)
    if m:                                         # engine/fill_audit "MISSED TRADE · Zlarior · LONG 10:32 ET" (day-notify-fix)
        who, side, hm_ = scrub(m.group(2), 30), (m.group(3) or "").capitalize(), m.group(4)
        b = _WS.sub(" ", str(body or "")).strip()
        mb = re.search(r"\b(LONG|SHORT)\s+(?:\d+\s+MNQ\s+)?at\s+(\d{1,2}:\d{2})", b)
        if mb and not side:                       # "LIT's model took LONG 4 MNQ at 10:32 ET; the bot did not route it (guards: clock)."
            side, hm_ = mb.group(1).capitalize(), hm_ or mb.group(2)
        if "did not:" in b:
            why = b.split("did not:", 1)[1]
        else:
            mp = re.search(r"\(([^()]*)\)\.?\s*$", scrub(b, 400))
            why = mp.group(1) if mp else ("" if mb else b)
        why = re.sub(r"\s*\([^)]*\)", "", scrub(re.sub(r"\s*\([^)]*backtest\)\s*$", "", why), 200)).strip(" .;")
        why = why if len(why) <= 45 and not re.fullmatch(r"(?:it was )?not placed", why, re.I) else ""
        mu = re.search(r"([+\-−]?\$[\d,]+(?:\.\d+)?) in the backtest", b)
        v = _num(mu.group(1)) if mu else None
        money = (f", it would have made {usd(v)}" if v > 0.5 else f", it would have lost {usd(v)}" if v < -0.5 else "") if v is not None else ""
        what = " ".join(x for x in (side or "trade", f"at {hm_} ET" if hm_ else "") if x)
        if m.group(1).lower().startswith("held"):
            base = f"{E['pause']} {who} skipped a {what} on purpose"
            return _fit(f"{base} ({why}){money}" if why else "", f"{base} ({why})" if why else "", base)
        base = f"{E['warn']} Missed trade on {who}: the {what} not placed"
        return _fit(f"{base} ({why}){money}" if why else "", f"{base} ({why})" if why else "", base + money, base)
    m = re.match(r"^ZEUS\s*-\s*[A-Za-z]{3}\s+[A-Za-z]{3}\s+\d{1,2}\s*-\s*(.+)$", tl)                  # tools/morning_brief title
    if m and (key.startswith("guard:brief:") or ev.get("kind") == "brief" or str(ev.get("notify_type")) == "morning_brief"):
        parts = []
        for x in [x.strip() for x in m.group(1).split(" - ") if x.strip()]:
            y = re.match(r"^([+\-−]?\$[\d,]+(?:\.\d+)?)\s+yesterday$", x)
            parts.append(f"yesterday {y.group(1)}" if y else calm(x).lower() if x.isupper() else calm(x))
        return _fit(f"{E['sun']} Good morning: {', '.join(parts)}", f"{E['sun']} Good morning: {parts[0]}" if parts else "")
    if key.startswith("digest:"):
        items = [x for x in sentences(body) if x]
        names = []
        for x in items:
            for e in sorted(EMOJIS, key=len, reverse=True):
                x = x[len(e):].strip() if x.startswith(e) else x
            nm = _calm_title(_plain(re.split(r":\s", x, 1)[0], 40)).rstrip(" .")
            if nm and nm not in names:
                names.append(nm)
        m = re.search(r"\((\d+)\)", str(title or ""))
        n = int(m.group(1)) if m else len(items)
        head = f"{E['info']} {n} quiet notice{'s' if n != 1 else ''} today"
        return _fit(*[f"{head}: {', '.join(names[:i])}" for i in range(len(names), 0, -1)], head)
    return None


_REP_OPEN = re.compile(r"^(?P<who>.+?)\s+(?P<side>LONG|SHORT)\s+opened(?:\s*\|\s*risk\s+\$(?P<risk>[\d,.]+))?"
                       r"(?:\s*\|\s*target\s+\+?\$(?P<gain>[\d,.]+))?", re.I)
_REP_CLOSE = re.compile(r"^(?P<who>.+?)\s+closed\s+(?P<usd>[+\-−]?\$[\d,.]+)", re.I)
_REP_QTY = re.compile(r"\b(LONG|SHORT)\s+(\d+)\s+micros?(?:\s+at\s+([\d,]+(?:\.\d+)?))?", re.I)
_REP_WHY = re.compile(r"(?:micros?:|Closed:)\s*([A-Z][A-Z0-9 ]*?)(?:\s+at\s+([\d,]+(?:\.\d+)?))?,", re.I)


def _num(x):
    try:
        return float(str(x).replace(",", "").replace("−", "-").replace("$", ""))
    except (TypeError, ValueError):
        return None


def report_trade_sentence(ev, title, body):
    """day-notify-fix: the 15-minute report's trade copy (tools/pc_report open: / close:, sent only when the instant alert did not
    get through) in the SAME words as the instant one: '🟢 Short 2 MNQ @ 25,127 on Zlarior 50K: +$396 if it wins, -$84 if it
    loses.' / '✅ Won +$514 on Zlarior 50K (Short 2 MNQ).' / '✋ You closed ...'. Was 'ℹ️ Zlarior 50K SHORT opened | risk $84 | ...'.
    None when the words do not parse (the plain notice then)."""
    key, t, b = str(ev.get("key") or ""), _WS.sub(" ", str(title or "")).strip(), _WS.sub(" ", str(body or "")).strip()
    q = _REP_QTY.search(b)
    if key.startswith("open:"):
        m = _REP_OPEN.match(t)
        if not m:
            return None
        return entry_sentence({"kind": "entry", "account": m.group("who"), "side": m.group("side"), "qty": q.group(2) if q else None,
                               "price": _num(q.group(3)) if q and q.group(3) else None,
                               "gain": _num(m.group("gain")) if m.group("gain") else None,
                               "risk": _num(m.group("risk")) if m.group("risk") else None})
    if key.startswith("close:"):
        m = _REP_CLOSE.match(t)
        if not m:
            return None
        w = _REP_WHY.search(b)
        why = (w.group(1).strip().upper() if w else "")
        web = {"exit": why, "side": q.group(1).upper() if q else None, "qty": _num(q.group(2)) if q else None}
        if q and q.group(3) and w and w.group(2):
            web.update(entry=_num(q.group(3)), exit_px=_num(w.group(2)))
        return exit_sentence({"kind": "exit", "account": m.group("who"), "usd": _num(m.group("usd")), "side": web["side"],
                              "qty": web["qty"], "reason": why, "web": web})
    return None


def _clause(x: str, money: bool = False) -> str:
    """The short part of a long sentence: the part with the $ (money) or the first part, before a colon."""
    parts = [p.strip() for p in re.split(r":\s+", x) if p.strip()]
    if money:
        return next((p for p in reversed(parts) if MONEY_RX.search(p)), "")
    return parts[0] if parts and len(parts[0].split()) >= 3 else ""


def _colons(s: str) -> str:
    """One ': ' per sentence: '🚨 Bot down: open the PC: if it stays' -> '🚨 Bot down: open the PC, if it stays' (day-notify-fix)."""
    i = s.find(": ")
    return s if i < 0 else s[: i + 2] + s[i + 2:].replace(": ", ", ")


def notice_sentence(ev, title, body) -> str:
    e = emoji_for(ev, title, body)
    title = re.sub(r"\s+·\s+(?=[A-Za-z])", " on ", str(title or ""), count=1)      # "MISSED TRADE · Zlarior" -> "... on Zlarior"
    body = "\n".join(x for x in sentences(body) if not CODE_RX.search(x))         # a git line / file name is no use on a phone
    t = _calm_title(_plain(title) or scrub((sentences(body) or [""])[0])).rstrip(" .:;") or "Olympus notice"
    t = t[0].upper() + t[1:]
    if re.search(r"no trade for \d+ days?$", t) and "MFFU" not in t:
        t += " (MFFU's limit is 7 days)"                 # the 7-day rule: the number that matters, in the sentence itself
    ss = [scrub(s, L2_MAX) for s in sentences(body)]
    ss = [s for s in ss if s and s != NOTHING and s not in t and not _repeats(s, t) and len(s.split()) >= 3]
    act = next((s for s in ss if ACTION_RX.match(s)), "") or next((s for s in ss if ACTION_RX.search(s)), "")
    mon = "" if MONEY_RX.search(t) else (next((s for s in ss if MONEY_RX.search(s) and re.search(r"\b(at most|max|worst|up to|left|limit)\b", s, re.I)), "")
                                         or next((s for s in ss if MONEY_RX.search(s)), ""))
    expl = next((s for s in ss if s not in (act, mon) and not _jargony(s)), "")
    order = [mon, expl] if e in CALM else [act, mon, expl]          # a problem: what to do first; calm news: the $ first
    sep = "; " if ":" in t else ": "
    cands = []
    for x in order:
        bare = re.sub(r"\s*\([^)]*\)", "", x)                       # "(in and out, about -$2.40)" off when it does not fit
        then = re.split(r",\s+then\s+", bare)[-1] if ", then " in bare else ""
        short = re.split(r"\s+(?:while|because|so that|until|unless)\s+", then or bare)[0]
        for y in (x, bare, then, short if short != (then or bare) else "", _clause(x, money=x == mon and x != act)):
            if y and (x != mon or x == act or MONEY_RX.search(y)):
                cands.append(_colons(f"{e} {t}{sep}{_lc(calm(y).rstrip('.'))}"))
    return _fit(*cands, _colons(f"{e} {t}"))


def sentence(ev: dict, title: str = "", body: str = "") -> str:
    """THE one sentence for one event, every channel: emoji first, $ on trades, no ids / jargon, <= CAP characters. Never raises."""
    try:
        ev = ev if isinstance(ev, dict) else {}
        k = ev.get("kind")
        key = str(ev.get("key") or "")
        t0 = str(title or "").strip()
        if t0.startswith(EMOJIS) and not str(body or "").strip() and k not in ("entry", "exit"):
            return one(t0)                                # already one sentence (a styled payload sent on): never restyled
        if k == "test":                                   # TEST_ALERT: its own words, one line ("🧪 TEST: …, stop …, risk $228.")
            t1 = t0 if t0.startswith(EMOJIS) else f"{E['test']} {t0 or 'Test'}"
            b1 = re.split(r"(?<=[.!?])\s", _WS.sub(" ", str(body or "")).strip())[0].rstrip(".")
            return one(_fit(f"{t1.rstrip('.')}, {b1}" if b1 else t1, t1))
        rt = report_trade_sentence(ev, title, body) if key.startswith(("open:", "close:")) else None
        if rt:
            s = rt
        elif k == "entry" and not ev.get("report"):
            s = entry_sentence(ev)
        elif k == "exit" and not ev.get("report"):
            s = exit_sentence(ev)
        elif _is_day(ev, title):
            s = day_sentence(ev, title, body)
        elif key.startswith("guard:week:") or str(ev.get("notify_type")) == "weekly_report":
            s = week_sentence(ev, title, body)
        else:
            s = special_sentence(ev, title, body) or notice_sentence(ev, title, body)
        if not s.startswith(EMOJIS):
            s = f"{E['info']} {s}"
        return one(s)
    except Exception:
        return one(f"{E['info']} {_end(scrub(title, 100) or 'Olympus notice')}")


def lines(ev: dict, title: str = "", body: str = "") -> tuple:
    """(the one sentence, ""): every channel's styling goes through here (Telegram, the bus's Discord / ntfy / app copies, the app's
    own notices, ntfy direct, pc_report). An empty body = the channel shows the sentence alone. Never raises."""
    return sentence(ev, title, body), ""


def text(ev: dict, title: str = "", body: str = "") -> str:
    return sentence(ev, title, body)


def ntfy_parts(title, body) -> tuple:
    """ntfy refuses an empty message ('triggered'): the one sentence goes as the message, no Title header ("" = leave it out)."""
    t, b = str(title or "").strip(), str(body or "").strip()
    if t and not b:
        return "", t
    return t, b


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
        if (p.get("keepalive") or str(p.get("title") or "").startswith("Keep-alive")) and not str(name).startswith("Keep-alive"):
            name = f"Keep-alive on {name}"        # day-notify-fix: the app said "Lost -$2.40" where Telegram said "Keep-alive lost"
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
    """The payload with title = the one sentence, body "" (Olympus app + ntfy). A test notice keeps its words, on one line. Never
    raises."""
    try:
        q = dict(_d(p))
        if q.get("styled"):
            return q
        ev = {"kind": "test"} if q.get("kind") == "test" else from_payload(q)
        a, b = lines(ev, q.get("title") or "", q.get("body") or "")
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
