"""THE DAY RIBBON of the Planner (t-planner 2026-12-25): Today is one ribbon he works with a thumb, and his saved data survives it.

    python -X utf8 -m tests.test_planner_ribbon        (under a minute; no network: every request off the local port is aborted)

a. scaleOf (wcribbon.js), the elastic clock: goes one way only, inv() is its inverse to the minute, a busy hour is never squeezed.
b. OLD DATA (a FIXTURE save as an older planner wrote it: short rows, no new fields) opens with nothing lost: opening writes nothing; every
   later change leaves every other row's saved fields as they were.
c. THUMB (real touch events): the grip drags a block to a new time; hold + drag does the same; a quick up / down stroke scrolls and moves
   nothing; swipe right = done; swipe left = tomorrow; hold a task row + drop = that day; a tap on free time adds there; a repeating event
   moves on this day only.
d. UNDO: on screen whenever there is something to take back (also scrolled down), survives a reload, brings back exactly the first state;
   Redo works; a row another page wrote meanwhile (JARVIS, Home) is never wiped by it.
e. 0 console errors, taps >= 44 px, no sideways scroll, in the dark and the light theme; three things at once stay readable.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
DAY = "2026-12-24"
TASKS = [
    {"id": "t1", "text": "Send the proposal", "due": DAY, "prio": 1, "est": 45, "created": 1, "note": "keep this note", "tags": ["web"]},
    {"id": "t2", "text": "Call the bank", "due": DAY, "time": "15:00", "est": 20, "created": 2},
    {"id": "t3", "text": "Review two demo sites", "status": "today", "est": 60, "created": 3, "block": {"day": DAY, "start": "13:30", "end": "14:30"}},
    {"id": "t4", "text": "Groceries", "status": "today", "created": 4},
    {"id": "t5", "text": "Old invoice", "due": "2026-12-22", "created": 5},
    {"id": "t6", "text": "Dentist", "status": "inbox", "created": 6},
    {"id": "t7", "text": "Paid the rent", "done": True, "doneAt": 1764600000000, "created": 7},
]
STATE = {"events": [
    {"id": "e1", "title": "Gym", "cal": "fitness", "day": DAY, "start": "07:00", "end": "08:00", "repeat": "none"},
    {"id": "e2", "title": "Lunch", "cal": "personal", "day": DAY, "start": "12:00", "end": "13:00", "repeat": "weekly"},
    {"id": "e3", "title": "Site call", "cal": "business", "day": DAY, "start": "16:30", "end": "17:00", "repeat": "none", "loc": "Zoom"}],
    "goals": [{"id": "g1", "title": "First 5 clients", "level": "quarter", "deadline": "2027-03-31"}],
    "prefs": {"wake": "07:00", "sleep": "22:00", "daySet": True}}
SAVE = {"ren.planner.tasks": json.dumps(TASKS), "ren.planner.v2": json.dumps(STATE)}
READ = "() => ({ t: JSON.parse(localStorage['ren.planner.tasks'] || '[]'), s: JSON.parse(localStorage['ren.planner.v2'] || '{}') })"


def lost(old, new):
    """every field of every old row that is not in the new save as it was"""
    by = {r["id"]: r for r in new}
    return [f"{r['id']}.{k}" for r in old for k, v in r.items() if by.get(r["id"], {}).get(k, "gone") != v]


class Phone:
    def __init__(self, br, origin, save, theme="dark", at="2026-12-24T10:42:00-05:00"):
        self.ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, timezone_id="America/New_York")
        self.ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
        self.origin, self.errs = origin, []
        p = self.p = self.ctx.new_page()
        p.on("pageerror", lambda e: self.errs.append(str(e)))
        p.on("console", lambda m: self.errs.append(m.text) if m.type == "error" and "Failed to load" not in m.text and "net::ERR" not in m.text else None)
        p.goto(origin + "/renaissance/base.css")
        p.evaluate("([s, th]) => { for (const k in s) localStorage[k] = s[k]; localStorage['ren.theme'] = th; }", [save, theme])
        p.clock.install(time=at)
        self.cdp = self.ctx.new_cdp_session(p)
        self.open()

    def open(self):
        self.p.goto(self.origin + "/renaissance/planner.html?nointro=1#daily")
        self.p.wait_for_selector(".wc-rb")
        self.p.wait_for_timeout(900)

    def data(self):
        return self.p.evaluate(READ)

    def task(self, i):
        return next(t for t in self.data()["t"] if t["id"] == i)

    def at(self, sel):
        """the middle of an element, after bringing it to the middle of the screen; any old note is put away first"""
        self.p.evaluate("(s) => { const t = document.getElementById('toast'); if (t) t.hidden = true; document.querySelector(s).scrollIntoView({ block: 'center', behavior: 'instant' }); }", sel)
        self.p.wait_for_timeout(120)
        return self.p.evaluate("(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }", sel)

    def touch(self, kind, x=0, y=0):
        self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": x, "y": y}]})

    def stroke(self, a, b, hold=0):
        self.touch("touchStart", *a)
        self.p.wait_for_timeout(hold)
        for i in range(1, 11):
            self.touch("touchMove", a[0] + (b[0] - a[0]) * i / 10, a[1] + (b[1] - a[1]) * i / 10)
            self.p.wait_for_timeout(16)
        self.touch("touchEnd")
        self.p.wait_for_timeout(450)

    def undo(self):
        self.p.click("#wcUndo")
        self.p.wait_for_timeout(120)


def browser():
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            f = Phone(br, origin, SAVE)
            p = f.p
            # a
            r = p.evaluate("""async () => { const day = await (await fetch('wcday.js')).text(), src = new URL(day.match(/wcribbon\\.js\\?v=\\d+/)[0], location.href).href;
              const R = await import(src), out = [];
              for (const [a, z, busy, need, past] of [[420, 1320, [[720, 780], [810, 870]], [], 0], [0, 1439, [], [], 700], [360, 1439, [[600, 615], [600, 700], [1400, 1439]], [], 640]]) {
                const S = R.scaleOf(a, z, busy, need, past); let up = true, err = 0, last = -1;
                for (let m = a; m <= z; m++) { const y = S.y(m); if (!(y > last)) up = false; last = y; err = Math.max(err, Math.abs(S.inv(y) - m)); }
                out.push({ up, err, h: S.height }); } return out; }""")
            check("a. the elastic clock goes one way and a drop reads back the minute it was drawn at", all(x["up"] and x["err"] < 0.01 and 200 < x["h"] < 4000 for x in r), r)
            # b
            d = f.data()
            check("b. an old save opens: every task and event is there, and opening alone changes nothing in it", d == {"t": TASKS, "s": STATE}, d)
            shown = p.evaluate("() => [...document.querySelectorAll('.rb-it')].map((x) => x.dataset.key)")
            check("b. the day shows its events, the timed task and the planned block, each once", sorted(shown) == ["block:t3", "event:e1", "event:e2", "event:e3", "task:t2"], shown)
            check("d. nothing to undo yet: no Undo button", not p.is_visible("#wcUndo"))
            # c
            y0 = p.evaluate("scrollY")
            x, y = f.at('.rb-it[data-key="block:t3"] .main')
            y0 = p.evaluate("scrollY")
            f.stroke((x, y), (x, y - 120))
            check("c. a quick stroke up scrolls the page and moves nothing", p.evaluate("scrollY") > y0 + 40 and f.data()["t"] == TASKS, [y0, p.evaluate("scrollY")])
            x, y = f.at('.rb-it[data-key="event:e3"] .rb-grip')
            f.stroke((x, y), (x, y - 60))
            e3 = next(e for e in f.data()["s"]["events"] if e["id"] == "e3")
            mins = lambda s: int(s[:2]) * 60 + int(s[3:])  # noqa: E731
            check("c. the grip drags an event earlier: same length, on a quarter hour", mins(e3["start"]) < 990 and mins(e3["start"]) % 15 == 0 and mins(e3["end"]) - mins(e3["start"]) == 30, e3)
            check("b. that move left every other event, the goals and every task as they were",
                  not lost([e for e in STATE["events"] if e["id"] != "e3"], f.data()["s"]["events"]) and not lost(STATE["goals"], f.data()["s"]["goals"]) and not lost(TASKS, f.data()["t"]), lost(TASKS, f.data()["t"]))
            x, y = f.at('.rb-it[data-key="block:t3"] .main')
            f.stroke((x, y), (x, y + 200), hold=380)
            b = f.task("t3")["block"]
            check("c. hold + drag moves a planned block later, an hour long as before", mins(b["start"]) > 810 and mins(b["end"]) - mins(b["start"]) == 60, b)
            x, y = f.at('.rb-it[data-key="event:e2"] .rb-grip')
            f.stroke((x, y), (x, y - 40))
            ev = f.data()["s"]["events"]
            e2 = next(e for e in ev if e["id"] == "e2")
            check("c. a repeating event moves on this day only: the series keeps its time, this day gets its own copy",
                  e2["start"] == "12:00" and e2["repeat"] == "weekly" and e2["ex"] == [DAY] and len(ev) == 4 and ev[-1]["title"] == "Lunch" and ev[-1]["repeat"] == "none", ev[-1])
            x, y = f.at('.rb-it[data-key="task:t2"] .main')
            f.stroke((x - 10, y), (x + 115, y + 4))
            check("c. swipe right finishes the task", f.task("t2")["done"] is True)
            x, y = f.at('#wcChecklist [data-id="t4"] .main')
            f.stroke((x + 70, y), (x - 60, y + 4))
            check("c. swipe left moves a task to tomorrow", f.task("t4")["due"] == "2026-12-25", f.task("t4"))
            x, y = f.at('#wcChecklist [data-id="t5"] .main')
            f.touch("touchStart", x, y)
            p.wait_for_timeout(420)
            q = p.evaluate("() => { const r = document.querySelectorAll('.wc-dock [data-day]')[3].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
            for i in range(1, 9):
                f.touch("touchMove", x + (q[0] - x) * i / 8, y + (q[1] - y) * i / 8)
                p.wait_for_timeout(16)
            f.touch("touchEnd")
            p.wait_for_timeout(350)
            check("c. hold a task and drop it on a day", f.task("t5")["due"] == "2026-12-27", f.task("t5"))
            f.at(".rb-free:last-of-type, .rb-free")
            p.locator(".rb-free button").last.tap()
            p.wait_for_selector(".rb-new input")
            k = p.evaluate("() => { const i = document.querySelector('.rb-new input'), r = i.getBoundingClientRect(); return { on: document.activeElement === i, top: r.top, hit: document.elementFromPoint(r.right - 6, r.top + 20) === i }; }")
            check("c. a tap on free time opens a line right there, ready to type, above the keyboard and covered by nothing", k["on"] and k["hit"] and 60 < k["top"] < 420, k)
            p.keyboard.type("Walk 20m")
            p.keyboard.press("Enter")
            p.wait_for_timeout(300)
            t = f.data()["t"][-1]
            check("c. Enter adds it on that day at that time", t["text"] == "Walk" and t["est"] == 20 and t["due"] == DAY and bool(t["time"]), t)
            # d
            p.evaluate("() => scrollTo(0, 0)")
            p.wait_for_timeout(150)
            p.evaluate("() => scrollTo(0, 500)")
            p.wait_for_timeout(450)
            u = p.evaluate("() => { const r = document.getElementById('wcUndo').getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { ok: !!(e && e.closest('#wcUndo')), away: document.getElementById('wcAdd').classList.contains('away') }; }")
            check("d. scrolled down Add tucks away and Undo stays, tappable", u["ok"] and u["away"], u)
            f.open()
            n = 0
            while p.is_visible("#wcUndo") and n < 30:
                f.undo()
                n += 1
            d = f.data()
            check("d. after a reload Undo still takes back all 7 changes, and the first save is back: nothing lost, nothing extra",
                  n == 7 and not lost(TASKS, d["t"]) and len(d["t"]) == len(TASKS) and not lost(STATE["events"], d["s"]["events"]) and len(d["s"]["events"]) == 3, {"n": n, "lost": lost(TASKS, d["t"]) + lost(STATE["events"], d["s"]["events"])})
            p.click("#toast button")
            p.wait_for_timeout(200)
            e3 = next(e for e in f.data()["s"]["events"] if e["id"] == "e3")
            check("d. Redo puts the last one back", e3["start"] != "16:30" and p.is_visible("#wcUndo"), e3)
            o = f.ctx.new_page()
            o.goto(origin + "/renaissance/base.css")
            o.evaluate("() => { const a = JSON.parse(localStorage['ren.planner.tasks']); a.push({ id: 'jj', text: 'From JARVIS', status: 'today', created: 9 }); localStorage['ren.planner.tasks'] = JSON.stringify(a); }")
            p.wait_for_timeout(500)
            check("d. a task JARVIS wrote meanwhile shows up, and the older steps can no longer wipe it", "From JARVIS" in p.inner_text("#wcChecklist") and not p.is_visible("#wcUndo"))
            f.at('#wcChecklist [data-id="t4"] .wc-check')
            p.click('#wcChecklist [data-id="t4"] .wc-check')
            p.wait_for_timeout(200)
            f.undo()
            check("d. undoing the next change keeps JARVIS's task", any(t["id"] == "jj" for t in f.data()["t"]) and f.task("t4").get("done") is not True)
            check("e. dark: 0 console errors, taps >= 44 px, no sideways scroll", not f.errs and not AK.taps(p) and AK.no_sideways(p), [f.errs[:3], AK.taps(p)[:4]])
            f.ctx.close()
            # e: light, with three things at once
            st = json.loads(json.dumps(STATE))
            st["events"] += [{"id": "o1", "title": "Client meeting", "cal": "business", "day": DAY, "start": "12:15", "end": "13:30", "repeat": "none"},
                             {"id": "o2", "title": "Pick up parcel", "cal": "personal", "day": DAY, "start": "12:30", "end": "12:45", "repeat": "none"}]
            f = Phone(br, origin, {"ren.planner.tasks": json.dumps(TASKS), "ren.planner.v2": json.dumps(st)}, theme="light")
            w = f.p.evaluate("() => { const it = [...document.querySelectorAll('.rb-it.nar')], R = it.map((x) => x.getBoundingClientRect()); return { n: it.length, w: it.map((x) => x.querySelector('b').getBoundingClientRect().width | 0), over: R.some((a, i) => R.some((b, j) => i < j && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)) }; }")
            check("e. three things at once sit side by side, never on each other, each name with room", w["n"] == 3 and not w["over"] and min(w["w"]) >= 56, w)
            check("e. light: 0 console errors, taps >= 44 px, no sideways scroll", not f.errs and not AK.taps(f.p) and AK.no_sideways(f.p), [f.errs[:3], AK.taps(f.p)[:4]])
            f.ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    browser()
    AK.finish()
