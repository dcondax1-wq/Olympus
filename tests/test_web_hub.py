"""Website Business HQ (tools/web_public/agency/index.html top + hq.js + hq.css + sections.json; 2026-11-20 day-web-hub).
  a. static: the HQ (road, 3 moves, pipeline, how long, services, team, week) sits above the folded lead list (every id still there, in its order);
     hq.js text only, writes its own agency.hq.* keys, sends nothing; wired: Money door (<= 8 shortcuts, Websites), search, Help, What's new
  b. node: the site's search leads to the HQ (the HQ's own maths: tests/test_w26_a_hq.py)
  c. Chromium 390 x 844, the default look + Ivory: no console error, layout shift < 0.01, no sideways scroll, HQ taps >= 44 px; a seeded
     promise becomes the first move, a seeded section summary shows on its row, a week tick survives a reload
    python -X utf8 -m tests.test_web_hub          (WEBHUB_NO_BROWSER=1 skips c; run c under flock -w 2400 /tmp/olympus_browser.lock)
    python -X utf8 -m tests.test_web_hub --shots  (+ research/handoff/2026-11-20/web/hub/*.png, deviceScaleFactor 2)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
AG = os.path.join(WEB, "agency")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-11-20", "web", "hub")
sys.path.insert(0, ROOT)
RES: list = []
CLS_JS = """window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
  .observe({type: 'layout-shift', buffered: true});"""


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"))


def rd(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def part_a():
    html, js, core, css = rd(AG, "index.html"), rd(AG, "hq.js"), rd(AG, "hqcore.js"), rd(AG, "hq.css")
    crm = ['id="heroNum"', 'id="today"', 'id="stages"', 'id="list"', 'id="detail"', 'id="planTable"', 'id="exportBtn"']
    check("a. the HQ comes first, then the whole lead list in its order, folded", html.index('id="hq"') < html.index('<details class="hq-fold hq-crm" id="crm">') < html.index(crm[0])
          and all(html.index(crm[i]) < html.index(crm[i + 1]) for i in range(len(crm) - 1)) and '<script type="module" src="agency.js' in html)
    order = ['class="hq-street"', 'id="hqMoves"', 'id="hqGroups"', 'id="hqStages"', 'id="hqPace"', 'id="hqTeam"', 'id="hqWeek"', 'id="crm"']
    check("a. the order he reads: the road, 3 moves, services, pipeline, how long, team, the week, practice", [html.index(x) for x in order] == sorted(html.index(x) for x in order))
    check("a. this week: 6 rows (Mon-Sat), each with a checkbox and a link", len(re.findall(r'<li data-day="[1-6]"><label><input type="checkbox">', html)) == 6)
    check("a. hq.js: text only, one storage writer, only its own agency.hq.* keys, no POST / beacon / dialling",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|sendBeacon|method:\s*['\"]POST|tel:|sms:|mailto:", js + core)
          and js.count("localStorage.setItem") == 1 and set(re.findall(r"put\(Q\.(\w+)", js)) == {"DEALS_KEY", "MOVES_KEY", "WEEK_KEY", "PICK_KEY", "LOG_KEY"}
          and len(re.findall(r"_KEY = 'agency\.hq\.", core)) == 5)
    street = "\n".join(ln for ln in css.splitlines() if ".hq-street" in ln or ".hq-view" in ln or ".hq-picks" in ln or "linear-gradient(var(--n0)" in ln)
    rest = "\n".join(ln for ln in css.splitlines() if ln not in street.splitlines())
    check("a. hq.css: no raw colour outside the night street (the rest --ag-* / --oly-* tokens)", not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", rest), re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", rest))
    doors = rd(WEB, "olympus", "doors.js")
    money = re.search(r"\{ id: 'money'.*?items: \[(.*?)\],\s*ids:", doors, re.S).group(1)
    n = len(re.findall(r"\{ label:", money))
    check(f"a. Money door: Websites -> agency/, {n} shortcuts (max 8)", "href: 'agency/'" in money and n <= 8, n)
    check("a. web_next's doors.js = the site's (byte-identical)", rd(ROOT, "web_next", "js", "next", "doors.js") == doors)
    h = json.loads(rd(WEB, "hub", "help.json"))
    w = json.loads(rd(WEB, "hub", "whatsnew.json"))
    check("a. Help + What's new carry the HQ (agency/index.html#hq)", any(i["id"] == "websites" and i["link"]["href"] == "../agency/index.html#hq" for i in h["items"])
          and any(i["href"] == "../agency/index.html#hq" for i in w["items"]))


JS = r"""
const G = require(process.argv[1]);
const first = (q) => { const r = G.findAll(q, 8); return r.actions[0] ? r.actions[0].path : r.apps[0] ? r.apps[0].path : '-'; };
console.log(JSON.stringify({ words: Object.fromEntries(['website', '3d site', 'marketing', 'leads', 'audit', 'proposal', 'clients'].map((q) => [q, first(q)])) }));
"""


def part_b():
    try:
        out = subprocess.run(["node", "-e", JS, os.path.join(WEB, "olympus", "gate-catalog.js")], capture_output=True, text=True, timeout=60)
        r = json.loads(out.stdout)
    except Exception as e:  # noqa: BLE001
        check("b. node runs", False, e)
        return
    check("b. search: website, 3d site, marketing, leads, audit, proposal, clients -> the HQ first", all(v == "agency/index.html#hq" for v in r["words"].values()), r["words"])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def part_c(shots):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"[SKIP] c. browser (playwright missing: {e})")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    if shots:
        os.makedirs(SHOTS, exist_ok=True)
    try:
        with sync_playwright() as pw:
            from tests import browser_kit as BK
            br = BK.launch(pw)
            for look in ("agora", "ivory"):
                ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme="dark", device_scale_factor=2 if shots else 1)
                ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.fulfill(status=204, body=""))
                ctx.route(re.compile(r"/agency/my_leads\.json"), lambda r: r.fulfill(status=200, body="{}", content_type="application/json"))   # only on the owner's PC
                ctx.add_init_script(CLS_JS)
                if look != "agora":
                    pre = ctx.new_page()
                    pre.goto(base + "hub/doors.html")
                    pre.wait_for_function("window.OLYMPUS_THEMES && window.OLYMPUS_THEMES.set")
                    pre.evaluate(f"window.OLYMPUS_THEMES.set('{look}')")
                    pre.close()
                errs: list = []
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                pg.goto(base + "agency/index.html")
                pg.wait_for_function("window.AGENCY_HQ && window.AGENCY_HQ.full", timeout=20000)
                pg.wait_for_timeout(600)
                nxt = pg.text_content("#hqMoves .hq-mt")
                nm = pg.locator("#hqMoves li").count()
                wide = pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                small = pg.evaluate("[...document.querySelectorAll('#hq a, #hq button, #hq label')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.height < 44 || r.width < 44); }).length")
                cls = pg.evaluate("window.__cls")
                if shots:
                    pg.screenshot(path=os.path.join(SHOTS, f"hq-top-{'dark' if look == 'agora' else 'light'}.png"))
                    pg.evaluate("document.querySelector('#hqPipe').scrollIntoView({block: 'start'})")
                    pg.wait_for_timeout(200)
                    pg.screenshot(path=os.path.join(SHOTS, f"hq-pipe-{'dark' if look == 'agora' else 'light'}.png"))
                under = pg.evaluate("""(() => { const b = document.querySelector('.oly-ask-btn'); if (!b) return []; const r = b.getBoundingClientRect();
                    return [...document.querySelectorAll('#hq b, #hq small, #hq span, #hq p')].filter((e) => { const q = e.getBoundingClientRect();
                      if (!q.width || !e.textContent.trim()) return false; const rg = document.createRange(); rg.selectNodeContents(e);
                      return [...rg.getClientRects()].some((t) => t.left < r.right && t.right > r.left && t.top < r.bottom && t.bottom > r.top); }).map((e) => e.textContent.slice(0, 30)); })()""")
                check(f"c. {look}: no HQ text sits under the Ask Jarvis button on the first screen", not under, under)
                check(f"c. {look}: 3 moves, the first is {nxt!r}, no sideways scroll, HQ taps >= 44 px, CLS {cls:.3f} < 0.01, no console error",
                      nxt and nm == 3 and wide and small == 0 and cls < 0.01 and not errs, (nxt, wide, small, cls, errs[:3]))
                if look == "agora":
                    pg.evaluate("""(() => { localStorage.setItem('agency.hq.deals.v1', JSON.stringify({ v: 1, deals: { 'you-1': { name: 'Sample Creek Plumbing', stage: 'prop', setup: 1500, monthly: 79, next: '2000-01-03', t: '2000-01-01' } } }));
                        localStorage.setItem('agency.audit.summary', JSON.stringify({ n: 3, label: '3 sites audited', t: 1 }));
                        const s = { v: 1, leads: { w248410324: { stage: 'won', won: '2026-12-01', price: 9999, monthly: 999 } }, log: [] }; localStorage.setItem('agency.crm.v1', JSON.stringify(s)); })()""")
                    pg.reload()
                    pg.wait_for_function("window.AGENCY_HQ && window.AGENCY_HQ.full", timeout=20000)
                    nxt2, aud = pg.text_content("#hqMoves .hq-mt"), pg.text_content('[data-sec="audit"] small')
                    check(f"c. a promise he wrote down is the first move ({nxt2!r}); a seeded Audit summary shows on its row ({aud!r})", nxt2 == "Follow up with Sample Creek Plumbing" and aud == "3 sites audited", (nxt2, aud))
                    check("c. a win in the practice city adds no dollar to the road", pg.text_content("#hqMrr") == "$0", pg.text_content("#hqMrr"))
                    pg.evaluate("document.getElementById('hqWeekFold').open = true")
                    look = pg.evaluate("[...document.querySelectorAll('#hqView .shop')].map((g) => g.dataset.look)")
                    check(f"c. the street: {len(look)} shops, no two alike, none lit before a client pays", len(look) == 17 and len(set(look)) == 17 and pg.locator("#hqView .lit").count() == 0, look)
                    pg.evaluate("""(() => { const k = 'agency.hq.deals.v1', s = JSON.parse(localStorage.getItem(k)); s.deals['you-1'].stage = 'won'; s.deals['you-1'].won = '2026-12-01'; localStorage.setItem(k, JSON.stringify(s)); window.dispatchEvent(new StorageEvent('storage', { key: k })); })()""")
                    check("c. a client he entered lights exactly one shop", pg.locator("#hqView .lit").count() == 1, pg.locator("#hqView .lit").count())
                    say, cond = pg.text_content("#hqPlanSay"), pg.text_content("#hqPlanIf")
                    check("c. months to $5,000 say estimate, the assumptions right under it", say.startswith("Estimate: ") and "every month" in cond and "3% of clients leave" in cond and "calls a month" in cond, (say, cond))
                    check("c. one line makes everything for a client, with a copy button", pg.text_content("#hqLine") == "python -m agency.deliver intake.json --out client" and pg.locator("#hqLineCopy").count() == 1)
                    tiny = pg.evaluate("""[...document.querySelectorAll('nav.oc-tabbar span, .hq *')].filter((e) => e.childElementCount === 0 && e.textContent.trim() && e.getBoundingClientRect().width > 2 && parseFloat(getComputedStyle(e).fontSize) < 13).map((e) => e.textContent.slice(0, 30))""")
                    check("c. no text under 13 px, the six tabs included", not tiny, tiny)
                    pg.check('#hqWeek li[data-day="3"] input')
                    pg.reload()
                    pg.wait_for_function("window.AGENCY_HQ && window.AGENCY_HQ.full", timeout=20000)
                    check("c. a week tick survives a reload (this phone)", pg.is_checked('#hqWeek li[data-day="3"] input')
                          and "1 of 6" in pg.text_content("#hqWeekCount"), pg.text_content("#hqWeekCount"))
                    check("c. the CRM below still works (its list and Call today are drawn)", pg.evaluate("window.AGENCY && window.AGENCY.ready()")
                          and pg.eval_on_selector_all("#list > *", "e => e.length") > 0)
                ctx.close()
            br.close()
    finally:
        srv.shutdown()


def main():
    part_a()
    part_b()
    if not os.environ.get("WEBHUB_NO_BROWSER"):
        part_c("--shots" in sys.argv)
    n = sum(RES)
    print(f"\nweb_hub: {n}/{len(RES)} " + ("ALL PASS" if n == len(RES) else "FAILED"))
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
