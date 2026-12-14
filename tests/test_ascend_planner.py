"""PROJECT ASCEND section 4, the planner "Project Momentum": renaissance/planner.html (+ plancore.js, planui.js, plancal.js, plangoal.js,
planlife.js, planner.js, plan.css), day-ascend-planner 2026-12-09.

    python -X utf8 -m tests.test_ascend_planner            (about 2 min; no network: every request off the local port is aborted)
    AGORA_SHOTS=<dir> python -X utf8 -m tests.test_ascend_planner      also saves a screenshot of each view at 390, light and dark

a. static: the page (Zen, data-ag-nonav, the 6-tab bar, ren-live.js + planner.js), text only (no innerHTML), localStorage only inside try,
   no outside host but Google Fonts, no 'BLITZ', no account-like number, no sample entries shipped; Home still reads ren.planner.tasks.
b. node (plancore.js): the natural-language parser, recurrence, the one store (old {text, done} items, the old planner migrated once and
   never touched), the deterministic scheduler (never over fixed time or events, dependencies, energy, missed-block re-plan), lists and
   the query language, gentle habit runs, focus = finished work, goal progress, rule suggestions with reasons, export / import.
c. browser at 390x844 and 375x667 (New York time, FIXTURE entries clearly made up): every view with 0 page errors, no sideways scroll,
   taps >= 44 px, only local requests; quick add never covers the schedule; quick add parses and saves; plan my day proposes and only
   changes after Accept; search, bulk move, events, goals, focus, habits, reviews, export / import, the old planner migrated in the
   browser, Home's Today shows only today's planner tasks; dark mode is dark.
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
import time
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
check = AK.check
REN = os.path.join(WEB, "renaissance")
MINE = ["planner.html", "plancore.js", "planui.js", "plancal.js", "plangoal.js", "planlife.js", "planner.js", "plan.css"]
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
SVGNS = "http://www.w3.org/2000/svg"
TZ = "America/New_York"


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    h = read("planner.html")
    check("a. planner.html: data-ag-nonav, charset, viewport-fit=cover, base.css + plan.css, body t-zen pl, ren-live.js + planner.js modules, the 6-tab bar (+ Data; Planner current)",
          re.search(r"<html[^>]*data-ag-nonav", h) and '<meta charset="utf-8">' in h and "viewport-fit=cover" in h and h.find("base.css") < h.find("plan.css")
          and 'class="t-zen pl"' in h and 'src="ren-live.js"' in h and 'src="planner.js?v=' in h and h.count('<li><a href="') == 6 and '<a href="planner.html" aria-current="page">' in h)
    for rel in MINE:
        t = read(rel)
        hosts = sorted(set(u for u in re.findall(r"https?://[^\s\"'`)<>]+", t) if not u.startswith(FONTS) and u != SVGNS))
        check(f"a. {rel}: no 'BLITZ', no 6+ digit account-like number, no outside host but Google Fonts, no innerHTML, no 'FIXTURE' / sample entries",
              "BLITZ" not in t.upper() and not re.search(r"(?<![\w.#-])\d{6,}(?![\w-])", t) and not hosts and "innerHTML" not in t and "FIXTURE" not in t
              and not re.search(r"\b(sample|demo) (task|goal|habit)s?\b", t, re.I), hosts[:4])
    ui = read("planui.js")
    uses = [m.start() for m in re.finditer(r"localStorage\.", ui)]
    check("a. planui.js: every localStorage access is inside try { } (lsGet / lsSet), the page's head script too; the other modules never touch storage",
          len(uses) == 2 and all("try {" in ui[max(0, u - 40):u] for u in uses) and all("localStorage." not in read(x) for x in ("plancore.js", "plancal.js", "plangoal.js", "planlife.js", "planner.js"))
          and "try { var s = localStorage.getItem('ren.planner.theme')" in read("planner.html"), len(uses))
    core = read("plancore.js")
    check("a. plancore.js: the one task key 'ren.planner.tasks', the plan key 'ren.planner.v2', the old planner key read only ('planner.agora.v2'), versioned kind 'olympus-planner'",
          "TASKS_KEY = 'ren.planner.tasks'" in core and "KEY = 'ren.planner.v2'" in core and "OLD_KEY = 'planner.agora.v2'" in core and "KIND = 'olympus-planner'" in core and "V = 2" in core)
    home = read("home2.js")
    check("a. home2.js: Home still reads ren.planner.tasks (today's and overdue open tasks, never someday / waiting / inbox / future)",
          "localStorage.getItem('ren.planner.tasks')" in home and "x.status !== 'someday'" in home and "x.due <= day" in home)
    css = read("plan.css")
    check("a. plan.css: OLYMPUS NIGHT by default (black, #16131e cards, gold + mint) and a designed light theme (#f6f4fa) the header switch picks, quick add is not position:fixed",
          "--bg: #000000" in css and "--surface: #16131e" in css and "--sage:" in css and ':root[data-theme="light"] body.pl' in css and "#f6f4fa" in css
          and not re.search(r"\.qa[^{]*\{[^}]*position:\s*fixed", css))


# ------------------------------------------------------------------------------------------------ node: the pure core
HARNESS = r"""
const C = await import(process.argv[2]);
const out = {}, today = '2026-12-09', T0 = Date.UTC(2026, 11, 9, 15) ;   // a Wednesday
const P = (s, n) => { const r = C.parseQuick(s, today, n == null ? 600 : n, { status: 'inbox' }); return { t: r.text, d: r.due, tm: r.time, e: r.est, p: r.prio, tags: r.tags, dept: r.dept, rc: r.recur, st: r.status, ctx: r.ctx, pj: r.project }; };
out.parse = {
  joe: P('call Joe tomorrow 3pm 30m #mercury !1'), gym: P('gym every mon wed fri 7am 1h #fitness'), rent: P('pay rent every month on dec 1'),
  chapters: P('read chapters 2-3'), sun: P('buy sun cream'), next: P('meet Ana next fri 10:30'), range: P('standup 9-9:15am every weekday'),
  tax: P('tax filing jan 15 !2'), us: P('dentist 12/22 2pm'), someday: P('someday learn piano'), tonight: P('call mom tonight'), rel: P('review in 3 days @phone +launch'),
  past: P('lunch 9am', 700), plain: P('just a thing'), at: P('lunch at 1'),
};
/* recurrence */
const tk = C.normTasks([{ id: 'a', text: 'daily', due: '2026-12-06', recur: { f: 'day', n: 1 } }, { id: 'b', text: 'mwf', due: '2026-12-09', recur: { f: 'week', n: 1, wd: [1, 3, 5] } }, { id: 'c', text: 'monthly', due: '2027-01-31', recur: { f: 'month', n: 1, dom: 31 } }]);
const ra = C.complete(tk, 'a', T0, today), rb = C.complete(tk, 'b', T0, today);
out.recur = { a: ra.next && ra.next.due, aDone: ra.task.done, b: rb.next && rb.next.due, feb: C.nextDue({ f: 'month', n: 1, dom: 31 }, '2027-01-31'), n: tk.length, hist: ra.next.history.map((h) => h.a) };
/* the one store: old {text, done} items stay valid */
const old = C.normTasks([{ text: 'old one', done: false }, { text: 'old done', done: true }, 'just text', { nope: 1 }, null]);
out.old = old.map((t) => [t.text, t.done, t.status, !!t.id]);
/* the old planner, migrated once */
const agora = { v: 2, tasks: [{ id: 't1', text: 'old task', day: '2026-12-10', slot: '09:00', prio: 3, lane: 'next', project: 'p1' }, { id: 't2', text: 'sub step', parent: 't1', done: true }, { id: 't3', text: 'old someday', lane: 'someday' }],
  events: [{ id: 'e1', title: 'old event', day: '2026-12-11', start: '10:00', end: '11:00', cat: 'health', repeat: 'weekly' }], projects: [{ id: 'p1', name: 'Old project', cat: 'money' }],
  goals: [{ id: 'g1', name: 'Old goal', pct: 40 }], habits: [{ id: 'h1', name: 'Journal the day', perWeek: 7 }, { id: 'h2', name: 'Swim', perWeek: 3 }], habitLog: { '2026-12-08': { h2: true } },
  notes: [{ id: 'n1', title: 'a note', text: 'x' }], post: { '2026-12-08': { lesson: 'wait for the sweep', rating: 'plan' } }, focus: { '2026-12-08': { n: 2, min: 50 } } };
const snapOld = JSON.stringify(agora), mt = C.normTasks([{ text: 'mine' }]), ms = C.blank();
const m1 = C.migrateAgora(agora, mt, ms, T0, today), m2 = C.migrateAgora(agora, mt, ms, T0, today);
const mtask = mt.find((t) => t.text === 'old task');
out.mig = { n: m1.n, did: m1.did, again: m2.did, tasks: mt.length, prio: mtask.prio, due: mtask.due, time: mtask.time, check: mtask.checklist.map((c) => [c.text, c.done]), proj: mtask.project, projOk: ms.projects.some((p) => p.id === mtask.project),
  habits: ms.habits.map((h) => h.name), cal: ms.events[0].cal, someday: mt.find((t) => t.text === 'old someday').status, untouched: JSON.stringify(agora) === snapOld, reviews: ms.reviews.length, focus: ms.focus.map((f) => [f.mins, f.imported]) };
/* the scheduler */
const st = C.normState({ prefs: { wake: '07:00', sleep: '22:00', daySet: true, buffer: 5, peak: 'morning', defEst: 30, fixed: [{ label: 'Work', days: [1, 2, 3, 4, 5], start: '09:00', end: '17:00' }] },
  events: [{ id: 'ev', title: 'Dentist', day: today, start: '18:00', end: '19:00' }] });
const tasks = C.normTasks([
  { id: 'k1', text: 'deep', due: today, est: 90, prio: 1, energy: 'high', created: 1 }, { id: 'k2', text: 'small', due: today, est: 20, prio: 3, created: 2 },
  { id: 'k3', text: 'blocked', due: today, est: 30, deps: ['k1'], created: 3 }, { id: 'k4', text: 'no est', status: 'today', created: 4 },
  { id: 'k5', text: 'huge', due: today, est: 600, created: 5 }, { id: 'k6', text: 'fixed time', due: today, time: '20:00', est: 30, created: 6 }, { id: 'k7', text: 'someday', status: 'someday', created: 7 }]);
const p1 = C.planDay(today, st, tasks, today, 6 * 60, {}), p2 = C.planDay(today, st, tasks, today, 6 * 60, {});
const busy = C.merge(C.busyOn(today, st, tasks)), ov = (b) => busy.some(([x, y]) => C.toMin(b.start) < y && C.toMin(b.end) > x);
out.plan = { same: JSON.stringify(p1) === JSON.stringify(p2), blocks: p1.blocks.map((b) => [b.id, b.start, b.end]), overlap: p1.blocks.some(ov), unplaced: p1.unplaced.map((u) => [u.id, u.why]),
  deepMorning: (p1.blocks.find((b) => b.id === 'k1') || {}).start, assumed: (p1.blocks.find((b) => b.id === 'k4') || {}).assumed, untouched: tasks.every((t) => !t.block) };
const copy = C.normTasks(JSON.parse(JSON.stringify(tasks)));
C.applyBlocks(copy, p1.blocks.map((b) => ({ id: b.id, day: today, start: b.start, end: b.end })), T0);
const rp = C.replan(st, copy, today, 20 * 60 + 30);
out.replan = rp.map((r) => [r.id, r.from.start, r.to && r.to.day, r.to && r.to.start]);
out.missed = C.missedBlocks(copy, today, 20 * 60 + 30).length;
/* lists + query */
const L = C.lists(C.normTasks([{ text: 'o', due: '2026-12-01' }, { text: 't', due: today }, { text: 'tm', due: '2026-12-10' }, { text: 'up', due: '2026-12-20' }, { text: 'in', status: 'inbox' },
  { text: 'sd', status: 'someday' }, { text: 'w', status: 'waiting' }, { text: 'any', status: '' }, { text: 'done', done: true, doneAt: 5 }, { text: 'legacy' }]), today);
out.lists = Object.fromEntries(Object.entries(L).map(([k, v]) => [k, v.map((t) => t.text)]));
const Q = C.normTasks([{ id: 'q1', text: 'call Joe', tags: ['mercury'], prio: 1, due: today }, { id: 'q2', text: 'gym', ctx: ['gym'], due: '2026-12-12', recur: { f: 'day' } }, { id: 'q3', text: 'old', due: '2026-12-01' }, { id: 'q4', text: 'wait', deps: ['q1'] }]);
out.query = { tag: C.query(Q, '#mercury', today).map((t) => t.id), p1: C.query(Q, '!1', today).map((t) => t.id), week: C.query(Q, 'due:week', today).map((t) => t.id), over: C.query(Q, 'due:overdue', today).map((t) => t.id),
  blocked: C.query(Q, 'is:blocked', today).map((t) => t.id), rep: C.query(Q, 'is:repeat', today).map((t) => t.id), words: C.query(Q, 'joe call', today).map((t) => t.id), ctx: C.query(Q, '@gym', today).map((t) => t.id) };
/* habits: one miss forgiven, two break the run */
const hb = C.normHabit({ id: 'h', name: 'walk', per: 'day', created: '2026-11-01' });
const log1 = { '2026-12-08': { h: 1 }, '2026-12-06': { h: 1 }, '2026-12-05': { h: 1 }, '2026-12-03': { h: 1 } };
const s1 = C.habitStats(hb, log1, today), s2 = C.habitStats(hb, { '2026-12-06': { h: 1 } }, today);
out.habit = { run: s1.streak, missedY: s1.missedY, run2: s2.streak, missedY2: s2.missedY, week: s1.week };
/* focus: finished work only */
const wk = Date.UTC(2026, 11, 8, 15);
const fw = C.focusWeek([C.normSession({ start: wk, mins: 25, full: true, task: 'q1' }), C.normSession({ start: wk, mins: 7, full: false, outcome: 'stuck' }), C.normSession({ start: wk, mins: 12, full: false, outcome: 'done', task: 'q2' }), C.normSession({ start: wk, mins: 50, imported: true, full: true })],
  C.normTasks([{ id: 'q1', text: 'a', done: true, doneAt: wk + 1000 }, { id: 'zz', text: 'b', done: true, doneAt: wk }]), today);
out.focus = { sessions: fw.sessions, mins: fw.mins, finished: fw.finished, viaFocus: fw.finishedFocus, started: fw.started };
/* goals */
const G = [C.normGoal({ id: 'v', level: 'vision', title: 'V' }), C.normGoal({ id: 'y', level: 'year', title: 'Y', parent: 'v', metric: 'manual', pct: 40 }), C.normGoal({ id: 'q', level: 'quarter', title: 'Q', parent: 'y', metric: 'tasks' }),
  C.normGoal({ id: 'm', level: 'month', title: 'M', metric: 'payouts', goal: 1000 }), C.normGoal({ id: 'f', level: 'year', title: 'F', metric: 'money', fin: 'e1' }), C.normGoal({ id: 'o', level: 'week', title: 'orphan', parent: 'gone' })];
const gt = C.normTasks([{ text: 'a', goal: 'q', done: true }, { text: 'b', goal: 'q' }, { text: 'c', goal: 'q' }, { text: 'd', goal: 'q', done: true }]);
const ctx = { tasks: gt, goals: G, fin: [{ id: 'e1', label: 'fund', target: 5000, saved: 1250 }], paid: 700, accts: {} };
out.goals = { tree: C.goalTree(G).map((x) => [x.g.id, x.depth]), v: C.goalProgress(G[0], ctx), y: C.goalProgress(G[1], ctx).pct, q: C.goalProgress(G[2], ctx), m: C.goalProgress(G[3], ctx), f: C.goalProgress(G[4], ctx),
  nopaid: C.goalProgress(G[3], { ...ctx, paid: null }).pct, pace: C.goalPace({ created: '2026-11-09', deadline: '2026-12-31' }, 25, today) };
/* suggestions: rules over his entries, each with a reason; none when there is nothing */
const sg = C.suggestions(st, C.normTasks([{ text: 'late 1', due: '2026-12-01' }, { text: 'late 2', due: '2026-12-07' }, { text: 'today 1', due: today, est: 600 }, { text: 'today 2', due: today, est: 300 }]), today, 600, { nowMs: T0 });
out.sug = sg.map((s) => [s.id, !!s.why, s.act && s.act.kind]);
out.sugEmpty = C.suggestions(C.blank(), [], today, 600, { nowMs: T0 }).length;
out.blank = (() => { const b = C.blank(); return [b.events.length, b.goals.length, b.projects.length, b.habits.length, b.reviews.length, b.focus.length, b.prefs.fixed.length]; })();
/* export / import */
const ex = C.exportObj(Q, st, T0), back = C.importObj(JSON.parse(JSON.stringify(ex)));
out.io = { ok: back.ok, n: back.n, kind: ex.kind, refuse: C.importObj({ kind: 'olympus-money-entries' }).ok, bad: C.importObj(null).ok, events: back.st.events.length };
/* fixed time past midnight + free time */
const sl = C.fixedOn([C.normFixed({ label: 'Sleep', days: [0, 1, 2, 3, 4, 5, 6], start: '23:00', end: '07:00' })], today);
out.sleep = sl.map((x) => [x.s, x.e]);
out.free = C.freeLeft(today, st, tasks, 6 * 60, today);
out.et = C.etToLocal('2026-12-09', '14:00');
console.log(JSON.stringify(out));
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False, "node not found")
        return
    tmp = tempfile.mkdtemp(prefix="asc-plan-")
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
    p = o["parse"]
    check("b. parser: 'call Joe tomorrow 3pm 30m #mercury !1' -> 'call Joe', tomorrow 15:00, 30 min, #mercury (dept Mercury), priority 1",
          p["joe"] == {"t": "call Joe", "d": "2026-12-10", "tm": "15:00", "e": 30, "p": 1, "tags": ["mercury"], "dept": "mercury", "rc": None, "st": "", "ctx": [], "pj": ""}, p["joe"])
    check("b. parser: 'gym every mon wed fri 7am 1h #fitness' repeats Mon/Wed/Fri from today (a Wednesday), 07:00, 60 min",
          p["gym"]["t"] == "gym" and p["gym"]["rc"] == {"f": "week", "n": 1, "wd": [1, 3, 5]} and p["gym"]["d"] == "2026-12-09" and p["gym"]["tm"] == "07:00" and p["gym"]["e"] == 60, p["gym"])
    check("b. parser: 'every month on dec 1' -> the next 1st (Jan 1), not next December; '9-9:15am every weekday' -> 09:00 for 15 min, weekdays",
          p["rent"]["d"] == "2027-01-01" and p["rent"]["rc"] == {"f": "month", "n": 1, "dom": 1} and p["range"]["tm"] == "09:00" and p["range"]["e"] == 15 and p["range"]["rc"]["wd"] == [1, 2, 3, 4, 5], (p["rent"], p["range"]))
    check("b. parser keeps plain words: 'read chapters 2-3' and 'buy sun cream' stay text with no date (short weekday names need on / next / by)",
          p["chapters"]["t"] == "read chapters 2-3" and not p["chapters"]["d"] and p["sun"]["t"] == "buy sun cream" and not p["sun"]["d"] and p["sun"]["st"] == "inbox", (p["chapters"], p["sun"]))
    check("b. parser: next fri 10:30 (Dec 18), jan 15 !2 (next year), 12/22 2pm, someday, tonight 20:00, in 3 days @phone +launch, 'lunch at 1' = 13:00, a passed time goes to tomorrow",
          p["next"]["d"] == "2026-12-18" and p["next"]["tm"] == "10:30" and p["tax"]["d"] == "2027-01-15" and p["tax"]["p"] == 2 and p["us"]["d"] == "2026-12-22" and p["us"]["tm"] == "14:00"
          and p["someday"]["st"] == "someday" and p["someday"]["t"] == "learn piano" and p["tonight"]["tm"] == "20:00" and p["tonight"]["d"] == "2026-12-09"
          and p["rel"]["d"] == "2026-12-12" and p["rel"]["ctx"] == ["phone"] and p["rel"]["pj"] == "launch" and p["at"]["tm"] == "13:00" and p["past"]["d"] == "2026-12-10" and p["plain"]["st"] == "inbox", p)
    rc = o["recur"]
    check("b. recurrence: an overdue daily task done today comes back tomorrow (never in the past); Mon/Wed/Fri done on Wed -> Fri; Jan 31 monthly -> Feb 28; the done copy stays",
          rc["a"] == "2026-12-10" and rc["aDone"] and rc["b"] == "2026-12-11" and rc["feb"] == "2027-02-28" and rc["n"] == 5 and rc["hist"] == ["repeat"], rc)
    check("b. one store: old {text, done} items keep text + done, get an id, and an undated open one lands on Today; junk rows are dropped",
          o["old"] == [["old one", False, "today", True], ["old done", True, "today", True], ["just text", False, "today", True]], o["old"])
    m = o["mig"]
    check("b. old planner (planner.agora.v2): tasks (priority 3->1, date + time, sub-steps -> checklist, project link), events (health -> fitness), goals, notes, reviews, focus copied once; never changed; a second run does nothing",
          m["did"] and m["again"] is False and m["untouched"] and m["n"]["tasks"] == 2 and m["prio"] == 1 and m["due"] == "2026-12-10" and m["time"] == "09:00" and m["check"] == [["sub step", True]]
          and m["projOk"] and m["cal"] == "fitness" and m["someday"] == "someday" and m["reviews"] == 1 and m["focus"] == [[50, True]] and m["tasks"] == 3, m)
    check("b. old planner: its three starter habits are NOT copied as his (unless he ticked them); 'Swim' (ticked) is", m["habits"] == ["Swim"], m["habits"])
    pl = o["plan"]
    check("b. scheduler: deterministic (same entries -> same plan), never over work 9-5 / the 6 PM event / the 8 PM timed task, proposes only (no task changed before Accept)",
          pl["same"] and not pl["overlap"] and pl["untouched"] and len(pl["blocks"]) >= 3, pl)
    check("b. scheduler: high-focus task in the morning before work, the dependent task waits ('waiting on'), the 10 h task does not fit, a missing estimate is assumed and said",
          pl["deepMorning"] == "07:00" and any(u[0] == "k3" and "waiting on" in u[1] for u in pl["unplaced"]) and any(u[0] == "k5" and "no free" in u[1] for u in pl["unplaced"])
          and pl["assumed"] is True and not any(b[0] in ("k6", "k7") for b in pl["blocks"]), pl)
    check("b. re-plan: blocks that passed (it is 8:30 PM) are proposed for later today or tomorrow, each with its old time", o["missed"] >= 1 and all(r[2] in ("2026-12-09", "2026-12-10") for r in o["replan"] if r[2]) and len(o["replan"]) == o["missed"], o["replan"])
    L = o["lists"]
    check("b. lists: overdue, today (incl. the old undated item), tomorrow, upcoming, inbox, anytime, someday, waiting, done",
          L["overdue"] == ["o"] and sorted(L["today"]) == ["legacy", "t"] and L["tomorrow"] == ["tm"] and L["upcoming"] == ["up"] and L["inbox"] == ["in"] and L["anytime"] == ["any"]
          and L["someday"] == ["sd"] and L["waiting"] == ["w"] and L["done"] == ["done"], L)
    q = o["query"]
    check("b. search / saved-filter language: #tag, !1, due:week, due:overdue, is:blocked, is:repeat, @context, words in any order",
          q == {"tag": ["q1"], "p1": ["q1"], "week": ["q1", "q2"], "over": ["q3"], "blocked": ["q4"], "rep": ["q2"], "words": ["q1"], "ctx": ["q2"]}, q)
    hb = o["habit"]
    check("b. habits: one missed day does not break the run (4 done days with single gaps = a 4-day run), two missed days in a row do; yesterday missed is offered for recovery",
          hb["run"] == 4 and hb["missedY"] is False and hb["run2"] == 0 and hb["missedY2"] is True, hb)
    f = o["focus"]
    check("b. focus week: only full sessions or sessions ending with the task done count (25 + 12 min), the stuck early stop and the imported old total do not; tasks finished counted",
          f["sessions"] == 2 and f["mins"] == 37 and f["finished"] == 2 and f["viaFocus"] == 1 and f["started"] == 3, f)
    g = o["goals"]
    check("b. goals: the tree (vision > annual > quarterly, an orphan becomes a root), tasks-progress 2/4 = 50%, payouts $700 / $1,000 = 70% (null when the money file is missing), Money savings goal 25%, vision = average of its sub-goals",
          [x[0] for x in g["tree"]][:3] == ["v", "y", "q"] and [x[1] for x in g["tree"]][:3] == [0, 1, 2] and any(x[0] == "o" and x[1] == 0 for x in g["tree"])
          and g["q"]["pct"] == 50 and g["m"]["pct"] == 70 and g["nopaid"] is None and g["f"]["pct"] == 25 and "entered by you" in g["f"]["text"] and g["v"]["pct"] == 40 and g["y"] == 40, g)
    check("b. goal pace is labeled an estimate", g["pace"] and "(estimate)" in g["pace"]["text"], g["pace"])
    sids = [s[0] for s in o["sug"]]
    check("b. JARVIS suggestions: rules with a reason each (2 overdue -> move them, too much for the free time -> move to tomorrow); nothing at all when there are no entries",
          "overdue" in sids and "overfull" in sids and all(s[1] for s in o["sug"]) and o["sugEmpty"] == 0, o["sug"])
    check("b. a blank plan is empty: no sample events, goals, projects, habits, reviews, focus or commitments", o["blank"] == [0, 0, 0, 0, 0, 0, 0], o["blank"])
    io = o["io"]
    check("b. export / import: kind olympus-planner round-trips tasks and events; a money export or junk is refused", io["ok"] and io["n"] == 4 and io["kind"] == "olympus-planner" and io["refuse"] is False and io["bad"] is False and io["events"] == 1, io)
    check("b. a commitment past midnight (sleep 23:00-07:00) is split over the two days; New York 14:00 shows at 14:00 on a New York phone",
          o["sleep"] == [[0, 420], [1380, 1440]] and o["et"] == {"day": "2026-12-09", "time": "14:00"}, (o["sleep"], o["et"]))


# ------------------------------------------------------------------------------------------------ browser
def ny_day(k=0):
    return (D.datetime.now(ZoneInfo(TZ)).date() + D.timedelta(days=k)).isoformat()


def seed():
    ms = int(time.time() * 1000)
    f = ny_day
    tasks = [
        {"id": "x1", "text": "FIXTURE call Joe about the site", "due": f(0), "time": "23:30", "est": 20, "prio": 1, "tags": ["mercury"], "dept": "mercury", "created": ms},
        {"id": "x2", "text": "FIXTURE write proposal draft", "due": f(0), "est": 45, "prio": 2, "energy": "high", "created": ms, "project": "p1"},
        {"id": "x3", "text": "FIXTURE pay invoice", "due": f(-2), "prio": 3, "created": ms},
        {"id": "x4", "text": "FIXTURE review trades", "status": "today", "est": 20, "created": ms, "recur": {"f": "day", "n": 1}},
        {"id": "x5", "text": "FIXTURE send contract", "due": f(1), "deps": ["x2"], "created": ms, "project": "p1"},
        {"id": "x6", "text": "FIXTURE inbox idea", "status": "inbox", "created": ms},
        {"id": "x7", "text": "FIXTURE learn piano", "status": "someday", "created": ms},
        {"id": "x8", "text": "FIXTURE gym", "due": f(3), "time": "07:00", "est": 60, "created": ms, "checklist": [{"text": "warm up", "done": True}, {"text": "squats"}]},
        {"text": "FIXTURE old style task", "done": False},
    ]
    st = {"kind": "olympus-planner", "v": 2, "prefs": {"wake": "00:00", "sleep": "23:59", "daySet": True, "fixed": [{"id": "f1", "label": "FIXTURE Work", "days": [0, 1, 2, 3, 4, 5, 6], "start": "09:00", "end": "13:00", "kind": "work"}]},
          "events": [{"id": "e1", "title": "FIXTURE dentist", "cal": "personal", "day": f(0), "start": "17:00", "end": "17:45", "remind": 15, "loc": "Main St"},
                     {"id": "e2", "title": "FIXTURE team sync", "cal": "work", "day": f(-7), "start": "13:30", "end": "14:00", "repeat": "weekly"}],
          "goals": [{"id": "g0", "level": "vision", "title": "FIXTURE vision line", "created": f(-30)}, {"id": "g1", "level": "year", "title": "FIXTURE annual goal", "parent": "g0", "deadline": f(200), "metric": "manual", "pct": 30, "created": f(-30), "next": "FIXTURE next step"},
                    {"id": "g2", "level": "quarter", "title": "FIXTURE quarter goal", "parent": "g1", "milestones": [{"text": "a", "done": True}, {"text": "b"}], "created": f(-20)}],
          "projects": [{"id": "p1", "name": "FIXTURE project", "dept": "mercury", "deadline": f(5), "created": f(-10)}],
          "habits": [{"id": "h1", "name": "FIXTURE walk", "per": "day", "created": f(-20)}, {"id": "h2", "name": "FIXTURE read", "per": "week", "target": 3, "created": f(-20)}],
          "habitLog": {f(-2): {"h1": 1}, f(-3): {"h1": 1, "h2": 1}}}
    return {"ren.planner.tasks": json.dumps(tasks), "ren.planner.v2": json.dumps(st)}


NEWS = None


def news():
    return json.dumps({"v": 1, "built": ny_day(-1), "from": ny_day(-3), "to": ny_day(20), "events": [{"date": ny_day(0), "time": "14:00", "title": "FIXTURE CPI release", "impact": "high", "country": "USD"},
                                                                                                         {"date": ny_day(2), "time": "08:30", "title": "FIXTURE jobs report", "impact": "high", "country": "USD"}]})


VIEWS = ["today", "tasks", "cal", "goals", "projects", "focus", "habits", "review", "settings"]
LS = "() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), s: JSON.parse(localStorage.getItem('ren.planner.v2') || '{}') })"


def opened(p, origin, view, w=390, h=844):
    p.goto(f"{origin}/renaissance/planner.html#{view}", wait_until="load")
    p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
    p.wait_for_timeout(900)


def browser():
    srv, origin = AK.serve(overrides={"/home.json": None, "/nq/news_week.json": news()})
    shots = os.environ.get("AGORA_SHOTS")
    try:
        with AK.browser() as br:
            # night-d-intro 2026-12-10: the browser's clock is pinned to today 12:00 PM New York (it still ticks), so the schedule checks
            # (free gaps, the 2:00 PM news) mean the same thing whenever the suite runs; late at night the day had no free gap left
            noon = D.datetime.combine(D.datetime.now(ZoneInfo(TZ)).date(), D.time(12, 0), tzinfo=ZoneInfo(TZ))
            _ctx = functools.partial(br.new_context, timezone_id=TZ, locale="en-US")

            def _pinned(*a, **k):
                c = _ctx(*a, **k)
                c.clock.install(time=noon)
                return c
            br.new_context = _pinned
            S = seed()
            for w, h in ((390, 844), (375, 667)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, storage=S)
                for v in VIEWS:
                    opened(p, origin, v)
                    offs = [u for u in off if not u.startswith(FONTS)]
                    for cv in (["day", "3day", "week", "month", "agenda"] if v == "cal" else [None]):
                        if cv:
                            p.evaluate(f"() => {{ const b = [...document.querySelectorAll('.seg button')].find((x) => x.textContent === {json.dumps({'day': 'Day', '3day': '3 days', 'week': 'Week', 'month': 'Month', 'agenda': 'Agenda'}[cv])}); b.click(); }}")
                            p.wait_for_timeout(250)
                        pe = [x for x in errs if "Failed to load" not in x]
                        tp = AK.taps(p)
                        check(f"c. {v}{' ' + cv if cv else ''} {w}x{h}: 0 page errors, no sideways scroll, taps >= 44 px, only local requests (+ Google Fonts)",
                              not pe and AK.no_sideways(p) and not tp and not offs, (pe[:3], tp[:5], offs[:3]))
                    if shots and w == 390:
                        for scheme in ("light", "dark"):
                            p.evaluate("(t) => document.documentElement.setAttribute('data-theme', t)", scheme); p.wait_for_timeout(150)
                            p.screenshot(path=os.path.join(shots, f"planner-{v}-{scheme}.png"), full_page=True)
                if w == 390:
                    flows(p, origin)
                ctx.close()
            migration(br, origin)
            home(br, origin, S)
            dark(br, origin, S)
    finally:
        srv.shutdown()


def flows(p, origin):
    opened(p, origin, "today")
    r = p.evaluate("""() => { const q = document.querySelector('.qa-box').getBoundingClientRect(), s = [...document.querySelectorAll('.card')].find((c) => /Schedule/.test(c.querySelector('h2') ? c.querySelector('h2').textContent : ''));
      const sr = s.getBoundingClientRect(); s.scrollIntoView({ block: 'start' }); const s2 = s.getBoundingClientRect(), add = document.getElementById('addBtn').getBoundingClientRect(), nav = document.querySelector('.nav').getBoundingClientRect();
      const fixed = [...document.querySelectorAll('body *')].filter((e) => getComputedStyle(e).position === 'fixed' && !e.closest('.tabbar') && e.getBoundingClientRect().height > 0).map((e) => e.className);
      return { qBottom: q.bottom, sTop: sr.top, overlap: !(q.bottom <= sr.top || q.top >= sr.bottom), addOver: add.bottom > s2.top + 1 && add.top < s2.bottom && s2.top < add.bottom, navBottom: nav.bottom, s2top: s2.top, fixed,
        text: s.innerText, top3: document.querySelector('.card').innerText, body: document.getElementById('view').innerText }; }""")
    check("c. Today: quick add sits above the schedule and never covers it; the add button lives in the planner bar, not floating over the schedule (no fixed element but the tab bar)",
          not r["overlap"] and r["qBottom"] <= r["sTop"] and not r["fixed"], r)
    check("c. Today: the schedule shows his fixed work, his event, the timed task, the bot's high-impact news (FIXTURE CPI at 2:00 PM, from nq/news_week.json), free gaps and a Plan button",
          "FIXTURE Work" in r["text"] and "FIXTURE dentist" in r["text"] and "FIXTURE call Joe" in r["text"] and "FIXTURE CPI release" in r["text"] and "2:00 PM" in r["text"] and "Free" in r["text"], r["text"][:600])
    check("c. Today: top 3 suggestions carry their reason; overdue listed with 'All to today'; the dependent task waits; JARVIS suggests with 'Why:'",
          "Suggested ·" in r["top3"] and "Overdue" in r["body"] and "All to today" in r["body"] and "JARVIS suggests" in r["body"] and "Why:" in r["body"], r["body"][:900])
    p.fill("#qaToday", "call Joe tomorrow 3pm 30m #mercury !1")
    chips = p.inner_text(".qa-prev")
    p.press("#qaToday", "Enter"); p.wait_for_timeout(300)
    t = [x for x in p.evaluate(LS)["t"] if x["text"] == "call Joe"]
    check("c. quick add: the preview chips show what was understood, then it saves ONE task: tomorrow 15:00, 30 min, #mercury, P1, on this phone",
          "Tomorrow" in chips and "3:00 PM" in chips and "30 min" in chips and "#mercury" in chips and "P1" in chips and len(t) == 1 and t[0]["due"] == ny_day(1) and t[0]["time"] == "15:00"
          and t[0]["est"] == 30 and t[0]["prio"] == 1 and t[0]["tags"] == ["mercury"], (chips, t))
    check("c. the saved note says 'Saved on this phone'", "Saved on this phone" in p.inner_text("[data-saved]"))
    # plan my day: a proposal, nothing changes until Accept
    before = p.evaluate(LS)["t"]
    p.click("text=Plan my day"); p.wait_for_timeout(300)
    prop = p.inner_text("#sheet")
    mid = p.evaluate(LS)["t"]
    p.click("#sheet >> text=/^Accept plan/"); p.wait_for_timeout(300)
    after = p.evaluate(LS)
    blocks = [x for x in after["t"] if x.get("block")]
    work = (9 * 60, 13 * 60)
    m = lambda s: int(s[:2]) * 60 + int(s[3:])  # noqa: E731
    clash = [b["text"] for b in blocks if m(b["block"]["start"]) < work[1] and m(b["block"]["end"]) > work[0] and b["block"]["day"] == ny_day(0)]
    check("c. Plan my day: a proposal with reasons; nothing saved until Accept; then planned blocks that never sit on the fixed work hours; events never moved",
          "Accept plan" in prop and "Fixed:" in prop and mid == before and blocks and not clash and after["s"]["events"][0]["start"] == "17:00", (prop[:300], clash))
    # tasks: search + bulk move
    opened(p, origin, "tasks")
    p.fill("input[type=search]", "#mercury"); p.wait_for_timeout(200)
    found = p.inner_text("#view")
    check("c. Tasks: '#mercury' finds the Mercury tasks only", "FIXTURE call Joe" in found and "FIXTURE pay invoice" not in found, found[:400])
    p.fill("input[type=search]", ""); p.wait_for_timeout(100)
    p.click(".lists >> text=Inbox"); p.wait_for_timeout(150)
    p.click("text=Select"); p.wait_for_timeout(150)
    p.check(".sel input"); p.click(".bulk >> text=Tomorrow"); p.wait_for_timeout(250)
    idea = [x for x in p.evaluate(LS)["t"] if x["text"] == "FIXTURE inbox idea"][0]
    check("c. Tasks: bulk edit moves the selected inbox task to tomorrow and records it in its history", idea["due"] == ny_day(1) and any(h["a"] == "moved" for h in idea["history"]), idea)
    # task editor
    p.click(".lists >> text=Tomorrow"); p.wait_for_timeout(150)
    p.click("text=FIXTURE send contract"); p.wait_for_timeout(250)
    ed = p.inner_text("#sheet")
    check("c. the task editor: date, time, priority, list, repeat, estimate / actual, energy, department, project, goal, tags, notes, checklist, dependencies (waits on the proposal draft), history",
          all(k in ed for k in ("Date", "Priority", "Repeat", "Estimate", "Actual", "Energy", "Department", "Project", "Goal", "Tags", "Checklist", "Waits on", "FIXTURE write proposal draft", "History")), ed[:500])
    p.keyboard.press("Escape"); p.wait_for_timeout(150)
    # calendar: a new event
    opened(p, origin, "cal")
    p.click("text=+ Event"); p.wait_for_timeout(200)
    p.fill("#sheet input[aria-label=Title]", "FIXTURE new event"); p.click("#sheet >> text=Add event"); p.wait_for_timeout(250)
    ev = [e for e in p.evaluate(LS)["s"]["events"] if e["title"] == "FIXTURE new event"]
    check("c. Calendar: + Event saves an event on this phone; economic news is labeled with its source and age", len(ev) == 1 and "high-impact US calendar" in p.inner_text("#view"), ev)
    # goals: tree
    opened(p, origin, "goals")
    gt = p.inner_text("#view")
    check("c. Goals: the tree vision > annual > quarterly with progress (30% set by you, 1 of 2 milestones) and the next action", "FIXTURE vision line" in gt and "30%" in gt and "1 of 2 milestones" in gt and "Next: FIXTURE next step" in gt, gt[:500])
    # focus: start + cancel
    opened(p, origin, "focus")
    p.select_option("#view select", "x2"); p.click("text=/^Start \\d+ min/"); p.wait_for_timeout(1300)
    tm = p.evaluate(LS)["s"].get("timer")
    clock = p.inner_text("#fClock")
    p.click("text=Cancel"); p.wait_for_timeout(200)
    check("c. Focus: a timer on the chosen task survives on this phone (it ticks), Cancel drops it unsaved", tm and tm["task"] == "x2" and re.match(r"\d+:\d\d", clock) and not p.evaluate(LS)["s"].get("timer") and not [s for s in p.evaluate(LS)["s"]["focus"]], (tm, clock))
    # habits
    opened(p, origin, "habits")
    p.click("[aria-label='Done today: FIXTURE walk']"); p.wait_for_timeout(200)
    hl = p.evaluate(LS)["s"]["habitLog"]
    check("c. Habits: ticking today saves it; a missed yesterday offers 'I did it yesterday' gently", hl.get(ny_day(0), {}).get("h1") == 1 and "I did it yesterday" in p.inner_text("#view"), (hl, p.inner_text("#view")[:300]))
    # reviews
    opened(p, origin, "review")
    p.click(".seg >> text=Morning"); p.wait_for_timeout(150)
    p.fill("#view textarea >> nth=0", "FIXTURE ship the proposal"); p.click("text=Save entry"); p.wait_for_timeout(200)
    s = p.evaluate(LS)["s"]
    check("c. Reviews: a morning entry is saved and its line becomes today's focus", len(s["reviews"]) == 1 and s["dayFocus"].get(ny_day(0)) == "FIXTURE ship the proposal", s["reviews"])
    # backup
    opened(p, origin, "settings")
    with p.expect_download(timeout=5000) as d:
        p.click("text=Export backup")
    tmpd = tempfile.mkdtemp(prefix="asc-plan-dl-")
    try:
        fp = os.path.join(tmpd, "x.json"); d.value.save_as(fp)
        with open(fp, encoding="utf-8") as fh:
            exp = json.load(fh)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    check("c. Export: a JSON file of kind olympus-planner with every task and the plan", exp.get("kind") == "olympus-planner" and len(exp.get("tasks", [])) >= 9 and exp["state"]["events"], list(exp)[:5])
    p.click("text=Import a backup"); p.fill("textarea[aria-label='Paste a backup']", '{"kind":"olympus-money-entries"}'); p.click("text=Import pasted text"); p.wait_for_timeout(200)
    check("c. Import: a foreign file is refused with a plain message and nothing changes", "not an Olympus planner export" in p.inner_text("#backup") and len(p.evaluate(LS)["t"]) >= 9)
    # the plan in memory is the plan on the phone (the kit re-seeds storage on every load, so no reload here)
    check("c. what the page shows is what is saved on this phone (tasks + the new event)",
          p.evaluate("() => window.PLANNER.A.tasks.length") == len(p.evaluate(LS)["t"]) >= 10 and "FIXTURE new event" in json.dumps(p.evaluate(LS)["s"]["events"]))


def migration(br, origin):
    old = {"v": 2, "tasks": [{"id": "t1", "text": "FIXTURE old planner task", "day": ny_day(0), "done": False, "prio": 3, "lane": "next"}], "events": [], "projects": [], "goals": [],
           "habits": [{"id": "h1", "name": "Journal the day", "perWeek": 7}], "habitLog": {}, "notes": []}
    raw = json.dumps(old)
    ctx, p, errs, seen, off = AK.page(br, origin, storage={"planner.agora.v2": raw})
    opened(p, origin, "today")
    r = p.evaluate("() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), s: JSON.parse(localStorage.getItem('ren.planner.v2') || '{}'), old: localStorage.getItem('planner.agora.v2') })")
    p.reload(wait_until="load"); p.wait_for_timeout(700)
    n2 = len(p.evaluate(LS)["t"])
    check("c. the old planner's tasks are copied in once on first open (P1, today), its starter habit is not, its own data is left exactly as it was; a reload copies nothing again",
          [t["text"] for t in r["t"]] == ["FIXTURE old planner task"] and r["t"][0]["prio"] == 1 and r["t"][0]["due"] == ny_day(0) and not r["s"]["habits"] and r["old"] == raw and n2 == 1
          and "FIXTURE old planner task" in p.inner_text("#view"), r)
    ctx.close()


def home(br, origin, S):
    ctx, p, errs, seen, off = AK.page(br, origin, storage=S)
    p.goto(f"{origin}/renaissance/home.html", wait_until="load"); p.wait_for_timeout(2500)
    t = p.inner_text("#hToday")
    check("c. Home 'Today' reads the planner's one list: today's and overdue tasks (overdue marked), never someday, inbox or future ones",
          "FIXTURE call Joe" in t and "Overdue" in t and "FIXTURE learn piano" not in t and "FIXTURE gym" not in t and "FIXTURE inbox idea" not in t, t[:400])
    ctx.close()


def dark(br, origin, S):
    ctx, p, errs, seen, off = AK.page(br, origin, storage=S)
    p.emulate_media(color_scheme="light")
    opened(p, origin, "today")
    bg = p.evaluate("() => getComputedStyle(document.body).backgroundColor")
    nums = [int(x) for x in re.findall(r"\d+", bg)[:3]]
    opened(p, origin, "settings")
    p.click("[aria-label=Theme] >> text=Light"); p.wait_for_timeout(300)
    bg2 = [int(x) for x in re.findall(r"\d+", p.evaluate("() => getComputedStyle(document.body).backgroundColor"))[:3]]
    check("c. dark (OLYMPUS NIGHT) by default even on a light phone, and 'Light' in My day switches it", sum(nums) < 120 and sum(bg2) > 600, (bg, bg2))
    ctx.close()


if __name__ == "__main__":
    static()
    node_part()
    browser()
    AK.finish()
