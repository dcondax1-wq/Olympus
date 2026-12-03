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
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash", "market")
RESULTS = []
DEMO_NOW = 1796390880          # Fri 2026-12-04 08:28:00 ET


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def static():
    js = open(os.path.join(NQ, "x-market.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "x-market.css"), encoding="utf-8").read()
    lab = open(os.path.join(NQ, "lab-market.html"), encoding="utf-8").read()
    for f, src in (("x-market.js", js), ("x-market.css", css), ("lab-market.html", lab)):
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown / olive", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
        check(f"a. {f}: futures only (no Yahoo / CFD)", not re.search(r"yahoo|\bcfd\b|\^NDX|\^GSPC", src, re.I))
    code = re.sub(r"//[^\n]*", "", js)
    check("a. x-market.js: ES5 (no arrow / let / const / template strings)", not re.search(r"=>|\blet\s|\bconst\s|`", code))
    check("a. x-market.js: one window.NQX.market with mount + core", "NQX.market = { mount: mount, core: CORE" in js)
    check("a. x-market.js: BLITZ filter on every bot list", js.count("HIDE.test(") >= 4)
    check("a. x-market.css: black, violet #9d59ee, gold #f1c14b, mint #77db89, reduced motion, 44 px rows",
          all(c in css for c in ("#000", "#9d59ee", "#f1c14b", "#77db89")) and "prefers-reduced-motion" in css and "min-height:44px" in css)
    check("a. lab-market.html: loads x-design (v5 design system) then x-market", re.findall(r'(?:src|href)="([^"]+)"', lab) == ["x-design.css?v=1", "x-market.css?v=1", "x-design.js?v=1", "x-market.js?v=1"])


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
  const lad = C.ladder({ price: 26930.5, t: now, src: 'PC price' }, { built_at: '2026-12-04T11:20:00Z', market: { prior_day: { day: '2026-12-03', high: 27012.25, low: 26788 }, levels: [{ name: 'PDH', price: 27012.25 }, { name: 'PWL', price: 26520 }] } }, null,
    { live: { pc: { glance: { bots: [{ id: 'lit', lv: [['Asia high', 26975.75, 45.25]] }, { id: 'blitz', lv: [['BLITZ lvl', 26950, 20]] }] } } } }, now);
  out.lad = lad.map(r => r.name + '@' + r.price + ':' + r.kind);
  out.hol = C.holidays(cal, now).map(h => h.text);
  out.week = C.week(null, null, cal, C.etEpoch('2026-12-23', 600), []).map(d => d.ymd + ':' + d.market);
  out.age = [C.ageText(30), C.ageText(600), C.ageText(7200), C.ageText(3 * 86400)];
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
    check("b. ladder: high -> low with the price row, the LIT sweep level, prior-day H/L, no BLITZ",
          "NQ now" in names and "Asia high" in names and "Prior day high" in names and "Prior day low" in names and not any("BLITZ" in n for n in names)
          and names.index("Prior day high") < names.index("Asia high") < names.index("NQ now") < names.index("Prior day low"), o["lad"])
    check("b. ladder: PDH from two sources shown once", names.count("Prior day high") == 1, names)
    check("b. CME calendar: Dec 24 half day, Dec 25 closed", o["hol"] == ["Thu Dec 24: half day, halt 13:15 ET", "Fri Dec 25: CME closed, no session"], o["hol"])
    check("b. week strip skips the weekend and marks the holiday", o["week"][:3] == ["2026-12-23:open", "2026-12-24:early", "2026-12-25:closed"] and o["week"][3] == "2026-12-28:open", o["week"])
    check("b. trading days behind: same day 0, yesterday 0, Fri->Mon 0 (weekend), Nov 27->Dec 3 = 3 (STALE)", o["behind"] == [0, 0, 0, 3], o["behind"])
    check("b. age / countdown text", o["age"] == ["just now", "10 min old", "2 h old", "3 days old"] and o["dur"] == ["1:05", "1h 02m", "1d 1h"], (o["age"], o["dur"]))


def page_checks(page, label, demo):
    txt = page.inner_text("#deck")
    for want in ("SESSION CLOCK", "NEXT NEWS", "KEY LEVELS", "REGIME AND TARGET", "WEEK AHEAD"):
        check(f"c. {label}: card '{want}'", want in txt.upper(), txt[:300])
    check(f"c. {label}: never BLITZ / account ids", not re.search(r"blitz|acct[a-z]*\d|@gmail", txt, re.I), re.findall(r"(?i)blitz|acct\w+", txt))
    check(f"c. {label}: no sideways scroll", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    if not demo:
        check(f"c. {label}: real files older than a trading day carry a STALE chip with their date", page.locator(".x-age--stale").count() >= 1 and "STALE · " in txt, txt[:200])
    if demo:
        band = page.inner_text(".xm-band")
        check(f"c. {label}: red news band inside the jobs-report window", "NEWS WINDOW" in band and "Non-Farm" in band and "in" in page.get_attribute(".xm-band", "class"), band)
        check(f"c. {label}: roll banner", "CONTRACT ROLL" in txt and "Wed Dec 9" in txt, txt[:400])
        check(f"c. {label}: VIX band drives the target in $", "329 pts ($658/MNQ)" in txt, re.findall(r"LIT target[^\n]*", txt))
        check(f"c. {label}: the hub's usual move in $ first", "Usual first hour: $390/MNQ (195 pts" in txt)
        check(f"c. {label}: DEMO label", "DEMO DATA" in txt)
        a = page.inner_text(".xm-now"); page.wait_for_timeout(1300); b = page.inner_text(".xm-now")
        check(f"c. {label}: the clock ticks", a != b and a.startswith("08:2"), (a, b))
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
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for w, h in ((390, 844), (1440, 900)):
                for demo in (True, False):
                    label = f"{w} {'demo' if demo else 'real'}"
                    shot = w == 390 or demo
                    pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if shot else 1)
                    errs, methods = [], []
                    pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                    pg.on("request", lambda r, m=methods: m.append(r.method))
                    pg.goto(base + ("?demo=1" if demo else ""))
                    pg.wait_for_selector(".xm-week", timeout=8000)
                    pg.wait_for_timeout(400)
                    if w == 390 and demo:
                        core(pg)
                    page_checks(pg, label, demo)
                    check(f"c. {label}: no page error, GET only", not errs and set(methods) <= {"GET"}, (errs, set(methods)))
                    if shot:
                        pg.screenshot(path=os.path.join(SHOTS, f"market_{w}_{'demo' if demo else 'real'}{'_full' if w == 390 else ''}.png"), full_page=True)
                    if w == 390 and demo:
                        pg.screenshot(path=os.path.join(SHOTS, "market_390_demo_fold.png"))
                    pg.close()
            # one file missing -> an honest line; everything missing -> the labelled demo
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.route("**/lit_regime.json", lambda r: r.fulfill(status=404, body=""))
            pg.goto(base); pg.wait_for_selector(".xm-regime", timeout=8000)
            check("c. lit_regime.json missing -> 'file not reached' in its chip", "file not reached" in pg.inner_text(".xm-regime"))
            pg.close()
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.route(re.compile(r".*\.json(\?.*)?$"), lambda r: r.fulfill(status=404, body=""))
            pg.goto(base); pg.wait_for_selector(".xm-week", timeout=8000)
            t = pg.inner_text("#deck")
            check("c. no file reached -> the demo, labelled", "No market files reached" in t and "DEMO DATA" in t, t[:200])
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
