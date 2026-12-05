"""Phone-message AUDIT (day-notify-fix 2026-12-01, owner: "I want notifications fixed"; his rules: every alert ONE sentence, emoji
first, $ for money, no jargon, a message the moment he closes a trade, no spam, no duplicates).

1. Every push kind, built by its REAL producer (engine/push payloads, engine/notify.problem_message, the 15-minute report's
   alert_bus.from_report, the bus's own kinds, self-heal / hang guard / remote / payout / guard / brief / digest words), delivered
   through the REAL bus (alert_bus.deliver) on ALL FOUR channels at once (Telegram, Discord, ntfy, the Olympus app; http stubbed):
   every channel shows the SAME sentence, <= 110 characters, one line, emoji first, no ids / internal codes / file names / python
   or git commands / jargon (CISD, ATR, feed_stale, routed, LE_BarFeed, CLOSEPOSITION, ZEUS, LIT ...), a trade carries $.
   Includes the 2026-11-30 day: 3 hand closes, ATLAS's model stop after a hand close, the Rapid stop, a Flatten, self-heal disk,
   bot stopped / restarted / started, payout ready, the day summary, the 7-day clock, data stale.
2. The same paths outside the bus: tools/pc_report's own ntfy alert (_alert_ntfy), self-heal's ntfy fallback, and pc_report.ntfy_post
   with style= (zeus_learn, learn_loop, weekly_money_report, second_backup, the ntfy test): one sentence, no Title header.
3. Duplicates: one trade close = one message (the model's later stop after a hand close, the report's copy); the burst after a
   restart (fast alarm + 15-minute report + hang guard + back to normal): one message per problem (alert_bus.topic_gate).
Prints one rendered example per kind.
    python -X utf8 -m tests.test_notify_audit          (~3 s, no network)
"""
from __future__ import annotations

import json
import os
os.environ.setdefault("LE_TG_SIMPLE", "0")   # night-tgsimple: these check the w8-tgquiet Telegram path (tg_simple off); tests/test_tg_simple checks the new one
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("LE_TG_PRETTY", None)

RES: list = []
T0 = 1796054400            # 2026-12-01 05:00 ET
CAP = 110
BAN = re.compile(r"feed_stale|bot_down|no_stop|\bCISD\b|\bATR\b|\bFVG\b|\blobe\b|\brout(?:e|ed|es|ing)\b|\.bat\b|\.py\b|\.json\b|\.txt\b|"
                 r"\bpython\b|\bgit\b|\bguards?:|\bLIT\b|\bLE_\w+|\bZEUS\b|\b\d+(?:\.\d)?R\b|\||\s·\s|\(\s*\)|\.\)|\bmicros\b|"
                 r"CLOSEPOSITION|STARTUP DISARMED|\bheartbeat\b|\bwatchdog\b|\b(?:cond|guard|fill|out|crit|ka|setup|fast|hang|heal):\w|"
                 r"\b\d{7,}\b|@\w+\.\w|\bTraceback\b|\w+Error\b|\s\s")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("  [PASS] " if ok else "  [FAIL] ") + name + ("" if ok else f"  -> {info!r}"), flush=True)


def problems(s: str, money: bool = False) -> list:
    from engine import msg_style as M
    out = []
    if len(s) > CAP:
        out.append(f"{len(s)} chars")
    if "\n" in s:
        out.append("more than one line")
    if not s.startswith(M.EMOJIS):
        out.append("no emoji first")
    m = BAN.search(s)
    if m:
        out.append(f"jargon/code {m.group(0)!r}")
    if re.search(r"[.!?]\s+[A-Z]", s.rstrip("…")):
        out.append("two sentences")
    if s.count(": ") > 1:
        out.append("two colons")
    if money and not re.search(r"\$\d", s):
        out.append("no $")
    return out


# ------------------------------------------------------------------------------------------------ the kinds (real producers)
def kinds() -> list:
    """[(name, event for the bus, money?)]: each built the way its producer builds it."""
    from engine import alert_bus as A, notify as N, push as P

    def trade(p, what):
        return A.from_trade(p, what)

    def prob(p):
        return A.from_problem(p, N.problem_message(p))

    def rep(m):
        return A.from_report(m)

    K = []
    add = lambda name, ev, money=False: K.append((name, ev, money))  # noqa: E731
    # trades (engine/live, account_b, ninjatrader, multi_account -> push.pc_notify -> the bus)
    add("entry", trade(P.entry_payload("ATLAS 25K", "SHORT", 1, T0, src="pc", entry=27127, stop=27167, target=26809), "entry"), True)
    add("entry 6 MNQ", trade(P.entry_payload("Zlarior 50K", "LONG", 6, T0, src="pc", entry=21555.5, stop=21537, target=21640), "entry"), True)
    add("win (target)", trade(P.outcome_payload("Zlarior 50K", "LONG", "TARGET", 300, T0, T0 + 900, src="pc", qty=1, exit_px=25150), "exit"), True)
    add("loss: Rapid stop", trade(P.outcome_payload("Rapid EOD 25K", "LONG", "STOP", -88, T0, T0 + 900, src="pc", qty=2, exit_px=25010), "exit"), True)
    add("even (breakeven)", trade(P.outcome_payload("ATLAS 25K", "SHORT", "BE", 0, T0, T0 + 900, src="pc", qty=1), "exit"), True)
    add("hand close 50K", trade(P.outcome_payload("Zlarior 50K", "SHORT", "HAND CLOSE", 900, T0, T0 + 900, src="pc", qty=3), "exit"), True)
    add("hand close ATLAS", trade(P.outcome_payload("ATLAS 25K funded", "SHORT", "HAND CLOSE", 180, T0 + 1, T0 + 900, src="pc", qty=1), "exit"), True)
    add("hand close 25K #2", trade(P.outcome_payload("Zlarior 25K #2", "SHORT", "HAND CLOSE", 180, T0 + 2, T0 + 900, src="pc", qty=1), "exit"), True)
    add("Flatten exit", trade(P.outcome_payload("Zlarior 50K", "LONG", "FLATTENED", -40, T0 + 3, T0 + 900, src="pc", qty=1), "exit"), True)
    add("time-limit exit", trade(P.outcome_payload("ATLAS 25K", "LONG", "TIME", 40, T0 + 4, T0 + 900, src="pc", qty=2), "exit"), True)
    add("keep-alive close", trade(dict(P.outcome_payload("Zlarior 50K", "LONG", "TIME", -2.4, T0 + 5, T0 + 60, src="pc", qty=1),
                                       title="Keep-alive LONG · Zlarior 50K"), "exit"), True)
    # the 15-minute report's trade copies (sent only when the instant alert did not get through): the same words
    add("report entry copy", rep({"key": f"open:lit:{T0}", "title": "Zlarior 50K SHORT opened | risk $84 | target +$396",
                                  "body": "SHORT 2 micros at 25,127.00, stop 25,148.00 (21.00 pts), target 25,028.00 (99.00 pts). Mon 10:05 ET."}), True)
    add("report close copy", rep({"key": f"close:lit:{T0}", "title": "Zlarior 50K closed +$514 | day +$514 | room $2,000",
                                  "body": "SHORT 2 micros: TARGET at 25,000.00, +$514 (+3.4R), Mon 10:20 ET. Room left $2,000 of $2,000."}), True)
    add("report hand-close copy", rep({"key": f"close:atlas:{T0}", "title": "ATLAS 25K closed +$180 | day +$180",
                                       "body": "SHORT 1 micros: HAND CLOSE, +$180, Mon 10:05 ET."}), True)
    # problems (engine/fast_alarm, fill_audit -> notify.instant_problem -> the bus)
    add("feed stale (fast alarm)", prob({"key": "fast:feed_stale:1796054000", "code": "feed_stale", "title": "FEED STALE",
                                         "body": "FEED STALE: the newest NinjaTrader 1-minute bar is 6 min old: the bot cannot take a new entry. "
                                                 "Check NinjaTrader is connected; re-add LE_BarFeed on the MNQ 5-minute chart if it stays."}))
    add("bot not polling (fast alarm)", prob({"key": "fast:bot_down:1796054000", "code": "bot_down", "title": "ZEUS not polling",
                                              "body": "No good poll for 4 min while it is on in the entry hours: it cannot take a trade. Last error: "
                                                      "ConnectionResetError. Open the PC: if it stays, STOP BOT, then tools/bat/GO_LIVE_EVAL.bat (you type the phrase)."}))
    add("no stop", prob({"key": "fast:no_stop:1796054000", "code": "no_stop", "title": "TRADE HAS NO STOP",
                         "body": "MNQ 12-26 SHORT 1 on ATLAS 25K: NinjaTrader shows no stop order for it. Place a stop now in NinjaTrader or close the trade."}))
    add("open at the halt", prob({"key": "fast:halt_open:1796054000", "code": "halt_open", "title": "CLOSE THE TRADE NOW",
                                  "body": "The CME halts at 13:15 ET; MNQ 12-26 LONG 1 is still open and the bot is stopped. Close it by hand now."}))
    add("missed trade", prob({"key": f"exec:miss:{T0}", "code": "missed", "title": "MISSED TRADE · Zlarior · LONG 10:32 ET",
                              "body": "The backtest took it, the PC bot did not: guards: clock drift 8.4 s (+$420 in the backtest)"}))
    add("held back by a rule", prob({"key": f"exec:miss:{T0 + 1}", "code": "missed", "soft": True, "title": "Held back by a rule · Zlarior · SHORT 11:05 ET",
                                     "body": "The backtest took it, the PC bot did not: news ban 14:00 ET (-$80 in the backtest)"}))
    add("back to normal (fast)", prob({"key": "fast:feed_stale:1796054000:back", "code": "feed_stale", "back": True, "title": "Back to normal",
                                       "body": "NinjaTrader bars are fresh again."}))
    # the 15-minute report (tools/pc_report events + tools/pc_guard)
    add("bot down (report)", rep({"key": "cond:bot_down:1796054400", "title": "Bot down", "body": "The bot has not reported for 12 min in trading "
                                  "hours. Double-click tools/bat/GO_LIVE_EVAL.bat on the PC (it brings the bot back; you type the phrase)."}))
    add("data stale (report)", rep({"key": "cond:feed_stale:1796054400", "title": "FEED STALE", "body": "feed_stale: bars 7 min old (LE_BarFeed). Check NinjaTrader is connected."}))
    add("NinjaTrader closed", rep({"key": "cond:nt_down:1796054400", "title": "NinjaTrader closed", "body": "NinjaTrader is not running: the bot cannot trade. Open NinjaTrader and Connect."}))
    add("back to normal (report)", rep({"key": "back:bot_down:1796055300", "title": "Back to normal", "body": "The bot reports again."}))
    add("day summary", rep({"key": "guard:day:2026-11-30", "title": "Day Mon Nov 30: +$1,172",
                            "body": "Zlarior 50K: +$900 today, +$900 week. ATLAS 25K funded: +$180 today. Zlarior 25K #2: +$180 today. Rapid EOD 25K: -$88 today.",
                            "card": {"type": "day", "rows": [{"name": "Zlarior 50K", "today": 900, "trades": 1}, {"name": "ATLAS 25K funded", "today": 180, "trades": 1},
                                                             {"name": "Zlarior 25K #2", "today": 180, "trades": 1}, {"name": "Rapid EOD 25K", "today": -88, "trades": 1},
                                                             {"name": "BLITZ 25K", "today": 40, "sim": True}]}}), True)
    add("day summary (no card)", rep({"key": "guard:day:2026-11-29", "title": "Day Fri Nov 27: +$310", "body": "Zlarior 50K: +$310 today, +$900 week."}), True)
    add("week report", rep({"key": "guard:week:2026-11-27", "title": "Week +$1,214", "body": "Zlarior 50K: +$900. ATLAS 25K: +$314."}), True)
    add("7-day clock", rep({"key": "guard:quiet:lit:6", "title": "Zlarior 50K: no trade for 6 days",
                            "body": "No Zlarior 50K trade for 6 days (normal: 2-4 a week). MFFU can close an eval after 7 days without a trade. Check in the MFFU "
                                    "dashboard that the account is still active, then place 1 MNQ by hand today (in and out) while EVERY account is flat."}))
    add("room low", rep({"key": "guard:dll:atlas:1", "title": "ATLAS 25K: daily loss limit near (82%)",
                         "body": "Down $410 today of the $500 daily loss limit (82%). The bot sizes down by itself; this alert changes nothing."}), True)
    add("goal progress", rep({"key": "guard:goal:lit:25", "title": "Zlarior 50K: 25% of the target made ($750 of $3,000)",
                              "body": "$2,250 to pass. Room left $2,000 of $2,000. (real account)"}), True)
    add("not ready", rep({"key": "guard:notready:lit", "title": "Zlarior 50K: NOT READY at 09:00", "body": "not armed (STARTUP DISARMED). Press START BOT and type the phrase."}))
    add("clock drift", rep({"key": "guard:clock:1", "title": "PC clock drift 8.4 s", "body": "The PC clock is 8.4 s behind: double-click FIX_CLOCK.bat (one Windows Yes)."}))
    add("morning brief", rep({"key": "guard:brief:2026-12-01", "kind": "morning_brief", "title": "ZEUS - Tue Dec 1 - PC ok - +$1,172 yesterday",
                              "body": "Yesterday: Zlarior 50K +$900 · ATLAS 25K +$180\nNews: none"}), True)
    add("account failed", rep({"key": "life:atlas:failed", "title": "ATLAS 25K failed", "body": "MFFU closed the account: the max loss limit was hit. The bot stood it down."}))
    add("eval passed", rep({"key": "life:lit:passed", "title": "Zlarior 50K PASSED", "body": "Profit target reached: $3,000. MFFU moves it to funded."}), True)
    add("safety brake", rep({"key": "risk:breaker:lit", "title": "ZEUS breaker: Zlarior paused",
                             "body": "Zlarior live is 3.1 R below its backtest twin over 10 trades: new entries paused until you press RESUME on the NQ page."}))
    add("fill check", rep({"key": f"fill:lit:{T0}:slip", "title": "Zlarior 50K fill check: slipped 3 ticks",
                           "body": "LONG 4 at 10:05 ET (real account): entry filled 3 ticks worse than the plan. Plan: entry 25,000.00, stop 24,980.00. Do: nothing."}))
    # the bus's own kinds
    add("bot stopped", {"kind": "bot_stopped", "bot": "Zlarior", "key": "bs:1"})
    add("PC silent (cloud)", {"kind": "pc_silent", "minutes": 25, "since": T0, "key": "pcs:1"})
    add("payout ready", {"kind": "payout_ready", "account": "ATLAS 25K", "amount": 1000, "balance": 27150, "key": "payout:1"}, True)
    add("payout autopilot", {"kind": "report", "key": "payout:atlas:1", "title": "ATLAS 25K PAYOUT READY: up to $1,000",
                             "body": "$800 to you (80%). Rules: . Request it in the MFFU dashboard; the bot never requests it.", "report": True}, True)
    add("room low (bus)", {"kind": "dll_near", "account": "ATLAS 25K", "limit": 500, "left": 90, "key": "dll:1"}, True)
    add("7-day (bus)", {"kind": "seven_day", "account": "ATLAS 25K", "day": 6, "deadline": "Tue", "key": "7d:1"})
    add("hand trade wait", {"kind": "hedge_risk", "not_flat": ["ATLAS 25K"], "key": "hedge:1"})
    add("hedge blocked", {"kind": "problem", "key": "hedge_blocked:1", "title": "Hedge blocked",
                          "body": "ATLAS close not confirmed; LIT's entry at 10:31 ET was skipped.", "report": True})
    add("channel down", {"kind": "channel_down", "channel": "telegram", "why": "Telegram answered 502", "key": ""})
    add("digest", {"kind": "report", "key": "digest:2026-11-29", "title": "Olympus daily digest (3)", "report": True, "silent": True,
                   "body": "- Bot updated to the newest code: f7321db\n- FEED STALE: bars 6 min old\n- No trade today: FOMC"})
    add("setup forming", {"kind": "setup", "key": "setup:lit:1", "title": "LIT setup LONG 4/10"})
    # self-heal, hang guard, remote control, update
    add("self-heal disk", {"kind": "report", "key": "heal:disk", "notify_type": "pc_health", "report": True, "title": "PC self-heal: needs you",
                           "body": "Self-heal could not fix: only 1.4 GB free on the bot's drive after the clean. Next: double-click "
                                   "tools/bat/CLEAN_STORAGE.bat (dry run first; it also clears Windows' own junk)"})
    add("bot froze, restarted", {"kind": "report", "key": "hang:restart:1796054000", "report": True, "title": "PC server hung: restarted",
                                 "body": "The bot server did not answer for 6 min (since 11:42 ET). It was flat, so it was restarted; your eval comes "
                                         "back armed by itself (auto-resume). Stuck at engine/live.py:1532."})
    add("bot froze, trade open", {"kind": "bot_stopped", "key": "hang:open:1796054000", "title": "PC server hung: NOT restarted",
                                  "body": "The bot server has not answered since 11:42 ET. ATLAS 25K not flat: it is not restarted while a trade may be open."})
    add("bot started (remote)", {"kind": "remote", "key": "remote:c1:done", "need": 9, "report": True, "title": "Remote start: done",
                                 "body": "Zlarior started on the PC at 09:12 ET: armed, waiting for a setup."})
    add("Flatten (remote)", {"kind": "remote", "key": "remote:c2:done", "need": 9, "report": True, "title": "Remote flatten: done",
                             "body": "Flatten sent to every account (CLOSEPOSITION): Zlarior 50K flat, ATLAS 25K flat, Rapid EOD 25K flat."})
    add("update failed", {"kind": "problem", "key": "auto:update:failed:2026-12-01:ab", "notify_type": "problems", "title": "Bot update failed",
                          "body": "git pull refused: research/orderflow/results.json has local changes. Run: git stash push -- research/orderflow/results.json && UPDATE.bat"})
    add("keep-alive placed", {"kind": "problem", "key": "ka:entry:1", "soft": True, "report": True, "title": "Keep-alive on Zlarior 50K: BUY 1 MNQ @ 21,040.00",
                              "body": "The 7-day rule: one micro in and out (about -$2.40, at most -$23)."}, True)
    add("test alert", {"kind": "test", "key": "", "title": A.TEST_TITLE, "body": A.TEST_BODY}, True)
    return K


# ------------------------------------------------------------------------------------------------ 1. every channel, the real bus
def all_channels():
    from engine import alert_bus as A, notify as N, push as P, tg_pretty
    got = {}
    old = (A._HTTP, N.alert_cfg, P.app_send, A.one_message, A.log_fail)

    def http(method, url, body, headers, timeout):
        b = body.decode("utf-8") if isinstance(body, bytes) else str(body or "")
        if "api.telegram.org" in url:
            got.setdefault("telegram", []).append(json.loads(b)["text"])
            return 200, json.dumps({"ok": True, "result": {"message_id": 7}})
        if "discord" in url:
            got.setdefault("discord", []).append(json.loads(b)["content"])
            return 200, json.dumps({"id": "9"})
        got.setdefault("ntfy", []).append(b + ("" if not headers.get("Title") else " [TITLE " + headers["Title"] + "]"))
        return 200, json.dumps({"id": "n1"})

    def app_send(p, *a, **k):
        got.setdefault("webpush", []).append(str(p.get("title") or "") + (("\n" + p["body"]) if p.get("body") else ""))
        return {"sent": 1}

    cfg = {"telegram": {"token": "123456:" + "A" * 35, "chat_id": 1}, "discord": {"webhook": "https://discord.com/api/webhooks/1/x"},
           "ntfy": True, "webpush": True}
    A._HTTP, N.alert_cfg, P.app_send, A.one_message = http, (lambda *a, **k: {"topic": "t-test", "ntfy": "https://ntfy.example"}), app_send, (lambda *a, **k: False)
    A.log_fail = lambda *a, **k: None
    out = []
    try:
        with tempfile.TemporaryDirectory() as td:
            for name, ev, money in kinds():
                got.clear()
                tg_pretty._reset_rate()
                ev = dict(ev, only=["telegram", "discord", "ntfy", "webpush"], need=4, backoff=())
                ev.pop("photo", None)
                ev.pop("more_photos", None)
                # w8-tgquiet 2026-12-03: Telegram carries entries / exits / results only (tests.test_alert_bus part o proves the routing);
                # this audit checks the WORDING every channel would show, so it delivers with the old routing (telegram_kinds "all")
                A.deliver(ev, cfg=cfg, path=os.path.join(td, "s.json"), log_path=os.path.join(td, "l.jsonl"), now=T0,
                          s=N.merge({"telegram_kinds": ["all"]}))
                texts = {ch: v[-1] for ch, v in got.items()}
                out.append((name, texts, money))
    finally:
        A._HTTP, N.alert_cfg, P.app_send, A.one_message, A.log_fail = old
    return out


# ------------------------------------------------------------------------------------------------ 2. the paths outside the bus
def outside_paths():
    from tools import pc_report as PR
    calls = []

    def http(method, url, body, headers, timeout=10):
        calls.append({"url": url, "body": body.decode("utf-8") if isinstance(body, bytes) else str(body), "h": dict(headers)})
        return 200, "{}"

    cfg = {"ntfy": "https://ntfy.example", "topic": "t-test"}
    rows = []
    # tools/pc_report's own private-topic alert (no bus): a trade copy, a condition, the day summary
    for m in ({"key": f"close:lit:{T0}", "kind": "trade_closed", "title": "Zlarior 50K closed -$88 | day -$88",
               "body": "LONG 2 micros: STOP at 25,010.00, -$88 (-1.0R), Mon 11:05 ET."},
              {"key": "cond:feed_stale:1796054400", "title": "FEED STALE", "body": "feed_stale: bars 7 min old (LE_BarFeed). Check NinjaTrader is connected."},
              {"key": "guard:day:2026-11-30", "kind": "daily_summary", "title": "Day Mon Nov 30: +$1,172", "body": "",
               "card": {"type": "day", "rows": [{"name": "Zlarior 50K", "today": 900}, {"name": "ATLAS 25K funded", "today": 180},
                                                {"name": "Zlarior 25K #2", "today": 180}, {"name": "Rapid EOD 25K", "today": -88}]}}):
        calls.clear()
        PR._alert_ntfy(m, cfg, {"errors": []}, T0, http=http)
        rows.append((f"pc_report ntfy: {m['key'].split(':')[0]}", calls[-1] if calls else {}))
    # pc_report.ntfy_post style= (the producers converted today)
    for name, title, body, style in (
            ("zeus_learn", "ZEUS learned", "Yesterday Zlarior 1 trade +$300 (backtest +$310, same); ATLAS 0 trades. 2 proposals waiting.",
             {"key": "learn:zeus", "notify_type": "daily_summary"}),
            ("learn_loop", "OLYMPUS learn", "Candidate: VWAP fade filter, +$210/month in both halves - review", {"key": "learn:loop"}),
            ("weekly_money_report", "Money week to 2026-11-27: net +$1,214", "Week: in $1,400, out $186, net +$1,214\nMonth: net +$2,100", {"key": "money:week"}),
            ("second_backup fix", "Weekly backup: something to fix", "OneDrive folder not found. Double-click tools/bat/BACKUP_SETUP.bat on the PC.", {"key": "backup:week"}),
            ("ntfy test", "Bots back: test", "Reporting is back: this phone gets the bots' alerts from the PC (trade opened / closed, FEED STALE, bot down).",
             {"key": "test:ntfy", "kind": "test"})):
        calls.clear()
        PR.ntfy_post(cfg["ntfy"], cfg["topic"], body, title=title, priority="default", http=http, style=style)
        rows.append((name, calls[-1] if calls else {}))
    calls.clear()
    PR.ntfy_post(cfg["ntfy"], "status-topic", '{"v": 1, "core": true}', priority="min", http=http)
    status = calls[-1] if calls else {}
    return rows, status


# ------------------------------------------------------------------------------------------------ 3. duplicates
def duplicates():
    from engine import alert_bus as A, notify as N, push as P
    with tempfile.TemporaryDirectory() as td:
        st = os.path.join(td, "s.json")
        old = (A.one_message, A.STATE_PATH, A.config, A.active, A.DIGEST_PATH, N.on)
        A.one_message, A.STATE_PATH, A.DIGEST_PATH = (lambda *a, **k: True), st, os.path.join(td, "d.json")
        A.active, N.on = (lambda *a, **k: True), (lambda *a, **k: True)
        sent = []
        A.deliver_real = A.deliver

        def fake_deliver(ev, cfg=None, path=None, **k):
            sent.append(ev)
            with A._LOCK:
                s = A._state(st)
                if ev.get("key"):
                    s.setdefault("keys", {})[ev["key"]] = T0
                A._save_state(s, st, T0)
            return {"ok": True, "receipts": {"telegram": "telegram:1"}}

        A.deliver = fake_deliver
        try:
            cfg = {"telegram": {"token": "x", "chat_id": 1}}
            # (a) the owner's hand close, then ATLAS's model stop for the SAME trade (same out: key): one message
            hand = A.from_trade(dict(P.outcome_payload("ATLAS 25K funded", "SHORT", "HAND CLOSE", 180, T0, T0 + 900, src="pc", qty=1),
                                     key=f"out:{T0}:b"), "exit")
            model = A.from_trade(dict(P.outcome_payload("ATLAS 25K funded", "SHORT", "STOP", -80, T0, T0 + 1800, src="pc", qty=1),
                                      key=f"out:{T0}:b"), "exit")
            r1, r2 = A.send(hand, cfg=cfg, wait=True), A.send(model, cfg=cfg, wait=True)
            check("a hand close, then the model's later stop for the same trade: ONE message (the second is a duplicate)",
                  (r1, r2) == ("sent", "dup") and len(sent) == 1, (r1, r2, len(sent)))
            # (b) three hand closes on three accounts (2026-11-30): three messages (never folded / swallowed)
            n0 = len(sent)
            for i, nm in enumerate(("Zlarior 50K", "ATLAS 25K funded", "Zlarior 25K #2")):
                A.send(A.from_trade(dict(P.outcome_payload(nm, "SHORT", "HAND CLOSE", 180, T0 + 10 + i, T0 + 900, src="pc", qty=1),
                                         key=f"out:{T0 + 10 + i}:{i}"), "exit"), cfg=cfg, wait=True)
            check("3 hand closes on 3 accounts: 3 messages", len(sent) - n0 == 3, len(sent) - n0)
            # (c) the burst after a restart: fast alarm + 15-minute report + hang guard + back to normal + the same feed problem twice
            sent.clear()
            burst = []
            burst.append(A.from_problem({"key": "fast:bot_down:1796054000", "code": "bot_down"},
                                        N.problem_message({"key": "fast:bot_down:1796054000", "code": "bot_down", "title": "ZEUS not polling",
                                                           "body": "No good poll for 4 min. Open the PC."})))
            burst.append(A.from_report({"key": "cond:bot_down:1796054100", "title": "Bot down", "body": "The bot has not reported for 12 min."}))
            burst.append({"kind": "report", "report": True, "key": "hang:restart:1796054000", "title": "PC server hung: restarted",
                          "body": "The bot server did not answer for 6 min (since 11:42 ET). It was flat, so it was restarted."})
            burst.append(A.from_report({"key": "back:bot_down:1796054400", "title": "Back to normal", "body": "The bot reports again."}))
            fs = {"key": "fast:feed_stale:1796054500", "code": "feed_stale", "title": "FEED STALE", "body": "FEED STALE: bars 6 min old. Check NinjaTrader."}
            burst.append(A.from_problem(fs, N.problem_message(fs)))
            burst.append(A.from_report({"key": "cond:feed_stale:1796054600", "title": "FEED STALE", "body": "feed_stale: bars 7 min old."}))
            burst.append(A.from_report({"key": "cond:feed_stale:1796055500", "title": "FEED STALE (still)", "body": "bars 22 min old."}))
            ns = {"key": "fast:no_stop:1796054500", "code": "no_stop", "title": "TRADE HAS NO STOP", "body": "MNQ SHORT 1: no stop. Place a stop now."}
            burst.append(A.from_problem(ns, N.problem_message(ns)))
            burst.append(A.from_report({"key": "cond:no_stop:1796054600", "title": "Trade has no stop", "body": "Place a stop now."}))
            rs = [A.send(e, cfg=cfg, wait=True) for e in burst]
            check("restart burst: fast 'bot not polling' rings, the report's 'Bot down' for the same outage is held",
                  rs[0] == "sent" and rs[1] == "dup", rs[:2])
            check("restart burst: 'the bot froze and restarted itself' goes (it is the good news) and so does 'Back to normal'",
                  rs[2] == "sent" and rs[3] == "sent", rs[2:4])
            check("restart burst: data stale from the fast alarm AND the report = ONE message (was two: the styled title split the topic)",
                  rs[4] == "sent" and rs[5] == "dup" and rs[6] == "dup", rs[4:7])
            check("restart burst: no stop from the fast alarm AND the report = ONE message", rs[7] == "sent" and rs[8] == "dup", rs[7:])
            check("restart burst: 9 raw notices -> 5 phone messages", len(sent) == 5, [e.get("key") for e in sent])
            d = json.load(open(A.DIGEST_PATH, encoding="utf-8")) if os.path.exists(A.DIGEST_PATH) else {}
            check("the held repeats wait in the daily digest (no buzz)", len(d.get("items") or []) == 4, d)
            # (d) a second account's problem is its own message (red team #51 still holds)
            a = A.topic_gate({"kind": "problem", "key": "cond:no_stop:atlas", "title": "\U0001F6A8 ATLAS funded: no stop on the open trade"}, path=st, now=T0 + 5000)
            b = A.topic_gate({"kind": "problem", "key": "cond:no_stop:lit", "title": "\U0001F6A8 Zlarior 50K: no stop on the open trade"}, path=st, now=T0 + 5010)
            check("styled titles naming two accounts: two messages (the account still splits the topic)", a is None and b is None, (a, b))
        finally:
            A.deliver = A.deliver_real
            A.one_message, A.STATE_PATH, A.config, A.active, A.DIGEST_PATH, N.on = old


def main():
    from engine import msg_style as M
    print("1. every push kind, every channel, through the real bus (Telegram, Discord, ntfy, the Olympus app)")
    rows = all_channels()
    examples = []
    for name, texts, money in rows:
        chans = sorted(texts)
        vals = {ch: (t[:-len(" [TITLE ")] if False else t) for ch, t in texts.items()}
        same = len(set(vals.values())) == 1
        s = next(iter(vals.values()), "")
        bad = problems(s, money)
        check(f"{name}: {len(chans)} channels, one sentence: {s}", len(chans) == 4 and same and not bad,
              {"channels": chans, "problems": bad, "texts": vals})
        examples.append((name, s))
    print("2. the paths outside the bus (pc_report ntfy alert, ntfy_post style=)")
    outs, status = outside_paths()
    for name, c in outs:
        b = c.get("body", "")
        bad = problems(b, money=name.startswith("pc_report ntfy: close") or "day" in name)
        check(f"{name}: one sentence, no Title header: {b}", c and not c["h"].get("Title") and not bad, (c, bad))
    check("the status post (machine data) is never restyled", status.get("body") == '{"v": 1, "core": true}', status)
    print("3. duplicates and the burst after a restart")
    duplicates()
    print("\nOne example per kind (what the phone shows):")
    for name, s in examples:
        print(f"  {name:28s} {s}")
    n = sum(RES)
    print(f"\nnotify audit: {n}/{len(RES)} " + ("ALL PASS" if n == len(RES) else "FAILED"))
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
