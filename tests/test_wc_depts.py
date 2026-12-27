"""THE PLANNER departments (day-wcmd 2026-12-14, owner: "Get this working now"; restyled night 12-17, owner: "more organized ... easily
read and accessible"): Later (#tasks, the backlog), Goals (reference 05), the More hub and its 12 department pages.
renaissance/wctasks.js + wcgoals.js + wcmore.js + wccore.js (pure) + wcdepts.css, on the shell planner.html / planner.js.

    python -X utf8 -m tests.test_wc_depts          (about 3 min; the browser part under the lock when run by tests/run_area.py)

a. static: the four modules and the sheet exist, planner.html links wcdepts.css?v=5, no markup from data (no innerHTML / outerHTML /
   insertAdjacentHTML), every storage access sits on a try line, none of the new files names the hidden bot, the sheet keeps to the
   monochrome tokens (no serif, no 3D, no glow), wccore.js imports nothing (pure).
b. node, wccore.js: normExec drops odd rows, clips text, caps every list (decisions 300, opportunities 300, development 200, options 6),
   keeps main only as a goal / project link; exportAll / importAll round trip every ren.planner.* key (no .bad copies, no backup slot,
   old two-part exports still import, a foreign file is refused); the roadmap numbers milestones with "depends on" and done / now / next;
   analytics stays honest (not enough until two active weeks); payout rows never carry an account id; the pipeline sums; repo Decide
   cards keep only open / waiting / later.
c. Chromium 390x844 @2x (New York, the clock pinned to noon): on a NEW phone #tasks (Later), #goals, #more and every #more/<id> render
   with the right title, 0 console errors, no sideways scroll, every tap >= 44 px, the readability rules (no text under 12 px, names never
   cut off, rows >= 48 px, one column) and a finished empty state with its add button; then add -> appears -> survives a reload for Later
   (a dated task on Upcoming), Goals, Projects, Habits, Financial Goals (savings), Notes, Decisions, Opportunities, Personal Development and
   Reviews; Settings exports every planner key and imports a backup; with entries + a FIXTURE PC report Later = Upcoming · Inbox · Waiting ·
   Someday · Done with the overdue ones linked to Today, Goals shows the reference-05 overview (main goal, 4 / 6 milestones, roadmap 1-6
   with depends-on, weekly alignment, no back chevron on a top-level page) and Financial Goals the payout rows with no account id anywhere.
"""
from __future__ import annotations

import datetime as D
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
MINE = ("wctasks.js", "wcgoals.js", "wcmore.js", "wccore.js", "wcdepts.css")
DEPTS = ["calendar", "projects", "focus", "habits", "finance", "notes", "decisions", "reviews", "opportunities", "analytics", "growth", "settings"]
TITLES = {"calendar": "Calendar", "projects": "Projects", "focus": "Focus", "habits": "Habits", "finance": "Financial Goals", "notes": "Notes",
          "decisions": "Decisions", "reviews": "Reviews", "opportunities": "Opportunities", "analytics": "Analytics", "growth": "Personal Development",
          "settings": "Settings"}
TZ = "America/New_York"
# night 12-17 readability rules on the department pages (#view .wd-page): no text under 12 px; names wrap (never cut with an ellipsis or a
# line clamp); rows >= 48 px; the two-column grids are ONE column on a phone
READ = """() => {
  const out = { small: [], cut: [], rows: [], cols: [] };
  const v = document.querySelector('#view .wd-page'); if (!v) return { nopage: [1] };
  for (const e of v.querySelectorAll('*')) {
    if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    if (parseFloat(cs.fontSize) < 11.95) out.small.push(e.tagName + '.' + e.className + ' ' + cs.fontSize);
  }
  for (const e of v.querySelectorAll('.wc-row .t, .wd-mst .t, .wd-rt .t, .wd-pt b, .wd-mtx h3, .wc-ph h3, .wd-dt .t')) {
    const cs = getComputedStyle(e); if (!e.getBoundingClientRect().width) continue;
    if ((cs.textOverflow === 'ellipsis' && cs.whiteSpace === 'nowrap') || (cs.webkitLineClamp && cs.webkitLineClamp !== 'none') || (e.scrollWidth > e.clientWidth + 1 && cs.overflow !== 'visible'))
      out.cut.push(e.textContent.trim().slice(0, 40));
  }
  for (const e of v.querySelectorAll('.wc-row')) { const h = e.getBoundingClientRect().height; if (h && h < 47.5) out.rows.push(Math.round(h) + ' ' + e.textContent.trim().slice(0, 30)); }
  for (const g of v.querySelectorAll('.wc-grid2')) if (new Set([...g.children].map((c) => Math.round(c.getBoundingClientRect().left))).size > 1) out.cols.push(g.className);
  return Object.fromEntries(Object.entries(out).filter(([, x]) => x.length)); }"""


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------ a. static
def static():
    have = {f: os.path.exists(os.path.join(REN, f)) for f in MINE}
    check("a. the department files exist (wctasks / wcgoals / wcmore / wccore .js, wcdepts.css)", all(have.values()), have)
    if not all(have.values()):
        return
    html = read("planner.html")
    check("a. planner.html links wcdepts.css?v=5 after wc.css (the lead wires it)", 'href="wcdepts.css?v=5"' in html and html.find("wc.css?v=") < html.find("wcdepts.css?v=5"),
          re.findall(r'href="[^"]*\.css[^"]*"', html))
    js = {f: read(f) for f in MINE if f.endswith(".js")}
    bad = {f: n for f, s in js.items() for n in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write") if n in s}
    check("a. no markup from data: values go in with textContent (h(..., { text })), never innerHTML", not bad, bad)
    lines = [(f, ln) for f, s in js.items() for ln in s.splitlines() if "localStorage." in ln and "try {" not in ln]
    check("a. every storage access sits inside try { } (private mode, full storage: the page still draws)", not lines, lines[:3])
    try:
        from tests.test_no_blitz_public import RX
    except Exception:  # pragma: no cover
        RX = None
    hits = {f: len(RX.findall(read(f))) for f in MINE} if RX else {}
    check("a. the new files never name the hidden bot (tests.test_no_blitz_public's pattern)", RX is not None and not any(hits.values()), hits)
    css = read("wcdepts.css")
    look = re.findall(r"serif|perspective|rotate[XYZ3]|text-shadow|#9d59ee|#4baff1|Orbitron|neon", css, re.I)
    check("a. wcdepts.css keeps the Executive Monochrome look (no serif, no 3D, no glow, no Olympus-night colours)", not look, look)
    check("a. wccore.js is pure (no imports, no DOM, no storage)", not re.search(r"^\s*import\b", js["wccore.js"], re.M) and "document." not in js["wccore.js"] and "localStorage" not in js["wccore.js"])
    exp = re.findall(r"export const DEPTS = \{([^}]*)\}", js["wcmore.js"])
    keys = re.findall(r"(\w+)\s*:", exp[0]) if exp else []
    check("a. wcmore.js DEPTS = the 12 department ids the shell routes (#more/<id>)", sorted(keys) == sorted(DEPTS), keys)


# ------------------------------------------------------------------------------------------------ b. node
HARNESS = r"""
const W = await import(process.argv[2]);
const out = {};
const junk = { kind: 'x', decisions: [null, 7, 'a', { q: '' }, { q: 'Q'.repeat(400), options: ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'], status: 'weird', review: '2026-02-30' }],
  opps: [{ title: 'Deal', value: '-5', chance: 140, stage: 'zzz' }, { title: '' }, 3], dev: [{ title: 'Book', total: 300, cur: 999, kind: 'book' }], main: { kind: 'task', id: 't1' } };
const n = W.normExec(junk);
out.norm = { dec: n.decisions.length, qlen: n.decisions[0].q.length, opts: n.decisions[0].options.length, st: n.decisions[0].status, rev: n.decisions[0].review,
  opps: n.opps.length, chance: n.opps[0].chance, stage: n.opps[0].stage, value: n.opps[0].value, dev: n.dev.length, cur: n.dev[0].cur, main: n.main, kind: n.kind };
out.blank = JSON.stringify(W.normExec(null)) === JSON.stringify(W.normExec('garbage'));
const many = { decisions: Array.from({ length: 500 }, (_, i) => ({ q: 'q' + i })), opps: Array.from({ length: 500 }, (_, i) => ({ title: 'o' + i })), dev: Array.from({ length: 500 }, (_, i) => ({ title: 'd' + i })) };
const m2 = W.normExec(many);
out.caps = [m2.decisions.length, m2.opps.length, m2.dev.length, W.CAPS.decisions, W.CAPS.opps, W.CAPS.dev];
out.mainGoal = W.normExec({ main: { kind: 'goal', id: 'g1' } }).main;
// backup of every planner key
const ent = [['ren.planner.tasks', '[{"id":"t1","text":"a"}]'], ['ren.planner.v2', '{"goals":[]}'], ['ren.planner.exec', JSON.stringify(W.blankExec())],
  ['ren.planner.tasks.bad', 'oops'], ['ren.planner.backup', '{}'], ['ren.planner.theme', 'light'], ['other.key', '1']];
const ex = W.exportAll(ent, 1765000000000);
out.exp = { kind: ex.kind, keys: Object.keys(ex.keys).sort() };
const back = W.importAll(JSON.parse(JSON.stringify(ex)));
out.imp = { ok: back.ok, n: back.n, same: JSON.stringify(back.keys) === JSON.stringify(ex.keys) };
out.foreign = W.importAll({ kind: 'something-else', keys: { 'ren.planner.tasks': '[]' } }).ok;
out.broken = W.importAll({ kind: W.ALL_KIND, keys: { 'ren.planner.tasks': '{not json', 'evil.key': '1' } });
const old = W.importAll({ kind: 'olympus-planner', tasks: [{ id: 't9', text: 'old one' }], state: { goals: [] } });
out.old = { ok: old.ok, keys: Object.keys(old.keys || {}).sort() };
// roadmap
const R = W.roadmap([{ id: 'm1', text: 'Design', due: '2025-01-27', done: true }, { id: 'm2', text: 'Build', due: '2025-02-10', done: true },
  { id: 'm3', text: 'Test', due: '2025-02-24' }, { id: 'm4', text: 'Launch', due: '2025-03-31' }], '2025-01-20');
out.road = R.map((s) => [s.n, s.text, s.dep || '', s.state, s.from, s.to]);
// analytics
const tdy = '2026-12-14';
out.ana0 = (({ enough, activeWeeks, onTimePct }) => ({ enough, activeWeeks, onTimePct }))(W.analytics([], { habits: [], habitLog: {}, focus: [] }, tdy, 8));
const ms = (d) => Date.parse(d + 'T15:00:00Z');
const tasks = [{ id: 'a', text: 'a', done: true, doneAt: ms('2026-12-02'), due: '2026-12-03' }, { id: 'b', text: 'b', done: true, doneAt: ms('2026-12-09'), due: '2026-12-08' },
  { id: 'c', text: 'c', done: true, doneAt: ms('2026-12-10'), due: '2026-12-12' }, { id: 'd', text: 'd', done: false, due: '2026-12-01' }];
const A2 = W.analytics(tasks, { habits: [], habitLog: {}, focus: [] }, tdy, 8);
out.ana = { enough: A2.enough, active: A2.activeWeeks, total: A2.total.done, onTime: A2.onTimePct, rows: A2.rows.length };
// payout rows: names only, never an account id
const M = { accounts: [{ id: 'lit', name: 'LIT', kind: 'eval', profit: 1234, goal: 3000, toGo: 1766, goalWord: 'to pass' },
  { id: 'atlas', name: 'ATLAS', kind: 'funded', profit: 777, goal: 1350, toGo: 573, goalWord: 'to the first payout' },
  { id: 'x9', name: 'MFFUEVAL123456789', kind: 'eval', profit: 10, goal: 3000, toGo: 2990, goalWord: 'to pass' }] };
const P = W.payoutRows(M, 'Zlarior');
out.pay = P.map((r) => r.name);
out.payText = JSON.stringify(P);
// pipeline
const S = W.oppStats([{ title: 'A', value: 1000, chance: 50, stage: 'talking' }, { title: 'B', value: 400, chance: 25, stage: 'lead', due: '2026-12-01' },
  { title: 'C', value: 900, chance: 100, stage: 'won', closed: '2026-11-01' }, { title: 'D', value: 300, stage: 'lost' }].map((x) => W.normOpp(x)), tdy);
out.opp = { open: S.open, pipeline: S.pipeline, weighted: S.weighted, won: S.won, wonUsd: S.wonUsd, overdue: S.overdue };
// the repo Decide cards
const RD = W.repoDecisions({ updated: '2026-12-07', items: [{ id: 'd1', question: 'Q1', status: 'open' }, { id: 'd2', question: 'Q2', status: 'waiting' }, { id: 'd3', question: 'Q3', status: 'later' },
  { id: 'd4', question: 'Q4', status: 'yes' }, { id: 'd5', question: 'Q5', status: 'superseded' }, { id: 'd6', question: 'Q6', status: 'done' }] });
out.dec = { live: RD.live.map((d) => d.q), open: RD.open, answered: RD.answered, updated: RD.updated };
out.range = [W.range('2025-01-20', '2025-03-31'), W.md('2027-01-13', '2026-12-14'), W.wmd('2025-01-24')];
console.log(JSON.stringify(out));
"""


def node_core():
    exe = shutil.which("node")
    if not exe:
        return None
    tmp = tempfile.mkdtemp(prefix="wcd-")
    try:
        core = os.path.join(tmp, "wccore.mjs")
        shutil.copy(os.path.join(REN, "wccore.js"), core)
        hp = os.path.join(tmp, "harness.mjs")
        with open(hp, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, hp, "file://" + core], capture_output=True, text=True, timeout=120)
        if r.returncode:
            return {"_error": r.stderr[-800:]}
        return json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def nodechecks():
    o = node_core()
    if o is None:
        check("b. node is installed (wccore.js checks)", False, "no node")
        return
    if "_error" in o:
        check("b. wccore.js runs under node", False, o["_error"])
        return
    n = o["norm"]
    check("b. normExec drops odd rows (null, numbers, strings, empty titles) and clips: question <= 160, options <= 6, unknown status -> open, bad day -> ''",
          n["dec"] == 1 and n["qlen"] == 160 and n["opts"] == 6 and n["st"] == "open" and n["rev"] == "" and n["opps"] == 1, n)
    check("b. normExec bounds numbers: chance 0-100, an unknown stage -> lead, a negative value -> none, progress never above its total",
          n["chance"] == 100 and n["stage"] == "lead" and n["value"] is None and n["dev"] == 1 and n["cur"] == 300, n)
    check("b. normExec keeps main only as a goal / project link (a task link is dropped), the store kind is fixed, junk -> a blank store",
          n["main"] is None and o["mainGoal"] == {"kind": "goal", "id": "g1"} and n["kind"] == "olympus-planner-exec" and o["blank"], (n["main"], o["mainGoal"]))
    c = o["caps"]
    check("b. caps: decisions 300, opportunities 300, development 200 (the newest kept)", c == [300, 300, 200, 300, 300, 200], c)
    check("b. exportAll keeps every ren.planner.* key except the .bad copies and the backup slot (tasks, v2, exec, theme), nothing else",
          o["exp"]["kind"] == "olympus-planner-all" and o["exp"]["keys"] == ["ren.planner.exec", "ren.planner.tasks", "ren.planner.theme", "ren.planner.v2"], o["exp"])
    check("b. importAll round-trips an export exactly; a foreign file is refused; unreadable JSON and outside keys are skipped",
          o["imp"] == {"ok": True, "n": 4, "same": True} and o["foreign"] is False and not (o["broken"].get("keys") or {}).get("evil.key")
          and "ren.planner.tasks" not in (o["broken"].get("keys") or {}), (o["imp"], o["foreign"], o["broken"]))
    check("b. an older planner export (tasks + state) still imports into the two planner keys", o["old"] == {"ok": True, "keys": ["ren.planner.tasks", "ren.planner.v2"]}, o["old"])
    r = o["road"]
    check("b. the roadmap numbers the milestones by date, each depends on the one before, done / now / next, ranges from the start day",
          [x[0] for x in r] == [1, 2, 3, 4] and r[0][2] == "" and r[2][2] == "Build" and [x[3] for x in r] == ["done", "done", "now", "next"]
          and r[0][4] == "2025-01-20" and r[1][4] == "2025-01-28", r)
    check("b. analytics is honest: nothing entered -> not enough, no on-time share", o["ana0"] == {"enough": False, "activeWeeks": 0, "onTimePct": None}, o["ana0"])
    a = o["ana"]
    check("b. analytics from his entries: 3 finished tasks over 2 weeks -> enough, 8 weekly rows, on time 67%", a == {"enough": True, "active": 2, "total": 3, "onTime": 67, "rows": 8}, a)
    check("b. payout rows carry names only (the bot's name, ATLAS funded, 'Eval account N'), never an account id",
          o["pay"][:2] == ["Zlarior 50K eval", "ATLAS funded 25K"] and re.fullmatch(r"Eval account \d+", o["pay"][2] or "") and "123456789" not in o["payText"], o["pay"])
    check("b. the pipeline: 2 open, $1,400 total, $600 weighted, 1 won ($900), 1 overdue next step", o["opp"] == {"open": 2, "pipeline": 1400, "weighted": 600, "won": 1, "wonUsd": 900, "overdue": 1}, o["opp"])
    check("b. Decide cards from business/decisions.json: only open / waiting / later listed, the answered and replaced counted",
          o["dec"]["live"] == ["Q1", "Q2", "Q3"] and o["dec"]["open"] == 1 and o["dec"]["answered"] == 3 and o["dec"]["updated"] == "2026-12-07", o["dec"])
    check("b. dates read like the references: 'Jan 20 – Mar 31, 2025', 'Jan 13, 2027' (another year), 'Fri, Jan 24'", o["range"] == ["Jan 20 – Mar 31, 2025", "Jan 13, 2027", "Fri, Jan 24"], o["range"])


# ------------------------------------------------------------------------------------------------ c. browser
def fixture():
    t0 = D.date(2026, 12, 14)

    def d(k):
        return (t0 + D.timedelta(days=k)).isoformat()
    goal = {"id": "g1", "level": "quarter", "title": "Launch the trading course", "why": "A second income line.", "deadline": "2027-03-31", "created": "2026-11-20",
            "milestones": [{"text": "Outline", "due": d(-20), "done": True}, {"text": "Platform", "due": d(-12), "done": True}, {"text": "Module 1", "due": d(-2), "done": True},
                           {"text": "Modules 2-3", "due": d(5), "done": True}, {"text": "Beta", "due": d(30)}, {"text": "Public launch", "due": "2027-03-31"}]}
    tasks = [{"id": "t1", "text": "Write the module 4 script", "due": d(0), "prio": 1, "goal": "g1", "status": ""},
             {"id": "t2", "text": "Answer the support ticket", "status": "waiting", "waitFor": "Support", "goal": "g1"},
             {"id": "t3", "text": "Renew the car insurance", "due": d(-2), "status": ""}]
    return {"ren.planner.tasks": json.dumps(tasks), "ren.planner.v2": json.dumps({"goals": [goal]})}


def browser():
    from tests import test_ascend_bots as TB      # a FIXTURE PC report (the 50K eval + ATLAS funded)
    noon = D.datetime(2026, 12, 14, 12, 0, tzinfo=ZoneInfo(TZ))
    lite = TB.fixtures(int(noon.timestamp()) - 60)[0]
    home = {"board": lite["board"], "live": {"pc": {"t": lite["t"]}}}
    srv, origin = AK.serve(overrides={"/home.json": json.dumps(home)})
    feed = TB.ndjson(lite)
    css = read("wcdepts.css")
    try:
        with AK.browser() as br:
            _nc = br.new_context

            def pinned(*a, **k):
                k.setdefault("timezone_id", TZ)
                k.setdefault("locale", "en-US")
                c = _nc(*a, **k)
                c.clock.install(time=noon)
                return c
            br.new_context = pinned

            def opened(p, route=None):
                if route is None:
                    p.reload(wait_until="load")
                else:
                    p.goto(f"{origin}/renaissance/planner.html#{route}", wait_until="load")
                p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
                if not p.evaluate("() => !!document.querySelector('link[href*=\"wcdepts.css\"]')"):
                    p.add_style_tag(content=css)      # until the lead links it: the rest is still checked with the real sheet
                p.wait_for_timeout(900)
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")

            def view_text(p):
                return p.evaluate("() => (document.getElementById('view') || {}).innerText || ''")

            def sheet_save(p, label="Save"):
                p.locator("#sheet").get_by_role("button", name=label, exact=True).first.click()
                p.wait_for_timeout(500)

            # 0. a new phone with the parts on (12-26): the three departments a part took over open its page
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, storage=None, mock={TB.TOPIC: feed})
            took = []
            for r, to, title in (("more/focus", "#x/focus", "Focus"), ("more/habits", "#x/habits", "Habits"), ("more/reviews", "#x/review", "Review")):
                opened(p, r)
                x = (p.evaluate("() => location.hash"), p.evaluate("() => document.getElementById('wcTitle').textContent"), AK.no_sideways(p), AK.taps(p)[:4], bool(view_text(p).strip()), list(errs))
                errs.clear()
                if x != (to, title, True, [], True, []):
                    took.append((r, x))
            check("c. a new phone, parts on: #more/focus, #more/habits and #more/reviews open the part's page with its title, 0 errors, no sideways scroll, taps >= 44 px", not took, took)
            ctx.close()

            # 1. a new phone: every route
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, storage=AK.PLANNER_OLD, mock={TB.TOPIC: feed})   # the parts pages have their own suites; the pin that they open is below
            rows = []
            for r in ["tasks", "goals", "more"] + ["more/" + x for x in DEPTS]:
                opened(p, r)
                want = {"tasks": "Later", "goals": "Goals", "more": "More"}.get(r) or TITLES[r.split("/")[1]]
                t = p.evaluate("() => (document.getElementById('wcTitle') || {}).textContent")
                page_ok = p.evaluate("() => !!document.querySelector('#view .wd-page')")
                taps = AK.taps(p)
                side = AK.no_sideways(p)
                rows.append((r, t == want, page_ok, side, taps[:4], list(errs), p.evaluate(READ)))
                errs.clear()
            bad = [x[:6] for x in rows if not (x[1] and x[2] and x[3] and not x[4] and not x[5])]
            check(f"c. a new phone: #tasks (Later), #goals, #more and the 12 #more/<id> pages render with their title, 0 console errors, no sideways scroll, taps >= 44 px ({len(rows)} routes)",
                  not bad, bad[:3])
            unread = {x[0]: x[6] for x in rows if x[6]}
            check("c. readable on a new phone: no text under 12 px, names never cut off, rows >= 48 px, one column at 390 px (every route)", not unread, unread)
            opened(p, "more")
            hub = p.evaluate("() => [...document.querySelectorAll('.wd-dept[data-dept]')].map((b) => b.dataset.dept)")
            check("c. the More hub lists the 12 departments in 4 groups, each a 44 px row that opens #more/<id>",
                  sorted(hub) == sorted(DEPTS) and p.locator(".wd-grp-p").count() == 4, hub)
            ht = p.evaluate("() => (document.getElementById('main') || {}).innerText || ''")   # the shell's note sits under the view (night 12-17)
            check("c. the More hub says where things are saved once (the shell's line), not twice",
                  "Everything you enter is saved on this phone only" not in ht and ht.count("Saved on this phone") == 1, ht.count("Saved on this phone"))
            p.locator('.wd-dept[data-dept="finance"]').click()
            p.wait_for_timeout(700)
            check("c. a department row opens its page (#more/finance -> Financial Goals, a back link to More)",
                  p.evaluate("() => location.hash") == "#more/finance" and p.evaluate("() => document.getElementById('wcTitle').textContent") == "Financial Goals"
                  and p.evaluate("() => !document.getElementById('wcBack').hidden"))

            empties = {}
            for r, txt in [("tasks", "Nothing scheduled ahead"), ("goals", "Set the one goal this week serves."), ("more/notes", "No notes yet."),
                           ("more/opportunities", "No open opportunities."), ("more/growth", "Nothing in progress yet."), ("more/analytics", "Not enough entries yet.")]:
                opened(p, r)
                empties[r] = txt in view_text(p) and p.locator("#view .wd-empty .wc-btn, #view .wc-empty .wc-btn").count() > 0
            check("c. empty pages show a finished empty state with its add button (Later, Goals, Notes, Opportunities, Development, Analytics)", all(empties.values()), empties)
            opened(p, "goals")
            check("c. Goals is a top-level page: no back chevron in its head row (only sub-pages have one)", p.locator("#view .wd-goals .wd-back").count() == 0
                  and p.locator("#view .wd-head .wd-new").count() == 1)

            # 2. add -> appears -> survives a reload
            res = {}
            opened(p, "tasks")
            p.locator("#wdQa").fill("Call the bank friday")     # Mon Dec 14 -> Fri Dec 18: Later's Upcoming
            p.locator("#wdQa").press("Enter")
            p.wait_for_timeout(500)
            res["tasks"] = "Call the bank" in view_text(p) and "Friday, December 18" in view_text(p)
            opened(p)
            res["tasks"] = res["tasks"] and "Call the bank" in view_text(p)

            opened(p, "goals")
            p.locator("#view").get_by_role("button", name="New goal", exact=True).first.click()
            p.wait_for_timeout(400)
            p.locator("#sheet input[aria-label='Goal']").fill("Pass the 50K eval")
            sheet_save(p, "Create goal")
            opened(p, "goals")
            res["goals"] = p.locator(".wd-main h3").first.text_content() == "Pass the 50K eval"
            opened(p)
            res["goals"] = res["goals"] and p.locator(".wd-main h3").first.text_content() == "Pass the 50K eval"

            opened(p, "more/projects")
            p.locator("#view").get_by_role("button", name="+ New project", exact=True).first.click()
            p.wait_for_timeout(400)
            p.locator("#sheet input[aria-label='Project name']").first.fill("Home office")
            sheet_save(p, "Create project")
            opened(p, "more/projects")
            opened(p)
            res["projects"] = "Home office" in view_text(p)

            opened(p, "more/habits")
            p.locator("#view input[placeholder='New habit']").fill("Walk 20 min")
            p.locator("#view").get_by_role("button", name="Add habit").first.click()
            p.wait_for_timeout(400)
            opened(p)
            res["habits"] = "Walk 20 min" in view_text(p)

            def via_sheet(route, opener, fills, save="Save", expect=None):
                opened(p, route)
                p.locator("#view").get_by_role("button", name=opener, exact=True).first.click()
                p.wait_for_timeout(400)
                for sel, val in fills:
                    p.locator("#sheet " + sel).first.fill(val)
                sheet_save(p, save)
                ok = (expect or fills[0][1]) in view_text(p)
                opened(p)
                return ok and (expect or fills[0][1]) in view_text(p)
            res["finance"] = via_sheet("more/finance", "Add a savings goal", [("input[aria-label='Goal']", "Emergency fund"), ("input[aria-label='Target $']", "5000")])
            res["notes"] = via_sheet("more/notes", "Write a note", [("input[aria-label='Title']", "Call notes"), ("textarea[aria-label='Note']", "Ask about fees.")])
            res["decisions"] = via_sheet("more/decisions", "+ New", [("textarea[aria-label='Question']", "Which broker for the course?"), ("textarea[aria-label='Options']", "A\nB")])
            res["opportunities"] = via_sheet("more/opportunities", "+ New", [("input[aria-label='Opportunity']", "Course pre-sales"), ("input[aria-label='Value $']", "2400")])
            res["growth"] = via_sheet("more/growth", "Add a skill, course or book", [("input[aria-label='Title']", "Video editing")])
            opened(p, "more/reviews")
            p.locator("#view textarea").first.fill("Finished the outline.")
            p.locator("#view").get_by_role("button", name="Save entry").first.click()
            p.wait_for_timeout(400)
            opened(p)
            res["reviews"] = p.evaluate("""() => window.PLANNER.A.st.reviews.some((r) => Object.values(r.a).includes('Finished the outline.'))
              && [...document.querySelectorAll('#view textarea')].some((t) => t.value === 'Finished the outline.')""")
            check("c. add -> appears -> survives a reload: Later (a dated task on Upcoming), Goals (becomes the main goal), Projects, Habits, Financial Goals, Notes, Decisions, "
                  "Opportunities, Personal Development, Reviews", all(res.values()), res)
            ex = p.evaluate("() => { try { return JSON.parse(localStorage.getItem('ren.planner.exec')); } catch (e) { return null; } }")
            check("c. the new departments save in ren.planner.exec (decision log, opportunities, development) through the wccore normalizer",
                  bool(ex) and ex.get("kind") == "olympus-planner-exec" and len(ex.get("decisions", [])) == 1 and len(ex.get("opps", [])) == 1 and len(ex.get("dev", [])) == 1,
                  {k: len(v) if isinstance(v, list) else v for k, v in (ex or {}).items()})

            # 3. Settings: export every planner key, import a backup
            opened(p, "more/settings")
            with p.expect_download() as dl:
                p.locator("[data-act=export]").click()
            path = dl.value.path()
            with open(path, encoding="utf-8") as fh:
                exp = json.load(fh)
            keys = sorted((exp.get("keys") or {}).keys())
            check("c. Settings exports everything: one file, kind olympus-planner-all, the tasks, the plan and the exec store",
                  exp.get("kind") == "olympus-planner-all" and {"ren.planner.tasks", "ren.planner.v2", "ren.planner.exec"} <= set(keys), keys)
            tasks = json.loads(exp["keys"]["ren.planner.tasks"])
            tasks.append({"id": "timp1", "text": "Imported from the backup", "status": "", "due": "2026-12-16"})   # Wednesday: Later's Upcoming
            exp["keys"]["ren.planner.tasks"] = json.dumps(tasks)
            p.locator("#view details.sub summary", has_text="Import a backup").click()
            p.locator("#view textarea[aria-label]").last.fill(json.dumps(exp))
            p.locator("[data-act=import]").click()
            p.wait_for_timeout(600)
            opened(p, "tasks")
            saved = p.evaluate("() => { try { return localStorage.getItem('ren.planner.backup') !== null; } catch (e) { return false; } }")
            check("c. Settings imports a pasted backup (the task appears) and keeps the plan before it in ren.planner.backup",
                  "Imported from the backup" in view_text(p) and saved, saved)
            check("c. 0 console errors through every add, reload, export and import", not errs, errs[:3])
            ctx.close()

            # 4. entries + the FIXTURE PC report: Later, the reference-05 overview and the payout goals
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, storage={**fixture(), **AK.PLANNER_OLD}, mock={TB.TOPIC: feed})
            opened(p, "tasks")
            lt = p.evaluate("""() => ({ tabs: [...document.querySelectorAll('.wd-tabs button')].map((b) => b.dataset.v),
              on: (document.querySelector('.wd-tabs button[aria-pressed="true"]') || {}).dataset?.v || '',
              note: (document.querySelector('#view .wd-notice') || {}).textContent || '' })""")
            txt = view_text(p)
            check("c. Later (the backlog): tabs Upcoming · Inbox · Waiting · Someday · Done, Upcoming first (the saved 'today' list maps to it), today's task not listed",
                  lt["tabs"] == ["upcoming", "inbox", "waiting", "someday", "done"] and lt["on"] == "upcoming" and "Write the module 4 script" not in txt, lt)
            check("c. Later: the overdue task is not lost: '1 overdue task is on Today', and the notice opens Today",
                  lt["note"].strip() == "1 overdue task is on Today" and "Renew the car insurance" not in txt, lt["note"])
            p.locator("#view .wd-tabs button[data-v=waiting]").click()
            p.wait_for_timeout(400)
            check("c. Later: Waiting lists the task waiting on someone (with who)", "Answer the support ticket" in view_text(p) and "Waiting on Support" in view_text(p))
            p.locator("#view .wd-tabs button[data-v=upcoming]").click()
            p.wait_for_timeout(300)
            p.locator("#view .wd-notice").click()
            p.wait_for_timeout(600)
            check("c. Later: the overdue notice opens Today (#daily)", p.evaluate("() => location.hash") == "#daily", p.evaluate("() => location.hash"))
            opened(p, "goals")
            p.wait_for_timeout(600)
            g = p.evaluate("""() => ({ eye: (document.querySelector('.wd-eye') || {}).textContent, h: (document.querySelector('.wd-main h3') || {}).textContent,
              stats: [...document.querySelectorAll('.wd-stat b')].map((b) => b.textContent), road: document.querySelectorAll('.wd-road > li').length,
              done: document.querySelectorAll('.wd-road > li.st-done').length, dep: [...document.querySelectorAll('.wd-road em')].map((e) => e.textContent.trim()),
              tabs: [...document.querySelectorAll('.wd-tabs button')].map((b) => b.textContent.trim()), al: [...document.querySelectorAll('.wd-alh b')].map((b) => b.textContent),
              ms: document.querySelectorAll('.wd-ms > li.done').length })""")
            check("c. Goals = reference 05: tabs Overview · Projects · Goals · Roadmap · Archive, Main goal card (4 / 6 milestones, Nov 20 – Mar 31, 2027, 107 days left)",
                  g["tabs"] == ["Overview", "Projects", "Goals", "Roadmap", "Archive"] and g["eye"] == "Main goal" and g["h"] == "Launch the trading course"
                  and g["stats"] == ["4 / 6", "Nov 20 – Mar 31, 2027", "107 days left"] and g["ms"] == 4, g)
            check("c. Goals: the roadmap numbers 6 steps, 4 done, each '(depends on ...)'; Weekly Alignment = Today's Focus, Blockers, Review Date",
                  g["road"] == 6 and g["done"] == 4 and len(g["dep"]) == 5 and g["dep"][0] == "(depends on Outline)" and g["al"] == ["Today's Focus", "Blockers", "Review Date"], g)
            check("c. Goals with entries: no sideways scroll, taps >= 44 px", AK.no_sideways(p) and not AK.taps(p), AK.taps(p)[:4])
            unread = {"overview": p.evaluate(READ)}
            for tb in ["Projects", "Goals", "Roadmap", "Archive"]:
                p.locator(".wd-tabs button", has_text=tb).first.click()
                p.wait_for_timeout(300)
                unread[tb] = p.evaluate(READ)
            check("c. Goals: every tab draws (Projects, Goals, Roadmap, Archive) with 0 errors and no sideways scroll", not errs and AK.no_sideways(p), errs[:3])
            unread = {k: v for k, v in unread.items() if v}
            check("c. Goals with entries is readable on every tab: no text under 12 px, names never cut off, rows >= 48 px, one column at 390 px", not unread, unread)
            opened(p, "more/finance")
            p.wait_for_timeout(800)
            txt = view_text(p)
            leak = re.findall(r"\b(?:[A-Z]{2,}[-_]?\d{5,}|\d{6,})\b", txt)
            check("c. Financial Goals shows the live payout goals (the 50K eval, ATLAS funded and its first payout) with their source, no account id on the page",
                  "Zlarior 50K eval" in txt and "ATLAS funded 25K" in txt and "first payout" in txt and "live PC report" in txt and not leak, leak[:3])
            check("c. 0 console errors with entries and the live report", not errs, errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    nodechecks()
    if os.environ.get("WC_DEPTS_NO_BROWSER") != "1":
        browser()
    AK.finish()
