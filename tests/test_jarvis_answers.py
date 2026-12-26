"""JARVIS answers anything about the dashboards and the agency (night-jarvis 2026-12-13, owner: "Jarvis should look like actual Jarvis, and be able
to answer anything between our dashboards and agencies stuff").

The question bank: 170+ plain-English questions the owner types or says, by area (Home, Trading, Planner, Agency, More = MFFU rules / payouts /
money / taxes / settings / the PC, Kalshi, finding a page). Each one has what the TRUE answer must say for a FIXTURE world (the PC's status
post tests/fixtures/truth/pc_post.json + its home.json, a made-up money file, a made-up news week, three planner tasks, the site's own agency
and business files) and, where one fits, the page its one-tap "Open <page>" link must go to.

Score = answered with the right live number / the right page (not a fallback, not "I don't know"). Target >= 95% on both pages.

    python -X utf8 -m tests.test_jarvis_answers              the bank on renaissance/more.html (the JARVIS tab) and on jarvis/ (the full JARVIS)
    python -X utf8 -m tests.test_jarvis_answers --only more  one page (more | jarvis)
    python -X utf8 -m tests.test_jarvis_answers --dump       every answer printed + the score, no pass / fail
    python -X utf8 -m tests.test_jarvis_answers --text-only  score on the words only (no link needed: how the old Jarvis was measured)

a. static: jarvis/answers.js is one ES module with no outside host, no innerHTML, no account id; every page it links to exists in the site.
b. the bank on renaissance/more.html (390 x 844): every answer from the shared engine (jarvis/answers.js), 0 page errors, >= 95% right.
c. the bank on jarvis/ (390 x 844), typed into the Ask bar: the same engine first for what the dashboards own, >= 95% right, 0 page errors.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

ROOT = AK.ROOT
WEB = AK.WEB
check = AK.check
TOPIC = "fixture-jarvis-answers-topic-9a8b7c6d"
POST = json.load(open(os.path.join(ROOT, "tests", "fixtures", "truth", "pc_post.json"), encoding="utf-8"))
HOME = open(os.path.join(ROOT, "tests", "fixtures", "truth", "site", "home.json"), encoding="utf-8").read()
NOW = int(POST["brd"]["t"]) + 120         # the page clock: Fri 2026-11-20 09:47 ET (LIT's window open), 2 min after the post's newest block
T0 = NOW - 120                            # the post's time (pc_feed.js drops a post dated > 10 min ahead of the clock)


def lite():
    """the PC post (its own numbers), plus the blocks the newer PC adds: armed per account, the 7-day clocks, yesterday, today's $ total"""
    d = json.loads(json.dumps(POST))
    for blk in (d, d["reporter"], d["pc_verdict"], d["pc"]):
        blk["t"] = T0
    d["day_pnl"] = 514.18
    d["ar"] = {"lit": [1, 1], "atlas": [1, 0], "b25k_2": [1, 1]}
    d["k7"] = {"t": T0, "a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K", "hard": "2026-11-23", "act": "2026-11-22", "on": True},
                              {"id": "atlas", "nm": "ATLAS 25K funded", "hard": "2026-11-27", "act": "2026-11-26", "on": True}]}
    d["yd"] = {"d": "2026-11-19", "f": "2026-11-20", "u": -129, "n": 2, "s": "b"}
    return d


MONEY = {"v": 1, "kind": "olympus-money-truth", "built": NOW - 600, "asof": "2026-11-20T08:00:00-05:00", "stale_after_h": 36,
         "realized": {"state": "ok", "total": 700.0, "n": 1, "items": [{"date": "2026-10-12", "usd": 700.0, "note": "fixture payout"}]},
         "spent": {"state": "ok", "total": 412.8, "confirmed_total": 412.8, "items": [{"date": "2026-10-19", "what": "Fixture eval", "type": "Eval purchase", "usd": 412.8, "status": "confirmed"}],
                   "draft_total": 155.6, "drafts": [{"date": "2026-11-18", "what": "Fixture draft eval", "usd": 91.8}, {"date": "2026-11-19", "what": "Fixture draft eval 2", "usd": 63.8}], "questions": []},
         "open": {"state": "ok", "sim": True, "total": 401.38, "items": [{"name": "ATLAS", "stage": "funded", "profit": 401.38}]},
         "projections": [{"id": "atlas_month", "label": "ESTIMATE: fixture a month", "usd": 999.0, "range": {"bad_market": 1, "good_market": 2}, "asof": "2026-11-10"}],
         "net": {"state": "ok", "usd": 287.2}}
NEWS = {"v": 1, "src": "fixture", "built": "2026-11-19", "from": "2026-11-16", "to": "2026-12-31", "events": [
    {"date": "2026-11-18", "time": "08:30", "title": "Retail sales", "impact": "high", "country": "USD"},
    {"date": "2026-11-20", "time": "10:00", "title": "Fed Chair speech", "impact": "high", "country": "USD"},
    {"date": "2026-11-25", "time": "08:30", "title": "GDP (second estimate)", "impact": "high", "country": "USD"},
    {"date": "2026-11-25", "time": "10:00", "title": "PCE inflation", "impact": "high", "country": "USD"},
    {"date": "2026-12-09", "time": "14:00", "title": "FOMC rate decision + projections", "impact": "high", "country": "USD"},
    {"date": "2026-12-10", "time": "08:30", "title": "CPI inflation", "impact": "high", "country": "USD"}]}
TASKS = [{"text": "Call the accountant about estimated taxes", "done": False, "due": "2026-11-20", "prio": 1, "status": "today"},
         {"text": "Gym: leg day", "done": False, "due": "2026-11-21", "prio": 3},
         {"text": "Pick the agency name", "done": False, "due": "2026-11-24", "prio": 2},
         {"text": "Old fixture task", "done": True, "due": "2026-11-18"}]
STORAGE = {"ren.planner.tasks": json.dumps(TASKS), "jarvis.intro": "off", "jarvis.tour.seen": "1", "olympus.tour.done": "1", "jarvis.speak": "off",
           "jarvis.seen": json.dumps("j9"), "jarvis.pinHint": "1", "jarvis.alerts.v1": json.dumps({"speak": False, "brief": False}), "jfx": "off"}

# pages the links go to (paths from the site root)
MFFU, TRADING, BOTS, CHART, MONEYP, LEDGER, PLANNER, AGENCY, HOMEP = (r"renaissance/mffu\.html|nq/(payouts|brains|accounts)\.html", r"renaissance/trading\.html", r"renaissance/bots\.html",
                                                                     r"nq/index\.html#chartCard|nq/terminal\.html", r"renaissance/money\.html|ledger/", r"ledger/", r"renaissance/(planner|hubs/calendar)\.html",
                                                                     r"renaissance/agency\.html", r"renaissance/home\.html")
ACCT = rf"{MFFU}|{TRADING}|{BOTS}"
BOTP = rf"{TRADING}|{BOTS}|nq/"
DECIDE = r"business/plan\.html#decide|renaissance/home\.html|renaissance/activity\.html"
KALSHI, SETTINGS, ALERTS = r"kalshi/", r"settings/|renaissance/more\.html#settings", r"nq/alerts\.html|settings/"
LEADS, CALLER, OFFERS, DEMOS, FACTORY = r"agency/leads/", r"agency/call\.html", rf"agency/offers/|{AGENCY}", r"agency/demos/", r"agency/factory/"
AGENCYP = rf"{AGENCY}|agency/"

# (id, question, must say (all, regex, case-insensitive), link (regex on the href) or None, never say (any))
BANK = [
    # ---------------------------------------------------------------- Home
    ("h1", "what needs me today", [r"draft|decision|7-day|accountant"], None, []),
    ("h2", "what's going on", [r"flat|in a trade|live|running"], None, []),
    ("h3", "brief me", [r"\$49,19\d|\$3,80[67]|need a trade by"], None, []),
    ("h4", "give me a summary", [r"\$49,19\d|\$3,80[67]|\$401"], None, []),
    ("h5", "how am I doing", [r"\$"], None, []),
    ("h6", "any open decisions", [r"\b\d+ (open )?decisions?\b"], DECIDE, []),
    ("h7", "how many decisions are waiting on me", [r"\b\d+ (open )?decisions?\b"], DECIDE, []),
    ("h8", "what should I decide next", [r"decision|decid"], DECIDE, []),
    ("h9", "show me my activity", [r"activit"], r"renaissance/activity\.html", []),
    ("h10", "what happened today", [r"\$514|ATLAS"], None, []),
    ("h11", "anything urgent", [r"speech|draft|7-day|decision|nothing"], None, []),
    ("h12", "what should I do today", [r"draft|7-day|decision|accountant"], None, []),
    ("h13", "take me home", [r"home"], HOMEP, []),
    # ---------------------------------------------------------------- Trading: accounts
    ("t1", "how are my accounts", [r"\$49,19\d", r"\$401"], ACCT, [r"\$25,401"]),
    ("t2", "what's Zlarior's balance", [r"\$49,19\d"], ACCT, []),
    ("t3", "how much does Zlarior need to pass", [r"\$3,80[67]"], ACCT, []),
    ("t4", "how much room does Zlarior have", [r"\$1,02[45]"], ACCT, []),
    ("t5", "what's ATLAS at", [r"\$401"], ACCT, [r"\$25,401"]),
    ("t6", "how far is ATLAS from its first payout", [r"\$94[89]"], ACCT, [r"\$25,401"]),
    ("t7", "how much room does ATLAS have", [r"\$1,401|\$1,000"], ACCT, []),
    ("t8", "how much did ATLAS make today", [r"\$514"], ACCT, []),
    ("t9", "how much did I make today", [r"\$514"], None, []),
    ("t10", "what's my P&L today", [r"\$514"], None, []),
    ("t11", "how much is Zlarior down", [r"\$807"], ACCT, []),
    ("t12", "what's the drawdown floor on Zlarior", [r"\$48,168"], ACCT, []),
    ("t13", "what is the profit target on Zlarior", [r"\$53,000|\$3,000"], ACCT, []),
    ("t14", "what's my daily loss limit on Zlarior", [r"\$1,000"], ACCT, []),
    ("t15", "what is ATLAS's daily loss limit", [r"\$600"], ACCT, []),
    ("t16", "how many accounts do I have", [r"\b2\b|two"], ACCT, []),
    ("t17", "which account is closest to passing", [r"Zlarior|ATLAS"], ACCT, []),
    ("t18", "how much did Zlarior make this week", [r"\$129"], ACCT, []),
    ("t19", "how did we do yesterday", [r"\$129"], None, []),
    ("t20", "what's the balance on the 50K", [r"\$49,19\d"], ACCT, []),
    ("t21", "how much profit does ATLAS have", [r"\$401"], ACCT, [r"\$25,401"]),
    # ---------------------------------------------------------------- Trading: bots
    ("b1", "are the bots running", [r"running|live"], BOTP, []),
    ("b2", "are the bots armed", [r"2 of 3|ATLAS[^.]*not armed|not armed[^.]*ATLAS"], BOTP, []),
    ("b3", "is ATLAS armed", [r"not armed|\bno\b"], BOTP, []),
    ("b4", "is Zlarior armed", [r"armed"], BOTP, [r"Zlarior[^.]{0,20}not armed"]),
    ("b5", "is a bot in a trade", [r"flat|no open|not in a trade|no bot"], BOTP, []),
    ("b6", "any trades today", [r"ATLAS|\$514|1 trade"], None, []),
    ("b7", "what was the last trade", [r"ATLAS", r"\$514|target"], None, []),
    ("b8", "what is Zlarior waiting for", [r"setup|sweep|swept"], BOTP, []),
    ("b9", "what is ATLAS doing", [r"done for today|EMA|target"], BOTP, []),
    ("b10", "is the entry window open", [r"open|15:30|3:30"], BOTP, []),
    ("b11", "when does Zlarior stop taking trades today", [r"15:30|3:30"], BOTP, []),
    ("b12", "how many trades did ATLAS take today", [r"\b1\b|one"], None, []),
    ("b13", "what's the bot's status", [r"live|flat|trading|running"], BOTP, []),
    ("b14", "how many bots are armed", [r"\b2\b"], BOTP, []),
    ("b15", "open trading", [r"trading"], TRADING, []),
    ("b16", "open bots HQ", [r"bots"], BOTS, []),
    # ---------------------------------------------------------------- Trading: NQ + the PC
    ("n1", "what's NQ at", [r"26,261"], rf"{CHART}|{TRADING}", []),
    ("n2", "what are the NQ levels", [r"26,339|26,370"], rf"{CHART}|{TRADING}", []),
    ("n3", "where is the premarket high", [r"26,370"], rf"{CHART}|{TRADING}", []),
    ("n4", "show me the chart", [r"chart"], CHART, []),
    ("n5", "is the market open", [r"open"], None, []),
    ("n6", "is there news today", [r"Fed Chair|10:00|10 AM"], rf"{PLANNER}|nq/", []),
    ("n7", "what's the next high impact news", [r"Fed Chair|GDP"], rf"{PLANNER}|nq/", []),
    ("n8", "when is the next session", [r"15:30|3:30|02:00|2:00|9:30"], BOTP, []),
    ("n9", "is the PC on", [r"running|on\b|reported|just now|min"], None, []),
    ("n10", "when did the PC last report", [r"ago|just now|min"], None, []),
    ("n11", "is NinjaTrader connected", [r"NinjaTrader"], None, []),
    ("n12", "how's the PC", [r"running|fine|ok\b|53 GB|healthy"], None, []),
    ("n13", "how much disk space does the PC have", [r"53 GB"], None, []),
    ("n14", "how do I restart the bot", [r"ask Claude for the next click"], None, [r"BOTS_BACK|START_BOT"]),
    ("n15", "where is the order flow", [r"order flow"], r"nq/orderflow\.html", []),
    ("n16", "where is the market brain", [r"market"], r"nq/market\.html", []),
    # ---------------------------------------------------------------- Planner
    ("p1", "what's on today", [r"accountant|Fed Chair"], PLANNER, []),
    ("p2", "what's on my planner today", [r"accountant"], PLANNER, []),
    ("p3", "what's on this week", [r"GDP|PCE|Fed Chair"], PLANNER, []),
    ("p4", "how many tasks do I have", [r"\b3\b|three"], PLANNER, []),
    ("p5", "what are my tasks", [r"accountant", r"agency name|leg day"], PLANNER, []),
    ("p6", "what's my top priority", [r"accountant"], PLANNER, []),
    ("p7", "what's on tomorrow", [r"leg day|gym"], PLANNER, []),
    ("p8", "what's due this week", [r"accountant|agency name|leg day"], PLANNER, []),
    ("p9", "when is my next payout", [r"Dec 23|\$94[89]|\$1,350"], ACCT + "|" + PLANNER, []),
    ("p10", "when will ATLAS get paid", [r"Dec 23|\$94[89]"], ACCT + "|" + PLANNER, []),
    ("p11", "when will Zlarior pass", [r"Dec 16|\$3,80[67]"], ACCT + "|" + PLANNER, []),
    ("p12", "when is Zlarior's first payout", [r"Feb 5|\$1,600"], ACCT + "|" + PLANNER, []),
    ("p13", "when do I need to trade by for the 7 day rule", [r"Nov 23|Mon"], ACCT + "|" + PLANNER, []),
    ("p14", "any deadlines this week", [r"Nov 23|7-day|accountant|agency name"], PLANNER, []),
    ("p15", "when are estimated taxes due", [r"Jan 15|January 15"], rf"{MONEYP}|{PLANNER}", []),
    ("p16", "open the planner", [r"planner"], PLANNER, []),
    ("p17", "add a task", [r"called"], None, []),          # 12-25: JARVIS adds it himself and asks for the title
    ("p17b", "never mind", [r"\w"], None, []),
    ("p18", "when is FOMC", [r"Dec 9"], rf"{PLANNER}|nq/", []),
    ("p19", "when is CPI", [r"Dec 10"], rf"{PLANNER}|nq/", []),
    ("p20", "what's on Wednesday", [r"GDP|PCE|nothing"], PLANNER, []),
    ("p21", "payout dates", [r"first payout"], ACCT + "|" + PLANNER, []),
    # ---------------------------------------------------------------- Agency
    ("a1", "how many leads do I have", [r"1,577"], rf"{LEADS}|{AGENCY}", []),
    ("a2", "how many hot leads", [r"\b82\b"], rf"{LEADS}|{AGENCY}", []),
    ("a3", "who should I call first", [r"\b82\b|Frederick|Roy"], rf"{LEADS}|{CALLER}|{AGENCY}", []),
    ("a4", "which towns are the leads in", [r"Frederick"], rf"{LEADS}|{AGENCY}", []),
    ("a5", "how many leads have I called", [r"\b0\b|none|no one|not called"], rf"{LEADS}|{CALLER}|{AGENCY}", []),
    ("a6", "how many clients do I have", [r"\b0\b|no client|none|no one"], AGENCYP, []),
    ("a7", "what are my prices", [r"\$1,500", r"\$79"], OFFERS, []),
    ("a8", "how much is a starter site", [r"\$1,500", r"\$79"], OFFERS, []),
    ("a9", "how much is the 3D site", [r"\$2,500"], OFFERS, []),
    ("a10", "how much is the call engine", [r"\$500", r"\$299"], OFFERS, []),
    ("a11", "what offers do I have", [r"Starter", r"Call engine|3D"], OFFERS, []),
    ("a12", "what's the pipeline worth", [r"\$30,000|\$48,960"], AGENCYP, []),
    ("a13", "how much is the agency making", [r"\$0"], AGENCYP, []),
    ("a14", "what's the agency goal", [r"\$5,000"], AGENCYP, []),
    ("a15", "how many clients a month do I need", [r"\b3\b"], AGENCYP, []),
    ("a16", "how long until the agency makes 5k a month", [r"3 months|about 3"], AGENCYP, []),
    ("a17", "how many demo sites are there", [r"\b5\b"], rf"{DEMOS}|{AGENCY}", []),
    ("a18", "show me the demo sites", [r"demo"], DEMOS, []),
    ("a19", "how many sites has the factory built", [r"4,821"], rf"{FACTORY}|{AGENCY}", []),
    ("a20", "open the caller", [r"call"], CALLER, []),
    ("a21", "what do I say on a call", [r"sales call|free preview"], CALLER, []),
    ("a22", "what's the voicemail script", [r"voicemail|preview|call"], CALLER, []),
    ("a23", "what do I say if they say it's too expensive", [r"expect|cost"], CALLER, []),
    ("a24", "what should I do next for the agency", [r"call|agency name|hot"], AGENCYP, []),
    ("a25", "what's the agency called", [r"Mercury"], AGENCYP, []),
    ("a26", "how many website audits have I done", [r"\b2\b"], AGENCYP, []),
    ("a27", "open the agency", [r"agency"], AGENCY, []),
    ("a28", "how many leads in Frederick", [r"\b185\b"], rf"{LEADS}|{AGENCY}", []),
    ("a29", "what's the MRR", [r"\$0"], AGENCYP, []),
    ("a30", "how many playbooks are there", [r"\b18\b"], AGENCYP, []),
    ("a31", "what's the best lead", [r"Roy's Quick Lube|\b82\b|hot"], rf"{LEADS}|{AGENCY}", []),
    ("a32", "how many prospects", [r"\b20\b|1,577"], AGENCYP, []),
    ("a33", "what deposit do I ask for", [r"50\s?%|half"], OFFERS, []),
    ("a34", "how long does a starter site take", [r"\b7\b"], OFFERS, []),
    ("a35", "what's the care plan", [r"\$79"], OFFERS, []),
    ("a36", "what are the calling rules", [r"sales call|Do Not Call|10 am"], CALLER, []),
    ("a37", "how many calls a day should I make", [r"\b5\b"], AGENCYP, []),
    ("a38", "how is the agency doing", [r"lead|client|\$0"], AGENCYP, []),
    ("a39", "what's the agency pipeline", [r"1,577|lead"], AGENCYP, []),
    # ---------------------------------------------------------------- More: MFFU rules + payouts
    ("m1", "what is the 7 day rule", [r"7 (calendar )?days"], MFFU, []),
    ("m2", "what's the payout split", [r"80\s?%"], MFFU, []),
    ("m3", "how many payouts do I get", [r"\b5\b"], MFFU, []),
    ("m4", "what's the minimum payout", [r"\$250"], MFFU, []),
    ("m5", "what's the max payout on a 25K", [r"\$1,000"], MFFU, []),
    ("m6", "what's the buffer on ATLAS", [r"\$1,100"], MFFU, []),
    ("m7", "what's the consistency rule", [r"50\s?%"], MFFU, []),
    ("m8", "how many contracts can I trade on the 50K", [r"4 minis|40 micros"], MFFU, []),
    ("m9", "how many contracts on the 25K", [r"2 minis|20 micros"], MFFU, []),
    ("m10", "can I trade the news", [r"allowed|yes"], MFFU, []),
    ("m11", "what time do I have to be flat", [r"16:10|4:10|15:55|3:55"], MFFU, []),
    ("m12", "how much did the 50K cost", [r"\$91\.80"], rf"{MFFU}|{LEDGER}", []),
    ("m13", "how much is a 25K eval", [r"\$63"], MFFU, []),
    ("m14", "how much is a Rapid 25K", [r"\$97\.20"], rf"{MFFU}|{LEDGER}", []),
    ("m15", "how many funded accounts can I have", [r"\b5\b"], MFFU, []),
    ("m16", "what is the max loss on the 50K", [r"\$2,000"], MFFU, []),
    ("m17", "what is the max loss on the 25K", [r"\$1,000"], MFFU, []),
    ("m18", "what happens after 5 payouts", [r"live"], MFFU, []),
    ("m19", "how much do I keep from a $1,000 payout", [r"\$800"], MFFU, []),
    ("m20", "is hedging allowed", [r"banned|not allowed|\bno\b"], MFFU, []),
    ("m21", "can I copy trade", [r"own accounts|allowed"], MFFU, []),
    ("m22", "when can ATLAS ask for the first payout", [r"\$1,350"], MFFU, []),
    ("m23", "what's the profit target on a 25K", [r"\$1,500|\$26,500"], MFFU, []),
    ("m24", "how much should I ask for at the first payout", [r"\$250"], MFFU, []),
    ("m25", "what kind of drawdown is it", [r"end-of-day|EOD|trailing"], MFFU, []),
    ("m26", "open the MFFU center", [r"MFFU"], MFFU, []),
    ("m27", "how much will I get from ATLAS's first payout", [r"\$200|\$250"], MFFU, []),
    # ---------------------------------------------------------------- More: money + taxes
    ("$1", "how much money have I made", [r"\$700"], MONEYP, []),
    ("$2", "how much have I been paid out", [r"\$700"], MONEYP, []),
    ("$3", "how much have I spent", [r"\$412|\$392\.20"], MONEYP, []),
    ("$4", "what's my net", [r"\$287"], MONEYP, []),
    ("$5", "any expenses to approve", [r"\b2\b", r"\$155"], LEDGER, []),
    ("$6", "how much should I set aside for taxes", [r"30\s?%"], MONEYP, []),
    ("$7", "how much tax do I owe on my payouts", [r"\$210"], MONEYP, []),
    ("$8", "what's the sim profit", [r"\$401"], MONEYP, []),
    ("$9", "open money", [r"money"], MONEYP, []),
    ("$10", "open the ledger", [r"ledger"], LEDGER, []),
    ("$11", "how much will I make a month", [r"\$999|estimate"], MONEYP, []),
    ("$12", "what did I spend on evals", [r"\$412|\$392\.20"], MONEYP, []),
    ("$13", "money summary", [r"\$700", r"\$412|\$287"], MONEYP, []),
    # ---------------------------------------------------------------- More: settings
    ("s1", "how do I change the bot name", [r"name"], SETTINGS, []),
    ("s2", "change the theme", [r"setting|look|theme"], SETTINGS, []),
    ("s3", "turn on notifications", [r"alert|notification"], ALERTS, []),
    ("s4", "where are my alert settings", [r"alert"], ALERTS, []),
    ("s5", "open settings", [r"setting"], SETTINGS, []),
    ("s6", "what's the bot called", [r"Zlarior"], SETTINGS, []),
    ("s7", "how do I change the agency name", [r"name"], SETTINGS, []),
    # ---------------------------------------------------------------- Kalshi
    ("k1", "how's Kalshi", [r"Kalshi", r"paper"], KALSHI, []),
    ("k2", "is the Kalshi bot live", [r"paper"], KALSHI, []),
    ("k3", "how much did Kalshi make today", [r"\$5\.08"], KALSHI, []),
    ("k4", "what's the Kalshi bankroll", [r"\$55"], KALSHI, []),
    ("k5", "what's Kalshi's win rate", [r"43\s?%|66\.7%"], KALSHI, []),
    ("k6", "how many Kalshi bets today", [r"\b2\b"], KALSHI, []),
    ("k7", "open Kalshi", [r"kalshi"], KALSHI, []),
    ("k8", "how much does Kalshi bet", [r"\$2\.50"], KALSHI, []),
    # ---------------------------------------------------------------- finding a page / research
    ("f1", "where's the journal", [r"journal"], r"journal/", []),
    ("f2", "open the research lab", [r"research"], r"hubs/brain\.html", []),   # 12-18: oracle/ retired (Archived): the Research galaxy
    ("f3", "where can I see every trade", [r"trade"], r"trading/|journal/", []),
    ("f4", "open cities", [r"cit"], r"renaissance/data\.html", []),   # 12-18: the cities are retired: the Data tab
    ("f5", "what did we test about VWAP", [r"VWAP"], None, []),
    ("f6", "find the FOMC study", [r"FOMC"], None, []),
    ("f7", "open full jarvis", [r"jarvis"], r"renaissance/more\.html", []),   # 12-18: the JARVIS tab, never the old JARVIS screen
    ("f8", "where are the payouts", [r"payout"], rf"{MFFU}|nq/payouts\.html", []),
]


def score(ans, link_needed=True):
    """{id: (ok, why)}: the must words, no never words, the link (when one is set and link_needed)"""
    out = {}
    for qid, q, must, link, never in BANK:
        a = ans.get(qid) or {}
        text, hrefs = str(a.get("text") or ""), [str(h) for h in (a.get("links") or [])]
        miss = [m for m in must if not re.search(m, text, re.I)]
        bad = [n for n in never if re.search(n, text, re.I)]
        lk = (not link or not link_needed) or any(re.search(link, h) for h in hrefs)
        out[qid] = (bool(text) and not miss and not bad and lk, {"missing": miss, "never": bad, "link": None if lk else link, "links": hrefs[:3], "text": text[:260]})
    return out


# ---------------------------------------------------------------------------------------------------------------- browser
def ndjson(d):
    return json.dumps({"id": "x", "time": d["t"], "event": "message", "topic": TOPIC, "message": json.dumps(d)}) + "\n"


LATER = ("/nq/hubs/events.json", "/nq/hubs/rates.json", "/board/board.json", "/business/atlas_only.json", "/business/accounts.json", "/nq/week_review.json")


def serve():
    feed = json.dumps({"ntfy": "https://ntfy.sh", "topic": TOPIC})
    return AK.serve(overrides={"/status_feed.json": feed, "/home.json": HOME, "/money/truth.json": json.dumps(MONEY), "/nq/news_week.json": json.dumps(NEWS),
                                  # files of a later day than this November world: their answers would be right today and wrong here
                                  **{f: None for f in LATER}})


def open_page(br, origin, path, storage=None):
    st = dict(STORAGE, **(storage or {}))
    ctx, p, errs, seen, off = AK.page(br, origin, storage=st, mock={TOPIC: ndjson(lite())})
    p.clock.install(time=NOW)
    p.goto(origin + path, wait_until="load")
    return ctx, p, errs, off


ASK_MORE = """async (q) => { const box = document.getElementById('ans'), n0 = +(box.dataset.n || 0);
  const f = document.getElementById('ask'), i = document.getElementById('q'); i.value = q; f.requestSubmit();
  const old = !box.dataset.ready;                 /* the page before the shared engine (the --before measure): it answered at once */
  const t0 = Date.now(); while (+(box.dataset.n || 0) <= n0 && !(old && document.getElementById('ansq').textContent === q) && Date.now() - t0 < 20000) await new Promise((r) => setTimeout(r, 50));
  return { text: document.getElementById('ansa').textContent, links: [...box.querySelectorAll('a[href]:not([hidden])')].map((a) => a.href) }; }"""


def ask_more(p, q):
    return p.evaluate(ASK_MORE, q)


def ask_jarvis(p, q):
    p.evaluate("document.querySelectorAll('#talk .msg').forEach((m) => { m.dataset.seen = '1'; })")
    if not p.locator("#q").is_visible():
        p.keyboard.press("Escape")
        p.evaluate("() => { const b = document.querySelector('.bar [data-app=\"home\"]'); if (b) b.click(); }")
        p.wait_for_timeout(400)
    p.fill("#q", q)
    p.press("#q", "Enter")
    try:
        p.wait_for_function("!!document.querySelector('#talk .msg.j:not([data-seen])')", timeout=30000, polling=100)
    except Exception:  # noqa: BLE001 - recorded as no answer
        return {"text": "", "links": []}
    r = p.evaluate("(() => { const m = [...document.querySelectorAll('#talk .msg.j:not([data-seen])')].pop();"
                   " return { text: m.textContent, links: [...m.querySelectorAll('a[href]')].map((a) => a.href) }; })()")
    if r["text"].startswith("Opening "):      # "open X": Jarvis opens that app in place a moment later; let it, then back to Jarvis's home
        p.wait_for_timeout(1500)
        p.keyboard.press("Escape")
        p.evaluate("() => { const b = document.querySelector('.bar [data-app=\"home\"]'); if (b) b.click(); }")
        p.wait_for_timeout(400)
    return r


def run_bank(br, origin, which):
    if which == "more":
        ctx, p, errs, off = open_page(br, origin, "/renaissance/more.html")
        try:
            p.wait_for_function("document.getElementById('ans') && document.getElementById('ans').dataset.ready === '1'", timeout=30000)
        except Exception:  # noqa: BLE001 - the page before the shared engine (the --before measure): its live data, then the bank
            p.wait_for_timeout(8000)
        ask = ask_more
    else:
        ctx, p, errs, off = open_page(br, origin, "/jarvis/")
        p.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=90000)
        p.wait_for_timeout(1500)
        ask = ask_jarvis
    ans, t0 = {}, time.time()
    for qid, q, *_ in BANK:
        if which == "jarvis" and not p.url.rstrip("/").endswith("/jarvis"):      # an "open" answer left the page: back to Jarvis
            p.goto(origin + "/jarvis/", wait_until="load")
            p.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=90000)
        try:
            ans[qid] = ask(p, q)
        except Exception as e:  # noqa: BLE001 - a navigation mid-answer
            ans[qid] = {"text": "", "links": [], "err": str(e)[:120]}
    secs = round(time.time() - t0, 1)
    sideways = AK.no_sideways(p)
    ctx.close()
    return ans, [e for e in errs if "Failed to load" not in e], secs, sideways


def static():
    js = AK.read(os.path.join(WEB, "jarvis", "answers.js"))
    hosts = sorted(set(re.findall(r"https?://[^\s\"'`)<>]+", js)))
    check("a. answers.js: one ES module (export createAnswers + ask + match), no outside host, no innerHTML, no eval, no account id",
          "export function createAnswers(" in js and "innerHTML" not in js and "eval(" not in js and not hosts and not re.search(r"MFFU[A-Z]{4,}|\b\d{6,}\b", js), hosts)
    pages = sorted(set(re.findall(r"'((?:renaissance|nq|agency|business|ledger|kalshi|settings|journal|oracle|trading|cities|jarvis)/[^'#?]*)(?:[#?][^']*)?'", js)))
    missing = [x for x in pages if not os.path.exists(os.path.join(WEB, x if not x.endswith("/") else x + "index.html"))]
    check(f"a. every page answers.js links to exists in the site ({len(pages)} pages)", pages and not missing, missing)
    more = AK.read(os.path.join(WEB, "renaissance", "more.html"))
    check("a. more.html: the shared engine (../jarvis/answers.js) + the rings (jarvis-home.js), fullscreen.js kept, the 5-tab bar with JARVIS current",
          "../jarvis/answers.js" in more and "jarvis-home.js" in more and "fullscreen.js" in more and 'href="more.html" aria-current="page"' in more)
    check(f"a. the bank holds >= 150 questions over every area ({len(BANK)})", len(BANK) >= 150 and len({b[0] for b in BANK}) == len(BANK))


def main():
    dump, text_only = "--dump" in sys.argv, "--text-only" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    if not dump:
        static()
    srv, origin = serve()
    res = {}
    try:
        with AK.browser() as br:
            for which in ("more", "jarvis"):
                if only and only != which:
                    continue
                res[which] = run_bank(br, origin, which)
    finally:
        srv.shutdown()
    for which, (ans, errs, secs, sideways) in res.items():
        sc = score(ans, link_needed=not text_only)
        good = sum(1 for ok, _ in sc.values() if ok)
        pct = round(100.0 * good / len(BANK), 1)
        if dump:
            for qid, q, *_ in BANK:
                ok, why = sc[qid]
                print(f"{'OK ' if ok else 'BAD'} {which} {qid:5} {q}\n      -> {why['text']!r}  links={why['links']}" + ("" if ok else f"  missing={why['missing']} never={why['never']} link={why['link']}"))
            print(f"\n{which}: {good}/{len(BANK)} = {pct}% ({'words only' if text_only else 'words + link'}), {secs}s, errors {errs[:3]}")
            continue
        bad = [(qid, why) for qid, (ok, why) in sc.items() if not ok]
        for qid, why in bad:
            print(f"   miss {which} {qid}: {why}")
        check(f"{'b' if which == 'more' else 'c'}. {which}: the bank {good}/{len(BANK)} = {pct}% answered right (>= 95%), {secs}s", pct >= 95.0, [b[0] for b in bad])
        check(f"{'b' if which == 'more' else 'c'}. {which}: 0 page errors while answering, no sideways scroll", not errs and sideways, errs[:3])
    if not dump:
        AK.finish()


if __name__ == "__main__":
    main()
