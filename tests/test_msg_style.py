"""ONE message style on every channel (day-notify2 2026-11-30): <= 2 lines, emoji first, $ on every trade message, no ids, no jargon.
Telegram (engine/tg_pretty), the bus's ntfy / app / Discord copies (engine/alert_bus), the Olympus app's own notices
(engine/push.app_payload / report_payload), the private ntfy alerts (engine/notify entry / exit / problem messages + the RFC 2047
Title) and pc_report's ntfy alert. Fakes only; never the owner's phone.

    python -X utf8 -m tests.test_msg_style
"""
from __future__ import annotations

import email.header
import json
import os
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
    if not 1 <= len(ls) <= 2:
        bad.append(f"{len(ls)} lines")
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
        ("empty", {"kind": "report"}, "", "", False),
    ]


def t_lines():
    print("1. every kind: <= 2 lines, emoji first, $ on trade messages, no ids, no jargon", flush=True)
    from engine import msg_style as M
    bad = []
    for name, ev, title, body, trade in corpus():
        s = M.text(ev, title, body)
        b = rules(s, trade)
        if b:
            bad.append((name, b, s))
    check(f"{len(corpus())} kinds through msg_style: all clean", not bad, bad)
    want = {
        "entry": "\U0001F7E2 LONG 1 MNQ @ 25,000 · Zlarior 50K\n✅ +$300 if it wins · \U0001F6D1 -$200 if it loses",
        "won": "✅ WON +$300 · Zlarior 50K\nLONG 1 MNQ 25,000 → 25,150 · today +$300",
        "lost": "\U0001F6D1 LOST -$200 · Zlarior 50K\nLONG 1 MNQ 25,000 → 24,900 · today -$200",
    }
    got = {n: M.text(ev, t, b) for n, ev, t, b, _ in corpus() if n in want}
    check("the owner's own examples, word for word (entry / won / lost)", got == want, got)
    s = M.text(*[c for c in corpus() if c[0] == "entry short no $"][0][1:4])
    check("an entry without $ computes them from the prices (2 MNQ, 10 pts stop = $40, 50 pts target = $200)",
          "+$200 if it wins" in s and "-$40 if it loses" in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "even"][0][1:4])
    check("even: '⚪ EVEN $0 · ATLAS 25K'", s.startswith("⚪ EVEN $0 · ATLAS 25K"), s)
    s = M.text(*[c for c in corpus() if c[0] == "day"][0][1:4])
    check("day: '📊 Today +$100 · …' + one line per account, BLITZ / Sim never in it",
          s.startswith("\U0001F4CA Today +$100") and "Zlarior 50K +$300 · ATLAS 25K -$200" in s and "BLITZ" not in s and "999" not in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "missed"][0][1:4])
    check("a problem: one plain sentence + what to do", "Check NinjaTrader is connected." in s and "did not route" in s, s)
    s = M.text(*[c for c in corpus() if c[0] == "update"][0][1:4])
    check("nothing to do -> says so", s.endswith("Nothing to do."), s)
    s = M.text(*[c for c in corpus() if c[0] == "keep-alive"][0][1:4])
    check("a notice whose title has no $ gets the $ line (the cap first): 'at most -$23'", "at most -$23" in s, s)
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
        AB.deliver({"kind": "report", "key": "cond:missed:9", "title": "MISSED TRADE", "body": corpus()[9][3], "report": True,
                    "only": ["telegram", "discord"], "need": 2}, cfg=cfg, path=os.path.join(tmp, "s.json"), log_path=os.path.join(tmp, "l.jsonl"))
        tg = [json.loads(b)["text"] for u, h, b in calls if "telegram" in u]
        dc = [json.loads(b)["content"] for u, h, b in calls if "discord" in u]
        check("Telegram and Discord carry the same 2 lines", tg and dc and tg[0].splitlines() == dc[0].replace("**", "").splitlines()
              and not rules(tg[0]), (tg, dc))
    finally:
        AB._HTTP = old
    ap = P.app_payload({"kind": "fill", "key": "fill:1795050000", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0,
                        "stop": 24900.0, "target": 25150.0, "t": 1795050000})
    check("the Olympus app's own entry notice: the same 2 lines", ap["title"] == "\U0001F7E2 LONG 1 MNQ @ 25,000 · Zlarior 50K"
          and ap["body"] == "✅ +$300 if it wins · \U0001F6D1 -$200 if it loses" and ap.get("tag") and ap.get("url") == "#nq", ap)
    ap = P.app_payload({"kind": "outcome", "key": "out:1795050000", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "usd": -200.0,
                        "exit": "STOP", "entry": 25000.0, "exit_px": 24900.0, "t": 1795050600})
    check("... and its result notice", ap["title"].startswith("\U0001F6D1 LOST -$200 · Zlarior 50K") and "25,000 → 24,900" in ap["body"], ap)
    rp = P.report_payload({"key": "cond:feed_stale", "title": "FEED STALE: bars 6 min old", "body": "Check NinjaTrader is open."})
    check("a report notice on the app: styled, emoji first", not rules(f"{rp['title']}\n{rp['body']}") and rp["tag"], rp)
    em = N.entry_message({"kind": "fill", "key": "fill:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "entry": 25000.0, "stop": 24900.0,
                          "target": 25150.0, "t": time.time()})
    xm = N.exit_message({"kind": "outcome", "key": "out:1", "account": "Zlarior 50K", "side": "LONG", "qty": 1, "usd": 300.0, "exit": "TARGET",
                         "entry": 25000.0, "exit_px": 25150.0, "t": time.time()}, ctx={"day": 300.0})
    pm = N.problem_message({"key": "cond:x", "title": "NinjaTrader closed", "body": "The bot cannot trade. Open NinjaTrader on the PC."})
    check("ntfy direct (notify entry / exit / problem): the same style",
          em["title"].startswith("\U0001F7E2 LONG 1 MNQ @ 25,000") and xm["title"].startswith("✅ WON +$300") and "today +$300" in xm["body"]
          and not rules(f"{pm['title']}\n{pm['body']}"), (em, xm, pm))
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
    t = str(email.header.make_header(email.header.decode_header(sent[0][1].get("Title", "")))) if sent else ""
    check("pc_report's own ntfy alert: styled, the emoji in the Title", t.startswith("⚠️") and not rules(f"{t}\n{sent[0][2].decode()}"),
          (t, sent[:1]))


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


def main():
    tmp = tempfile.mkdtemp(prefix="msgstyle_")
    t_lines()
    t_channels(tmp)
    t_switch()
    t_setup_digest(tmp)
    n = sum(ok for _, ok in RESULTS)
    print(f"\nmsg style: {n}/{len(RESULTS)} " + ("ALL PASS" if n == len(RESULTS) else "FAILED"))
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
