"""DASH v5 lane "market": THE MARKET DECK (tools/web_public/nq/x-market.js + x-market.css, lab page nq/lab-market.html).

  a. static: textContent only (no innerHTML / eval / sends), GET only, ES5 (no arrow / let / const / template strings),
     OLYMPUS NIGHT colours, no cyan / brown / olive, reduced motion, never BLITZ ids, futures sources only (no Yahoo / CFD)
  b. core (in the browser, window.NQX.market.core, pinned clocks): ET time across DST, CME sessions + weekend / break / holiday /
     half day, the next session, the next bot window, MFFU Tier-1 news tiers, the Rapid news window (-3 / +2.5 min), the roll banner,
     the levels ladder (price row, sweep levels, $ per MNQ), BLITZ never in the windows
  c. browser 390x844 + 1440x900, ?demo=1 and the real nq/*.json: every card drawn, red band inside the jobs-report window, countdowns
     tick, no sideways scroll, no page error, GET only; one file missing -> an honest line, all missing -> labelled demo; 3 screenshots
Run: python -X utf8 -m tests.test_dash_market
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash8", "market")
RESULTS = []
DEMO_NOW = 1796390880          # Fri 2026-12-04 08:28:00 ET


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def static():
    js = open(os.path.join(NQ, "x-market.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "x-market.css"), encoding="utf-8").read()
    lab = open(os.path.join(NQ, "lab-market.html"), encoding="utf-8").read()
    demo = open(os.path.join(NQ, "x-market-demo.js"), encoding="utf-8").read()
    check("a. x-market-demo.js: ES5, no BLITZ, only loaded lazily (x-market.js has no fixture inline)",
          not re.search(r"=>|\blet\s|\bconst\s|`|blitz|acct", re.sub(r"//[^\n]*", "", demo), re.I) and "marketDemo" in demo and "Non-Farm" not in js)
    for f, src in (("x-market.js", js), ("x-market-demo.js", demo), ("x-market.css", css), ("lab-market.html", lab)):
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown / olive", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
        check(f"a. {f}: futures only (no Yahoo / CFD)", not re.search(r"yahoo|\bcfd\b|\^NDX|\^GSPC", src, re.I))
    code = re.sub(r"//[^\n]*", "", js)
    check("a. x-market.js: ES5 (no arrow / let / const / template strings)", not re.search(r"=>|\blet\s|\bconst\s|`", code))
    check("a. x-market.js: one window.NQX.market with mount + core", "NQX.market = { mount: mount, core: CORE" in js)
    check("a. x-market.js: BLITZ filter on every bot list", js.count("HIDE.test(") >= 4)
    check("a. x-market.js: no BLITZ id / name shipped in code (only the filter + comments)", not re.search(r"['\"]blitz['\"]|['\"]BLITZ['\"]|acctc|acctrb\d", code.replace("/blitz|acctc|acctrb/i", "")), re.findall(r".{20}blitz.{20}", code, re.I))
    check("a. Rapid rule says it applies once a Rapid is funded", "applies once a Rapid is funded" in js)
    check("a. x-market.css: black, violet #9d59ee, gold #f1c14b, mint #77db89, reduced motion, 44 px rows",
          all(c in css for c in ("#000", "#9d59ee", "#f1c14b", "#77db89")) and "prefers-reduced-motion" in css and "min-height:44px" in css)
    check("a. lab-market.html: loads only files on this branch (x-market + pc_feed); the shared kit only with ?kit=1",
          [re.sub(r"\?v=.*$", "", u) for u in re.findall(r'(?:src|href)="([^"]+)"', lab)] == ["x-market.css", "../pc_feed.js", "x-market.js"] and "q.get('kit') !== '1'" in lab)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


CORE_JS = r"""(now) => { const C = window.NQX.market.core, out = {};
  out.nfp = C.etEpoch('2026-12-04', 510);
  out.jul = C.etEpoch('2026-07-01', 510);
  out.sat = C.marketNow(C.etEpoch('2026-12-05', 600), null).closedWhy;
  const cal = { days: [{ day: '2026-12-24', market: 'early', halt: '13:15' }, { day: '2026-12-25', market: 'closed' }, { day: '2026-12-10', market: 'open', roll: true }], summary: { roll_day: '2026-12-10' } };
  out.brk = C.marketNow(C.etEpoch('2026-12-03', 1050), cal).closedWhy;
  out.xmas = C.marketNow(C.etEpoch('2026-12-25', 600), cal).closedWhy;
  out.half = C.marketNow(C.etEpoch('2026-12-24', 840), cal).closedWhy;
  out.openNy = C.marketNow(C.etEpoch('2026-12-03', 600), cal).sess.name;
  out.asiaEve = C.marketNow(C.etEpoch('2026-12-03', 1140), cal).sess.name;
  const ns = C.nextSession(C.etEpoch('2026-12-04', 960), cal); out.nextAfterFri = [ns.name, ns.at];
  out.sun18 = C.etEpoch('2026-12-06', 1080);
  const ns2 = C.nextSession(C.etEpoch('2026-12-24', 840), cal); out.afterHalf = [ns2.name, ns2.at, C.etEpoch('2026-12-27', 1080)];
  const wins = C.botWindows({ bots: [{ id: 'lit', name: 'Zlarior (LIT)', windows: [{ from: '02:00', to: '15:30' }] }, { id: 'atlas_sr', name: 'ATLAS S/R', windows: [{ from: '09:30', to: '12:00' }] }, { id: 'blitz', name: 'BLITZ', windows: [{ from: '09:30', to: '11:00' }] }, { id: 'rapid', name: 'Rapid', windows: [] }] });
  out.wins = wins.map(w => w.bot + w.from + '-' + w.to);
  const w1 = C.nextWindow(now, wins, cal); out.w1 = [w1.state, w1.w.bot, w1.end - now];
  const w2 = C.nextWindow(C.etEpoch('2026-12-04', 960), wins, cal); out.w2 = [w2.state, w2.w.bot, w2.at === C.etEpoch('2026-12-07', 120)];
  const w3 = C.nextWindow(C.etEpoch('2026-12-24', 770), wins, cal); out.w3 = [w3.state, w3.end === C.etEpoch('2026-12-24', 780)];
  const T = (title, kind, impact) => C.tierOf({ title, kind, impact }).t;
  out.tiers = [T('Non-Farm Payrolls (jobs report)', 'nfp', 'high'), T('FOMC rate decision', 'fomc', 'high'), T('CPI (consumer inflation)', 'cpi', 'high'), T('ISM Services PMI', 'ism', 'medium'), T('Jobless claims (weekly)', 'claims', 'medium'), T('GDP Q3', '', 'high'), T('FOMC minutes (Dec meeting)', '', 'high')];
  const evs = C.newsEvents({ events: [{ date: '2026-12-04', time: '10:00', title: 'UoM', kind: 'other', impact: 'medium' }, { date: '2026-12-04', time: '08:30', title: 'Non-Farm Payrolls (jobs report)', kind: 'nfp', impact: 'high' }, { date: '2026-12-04', time: '08:30', title: 'Non-Farm Payrolls (jobs report)', kind: 'nfp', impact: 'high' }] }, null);
  out.evs = evs.map(e => e.hm + ' ' + e.tier.label);
  out.ns = [C.newsState(evs, out.nfp - 181).state, C.newsState(evs, out.nfp - 179).state, C.newsState(evs, out.nfp + 149).state, C.newsState(evs, out.nfp + 151).state, C.newsState(evs, out.nfp - 600).state, C.newsState(evs, out.nfp - 3600).state];
  out.banners = C.banners(cal, { reminders: [{ day: '2026-12-10', what: 'Roll day: MNQ 12-26 -> 03-27, the bot switches by itself' }] }, now).map(b => b.k + ': ' + b.title + ' | ' + b.text);
  out.bannersFar = C.banners(cal, null, C.etEpoch('2026-12-01', 600)).map(b => b.k);
  out.bannersXmas = C.banners(cal, null, C.etEpoch('2026-12-21', 600)).map(b => b.k);
  const brief = (day) => ({ built_at: '2026-12-04T11:20:00Z', day: '2026-12-04', market: { prior_day: { day, high: 27012.25, low: 26788 }, overnight: { high: 26990, low: 26870 }, levels: [{ name: 'PDH', price: 27012.25 }, { name: 'PWL', price: 26520 }] } });
  const gl = { live: { pc: { glance: { t: now - 120, bots: [{ id: 'lit', lv: [['Asia high', 26975.75, 45.25]] }, { id: 'blitz', lv: [['BLITZ lvl', 26950, 20]] }] } } } };
  const px = { price: 26930.5, t: now, src: 'PC price' };
  const lad = C.ladder(px, brief('2026-12-03'), null, gl, now, cal);
  out.lad = lad.map(r => r.name + '@' + r.price + ':' + r.kind + (r.stale ? ':STALE' : ''));
  out.lad2 = C.ladder(px, brief('2026-12-02'), null, gl, now, cal).map(r => r.name + (r.stale ? ':STALE' : ''));
  out.lad3 = C.ladder(px, brief('2026-11-27'), null, gl, now, cal).map(r => r.name);
  out.ladMon = C.ladder(px, brief('2026-12-04'), null, null, C.etEpoch('2026-12-07', 600), cal).map(r => r.name + (r.stale ? ':STALE' : ''));
  out.ladOldGl = C.ladder(px, null, null, { live: { pc: { glance: { t: now - 86400, bots: [{ id: 'lit', lv: [['Asia high', 26975.75, 45.25]] }] } } } }, now, cal).map(r => r.name);
  const liq = { for_session: '2026-12-03', asof: '2026-12-02T17:00:00-0500', price: 27084.75, levels: [{ price: 26960, name: 'prior-day value low', kind: 'D_VAL' }] };
  out.ladLiqOld = C.ladder(px, null, liq, null, now, cal).map(r => r.name);
  out.ladLiqNow = C.ladder(px, null, Object.assign({}, liq, { for_session: '2026-12-04' }), null, now, cal).map(r => r.name);
  out.pxLite = C.livePrice({ home: { live: {} }, lite: { price: 27154.75, t: now - 60 } }, liq, null);
  out.pxLiteRep = C.livePrice({ lite: { price: 27154.75, reporter: { t: now - 60 } } }, liq, null);
  out.pxNo = C.livePrice({}, liq, null);
  const fd = (wait, t) => ({ lite: { t: t, price: 1, pc: { glance: { t: t, bots: [{ id: 'lit', wait: wait }] } } } });
  const at = C.etEpoch('2026-12-04', 600);
  out.done = [!!C.doneToday(fd('LIT: done for today (1 trade a day)', at - 600), 'lit', at), !!C.doneToday(fd('Waiting for a sweep', at - 600), 'lit', at),
    !!C.doneToday(fd('done for today', at - 7 * 3600), 'lit', at), !!C.doneToday({ lite: { t: at - 300, model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' } }, 'lit', at),
    !!C.doneToday({ lite: { t: at - 300, model_state: 'ATLAS: done for today' } }, 'lit', at)];
  out.wt = C.windowText(at, wins, cal, fd('LIT: done for today', at - 600)).text;
  out.wt2 = C.windowText(at, wins, cal, {}).text;
  out.rows = C.botRows(at, wins, cal, fd('LIT: done for today', at - 600)).map(r => r.bot + ':' + r.state + ':' + r.val);
  out.wtFri = C.windowText(C.etEpoch('2026-12-04', 780), wins, cal, fd('One trade taken today (the limit is one a day). Next chance Monday 02:00 ET.', C.etEpoch('2026-12-04', 770))).text;
  out.hol = C.holidays(cal, now).map(h => h.text);
  out.week = C.week(null, null, cal, C.etEpoch('2026-12-23', 600), []).map(d => d.ymd + ':' + d.market);
  out.age = [C.ageText(30), C.ageText(600), C.ageText(7200), C.ageText(3 * 86400)];
  out.storm = [C.stormOf({ value: 12.5, band: 'low' }), C.stormOf({ value: 18.4, band: 'normal' }), C.stormOf({ value: 28.3, band: 'elevated' }), C.stormOf({ value: 31, band: '' }), C.stormOf(null)].map(x => x ? x.k : null);
  out.kinds = ['Keep-alive window for any account', 'Roll day: MNQ 12-26 -> 03-27', 'Payout ready', 'Non-Farm Payrolls (jobs report)', 'LAST DAY of the clock'].map(C.kindIcon);
  out.wk = C.week({ days: [{ day: '2026-12-07', events: [{ emoji: '\ud83d\udd11', t: '15:33', what: 'Keep-alive window' }] }], reminders: [{ emoji: '\ud83d\udd04', day: '2026-12-10', what: 'Roll day' }] }, null, null, C.etEpoch('2026-12-04', 600), []).map(d => d.items.map(i => i.icon + '|' + i.text).join(';'));
  const post = { kind: 'le-bars', n: 3, tf: 300, tick: 0.25, t0: 1000, p0: 100000, b: [0, 8, 4, 2, 4, 6, 2, -1, -3, 2, 9, 1], g: [[2, 5000]] };
  out.unp = C.unpackBars(post);
  out.unpBad = C.unpackBars(Object.assign({}, post, { kind: 'x' })).length;
  const T0 = C.etEpoch('2026-12-03', 1080), bars = [];
  for (let i = 0; i < 173; i++) { const p = 26925 + 40 * Math.sin(i / 9) + 15 * Math.sin(i / 3.7) - i * 0.05; bars.push([T0 + i * 300, p, p + 4, p - 4, p + 1]); }
  bars.unshift([T0 - 600, 1, 99999, 0, 1]);          // yesterday's bar: never counted
  out.shl = C.sessionHL(bars, '2026-12-04');
  out.slv = C.sessionLevels(bars, '2026-12-04').map(l => l.name + ':' + l.taken);
  const px2 = { price: 26937.25 }, sess = { hi: 26990, lo: 26860 };
  out.tk = [C.takenOf({ name: 'Prior day high', price: 27012.25 }, px2, sess), C.takenOf({ name: 'Prior day low', price: 26850 }, px2, sess), C.takenOf({ name: 'Overnight low', price: 26862.5 }, px2, sess),
    C.takenOf({ name: 'Prior day high', price: 26900 }, px2, null), C.takenOf({ name: 'Prior day high', price: 27000 }, px2, null), C.takenOf({ name: 'NQ now', price: 1, kind: 'price' }, px2, sess)];
  const bb = [[T0, 0, 26950, 26940, 0], [T0 + 300, 0, 26960, 26945, 0], [T0 + 600, 0, 26955, 26930, 0]];
  out.tkToday = [C.takenOf({ name: 'Asia high', price: 26960, kind: 'sweep' }, px2, null, bb, '2026-12-04'), C.takenOf({ name: 'Asia high', price: 26950, kind: 'sweep' }, px2, null, bb, '2026-12-04'), C.takenOf({ name: 'Overnight high', price: 27100, kind: 'on' }, px2, null, bb, '2026-12-04')];
  out.nd = [C.nextDraw(null), C.nextDraw({ v: 1, pending: true, levels: [] }), C.nextDraw({ v: 1, t: 1796387280, levels: [{ k: 'PDH', label: 'Prior day high', px: 27012.25, taken: false, p_next: 0.46, n: 240 }, { k: 'ONL', px: 26862.5, taken: true, p_next: 0.9 }, { k: 'PWH', px: 27144, taken: false, p_next: 0.3 }, { k: 'PWL', px: 26500, taken: false, p_next: null }] }),
    C.nextDraw({ v: 1, t: 1, levels: [{ k: 'PWL', px: 26500, taken: false, p_next: null }] })];
  out.dur = [C.dur(65), C.dur(3725), C.dur(90000)];
  out.behind = [C.behind('2026-12-03', '2026-12-03'), C.behind('2026-12-02', '2026-12-03'), C.behind('2026-12-04', '2026-12-07'), C.behind('2026-11-27', '2026-12-03')];
  return out; }"""


def core(page):
    o = page.evaluate(CORE_JS, DEMO_NOW)
    check("b. ET: 08:30 Dec 4 = 13:30 UTC (EST), Jul 1 08:30 = 12:30 UTC (EDT)", o["nfp"] == 1796391000 and o["jul"] == 1782909000, (o["nfp"], o["jul"]))
    check("b. closed: weekend / 17:30 daily break / Dec 25 holiday / Dec 24 after the 13:15 halt",
          o["sat"] == "weekend" and o["brk"] == "daily CME break" and o["xmas"] == "CME holiday" and o["half"].startswith("half day"), o)
    check("b. sessions: 10:00 = New York, 19:00 = Asia", o["openNy"] == "New York" and o["asiaEve"] == "Asia", o)
    check("b. next session after Fri 16:00 = Asia, Sunday 18:00", o["nextAfterFri"] == ["Asia", o["sun18"]], o["nextAfterFri"])
    check("b. next session after the Dec 24 halt skips Christmas: Sunday Dec 27 18:00", o["afterHalf"][0] == "Asia" and o["afterHalf"][1] == o["afterHalf"][2], o["afterHalf"])
    check("b. bot windows: LIT + ATLAS only (no BLITZ, no Rapid)", o["wins"] == ["LIT120-930", "ATLAS570-720"], o["wins"])
    check("b. window at Fri 08:28: LIT open, 7h02m left", o["w1"][:2] == ["open", "LIT"] and abs(o["w1"][2] - (7 * 3600 + 120)) < 2, o["w1"])
    check("b. window after Fri 16:00: LIT opens Monday 02:00", o["w2"] == ["next", "LIT", True], o["w2"])
    check("b. half day: entries stop 15 min before the 13:15 halt", o["w3"][0] == "open" and o["w3"][1] is True, o["w3"])
    check("b. tiers: NFP / FOMC / CPI / FOMC minutes = Tier 1, GDP high, ISM + claims medium", o["tiers"] == [1, 1, 1, 3, 3, 2, 1], o["tiers"])
    check("b. news events: sorted, duplicates dropped", o["evs"] == ["08:30 TIER 1", "10:00 MEDIUM"], o["evs"])
    check("b. news window: -3 min .. +2.5 min red, 10 min before amber, an hour before nothing",
          o["ns"] == ["soon", "in", "in", None, "soon", None], o["ns"])
    check("b. roll banner on Dec 4: 'Wed Dec 9 evening', MNQ 12-26 -> MNQ 03-27",
          any(b.startswith("roll: CONTRACT ROLL Wed Dec 9 evening") and "MNQ 12-26 -> MNQ 03-27" in b for b in o["banners"]), o["banners"])
    check("b. banners: none 9+ days out (Dec 1: roll Dec 10 is 9 days off), half + closed days within 7", o["bannersFar"] == [] and o["bannersXmas"] == ["half", "closed"], (o["bannersFar"], o["bannersXmas"]))
    names = [x.split("@")[0] for x in o["lad"]]
    check("b. ladder: high -> low with the price row, the LIT sweep level, prior-day H/L, overnight, no BLITZ",
          "NQ now" in names and "Asia high" in names and "Prior day high" in names and "Prior day low" in names and "Overnight high" in names and not any("BLITZ" in n for n in names)
          and names.index("Prior day high") < names.index("Asia high") < names.index("NQ now") < names.index("Prior day low"), o["lad"])
    check("b. ladder: PDH from two sources shown once, nothing STALE when dated yesterday", names.count("Prior day high") == 1 and not any("STALE" in x for x in o["lad"]), o["lad"])
    check("b. ladder: prior day 2 days back is titled with its date and STALE ('Wed Dec 2 high')", "Wed Dec 2 high:STALE" in o["lad2"] and not any(x.startswith("Prior day") for x in o["lad2"]), o["lad2"])
    check("b. ladder: a prior day > 2 trading days old is hidden", not any("Nov 27" in x or x.startswith("Prior day") for x in o["lad3"]), o["lad3"])
    check("b. ladder: Monday's prior day = Friday (weekend skipped); yesterday's overnight not shown on Monday", "Prior day high" in o["ladMon"] and "Overnight high" not in o["ladMon"], o["ladMon"])
    check("b. ladder: yesterday's PC glance levels are not shown today", "Asia high" not in o["ladOldGl"], o["ladOldGl"])
    check("b. ladder: liquidity map only when built for today's session", o["ladLiqOld"] == ["NQ now"] and "Prior-day value low" in o["ladLiqNow"], (o["ladLiqOld"], o["ladLiqNow"]))
    check("b. price: the PC's lite post FIRST (t or reporter.t), the liquidity close only as a fallback",
          o["pxLite"]["price"] == 27154.75 and o["pxLite"]["src"] == "PC price" and o["pxLiteRep"]["price"] == 27154.75 and o["pxNo"]["src"].startswith("last close"), (o["pxLite"], o["pxNo"]))
    check("b. done for today: glance stage/wait, model_state 'LIT:' line, same day <= 6 h only, other bot's line ignored", o["done"] == [True, False, False, True, False], o["done"])
    check("b. window line: 'LIT done for today; next 02:00 ET' (Fri -> Mon), ATLAS still shown when open",
          o["wt"].startswith("LIT done for today; next 02:00 ET (in 2d") and "ATLAS open" in o["wt"] and o["wt2"].startswith("LIT open"), (o["wt"], o["wt2"]))
    check("b. bot rows: LIT done -> '02:00 · 2d ..' (the dot says done), ATLAS open -> 'open · 2h 00m'",
          o["rows"][0].startswith("LIT:done:02:00 · 2d") and o["rows"][1] == "ATLAS:open:open · 2h 00m", o["rows"])
    check("b. window line after ATLAS closes: just 'LIT done for today; next 02:00 ET'", o["wtFri"].startswith("LIT done for today; next 02:00 ET") and "open" not in o["wtFri"], o["wtFri"])
    check("b. CME calendar: Dec 24 half day, Dec 25 closed", o["hol"] == ["Thu Dec 24: half day, halt 13:15 ET", "Fri Dec 25: CME closed, no session"], o["hol"])
    check("b. week strip skips the weekend and marks the holiday", o["week"][:3] == ["2026-12-23:open", "2026-12-24:early", "2026-12-25:closed"] and o["week"][3] == "2026-12-28:open", o["week"])
    check("b. trading days behind: same day 0, yesterday 0, Fri->Mon 0 (weekend), Nov 27->Dec 3 = 3 (STALE)", o["behind"] == [0, 0, 0, 3], o["behind"])
    check("b. storm level from the brief's VIX band (value only when no band)", o["storm"] == ["calm", "normal", "storm", "storm", None], o["storm"])
    check("b. week-plan items get deck icons by kind, never their emoji", o["kinds"] == ["lock", "refresh", "dollar", "news", "lock"] and "lock|15:33 Keep-alive window" in o["wk"] and "refresh|Roll day" in o["wk"] and not re.search("[\U0001F300-\U0001FAFF]", "".join(o["wk"])), (o["kinds"], o["wk"]))
    ref = page.evaluate("""async (post) => { const B = await import('./nqbars.js?v=b2'); return B.unpack(post); }""", {"kind": "le-bars", "n": 3, "tf": 300, "tick": 0.25, "t0": 1000, "p0": 100000, "b": [0, 8, 4, 2, 4, 6, 2, -1, -3, 2, 9, 1], "g": [[2, 5000]]})
    check("b. v8 unpackBars = nqbars.js unpack (deltas, gaps, tick); wrong kind -> []", o["unp"] == ref and len(ref) == 3 and o["unpBad"] == 0, (o["unp"], ref))
    check("b. v8 session high/low from today's bars only (yesterday's spike ignored)", o["shl"] and o["shl"]["n"] == 173 and o["shl"]["hi"] < 27000, o["shl"])
    check("b. v8 Asia + London high/low formed today, each TAKEN only when a later bar went through", len(o["slv"]) == 4 and o["slv"][0].startswith("Asia high:") and o["slv"][2].startswith("London high:"), o["slv"])
    check("b. v8 taken: PDH 27,012 over the session high -> open; PDL under the low -> open; ONL inside -> taken; no bars: only what price proves, else null",
          o["tk"] == [False, False, True, True, None, None], o["tk"])
    check("b. v8 today-formed level: taken only if a LATER bar went beyond it (26,960 = the high: open; 26,950: taken; never reached: unknown)", o["tkToday"] == [False, True, None], o["tkToday"])
    check("b. v8 next draw: no file / pending -> research pending; else the OPEN level with the highest p_next (a taken one never)",
          o["nd"][0]["pending"] and o["nd"][1]["pending"] and o["nd"][2]["k"] == "Prior day high" and o["nd"][2]["p"] == 0.46 and o["nd"][2]["n"] == 240 and o["nd"][3].get("none"), o["nd"])
    check("b. age / countdown text", o["age"] == ["just now", "10 min old", "2 h old", "3 days old"] and o["dur"] == ["1:05", "1h 02m", "1d 1h"], (o["age"], o["dur"]))


def page_checks(page, label, demo):
    txt = page.inner_text("#deck")
    for want in ("SESSION CLOCK", "NEXT NEWS", "LIQUIDITY MAP", "MARKET WEATHER", "WEEK AHEAD"):
        check(f"c. {label}: card '{want}'", want in txt.upper(), txt[:300])
    check(f"c. {label}: never BLITZ / account ids", not re.search(r"blitz|acct[a-z]*\d|@gmail", txt, re.I), re.findall(r"(?i)blitz|acct\w+", txt))
    check(f"c. {label}: no sideways scroll", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    if not demo:
        check(f"c. {label}: liquidity map says 'research pending' while liquidity_draws.json is the placeholder", "research pending" in page.inner_text(".xm-levels"))
        check(f"c. {label}: real files older than a trading day carry a STALE chip with their date", page.locator(".x-age--stale").count() >= 1 and "STALE · " in txt, txt[:200])
    if demo:
        band = page.inner_text(".xm-band")
        check(f"c. {label}: red news band inside the jobs-report window", "NEWS WINDOW" in band and "Jobs report" in band and "in" in page.get_attribute(".xm-band", "class"), band)
        wk = page.inner_text(".xm-week")
        check(f"c. {label}: week strip shows its items (Fri: T1 08:30 Jobs report; Mon: the keep-alive), no emoji", "08:30 Jobs report" in wk and "Keep-alive" in wk and not re.search("[\U0001F300-\U0001FAFF]", wk), wk)
        lq = page.inner_text(".xm-levels")
        check(f"c. {label}: liquidity map: next likely draw from the (demo) research file, TAKEN + OPEN badges, session levels from bars", "NEXT LIKELY DRAW" in lq and "Prior day high 27,012.25" in lq and "46% next · based on 240 days" in lq and "TAKEN" in lq and "OPEN" in lq and "Asia high" in lq, lq[:500])
        check(f"c. {label}: roll banner", "Roll to 03-27 · Wed Dec 9 eve" in txt and "5d 9h" in txt, txt[:400])
        wx = page.inner_text(".xm-wx")
        check(f"c. {label}: weather = brief VIX band (demo 19.4 normal): NORMAL, expected move \u00b1$658 \u00b7 \u00b1329 pts, target \u00b1$658",
              "NORMAL" in wx and "VIX 19.4" in wx and "\u00b1$658 \u00b7 \u00b1329 pts" in wx and "TARGET" in wx, wx)
        check(f"c. {label}: the 48 h arc carries the real releases (Jobs report 08:30 next, countdown)", "Jobs report 08:30" in (page.text_content(".xm-wx-arc") or ""), wx)
        check(f"c. {label}: next-release countdown on the weather", re.search(r"NEXT \u00b7 Jobs report \u00b7 \d:\d\d", wx) is not None, wx)
        check(f"c. {label}: the hub's usual move in $ first", "$390" in page.inner_text(".xm-news") and "usual 1st hr" in page.inner_text(".xm-news"))
        check(f"c. {label}: DEMO label", bool(re.search(r"\bDEMO\b", txt)))
        a = page.inner_text(".xm-now"); page.wait_for_timeout(1300); b = page.inner_text(".xm-now")
        check(f"c. {label}: the clock ticks", a != b and a.startswith("08:2"), (a, b))
        page.wait_for_timeout(2500)
        gl = page.evaluate("""() => { const w = document.querySelector('.xm-ringwrap'), r = w.querySelector('.xm-ring');
          return { on: w.classList.contains('gl-on'), svg: w.classList.contains('gl-on') ? getComputedStyle(r.querySelector('.xm-needle')).opacity : getComputedStyle(r).opacity, marks: getComputedStyle(r.querySelector('.xm-mark')).opacity, has: !!(window.NQX && NQX.gl), canvases: document.querySelectorAll('canvas').length,
                   q: window.NQX && NQX.gl && NQX.gl.stats ? JSON.stringify(NQX.gl.stats()).slice(0, 200) : '' }; }""")
        check(f"c. {label}: one ring only: 3D drawn -> the SVG keeps just its hour marks; else the SVG ring", (gl["on"] and gl["svg"] == "0" and gl["marks"] != "0") or (not gl["on"] and gl["svg"] != "0"), gl)
        print("   gl:", gl)
        rows = page.eval_on_selector_all(".xm-lv, .xm-row", "es => es.map(e => e.getBoundingClientRect().height)")
        check(f"c. {label}: ladder + clock rows are >= 40 px tall", rows and min(rows) >= 40, rows)


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:      # noqa: BLE001
        print("SKIP c. browser part:", e)
        return
    os.makedirs(SHOTS, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/nq/lab-market.html"
    KIT = all(os.path.exists(os.path.join(NQ, f)) for f in ("x-design.js", "x-icons.js", "x-gl.js"))   # the shared kit, when it is on this checkout
    print("   kit:", "loaded (?kit=1)" if KIT else "not on this branch (the deck's own look)")
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for w, h in ((390, 844), (1440, 900)):
                for demo in (True, False):
                    label = f"{w} {'demo' if demo else 'real'}"
                    shot = w == 390 or demo
                    pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if shot else 1)
                    errs, methods, cons = [], [], []
                    pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                    pg.on("console", lambda m, cons=cons: cons.append(m.text) if m.type == "error" else None)
                    pg.on("request", lambda r, m=methods: m.append(r.method))
                    pg.route(re.compile(r"https://[^/]*ntfy[^/]*/.*"), lambda r: r.fulfill(status=200, body=""))   # no outside network in the test
                    q = "&".join(x for x in ("demo=1" if demo else "", "kit=1" if KIT else "") if x)
                    pg.goto(base + ("?" + q if q else ""))
                    pg.wait_for_selector(".xm-week", timeout=8000)
                    pg.wait_for_timeout(400)
                    if w == 390 and demo:
                        core(pg)
                    page_checks(pg, label, demo)
                    check(f"c. {label}: no page error, GET only", not errs and set(methods) <= {"GET"}, (errs, set(methods)))
                    check(f"c. {label}: 0 console errors (no 404s)", not [c for c in cons if "ntfy" not in c], cons)
                    if shot:
                        pg.screenshot(path=os.path.join(SHOTS, f"market_{w}_{'demo' if demo else 'real'}{'_full' if w == 390 else ''}.png"), full_page=True)
                    if w == 390 and demo:
                        pg.screenshot(path=os.path.join(SHOTS, "market_390_demo_fold.png"))
                    pg.close()
            # feed {} + a stubbed pc_feed: the deck fetches the PC post itself -> the live price and "LIT done for today"
            stub = ("window.PC_FEED = { calls: 0, fetchLatest: function (o) { window.PC_FEED.calls += 1; window.PC_FEED.url = o && o.feedUrl; var t = Math.floor(Date.now() / 1000) - 60;"
                    " return Promise.resolve({ t: t, price: 27154.75, pc: { glance: { t: t, bots: [{ id: 'lit', wait: 'LIT: done for today (1 trade a day)', lv: [['Asia high', 27200.5, 45.75]] }] } } }); } };")
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.route("**/pc_feed.js*", lambda r: r.fulfill(status=200, content_type="application/javascript", body=stub))
            pg.goto(base); pg.wait_for_selector(".xm-week", timeout=8000); pg.wait_for_timeout(600)
            lv, win = pg.inner_text(".xm-levels"), pg.inner_text(".xm-rows")
            check("c. feed {} + stubbed pc_feed: fetched once, from ../status_feed.json", pg.evaluate("window.PC_FEED.calls") == 1 and pg.evaluate("window.PC_FEED.url").endswith("/status_feed.json"), pg.evaluate("[window.PC_FEED.calls, window.PC_FEED.url]"))
            check("c. feed {} + stubbed pc_feed: the live price 27,154.75 (LIVE, not STALE) + the PC's own sweep level", "27,154.75" in lv and "LIVE" in lv and "Asia high" in lv and "27,084.75" not in lv, lv[:300])
            import datetime as _dt, zoneinfo as _zi
            _h = _dt.datetime.now(_zi.ZoneInfo("America/New_York")).hour
            if 2 <= _h < 15 and _dt.datetime.now(_zi.ZoneInfo("America/New_York")).weekday() < 5:
                check("c. feed {} + stubbed pc_feed: LIT row state done, '02:00 · ..'", "02:00 ·" in win and pg.get_attribute(".xm-bot", "data-state") == "done", win)
            else:
                check("c. feed {} + stubbed pc_feed: the LIT row never says 'open' when done", not re.search(r"LIT\s*open", win), win)
            pg.close()
            # one file missing -> an honest line; everything missing -> the labelled demo
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.route("**/lit_regime.json", lambda r: r.fulfill(status=404, body=""))
            pg.goto(base); pg.wait_for_selector(".xm-wx", timeout=8000)
            w = pg.inner_text(".xm-wx-hud")
            check("c. lit_regime.json missing -> PRESSURE shows '—' + 'no data' (never a made-up regime)", "PRESSURE\n—" in w and "no data" in w, w)
            pg.close()
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.route(re.compile(r".*\.json(\?.*)?$"), lambda r: r.fulfill(status=404, body=""))
            pg.goto(base); pg.wait_for_selector(".xm-week", timeout=8000)
            t = pg.inner_text("#deck")
            check("c. no file reached -> the demo, labelled", "No market files reached" in t and bool(re.search(r"\bDEMO\b", t)), t[:200])
            pg.close()
            br.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    ok = sum(RESULTS)
    print(f"\n{ok}/{len(RESULTS)} passed")
    sys.exit(0 if ok == len(RESULTS) else 1)
