"""ONE message style on every channel (day-notify2 2026-11-30; day-onesentence: ONE sentence, <= 110 characters): emoji first, $ on
every trade message, no ids / e-mails, no jargon, prices keep their thousands separators.
Telegram (engine/tg_pretty), the bus's ntfy / app / Discord copies (engine/alert_bus), the Olympus app's own notices
(engine/push.app_payload / report_payload), the private ntfy alerts (engine/notify entry / exit / problem messages + the RFC 2047
Title) and pc_report's ntfy alert. Fakes only; never the owner's phone.

    python -X utf8 -m tests.test_msg_style
"""
from __future__ import annotations

import email.header
import json
import os
os.environ.setdefault("LE_TG_SIMPLE", "0")   # night-tgsimple: these check the w8-tgquiet Telegram path (tg_simple off); tests/test_tg_simple checks the new one
import re
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("LE_SELFTEST_CHILD", "1")

RESULTS = []
ID = "MFFUEVBLDR8812345"
MAIL = "trader.owner@example.com"
CAP = 110
JARGON = re.compile(r"\b(CISD|ATR|lobe|FVG|IFVG|BOS|MSS|OIF|displacement|swept|heartbeat|watchdog)\b|[+\-]?\d+(?:\.\d+)?R\b", re.I)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:900]}"), flush=True)


def emoji_first(s: str) -> bool:
    return bool(s) and ord(s[0]) >= 0x2000


def rules(s: str, trade: bool = False) -> list:
    """What is wrong with one message ([] = fine)."""
    bad = []
    ls = s.splitlines()
    if len(ls) != 1:
        bad.append(f"{len(ls)} lines")
    if len(s) > CAP:
        bad.append(f"{len(s)} characters")
    if "@" in s.replace(" @ ", " ") or MAIL in s:
        bad.append("an e-mail")
    m = re.search(r"(?:^|[\s@$(→])(\d{4,})(?:\.\d+)?\b", s)
    if m:
        bad.append(f"a price without its thousands separator {m.group(1)!r}")
    if not emoji_first(s):
        bad.append("no emoji first")
    if ID in s or re.search(r"\d{5,}", s.replace(",", "X")):
        bad.append("an id / long number")
    if JARGON.search(s):
        bad.append(f"jargon {JARGON.search(s).group(0)!r}")
    if trade and "$" not in s:
        bad.append("no $")
    return bad


def corpus():
    """(name, ev, title, body, trade): every kind the PC sends, in the long words its producers write."""
    long_body = (f"The bot's model took a LONG at 10:31 ET on {ID}: CISD confirmed, ATR 42, lobe at 25,600. It did not route: "
                 "NinjaTrader refused it (+1.6R expected). Check NinjaTrader is connected.")
    return [
        ("entry", {"kind": "entry", "key": "fill:1", "account": f"Zlarior 50K ({ID})", "side": "LONG", "qty": 1, "contract": "MNQ",
                   "price": 25000.0, "stop": 24900.0, "target": 25150.0, "risk": 200.0, "gain": 300.0,
                   "more": "LIT: swept London low; CISD confirmed"}, "", "", True),
        ("entry short no $", {"kind": "entry", "key": "fill:2", "account": "ATLAS 25K", "side": "SHORT", "qty": 2, "price": 25000.0,
                              "stop": 25010.0, "target": 24950.0}, "", "", True),
        ("won", {"kind": "exit", "key": "out:1", "account": "Zlarior 50K", "side": "LONG", "usd": 300.0, "R": 1.5, "reason": "target",
                 "after": "today +$300", "web": {"entry": 25000.0, "exit_px": 25150.0, "qty": 1}}, "", "", True),
        ("lost", {"kind": "exit", "key": "out:2", "account": "Zlarior 50K", "side": "LONG", "usd": -200.0, "R": -1.0, "reason": "stop",
                  "after": "today -$200", "web": {"entry": 25000.0, "exit_px": 24900.0, "qty": 1}}, "", "", True),
        ("even", {"kind": "exit", "key": "out:3", "account": "ATLAS 25K", "usd": 0.0, "reason": "breakeven"}, "", "", True),
        ("time exit", {"kind": "exit", "key": "out:4", "account": "ATLAS 25K", "usd": 42.5, "reason": "time exit"}, "", "", True),
        ("day", {"kind": "report", "key": "guard:day:2026-11-30", "notify_type": "daily_summary",
                 "card": {"rows": [{"name": "Zlarior 50K", "today": 300.0, "trades": 1}, {"name": "ATLAS 25K", "today": -200.0, "trades": 1},
                                   {"name": "BLITZ", "today": 999.0, "sim": True}]}}, "Day Mon Nov 30: +$100", "x", True),
        ("day rows", {"kind": "daily", "rows": [{"account": "Zlarior 50K", "usd": 120}, {"account": "ATLAS 25K", "usd": -26}]}, "", "", True),
        ("week", {"kind": "report", "key": "guard:week:2026-11-27", "notify_type": "weekly_report"}, "Week Nov 23-27: +$1,214",
         "Zlarior 50K: +$900 this week. ATLAS 25K: +$314 this week.", True),
        ("missed", {"kind": "problem", "key": "cond:missed:1"}, "MISSED TRADE", long_body, False),
        ("bot down", {"kind": "bot_stopped", "key": "cond:bot_down"}, "Bot stopped: Zlarior", "Press START BOT on the PC.", False),
        ("pc silent", {"kind": "pc_silent", "minutes": 25}, "", "", False),
        ("no stop", {"kind": "problem", "key": "cond:no_stop:1", "dual": True}, f"Open trade with NO stop on {ID}",
         "The 50K is LONG 2 MNQ with no stop order. Place a stop in NinjaTrader now.", False),
        ("feed stale", {"kind": "report", "key": "cond:feed_stale", "notify_type": "problems"}, "FEED STALE: bars 6 min old (heartbeat)",
         "The bot cannot see prices. Check NinjaTrader is open and connected.", False),
        ("dll", {"kind": "dll_near", "account": "ATLAS 25K", "limit": 500.0, "left": 90.0}, "", "", True),
        ("goal", {"kind": "report", "key": "guard:goal:50k:100"}, "Zlarior 50K: profit target reached ($3,000)", "Passed. Nothing to do.", True),
        ("payout", {"kind": "payout_ready", "account": "ATLAS 25K", "amount": 1000.0}, "", "", True),
        ("7 day", {"kind": "report", "key": "guard:quiet:x"}, "Zlarior 50K: no trade for 6 days",
         "No Zlarior 50K trade for 6 days (normal: 2-4 a week). MFFU can close an eval after 7 days without a trade. Place 1 MNQ by hand while every account is flat.", False),
        ("keep-alive", {"kind": "problem", "key": "ka:entry:1"}, "Keep-alive on Zlarior 50K: BUY 1 MNQ @ 21,040.00",
         "MFFU's 7-day rule: no trade for 5 days. Stop 21,030.00, target 21,050.00. The bot closes it in about 5 min: about -$2.40, at most -$23.", False),
        ("hedge", {"kind": "hedge_risk", "key": "hedge:1"}, "HEDGE BLOCKED: ATLAS close not confirmed",
         "LIT's entry at 10:31 ET was skipped: account B's opposite position was not confirmed flat.", False),
        ("brief", {"kind": "brief", "key": "guard:brief:x", "notify_type": "morning_brief"}, "ZEUS brief: Mon Nov 30",
         f"Zlarior 50K {ID} at $1,400 of $3,000. CPI at 8:30 ET. ATR 45, lobe at 25,600.", False),
        ("update", {"kind": "report", "key": "auto:update:ok"}, "Bot updated to the newest code", "Version 1f1515a running. Nothing to do.", False),
        ("self-heal", {"kind": "report", "key": "cond:selfheal"}, "Self-heal restarted the watchdog", "The heartbeat was 3 min old; fixed.", False),
        ("setup", {"kind": "setup", "key": "setup:lit:1"}, "Zlarior LONG swept London low 4/10", "Waiting for the CISD.", False),
        ("channel down", {"kind": "channel_down", "channel": "discord"}, "", "", False),
        ("odd", {"kind": "report", "key": "zzz"}, f"\U0001F525 *** weird {ID}", long_body, False),
        ("hand close", {"kind": "exit", "key": "out:9", "account": "ATLAS 25K", "side": "SHORT", "qty": 1, "usd": 180.0,
                        "reason": "closed by hand", "web": {"exit": "HAND CLOSE"}}, "", "", True),
        ("keep-alive exit", {"kind": "exit", "key": "out:8", "account": "Keep-alive on Zlarior 50K", "side": "LONG", "qty": 1, "usd": -2.4,
                             "reason": "keep-alive"}, "", "", True),
        ("dd near", {"kind": "dd_near", "account": "Zlarior 50K", "limit": 2000.0, "left": 310.0}, "", "", True),
        ("seven day", {"kind": "seven_day", "account": "ATLAS 25K", "day": 5, "deadline": "Friday"}, "", "", False),
        ("hedge not flat", {"kind": "hedge_risk", "not_flat": ["ATLAS 25K", "Zlarior 50K"]}, "", "", False),
        ("armed", {"kind": "setup", "key": "setup:lit:2"}, "Zlarior LONG armed", "", False),
        ("cancelled", {"kind": "setup", "key": "setup:lit:3"}, "Zlarior setup cancelled", "", False),
        ("bot stopped bare", {"kind": "bot_stopped", "bot": "ATLAS"}, "", "", False),
        ("armed live", {"kind": "problem", "key": "guard:arm:lit"}, "Zlarior armed for today",
         "Armed until 16:00 ET with 1 MNQ. Nothing to do.", False),
        ("disarmed", {"kind": "problem", "key": "guard:arm:off"}, "Zlarior is NOT armed at 09:25 ET",
         "The bot will not trade today. Type the live phrase on the PC to arm it.", False),
        ("error mail", {"kind": "problem", "key": "cond:login"}, f"Login failed for {MAIL}",
         f"Tradovate refused {MAIL} on {ID}. Log in again in NinjaTrader.", False),
        ("digest", {"kind": "report", "key": "digest:2026-11-29", "notify_type": "daily_summary"}, "Olympus daily digest (3)",
         "- \u2139\ufe0f Bot updated to the newest code.\n- \u26a0\ufe0f Feed stale: bars 4 min old.\n- \u23f8\ufe0f No trade today: FOMC.", False),
        ("long title", {"kind": "problem", "key": "cond:long"}, "NinjaTrader refused the order for " + "the account " * 12 + "at 25,630.25",
         "Check the connection " * 10, False),
        ("test", {"kind": "test", "key": "test:1"}, "TEST: Zlarior 50K LONG opened, 6 MNQ @ 21,555.50",
         "stop 21,574.00, risk $228. This is a test from TEST_ALERT: no trade was placed.", False),
        ("empty", {"kind": "report"}, "", "", False),
    ]


def t_lines():
    print("1. every kind: ONE line <= 110 characters, emoji first, $ on trade messages, no ids / e-mails, no jargon", flush=True)
    from engine import msg_style as M
    bad = []
    for name, ev, title, body, trade in corpus():
        s = M.text(ev, title, body)
        b = rules(s, trade)
        if b:
            bad.append((name, b, s))
    check(f"{len(corpus())} kinds through msg_style: all clean", not bad, bad)
    want = {
        "entry": "\U0001F7E2 Long 1 MNQ @ 25,000 on Zlarior 50K: +$300 if it wins, -$200 if it loses.",
        "won": "✅ Won +$300 on Zlarior 50K (Long 1 MNQ 25,000 → 25,150).",
        "lost": "\U0001F6D1 Lost -$200 on Zlarior 50K (Long 1 MNQ 25,000 → 24,900).",
        "hand close": "✋ You closed Short 1 MNQ on ATLAS 25K: about +$180.",
    }
    got = {n: M.text(ev, t, b) for n, ev, t, b, _ in corpus() if n in want}
    check("the owner's own examples, word for word (entry / won / lost / hand close)", got == want, got)
    s = M.text({"kind": "entry", "account": "ATLAS 25K", "side": "SHORT", "qty": 1, "price": 27127.0, "gain": 636.0, "risk": 80.0})
    check("entry: '🟢 Short 1 MNQ @ 27,127 on ATLAS 25K: +$636 if it wins, -$80 if it loses.'",
          s == "\U0001F7E2 Short 1 MNQ @ 27,127 on ATLAS 25K: +$636 if it wins, -$80 if it loses.", s)
    s = M.text(*[c for c in corpus() if c[0] == "entry short no $"][0][1:4])
    check("an entry without $ computes them from the prices (2 MNQ, 10 pts stop = $40, 50 pts target = $200)",
          "+$200 if it wins" in s and "-$40 if it loses" in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "even"][0][1:4])
    check("even: '⚪ Even $0 on ATLAS 25K.'", s.startswith("⚪ Even $0 on ATLAS 25K"), s)
    s = M.text(*[c for c in corpus() if c[0] == "day"][0][1:4])
    check("day: '📊 Today +$100: … (Zlarior 50K +$300, ATLAS 25K -$200).', BLITZ / Sim never in it",
          s.startswith("\U0001F4CA Today +$100") and "(Zlarior 50K +$300, ATLAS 25K -$200)" in s and "BLITZ" not in s and "999" not in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "week"][0][1:4])
    check("week: '🗓️ This week +$1,214 (Zlarior 50K +$900, ATLAS 25K +$314).'", "+$1,214 (Zlarior 50K +$900, ATLAS 25K +$314)" in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "missed"][0][1:4])
    check("a problem: its plain title + what to do, in one sentence", s == "⚠️ Missed trade: check NinjaTrader is connected.", s)
    s = M.text(*[c for c in corpus() if c[0] == "keep-alive"][0][1:4])
    check("a notice whose title has no $ gets the $ (the cap first): 'at most -$23'", "at most -$23" in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "dll"][0][1:4])
    check("room low: '⚠️ ATLAS 25K has $90 left before its daily loss limit ($500); …'",
          s.startswith("⚠️ ATLAS 25K has $90 left before its daily loss limit ($500)"), s)
    s = M.text(*[c for c in corpus() if c[0] == "error mail"][0][1:4])
    check("an e-mail address and an account id never reach the phone", MAIL not in s and "example.com" not in s and "8812345" not in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "digest"][0][1:4])
    check("the digest is one sentence too: 'ℹ️ 3 quiet notices today: …'", s.startswith("ℹ️ 3 quiet notices today:"), s)
    msgs = [M.text(ev, t, b) for _n, ev, t, b, _tr in corpus()]
    check("no message ends in 'Nothing to do.' or carries a second line", not any("\n" in m or m.endswith("Nothing to do.") for m in msgs),
          [m for m in msgs if "\n" in m or m.endswith("Nothing to do.")])
    print("   the cap: one place (msg_style.one), word boundary, never mid-number", flush=True)
    for base in ("\U0001F7E2 " + "word " * 19 + "Long 12 MNQ @ 25,630.25 risk -$1,240.50 then more words here",
                 "\U0001F7E2 " + "x" * 98 + " 25,630.25 and $12,345 tail", "⚠️ " + "a" * 140):
        for cut in range(60, 116, 3):
            o = M.one(base, cut)
            toks = set(re.findall(r"[+\-]?\$?[\d][\d,]*(?:\.\d+)?", base))
            bad = [t for t in re.findall(r"[+\-]?\$?[\d][\d,]*(?:\.\d+)?", o.rstrip("…")) if t not in toks]
            if len(o) > cut or "\n" in o or bad or (len(base) > cut and not o.endswith("…")):
                check(f"one({cut}) of a long line: <= cap, '…', whole numbers", False, (o, bad))
                break
        else:
            check(f"one() of '{base[:24]}…' at every cap 60-114: <= cap, ends '…', no number cut", True)
    o = M.one("✅ Won +$300 on Zlarior 50K (Long 1 MNQ 25,000 → 25,150) and a very long tail of words that goes on", 50)
    check("an unclosed '(' is dropped, not left hanging", "(" not in o and o.endswith("…"), o)
    check("a broken event never raises", emoji_first(M.text(None)) and emoji_first(M.text({"kind": "exit", "usd": "x"})))
    check("$2.50 stays $2.50 (cents under $100); $1,240 whole", M.usd(-2.5) == "-$2.50" and M.usd(1240.4) == "+$1,240")


def t_channels(tmp):
    print("2. every channel uses it: Telegram, the bus's ntfy / app / Discord, the app's own notices, ntfy direct, pc_report", flush=True)
    from engine import alert_bus as AB, push as P, notify as N, msg_style as M
    calls = []

    def http(method, url, body, headers, timeout):
        calls.append((url, headers or {}, body))
        if "discord" in url:
            return 200, '{"id": "77"}'
        if "telegram" in url:
            return 200, '{"ok": true, "result": {"message_id": 5}}'
        return 200, '{"id": "n1"}'
    old = AB._HTTP
    AB._HTTP = http
    try:
        cfg = {"telegram": {"token": "123456:" + "A" * 35, "chat_id": "1"}, "discord": {"webhook": "https://discord.com/api/webhooks/123456/" + "b" * 30},
               "ntfy": False, "webpush": False}
        # w8-tgquiet: a missed trade is no longer a Telegram message (telegram_kinds = entry, exit, result); "all" = the old routing,
        # so this still checks the two chat channels' wording
        AB.deliver({"kind": "report", "key": "cond:missed:9", "title": "MISSED TRADE", "body": corpus()[9][3], "report": True,
                    "only": ["telegram", "discord"], "need": 2}, cfg=cfg, path=os.path.join(tmp, "s.json"), log_path=os.path.join(tmp, "l.jsonl"),
                   s=N.merge({"telegram_kinds": ["all"]}))
        tg = [json.loads(b)["text"] for u, h, b in calls if "telegram" in u]
        dc = [json.loads(b)["content"] for u, h, b in calls if "discord" in u]
        check("Telegram and Discord carry the same ONE sentence", tg and dc and tg[0] == dc[0] and not rules(tg[0]), (tg, dc))
    finally:
        AB._HTTP = old
    ap = P.app_payload({"kind": "fill", "key": "fill:1795050000", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0,
                        "stop": 24900.0, "target": 25150.0, "t": 1795050000})
    check("the Olympus app's own entry notice: the same one sentence, as the title, no body",
          ap["title"] == "\U0001F7E2 Long 1 MNQ @ 25,000 on Zlarior 50K: +$300 if it wins, -$200 if it loses." and ap["body"] == ""
          and ap.get("tag") and ap.get("url") == "#nq", ap)
    ap = P.app_payload({"kind": "outcome", "key": "out:1795050000", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "usd": -200.0,
                        "exit": "STOP", "entry": 25000.0, "exit_px": 24900.0, "t": 1795050600})
    check("... and its result notice", ap["title"] == "\U0001F6D1 Lost -$200 on Zlarior 50K (Long 1 MNQ 25,000 → 24,900)." and ap["body"] == "", ap)
    ap = P.app_payload(P.outcome_payload("ATLAS 25K", "SHORT", "HAND CLOSE", 180.0, 1795050000, 1795050900, src="pc", qty=1))
    check("a hand close at the broker (push.outcome_payload 'HAND CLOSE'): '✋ You closed Short 1 MNQ on ATLAS 25K: about +$180.'",
          ap["title"] == "✋ You closed Short 1 MNQ on ATLAS 25K: about +$180." and ap["body"] == "", ap)
    rp = P.report_payload({"key": "cond:feed_stale", "title": "FEED STALE: bars 6 min old", "body": "Check NinjaTrader is open."})
    check("a report notice on the app: one sentence, emoji first", not rules(rp["title"]) and rp["body"] == "" and rp["tag"], rp)
    em = N.entry_message({"kind": "fill", "key": "fill:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0, "stop": 24900.0,
                          "target": 25150.0, "t": time.time()})
    xm = N.exit_message({"kind": "outcome", "key": "out:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "usd": 300.0, "exit": "TARGET",
                         "entry": 25000.0, "exit_px": 25150.0, "t": time.time()}, ctx={"day": 300.0})
    pm = N.problem_message({"key": "cond:x", "title": "NinjaTrader closed", "body": "The bot cannot trade. Open NinjaTrader on the PC."})
    check("ntfy direct (notify entry / exit / problem): the same one sentence",
          em["title"].startswith("\U0001F7E2 Long 1 MNQ @ 25,000") and xm["title"].startswith("✅ Won +$300")
          and em["body"] == xm["body"] == pm["body"] == "" and not rules(pm["title"]), (em, xm, pm))
    posted = []

    class _R:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    import urllib.request as UR
    keep_open, keep_may = UR.urlopen, None
    from engine import pc_identity as PI
    keep_may = PI.may_post
    UR.urlopen = lambda req, timeout=8: (posted.append(req), _R())[1]
    PI.may_post = lambda *a, **k: True
    try:
        N._post("https://ntfy.example", "t", em)
    finally:
        UR.urlopen, PI.may_post = keep_open, keep_may
    hd = {k.lower(): v for k, v in posted[0].header_items()} if posted else {}
    check("ntfy direct posts the sentence as the message, no Title on top (ntfy never shows 'triggered')",
          posted and posted[0].data.decode() == em["title"] and "title" not in hd, (hd, posted and posted[0].data))
    hd = M.header("\U0001F7E2 LONG 1 MNQ @ 25,000 · Zlarior 50K")
    dec = str(email.header.make_header(email.header.decode_header(hd)))
    check("ntfy's Title header: RFC 2047 UTF-8 (the emoji arrives), ASCII-safe, decodes back exactly",
          all(ord(c) < 128 for c in hd) and dec == "\U0001F7E2 LONG 1 MNQ @ 25,000 · Zlarior 50K" and M.header("Plain") == "Plain", (hd, dec))
    from tools import pc_report as R
    sent = []
    R_http = lambda m, u, b, h: (sent.append((u, h, b)) or (200, '{"id":"x"}'))
    rec = {"errors": []}
    R._alert_ntfy({"key": "guard:dll:a:1", "kind": "room_low", "title": "ATLAS 25K: daily loss limit near (82%)",
                   "body": "$90 left of $500 today. The bot sizes down; no hand trades today."}, {"ntfy": "https://ntfy.sh", "topic": "t"}, rec, 1, http=R_http)
    msg = sent[0][2].decode() if sent else ""
    check("pc_report's own ntfy alert: one sentence as the message (emoji first), no Title on top",
          sent and "Title" not in sent[0][1] and msg.startswith("⚠️ ATLAS 25K") and not rules(msg), sent[:1])


def t_switch():
    print("3. LE_TG_PRETTY=0: every channel's old words", flush=True)
    from engine import push as P, notify as N
    os.environ["LE_TG_PRETTY"] = "0"
    try:
        ap = P.app_payload({"kind": "fill", "key": "fill:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0,
                            "stop": 24900.0, "target": 25150.0, "t": 1795050000})
        em = N.entry_message({"kind": "fill", "key": "fill:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0,
                              "stop": 24900.0, "target": 25150.0})
    finally:
        os.environ.pop("LE_TG_PRETTY", None)
    check("off: the app and ntfy say it the old way", ap["title"].startswith("Zlarior 50K: LONG") and em["title"].startswith("Zlarior 50K: LONG"),
          (ap["title"], em["title"]))


def t_setup_digest(tmp):
    print("4. chatty: setup steps OFF by default (the daily digest only)", flush=True)
    from engine import notify
    s = notify.merge(json.load(open(os.path.join(ROOT, "notify_settings.json"), encoding="utf-8")))
    check("notify_settings.json + defaults: setup_progress off", s["alerts"]["setup_progress"] is False
          and notify.merge({})["alerts"]["setup_progress"] is False)
    check("one_message on by default (an entry / exit Telegram delivered is not copied to ntfy / the app)",
          notify.merge({}).get("one_message", True) is True)


def t_dups(tmp):
    print("5. one event = one message: the same problem from several watchers reaches the phone once", flush=True)
    from engine import alert_bus as AB, push as P
    sent = []
    keep = (AB.STATE_PATH, AB.LOG_PATH, AB.DIGEST_PATH, AB._HTTP)
    AB.STATE_PATH, AB.LOG_PATH, AB.DIGEST_PATH = (os.path.join(tmp, "ab.json"), os.path.join(tmp, "ab.jsonl"), os.path.join(tmp, "dg.json"))
    AB._HTTP = lambda m, u, b, h, t: (sent.append(json.loads(b)["text"]) or (200, '{"ok": true, "result": {"message_id": 3}}'))
    cfg = {"telegram": {"token": "123456:" + "A" * 35, "chat_id": "1"}, "ntfy": False, "webpush": False}
    try:
        evs = [{"kind": "problem", "key": "fast:feed_stale:1", "title": "FEED STALE", "body": "Bars 4 min old.", "report": True},
               {"kind": "report", "key": "cond:feed_stale:2", "title": "FEED STALE (still)", "body": "Bars 9 min old.", "report": True},
               {"kind": "problem", "key": "crit:feed_stale:2026-11-30", "title": "Feed stale", "body": "x", "report": True}]
        from engine import notify as _N
        keep_s = _N.settings
        _N.settings = lambda *a, **k: _N.merge({"telegram_kinds": ["all"]})    # the old routing: the topic logic itself
        try:
            rs = [AB.send(e, cfg=cfg, wait=True) for e in evs]
            dg = json.load(open(AB.DIGEST_PATH)) if os.path.exists(AB.DIGEST_PATH) else {}
            check("FEED STALE from fast_alarm, the report and alerts_plus: ONE Telegram, the others wait in the digest",
                  len(sent) == 1 and rs[1:] == ["dup", "dup"] and len(dg.get("items") or []) == 2, (rs, sent, dg))
            AB.send({"kind": "problem", "key": "back:feed_stale:3", "title": "Back to normal", "body": "Bars fresh.", "report": True}, cfg=cfg, wait=True)
            AB.send({"kind": "problem", "key": "fast:feed_stale:4", "title": "FEED STALE", "body": "Again.", "report": True}, cfg=cfg, wait=True)
            check("'Back to normal' goes, and the NEXT time it happens rings again", len(sent) == 3 and "feed stale" in sent[-1].lower(), sent)
        finally:
            _N.settings = keep_s
        # w8-tgquiet 2026-12-03 (owner: "the feed is stale. All of that I want deleted from the Telegram"): the default sends none
        sent.clear()
        st = AB._state()
        st["topics"], st["keys"] = {}, {}
        AB._save_state(st)
        rs = [AB.send(dict(e, key=e["key"] + "0"), cfg=cfg, wait=True) for e in evs]
        AB.send({"kind": "problem", "key": "back:feed_stale:30", "title": "Back to normal", "body": "Bars fresh.", "report": True}, cfg=cfg, wait=True)
        from engine import updates_feed as UF
        feed = UF.read(path=os.path.join(tmp, "updates_feed.json"))
        check("default: FEED STALE x3 + 'Back to normal': NO Telegram; the Updates spot has the problem (warn) and the all-clear (ok)",
              sent == [] and rs == ["sent", "dup", "dup"] and any(x["lvl"] == "warn" and "stale" in x["txt"].lower() for x in feed)
              and any(x["lvl"] == "ok" for x in feed), (rs, sent, feed))
        sent.clear()
        sent.clear()
        AB.send({"kind": "report", "key": "guard:dll:a:1", "title": "ATLAS 25K: daily loss limit near (80%)", "body": "$100 left.", "report": True}, cfg=cfg, wait=True)
        AB.send({"kind": "report", "key": "guard:dll:b:1", "title": "Zlarior 50K: daily loss limit near (75%)", "body": "$300 left.", "report": True}, cfg=cfg, wait=True)
        AB.send({"kind": "report", "key": "guard:risk:a:150", "title": "ATLAS 25K: $150 left (floor)", "body": "x", "report": True}, cfg=cfg, wait=True)
        check("room low is per account: ATLAS and Zlarior each get one, ATLAS's second watcher is held", len(sent) == 2
              and "ATLAS" in sent[0] and "Zlarior" in sent[1], sent)
        sent.clear()
        AB._HTTP = lambda m, u, b, h, t: (0, "offline")
        AB.send({"kind": "problem", "key": "fast:no_stop:1", "title": "TRADE HAS NO STOP", "body": "Place a stop now.", "report": True,
                 "backoff": ()}, cfg=cfg, wait=True)
        AB._HTTP = lambda m, u, b, h, t: (sent.append(json.loads(b)["text"]) or (200, '{"ok": true, "result": {"message_id": 4}}'))
        AB.send({"kind": "problem", "key": "crit:unprotected:1", "title": "Unprotected position", "body": "Place a stop now.", "report": True},
                cfg=cfg, wait=True)
        check("nothing reached the phone the first time -> the next watcher's copy still goes", len(sent) == 1 and "stop" in sent[0].lower(), sent)
        sent.clear()
        AB.send({"kind": "entry", "key": "fill:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "price": 25000.0}, cfg=cfg, wait=True)
        AB.send({"kind": "entry", "key": "fill:2", "account": "ATLAS 25K", "side": "LONG", "qty": 1, "price": 25000.0}, cfg=cfg, wait=True)
        check("trades never fold together (each entry is its own message)", len(sent) == 2, sent)
    finally:
        AB.STATE_PATH, AB.LOG_PATH, AB.DIGEST_PATH, AB._HTTP = keep
    app, asked = [], []
    keep2 = (P.app_send, P._crit_ntfy, P._bus_one, P.pc_app_ok)
    P.app_send = lambda payload, **k: (app.append(payload), {"sent": 1})[1]
    P._crit_ntfy = lambda p: asked.append(p.get("key")) or "sent"
    P.pc_app_ok = lambda p: True
    try:
        P._bus_one = lambda: True
        u = int(time.time() * 1000)
        P._pc_send(P.text_payload("PC", "kill", "KILL SWITCH fired", "b", key=f"crit:kill:{u}"))
        a1 = (len(app), list(asked))
        P._bus_one = lambda: False
        P._pc_send(P.text_payload("PC", "kill", "KILL SWITCH fired", "b", key=f"crit:kill:{u + 1}"))
    finally:
        P.app_send, P._crit_ntfy, P._bus_one, P.pc_app_ok = keep2
    check("a critical with Telegram set up: ONE copy (Telegram via its crit: alarm), no app copy / repeats; without Telegram: app + ntfy as before",
          a1 == (0, [f"crit:kill:{u}"]) and len(app) == 1 and asked == [f"crit:kill:{u}", f"crit:kill:{u + 1}"], (a1, len(app), asked))


def main():
    tmp = tempfile.mkdtemp(prefix="msgstyle_")
    t_lines()
    t_channels(tmp)
    t_switch()
    t_setup_digest(tmp)
    t_dups(tmp)
    n = sum(ok for _, ok in RESULTS)
    print(f"\nmsg style: {n}/{len(RESULTS)} " + ("ALL PASS" if n == len(RESULTS) else "FAILED"))
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
