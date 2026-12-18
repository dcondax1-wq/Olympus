"""Trading "Two bots, two words" (day-trading2w 2026-12-10, the owner's pick: "I like two bots two words"): renaissance/trading.html +
twowords.js + twowords.css, the bots' live cards in ren-live.js (model.cards, model.yday).

    python -X utf8 -m tests.test_ren_trading            (about 1 min; no network: every request off the local port is aborted or mocked)

a. static: the page (data-ag-nonav, charset, viewport-fit=cover, base.css then twowords.css, names.js + ren-live.js + twowords.js, the shared
   5-tab bar with Trading current, the Summit mountain behind the first screen (owner's pick 6, 2026-12-13), Inter 200 for the word, every trading door under "Show me everything": Bots HQ,
   ../nq/, brains, market, order flow, payouts, the chart, the MFFU center, journal, oracle); no hard-coded $ amount; the module: text only
   (no innerHTML), no outside host, no hidden bot named; the CSS: the gray tokens, glass $ cards, gold #f1c14b + mint, text >= 12 px.
b. node (twowords.js on ren-live.js's model, the PC post laid over home.json by pc_feed.js, a fixed Thursday 11:35 ET): the five words and
   every Wait reason (no report, stale report with its age, bot down / off / silent, weekend, switched off, not armed, before 2 AM),
   In only with a position, Done after its trade or after 15:30 / its window, Ready only with the sweep AND the trap, Watch on a sweep;
   the levels in plain words; every sentence <= 80 characters with no jargon; the $ lines (LIT to pass + room, ATLAS from $0: profit, to the
   $1,350 first payout, room; missing = "—", never a made-up number); today / yesterday (Monday -> "Friday") / bots armed; other accounts.
   night-ydtruth: YESTERDAY = the PC's "yd" (the morning brief's total: NinjaTrader's balance change per account), never a sum of the "at"
   trade lists (they undercount); missing, another day or "trade list only" = "—"; some accounts from their list = "≈"; Monday -> Friday,
   after Christmas -> Thursday (the PC's own day, worked out today), after the 6 PM roll -> the day that just closed.
c. browser on a FIXTURE PC report (made-up numbers, the page clock fixed at Thu 11:35 ET): 390 x 844 and 375 x 667: 0 page errors, no sideways
   scroll, only local requests, 44 px taps, no text under 12 px, the words + $ + footer of the fixture, the first screen (both bots, the
   footer, "Show me everything") above the tab bar at 390 x 844; a 45-minute-old report says so (Wait); a down bot says so (Wait).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
check = AK.check
REN = os.path.join(WEB, "renaissance")
NY = ZoneInfo("America/New_York")
NOW = int(datetime(2026, 12, 10, 11, 35, tzinfo=NY).timestamp())        # a Thursday, 11:35 AM New York (inside LIT's 02:00-15:30 entries)
FIXED = datetime.fromtimestamp(NOW, tz=timezone.utc)                     # the page's clock in the browser part
YDAY = int(datetime(2026, 12, 9, 10, 40, tzinfo=NY).timestamp())        # Wednesday 10:40 AM: yesterday's trade exit
TOPIC = "fixture-trading2w-topic-5e6f7a8b"
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
JARGON = re.compile(r"cisd|inducement|\batr\b|displacement|liquidity|\bfvg\b|\bbos\b", re.I)


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    h, js, css, tab = read("trading.html"), read("twowords.js"), read("twowords.css"), read("_tabbar.html")
    check("a. trading.html: data-ag-nonav, charset, viewport-fit=cover, base.css then twowords.css?v=, names.js + ren-live.js (module) + twowords.js?v= (module), early draw",
          re.search(r"<html[^>]*data-ag-nonav", h) and '<meta charset="utf-8">' in h and "viewport-fit=cover" in h and "data-ren-early" in h
          and 0 < h.find('href="base.css"') < h.find('href="twowords.css?v=') and h.find('<script src="names.js">') < h.find('<script type="module" src="ren-live.js">')
          < h.find('<script type="module" src="twowords.js?v='))
    nav = tab[tab.index('<nav class="tabbar"'):tab.index("</nav>") + 6].replace('<a href="trading.html">', '<a href="trading.html" aria-current="page">')
    check("a. trading.html: the shared 6-tab bar (renaissance/_tabbar.html: + Data) unchanged, Trading the current tab", nav in h and h.count('aria-current="page"') == 1)
    check("a. trading.html: the two bots (data-tw lit / atlas: label, word, sentence, $ card), the Summit stage (the tall mountain, the wide one from 900 px), the footer (today / yesterday / bots), 'Show me everything' -> #more",
          all(x in h for x in ('data-tw="lit"', 'data-tw="atlas"', 'id="twLitName" data-bot-name', 'ATLAS · funded 25K', 'class="tw-stage"', 'class="tw-summit"', 'assets/olympus-peak-tall.jpg',
                               'media="(min-width: 900px)" srcset="assets/olympus-peak-wide.jpg"',
                               'id="twToday"', 'id="twYday"', 'id="twBots"', 'href="#more"', 'Show me everything', 'id="more"', 'id="twOthers"')))
    doors = ('href="bots.html"', 'href="../nq/"', 'href="../nq/brains.html"', 'href="../nq/market.html"', 'href="../nq/orderflow.html"', 'href="../nq/payouts.html"',
             'href="../nq/index.html#chartCard"', 'href="mffu.html"', 'href="../journal/"', 'href="../nq/live.html"', 'href="../nq/accounts.html"',
             'href="../nq/alerts.html"', 'href="../nq/pchealth.html"')
    check("a. trading.html: every trading door is under 'Show me everything' (Bots HQ, NQ live, brains, market, order flow, payouts, chart, MFFU center, journal, live trades, accounts, alerts, PC health); the retired oracle/ (Archived) is not offered",
          all(d in h[h.find('id="more"'):] for d in doors) and "../oracle/" not in h, [d for d in doors if d not in h[h.find('id="more"'):]] or "../oracle/")
    hm = h.replace("counts from $0", "")                                # the MFFU rule in the note ("ATLAS counts from $0"), not a number
    check("a. trading.html: no hard-coded money (no $ amount in the page; the numbers come from the live report)", not re.search(r"[−-]?\$\d", hm), re.findall(r"[−-]?\$\d[\d,.]*", hm)[:5])
    check("a. trading.html: Inter with the thin 200 weight (the word), the font onload written right", "family=Inter:wght@200;" in h and "onload=\"this.media='all'\"" in h)
    hosts = sorted(set(u for t in (js, css) for u in re.findall(r"https?://[^\s\"'`)<>]+", t)))
    check("a. twowords.js / css: text only (no innerHTML), no outside host, no hidden bot named, the pure parts exported",
          "innerHTML" not in js and not hosts and "blitz" not in (js + css + h).lower()
          and all(f"export function {f}(" in js for f in ("wordOf", "stepOfText", "levelsOf", "moneyOf", "footerOf", "othersOf", "prevDay", "ydayOf", "tradingDate"))
          and "export function dayOf(" not in js and not re.search(r"\bm\.at\b", js), hosts)
    sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", css)]
    check("a. twowords.css: the Summit look (#0f1012 page, #2a2d31 lines, the grayscale mountain, glass $ cards), gold #f1c14b accents (the step, the Trading tab) + mint #77db89 (to payout), no text under 12 px, no brown / olive",
          all(c in css for c in ("#0f1012", "#2a2d31", "#f1c14b", "#77db89", ".tw-summit img", "grayscale(1)", "backdrop-filter: blur(12px)", ".tw-money .cell")) and min(sizes) >= 12 and not re.search(r"#(8b5a2b|a0522d|6b8e23|808000|556b2f)", css, re.I), min(sizes))
    rl = read("ren-live.js")
    check("a. ren-live.js: the bots' live cards (model.cards from the live report first), the accounts' newest trades (model.at) and yesterday's $ (model.yday)",
          "out.cards = { lit: cardOf('lit'), atlas: cardOf('atlas') }" in rl and "out.at = " in rl and "out.yday = " in rl and "isObj(lb[k]) ? lb[k] : lite ? {} : obj(hb[k])" in rl)


# ------------------------------------------------------------------------------------------------ fixtures (made up, clearly not real)
LIT_WAIT = "Swept equal highs, NY 08:30 high by 0.62 ATR (ok), but no inducement swing was t"
ATLAS_WAIT = "SR: Waiting for a level of the day (yesterday's RTH high/low, overnight, Asia / L"


def fixture_lite(t=NOW - 120, **x):
    base = {"v": 1, "kind": "le-live", "lite": True, "t": t, "price": 26682.25, "day_pnl": 0,
            "pc": {"running": True, "position": False, "model_state": "LIT: watching for a sweep + inducement + CISD (entries until 15:30 ET)"},
            "pc_verdict": {"code": "TRADING", "label": "FIXTURE", "level": "good", "t": t},
            "reporter": {"t": t, "server": True, "nt": True, "market_open": True, "problems": []},
            "ar": {"lit": [1, 1], "atlas": [1, 1], "b25k_2": [1, 1], "rapid": [1, 1], "rapid2": [1, 1]},
            "nt": {"t": t, "a": [["1111", "mffu50k_eval", "F", 0, 51565, 0, 0], ["2222", "atlas", "F", 0, 635, 0, 0]]},
            "board": {"t": t, "data_t": t, "where": "pc",
                      "lit": {"id": "lit", "name": "Zlarior", "source": "PC bot", "badge": "LIVE", "balance": 51565, "floor": 50079, "room": 1486, "mll": 2000,
                              "to_target": 1435, "target_balance": 53000, "profit": 1565, "today_pnl": 0, "status": "open", "trades_today": 0, "max_day": 1,
                              "waiting": LIT_WAIT, "window": {"open": True, "text": "entry window open until 15:30 ET"}},
                      "atlas": {"id": "atlas", "name": "ATLAS", "source": "PC bot (account B)", "badge": "LIVE", "balance": 635, "start_balance": 0, "floor": -117,
                                "room": 752, "mll": 1000, "profit": 635, "today_pnl": 0, "status": "funded", "trades_today": 0, "max_day": 2,
                                "waiting": ATLAS_WAIT, "window": {"open": True, "text": "entry window open until 12:00 ET"}}},
            "yd": {"d": "2026-12-09", "f": "2026-12-10", "u": -1094, "n": 5, "s": "b"},   # night-ydtruth: the balances (made-up shape of the 12-09 day)
            "at": {"t": t, "a": [{"id": "mffu50k_eval", "tr": [[YDAY - 2100, YDAY, -1, 2, 26700, 26725, 26600, "STOP", -551.59, -1.0]]},
                                 {"id": "atlas", "tr": [[YDAY - 86400 * 2, YDAY - 86400 * 2 + 600, 1, 1, 26500, 26490, 26520, "TARGET", 80.0, 2.0]]}]},
            "mf": {"t": t, "a": [{"id": "b25k_2", "nm": "Zlarior 25K #2", "eq": [100, 444]}, {"id": "rapid", "nm": "Rapid EOD 25K", "eq": [50, 111]}]}}
    for k, v in x.items():
        base[k] = v
    return base


HARNESS = r"""
import { createRequire } from 'node:module';
const [rl, tw, feed, liteS, nowS] = process.argv.slice(2);
const R = await import(rl), T = await import(tw), F = createRequire(import.meta.url)(feed), now = +nowS, LITE = JSON.parse(liteS);
const ET = (y, mo, d, h, mi) => { // New York wall time -> epoch s (December: UTC-5)
  return Date.UTC(y, mo - 1, d, h + 5, mi) / 1000; };
const live = (lite, at) => { const t = at || now; return R.model({ home: F.overlayHome({}, lite, t), lite }, t); };
const o = {};
const ATLAS_W = LITE.board.atlas.waiting;
const M = live(LITE);
o.e2e = { lit: T.wordOf('lit', M, now), atlas: T.wordOf('atlas', M, now), litMoney: T.moneyOf('lit', M), atlasMoney: T.moneyOf('atlas', M),
  foot: T.footerOf(M, now), others: T.othersOf(M, 'Hermes'), top: T.topOf(M, now), age: T.ageOf(M, now), cards: M.cards };
const card = (k, c) => ({ ...LITE, board: { ...LITE.board, [k]: { ...LITE.board[k], ...c } } });
const W = (k, lite, t) => { const at = t || now; const w = T.wordOf(k, live(lite, at), at); return [w.word, w.line, w.why]; };
o.cases = {
  litReady: W('lit', card('lit', { waiting: 'Short setup forming: swept PDH (0.71 ATR, ok), inducement ok. Waiting for a str' })),
  litReady2: W('lit', card('lit', { waiting: 'Long setup forming: swept London low ok, inducement ok, displacement 0.91 ATR ok.' })),
  litLimit: W('lit', card('lit', { waiting: 'LONG limit armed at 21,050.25 until 11:45 ET: waiting for price to pull back to it' })),
  litTapped: W('lit', card('lit', { waiting: 'LIT: SHORT limit 21,050.25 tapped at 11:20, waiting for a 1m CISD (stop 21,080.0' })),
  litShallow: W('lit', card('lit', { waiting: 'Swept NY 08:30 high by 0.31 ATR (7.4 pts). LIT needs >= 0.5 ATR (12.0 pts): pri' })),
  litNoSweep: W('lit', card('lit', { waiting: 'Waiting for price to sweep a level by >= 0.5 ATR (= 12.0 pts). Nearest: PDH 21,1' })),
  litModelOnly: W('lit', card('lit', { waiting: '' })),
  litIn: W('lit', card('lit', { position: { side: 'short', qty: 2, entry_t: now - 900 } })),
  litInFlag: W('lit', { ...LITE, pc: { ...LITE.pc, position: true } }),
  litTraded: W('lit', card('lit', { trades_today: 1, today_pnl: 420 })),
  litDoneText: W('lit', card('lit', { waiting: 'Done for today: one trade a day (LONG TARGET +2.00R). Next chance tomorrow from' })),
  lit1540: W('lit', fixture(ET(2026, 12, 10, 15, 40)), ET(2026, 12, 10, 15, 40)),
  lit0100: W('lit', fixture(ET(2026, 12, 10, 1, 0), { waiting: 'Before 02:00 ET (no entries yet): Waiting for price to sweep a level by >= 0.5 AT' }), ET(2026, 12, 10, 1, 0)),
  lit0100Swept: W('lit', fixture(ET(2026, 12, 10, 1, 0), { waiting: 'Before 02:00 ET (no entries yet): Swept Asia high by 0.71 ATR (ok), but no induc' }), ET(2026, 12, 10, 1, 0)),
  litSat: W('lit', fixture(ET(2026, 12, 12, 11, 0)), ET(2026, 12, 12, 11, 0)),
  litStale: W('lit', fixture(now - 2700), now),
  litDown: W('lit', { ...LITE, pc_verdict: { code: 'DOWN', label: 'BOT DOWN', level: 'bad', t: now - 60 } }),
  litOff: W('lit', { ...LITE, pc_verdict: { code: 'OFF', label: 'BOT OFF', level: 'bad', t: now - 60 } }),
  litSilent: W('lit', fixture(now - 3 * 3600), now),
  litNone: (() => { const w = T.wordOf('lit', null, now); return [w.word, w.line, w.why]; })(),
  litNoModel: (() => { const w = T.wordOf('lit', R.model({}, now), now); return [w.word, w.line, w.why]; })(),
  atlasArmed: W('atlas', card('atlas', { waiting: 'MD: Armed (long): a level at 21,000.00 was swept at 10:05 ET (extreme 20,980.00)' })),
  atlasSignal: W('atlas', card('atlas', { waiting: 'SR: Signal (long): PDL swept and reclaimed on the 11:30 ET close; paper entry at' })),
  atlasToBeSwept: W('atlas', card('atlas', { waiting: "SR: Waiting for a LIT level (session high/low, PDH/PDL) to be swept by 0.5 ATR" })),
  atlasHoursOver: W('atlas', card('atlas', { waiting: 'All 2 members are outside their hours. Next: SR at Fri 09:30 ET.', window: { open: false, text: 'next entry window Fri 09:30-12:00 ET' } })),
  atlasLater: W('atlas', fixture(ET(2026, 12, 10, 7, 0), { window: { open: false, text: 'next entry window Thu 09:30-12:00 ET' } }, 'atlas'), ET(2026, 12, 10, 7, 0)),
  atlasOneOfTwo: W('atlas', card('atlas', { trades_today: 1, waiting: ATLAS_W })),
  atlasDoneText: W('atlas', card('atlas', { trades_today: 1, today_pnl: 80, waiting: 'SR: Done for today (1 trade a day): long 09:45 ET -> target +2.00R' })),
  atlasUnarmed: W('atlas', { ...LITE, ar: { ...LITE.ar, atlas: [1, 0] } }),
  atlasOffAr: W('atlas', { ...LITE, ar: { ...LITE.ar, atlas: [0, 0] } }),
  atlasNoCard: W('atlas', (() => { const L = JSON.parse(liteS); delete L.board.atlas; return L; })()),
};
function fixture(t, c, k) {
  const L = JSON.parse(liteS), d = t - (now - 120);
  for (const p of [L, L.pc_verdict, L.reporter, L.nt, L.board, L.at]) if (p && typeof p.t === 'number') p.t += d;
  L.board.data_t += d;
  if (c) Object.assign(L.board[k || 'lit'], c);
  return L;
}
/* the cloud copy's old line never wins over the live report: home.json says 'Swept PDH', the live card has no line, the PC's model state says no sweep */
const oldHome = { board: { lit: { ...LITE.board.lit, waiting: 'Swept PDH by 0.70 ATR (ok), but no inducement swing was taken' } } };
const noLine = JSON.parse(liteS); delete noLine.board.lit.waiting;   // the PC cut the line for size: the key is gone
const mOld = R.model({ home: F.overlayHome(oldHome, noLine, now), lite: noLine }, now);
o.oldCopy = [T.wordOf('lit', mOld, now).word, mOld.cards.lit.waiting];
/* no live report at all: the published board is read, with its age */
const mHome = R.model({ home: { board: { ...LITE.board }, live: { pc: { t: now - 300, running: true } } }, lite: null }, now);
o.homeOnly = [T.wordOf('lit', mHome, now).word, T.wordOf('atlas', mHome, now).word, mHome.cards.lit.waiting.slice(0, 20)];
/* the $ lines with no numbers / at target / payout ready */
o.money = { none: [T.moneyOf('lit', null), T.moneyOf('atlas', null)], target: T.moneyOf('lit', { lit: { toGo: 0, room: 900 } }), ready: T.moneyOf('atlas', { atlas: { profit: 1400, toGo: 0, room: 1000 } }),
  neg: T.moneyOf('atlas', { atlas: { profit: -120, toGo: 1470, room: 380 } }) };
/* yesterday: Monday reads Friday, Saturday reads Friday as 'Yesterday', after the 6 PM roll the day that just closed */
o.prev = { mon: T.prevDay(ET(2026, 12, 14, 10, 0)), sat: T.prevDay(ET(2026, 12, 12, 10, 0)), thu: T.prevDay(now), tue8pm: T.prevDay(ET(2026, 12, 15, 20, 0)),
  fri8pm: T.prevDay(ET(2026, 12, 11, 20, 0)), sun7pm: T.prevDay(ET(2026, 12, 13, 19, 0)), sun1pm: T.prevDay(ET(2026, 12, 13, 13, 0)) };
o.td = [T.tradingDate(ET(2026, 12, 15, 17, 59)), T.tradingDate(ET(2026, 12, 15, 18, 0)), T.tradingDate(ET(2026, 12, 12, 10, 0))];
/* night-ydtruth: YESTERDAY = the PC's "yd" (a tiny block in the PC report's core: every post), shown only for the right day */
const yd = (d, f, u, s, n) => ({ d, f, u, n: n == null ? 5 : n, s: s || 'b' });
const Y = (y, at) => { const t = at || now; const r = T.ydayOf(R.model({ lite: { ...LITE, yd: y }, home: {} }, t), t); return [r.label, r.text]; };
o.yd = {
  present: Y(LITE.yd),
  missing: T.footerOf(R.model({ lite: { ...LITE, yd: undefined }, home: {} }, now), now).yday,      // the "at" lists still carry a Wednesday trade: never summed
  oldPc: T.footerOf(R.model({ lite: (() => { const L = JSON.parse(liteS); delete L.yd; return L; })(), home: {} }, now), now),
  wrongDay: Y(yd('2026-12-08', '2026-12-09', -300)),                 // Tuesday's figure (the PC off since Wednesday 17:00) on Thursday
  futureDay: Y(yd('2026-12-10', '2026-12-11', 120)),                // a PC clock ahead: never today's session as yesterday
  mixed: Y(yd('2026-12-09', '2026-12-10', -1094, 'm', 6)),
  tradeOnly: Y(yd('2026-12-09', '2026-12-10', -672, 't', 2)),
  badSrc: Y(yd('2026-12-09', '2026-12-10', -1094, 'x')),
  noUsd: Y({ d: '2026-12-09', f: '2026-12-10', n: 5, s: 'b' }),
  mon: Y(yd('2026-12-11', '2026-12-14', 335), ET(2026, 12, 14, 10, 0)),
  monFriPost: Y(yd('2026-12-11', '2026-12-12', 335), ET(2026, 12, 14, 10, 0)),   // posted Friday 8 PM (the PC quiet all weekend): still Friday's day
  monStale: Y(yd('2026-12-10', '2026-12-11', -50), ET(2026, 12, 14, 10, 0)),     // posted Friday before the roll: Thursday's day
  sat: Y(yd('2026-12-11', '2026-12-12', 335), ET(2026, 12, 12, 10, 0)),
  xmas: Y(yd('2026-12-24', '2026-12-28', 120), ET(2026, 12, 28, 10, 0)),          // Fri 12-25 closed: the PC's day (Thursday), worked out today
  xmasNextDay: Y(yd('2026-12-24', '2026-12-28', 120), ET(2026, 12, 29, 10, 0)),   // the same post read Tuesday (the PC off since): '—'
  xmasNoFrom: Y({ d: '2026-12-24', u: 120, n: 5, s: 'b' }, ET(2026, 12, 28, 10, 0)),
  tue8pm: Y(yd('2026-12-15', '2026-12-16', -240), ET(2026, 12, 15, 20, 0)),       // after the roll: the day that just closed
  tue8pmOld: Y(yd('2026-12-14', '2026-12-15', 90), ET(2026, 12, 15, 20, 0)),      // the post from before the roll (Monday's): '—' until the next
  zero: Y(yd('2026-12-09', '2026-12-10', 0)),
  noModel: T.footerOf(null, now).yday,
};
o.levels = ['Swept NY 09:30-10 high, London 03-04 low: waiting for a run of candles', 'Swept PWL, NDOG by 0.8 ATR', 'Swept Premarket high, NY 1st hour low by 0.6', 'Swept weird_thing by 1.0 ATR']
  .map((t) => T.levelsOf(t));
/* every sentence any rule can say: short, plain */
o.lines = Object.values(o.cases).map((x) => x[1]).concat([o.e2e.lit.line, o.e2e.atlas.line]);
console.log(JSON.stringify(o));
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False)
        return
    tmp = tempfile.mkdtemp(prefix="ren-trading-")
    try:
        h = os.path.join(tmp, "h.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "file://" + os.path.join(REN, "ren-live.js"), "file://" + os.path.join(REN, "twowords.js"), os.path.join(WEB, "pc_feed.js"),
                            json.dumps(fixture_lite()), str(NOW)], capture_output=True, text=True, timeout=120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-1200:])
        return
    o = json.loads(r.stdout)
    e = o["e2e"]
    check("b. live report -> Zlarior 'Watch' (swept equal highs + the 8:30 high, no trap yet), step 2 of 5, in plain words",
          e["lit"]["word"] == "Watch" and e["lit"]["step"] == 2 and e["lit"]["line"] == "Took equal highs and the 8:30 AM high. Waiting for the trap.", e["lit"])
    check("b. live report -> ATLAS 'Wait' (its line waits for a level 'to be swept': no sweep yet), step 1", e["atlas"]["word"] == "Wait" and e["atlas"]["line"] == "Price hasn't reached a key level yet.", e["atlas"])
    check("b. $ lines: Zlarior $1,435 to pass · $1,486 room; ATLAS from $0 (MFFU's way): $635 profit · $715 to payout ($1,350 first payout) · $752 room",
          e["litMoney"] == [{"v": "$1,435", "k": "to pass"}, {"v": "$1,486", "k": "room"}]
          and e["atlasMoney"] == [{"v": "$635", "k": "profit"}, {"v": "$715", "k": "to payout"}, {"v": "$752", "k": "room"}] and "25,635" not in json.dumps(e), (e["litMoney"], e["atlasMoney"]))
    check("b. footer: today $0.00 (NinjaTrader's realized + open), yesterday −$1,094 (the PC's 'yd': balances, never the −$551.59 'at' list), bots '5 armed'; top: NQ 26,682 · 11:35 AM ET",
          e["foot"] == {"today": "$0.00", "yLabel": "Yesterday", "yday": "−$1,094", "bots": "5 armed", "lvl": "ok"} and e["top"] == {"px": "NQ 26,682", "clock": "11:35 AM ET"}
          and e["age"] == "PC report 2 min ago", (e["foot"], e["top"], e["age"]))
    check("b. other accounts: Zlarior 25K #2 (named by names.js) and the Rapid EOD 25K, $ to pass + since start",
          e["others"] == [{"name": "Hermes 25K #2", "go": "$1,056 to pass", "pl": "+$444 since start"}, {"name": "Rapid EOD 25K", "go": "$1,389 to pass", "pl": "+$111 since start"}], e["others"])
    c = o["cases"]
    check("b. Ready only with the sweep AND the trap: 'setup forming / inducement ok' (even cut at 80 characters), an armed or tapped limit",
          c["litReady"][:2] == ["Ready", "Took yesterday's high and the trap is set. Waiting for the turn."] and c["litReady2"][0] == "Ready"
          and c["litLimit"][:2] == ["Ready", "Its order is set. It fills if price comes back to it."] and c["litTapped"][:2] == ["Ready", "Price reached its order. Waiting for the turn to confirm."], c)
    check("b. Watch on a sweep that is not deep enough yet (says so); Wait with no sweep, or on the PC's model state 'watching for a sweep + ...' (never read as Ready)",
          c["litShallow"][:2] == ["Watch", "Poked through the 8:30 AM high. It needs a deeper push first."] and c["litNoSweep"][:2] == ["Wait", "Price hasn't reached a key level yet."]
          and c["litModelOnly"][0] == "Wait", c)
    check("b. In only with an open position (the card's, or the PC's own position flag): side + since when; Done after its one trade (today's $) or 'Done for today'",
          c["litIn"][:2] == ["In", "In a short trade since 11:20 AM. Its stop and target are set."] and c["litInFlag"][:2] == ["In", "In a trade. Its stop and target are set."]
          and c["litTraded"][:2] == ["Done", "Took its trade today: +$420. Flat until tomorrow."] and c["litDoneText"][0] == "Done", c)
    check("b. LIT's window: 15:40 = Done (entries closed 3:30 PM); 01:00 = Wait (entries start 2:00 AM), but a sweep before 2 AM is already Watch; Saturday = market closed",
          c["lit1540"][:2] == ["Done", "No setup today. Entries closed at 3:30 PM."] and c["lit0100"][:2] == ["Wait", "Entries start at 2:00 AM ET."]
          and c["lit0100Swept"][0] == "Watch" and c["litSat"][:2] == ["Wait", "Market closed for the weekend. Entries again Monday from 2:00 AM."], c)
    check("b. a report 45 min old = Wait 'No fresh PC report (45 min).'; bot down / off / silent 3 h = Wait with the reason; no report or no model = Wait, nothing invented",
          c["litStale"][:2] == ["Wait", "No fresh PC report (45 min)."] and c["litDown"][:2] == ["Wait", "The bot is down on the PC."]
          and c["litOff"][:2] == ["Wait", "The bot is switched off on the PC."] and c["litSilent"][:2] == ["Wait", "No word from the PC for 3 h."]
          and c["litNone"][:2] == ["Wait", "No PC report yet, so no word on this bot."] and c["litNoModel"][0] == "Wait", c)
    check("b. ATLAS: 'Armed (long)' = Ready (with the sweep time), a signal = Ready, 'to be swept' = Wait; window over for today = Done (next window), before it = Wait (next window today)",
          c["atlasArmed"][:2] == ["Ready", "Took a key level at 10:05 AM. Waiting for the turn."] and c["atlasSignal"][0] == "Ready" and c["atlasToBeSwept"][0] == "Wait"
          and c["atlasHoursOver"][:2] == ["Done", "No setup in its hours today. Next: Fri 9:30 AM."] and c["atlasLater"][:2] == ["Wait", "Outside its hours. Next window today 9:30 AM."], c)
    check("b. ATLAS: 1 of its 2 daily trades taken and still looking = not Done; 'Done for today' = Done with today's $; not armed / off = Wait (no orders); no card = Wait saying so",
          c["atlasOneOfTwo"][0] == "Wait" and c["atlasDoneText"][:2] == ["Done", "Took its trade today: +$80. Flat until tomorrow."]
          and c["atlasUnarmed"][:2] == ["Wait", "On but not armed, so it places no orders."] and c["atlasOffAr"][:2] == ["Wait", "Switched off on the PC, so it places no orders."]
          and c["atlasNoCard"][:2] == ["Wait", "The PC report has no line for this bot yet."], c)
    check("b. the cloud copy's old 'Swept PDH' line never beats the live report (no card line -> the PC's model state -> Wait); with no live report the published board is read",
          o["oldCopy"][0] == "Wait" and o["oldCopy"][1].startswith("LIT: watching") and o["homeOnly"] == ["Watch", "Wait", LIT_WAIT[:20]], (o["oldCopy"], o["homeOnly"]))
    m = o["money"]
    check("b. $ with no numbers = '—' (never a made-up number); LIT at target = 'Target reached'; ATLAS $1,400 = 'Payout ready'; a loss shows −$120",
          m["none"] == [[{"v": "—", "k": "to pass"}, {"v": "—", "k": "room"}], [{"v": "—", "k": "profit"}, {"v": "—", "k": "to payout"}, {"v": "—", "k": "room"}]]
          and m["target"][0] == {"v": "Target", "k": "reached"} and m["ready"][1] == {"v": "Payout", "k": "ready"} and m["neg"][0] == {"v": "−$120", "k": "profit"}, m)
    p = o["prev"]
    check("b. the day before: Monday reads 'Friday', Saturday reads 'Yesterday' (Friday), Thursday Wednesday; after the 6 PM roll the day that just "
          "closed (Tue 8 PM 'Tuesday', Fri 8 PM 'Friday', Sun 7 PM 'Friday'); trading date by the roll (17:59 Tue, 18:00 Wed, Sat = Sat)",
          p["mon"] == {"ymd": "2026-12-11", "label": "Friday"} and p["sat"] == {"ymd": "2026-12-11", "label": "Yesterday"} and p["thu"] == {"ymd": "2026-12-09", "label": "Yesterday"}
          and p["tue8pm"] == {"ymd": "2026-12-15", "label": "Tuesday"} and p["fri8pm"] == {"ymd": "2026-12-11", "label": "Friday"}
          and p["sun7pm"] == {"ymd": "2026-12-11", "label": "Friday"} and p["sun1pm"] == {"ymd": "2026-12-11", "label": "Friday"}
          and o["td"] == ["2026-12-15", "2026-12-16", "2026-12-12"], (p, o["td"]))
    y = o["yd"]
    check("b. night-ydtruth: yesterday = the PC's 'yd' (−$1,094 by the balances); missing (an old PC) = '—' though the 'at' lists hold a Wednesday "
          "trade (never summed: the undercount); no model = '—'", y["present"] == ["Yesterday", "−$1,094"] and y["missing"] == "—"
          and y["oldPc"]["yday"] == "—" and y["oldPc"]["yLabel"] == "Yesterday" and y["noModel"] == "—", y)
    check("b. ... for the wrong day = '—' (Tuesday's figure on Thursday, a PC clock ahead, Monday reading Thursday's figure posted Friday before the roll)",
          y["wrongDay"] == ["Yesterday", "—"] and y["futureDay"] == ["Yesterday", "—"] and y["monStale"] == ["Friday", "—"], y)
    check("b. ... 'trade list only' (no NinjaTrader day) = '—'; some accounts from their list = '≈−$1,094'; an unknown source / no $ = '—'; $0 day = '$0'",
          y["tradeOnly"] == ["Yesterday", "—"] and y["mixed"] == ["Yesterday", "≈−$1,094"] and y["badSrc"] == ["Yesterday", "—"]
          and y["noUsd"] == ["Yesterday", "—"] and y["zero"] == ["Yesterday", "$0"], y)
    check("b. ... Monday -> 'Friday' +$335 (also from a Friday-evening post, the PC quiet all weekend); Saturday -> 'Yesterday'; after Christmas "
          "Monday -> 'Thursday' (the PC's own day, worked out today; read Tuesday or with no 'f' = '—'); Tue 8 PM -> 'Tuesday' (the post from "
          "before the roll = '—')", y["mon"] == ["Friday", "+$335"] and y["monFriPost"] == ["Friday", "+$335"] and y["sat"] == ["Yesterday", "+$335"]
          and y["xmas"] == ["Thursday", "+$120"] and y["xmasNextDay"] == ["Yesterday", "—"] and y["xmasNoFrom"] == ["Friday", "—"]
          and y["tue8pm"] == ["Tuesday", "−$240"] and y["tue8pmOld"] == ["Tuesday", "—"], y)
    check("b. levels in plain words (times as AM / PM, PWL = last week's low, the gap, the first hour); an unknown level is left out ('a key level')",
          o["levels"] == ["the 9:30-10 AM high and the 3-4 AM low", "last week's low and the daily opening gap", "the premarket high and the first-hour low", ""], o["levels"])
    bad = [x for x in o["lines"] if len(x) > 80 or JARGON.search(x)]
    check("b. every sentence fits two lines (<= 80 characters) and has no jargon (no CISD / inducement / ATR / displacement)", not bad, bad)


# ------------------------------------------------------------------------------------------------ browser
def ndjson(lite):
    return json.dumps({"id": "x", "time": lite["t"], "event": "message", "topic": TOPIC, "message": json.dumps(lite)}) + "\n"


READ_JS = """() => { const q = (s) => document.querySelector(s), t = (s) => (q(s) || {}).textContent || '';
  const bot = (k) => ({ word: t(`[data-tw="${k}"] .tw-word`), step: t(`[data-tw="${k}"] .tw-step`), line: t(`[data-tw="${k}"] .tw-line`), money: t(`[data-tw="${k}"] .tw-money`).replace(/\\s+/g, ' ').trim() });
  const tab = q('.tabbar').getBoundingClientRect().top, go = q('.tw-go a').getBoundingClientRect(), foot = q('.tw-foot').getBoundingClientRect();
  const small = [...document.querySelectorAll('body *')].filter((e) => e.childNodes.length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && !e.closest('.sr-only'))
    .filter((e) => { const r = e.getBoundingClientRect(); return r.width && parseFloat(getComputedStyle(e).fontSize) < 12; }).map((e) => e.className || e.tagName);
  const ov = []; const L = [...document.querySelectorAll('.tw-word, .tw-line, .tw-money, .tw-meta, .tw-foot dd, .tw-hd span')];
  for (const e of L) { const g = document.createRange(); g.selectNodeContents(e); const r = g.getBoundingClientRect(); if (r.width && (r.right > innerWidth + 0.5 || r.left < -0.5)) ov.push(e.className || e.id); }
  return { lit: bot('lit'), atlas: bot('atlas'), today: t('#twToday'), ydayK: t('#twYdayK'), yday: t('#twYday'), bots: t('#twBots'), px: t('#twPx'), clock: t('#twClock'),
    age: t('#twAge'), others: [...document.querySelectorAll('#twOthers .tw-acc')].map((a) => a.textContent), name: t('#twLitName'),
    fold: { goBottom: Math.round(go.bottom), footTop: Math.round(foot.top), tab: Math.round(tab) }, small, ov,
    cur: (q('.tabbar a[aria-current="page"]') || {}).getAttribute ? q('.tabbar a[aria-current="page"]').getAttribute('href') : '' }; }"""


def browser():
    feed = json.dumps({"ntfy": "https://ntfy.sh", "topic": TOPIC})
    srv, origin = AK.serve(overrides={"/status_feed.json": feed, "/home.json": json.dumps({"v": 1}), "/money/truth.json": None})
    good, stale = ndjson(fixture_lite()), ndjson(fixture_lite(t=NOW - 2700, reporter={"t": NOW - 2700, "server": True, "nt": True, "market_open": True, "problems": []},
                                                             pc_verdict={"code": "TRADING", "label": "FIXTURE", "level": "good", "t": NOW - 2700}))
    down = ndjson(fixture_lite(pc_verdict={"code": "DOWN", "label": "BOT DOWN", "level": "bad", "t": NOW - 120}))
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (375, 667)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={TOPIC: good})
                p.clock.set_fixed_time(FIXED)
                p.goto(f"{origin}/renaissance/trading.html", wait_until="load")
                p.wait_for_function("!document.querySelector('[data-tw=\"lit\"]').classList.contains('is-loading')", timeout=25000)
                p.wait_for_timeout(500)
                r = p.evaluate(READ_JS)
                pe = [x for x in errs if "Failed to load" not in x]
                offs = [u for u in off if not u.startswith(FONTS)]
                taps = AK.taps(p)
                check(f"c. trading.html {w}x{h}: 0 page errors, no sideways scroll, nothing past the edge, only local requests (+ fonts, the mocked PC feed), 44 px taps, no text under 12 px (the tab labels too), Trading tab current",
                      not pe and AK.no_sideways(p) and not r["ov"] and not offs and not taps and not r["small"] and r["cur"] == "trading.html",
                      (pe[:3], r["ov"], offs[:3], taps[:5], r["small"][:5]))
                check(f"c. {w}: the fixture's words: Zlarior 'Watch.' 2 of 5 (took equal highs + the 8:30 AM high), ATLAS 'Wait.' 1 of 5",
                      r["lit"]["word"] == "Watch." and r["lit"]["step"] == "2 of 5" and r["lit"]["line"] == "Took equal highs and the 8:30 AM high. Waiting for the trap."
                      and r["atlas"]["word"] == "Wait." and r["atlas"]["step"] == "1 of 5" and r["name"] == "Zlarior", (r["lit"], r["atlas"]))
                check(f"c. {w}: the $ lines ($1,435 to pass · $1,486 room; $635 profit · $715 to payout · $752 room) and the footer ($0.00 / Yesterday −$1,094 / 5 armed), NQ 26,682 · 11:35 AM ET",
                      r["lit"]["money"] == "$1,435 to pass · $1,486 room" and r["atlas"]["money"] == "$635 profit · $715 to payout · $752 room"
                      and (r["today"], r["ydayK"], r["yday"], r["bots"]) == ("$0.00", "Yesterday", "−$1,094", "5 armed") and r["px"] == "NQ 26,682" and r["clock"] == "11:35 AM ET"
                      and r["age"] == "PC report 2 min ago" and len(r["others"]) == 2, r)
                if (w, h) == (390, 844):
                    check("c. 390 x 844: the first screen holds both bots, the footer and 'Show me everything' above the tab bar", r["fold"]["goBottom"] <= r["fold"]["tab"], r["fold"])
                    AK.shot(p, "trading2w_390")
                ctx.close()
            for name, body, want in (("stale", stale, "No fresh PC report (45 min)."), ("down", down, "The bot is down on the PC.")):
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={TOPIC: body})
                p.clock.set_fixed_time(FIXED)
                p.goto(f"{origin}/renaissance/trading.html", wait_until="load")
                p.wait_for_function("!document.querySelector('[data-tw=\"atlas\"]').classList.contains('is-loading')", timeout=25000)
                p.wait_for_timeout(300)
                r = p.evaluate(READ_JS)
                check(f"c. a {name} report: both bots say 'Wait.' with the reason ('{want}'), never an old word", r["lit"]["word"] == "Wait." and r["atlas"]["word"] == "Wait."
                      and r["lit"]["line"] == want and r["atlas"]["line"] == want and not [x for x in errs if "Failed to load" not in x], (r["lit"], r["atlas"]))
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    browser()
    AK.finish()
