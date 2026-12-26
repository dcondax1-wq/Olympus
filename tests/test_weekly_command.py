"""WEEKLY COMMAND, the Planner rebuilt (day-wcmd 2026-12-14, owner: "Get this working now"; references 01-04 + SPEC), reorganised night 12-17
(owner: "more organized ... easily read"): renaissance/planner.html + planner.js (the shell: Today · Week · Goals · Later · More, Today first)
+ wcday.js (Today, the day blocks) + wcweek.js (Week) + wc.css (one theme block: colours, font, sizes) + planui.js (builders) + plancore.js
(weeks, days, wins, waiting-on). The departments (Later, Goals, More) have their own suite.

    python -X utf8 -m tests.test_weekly_command          (about 2 min; no network: every request off the local port is aborted)

a. static: the page (dark by default, light when picked with the app-wide switch, wc.css after plan.css, Inter, the header with search, the one-thumb Add button, the 5-destination nav in
   the order Today · Week · Goals · Later · More, the ONE bottom bar = the site's 6-tab bar, botlight), the SPEC colour tokens and their
   contrast, no outside host but Google Fonts, no innerHTML, no 'BLITZ', no account-like number, no sample entries, storage only in planui.js,
   one copy of the store (every import of a module carries the same ?v).
b. node (plancore.js): a blank plan has no weeks / days / wins / waiting; the old one-line day focus is copied into the day plan and
   kept; bad weeks / wins / waiting rows are dropped; week labels across months and years; key deadlines (overdue / today / soon);
   the day's top 3 (set slots, then pinned tasks, never more than 3); the suggested focus carries a reason; habits shown carry forward.
c. Chromium at 390x844 and 430x932 (New York time, the clock pinned to 10:42 AM): EMPTY phone -> Week, Today, the day blocks with 0 errors,
   no sideways scroll, taps >= 44 px, only local requests, every panel an empty state with its add button and no invented rows; the
   routes (old hashes redirect, no hash = Today, every More department opens, Time blocks -> the block view and back); add a task / win /
   waiting-on / weekly goal / priorities / focus -> they appear -> survive a reload, in the one task list Home reads; search finds them;
   an older save migrates (day focus, old tasks, the old planner) with nothing lost; private mode still draws; a dark phone or an old
   'dark' choice still gets the light page.
"""
from __future__ import annotations

import datetime as D
import functools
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
TZ = "America/New_York"
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
SVGNS = "http://www.w3.org/2000/svg"
MINE = ["planner.html", "planner.js", "wcweek.js", "wcday.js", "wcribbon.js", "wcgest.js", "wchero.js", "wcdawn.js", "wcdawn.css", "wc.css", "planui.js", "plancore.js", "WC_UI.md"]
SPEC = {"wc-bg": "#FAFAFA", "wc-surface": "#FFFFFF", "wc-surface2": "#F3F4F5", "wc-text": "#111111", "wc-text2": "#60656C", "wc-black": "#101010",
        "wc-border": "#E1E3E6", "wc-blue": "#326D98", "wc-blue-l": "#E4EEF8", "wc-green": "#538365", "wc-amber": "#D27625", "wc-red": "#B85C5C"}
ROUTES = [("weekly", "This week"), ("daily", "Today"), ("daily/focus", "Day blocks")]
DEPTS = ["calendar", "projects", "focus", "habits", "finance", "notes", "decisions", "reviews", "opportunities", "analytics", "growth", "settings"]


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def ratio(a, b):
    def lum(c):
        f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else (((v / 255) + .055) / 1.055) ** 2.4  # noqa: E731
        return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])
    x, y = lum(hexrgb(a)), lum(hexrgb(b))
    return (max(x, y) + .05) / (min(x, y) + .05)


# ------------------------------------------------------------------------------------------------ a. static
def static():
    h = read("planner.html")
    head = h[:h.find("</head>")]
    check("a. planner.html: dark by default like every page (12-25, his approved picture), light only when he picks it (the app-wide theme.js?v= in <head> before any stylesheet, its button slot in the header, no planner-only theme key, status bar #000000), base.css < plan.css < wc.css, body 't-zen pl wc', Inter (no Fraunces)",
          re.search(r'<html[^>]*data-ag-nonav', h) and 'data-theme-default' not in h and not re.search(r'<html[^>]*\sdata-theme="', h)
          and re.search(r'<script src="theme\.js\?v=\w+"></script>', head) and -1 < head.find('src="theme.js') < head.find('rel="stylesheet"') and h.count("data-theme-slot") == 1
          and "ren.planner.theme" not in h and '<meta name="theme-color" content="#000000">' in h
          and h.find('href="base.css') < h.find('href="plan.css') < h.find('href="wc.css?v=') and 'class="t-zen pl wc"' in h and "family=Inter" in h and "Fraunces" not in h)
    nav = re.search(r'<nav class="wc-dnav"[^>]*>(.*?)</nav>', h, re.S)
    hrefs = re.findall(r'<a href="#(\w+)" data-r="\1"', nav.group(1) if nav else "")
    navl = re.findall(r'data-r="\w+">(?:<svg.*?</svg>)?<span>([^<]+)</span>', nav.group(1) if nav else "", re.S)
    check("a. the header: title + subtitle and a search button; the one-thumb Add button (quick create, #wcAdd, labelled); the planner nav has exactly Today · Week · Goals · Later · More (night 12-17)",
          'id="wcTitle"' in h and 'id="wcSub"' in h and re.search(r'<button[^>]*id="wcSearch"[^>]*aria-label="Search', h) and re.search(r'<button[^>]*class="wc-fab"[^>]*id="wcAdd"[^>]*aria-label="', h)
          and hrefs == ["daily", "weekly", "goals", "tasks", "more"] and navl == ["Today", "Week", "Goals", "Later", "More"], (hrefs, navl))
    check("a. ONE bottom bar: the site's 6-tab bar (Planner current) and no other tab bar or <li><a> list (the department nav is plain links); the botlight pill once; ren-live.js + planner.js?v= module",
          h.count('class="tabbar"') == 1 and h.count('<li><a href="') == 6 and '<a href="planner.html" aria-current="page">' in h and h.count("data-botlight") == 1
          and len(re.findall(r'src="ren-live\.js(?:\?v=\w+)?"', h)) == 1 and re.search(r'<script type="module" src="planner\.js\?v=\d+"', h))
    css = read("wc.css")
    lb = re.search(r"\n:root\[data-theme\] body\.pl\.wc, body\.pl\.wc \{(.*?)\n\}", css, re.S)    # the light block (the default)
    db = re.search(r'\n:root\[data-theme="dark"\] body\.pl\.wc \{(.*?)\n\}', css, re.S)          # the dark block (owner 2026-12-17)
    hexes = lambda b: dict(re.findall(r"--(wc-[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", b.group(1) if b else ""))  # noqa: E731
    tok = hexes(lb)
    night = {**tok, **hexes(db)}
    check("a. wc.css: the SPEC's Executive Monochrome colours exactly (bg #FAFAFA, surface #FFFFFF / #F3F4F5, text #111111 / #60656C, black #101010, border #E1E3E6, blue #326D98 / #E4EEF8, green, amber, red)",
          all(tok.get(k, "").upper() == v for k, v in SPEC.items()), {k: tok.get(k) for k in SPEC})
    low = [(ink, base, round(ratio(tok[ink], tok[base]), 2)) for ink in ("wc-text", "wc-text2", "wc-blue", "wc-green-t", "wc-amber-t", "wc-red-t", "wc-black")
           for base in ("wc-bg", "wc-surface", "wc-surface2") if ink in tok and ratio(tok[ink], tok[base]) < 4.5]
    low += [("white on", b, round(ratio("#FFFFFF", tok[b]), 2)) for b in ("wc-black", "wc-blue") if ratio("#FFFFFF", tok[b]) < 4.5]
    low += [("dark", ink, base, round(ratio(night[ink], night[base]), 2)) for ink in ("wc-text", "wc-text2", "wc-blue-t", "wc-green-t", "wc-amber-t", "wc-red-t", "wc-black")
            for base in ("wc-bg", "wc-surface", "wc-surface2") if ink in night and ratio(night[ink], night[base]) < 4.5]
    low += [("dark", ink, "on", b, round(ratio(night[ink], night[b]), 2)) for ink, b in (("wc-on-blue", "wc-blue"), ("wc-bg", "wc-black")) if ratio(night[ink], night[b]) < 4.5]
    check("a. wc.css: every text colour >= 4.5:1 on the page, card and inset backgrounds in BOTH themes (status colours use their text twins; at night the accent as text is --wc-blue-t), white on black / blue >= 4.5:1 (at night: white on the blue fill, the page colour on the light 'black' chip)",
          lb and db and not low and all(k in tok and k in night for k in ("wc-green-t", "wc-amber-t", "wc-red-t", "wc-blue-t")), low)
    check("a. wc.css: the light block, then ONE dark block on :root[data-theme=\"dark\"] (the switch decides, never prefers-color-scheme), no Fraunces, tabular numerals, the tab bar restyled on this page only (white bar + black active; at night a near-black bar + white active)",
          lb and db and lb.start() < db.start() and "prefers-color-scheme" not in css and "Fraunces" not in css and "tabular-nums" in css
          and re.search(r"--tab-bg:\s*rgba\(255,\s*255,\s*255", lb.group(1)) and "--tab-on: #101010" in lb.group(1) and "--tab-on: #ECEEF1" in db.group(1) and "body.pl.wc" in css)
    for rel in MINE:
        t = read(rel)
        hosts = sorted(set(u for u in re.findall(r"https?://[^\s\"'`)<>]+", t) if not u.startswith(FONTS) and u != SVGNS))
        check(f"a. {rel}: no 'BLITZ', no 6+ digit account-like number, no outside host but Google Fonts, no innerHTML, no FIXTURE / sample entries",
              "BLITZ" not in t.upper() and not re.search(r"(?<![\w.#-])\d{6,}(?![\w-])", t) and not hosts and ("innerHTML" not in t or rel.endswith(".md")) and "FIXTURE" not in t
              and not re.search(r"\b(sample|demo|example) (tasks?|goals?|habits?|wins?|events?)\b", t, re.I), hosts[:4])
    js = {x: read(x) for x in ("planner.js", "wcweek.js", "wcday.js")}
    check("a. storage only through planui.js (exactly 2 localStorage uses, both inside try); the shell, Weekly and Daily never touch it",
          len(re.findall(r"localStorage\.", read("planui.js"))) == 2 and all("localStorage" not in t for t in js.values()))
    imps = [m for t in js.values() for m in re.findall(r"from '\./(plancore|planui)\.js(\?v=\d+)?'", t)]
    check("a. one copy of the store: every import of plancore / planui uses ONE tag per module (a different URL would load a second store)", imps and all(len({v for m, v in imps if m == mod}) == 1 for mod in ("plancore", "planui")), imps)
    pj = js["planner.js"]
    dyn = dict(re.findall(r"'(wctasks|wcgoals|wcmore)\.js':\s*'\./\1\.js(\?v=\d+)'", pj))
    every = {m: {v for v in re.findall(r"\./" + m + r"\.js(\?v=\d+)", "\n".join(read(f) for f in ("planner.js", "wctasks.js", "wcgoals.js", "wcmore.js")))} for m in ("wctasks", "wcgoals", "wcmore")}
    check("a. the shell: the departments load by dynamic import of plain quoted URLs (MOD_URL, bumped by tools/bump_versions.py with the static imports: ONE ?v per module), a placeholder when missing; old hashes redirect (today, cal, review, settings)",
          "import(MOD_URL[name])" in pj and sorted(dyn) == ["wcgoals", "wcmore", "wctasks"] and all(len(v) == 1 for v in every.values()) and re.search(r"today:\s*'daily'", pj)
          and re.search(r"cal:\s*'more/calendar'", pj) and re.search(r"review:\s*'more/reviews'", pj), (dyn, every))
    check("a. Daily ends with the task checklist (owner 2026-12-14: nothing invented after it)", re.search(r"root\.appendChild\(checklist\([^)]*\)\);\s*//[^\n]*\n\}", js["wcday.js"]) is not None)
    check("a. WC_UI.md: the module contract names the routes, the exact imports and the class names", all(x in read("WC_UI.md") for x in ("#more/", "plancore.js?v=", ".wc-panel", "renderTasks")))


# ------------------------------------------------------------------------------------------------ b. node
HARNESS = r"""
const C = await import(process.argv[2]);
const out = {}, today = '2026-12-17';   // a Thursday
const b = C.blank(); out.blank = [Object.keys(b.weeks).length, Object.keys(b.days).length, b.wins.length, b.waiting.length];
const old = C.normState({ dayFocus: { '2026-12-16': 'Ship the proposal', 'bad': 'x' }, habits: [{ id: 'h1', name: 'Walk', per: 'day' }],
  weeks: { '2026-12-14': { priorities: ['Deliver proposal', { text: 'Finalize plan', done: true }], habitsShown: ['h1', 'gone'] }, '2026-12-15': { priorities: ['not a Monday'] }, '2026-12-07': {} },
  days: { '2026-12-17': { top3: [{ text: 'A' }, { text: '' }, { text: 'C', task: 't9' }] } },
  wins: [{ day: '2026-12-15', text: 'Proposal draft done', kind: 'business' }, { day: 'x', text: 'bad day' }, { day: '2026-12-15', text: '' }],
  waiting: [{ text: 'Client feedback', who: 'Client', since: '2026-12-14' }, { who: 'nobody' }] });
out.mig = { days16: old.days['2026-12-16'] && old.days['2026-12-16'].focus, kept: old.dayFocus['2026-12-16'], weeks: Object.keys(old.weeks), pr: old.weeks['2026-12-14'].priorities.map((p) => [p.text, p.done]),
  shown: old.weeks['2026-12-14'].habitsShown, top3: old.days['2026-12-17'].top3.map((p) => p.text), wins: old.wins.map((w) => [w.text, w.kind]), waiting: old.waiting.map((w) => w.text) };
const st = C.blank(); C.setDayFocus(st, today, 'Close the deal'); out.focus = [st.days[today].focus, st.dayFocus[today], C.dayFocusOf(st, today)];
out.labels = [C.weekLabel('2026-12-14'), C.weekLabel('2026-12-28'), C.weekLabel('2026-11-30'), C.dayTitle('2025-01-23')];
const s2 = C.normState({ goals: [{ id: 'g1', level: 'quarter', title: 'Q goal', deadline: '2026-12-19' }, { id: 'g2', level: 'week', title: 'W goal', parent: 'g1', deadline: '2026-12-20' }],
  projects: [{ id: 'p1', name: 'Site', deadline: '2026-12-17', status: 'active' }], habits: [{ id: 'h1', name: 'Walk', per: 'day' }, { id: 'h2', name: 'Read', per: 'week', target: 3 }],
  weeks: { '2026-12-07': { habitsShown: ['h2'] } } });
const tk = C.normTasks([{ id: 't1', text: 'Pay invoice', due: '2026-12-15', prio: 1 }, { id: 't2', text: 'Revise deck', due: '2026-12-18', prio: 2, goal: 'g2' }, { id: 't3', text: 'Low', due: '2026-12-18' },
  { id: 't4', text: 'Pinned', top: today }, { id: 't5', text: 'Wait', status: 'waiting', waitFor: 'Legal' }]);
out.dl = C.keyDeadlines(s2, tk, today, [{ title: 'MFFU 7-day rule', day: '2026-12-21', src: 'PC report' }]).map((x) => [x.title, x.status, x.leftText]);
C.dayRef(s2, today).top3 = [{ text: 'Mine', done: false, task: '' }, { text: '', done: false, task: '' }, { text: '', done: false, task: '' }];
out.top3 = C.dayTop3(s2, tk, today).map((x) => [x.text, x.slot]);
const sf = C.suggestFocus(s2, tk, today, ''); out.sug = sf && [sf.text, !!sf.why];
out.shown = [C.habitsShownFor(s2, '2026-12-14'), C.habitsShownFor(s2, '2026-11-30')];
out.wgoals = C.weekGoals(s2.goals, '2026-12-14').map((g) => g.title); out.chain = C.goalChain(s2.goals, s2.goals[1]).map((g) => g.title);
out.waiting = C.waitingOpen(s2, tk).map((x) => [x.text, x.kind]);
const ex = C.importObj(JSON.parse(JSON.stringify(C.exportObj(tk, old, 1))));
out.io = [ex.ok, Object.keys(ex.st.weeks).length, ex.st.wins.length, ex.st.waiting.length, ex.st.days['2026-12-16'].focus];
// the bots' trading windows on Today (night 12-17): the PC report's lines, the usual hours without one, a weekend, ATLAS on another day
out.pw = [C.parseWindow('entry window open until 15:30 ET'), C.parseWindow('next entry window Thu 09:30-11:00 ET'), C.parseWindow('no entry window in the next days')];
const cards = { lit: { window: { open: false, text: 'next entry window Thu 02:00-15:30 ET' } }, atlas: { window: { open: false, text: 'next entry window Thu 09:30-11:00 ET' } } };
const rw = (b) => [b.weekend, b.rows.map((r) => [r.name, r.a, r.z, r.state, r.src, r.note])];
out.bw = { live: rw(C.botWindows(cards, today, today, 642, 'Zlarior')), evening: rw(C.botWindows(cards, today, today, 1000, 'Zlarior')),
  none: rw(C.botWindows(null, today, today, 100, 'Zlarior')), sat: rw(C.botWindows(cards, '2026-12-19', today, 600, 'Zlarior')),
  atlasFri: rw(C.botWindows({ atlas: { window: { open: false, text: 'next entry window Fri 09:30-11:00 ET' } } }, today, today, 642, 'Zlarior')),
  open: rw(C.botWindows({ lit: { window: { open: true, text: 'entry window open until 15:30 ET' } } }, today, today, 700, 'Zlarior')),
  atlasMon: rw(C.botWindows({ atlas: { window: { open: false, text: 'next entry window Mon 09:30-11:00 ET' } } }, today, today, 642, 'Zlarior')),
  atlasStale: rw(C.botWindows({ atlas: { window: { open: true, text: 'entry window open until 11:00 ET' } } }, today, today, 990, 'Zlarior')),
  holThu: rw(C.botWindows({ lit: { window: { open: false, text: 'next entry window Mon 02:00-15:30 ET' } } }, '2026-12-24', '2026-12-24', 1020, 'Zlarior')),
  holFri: rw(C.botWindows({ lit: { window: { open: false, text: 'next entry window Mon 02:00-15:30 ET' } } }, '2026-12-25', '2026-12-24', 1020, 'Zlarior')),
  early: [rw(C.botWindows({ lit: { window: { open: false, text: 'next entry window Fri 02:00-12:45 ET' } } }, '2026-12-18', today, 1000, 'Zlarior')),
    rw(C.botWindows({ lit: { window: { open: false, text: 'next entry window Fri 02:00-12:45 ET' } } }, '2026-12-25', today, 1000, 'Zlarior'))] };
// planner.today.v1 (night 12-17): the old planner's shape, New York's day, the 4 day marks first on a weekday
const stS = C.normState({ events: [{ id: 'e1', title: 'Dentist', day: today, start: '15:00', end: '15:30' }, { id: 'e2', title: 'Holiday', day: today }], projects: [{ id: 'p1', name: 'Site', status: 'active' }] });
const tkS = C.normTasks([{ id: 'a', text: 'Call Joe', due: today, prio: 1, project: 'p1' }, { id: 'b', text: 'Pay invoice', due: '2026-12-15', project: 'p1' },
  { id: 'c', text: 'Later thing', due: '2026-12-20' }, { id: 'd', text: 'Done today', due: today, done: true, doneAt: Date.parse('2026-12-17T15:00:00Z') }]);
const nowS = Date.parse('2026-12-17T15:42:00Z');   // 10:42 New York
out.sum = C.todaySummary(tkS, stS, nowS); out.sumSat = C.todaySummary(tkS, stS, Date.parse('2026-12-19T15:00:00Z'));
out.sumKey = C.TODAY_KEY;
const many = C.todaySummary([], C.normState({ events: Array.from({ length: 50 }, (_, i) => ({ id: 'm' + i, title: 'E' + String(i).padStart(2, '0'), day: today, start: C.toHm(360 + i * 10) })) }), nowS).events;
out.sumMany = [many.length, many.filter((e) => ['Entries open', 'Last entry', 'Bot flat', 'MFFU flat by'].includes(e.title)).length, (many.find((e) => e.title.startsWith('E') && e.title !== 'Entries open') || {}).title];
console.log(JSON.stringify(out));
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False, "node not found")
        return
    tmp = tempfile.mkdtemp(prefix="wc-core-")
    try:
        core = os.path.join(tmp, "plancore.mjs")
        shutil.copy(os.path.join(REN, "plancore.js"), core)
        hp = os.path.join(tmp, "harness.mjs")
        with open(hp, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, hp, "file://" + core], capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": TZ})
        if r.returncode:
            check("b. node harness runs", False, r.stderr[-1200:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("b. a blank plan has no weeks, days, wins or waiting-on (nothing invented)", o["blank"] == [0, 0, 0, 0], o["blank"])
    m = o["mig"]
    check("b. an older save: the old one-line day focus is copied into the day plan AND kept; weeks keyed by a Monday only, empty weeks dropped; priorities padded to 3",
          m["days16"] == "Ship the proposal" and m["kept"] == "Ship the proposal" and m["weeks"] == ["2026-12-14"]
          and m["pr"] == [["Deliver proposal", False], ["Finalize plan", True], ["", False]], m)
    check("b. habits shown keep only real habits; the top 3 keeps its slots; wins need a day + text, waiting-on needs text (bad rows dropped, good ones kept)",
          m["shown"] == ["h1"] and m["top3"] == ["A", "", "C"] and m["wins"] == [["Proposal draft done", "business"]] and m["waiting"] == ["Client feedback"], m)
    check("b. setting the day focus writes the day plan and the old dayFocus line (older readers)", o["focus"] == ["Close the deal"] * 3, o["focus"])
    check("b. labels: 'Dec 14 – 20, 2026', across a year 'Dec 28, 2026 – Jan 3, 2027', across a month 'Nov 30 – Dec 6, 2026', 'Thu, Jan 23, 2025'",
          o["labels"] == ["Dec 14 – 20, 2026", "Dec 28, 2026 – Jan 3, 2027", "Nov 30 – Dec 6, 2026", "Thu, Jan 23, 2025"], o["labels"])
    dl = o["dl"]
    check("b. key deadlines: overdue first (2d late), today's project, goals, important tasks (P1 / P2 / tied to a goal) and outside ones (the 7-day rule); a plain P-less task is not one",
          dl[0] == ["Pay invoice", "overdue", "2d late"] and ["Site", "today", "Today"] in dl and ["Revise deck", "soon", "1d"] in dl and ["Q goal", "soon", "2d"] in dl
          and ["MFFU 7-day rule", "ok", "4d"] in dl and not any(x[0] == "Low" for x in dl), dl)
    check("b. the day's top 3: what he set, then the task he pinned to the day, never more than 3", o["top3"] == [["Mine", 0], ["Pinned", -1]], o["top3"])
    check("b. the suggested focus is a real open task with a reason (the pinned or the overdue P1; never the waiting one)", o["sug"] in (["Pay invoice", True], ["Pinned", True]), o["sug"])
    check("b. habits shown on Weekly carry forward from the latest earlier week; never chosen = null (the page shows 'Choose habits')", o["shown"] == [["h2"], None], o["shown"])
    check("b. the week's goals and the larger objective each serves; waiting-on = his list + tasks marked Waiting", o["wgoals"] == ["W goal"] and o["chain"] == ["Q goal"] and o["waiting"] == [["Wait", "task"]], (o["wgoals"], o["chain"], o["waiting"]))
    check("b. export / import round-trips the new state (weeks, wins, waiting-on, the day plans)", o["io"] == [True, 1, 1, 1, "Ship the proposal"], o["io"])
    pw, bw = o["pw"], o["bw"]
    check("b. the bots' windows: the PC report's lines read ('open until 15:30 ET' -> open, ends 15:30; 'Thu 09:30-11:00 ET' -> that day's hours; anything else -> nothing)",
          pw[0] == {"open": True, "wd": "", "a": "", "z": "15:30"} and pw[1] == {"open": False, "wd": "thu", "a": "09:30", "z": "11:00"} and pw[2] is None, pw)
    M = "NQ market (cash session)"
    check("b. Today's bot rows (Thu 10:42 New York): the 50K bot 2:00 AM-3:30 PM and ATLAS 9:30-11:00 from the PC report, the cash session; all 'now'; 4:40 PM all done",
          bw["live"] == [False, [["Zlarior", "02:00", "15:30", "now", "PC report", ""], ["ATLAS", "09:30", "11:00", "now", "PC report", ""], [M, "09:30", "16:00", "now", "regular hours, holidays not checked", ""]]]
          and [r[3] for r in bw["evening"][1]] == ["done", "done", "done"], bw)
    check("b. no PC report: the 50K bot's usual hours (labelled 'usual hours', 'later' at 1:40 AM), no ATLAS row (its hours come only from the report); a Saturday is a weekend with no rows",
          bw["none"] == [False, [["Zlarior", "02:00", "15:30", "later", "usual hours", ""], [M, "09:30", "16:00", "later", "regular hours, holidays not checked", ""]]] and bw["sat"] == [True, []], bw)
    check("b. ATLAS with no window today: 'Done for today' when its next window is the next trading day, 'Not today' further out; an open line read late (a stale report) is done",
          ["ATLAS", "", "", "done", "PC report", "Done for today. Next window Fri 9:30 AM – 11:00 AM"] in bw["atlasFri"][1]
          and ["ATLAS", "", "", "off", "PC report", "Not today. Next window Mon 9:30 AM – 11:00 AM"] in bw["atlasMon"][1]
          and ["ATLAS", "", "11:00", "done", "PC report", ""] in bw["atlasStale"][1] and bw["open"][1][0] == ["Zlarior", "02:00", "15:30", "now", "PC report", ""], bw)
    check("b. the report's next window counts only for the date it names: a holiday before it has no window, an early close is that Friday only",
          bw["holThu"][1][0] == ["Zlarior", "02:00", "15:30", "done", "PC report", ""] and bw["holFri"][1][0] == ["Zlarior", "", "", "off", "PC report", "No entry window on this day"]
          and bw["early"][0][1][0][1:3] == ["02:00", "12:45"] and bw["early"][1][1][0][1:5] == ["02:00", "15:30", "later", "usual hours"], bw)
    sm = o["sum"]
    check("b. planner.today.v1 (night 12-17): the old planner's shape { v, day, events, tasks, projects, updated }: New York's day; events in time order (all-day first,"
          " then by start, the 4 day marks in their slots: a reader's 'next' is his real next thing); his events in New York time",
          o["sumKey"] == "planner.today.v1" and sorted(sm) == ["day", "events", "projects", "tasks", "updated", "v"] and sm["v"] == 1 and sm["day"] == "2026-12-17"
          and sm["events"] == [{"title": "Holiday", "start": "", "end": "", "allDay": True}, {"title": "Entries open", "start": "02:00", "end": "", "allDay": False},
                               {"title": "Dentist", "start": "15:00", "end": "15:30", "allDay": False}, {"title": "Last entry", "start": "15:30", "end": "", "allDay": False},
                               {"title": "Bot flat", "start": "15:55", "end": "", "allDay": False}, {"title": "MFFU flat by", "start": "16:10", "end": "", "allDay": False}]
          and sm["updated"] == 1797522120000, sm)
    check("b. planner.today.v1 keeps the 4 day marks within its 40 events however many his are (his are cut, the earliest kept)",
          o["sumMany"][0] == 40 and o["sumMany"][1] == 4 and o["sumMany"][2] == "E00", o["sumMany"])
    check("b. planner.today.v1 tasks = today's, the ones finished today, then the open overdue (never a later one); projects = open and late counts; a Saturday has no day marks",
          sm["tasks"] == [{"title": "Call Joe", "due": "2026-12-17", "done": False}, {"title": "Done today", "due": "2026-12-17", "done": True}, {"title": "Pay invoice", "due": "2026-12-15", "done": False}]
          and sm["projects"] == [{"name": "Site", "open": 2, "late": 1}] and o["sumSat"]["day"] == "2026-12-19" and not o["sumSat"]["events"], (sm["tasks"], sm["projects"], o["sumSat"]))
    # a phone in Los Angeles: the window that starts the evening before is on that day, an open line is tied to New York's date now
    la = r"""const C = await import(process.argv[2]); const f = (b) => [b.weekend, b.rows.map((r) => [r.name, r.a, r.z, r.aOff, r.zOff, r.state])];
console.log(JSON.stringify({ tue: f(C.botWindows({ lit: { window: { open: true, text: 'entry window open until 15:30 ET' } }, atlas: { window: { open: true, text: 'entry window open until 09:30 ET' } } }, '2026-12-15', '2026-12-15', 1410, 'Z')),
  sun: f(C.botWindows(null, '2026-12-20', '2026-12-20', 1410, 'Z')), wed: f(C.botWindows(null, '2026-12-16', '2026-12-16', 540, 'Z')),
  sum: C.todaySummary([], C.normState({ events: [{ id: 'a', title: 'LA call', day: '2026-12-17', start: '09:00', end: '09:30' }, { id: 'b', title: 'Late LA', day: '2026-12-16', start: '22:30' },
    { id: 'c', title: 'Next NY day', day: '2026-12-17', start: '22:00' }] }), Date.parse('2026-12-17T15:42:00Z')).events.filter((e) => !['Entries open', 'Last entry', 'Bot flat', 'MFFU flat by'].includes(e.title)) }));"""
    exe = shutil.which("node")
    tmp = tempfile.mkdtemp(prefix="wc-la-")
    try:
        core = os.path.join(tmp, "plancore.mjs")
        shutil.copy(os.path.join(REN, "plancore.js"), core)
        with open(os.path.join(tmp, "la.mjs"), "w", encoding="utf-8") as fh:
            fh.write(la)
        r = subprocess.run([exe, os.path.join(tmp, "la.mjs"), "file://" + core], capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": "America/Los_Angeles"})
        L = json.loads(r.stdout) if r.returncode == 0 else {"err": r.stderr[-600:]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("b. a Los Angeles phone: Tue 11:30 PM shows the 50K bot open 11:00 PM - 12:30 PM next day and ATLAS until 6:30 AM next day (the open lines are New York's now);"
          " Sun 11:30 PM shows Monday's window (not 'Market closed'); Wed 9 AM shows the window that began 11 PM the day before",
          L.get("tue") == [False, [["Z", "23:00", "12:30", 0, 1, "now"], ["ATLAS", "", "06:30", 0, 1, "now"], ["NQ market (cash session)", "06:30", "13:00", 0, 0, "done"]]]
          and L.get("sun") == [False, [["Z", "23:00", "12:30", 0, 1, "now"]]] and L.get("wed", [None, [[]]])[1][0] == ["Z", "23:00", "12:30", -1, 0, "now"], L)
    check("b. planner.today.v1 from a Los Angeles phone: his events move to New York time (9:00 AM there = 12:00, 10:30 PM the evening before = 01:30), a 10 PM one there is New York's next day (left out)",
          [(e["title"], e["start"], e["end"]) for e in L.get("sum", [])] == [("Late LA", "01:30", ""), ("LA call", "12:00", "12:30")], L.get("sum"))


# ------------------------------------------------------------------------------------------------ c. browser
def ny_day(k=0):
    return (D.datetime.now(ZoneInfo(TZ)).date() + D.timedelta(days=k)).isoformat()


LS = "() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), s: JSON.parse(localStorage.getItem('ren.planner.v2') || '{}') })"
PRIVATE = """(() => { try { Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } }); } catch (e) {} })();"""
BARS = """() => { const H = innerHeight;
  const fixedLow = [...document.querySelectorAll('body *')].filter((e) => { const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    return (cs.position === 'fixed' || cs.position === 'sticky') && r.height > 0 && cs.visibility !== 'hidden' && r.bottom >= H - 4 && !e.closest('.tabbar'); }).map((e) => e.className || e.tagName);
  const t = document.querySelector('.tabbar'), cs = t && getComputedStyle(t);
  return { tabbars: document.querySelectorAll('.tabbar, [class*=tabbar]').length, fixedLow, bg: cs && cs.backgroundColor, on: t && getComputedStyle(t.querySelector('[aria-current=page]')).color,
    nav: [...document.querySelectorAll('#wcNav a')].map((a) => a.textContent.trim() + (a.getAttribute('aria-current') ? '*' : '')), title: document.getElementById('wcTitle').textContent,
    sub: document.getElementById('wcSub').textContent, hash: location.hash }; }"""


def browser():
    srv, origin = AK.serve(overrides={"/home.json": None, "/nq/news_week.json": None, "/money/truth.json": None, "/board/board.json": None})   # 12-18: no board copy (ren-live falls back on its PC last report)
    try:
        with AK.browser() as br:
            t0 = D.datetime.combine(D.datetime.now(ZoneInfo(TZ)).date(), D.time(10, 42), tzinfo=ZoneInfo(TZ))
            _ctx = functools.partial(br.new_context, timezone_id=TZ, locale="en-US")

            def _pinned(*a, **k):
                c = _ctx(*a, **k)
                c.clock.install(time=t0)
                return c
            br.new_context = _pinned
            offs_all = []

            def opened(p, route, reload=False):
                if reload:
                    p.reload(wait_until="load")
                else:
                    p.goto(f"{origin}/renaissance/planner.html#{route}", wait_until="load")
                p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
                p.wait_for_timeout(900)

            # 1. an empty phone at both sizes
            for w, hh in ((390, 844), (430, 932)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=hh)
                for route, title in ROUTES:
                    opened(p, route)
                    pe, tp, side = list(errs), AK.taps(p), AK.no_sideways(p)
                    bars = p.evaluate(BARS)
                    check(f"c. EMPTY {route} {w}x{hh}: title '{title}', 0 errors, no sideways scroll, taps >= 44 px, only local requests (+ Google Fonts)",
                          bars["title"] == title and not pe and side and not tp and not [u for u in off if not u.startswith(FONTS)], (bars["title"], pe[:3], tp[:4], side, off[:3]))
                    check(f"c. EMPTY {route} {w}x{hh}: ONE bottom bar (the site's tab bar: black since the dark default of 12-25, the kit's accent on the active tab), no other fixed bar at the bottom; the nav marks the destination",
                          bars["tabbars"] == 1 and not bars["fixedLow"] and bars["bg"] == "rgba(0, 0, 0, 0.9)" and bars["on"] == "rgb(207, 224, 255)"
                          and len(bars["nav"]) == 5 and bars["nav"][0 if route.startswith("daily") else 1].endswith("*"), bars)
                    empty = p.evaluate("""(ids) => ids.map((id) => { const e = document.getElementById(id); return [id, !!e, !!(e && e.querySelector('.wc-empty button, .wc-btn, .wc-more')),
                      e ? [...e.querySelectorAll('.wc-row:not(.sug), .wc-appt, .wc-dl, .wc-hab')].filter((x) => !(x.closest('li[data-src="PC report"]') && /PC report/.test(x.textContent))).length : -1]; })""",
                                       {"weekly": ["wcAppts", "wcGoals", "wcPrios", "wcTasks", "wcHabits", "wcWins", "wcDeadlines", "wcWaiting", "wcReview"],
                                        "daily": ["wcFocus", "wcTop3", "wcSched", "wcChecklist"], "daily/focus": ["wcBlocks", "wcPTasks", "wcHabitsDay"]}[route])
                    check(f"c. EMPTY {route} {w}x{hh}: every panel is there with an empty state and its add button, and shows no rows (nothing invented; a real 7-day-rule deadline from the live PC report may stand there, it says 'PC report')",
                          all(x[1] and x[2] and x[3] == 0 for x in empty), empty)
                if w == 390:
                    opened(p, "daily")
                    last = p.evaluate("() => { const s = [...document.querySelectorAll('#view > section, #view > div')]; return s.length ? (s[s.length - 1].id || s[s.length - 1].className) : ''; }")
                    check("c. Today's last section is the task checklist (owner 2026-12-14)", last == "wcChecklist", last)
                    st = p.evaluate(LS)
                    check("c. just looking saves nothing invented: no tasks, no events, goals, wins or waiting-on on the phone", not st["t"] and not st["s"].get("events") and not st["s"].get("goals")
                          and not st["s"].get("wins") and not st["s"].get("waiting"), st)
                offs_all += off
                ctx.close()

            # 2. routes: old hashes redirect, every department opens (B's modules, or a clean placeholder)
            ctx, p, errs, seen, off = AK.page(br, origin, storage=AK.PLANNER_OLD)
            red = {}
            for old, new in (("today", "#daily"), ("cal", "#more/calendar"), ("review", "#more/reviews"), ("settings", "#more/settings"), ("week", "#weekly"), ("nonsense", "#daily"), ("", "#daily")):
                opened(p, old)
                red[old] = p.evaluate("() => location.hash") or "#daily"
            check("c. old links still land: #today -> Today, #cal -> Calendar, #review -> Reviews, #settings -> Settings, #week -> Week; unknown / none -> Today (the landing page since night 12-17)",
                  red == {"today": "#daily", "cal": "#more/calendar", "review": "#more/reviews", "settings": "#more/settings", "week": "#weekly", "nonsense": "#daily", "": "#daily"}, red)
            bad = []
            for r in ["tasks", "goals", "more"] + [f"more/{d}" for d in DEPTS]:
                errs.clear()
                opened(p, r)
                b = p.evaluate(BARS)
                txt = p.inner_text("#view").strip()
                want = {"tasks": "Later", "goals": "Goals", "more": "More"}.get(r, "More")
                if errs or not txt or not b["title"] or not any(n == want + "*" for n in b["nav"]) or b["tabbars"] != 1 or not AK.no_sideways(p):
                    bad.append((r, errs[:2], b["title"], b["nav"], txt[:60]))
            check(f"c. Later (#tasks), Goals, More and its {len(DEPTS)} departments open inside the shell: a title, content, the right nav item, one bottom bar, no sideways scroll, 0 errors", not bad, bad[:4])
            opened(p, "daily")
            p.click("#wcSched >> text=Block view")
            p.wait_for_timeout(500)
            fd = p.evaluate(BARS)
            p.click("#wcBack")
            p.wait_for_timeout(500)
            check("c. Today's Time blocks open the block view of the day (#daily/focus, title 'Day blocks', the date under it) and its back link returns to Today",
                  fd["hash"] == "#daily/focus" and fd["title"] == "Day blocks" and "Today" in fd["sub"] and p.evaluate("() => location.hash") == "#daily", fd)
            offs_all += off
            ctx.close()

            # 2b. the same with the parts on (12-26): Focus, Habits and Reviews open the part's own page; Add is one box with six kinds
            ctx, p, errs, seen, off = AK.page(br, origin)
            got = {}
            for old, want, title in (("more/focus", "#x/focus", "Focus"), ("more/habits", "#x/habits", "Habits"), ("more/reviews", "#x/review", "Review"), ("review", "#x/review", "Review")):
                errs.clear()
                opened(p, old)
                b = p.evaluate(BARS)
                if not (b["hash"] == want and b["title"] == title and "More*" in b["nav"] and b["tabbars"] == 1 and p.inner_text("#view").strip() and AK.no_sideways(p) and not errs):
                    got[old] = (b, errs[:2])
            check("c. with the parts on, #more/focus, #more/habits, #more/reviews and the old #review open the part's page (#x/focus, #x/habits, #x/review): title, content, More marked, one bottom bar, no sideways scroll, 0 errors", not got, got)
            opened(p, "daily")
            p.click("#wcSched >> text=Plan my day")
            p.wait_for_timeout(700)
            check("c. with the parts on, 'Plan my day' opens the Plan part on that day (#x/auto/<day>); with it off, the older plan sheet (test_ascend_planner)", p.evaluate("() => location.hash") == "#x/auto/" + ny_day(), p.evaluate("() => location.hash"))
            opened(p, "weekly")
            p.click("#wcAdd")
            p.wait_for_selector("#sheet #plxAddText", timeout=8000)
            kinds = p.eval_on_selector_all("#sheet .pa-kinds button", "(b) => b.map((x) => x.textContent.trim())")
            fields = p.locator("#sheet input[type=text]:visible, #sheet textarea:visible").count()
            p.fill("#plxAddText", "send the box quote tomorrow 4pm")
            p.wait_for_timeout(300)
            p.press("#plxAddText", "Enter")
            p.wait_for_timeout(500)
            t = [x for x in p.evaluate("() => JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]')") if "box quote" in x["text"]]
            check("c. with the parts on, Add is one text field with six kinds, and Enter saves the sentence as one task with its day and time",
                  kinds == ["Task", "Event", "Priority", "Goal", "Win", "Waiting"] and fields == 1 and len(t) == 1 and t[0]["text"] == "send the box quote" and bool(t[0]["due"]) and t[0]["time"] == "16:00", (kinds, fields, t))
            offs_all += off
            ctx.close()

            # 3. add -> appears -> survives a reload (no seeding: what he types is all there is)
            ctx, p, errs, seen, off = AK.page(br, origin, storage=AK.PLANNER_OLD)
            opened(p, "weekly")

            def save_sheet(fields):
                for label, val in fields:
                    p.fill(f"#sheet [aria-label=\"{label}\"]", val)
                p.click("#sheet .sh-foot button.pri")
                p.wait_for_timeout(350)

            def create(what):
                p.click("#wcAdd")
                p.wait_for_timeout(300)
                p.click(f"#sheet .wc-qc button:has-text('{what}')")
                p.wait_for_timeout(350)
            create("Task")
            p.fill("#qaSheet", "send the Q1 plan today 4pm 30m !1")
            p.press("#qaSheet", "Enter")
            p.wait_for_timeout(400)
            create("Win")
            save_sheet([("What did you achieve?", "Proposal draft completed")])
            create("Waiting on")
            save_sheet([("What are you waiting for?", "Client feedback on the proposal"), ("From whom (a person, agent, customer, service)", "Client")])
            p.click("#wcGoals .wc-empty button")
            p.wait_for_timeout(350)
            lab = p.evaluate("() => document.querySelector('#sheet input[type=text]').getAttribute('aria-label')")
            save_sheet([(lab, "Close 2 new opportunities")])
            p.click("#wcPrios .wc-empty button")
            p.wait_for_timeout(350)
            save_sheet([("Priority 1", "Deliver client proposal"), ("Priority 2", "Finalize Q1 plan")])
            p.click("#wcReviewFold > summary")     # wins and waiting-on sit in the "Review the week" fold (night 12-17)
            p.wait_for_timeout(250)
            wk = {k: p.inner_text(f"#{k}") for k in ("wcTasks", "wcWins", "wcWaiting", "wcGoals", "wcPrios")}
            check("c. added on Weekly: the task (Upcoming Tasks), the win, the waiting-on, the weekly goal and two priorities all show at once",
                  "send the Q1 plan" in wk["wcTasks"] and "Proposal draft completed" in wk["wcWins"] and "Client feedback on the proposal" in wk["wcWaiting"]
                  and "Close 2 new opportunities" in wk["wcGoals"] and "Deliver client proposal" in wk["wcPrios"] and "Finalize Q1 plan" in wk["wcPrios"], wk)
            p.click("#wcPrios button.wc-num >> nth=1")
            p.wait_for_timeout(300)
            opened(p, "weekly", reload=True)
            st = p.evaluate(LS)
            p.click("#wcReviewFold > summary")
            p.wait_for_timeout(250)
            wk2 = p.inner_text("#view")
            task = [t for t in st["t"] if t["text"] == "send the Q1 plan"]
            ws = (D.date.fromisoformat(ny_day()) - D.timedelta(days=D.date.fromisoformat(ny_day()).weekday())).isoformat()
            W = st["s"].get("weeks", {}).get(ws, {})
            check("c. after a reload everything is still there, saved on this phone: the task in the one list Home reads (text, done, due today 16:00, P1, 30 min), the win, the waiting-on, the goal (level week), the priorities (2nd ticked)",
                  all(x in wk2 for x in ("send the Q1 plan", "Proposal draft completed", "Client feedback on the proposal", "Close 2 new opportunities", "Deliver client proposal"))
                  and len(task) == 1 and task[0]["done"] is False and task[0]["due"] == ny_day() and task[0]["time"] == "16:00" and task[0]["prio"] == 1 and task[0]["est"] == 30
                  and [w["text"] for w in st["s"]["wins"]] == ["Proposal draft completed"] and st["s"]["waiting"][0]["who"] == "Client"
                  and [g["level"] for g in st["s"]["goals"]] == ["week"] and [x["text"] for x in W.get("priorities", [])] == ["Deliver client proposal", "Finalize Q1 plan", ""]
                  and W["priorities"][1]["done"] is True, (task, st["s"].get("wins"), W))
            pt = p.evaluate("() => { try { return JSON.parse(localStorage.getItem('planner.today.v1')); } catch (e) { return null; } }")
            wk_ny = D.date.fromisoformat(ny_day()).weekday() < 5
            check("c. a change in the planner writes 'planner.today.v1' for JARVIS / the gate / the hubs: v 1, New York's day, the day marks on a weekday (in time order), the new task (title, due, done)",
                  isinstance(pt, dict) and sorted(pt) == ["day", "events", "projects", "tasks", "updated", "v"] and pt["v"] == 1 and pt["day"] == ny_day()
                  and ([e["title"] for e in pt["events"] if e["title"] in ("Entries open", "Last entry", "Bot flat", "MFFU flat by")] == ["Entries open", "Last entry", "Bot flat", "MFFU flat by"]
                       if wk_ny else not any(e["title"] == "Entries open" for e in pt["events"]))
                  and [e["start"] for e in pt["events"] if not e["allDay"]] == sorted(e["start"] for e in pt["events"] if not e["allDay"])
                  and {"title": "send the Q1 plan", "due": ny_day(), "done": False} in pt["tasks"] and isinstance(pt["updated"], (int, float)), pt)
            # Daily: the task is on the checklist; set the focus; tick the task
            opened(p, "daily")
            cl = p.inner_text("#wcChecklist")
            p.click("#wcFocus .wc-sug >> text=Accept") if p.query_selector("#wcFocus .wc-sug") else None
            p.wait_for_timeout(300)
            p.click("#wcChecklist .wc-check >> nth=0")
            p.wait_for_timeout(300)
            opened(p, "daily", reload=True)
            st = p.evaluate(LS)
            check("c. Today: the task is on today's checklist; accepting the suggested focus and ticking the task survive a reload (days[today].focus + dayFocus, done = true)",
                  "send the Q1 plan" in cl and st["s"]["days"][ny_day()]["focus"] == "send the Q1 plan" and st["s"]["dayFocus"][ny_day()] == "send the Q1 plan"
                  and [t["done"] for t in st["t"] if t["text"] == "send the Q1 plan"] == [True] and "send the Q1 plan" in p.inner_text("#wcFocus"), (cl[:200], st["s"].get("days")))
            pt2 = p.evaluate("() => { try { return JSON.parse(localStorage.getItem('planner.today.v1')); } catch (e) { return null; } }")
            check("c. ticking the task updates 'planner.today.v1' (the task now done: true, same day)", isinstance(pt2, dict) and pt2.get("day") == ny_day()
                  and {"title": "send the Q1 plan", "due": ny_day(), "done": True} in pt2.get("tasks", []), pt2)
            # search
            p.click("#wcSearch")
            p.wait_for_timeout(300)
            p.fill("#sheet input[type=search]", "proposal")
            p.wait_for_timeout(300)
            sr = p.inner_text("#sheet")
            p.keyboard.press("Escape")
            check("c. search finds across his entries: the win, the waiting-on and the priority-linked words ('proposal')", "Proposal draft completed" in sr and "Client feedback on the proposal" in sr, sr[:400])
            pe = list(errs)
            check("c. the whole add / reload / search run: 0 console errors, only local requests", not pe and not [u for u in off if not u.startswith(FONTS)], (pe[:3], off[:3]))
            offs_all += off
            ctx.close()

            # 4. an older save migrates, nothing lost
            old_agora = {"v": 2, "tasks": [{"id": "t1", "text": "old planner task", "day": ny_day(0), "done": False, "prio": 3, "lane": "next"}], "events": [], "projects": [], "goals": [], "habits": [], "habitLog": {}, "notes": []}
            raw = json.dumps(old_agora)
            S = {"ren.planner.tasks": json.dumps([{"text": "old style task", "done": False}, {"text": "old done task", "done": True}]),
                 "ren.planner.v2": json.dumps({"kind": "olympus-planner", "v": 2, "dayFocus": {ny_day(): "Old focus line"}, "events": [{"id": "e1", "title": "old event", "day": ny_day(), "start": "15:00", "end": "15:30"}]}),
                 "planner.agora.v2": raw}
            ctx, p, errs, seen, off = AK.page(br, origin, storage=S)
            opened(p, "daily")
            st = p.evaluate("() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), s: JSON.parse(localStorage.getItem('ren.planner.v2') || '{}'), old: localStorage.getItem('planner.agora.v2') })")
            v = p.inner_text("#view")
            check("c. an older save opens with nothing lost: the old day focus shows on Daily and is copied into the day plan (and kept), the old {text, done} tasks keep text + done, the old planner's task is copied once and its own data untouched, the event shows",
                  "Old focus line" in p.inner_text("#wcFocus") and st["s"]["days"][ny_day()]["focus"] == "Old focus line" and st["s"]["dayFocus"][ny_day()] == "Old focus line"
                  and sorted((t["text"], t["done"]) for t in st["t"]) == [("old done task", True), ("old planner task", False), ("old style task", False)] and st["old"] == raw
                  and "old event" in v and "old style task" in v and not errs, (st, errs[:3]))
            offs_all += off
            ctx.close()

            # 5. private mode + a dark phone / an old dark choice
            ctx, p, errs, seen, off = AK.page(br, origin)
            ctx.add_init_script(PRIVATE)
            opened(p, "weekly")
            ok = p.evaluate("() => document.getElementById('wcTitle').textContent") == "This week" and p.query_selector("#wcGoals") is not None
            check("c. private mode (every storage call throws): Weekly still draws, 0 errors", ok and not errs, errs[:3])
            ctx.close()
            LOOK = ("() => { const b = document.querySelector('[data-theme-slot] #thm-btn'); let k = null; try { k = localStorage.getItem('ren.theme'); } catch (e) {} "
                    "return [document.documentElement.getAttribute('data-theme'), getComputedStyle(document.body).backgroundColor, "
                    "getComputedStyle(document.querySelector('.wc-panel')).backgroundColor, b ? b.getAttribute('aria-label') : null, k, "
                    "document.querySelector('meta[name=theme-color]').content]; }")
            ctx, p, errs, seen, off = AK.page(br, origin, storage={"ren.planner.theme": "light"})
            p.emulate_media(color_scheme="light")
            opened(p, "weekly")
            look = p.evaluate(LOOK)
            check("c. dark by default (12-25): a phone in light mode (and an old planner-only 'light' key) with no light / dark choice made still gets the dark page (black page, #17181B panels, status bar #000000, the sun button)",
                  look == ["dark", "rgb(0, 0, 0)", "rgb(23, 24, 27)", "Switch to light mode", None, "#000000"], look)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, storage={"ren.theme": "dark"})
            opened(p, "weekly")
            look = p.evaluate(LOOK)
            p.click("[data-theme-slot] #thm-btn")
            p.wait_for_function("document.documentElement.getAttribute('data-theme') === 'light'", timeout=5000)
            p.wait_for_timeout(600)
            back = p.evaluate(LOOK)
            check("c. dark when he picks it (renaissance/theme.js, one choice for the whole app): 'ren.theme' = dark opens the night page (black page, #17181B panels, status bar #000000, the sun button top right); one tap = the light page again, the choice saved, 0 errors",
                  look == ["dark", "rgb(0, 0, 0)", "rgb(23, 24, 27)", "Switch to light mode", "dark", "#000000"]
                  and back == ["light", "rgb(255, 255, 255)", "rgb(255, 255, 255)", "Switch to dark mode", "light", "#FFFFFF"] and not errs, (look, back, errs[:3]))
            ctx.close()
            # 6. Today with entries (night 12-17): Next up, the bots' windows, never the same task suggested twice, the Later row, the Today tab
            from tests import test_ascend_planner as TP
            ctx, p, errs, seen, off = AK.page(br, origin, storage=TP.seed())
            opened(p, "daily")
            r = p.evaluate("""() => ({ next: (document.getElementById('wcNext') || {}).innerText || '',
              fold: (() => { const d = document.querySelector('#wcSched details.wc-botsw'), was = !!d && d.open; if (d) d.open = true; return d ? was : null; })(),
              bots: [...document.querySelectorAll('#wcSched .wc-bots li')].map((li) => li.innerText.replace(/\\s+/g, ' ').trim()),
              sug: [...document.querySelectorAll('#wcFocus .wc-sug b, #wcTop3 .wc-row.sug .t')].map((e) => e.textContent),
              later: [...document.querySelectorAll('#wcChecklist .wc-later button')].map((b) => b.textContent),
              order: [...document.querySelectorAll('#view > section:not([data-plx]), #view > div:not([data-plx]), #view > button')].map((e) => e.id || e.className) })""")
            weekday = D.datetime.now(ZoneInfo(TZ)).weekday() < 5
            check("c. Today reads top to bottom: the horizon with Next up on it (h-planner 12-25), the next free block, Top 3, his focus on top of it, Your day (the ribbon), Tasks (the last); the places of plx/ parts are not counted", p.query_selector("#wcDawn #wcNext") is not None and r["order"] == ["wcSlot", "wcTop3", "wcSched", "wcChecklist"] and p.query_selector("#wcTop3 > #wcFocus") is not None, r["order"])
            check("c. Today's Next up names the next event and how soon (the weekly team sync at 1:30 PM, 2 h 48 min after 10:42)",
                  "FIXTURE team sync" in r["next"] and "1:30 PM" in r["next"] and "in 2 h 48 min" in r["next"], r["next"])
            check("c. Today's ribbon keeps the bots in one fold under it, closed (t-planner 12-25): the 50K bot's usual hours 2:00 AM - 3:30 PM (no PC report here) and the cash session on a weekday, 'Market closed' on a weekend",
                  r["fold"] is False and (len(r["bots"]) == 2 and r["bots"][0].startswith("Zlarior 2:00 AM – 3:30 PM (usual hours)") and r["bots"][1].startswith("NQ market (cash session) 9:30 AM – 4:00 PM"))
                  if weekday else (len(r["bots"]) == 1 and r["bots"][0].startswith("Market closed")), r["bots"])
            check("c. Today never suggests the same task twice (the focus suggestion is left out of the top-3 suggestions)", r["sug"] and len(r["sug"]) == len(set(r["sug"])), r["sug"])
            check("c. Today's Tasks end with the Later row (the backlog: upcoming, inbox, someday)", any(x.startswith("Upcoming") for x in r["later"]) and any(x.startswith("Inbox") for x in r["later"]), r["later"])
            p.click("#wcChecklist .wc-later button:has-text('Inbox')")
            p.wait_for_timeout(900)
            lat = p.evaluate("() => [location.hash, document.getElementById('wcTitle').textContent, (document.querySelector('.wd-tabs button[aria-pressed=\"true\"]') || {}).textContent || '']")
            check("c. a Later chip opens Later on that list (Inbox)", lat[0] == "#tasks" and lat[1] == "Later" and lat[2].startswith("Inbox"), lat)
            opened(p, "weekly")
            p.click(".wc-strip button >> nth=6")
            p.wait_for_timeout(300)
            p.click("#wcNav a[data-r=daily]")
            p.wait_for_timeout(600)
            td = p.evaluate("() => [document.getElementById('wcTitle').textContent, window.PLANNER.A.day]")
            check("c. the Today tab always opens on today, whatever day the Week page had selected", td == ["Today", ny_day()], td)
            opened(p, "daily")
            fab = p.evaluate("""() => { const f = document.getElementById('wcAdd'), out = [], go = (y) => { window.scrollTo(0, y); dispatchEvent(new Event('scroll')); };
              for (let y = 0; y <= 300; y += 4) go(y); out.push(f.classList.contains('away'));
              for (let y = 300; y >= 270; y -= 4) go(y); out.push(f.classList.contains('away'));
              for (let y = 270; y <= 330; y += 4) go(y); out.push(f.classList.contains('away'));
              f.focus(); out.push(f.classList.contains('away')); window.scrollTo(0, 0); return out; }""")
            check("c. the Add button: a slow scroll down tucks it away, a little back up brings it back, keyboard focus brings it back (never covers the row he reaches for)",
                  fab == [True, False, True, False], fab)
            p.click(".wc-datebar button.nav >> nth=1")
            p.wait_for_timeout(300)
            t1 = p.evaluate("() => document.getElementById('wcTitle').textContent")
            p.click("#wcNav a[data-r=daily]")
            p.wait_for_timeout(400)
            td2 = p.evaluate("() => [document.getElementById('wcTitle').textContent, window.PLANNER.A.day]")
            check("c. the Today tab on Today showing tomorrow goes back to today", t1 == "Tomorrow" and td2 == ["Today", ny_day()], (t1, td2))
            check("c. Today with entries: 0 console errors, taps >= 44 px, no sideways scroll", not errs and not AK.taps(p) and AK.no_sideways(p), (errs[:3], AK.taps(p)[:4]))
            offs_all += off
            ctx.close()
            # 7. planner.today.v1 as its readers parse it (night 12-17): the gate and the hubs (olympus/hub-status.js planOf) and JARVIS
            #    (jarvis/data.js plannerDay), on the same phone; and never written in a ?demo / ?shot=1 run
            ctx, p, errs, seen, off = AK.page(br, origin, storage={**AK.PLANNER_OLD, "ren.planner.v2": json.dumps({"events": [{"id": "e13", "title": "QA 1:30 call", "day": ny_day(), "start": "13:30", "end": "14:00"}]})})
            opened(p, "daily")
            p.click("#wcAdd")
            p.wait_for_timeout(300)
            p.click("#sheet .wc-qc button:has-text('Task')")
            p.wait_for_timeout(300)
            p.fill("#qaSheet", "QA reader task today 4pm")
            p.press("#qaSheet", "Enter")
            p.wait_for_timeout(500)
            rd = p.evaluate("""async () => {
              await new Promise((res) => { const s = document.createElement('script'); s.src = '../olympus/hub-status.js'; s.onload = res; s.onerror = res; document.head.appendChild(s); });
              const HS = window.OLYMPUS_HUB_STATUS, raw = JSON.parse(localStorage.getItem('planner.today.v1') || 'null');
              const plan = HS ? HS.planOf(raw, Date.now() / 1000) : null;
              let jd = null; try { const J = await import('../jarvis/data.js'); const x = J.plannerDay(); jd = x && { source: x.source, day: x.day, tasks: x.tasks.map((t) => t.title), ev: x.ev.map((e) => [e.title, e.start, !!e.allDay]) }; } catch (e) { jd = String(e); }
              return { plan, jd, day: raw && raw.day }; }""")
            pl, jd = rd["plan"] or {}, rd["jd"] if isinstance(rd["jd"], dict) else {}
            check("c. the gate and the hubs read it (olympus/hub-status.js planOf: today's, the task counted, and at 10:42 'next' is his 1:30 PM call, not the bot's 'Last entry' at 15:30)",
                  pl.get("has") is True and pl.get("tasks", 0) >= 1 and pl.get("done") == 0 and (pl.get("next") or {}).get("title") == "QA 1:30 call", rd)
            check("c. JARVIS reads it (jarvis/data.js plannerDay: source planner.today.v1, New York's day, the new task; the bot's day marks on a weekday)",
                  jd.get("source") == "planner.today.v1" and jd.get("day") == ny_day() and "QA reader task" in jd.get("tasks", [])
                  and ((["Entries open", "02:00", False] in jd.get("ev", [])) if D.date.fromisoformat(ny_day()).weekday() < 5 else True), rd)
            check("c. the readers' run: 0 console errors", not errs, errs[:3])
            ctx.close()
            quiet = {}
            for q in ("shot=1", "demo"):
                ctx, p, errs, seen, off = AK.page(br, origin, storage=AK.PLANNER_OLD)
                p.goto(f"{origin}/renaissance/planner.html?{q}#daily", wait_until="load")
                p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
                p.wait_for_timeout(600)
                p.click("#wcAdd")
                p.wait_for_timeout(300)
                p.click("#sheet .wc-qc button:has-text('Task')")
                p.wait_for_timeout(300)
                p.fill("#qaSheet", "QA quiet task today")
                p.press("#qaSheet", "Enter")
                p.wait_for_timeout(500)
                p.evaluate("dispatchEvent(new Event('pagehide'))")
                quiet[q] = p.evaluate("() => [localStorage.getItem('planner.today.v1'), (localStorage.getItem('ren.planner.tasks') || '').includes('QA quiet task')]")
                ctx.close()
            check("c. a ?shot=1 or ?demo run never writes 'planner.today.v1' (not on load, a change or pagehide); his own entries still save",
                  quiet == {"shot=1": [None, True], "demo": [None, True]}, quiet)
            # 8. JARVIS's planner actions write the Weekly Command's stores (night 12-17, planner3; they used to write the old planner.agora.v2):
            #    his JARVIS "add task" shows on Today, live in an open Weekly Command (the storage event) and after a reload; planner.today.v1 is
            #    rebuilt from the new state, never from the old store; a change made in the open Weekly Command afterwards keeps the JARVIS task
            ctx, p, errs, seen, off = AK.page(br, origin, storage=AK.PLANNER_OLD)
            p.goto(f"{origin}/jarvis/actions.js", wait_until="load")
            OLD = json.dumps({"v": 2, "tasks": [{"id": "o9", "text": "QA OLD ONLY", "day": ny_day(), "done": False, "slot": ""}], "events": [], "notes": [], "habits": [], "habitLog": {}, "projects": [], "goals": []})
            p.evaluate("""([d, old]) => {
              localStorage.setItem('ren.planner.v2', JSON.stringify({ migrated: { agora: 1, n: {} }, events: [] }));
              localStorage.setItem('ren.planner.tasks', JSON.stringify([{ id: 'tq1', text: 'QA planner task', due: d, status: '' }]));
              localStorage.setItem('planner.agora.v2', old);
              localStorage.setItem('planner.today.v1', JSON.stringify({ v: 1, day: d, events: [], tasks: [{ title: 'QA OLD ONLY', due: d, done: false }], projects: [], updated: 1 })); }""", [ny_day(), OLD])
            opened(p, "daily")
            j = ctx.new_page()
            jerrs = []
            j.on("pageerror", lambda e: jerrs.append(str(e)))
            j.on("console", lambda m: jerrs.append(m.text) if m.type == "error" else None)
            j.goto(f"{origin}/jarvis/actions.js", wait_until="load")
            jr = j.evaluate("""async () => {
              const m = await import('/jarvis/actions.js'), a = m.createActions({});
              const r1 = await a.plan('planner_task', { text: 'QA jarvis task' }), stored = localStorage.getItem('ren.planner.tasks');
              const r2 = await a.confirm();
              return { asked: !!(r1 && r1.pending), unchanged: !stored.includes('QA jarvis task'), ok: r2 && r2.ok, text: r2 && r2.text }; }""")
            live = True
            try:
                p.wait_for_function("(document.getElementById('wcChecklist') || {}).textContent && document.getElementById('wcChecklist').textContent.includes('QA jarvis task')", timeout=6000)
            except Exception:
                live = False
            sm = p.evaluate("() => JSON.parse(localStorage.getItem('planner.today.v1') || 'null')") or {}
            titles = [t.get("title") for t in sm.get("tasks", [])]
            check("c. JARVIS 'add task' asks first, then writes the Weekly Command's store (ren.planner.tasks), not the old planner.agora.v2",
                  jr.get("asked") and jr.get("unchanged") and jr.get("ok") is True and p.evaluate("() => localStorage.getItem('planner.agora.v2')") == OLD, jr)
            check("c. the JARVIS task shows on the open Weekly Command's Today at once (the storage event), next to his own", live and "QA planner task" in (p.text_content("#wcChecklist") or ""), p.text_content("#wcChecklist"))
            check("c. planner.today.v1 after the JARVIS write comes from the new state (his task and the JARVIS one, New York's day), never the old store's",
                  sm.get("day") == ny_day() and "QA jarvis task" in titles and "QA planner task" in titles and "QA OLD ONLY" not in titles, sm)
            p.click("#wcAdd")
            p.wait_for_timeout(300)
            p.click("#sheet .wc-qc button:has-text('Task')")
            p.wait_for_timeout(300)
            p.fill("#qaSheet", "QA after jarvis today")
            p.press("#qaSheet", "Enter")
            p.wait_for_timeout(500)
            opened(p, "daily", reload=True)
            ck = p.text_content("#wcChecklist") or ""
            check("c. after a change in the open Weekly Command and a reload, the JARVIS task is still on Today (no stale overwrite), the old store's task never comes in",
                  all(x in ck for x in ("QA jarvis task", "QA planner task", "QA after jarvis")) and "QA OLD ONLY" not in ck, ck)
            # back from another page: a Weekly Command restored from the back-forward cache missed the storage events; pageshow (persisted) reloads
            p.evaluate("""() => { const t = JSON.parse(localStorage.getItem('ren.planner.tasks')); t.push({ id: 'tbf1', text: 'QA written while away', status: 'today' });
              localStorage.setItem('ren.planner.tasks', JSON.stringify(t)); dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })); }""")
            p.wait_for_timeout(400)
            check("c. a Weekly Command restored from the back-forward cache reads the store again (pageshow persisted): what another page wrote shows on Today",
                  "QA written while away" in (p.text_content("#wcChecklist") or ""), p.text_content("#wcChecklist"))
            check("c. the JARVIS run: 0 console errors in either page", not errs and not jerrs, (errs[:3], jerrs[:3]))
            offs_all += off
            ctx.close()
            check("c. the whole run: no request left this computer but Google Fonts", not [u for u in offs_all if not u.startswith(FONTS)], [u for u in offs_all if not u.startswith(FONTS)][:3])
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
