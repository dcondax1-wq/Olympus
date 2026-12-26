"""PROJECT ASCEND 3.7 Bots HQ (renaissance/bots.html: one page per bot, "why now") and 3.8 MFFU center (renaissance/mffu.html: one page
per account + the fleet), day-ascend-bots 2026-12-09. Read-only toward trading: every line comes from what the bots already publish.

    python -X utf8 -m tests.test_ascend_bots            (about 1-2 min; no network: every request off the local port is aborted)

a. static: the two pages + hqcore / hqui / bots / mffu js + hq.css: no 'BLITZ', no account id, no 6+ digit account-like number, no outside
   host but Google Fonts, text only (no innerHTML), the links between them and from the Trading overview.
b. node (hqcore.js on FIXTURES, a fixed clock): the slug map (rapid3 never bought -> hidden), ATLAS sim-funded from $0, floors from the PC
   card or from the closes ("about"), the "why now" cases (down / not armed / in a trade / done / waiting / Rapid funded + Tier-1 news /
   no report), stats / P&L / frequency from LIVE trades only (backtest, BLITZ, rapid3 left out), missed trades, fill audit, payout checks,
   fees matched per account, exposure, keep-alive clocks, the Monte Carlo (deterministic, ESTIMATE inputs from real trades).
b2. the plan RULES in hqcore.js = research/lit/mffu_rules.json limits = business/mffucenter.js RULES.
b3. privacy: tools/live_trades + tools/trading_export never put an internal slot id (acctb25k_...) or "Account <id>" in trading/trades.json.
c. browser on FIXTURES (the PC post mocked): bots.html x 3 bots and mffu.html (fleet + accounts) at 390 and 375 wide: 0 page errors,
   no sideways scroll, only local requests, 44 px taps, the key lines, a PC that is down, no PC report at all.
"""
from __future__ import annotations

import html as htmllib
import calendar
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = AK.WEB
check = AK.check
REN = os.path.join(WEB, "renaissance")
PAGES = ["bots.html", "mffu.html"]
MINE = PAGES + ["hqcore.js", "hqui.js", "bots.js", "mffu.js", "hq.css"]
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
SVGNS = "http://www.w3.org/2000/svg"
TOPIC = "olympus-nq-status-dec434bd8a54f135/json"
NY = ZoneInfo("America/New_York")


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    for rel in MINE:
        t = read(rel)
        if rel == "hqcore.js":   # the id -> slug READING map and the 2^32 of the seeded random are the only places allowed to hold such text
            t = re.sub(r"const SLUG = \{.*?\};", "", t, flags=re.S).replace("4294967296", "")
        hosts = sorted(set(u for u in re.findall(r"https?://[^\s\"'`)<>]+", t) if not u.startswith(FONTS) and u != SVGNS))
        check(f"a. {rel}: no 'BLITZ', no account id (acct..., sim1xx), no 6+ digit account-like number (round ms timers aside), no outside host but Google Fonts, no innerHTML",
              "BLITZ" not in t and not re.search(r"acct[a-z_]*\d|\bsim ?1\d\d\b", t, re.I) and not re.search(r"(?<![\w.#-])(?!\d*000(?!\d))\d{6,}(?![\w-])", t)
              and not hosts and "innerHTML" not in t, hosts[:4])
    for rel in PAGES:
        h = read(rel)
        check(f"a. {rel}: data-ag-nonav, charset, viewport-fit=cover, base + galaxy + hq css, pc_feed + hqcore + hqui before the page script, the 6-tab bar (+ Data)",
              re.search(r"<html[^>]*data-ag-nonav", h) and '<meta charset="utf-8">' in h and "viewport-fit=cover" in h
              and h.find("base.css") < h.find("galaxy.css") < h.find("hq.css") and 0 < h.find('<script src="../pc_feed.js') < h.find('<script src="hqcore.js"') < h.find('<script src="hqui.js"')
              < h.find('<script src="' + rel.replace(".html", ".js") + '"') and h.count('<li><a href="') == 6)
    b, m, tr = read("bots.html"), read("mffu.html"), read("trading.html")
    check("a. bots.html: the why card + the six sections (status, risk, stats, execution, missed, trades) and the link to the MFFU center",
          all(x in b for x in ('id="whyH"', 'id="whyS"', 'id="whySrc"', 'id="bStatus"', 'id="bRisk"', 'id="bStats"', 'id="bExec"', 'id="bMissed"', 'id="bTrades"', 'href="mffu.html"')))
    check("a. mffu.html: the tabs and the two columns", all(x in m for x in ('id="mTabs"', 'id="colA"', 'id="colB"')))
    # the Emergency card (12-26): hub/manual.html sends everybody Home now, so its steps live here, word for word. Left out: 9 (add an
    # account, that is no emergency and it types the arming phrase) and the two command lines with a Copy button; 7 names this page, not ZEUS
    man = read("../hub/manual.html")
    words = lambda t: re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", "", t))).strip().replace("http://", "")
    old = [words(x) for n in (1, 2, 3, 4, 5, 6, 7, 8, 10) for x in re.findall(r"<li>(.*?)</li>|<p class=\"mn-calm\">(.*?)</p>|<summary><span class=\"n\">\d+</span><b>(.*?)</b>",
           re.search(r'<details id="sos-%d">.*?</details>' % n, man, re.S).group(0), re.S) for x in x if x]
    em = re.search(r'<details class="card blk fold span" id="emergency">.*?<!-- /emergency -->', m, re.S)
    has = words(em.group(0)) if em else ""
    lost = [x for x in old if x.replace("Look at the top of ZEUS: \"PC reported X min ago\".", "Look at the top of this page: how long ago the PC reported.").replace("see card 1", "see step 1").replace("(card 8)", "(step 8)") not in has]
    check("a. mffu.html: the Emergency card holds every step of the owner manual's card, word for word", len(old) > 30 and not lost, lost[:3])
    check("a. mffu.html: the Emergency card adds nothing about arming, and #emergency opens it", em and not re.search(r"I ACCEPT|START_BOT|type your phrase", em.group(0)) and "#emergency" in m)
    check("a. trading.html: the subnav and the section heads lead to Bots HQ and the MFFU center",
          tr.count('href="bots.html"') >= 2 and tr.count('href="mffu.html"') >= 2)
    core = read("hqcore.js")
    check("a. hqcore.js: rapid3 (Rapid EOD 50K, never bought) and BLITZ hidden; the owner's prices ($91.80 / $63 / $97.20); first payout $250 at $1,350, max $1,000 at $2,100",
          "NOT_BOUGHT = new Set(['rapid3'])" in core and "blitz" not in core.lower() and "hidden_bots" in core and "SHOWN_BOTS" in core and "price: 91.8" in core and "price: 63" in core and "price: 97.2" in core
          and "builder25k: { at: 1350, ask: 250 }" in core and "builder25k: { at: 2100, ask: 1000 }" in core)


# ------------------------------------------------------------------------------------------------ fixtures (made up, clearly not real)
def et_day(t, plus_days=0):
    return (datetime.fromtimestamp(t, NY).date() + timedelta(days=plus_days)).isoformat()


def trading_day(t):
    return et_day(t + 6 * 3600)


def fixtures(now):
    """A PC post (le-live lite), trades.json, week_review, news, money and replay, all relative to `now`."""
    d = 86400
    t1, t2, t3, t4 = now - 5400, now - 2 * d, now - 6 * d, now - 14 * d
    at = lambda t, side, q, e, s, tg, k, usd, r: [t, t + 1800, side, q, e, s, tg, k, usd, r]   # noqa: E731
    lite = {
        "v": 1, "kind": "le-live", "lite": 1, "t": now, "ext_t": now, "model_state": "Fixture model state: waiting for a sweep of the fixture level.",
        "pc_verdict": {"code": "TRADING", "label": "FIXTURE TRADING", "level": "good", "reason": "fixture reason", "t": now},
        "reporter": {"t": now, "server": True, "nt": True, "market_open": True},
        "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1], "rapid2": [1, 1], "rapid3": [1, 1], "b25k_2": [1, 1]},
        "nt": {"t": now, "a": [["F1", "mffu50k_eval", "F", 0, 51234, 0, None], ["F2", "atlas", "F", 0, 777, 0, None], ["F3", "b25k_2", "F", 0, 25444, 0, None],
                               ["F4", "rapid", "F", 0, 25111, 0, None], ["F5", "rapid2", "F", 0, 24950, 0, None], ["F6", None, "F", 0, None, 0, None]]},
        "mf": {"t": now, "a": [
            {"id": "mffu50k_eval", "nm": "Zlarior 50K", "sd": et_day(now, -40), "td": 9, "lt": et_day(now), "bd": [et_day(t4), 300], "wd": [et_day(t3), -100], "eq": [900, 1100, 1234], "n": 5, "w": 2, "pf": 1.5, "ct": 2},
            {"id": "b25k_2", "nm": "Zlarior 25K #2", "sd": et_day(now, -20), "td": 4, "lt": et_day(now), "bd": [et_day(t1), 150], "wd": [et_day(now, -15), -50], "eq": [100, 300, 250, 444], "n": 2},
            {"id": "atlas", "nm": "ATLAS 25K", "sd": et_day(now, -30), "td": 3, "lt": et_day(now, -1), "eq": [500, 777], "n": 2,
             "f": {"cp": 777, "bd": 500, "cd": 3, "ef": et_day(now, -10), "pn": 0, "mr": 1000, "st": "w", "ft": et_day(now, -12), "pt": 0, "fm": 1}},
            {"id": "rapid", "nm": "Rapid EOD 25K", "sd": et_day(now, -15), "td": 2, "lt": et_day(t2), "eq": [50, 111], "n": 1},
            {"id": "rapid2", "nm": "Rapid EOD 25K #2", "sd": et_day(now, -5), "td": 1, "lt": et_day(now, -3), "eq": [-50], "n": 1},
            {"id": "rapid3", "nm": "Rapid EOD 50K", "sd": et_day(now, -2), "td": 1, "eq": [10], "n": 1}]},
        "at": {"t": now, "a": [
            {"id": "mffu50k_eval", "tr": [at(t1, 1, 2, 20000, 19975, 20075, "TARGET", 300.0, 3.0), at(t2, 1, 2, 20100, 20075, 20175, "STOP", -100.0, -1.0),
                                          at(t3, -1, 2, 20200, 20225, 20125, "STOP", -100.0, -1.0), at(t4, 1, 2, 20300, 20275, 20375, "TARGET", 300.0, 3.0)]},
            {"id": "b25k_2", "tr": [at(t1, 1, 1, 20000, 19975, 20075, "TARGET", 150.0, 3.0)]},
            {"id": "atlas", "tr": [at(now - 1 * d, 1, 1, 20500, 20470, 20600, "TARGET", 200.0, 3.3), at(now - 5 * d, -1, 1, 20600, 20630, 20500, "STOP", -60.0, -1.0)]},
            {"id": "rapid", "tr": [at(t2, 1, 1, 20100, 20075, 20175, "TARGET", 100.0, 2.0)]},
            {"id": "rapid3", "tr": [at(t2, 1, 1, 20100, 20075, 20175, "TARGET", 5555.0, 2.0)]}]},
        "k7": {"a": [{"id": "rapid3", "nm": "Rapid EOD 50K", "dl": et_day(now), "hard": et_day(now, 1), "on": True, "lvl": "bad", "left": 1},
                     {"id": "atlas", "nm": "ATLAS 25K funded", "lf": et_day(now, -5), "dl": et_day(now, 1), "hard": et_day(now, 2), "act": et_day(now, 1), "on": True, "lvl": "warn", "left": 2},
                     {"id": "b25k_2", "nm": "Zlarior 25K #2", "lf": et_day(now), "dl": et_day(now, 6), "hard": et_day(now, 7), "act": et_day(now, 6), "on": True, "lvl": "ok", "left": 6},
                     {"id": "mffu50k_eval", "nm": "Zlarior 50K", "lf": et_day(now), "dl": et_day(now, 6), "hard": et_day(now, 7), "act": et_day(now, 6), "on": True, "lvl": "ok", "left": 6}]},
        "life": {"acc": {"atlas": {"label": "ATLAS 25K", "stage": "funded", "since": now - 30 * d, "bal": 25777}, "lit": {"label": "Zlarior 50K", "stage": "eval", "since": now - 40 * d, "bal": 51234},
                         "rapid": {"label": "Rapid EOD 25K", "stage": "eval", "since": now - 15 * d, "bal": 25111}, "rapid2": {"label": "Rapid EOD 25K (#2)", "stage": "eval", "since": now - 5 * d, "bal": 24950},
                         "rapid3": {"label": "Rapid EOD 50K (#3)", "stage": "eval", "since": now - 2 * d, "bal": 50000}, "x:b25k_2": {"label": "Zlarior Builder 25K #2", "stage": "eval", "since": now - 20 * d, "bal": 25444}}},
        "fq": {"t": now, "ex": {"fr": et_day(now, -30), "to": et_day(now), "n": 3, "sl": -0.5, "ex": 0, "mi": 1, "mo": 1, "mu": -123.4, "xt": 0, "xu": 0, "la": 3, "sp": 0,
                                "m": [[et_day(now)[:7], 3, -0.5, 0, 1, -123.4]]}},
        "rd": {"s": "warn", "b": "Fixture roll note: the contract rolls tomorrow", "f": "Fixture fix line."},
        "ck": {"need": {"t": "Fixture to-do on the PC."}},
        "bzl": {"x": "BLITZ fixture line", "n": 1},
        "board": {"v": 1, "kind": "le-board", "t": now,
                  "lit": {"balance": 51234, "floor": 49300, "room": 1934, "mll": 2000, "dll": 1000, "dll_used": 0, "today_pnl": 0, "trades_today": 0, "max_day": 1, "status": "open",
                          "window": {"open": False, "text": "next entry window Thu 02:00-15:30 ET"}, "waiting": "Fixture waiting: no sweep of the fixture level yet"},
                  "atlas": {"balance": 25777, "floor": 25010, "room": 767, "mll": 1000, "dll": 600, "dll_used": 0, "today_pnl": 0, "trades_today": 0, "max_day": 2, "status": "funded",
                            "window": {"open": False, "text": "next ATLAS window Thu 09:30-11:00 ET"}, "waiting": "Fixture ATLAS waiting line"}},
    }
    bt = []
    day0 = datetime(2026, 1, 5, 15, 0, tzinfo=ZoneInfo("UTC"))
    for i in range(30):   # Mon / Wed / Fri over 10 weeks; 12 wins of 2.5 R, 18 losses of -1 R (fixture backtest, costs "in")
        dt = day0 + timedelta(days=(i // 3) * 7 + (i % 3) * 2)
        for bot in ("LIT", "ATLAS"):
            r = 2.5 if i % 5 in (0, 2) else -1.0
            bt.append({"src": "backtest", "bot": bot, "day": dt.date().isoformat(), "t": int(dt.timestamp()), "r": r, "usd": r * 100})
    h1, h2 = now - 19 * d, now - 15 * d
    trades = {"upto": {"live": et_day(now, -1)}, "lit_ref": {"h1": {"from": "2026-01-02", "to": "2026-06-30", "per_week": 2.4, "pf": 1.6, "win_pct": 38, "per_month": 900, "max_dd": -1500, "trades": 60}},
              "trades": bt + [
                  {"src": "live", "ak": "z50k", "an": "Zlarior 50K", "bot": "LIT", "day": trading_day(h1), "t": h1, "xt": h1 + 900, "side": "LONG", "q": 2, "e": 20400, "s": 20375, "tg": 20475, "k": "STOP", "usd": -100.0, "r": -1.0, "risk": 100},
                  {"src": "live", "ak": "acctb25k_2x", "an": "Account acctb25k_2x", "bot": "LIT", "day": trading_day(h2), "t": h2, "xt": h2 + 900, "side": "SHORT", "q": 1, "e": 20500, "s": 20525, "tg": 20425, "k": "STOP", "usd": -50.0, "r": -1.0, "risk": 50},
                  {"src": "live", "ak": "z50k", "an": "Zlarior 50K", "bot": "BLITZ", "day": trading_day(h2), "t": h2 + 7200, "xt": h2 + 9000, "side": "LONG", "q": 1, "k": "TARGET", "usd": 6262.0},
                  {"src": "live", "ak": "rapid3", "an": "Rapid EOD 50K", "bot": "LIT", "day": trading_day(h2), "t": h2 + 3600, "xt": h2 + 5400, "side": "LONG", "q": 1, "k": "TARGET", "usd": 5555.0},
                  {"src": "backtest", "bot": "LIT", "day": trading_day(t1), "t": t1 + 60, "r": None, "usd": 9999.0}]}
    review = {"built_t": now - 30 * 3600, "weeks": [{"current": True, "label": "Fixture week", "twin": [
        {"id": "lit", "expected": 3, "matched": 2, "missed": 1, "missed_usd": -111.1, "verdict": "Fixture verdict: one missed",
         "rows": [{"status": "missed", "day": et_day(now, -2), "hm": "09:40", "side": "long", "twin_usd": -111.1, "text": "Fixture missed row: the order never reached NinjaTrader"},
                  {"status": "matched", "day": et_day(now, -1), "hm": "10:10", "side": "short", "twin_usd": 50, "text": "fixture matched"}]},
        {"id": "atlas", "expected": 1, "matched": 1, "missed": 0, "missed_usd": 0, "verdict": "Fixture ATLAS fine", "rows": []}],
        "rejected": {"replay_n": 4, "why": [{"why": "fixture filter", "n": 2, "would": -1.0}]}}]}
    news = {"events": [{"date": et_day(now), "time": "23:59", "impact": "high", "title": "Fixture CPI (fixture)"}]}
    money = {"v": 1, "kind": "olympus-money-truth", "built": now - 600,
             "spent": {"state": "ok", "total": 91.8, "confirmed_total": 91.8, "items": [{"date": et_day(now, -50), "what": "Builder 50K eval (fixture)", "usd": 91.8, "status": "confirmed"}],
                       "draft_total": 140.2, "drafts": [{"date": et_day(now, -30), "what": "ATLAS 25K eval (fixture)", "usd": 43.0}, {"date": et_day(now, -5), "what": "Rapid EOD 25K #2 eval (fixture)", "usd": 97.2}]},
             "realized": {"state": "ok", "total": 0, "n": 0, "items": []}}
    replay = {"days": [{"day": trading_day(t2)}, {"day": trading_day(t1)}]}
    return lite, trades, review, news, money, replay


NODE_NOW = calendar.timegm((2026, 12, 9, 15, 0, 0))   # Wed 2026-12-09 10:00 AM ET

HARNESS = r"""
const H = require(process.argv[2]); const fs = require('fs');
const J = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const [lite, trades, review, news, money, replay] = ['lite', 'trades', 'review', 'news', 'money', 'replay'].map((k) => J(process.argv[3] + '/' + k + '.json'));
const now = Number(process.argv[4]), out = {};
const C = (L, extra) => H.context({ lite: L, trades, review, news, money, replay, ...(extra || {}) }, now);
const ctx = C(lite);
const cp = () => JSON.parse(JSON.stringify(lite));
out.slugOf = ['mffu50k_eval', 'lit', 'b25k_2', 'x:b25k_2', 'acctb25k_2x', 'atlas', 'rapid', 'rapid2', 'rapid3', 'nope'].map((x) => H.slugOf(x));
out.accts = ctx.accounts.map((a) => ({ slug: a.slug, name: a.name, stage: a.stage, profit: a.profit, fromZero: a.fromZero, mffu: a.mffuBalance, toGo: a.toGo, room: a.room, roomSrc: a.roomSrc, armed: a.armed }));
out.feed = { state: ctx.feed.state, text: ctx.feed.text };
const why = (L, k, extra) => { const w = H.botView(k, C(L, extra)).why; return [w.tone, w.head, w.sub]; };
const down = cp(); down.pc_verdict.code = 'DOWN'; down.pc_verdict.reason = 'fixture bot down';
const off = cp(); off.ar.lit = [1, 0]; off.ar.b25k_2 = [1, 0];
const tr = cp(); tr.nt.a[0][2] = 'L2'; tr.nt.a[0][3] = 45;
const done = cp(); done.board.lit.trades_today = 1;
const rf = cp(); rf.life.acc.rapid.stage = 'funded';
const old = cp(); old.t = now - 3 * 3600; old.reporter.t = now - 3 * 3600;
out.why = { wait: why(lite, 'lit'), down: why(down, 'lit'), off: why(off, 'lit'), trade: why(tr, 'lit'), done: why(done, 'lit'), rapid: why(lite, 'rapid'),
            rapidNews: why(rf, 'rapid'), none: why(null, 'lit'), old: why(old, 'lit'), atlas: why(lite, 'atlas') };
const L = H.botView('lit', ctx), A = H.botView('atlas', ctx), R = H.botView('rapid', ctx);
out.lit = { stats: L.stats, pnl: L.pnl, freq: L.freq, missed: L.missed, audit: L.execution.audit, health: L.health.map((h) => [h.k, h.ok]),
            tradeText: L.trades.map((t) => [t.slug, t.usd, t.why]).slice(0, 8), last: L.last && [L.last.slug, L.last.usd], ref: L.ref, replay: [...L.replayDays],
            lastSignal: L.status.lastSignal, win: L.status.win, nTrades: L.trades.length };
out.atlas = { audit: A.execution.audit, missed: A.missed.missedN, n: A.trades.length, stats: { n: A.stats.n, net: A.stats.net } };
out.rapid = { accts: R.accounts.map((a) => a.slug), n: R.trades.length };
out.allSlugs = [...new Set(ctx.trades.map((t) => t.slug))].sort();
out.allUsd = ctx.trades.map((t) => t.usd);
const v = H.mffuView('atlas', ctx), z = H.mffuView('z50k', ctx), z2 = H.mffuView('z25k2', ctx), r2 = H.mffuView('rapid2', ctx);
out.atlasPay = { text: v.payout.text, need: v.payout.need.map((x) => [x.k, x.ok]), plan: v.payout.plan, left: v.payout.left };
out.zPay = { text: z.payout.text, need: z.payout.need.map((x) => [x.k, x.ok]) };
out.fees = { z50k: z.fees.items.map((x) => [x.usd, x.state]), atlas: v.fees.items.map((x) => [x.usd, x.state]), z25k2: z2.fees.items.length, rapid2: r2.fees.items.map((x) => [x.usd, x.state]) };
out.hist = v.history.map((x) => x.what);
const mc1 = H.mffuView('z50k', ctx).mc, mc2 = H.mffuView('z50k', ctx).mc;
out.mc = { ok: mc1.ok, same: JSON.stringify(mc1) === JSON.stringify(mc2), sum: mc1.pass + mc1.fail + mc1.open, median: mc1.median, src: mc1.inputs.src, risk: mc1.inputs.risk, riskSrc: mc1.inputs.riskSrc, perDay: mc1.inputs.perDay, goal: mc1.goal, why: mc1.why };
out.mcAtlas = { ok: v.mc.ok, goal: v.mc.goal, src: v.mc.inputs.src };
out.mcNone = H.mc({ rs: [1, 2], riskUsd: 100, perDay: 0.5, toGo: 100, room: 100 });
out.fleet = H.fleetMffu(ctx);
out.fleet.exposure = { shared: out.fleet.exposure.shared, maxAccts: out.fleet.exposure.maxAccts, known: out.fleet.exposure.known, signals: out.fleet.exposure.signals };
out.clocks = H.clocks(ctx.accounts, now).map((c) => [c.slug, c.daysLeft, c.lvl]);
H.hide(['blitz']);   // the owner's switch, as a page gets it (window.OLY_HIDDEN / a "hidden_bots" stamp / hqui's last list)
out.clean = H.clean('Sim101 acctb25k_2x on 123456 ok. BLITZ took a fixture trade. Fine line.');
out.ampm = H.ampm('next entry window Thu 02:00-15:30 ET');
out.noFeed = { accts: C(null).accounts.length, feed: C(null).feed.state, view: H.botView('lit', C(null)).why.head };
H.hide([]);          // the switch emptied: the sentence comes back (BLITZ shown again with one switch)
out.cleanShown = H.clean('BLITZ took a fixture trade. Fine line.');
console.log(JSON.stringify(out));
"""


def write_fixtures(tmp, now):
    for name, obj in zip(("lite", "trades", "review", "news", "money", "replay"), fixtures(now)):
        with open(os.path.join(tmp, name + ".json"), "w", encoding="utf-8") as fh:
            json.dump(obj, fh)


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False, "node not found")
        return
    tmp = tempfile.mkdtemp(prefix="asc-bots-")
    try:
        write_fixtures(tmp, NODE_NOW)
        h = os.path.join(tmp, "harness.js")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, os.path.join(REN, "hqcore.js"), tmp, str(NODE_NOW)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            check("b. node harness runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("b. slug map: mffu50k_eval / lit -> z50k, b25k_2 / x:b25k_2 / acctb25k_2x -> z25k2, atlas, rapid -> rapid1, rapid2, rapid3 kept apart, an unknown id -> nothing",
          o["slugOf"] == ["z50k", "z50k", "z25k2", "z25k2", "z25k2", "atlas", "rapid1", "rapid2", "rapid3", None], o["slugOf"])
    A = {a["slug"]: a for a in o["accts"]}
    check("b. accounts: the five bought ones in order (rapid3, never bought, hidden; the NinjaTrader row with no account ignored)",
          [a["slug"] for a in o["accts"]] == ["z50k", "z25k2", "atlas", "rapid1", "rapid2"], list(A))
    at = A["atlas"]
    check("b. ATLAS sim funded counts from $0 like MFFU: NinjaTrader 777 -> profit $777 (never 777 - 25,000), MFFU balance $777, $573 to the first payout at $1,350",
          at["stage"] == "funded" and at["fromZero"] and at["profit"] == 777 and at["mffu"] == 777 and at["toGo"] == 573 and at["name"] == "ATLAS 25K funded", at)
    check("b. Zlarior 50K eval: profit $1,234 of $3,000 ($1,766 to go), the cushion from the PC card ($1,934, source pc)",
          A["z50k"]["profit"] == 1234 and A["z50k"]["toGo"] == 1766 and A["z50k"]["room"] == 1934 and A["z50k"]["roomSrc"] == "pc", A["z50k"])
    check("b. Zlarior 25K #2 / Rapids (no PC card): the cushion estimated from the closes (upper bound, 'closes'): 25K #2 $1,000, Rapid #2 at -$50 -> $950",
          A["z25k2"]["roomSrc"] == "closes" and A["z25k2"]["room"] == 1000 and A["rapid2"]["room"] == 950 and A["rapid2"]["profit"] == -50, (A["z25k2"], A["rapid2"]))
    w = o["why"]
    check("b. why now: the card's window closed -> 'Waiting: next window Thu 2:00 AM-3:30 PM ET' with the bot's own waiting line + the Tier-1 news heads-up",
          w["wait"][0] == "wait" and w["wait"][1] == "Waiting: next window Thu 2:00 AM-3:30 PM ET" and "Fixture waiting" in w["wait"][2] and "Fixture CPI" in w["wait"][2], w["wait"])
    check("b. why now: the PC says DOWN -> 'Stopped: the bot is down' with its reason; 3 h of silence -> 'the PC went quiet'",
          w["down"][0] == "bad" and w["down"][1].startswith("Stopped") and "fixture bot down" in w["down"][2] and w["old"][0] == "bad" and "quiet" in w["old"][1], (w["down"], w["old"]))
    check("b. why now: both LIT lanes on but not armed -> 'Not armed', 'Only you arm it'", w["off"][0] == "warn" and w["off"][1].startswith("Not armed") and "Only you arm it" in w["off"][2], w["off"])
    check("b. why now: NinjaTrader shows long 2 -> 'In a trade: long 2 micros on Zlarior 50K', the open $ labeled sim",
          w["trade"][0] == "trade" and w["trade"][1] == "In a trade: long 2 micros on Zlarior 50K" and "+$45" in w["trade"][2] and "sim" in w["trade"][2], w["trade"])
    check("b. why now: 1 of 1 trade a day taken -> 'Done for today'", w["done"][0] == "done" and w["done"][1] == "Done for today" and "1 of 1 trade a day" in w["done"][2], w["done"])
    check("b. why now: Rapid evals at 10 AM ET on a weekday -> LIT's own window open ('Watching for a setup'); a Rapid sim-funded account + Tier-1 news today -> standing aside (MFFU 2 min rule)",
          w["rapid"][0] == "watch" and w["rapidNews"][0] == "warn" and w["rapidNews"][1].startswith("Standing aside around Fixture CPI") and "2 min" in w["rapidNews"][2], (w["rapid"], w["rapidNews"]))
    check("b. why now: no PC report -> 'Unknown: no PC report' (never a guess); no accounts, the feed state 'none'",
          o["noFeed"] == {"accts": 0, "feed": "none", "view": "No account reported"} and w["none"][1] == "No account reported", (o["noFeed"], w["none"]))
    lit = o["lit"]
    s = lit["stats"]
    check("b. LIT stats from LIVE trades only (7: the PC's 5 + 2 history rows; backtest $9,999, BLITZ $6,262, rapid3 $5,555 left out): net +$400, PF 2.14, 3 wins",
          s["n"] == 7 and s["net"] == 400 and abs(s["pf"] - 750 / 350) < 0.01 and s["wins"] == 3 and s["losses"] == 4 and 9999 not in o["allUsd"] and 6262 not in o["allUsd"] and 5555 not in o["allUsd"], s)
    check("b. LIT stats: max drawdown -$200, 2 losses in a row at most, avg win $250, avg loss -$87.50, expectancy $57.14 a trade",
          s["maxDD"] == -200 and s["maxLossRun"] == 2 and s["avgWin"] == 250 and s["avgLoss"] == -87.5 and abs(s["exp"] - 57.14) < 0.01, s)
    p = lit["pnl"]
    check("b. LIT P&L: today +$450 (2 accounts, one signal), this week (from Mon) +$350, this month +$250",
          (p["day"]["v"], p["day"]["n"], p["week"]["v"], p["week"]["n"], p["month"]["v"], p["month"]["n"]) == (450, 2, 350, 3, 250, 4), p)
    check("b. LIT frequency: one signal copied to 2 accounts counts once (6 signals)", lit["freq"]["signals"] == 6 and lit["freq"]["perWeek"] > 0, lit["freq"])
    check("b. the history row with the internal slot id (acctb25k_2x) lands on Zlarior 25K #2; no trade on rapid3 or an unknown account",
          o["allSlugs"] == ["atlas", "rapid1", "z25k2", "z50k"] and any(t[0] == "z25k2" and t[1] == -50 for t in lit["tradeText"]), (o["allSlugs"], lit["tradeText"]))
    check("b. trade list: each trade explained in plain words (Target hit / Stopped), the last closed trade = today's +$300 / +$150",
          any("Target hit" in t[2] for t in lit["tradeText"]) and any("Stopped" in t[2] for t in lit["tradeText"]) and lit["last"][1] in (300, 150), lit["tradeText"][:3])
    m = lit["missed"]
    check("b. missed (week_review): 1 of 3 missed (-$111.10 at the backtest's $), the row's text, the replay's rejected reasons; ATLAS 0 missed",
          m["has"] and m["missedN"] == 1 and m["missedUsd"] == -111.1 and m["expected"] == 3 and len(m["rows"]) == 1 and "never reached" in m["rows"][0]["text"]
          and m["rejected"]["n"] == 4 and o["atlas"]["missed"] == 0 and m["age"] == 30 * 3600, m)
    au = lit["audit"]
    check("b. fill audit (LIT only): 3 matched, -0.5 tick slip, 1 missed (-$123.40), latency 3 s; ATLAS has none (never made up)",
          au and au["n"] == 3 and au["slip"] == -0.5 and au["missed"] == 1 and au["missedUsd"] == -123.4 and au["latency"] == 3 and o["atlas"]["audit"] is None, au)
    hl = dict(lit["health"])
    check("b. data health: PC report / server / NinjaTrader / price feed OK, the contract roll and the PC to-do in amber ('warn')",
          hl.get("PC report") is True and hl.get("Bot server") is True and hl.get("NinjaTrader") is True and hl.get("Price feed") is True
          and hl.get("Contract roll") == "warn" and hl.get("PC to-do") == "warn", lit["health"])
    check("b. LIT: the backtest reference (2026 H1) shown as reference, the replay days, the waiting line in 12 h time",
          lit["ref"] and lit["ref"][0]["pf"] == 1.6 and len(lit["replay"]) == 2 and lit["win"]["text"] == "next entry window Thu 2:00 AM-3:30 PM ET", (lit["ref"], lit["win"]))
    check("b. ATLAS: its 2 trades (+$140 net); Rapid: both Rapid accounts, 1 trade", o["atlas"]["n"] == 2 and o["atlas"]["stats"]["net"] == 140 and o["rapid"]["accts"] == ["rapid1", "rapid2"] and o["rapid"]["n"] == 1, (o["atlas"], o["rapid"]))
    ap = o["atlasPay"]
    need = dict(ap["need"])
    check("b. ATLAS payout checks: $777 of $1,350 (not yet), 3 of 2 cycle days OK, best day $500 = 64% > 50% (not yet), 48 h OK; '$573 to the first payout ($250 at $1,350)'",
          need.get("First payout line") is False and need.get("Traded days this cycle") is True and need.get("Best day <= 50% of the cycle") is False
          and need.get("48 h after the first funded trade") is True and ap["text"] == "$573 to the first payout ($250 at $1,350)" and "$1,000 at $2,100" in ap["plan"] and ap["left"] == 5, ap)
    check("b. Zlarior 50K eval: '$1,766 to pass ($53,000 on NinjaTrader)', the profit target not met, 9 of 1 trading days OK",
          o["zPay"]["text"] == "$1,766 to pass ($53,000 on NinjaTrader)" and dict(o["zPay"]["need"]).get("Profit target") is False and dict(o["zPay"]["need"]).get("Trading days") is True, o["zPay"])
    f = o["fees"]
    check("b. fees matched per account: Builder 50K $91.80 paid, ATLAS $43 draft, Rapid #2 $97.20 draft, and Zlarior 25K #2 never takes the 'Rapid EOD 25K #2' fee",
          f["z50k"] == [[91.8, "paid"]] and f["atlas"] == [[43.0, "draft"]] and f["rapid2"] == [[97.2, "draft"]] and f["z25k2"] == 0, f)
    check("b. ATLAS lifecycle: bought (draft, waiting for your yes), 'Sim funded: day one (MFFU counts it from $0)', first funded trade, last traded day",
          any(x.startswith("Bought (draft") for x in o["hist"]) and "Sim funded: day one (MFFU counts it from $0)" in o["hist"] and "First funded trade" in o["hist"], o["hist"])
    mc = o["mc"]
    check("b. Monte Carlo (ESTIMATE): deterministic (seeded), pass + fail + open = 100%, from the LIT 2026 backtest (30 trades, costs in) at this account's median real risk",
          mc["ok"] and mc["same"] and abs(mc["sum"] - 1) < 1e-9 and "backtest (30 trades" in mc["src"] and mc["risk"] == 100 and "this account" in mc["riskSrc"] and mc["goal"] == 3000 and 0 < mc["perDay"] <= 1, mc)
    check("b. Monte Carlo: ATLAS aims at the first payout line ($1,350) from the ATLAS backtest; fewer than 10 trades -> no estimate, said plainly",
          o["mcAtlas"]["ok"] and o["mcAtlas"]["goal"] == 1350 and "ATLAS" in o["mcAtlas"]["src"] and o["mcNone"]["ok"] is False and "fewer than 10" in o["mcNone"]["why"], (o["mcAtlas"], o["mcNone"]))
    fl = o["fleet"]
    check("b. fleet: 5 accounts (4 evals, 1 funded), sim profit +$2,516 (1,234 + 444 + 777 + 111 - 50), fees $91.80 paid + 2 drafts $140.20, payouts $0, 1 of 5 funded slots",
          fl["n"] == 5 and fl["evals"] == 4 and fl["funded"] == 1 and fl["sim"] == 2516 and fl["fees"] == {"paid": 91.8, "draft": 140.2, "drafts": 2}
          and fl["payouts"] == {"total": 0, "n": 0} and fl["limit"] == {"funded": 1, "max": 5} and fl["roomAllPc"] is False, fl)
    check("b. correlated exposure: today's LIT signal on 2 accounts + Monday's LIT / Rapid entry = 2 shared signals, at most 2 accounts on one",
          fl["exposure"]["shared"] == 2 and fl["exposure"]["maxAccts"] == 2 and fl["exposure"]["known"], fl["exposure"])
    check("b. keep-alive clocks: ATLAS 2 days left (warn) first, then the two Zlarior accounts (7 days); rapid3 never listed",
          o["clocks"][0] == ["atlas", 2, "warn"] and sorted(c[0] for c in o["clocks"]) == ["atlas", "z25k2", "z50k"], o["clocks"])
    check("b. clean(): an empty switch keeps the sentence (hqcore names no bot itself; the list is the owner's switch)",
          o.get("cleanShown") == "BLITZ took a fixture trade. Fine line.", o.get("cleanShown"))
    check("b. clean(): account ids and 5+ digit numbers never reach the screen, a BLITZ sentence is dropped (switch says hidden)",
          "acct" not in o["clean"] and "Sim101" not in o["clean"] and "123456" not in o["clean"] and "BLITZ" not in o["clean"] and "Fine line." in o["clean"], o["clean"])
    check("b. 24 h -> 12 h times ('02:00-15:30' -> '2:00 AM-3:30 PM')", o["ampm"] == "next entry window Thu 2:00 AM-3:30 PM ET", o["ampm"])


def rules_part():
    with open(os.path.join(ROOT, "research", "lit", "mffu_rules.json"), encoding="utf-8") as fh:
        R = json.load(fh)
    lim = R["limits"]
    core = read("hqcore.js")
    blk = core[core.find("const RULES = {"):core.find("const FIRST_PAYOUT")]

    def plan(key):
        m = re.search(key + r": \{(.*?)\},\n", blk, re.S)
        return {k: (None if v == "null" else v == "true" if v in ("true", "false") else float(v)) for k, v in re.findall(r"(\w+): (null|true|false|-?[\d.]+)", m.group(1))} if m else {}
    b50, b25, r25 = plan("builder50k"), plan("builder25k"), plan("rapideod25k")
    for name, mine, src in (("Builder 50K", b50, lim["builder_50k"]), ("Builder 25K", b25, lim["builder_25k"])):
        keys = ("target", "mll", "lock", "dll", "max_micros", "buffer", "pay_min", "pay_max", "split", "cycle_days", "max_payouts")
        bad = [(k, mine.get(k), src.get(k)) for k in keys if mine.get(k) != float(src[k])]
        check(f"b2. hqcore RULES {name} = research/lit/mffu_rules.json limits ({', '.join(keys)}), consistency {mine.get('cons_funded')} = {src.get('cons')}",
              not bad and mine.get("cons_funded") == float(src["cons"]), bad)
    rr = R["rapid_eod_25k"]["eval"]["value"]
    check("b2. hqcore RULES Rapid EOD 25K = mffu_rules.json rapid_eod_25k (target, MLL, lock, eval consistency 30%, 4 days) and the owner's $97.20",
          r25.get("target") == rr["target"] and r25.get("mll") == rr["mll"] and r25.get("lock") == rr["lock"] and r25.get("cons_eval") == rr["consistency"]
          and r25.get("min_days") == float(rr["min_days"]) and r25.get("price") == R["rapid_eod_25k"]["price"]["value"]["owner_paid"], (r25, {k: rr.get(k) for k in ("target", "mll", "lock", "consistency", "min_days")}))
    check("b2. the owner's real prices: Builder 50K $91.80 and 25K $63 (mffu_rules owner_paid)",
          b50.get("price") == R["builder_50k"]["eval"]["price"]["value"]["owner_paid"] and b25.get("price") == R["builder_25k"]["price"]["value"]["owner_paid"], (b50.get("price"), b25.get("price")))
    mc = open(os.path.join(WEB, "business", "mffucenter.js"), encoding="utf-8").read()
    mblk = mc[mc.find("const RULES = {"):mc.find("const FLAT")]
    same = []
    for key, mine in (("builder50k", b50), ("builder25k", b25), ("rapideod25k", r25)):
        m = re.search(key + r": \{(.*?)\},\n", mblk, re.S)
        theirs = dict(re.findall(r"(\w+): (-?[\d.]+|null)\b", m.group(1))) if m else {}
        for k in ("start", "target", "mll", "dll", "max_micros", "buffer", "pay_min", "pay_max"):
            if k in theirs:
                tv = None if theirs[k] == "null" else float(theirs[k])
                if tv != mine.get(k):
                    same.append((key, k, mine.get(k), tv))
    check("b2. hqcore RULES = business/mffucenter.js RULES (start, target, MLL, DLL, max micros, buffer, payout min / max) for the three plans", not same, same)


def privacy_part():
    import importlib
    LT = importlib.import_module("tools.live_trades")
    TE = importlib.import_module("tools.trading_export")
    check("b3. live_trades: acctb25k_2x / acctb25k_2 / b25k_2 / x:b25k_2 -> z25k2 'Zlarior 25K #2'",
          all(LT.acct_key(x) == "z25k2" for x in ("acctb25k_2x", "acctb25k_2", "b25k_2", "x:b25k_2")) and LT.acct_name("z25k2") == "Zlarior 25K #2")
    k = LT.acct_key("acctq99k_zz")
    check("b3. live_trades: an unknown slot id becomes an opaque 'new_xxxxxx' key named 'New account' (never the id, never 'Account <id>')",
          re.fullmatch(r"new_[0-9a-f]{6}", k or "") and LT.acct_name(k) == "New account" and "acctq99k" not in LT.acct_name(k), (k, LT.acct_name(k)))
    b = {"trades": [{"id": "live.acctb25k_2x.1", "src": "live", "day": "2026-12-02", "ak": "acctb25k_2x", "an": "Account acctb25k_2x", "a4": "acctb25k_2x", "t": 1, "usd": 5},
                    {"id": "live.z25k2.1", "src": "live", "day": "2026-12-02", "ak": "z25k2", "an": "Zlarior 25K #2", "t": 1, "usd": 5},
                    {"id": "live.acctq99k_zz.2", "src": "live", "day": "2026-12-03", "ak": "acctq99k_zz", "an": "Account acctq99k_zz", "t": 2, "usd": 7},
                    {"id": "bt.1", "src": "backtest", "bot": "LIT", "t": 3, "r": 1}], "accts": {}}
    out = TE.scrub(copy.deepcopy(b))
    blob = json.dumps(out)
    check("b3. trading_export.scrub: the slot ids rewritten to plain keys / names (ids too), a4 dropped, the duplicate merged, backtest rows untouched",
          "acctb25k" not in blob and "acctq99k" not in blob and "Account " not in blob and "a4" not in blob
          and sum(1 for r in out["trades"] if r.get("ak") == "z25k2") == 1 and any(r.get("src") == "backtest" for r in out["trades"]), blob[:400])
    with open(os.path.join(WEB, "trading", "trades.json"), encoding="utf-8") as fh:
        pub = fh.read()
    check("b3. the published trading/trades.json holds no internal slot id (acctb25k / acctr / acctc) and no 'Account <id>' name",
          not re.search(r"acct(b25k|r\d|c\b|_c)", pub) and '"Account ' not in pub)


# ------------------------------------------------------------------------------------------------ browser
def ndjson(lite):
    return json.dumps({"event": "message", "time": lite["t"], "message": json.dumps(lite)}) + "\n"


def browser():
    from playwright.sync_api import sync_playwright  # noqa: F401
    now = int(time.time()) - 60
    lite, trades, review, news, money, replay = fixtures(now)
    srv, origin = AK.serve(overrides={"/pc_off.json": json.dumps({"days": []}), "/money/truth.json": json.dumps(money), "/trading/trades.json": json.dumps(trades), "/nq/week_review.json": json.dumps(review),
                                      "/nq/news_week.json": json.dumps(news), "/nq/replay/index.json": json.dumps(replay)})
    down = copy.deepcopy(lite)
    down["pc_verdict"].update(code="DOWN", reason="fixture bot down")
    feeds = {"ok": ndjson(lite), "down": ndjson(down), "none": ""}
    bad_text = re.compile(r"BLITZ|acct[a-z_]*\d|Sim1\d\d|Account acct|5,555|6,262|9,999|Rapid EOD 50K")
    TXT = "() => document.body.innerText"
    try:
        with AK.browser() as br:
            def visit(rel, w, h, feed="ok"):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={TOPIC: feeds[feed]})
                p.goto(f"{origin}/renaissance/{rel}", wait_until="load")
                p.wait_for_function("window.HQ && window.HQ.ready()", timeout=30000, polling=200)
                p.evaluate("document.querySelectorAll('.bh-fold').forEach((b) => b.click())")   # t-bots 2026-12-24: panels 03-07 open on a tap; read them open
                p.wait_for_timeout(1800)
                p.evaluate("() => document.querySelectorAll('details').forEach((d) => { d.open = true; })")   # folded parts (t-accounts 12-25)
                p.wait_for_timeout(400)
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
                return ctx, p, errs, off
            for w, h in ((390, 844), (375, 667)):
                for rel in ("bots.html", "bots.html?b=atlas", "bots.html?b=rapid", "mffu.html", "mffu.html?a=atlas", "mffu.html?a=z50k", "mffu.html?a=z25k2", "mffu.html?a=rapid2"):
                    ctx, p, errs, off = visit(rel, w, h)
                    pe = [x for x in errs if "Failed to load" not in x]
                    offs = [u for u in off if not u.startswith(FONTS)]
                    taps = AK.taps(p)
                    body = p.evaluate(TXT)
                    check(f"c. {rel} {w}x{h}: 0 page errors, no sideways scroll, only local requests (+ Google Fonts + the mocked PC post), taps >= 44 px, no hidden bot / account id / non-live $",
                          not pe and AK.no_sideways(p) and not offs and not taps and p.mocked and not bad_text.search(body),
                          (pe[:3], offs[:3], taps[:5], bool(p.mocked), (bad_text.search(body) or [None])[0]))
                    if w == 390 and rel == "bots.html":
                        r = p.evaluate("() => ({ h: document.getElementById('whyH').textContent, s: document.getElementById('whyS').textContent, src: document.getElementById('whySrc').textContent })")
                        check("c. Bots HQ (Zlarior): 'Why now' = 'Waiting: next window ... 2:00 AM-3:30 PM ET' with the bot's own waiting line and its source (the PC report's age)",
                              r["h"].startswith("Waiting: next window") and "2:00 AM-3:30 PM ET" in r["h"] and "Fixture waiting" in r["s"] and "PC report" in r["src"], r)
                        check("c. Bots HQ (Zlarior): status, risk, stats, execution, missed and trades sections filled from the fixture (PF 2.14, expectancy +$57, average win +$250, max drawdown -$200, the fill audit -$123, the missed row, the replay link, labeled sim)",
                              not [x for x in ("Zlarior 50K", "Zlarior 25K #2", "+$57", "+$250", "\u2212$200", "2.14", "\u2212$123", "never reached NinjaTrader", "SIM") if x not in body.replace("sim", "SIM")]
                              and p.evaluate("() => !!document.querySelector('a[href*=\"replay.html?day=\"]')"),
                              ([x for x in ("Zlarior 50K", "Zlarior 25K #2", "+$57", "+$250", "\u2212$200", "2.14", "\u2212$123", "never reached NinjaTrader", "SIM") if x not in body.replace("sim", "SIM")],
                               p.evaluate("() => !!document.querySelector('a[href*=\"replay.html?day=\"]')")))
                    if w == 390 and rel == "bots.html?b=atlas":
                        check("c. Bots HQ (ATLAS): its own page (key 'atlas'), the funded account from $0 ($777, never $25,777), its waiting line",
                              p.evaluate("() => window.HQ.key") == "atlas" and "ATLAS 25K funded" in body and "25,777" not in body and "Fixture ATLAS waiting line" in body, body[:400])
                    if w == 390 and rel == "mffu.html":
                        check("c. MFFU center fleet: the 5 accounts (no Rapid EOD 50K), sim +$2,516 labeled sim, fees $91.80 real + drafts apart, payouts $0, the clocks and exposure",
                              all(x in body for x in ("Zlarior 50K", "Zlarior 25K #2", "ATLAS 25K funded", "Rapid EOD 25K", "Rapid EOD 25K #2", "$2,516", "$91.80", "$140.20"))
                              and "sim" in body.lower() and p.evaluate("() => document.querySelectorAll('a[href*=\"mffu.html?a=\"], a[href*=\"?a=\"]').length") >= 5, body[:600])
                    if w == 390 and rel == "mffu.html?a=atlas":
                        check("c. MFFU center ATLAS: $777 (from $0), $573 to the first payout ($250 at $1,350), the best-day 50% check, the ESTIMATE simulation, the keep-alive clock",
                              all(x in body for x in ("$777", "$573", "$1,350", "50%", "ESTIMATE")) and "25,777" not in body, body[:700])
                    if w == 390 and rel == "mffu.html?a=z25k2":
                        check("c. MFFU center Zlarior 25K #2: the cushion is an estimate from the closes ('about' / '≈'), never shown as the PC's number",
                              ("about" in body.lower() or "≈" in body) and "$1,000" in body, body[:600])
                    if w == 390 and rel == "mffu.html?a=rapid2":
                        check("c. MFFU center Rapid #2: the owner's $97.20 draft fee, Rapid rules (30% best day, 4 days)", "$97.20" in body and "30%" in body, body[:600])
                    ctx.close()
            ctx, p, errs, off = visit("bots.html", 390, 844, "down")
            r = p.evaluate("() => document.getElementById('whyH').textContent")
            check("c. a PC that says DOWN: 'Stopped: the bot is down on the PC', 0 page errors", r.startswith("Stopped") and not [x for x in errs if "Failed to load" not in x], r)
            ctx.close()
            for rel in ("bots.html", "mffu.html"):
                ctx, p, errs, off = visit(rel, 390, 844, "none")
                body = p.evaluate(TXT)
                pe = [x for x in errs if "Failed to load" not in x]
                # t-accounts 12-25 (captain's call): mffu.html now shows the board's last REAL report when no post arrives, so it must date it right next to the numbers;
                # with no such report on the board it stays the empty state
                rows = [r for r in json.load(open(os.path.join(ROOT, "tools", "web_public", "board", "board.json"), encoding="utf-8"))["accounts"] if str(r.get("src") or "").startswith("PC") and r.get("balance") is not None and not r.get("plan_only")]
                if rel == "mffu.html" and rows:
                    d = datetime.fromtimestamp(max(r["src_t"] for r in rows), ZoneInfo("America/New_York"))
                    day, hm = f"{d:%b} {d.day}", f"{d.hour % 12 or 12}:{d:%M %p}"
                    g = p.evaluate("() => { const c = document.querySelector('.ag-src'), k = c && c.parentElement; return { src: c ? c.textContent : '', card: k ? k.innerText : '' }; }")
                    bal = [f"${r['balance'] - (25000 if 'fund' in str(r.get('stage')).lower() else 0):,.0f}" for r in rows]   # a funded account counts from $0
                    check("c. mffu.html with no PC report: the last report's balances, dated in the header and in the same card as the numbers; never called blank; 0 page errors, no sideways scroll",
                          not pe and AK.no_sideways(p) and f"Last PC report {day}, {hm}" in body and day in g["src"] and hm in g["src"] and not [x for x in bal if x not in g["card"]]
                          and "No PC report" not in body and "$2,516" not in body and "$777" not in body, (pe[:3], day, hm, bal, g, body[:300]))
                else:
                    check(f"c. {rel} with no PC report: an honest empty state (no made-up account or number), 0 page errors, no sideways scroll",
                          not pe and AK.no_sideways(p) and ("No PC report" in body or "no PC report" in body or "not reached" in body) and "$2,516" not in body and "$777" not in body, (pe[:3], body[:300]))
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    rules_part()
    privacy_part()
    browser()
    AK.finish()
