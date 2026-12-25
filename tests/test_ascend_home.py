"""PROJECT ASCEND Home (Obsidian 2.0): renaissance/home.html, the money center + Project Freedom (renaissance/money.html) and the Activity
Center (renaissance/activity.html), day-ascend-home 2026-12-09.

    python -X utf8 -m tests.test_ascend_home            (about 1-2 min; no network: every request off the local port is aborted)

a. static: the three pages (graphite tokens, ob2.css, theme-color #000, data-ag-nonav), no 'BLITZ', no 6+ digit account-like number,
   no outside host but Google Fonts; the old Home's big red net figure and the hard-coded "Recurring $0" are gone; storage in try / catch.
b. node: fincore.js (the money buckets never mixed: drafts and sim never in a total; months; bills; Freedom from REAL income only, sim and
   ESTIMATES listed as not counted; the readiness gate; export / import refuses foreign files) and actcore.js (only live trades, never an
   account id, technical feed lines left out, the four filters, wins).
c. browser on FIXTURES (made-up numbers, clearly not real): the three pages at 390 and 375 wide (0 page errors, no sideways scroll, only
   local requests, 44 px taps), Home's money section in silver (no red headline), the sim box apart, the money center saves an entry on
   this phone and reloads it, Freedom scores from real income only, Activity's Mercury filter says honestly that nothing is recorded.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
check = AK.check
REN = os.path.join(WEB, "renaissance")
PAGES = ["today.html", "money.html", "activity.html"]  # owner 2026-12-17: the Deck card stack is Home now; this classic Home moved to today.html (one tap from the Deck)
MINE = PAGES + ["home2.js", "home8.js", "home8.css", "money.js", "fincore.js", "actcore.js", "ob2ui.js", "ob2.css"]
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
SVGNS = "http://www.w3.org/2000/svg"


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    css = read("ob2.css")
    # owner 2026-12-15: the violet OLYMPUS NIGHT is retired; ob2 is graphite (same contrast), gold + mint accents, no purple, no brown / olive
    check("a. ob2.css: the graphite tokens (black #000, cards #121518, grey outlines #2f3235 / #3b3e41, glow #7a7d80, neon purple accent #C084FC (12-17), mint #77db89), no violet background, no brown / olive",
          # owner 2026-12-17: neon purple on the obsidian pages (accent / lines / glow #C084FC, light #7E22CE), not the old #4baff1; still no violet background
          all(c in css.lower() for c in ("#000", "#121518", "#2f3235", "#3b3e41", "#7a7d80", "#c084fc", "#7e22ce", "#77db89"))
          and not re.search(r"#(16131e|3e255e|4d2e76|9d59ee)", css, re.I)
          and not re.search(r"#(8b5a2b|a0522d|6b8e23|808000|556b2f)", css, re.I))
    for rel in PAGES:
        h = read(rel)
        tc = "#000000"   # owner 2026-12-17 "neon purple as the main one": Home is black too (was the gray look #0e0f11, day-home8 2026-12-10); light mode repaints it
        check(f"a. {rel}: data-ag-nonav, charset, viewport-fit=cover, theme-color {tc}, base + obsidian + ob2 css, body t-obsidian ob2, the 6-tab bar (+ Data)",
              re.search(r"<html[^>]*data-ag-nonav", h) and '<meta charset="utf-8">' in h and "viewport-fit=cover" in h and f'<meta name="theme-color" content="{tc}">' in h
              and h.find("base.css") < h.find("obsidian.css") < h.find("ob2.css") and 'class="t-obsidian ob2"' in h and h.count('<li><a href="') == 6)
    for rel in MINE:
        t = read(rel)
        hosts = sorted(set(u for u in re.findall(r"https?://[^\s\"'`)<>]+", t) if not u.startswith(FONTS) and u != SVGNS))
        check(f"a. {rel}: no 'BLITZ', no 6+ digit account-like number, no outside host but Google Fonts",
              "BLITZ" not in t.upper() and not re.search(r"(?<![\w.#-])\d{6,}(?![\w-])", re.sub(r"z-index:\s*\d+", "", t)) and not hosts, hosts[:4])   # a top-layer z-index is no account number (12-16)
    home = read("today.html")
    check("a. today.html (the classic Home): no red money headline (the old data-tone=\"money.net\" figure is gone), money figures are silver (.fig), the sim box is its own section",
          'data-tone="money.net"' not in home and 'class="fig"' in home and 'class="simbox' in home and "Simulated profit" in home)
    check("a. today.html (design 8, day-home8): the first screen (banner + armed pill, today's $, the 5-slot ET timeline, accounts, Needs you + Open Trading), "
          "then bot health, decisions, today, coming up, Mercury, JARVIS recommends, wins, activity",
          all(x in home for x in ('assets/olympus-peak-wide.jpg', 'id="h8Arm"', 'id="h8Today"', 'id="h8Tl"', 'id="h8Acc"', 'id="h8Need"', 'class="h8-open" href="trading.html"',
                                   'id="hBots"', 'id="hDecide"', 'id="hToday"', 'id="hNext"', 'id="hMerc"', 'id="hRec"', 'id="hWins"', 'id="hAct"', 'href="money.html#freedom"', 'href="activity.html"'))
          and home.count('<li class="is-') == 5 and home.find('id="h8Tl"') < home.find('id="h8Acc"') < home.find('id="h8Need"') < home.find('id="money"'))
    h8 = read("home8.css")
    check("a. home8.css: the owner's gray look on Home only (html.h8: bg #0e0f11, cards #16181b / #1b1d20, borders #2a2d31 / #34373c, text #f1f2f4, neon purple accent #C084FC (12-17), mint #77db89), no violet card, no brown / olive",
          # owner 2026-12-17: the Home accent is neon purple (#C084FC, light #7E22CE), not the old #4baff1
          all(c in h8.lower() for c in ("#0e0f11", "#16181b", "#1b1d20", "#2a2d31", "#34373c", "#f1f2f4", "#a1a6ae", "#7d838c", "#d6dae0", "#c084fc", "#7e22ce", "#77db89"))
          and "html.h8 body.ob2" in h8 and 'class="h8"' in home and not re.search(r"#(8b5a2b|a0522d|6b8e23|808000|556b2f|16131e|9d59ee)", h8, re.I))
    rl = read("ren-live.js")
    check("a. ren-live.js: 'Recurring' is no longer a hard-coded $0 (null until the owner enters subscriptions)",
          "f['money.recurring'] = '$0'" not in rl and "recurring: null" in rl)
    fc = read("fincore.js")
    check("a. fincore.js: localStorage only inside try / catch, key 'ren.money.v1', sim + ESTIMATES never in freedom's income (bizIn = payout + mercury + biz)",
          "try { const s = store || globalThis.localStorage" in fc and "KEY = 'ren.money.v1'" in fc and "m.bizIn = m.payout + m.mercury + m.biz;" in fc
          and "sim" not in fc[fc.find("m.bizIn ="):fc.find("m.bizIn =") + 80])
    mj = read("money.js")
    check("a. money.js / home2.js / home8.js / activity.html: text only (no innerHTML)", "innerHTML" not in mj + read("home2.js") + read("home8.js") + read("activity.html") + read("ob2ui.js"))


# ------------------------------------------------------------------------------------------------ fixtures (made up, clearly not real)
NOW = int(time.time())


def ymd(days_ago):
    return time.strftime("%Y-%m-%d", time.gmtime(NOW - days_ago * 86400))


TRUTH = {"v": 1, "kind": "olympus-money-truth", "built": NOW - 600, "asof": ymd(0) + "T08:00:00-05:00", "stale_after_h": 36,
         "realized": {"state": "ok", "total": 700.0, "n": 1, "items": [{"date": ymd(40), "usd": 700.0, "note": "fixture payout"}]},
         "spent": {"state": "ok", "total": 120.0, "confirmed_total": 120.0, "items": [{"date": ymd(70), "what": "Fixture eval", "type": "Eval purchase", "usd": 120.0, "status": "confirmed"}],
                   "draft_total": 55.5, "drafts": [{"date": ymd(20), "what": "Fixture draft eval", "usd": 55.5}], "questions": []},
         "open": {"state": "ok", "sim": True, "total": 4321.0, "items": [{"name": "FixBot", "stage": "eval", "profit": 4000.0}, {"name": "FixFunded", "stage": "funded", "profit": 321.0}]},
         "projections": [{"id": "atlas_month", "label": "ESTIMATE: fixture a month", "usd": 999.0, "range": {"bad_market": 1, "good_market": 2}, "asof": ymd(10)}],
         "net": {"state": "ok", "usd": 580.0}}
TRADES = {"trades": [
    {"src": "live", "day": ymd(3), "t": NOW - 3 * 86400, "xt": NOW - 3 * 86400 + 600, "bot": "ATLAS", "an": "Account acctx25k_9", "side": "LONG", "k": "TARGET", "usd": 640.0},
    {"src": "live", "day": ymd(5), "t": NOW - 5 * 86400, "xt": NOW - 5 * 86400 + 600, "bot": "LIT", "an": "Zlarior 50K", "side": "SHORT", "k": "STOP", "usd": -210.0},
    {"src": "backtest", "day": ymd(2), "t": NOW - 2 * 86400, "bot": "LIT", "side": "LONG", "k": "TARGET", "usd": 9999.0},
    {"src": "paper", "day": ymd(1), "t": NOW - 86400, "bot": "LIT", "side": "LONG", "k": "TARGET", "usd": 8888.0}]}
UPDATES = {"v": 1, "t": NOW, "items": [
    {"t": NOW - 3600, "lvl": "warn", "k": "feed:stale", "txt": "Site file not refreshed: home", "src": "claude"},
    {"t": NOW - 3600, "lvl": "warn", "k": "pc:x", "txt": "Fixture PC problem", "src": "claude"},
    {"t": NOW - 7200, "lvl": "ok", "k": "fixed:pc", "txt": "Fixed: fixture thing", "src": "claude"},
    {"t": NOW - 7200, "lvl": "ok", "k": "fixed:feed:x", "txt": "Fixed: Site file not refreshed", "src": "claude"},
    {"t": NOW - 60, "lvl": "info", "k": "acct:z", "txt": "Fixture account line", "src": "claude"}]}
HUB = {"v": 1, "built": ymd(1), "items": [{"id": "x1", "title": "Fixture study", "family": "lit", "status": "rejected", "date": ymd(4), "summary": "no edge"},
                                          {"id": "x2", "title": "Fixture live", "family": "atlas", "status": "live", "date": ymd(2), "summary": "went live"}]}
DEC = {"v": 1, "updated": ymd(1), "items": [{"id": "d1", "question": "Fixture question: do the thing?", "status": "open", "added": ymd(2), "recommend": "yes", "recommend_why": "fixture reason", "usd_month": 150},
                                            {"id": "d2", "question": "Old fixture question?", "status": "yes", "answered": ymd(6)}]}

HARNESS = r"""
const [fc, ac, truthP, trP, upP, hubP, decP, nowS] = process.argv.slice(2);
const F = await import(fc), A = await import(ac), fs = await import('fs');
const J = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const T = J(truthP), now = Number(nowS), out = {};
const ov = F.overview(T, F.blank(), now);
out.ov = { paid: ov.paid, inv: ov.invested, loss: ov.tradingLossCash, sim: ov.sim.total, yearOp: ov.year.operating, tax: ov.taxReserve };
out.monthsDraftNotInOut = ov.months.every((m) => m.allOut === m.bizCost + m.personal) && ov.months.reduce((a, m) => a + m.draft, 0);
const f0 = F.freedom(T, F.blank(), now);
out.f0 = { score: f0.score, verdict: f0.verdict.word, not: f0.notCounted.map((x) => x.what), avg3: f0.avg3 };
const E = F.blank(); E.plan.job = 3000; E.plan.essentials = 2000; E.plan.savings = 6000; E.plan.emergency = 12000; E.plan.taxPct = 25;
const ym = (k) => { const d = new Date((now - k * 30 * 86400) * 1000); return d.toISOString().slice(0, 10); };
E.income.push({ date: ym(1), src: 'mercury', label: 'fixture client', usd: 1000 }, { date: ym(2), src: 'job', label: 'fixture salary', usd: 3000 });
E.recur.push({ label: 'Fixture sub', usd: 20, scope: 'business', kind: 'subscription', day: 1, start: '2020-01' }, { label: 'Fixture rent', usd: 900, scope: 'personal', kind: 'bill', day: 28, start: '2020-01' });
const f1 = F.freedom(T, E, now);
out.f1 = { score: f1.score, need: f1.need, avg6: f1.avg6, top: f1.topName, share: f1.topShare, parts: f1.parts.map((p) => [p.key, p.pts, p.max]), verdict: f1.verdict.word, biz: f1.bizCosts };
const rich = F.blank(); rich.plan.job = 100; rich.plan.savings = 1e5; rich.plan.emergency = 1e3; rich.plan.essentials = 100;
const f2 = F.freedom({ ...T, open: { state: 'ok', total: 1e7, items: [] } }, rich, now);
out.f2 = { verdict: f2.verdict.word, avg3: f2.avg3 };
const bigSim = F.freedom({ ...T, realized: { state: 'ok', total: 0, items: [] }, open: { state: 'ok', total: 1e7, items: [] } }, rich, now);
out.simIgnored = { avg3: bigSim.avg3, verdict: bigSim.verdict.word };
out.up = F.upcoming(E, now, 40).map((b) => b.label);
const txt = F.exportText(E, now), back = F.importText(txt);
out.io = { ok: back.ok, n: back.n, refuse: F.importText('{"kind":"other"}').ok, bad: F.importText('nope').ok, cleaned: F.clean({ income: [{ date: 'x', usd: 5 }, { date: '2026-01-02', usd: -3 }] }).income.length };
const M = { src: { money: T, dec: J(decP) }, events: [], trades: [], pc: { state: 'flat' } };
const items = A.build({ trades: J(trP), updates: J(upP), hub: J(hubP) }, M, now);
out.act = { n: items.length, kinds: [...new Set(items.map((x) => x.kind))].sort(), titles: items.map((x) => x.title + ' | ' + x.sub),
  trades: items.filter((x) => x.kind === 'trade').map((x) => [x.usd, x.sim]), wins: A.wins(items, now, 30).map((x) => x.kind),
  merc: A.filter(items, { dept: 'mercury' }, now).length, high: A.filter(items, { imp: 'high' }, now).map((x) => x.kind),
  waiting: A.filter(items, { status: 'waiting' }, now).map((x) => x.kind).sort(), today: A.filter(items, { when: 'today' }, now).length };
console.log(JSON.stringify(out));
"""


HARNESS8 = r"""
const [h8] = process.argv.slice(2);
const T = await import(h8), out = {};
const at = (y, mo, d, h, mi) => Date.UTC(y, mo - 1, d, h + 5, mi) / 1000;   // December: New York = UTC-5
const P = (t, hol) => { const x = T.plan(t, hol); return [x.mode, x.title, x.nowAt, x.past.join(','), x.phase, x.holiday || '']; };
out.plan = { thu10: P(at(2026, 12, 10, 10, 0)), thu01: P(at(2026, 12, 10, 1, 0)), thu1540: P(at(2026, 12, 10, 15, 40)), mon17: P(at(2026, 12, 14, 17, 0)),
  fri1730: P(at(2026, 12, 11, 17, 30)), sat: P(at(2026, 12, 12, 12, 0)), sun19: P(at(2026, 12, 13, 19, 0)), hol: P(at(2026, 12, 24, 10, 0), (d) => (d === '2026-12-24' ? 'Christmas Eve' : null)) };
const M = { has: true, pc: { state: 'flat', heardT: at(2026, 12, 10, 9, 58) }, ops: { has: true, bot: { ok: true }, armed: { n: 5, of: 5 } }, nq: { price: 26917.25 }, events: [], trades: [],
  accounts: [{ id: 'lit', name: 'Zlarior 50K', bot: 'lit', kind: 'eval', profit: 1565, goal: 3000, toGo: 1435 }, { id: 'atlas', name: 'ATLAS funded', bot: 'atlas', kind: 'funded', profit: 635, balance: 635, goal: 1350, toGo: 715 },
             { id: 'r1', name: 'Rapid 25K', bot: '', kind: 'eval', profit: -108, goal: 1500, toGo: 1608 }, { id: 'r2', name: 'Rapid 25K #2', bot: '', kind: 'eval', profit: 1600, goal: 1500, toGo: 0 }],
  nt: { today: 100, open: -15 }, today: { v: 3 } };
out.rows = T.rowsOf(M, 'Hermes');
out.pill = [T.pill(M), T.pill({ ...M, ops: { has: true, bot: { ok: true }, armed: { n: 4, of: 5 } } }), T.pill({ ...M, ops: { has: true, bot: { ok: false, text: 'Bot down' } } }), T.pill(null)];
out.today = [T.todayOf(M), T.todayOf({ today: { v: 3 } }), T.todayOf(null), T.usdC(0, true), T.usdC(123.4, true), T.usdC(-1500.2, true), T.usd0(635, true)];
const t10 = at(2026, 12, 10, 10, 0), p10 = T.plan(t10);
out.now = [T.nowCard(M, p10, t10, 'Zlarior'), T.nowCard({ ...M, pc: { state: 'down', code: 'DOWN', label: 'Bot down on the PC' } }, p10, t10),
  T.nowCard({ ...M, pc: { state: 'trade', heardT: t10 - 60 }, trades: [{ open: true, bot: 'lit', side: 'long', t: t10 - 600 }] }, p10, t10, 'Zlarior'), T.nowCard(null, p10, t10)];
const lon = [{ kind: 'trade', t: at(2026, 12, 10, 5, 0), usd: 420, title: 'Zlarior short · target hit' }];
const sl = (m, items) => T.slots(p10, m, items, t10, 'Zlarior').map((x) => x.k + '|' + x.cls + '|' + x.sub);
out.slots = { traded: sl(M, lon), quiet: sl(M, []), noreport: sl({ ...M, has: false, pc: { state: 'none' } }, []) };
const CAL = { closed: (d) => (d === '2026-12-25' ? 'Closed for Christmas. Reopens Sun 6:00 PM.' : ''), halt: (d) => (d === '2027-01-18' ? 780 : null), off: ['2026-12-11'] };
const cd = (t, m0, x) => { const m = { ...m0, pc: { ...m0.pc, heardT: t - 60 }, nq: null }, p = T.plan(t, null, CAL, x), L = T.slots(p, m, [], t, 'Zlarior'), n = L.find((y) => y.k === 'now');
  return [p.title, L.filter((y) => y.k !== 'now').map((y) => (y.k === 'shut' ? [y.k, y.at, y.title, y.sub].join('|') : y.k)), n.sub]; };
const offM = { ...M, pc: { state: 'down', planned: true, label: 'PC off (your choice)' } };
out.closed = [cd(at(2026, 12, 24, 20, 0), offM, true), cd(at(2026, 12, 25, 10, 0), offM, true), cd(at(2026, 12, 24, 20, 0), M), cd(at(2026, 12, 25, 10, 0), M),
  cd(at(2026, 12, 10, 20, 0), offM, true), cd(at(2027, 1, 18, 10, 0), M), cd(at(2026, 12, 14, 20, 0), offM, true),
  cd(at(2026, 12, 24, 20, 30), { ...M, ops: { ...M.ops, armed: { n: 5, of: 5, paused: 'Tue Jan 5', ka: true } } })];
console.log(JSON.stringify(out));
"""


def node_home8():
    exe = shutil.which("node")
    if not exe:
        return
    tmp = tempfile.mkdtemp(prefix="asc-h8-")
    try:
        h8 = os.path.join(tmp, "home8.mjs")
        shutil.copy(os.path.join(REN, "home8.js"), h8)
        h = os.path.join(tmp, "harness.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS8)
        r = subprocess.run([exe, h, "file://" + h8], capture_output=True, text=True, timeout=60)
        if r.returncode:
            check("b8. node harness (home8.js) runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pl = o["plan"]
    check("b8. timeline: Thu 10:00 ET = today, NOW after London + NY open; 01:00 = NOW first; 15:40 = after the last LIT entry",
          pl["thu10"][:4] == ["today", "Today's plan", 2, "london,ny"] and pl["thu01"][2] == 0 and pl["thu01"][4] == "pre" and pl["thu1540"][2] == 3 and pl["thu1540"][4] == "late", pl)
    check("b8. timeline: after 16:00 and on the weekend it shows the next session (Mon 17:00 -> tomorrow, Fri 17:30 / Sat -> Monday's plan, Sun 19:00 futures open again), NOW first",
          pl["mon17"][:3] == ["next", "Tomorrow's plan", 0] and pl["fri1730"][:2] == ["next", "Monday's plan"] and pl["fri1730"][4] == "weekend"
          and pl["sat"][1] == "Monday's plan" and pl["sun19"][1] == "Tomorrow's plan" and pl["sun19"][4] == "reopen" and pl["hol"][5] == "Christmas Eve", pl)
    cd = o["closed"]
    check("b8. closed day (12-25, seen the evening before and on the day): ONE row 'Market closed for Christmas · Reopens Sun 6:00 PM' beside NOW, nothing cut or offered; NOW never says London is next",
          all(x[1] == ["shut|All day|Market closed for Christmas|Reopens Sun 6:00 PM"] and x[2] == "No trades today" for x in cd[:2]) and [x[0] for x in cd[:2]] == ["Tomorrow's plan", "Today's plan"]
          and "London" not in cd[2][2] and cd[3][2] == "5 armed" and cd[7][2] == "No new trades · keep-alive on", cd)
    check("b8. planned PC-off day: no 'PC updates itself' row; an early close (13:00) replaces every later market row",
          cd[4][1] == ["london", "ny", "last"] and cd[5][1] == ["london", "ny", "halt", "pc"] and cd[6][1] == ["london", "ny", "last", "pc"], cd)
    rows = o["rows"]
    check("b8. accounts: the funded ATLAS row = 'ATLAS payout', gold, its profit as the balance (+$635 from $0, never $25,635), $715 to the payout; the bot's name follows names.js; an eval at target says so",
          rows[0]["name"] == "Hermes 50K" and rows[0]["go"] == "$1,435" and rows[0]["pct"] == 52 and rows[1] == {"name": "ATLAS payout", "gold": True, "bal": "+$635", "pct": 47, "go": "$715"}
          and rows[2]["pct"] == 0 and rows[2]["go"] == "$1,608" and rows[3]["go"] == "At target" and "25,635" not in json.dumps(rows), rows)
    pi = o["pill"]
    check("b8. armed pill: '5 armed' (mint), '4 of 5 armed' (amber), 'Bot down' (red), no report -> 'No report yet' (never a guessed count)",
          [x["text"] for x in pi] == ["5 armed", "4 of 5 armed", "Bot down", "No report yet"] and [x["lvl"] for x in pi] == ["ok", "warn", "bad", "wait"], pi)
    td = o["today"]
    check("b8. today's $: NinjaTrader's realized + open (100 - 15 = 85) like the money line, else the bot's record, else nothing; $0.00 / +$123.40 / −$1,500",
          td[:3] == [85, 3, None] and td[3:] == ["$0.00", "+$123.40", "−$1,500", "+$635"], td)
    nw = o["now"]
    check("b8. NOW card: 'All 5 armed and flat' + NQ in whole points; bot down -> the fix (START_BOT.bat: BOTS_BACK leaves a stopped bot unarmed); in a trade -> who and which side; no model -> waiting, nothing invented",
          nw[0]["title"] == "All 5 armed and flat" and "NQ 26,917" in nw[0]["sub"] and "START_BOT.bat" in nw[1]["sub"] and nw[1]["tone"] == "bad"
          and nw[2]["title"] == "In a trade · Zlarior long" and nw[3]["title"] == "Waiting for the PC report", nw)
    sl = o["slots"]
    check("b8. London row: today's London trade result when the data has it, 'Watched · no trade' only while the PC reports, 'No PC report yet' when it does not; 5 slots, one NOW",
          sl["traded"][0] == "london|is-past|Zlarior short · +$420 · target hit" and sl["quiet"][0] == "london|is-past|Watched · no trade"
          and sl["noreport"][0] == "london|is-past|No PC report yet" and len(sl["quiet"]) == 5 and sum("|is-now|" in x for x in sl["quiet"]) == 1 and sl["quiet"][2].startswith("now|"), sl)


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False, "node not found")
        return
    tmp = tempfile.mkdtemp(prefix="asc-home-")
    try:
        fc, ac = os.path.join(tmp, "fincore.mjs"), os.path.join(tmp, "actcore.mjs")
        shutil.copy(os.path.join(REN, "fincore.js"), fc)
        shutil.copy(os.path.join(REN, "actcore.js"), ac)
        paths = []
        for name, obj in (("truth", TRUTH), ("trades", TRADES), ("updates", UPDATES), ("hub", HUB), ("dec", DEC)):
            p = os.path.join(tmp, name + ".json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(obj, fh)
            paths.append(p)
        h = os.path.join(tmp, "harness.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "file://" + fc, "file://" + ac, *paths, str(NOW)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            check("b. node harness runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ov = o["ov"]
    check("b. money buckets: paid $700 (payouts), invested $120 (confirmed fees only, the $55.50 draft apart), cash lost to trading $0, sim $4,321 apart",
          ov["paid"] == 700 and ov["inv"]["total"] == 120 and ov["inv"]["drafts"] == 55.5 and ov["loss"] == 0 and ov["sim"] == 4321, ov)
    check("b. months: drafts never in 'out' (out = business costs + personal), the draft still listed on its month", o["monthsDraftNotInOut"] == 55.5, o["monthsDraftNotInOut"])
    check("b. tax reserve: 30% default of this year's business profit, $0 when the business is at a loss", ov["tax"]["pct"] == 30 and (ov["tax"]["usd"] == round(max(0, ov["yearOp"]) * 0.3, 2)), ov["tax"])
    f0 = o["f0"]
    check("b. Freedom with no plan: 'Enter your numbers', and the sim profit, the ESTIMATE and the agency forecasts listed as NOT counted",
          f0["verdict"] == "Enter your numbers" and any("sim" in x.lower() for x in f0["not"]) and any("fixture a month" in x for x in f0["not"]) and any("Mercury" in x for x in f0["not"]), f0)
    f1 = o["f1"]
    check("b. Freedom: need = max(job, essentials) / (1 - tax) + business costs (your subscriptions when you set none) = 3000 / 0.75 + 20 = $4,020",
          f1["need"] == 4020 and f1["biz"] == 20, f1)
    check("b. Freedom: only business income counts (the salary is not income that replaces the job); 5 parts that add up to the score; not ready",
          f1["top"] in ("MFFU payouts", "Mercury agency") and len(f1["parts"]) == 5 and abs(sum(p[1] for p in f1["parts"]) - f1["score"]) < 1 and f1["verdict"] != "Ready on the numbers", f1)
    check("b. Freedom ignores sim profit: $10M of open sim profit and no payout -> $0 real income, never 'Ready'",
          o["simIgnored"]["avg3"] == 0 and o["simIgnored"]["verdict"] != "Ready on the numbers", o["simIgnored"])
    check("b. bills: the next due date of each monthly bill / subscription", sorted(o["up"]) == ["Fixture rent", "Fixture sub"], o["up"])
    io = o["io"]
    check("b. export / import: round trip keeps every entry; a foreign or broken file is refused; bad rows (no date, negative $) are dropped",
          io["ok"] and io["n"] == 4 and io["refuse"] is False and io["bad"] is False and io["cleaned"] == 0, io)
    a = o["act"]
    blob = " ".join(a["titles"])
    check("b. activity: only LIVE trades (backtest $9,999 and paper $8,888 left out), each flagged sim, never an account id",
          sorted(a["trades"]) == [[-210, True], [640, True]] and "9,999" not in blob and "8,888" not in blob and "acctx25k" not in blob, a["trades"])
    check("b. activity: technical lines (site file freshness, fixed feed lines, account status) stay in diagnostics; the PC problem and the fix are in",
          "Site file not refreshed" not in blob and "Fixture account line" not in blob and "Fixture PC problem" in blob and "Fixed: fixture thing" in blob, a["titles"][:8])
    check("b. activity: payout, expense (confirmed + draft waiting), decision (open + answered), research, trades",
          set(a["kinds"]) >= {"payout", "expense", "decision", "research", "trade", "error", "fix"}, a["kinds"])
    check("b. activity filters: Mercury empty (nothing recorded), High = the payout / open decision / problem / live strategy, Waiting = the draft + the open decision",
          a["merc"] == 0 and set(a["high"]) <= {"payout", "decision", "error", "research"} and "payout" in a["high"] and a["waiting"] == ["decision", "expense"], a)
    check("b. wins: the payout and the winning live trade and the strategy that went live; never the losing trade",
          sorted(a["wins"]) == ["research", "trade"] or sorted(a["wins"]) == ["payout", "research", "trade"], a["wins"])


def browser():
    from playwright.sync_api import sync_playwright  # noqa: F401
    srv, origin = AK.serve(overrides={"/board/board.json": None, "/money/truth.json": json.dumps(TRUTH), "/trading/trades.json": json.dumps(TRADES), "/nq/updates.json": json.dumps(UPDATES),
                                      "/research/hub.json": json.dumps(HUB), "/business/decisions.json": json.dumps(DEC), "/home.json": None, "/nq/news_week.json": None})
    taps_js = """() => { const bad = []; for (const e of document.querySelectorAll('button, input:not([type=file]):not([type=checkbox]), select, summary, a[href]')) {
      if (e.closest('svg') || e.closest('.sr-only')) continue; const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      if (e.closest('details') && !e.closest('details').open && e.tagName !== 'SUMMARY') continue; if (e.closest('p, .t-cap')) continue;
      const r = e.getBoundingClientRect(); if (r.width && r.height && (r.height < 43.5 || r.width < 43.5)) bad.push((e.id || e.className || e.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
      return bad; }"""
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (375, 667)):
                for rel in PAGES:
                    ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h)
                    p.goto(f"{origin}/renaissance/{rel}", wait_until="load")
                    p.wait_for_timeout(2500)
                    pe = [x for x in errs if "Failed to load" not in x]
                    offs = [u for u in off if not u.startswith(FONTS)]
                    check(f"c. {rel} {w}x{h}: 0 page errors, no sideways scroll, only local requests (+ Google Fonts), taps >= 44 px",
                          not pe and AK.no_sideways(p) and not offs and not p.evaluate(taps_js), (pe[:3], offs[:3], p.evaluate(taps_js)[:5]))
                    if rel == "today.html" and w == 390:
                        r = p.evaluate("""() => { const t = (i) => document.getElementById(i).innerText; const cs = getComputedStyle(document.getElementById('mNet'));
                          const reds = [...document.querySelectorAll('main *')].filter((e) => { if (e.children.length) return false; const c = getComputedStyle(e).color.match(/\\d+/g) || [];
                            const fs = parseFloat(getComputedStyle(e).fontSize); return fs >= 18 && +c[0] > 180 && +c[1] < 140 && +c[2] < 140; }).map((e) => e.textContent.slice(0, 30));
                          return { paid: t('mPaid'), inv: t('mInv'), net: t('mNet'), wait: t('mOps'), sim: t('sTot'), simBox: document.querySelector('.simbox').innerText,
                            money: document.getElementById('money').innerText, wins: t('hWins'), act: t('hAct'), rec: t('hRec'),
                            merc: t('hMerc'), netColor: cs.color, reds, body: document.body.innerText }; }""")
                        check("c. Home money: $700 paid, $120 costs (confirmed), net +$580 (paid - costs), $55.50 waiting for your yes, cash lost to trading $0",
                              r["paid"] == "$700" and r["inv"] == "$120" and r["net"].endswith("$580") and r["wait"] == "$55.50" and "Trading losses (cash)\n$0" in r["money"], r)
                        check("c. Home: no big red number anywhere (no >= 18 px text in red), the sim profit only in its own box (+$4,321), never in the money section",
                              not r["reds"] and r["sim"] == "+$4,321" and "4,321" not in r["money"] and "not money" in r["simBox"].lower(), (r["reds"], r["sim"]))
                        check("c. Home: wins = the live winning trade (sim, not cash) + the strategy that went live; never the backtest $9,999 or paper $8,888",
                              "640" in r["wins"] and "not cash" in r["wins"] and "9,999" not in r["body"] and "8,888" not in r["body"] and "acctx25k" not in r["body"], r["wins"])
                        check("c. Home: JARVIS recommends the open decision's own recommendation (labeled estimate); Mercury says nothing real is recorded",
                              "YES: Fixture question" in r["rec"] and "estimate" in r["rec"] and "No real leads or clients" in r["merc"], (r["rec"], r["merc"]))
                    if rel == "today.html":
                        f = p.evaluate("""() => ({ slots: [...document.querySelectorAll('#h8Tl > li')].map((l) => l.className), acc: document.getElementById('h8Acc').innerText,
                          pill: document.getElementById('h8ArmT').textContent, today: document.getElementById('h8Today').textContent, need: document.getElementById('h8NeedN').textContent,
                          decide: document.querySelectorAll('#hDecide .rw').length, btn: document.querySelector('.h8-btns').getBoundingClientRect().bottom,
                          acct: document.querySelector('.h8-acc').getBoundingClientRect().bottom, tab: document.querySelector('.tabbar').getBoundingClientRect().top,
                          tl: document.getElementById('h8Tl').getBoundingClientRect().bottom, head: document.querySelector('.h8-head').getBoundingClientRect().bottom }) """)
                        """the timeline depends on the date: a fixed trading day (5 slots) and the evening before Christmas (NOW + one closed row)"""
                        tls = []
                        for when in ("2026-12-10T10:00:00-05:00", "2026-12-24T20:30:00-05:00"):
                            c2, p2, *_ = AK.page(br, origin, w=w, h=h)
                            p2.clock.set_fixed_time(when)
                            p2.goto(f"{origin}/renaissance/{rel}", wait_until="load")
                            p2.wait_for_timeout(1500)
                            tls.append(p2.evaluate("""() => [...document.querySelectorAll('#h8Tl > li')].filter((l) => l.offsetHeight).map((l) => ({ c: l.className, t: l.querySelector('.tx').innerText,
                              cut: [...l.querySelectorAll('.tx b, .tx span')].some((e) => e.scrollWidth > e.clientWidth + 1) }))"""))
                            if len(tls) == 1:   # the full 5-row day is the tight one: its layout is what must fit
                                f.update(p2.evaluate("""() => { const b = (q) => document.querySelector(q).getBoundingClientRect(); return { btn: b('.h8-btns').bottom, acct: b('.h8-acc').bottom,
                                  tab: b('.tabbar').top, tl: b('#h8Tl').bottom, head: b('.h8-head').bottom }; }"""))
                            c2.close()
                        f["slots"] = [x["c"] for x in tls[0]]
                        check(f"c. {w}x{h}: the evening before Christmas the plan is NOW + 'Market closed for Christmas, Reopens Sun 6:00 PM' (nqline.js's CME days), nothing cut off",
                              len(tls[1]) == 2 and "is-now" in tls[1][0]["c"] and tls[1][1]["t"].split("\n") == ["Market closed for Christmas", "Reopens Sun 6:00 PM"] and not any(x["cut"] for x in tls[1]), tls[1])
                        check(f"c. Home {w}x{h} first screen (no PC report in this fixture): 5 timeline slots with one NOW, the accounts say they are waiting (no $ invented), "
                              "the pill says 'No report yet', today's $ a dash, Needs you = the rows of Waiting on you, the parts in order without overlap"
                              + (", the two buttons above the tab bar" if h >= 844 else ""),
                              len(f["slots"]) == 5 and sum("is-now" in c for c in f["slots"]) == 1 and "Waiting for the PC report" in f["acc"] and "$" not in f["acc"]
                              and f["pill"] == "No report yet" and f["today"] == "—" and f["need"] == str(f["decide"]) and f["head"] <= f["tl"] - 300 and f["tl"] < f["acct"] < f["btn"]
                              and (f["btn"] <= f["tab"] or h < 844), f)
                    if rel == "money.html" and w == 390:
                        p.evaluate("() => { document.querySelectorAll('main details').forEach((d) => { d.open = true; }); }")
                        p.fill("#inLab", "fixture agency job"); p.select_option("#inSrc", "mercury"); p.fill("#inUsd", "1234")
                        p.click("#fIn button[type=submit]")
                        p.fill("#pJob", "2000"); p.fill("#pSav", "5000"); p.fill("#pEss", "1500"); p.fill("#pEm", "10000")
                        p.click("#fPlan button[type=submit]")
                        p.wait_for_timeout(300)
                        st = p.evaluate("() => { try { return JSON.parse(localStorage.getItem('ren.money.v1')); } catch (e) { return null; } }")
                        p.reload(wait_until="load"); p.wait_for_timeout(1500); p.evaluate("() => { document.querySelectorAll('details').forEach((d) => { d.open = true; }); }")
                        r = p.evaluate("""() => ({ list: document.getElementById('iList').innerText, src: document.getElementById('iSrc').innerText, score: document.getElementById('fScore').textContent,
                          not: document.getElementById('fNot').innerText, need: document.getElementById('fNeed').textContent, sim: document.getElementById('simT').textContent,
                          proj: document.getElementById('oProj').innerText, x: document.getElementById('xList').innerText })""")
                        check("c. money center: an income entry is saved on this phone (localStorage ren.money.v1) and shows after a reload, labeled 'entered by you'",
                              st and st.get("kind") == "olympus-money-entries" and len(st.get("income", [])) == 1 and "fixture agency job" in r["list"] and "entered by you" in r["list"], (st, r["list"][:200]))
                        check("c. money center: the payout from the money file listed apart from your entries; the draft expense says 'waiting for your yes, not counted'",
                              "MFFU payout $700" in r["list"] and "from the money file" in r["list"] and "waiting for your yes, not counted" in r["x"], (r["list"][:300], r["x"][:300]))
                        check("c. Freedom: a score with its need ($2,000 / 0.7 = $2,857), the sim profit + the ESTIMATE in 'Not counted'; estimates labeled on 'Actual vs projected'",
                              r["score"].isdigit() and "$2,857" in r["need"] and "sim" in r["not"].lower() and "fixture a month" in r["not"] and "ESTIMATE" in r["proj"], r)
                        dl = None
                        with p.expect_download(timeout=5000) as d:
                            p.click("#kExp")
                        dl = d.value
                        tmpd = tempfile.mkdtemp(prefix="asc-dl-")
                        try:
                            fp = os.path.join(tmpd, "x.json")
                            dl.save_as(fp)
                            with open(fp, encoding="utf-8") as fh:
                                exp = json.load(fh)
                        finally:
                            shutil.rmtree(tmpd, ignore_errors=True)
                        check("c. money center: Export gives the entries as a JSON file (kind olympus-money-entries)", exp.get("kind") == "olympus-money-entries" and len(exp.get("income", [])) == 1, list(exp)[:6])
                        p.evaluate("() => { document.querySelectorAll('details').forEach((d) => { d.open = true; }); }")
                        p.fill("#kTxt", '{"kind":"something-else"}'); p.click("#kImp"); p.wait_for_timeout(200)
                        check("c. money center: a foreign file is refused with a plain message, the entries stay",
                              "not an Olympus money export" in p.text_content("#kMsg") and "fixture agency job" in p.text_content("#iList"), p.text_content("#kMsg"))
                    if rel == "activity.html" and w == 390:
                        p.evaluate("() => [...document.querySelectorAll('[data-f=dept] button')].find((b) => b.dataset.v === 'mercury').click()")
                        p.wait_for_timeout(200)
                        merc = p.text_content("#aFeed")
                        p.evaluate("() => { [...document.querySelectorAll('[data-f=dept] button')].find((b) => b.dataset.v === 'all').click(); [...document.querySelectorAll('[data-f=status] button')].find((b) => b.dataset.v === 'waiting').click(); }")
                        p.wait_for_timeout(200)
                        wait = p.text_content("#aFeed")
                        check("c. Activity: Mercury filter says honestly that nothing is recorded; 'Waiting on you' shows the draft expense and the open decision only",
                              "No Mercury activity yet" in merc and "Fixture draft eval" in wait and "Fixture question" in wait and "Fixture PC problem" not in wait, (merc[:120], wait[:300]))
                        p.reload(wait_until="load"); p.wait_for_timeout(800)
                        check("c. Activity: the chosen filter is remembered on this phone",
                              p.evaluate("() => document.querySelector('[data-f=status] button[aria-pressed=true]').dataset.v") == "waiting")
                    ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    node_home8()
    browser()
    AK.finish()
