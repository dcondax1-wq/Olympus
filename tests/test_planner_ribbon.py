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
f. THE HORIZON (wcdawn.js, h-planner 2026-12-25): x -> minute -> x agree; the day film is wound to the time it is now; the sun, his blocks and
   the next free block; Book it = one block and nothing else touched; drag + let go = that hour, typed or tapped; the past plans nothing; a
   stroke up scrolls; the keys work; late at night it offers tomorrow; Undo brings back exactly the first save.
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
        self.p.wait_for_selector("#wcSched")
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

    def quiet(self):
        """the message after a change goes away (it carries its own Undo; the round button waits for it)"""
        self.p.evaluate("() => { const t = document.getElementById('toast'), b = t && t.querySelector('button'); if (b && b.textContent === 'Undo') t.remove(); }")
        self.p.wait_for_timeout(60)

    def can_undo(self):
        self.quiet()
        return self.p.is_visible("#wcUndo")

    def undo(self):
        self.quiet()
        self.p.click("#wcUndo")
        self.p.wait_for_timeout(120)


def horizon(br, origin):
    f = Phone(br, origin, SAVE)
    p = f.p
    st = "async () => { const D = await import(new URL(document.querySelector('script[src^=\"planner.js\"]') ? (await (await fetch('wcday.js')).text()).match(/wcdawn\\.js\\?v=\\d+/)[0] : '', location.href).href); return D; }"
    r = p.evaluate("async () => { const D = await (" + st + """)(); let err = 0; for (const w of [320, 402, 640]) for (let m = 0; m < 1440; m += 5) err = Math.max(err, Math.abs(D.minuteAt(D.edge(m, w, 500)[0], w) - m));
      const S = D.dawnState; return { err, in: D.edge(0, 402, 500)[0] > 14 && D.edge(1439, 402, 500)[0] < 388, sun: S.sun, rows: S.rows.length }; }""")
    check("f. the horizon: a point on it reads back its own minute at 3 widths, all 24 hours fit on the screen, his 5 blocks are on it", r["err"] < 0.1 and r["in"] and r["rows"] == 5, r)
    p.wait_for_timeout(1800)
    r = p.evaluate("async () => { const S = (await (" + st + ")()).dawnState; return { sun: S.sun, t: S.vid ? S.vid.currentTime : -1, still: S.still.dataset.n }; }")
    check("f. the sun stands at now (10:42): the day film is wound there, or the 11 o'clock still shows", abs(r["sun"] - 642) < 8 and (abs(r["t"] - 86.5 / 30) < 0.05 or r["still"] == "11"), r)
    check("f. the next free block names the time and the most pressing task that fits", "Old invoice" in p.inner_text("#wcSlot") and "10:45 AM" in p.inner_text("#wcSlot"), p.inner_text("#wcSlot"))
    check("f. all that wrote nothing", f.data() == {"t": TASKS, "s": STATE})
    p.click("#wcSlot .dw-go")
    p.wait_for_timeout(250)
    d = f.data()
    check("f. Book it: that task gets the block, no other field of any row changes", f.task("t5")["block"] == {"day": DAY, "start": "10:45", "end": "11:15"} and not [x for x in lost(TASKS, d["t"]) if x != "t5.block"]
          and not lost(STATE["events"], d["s"]["events"]), [f.task("t5"), lost(TASKS, d["t"])])
    q = p.evaluate("() => { const r = document.getElementById('dwDrag').getBoundingClientRect(); return [r.left, r.top + r.height * .6, r.width]; }")
    x = lambda m: p.evaluate("async (a) => { const D = await (" + st + ")(); return D.edge(a[0], a[1], 500)[0]; }", [m, q[2]]) + q[0]  # noqa: E731
    f.stroke((x(700), q[1]), (x(1155), q[1] + 6))
    check("f. drag to 7:15 PM and let go: that hour is open to plan, still nothing written", "7:00" in p.inner_text("#wcSlot") and p.is_visible("#dwNew") and f.data()["t"] == d["t"], p.inner_text("#wcSlot"))
    p.fill("#dwNew", "Edit the reel !2")
    p.keyboard.press("Enter")
    p.wait_for_timeout(250)
    t = f.data()["t"][-1]
    check("f. typed there: a task on this day at 7 PM, an hour long, the old rows as they were", (t["text"], t["due"], t["time"], t["est"], t["prio"]) == ("Edit the reel", DAY, "19:00", 60, 2) and not lost(d["t"], f.data()["t"]), t)
    f.stroke((x(700), q[1]), (x(750), q[1]))
    check("f. let go on a taken hour: it says what is there and opens it", "Lunch" in p.inner_text("#wcSlot") and p.is_visible("#wcSlot >> text=Open"))
    n = f.data()
    f.stroke((x(700), q[1]), (x(200), q[1]))
    check("f. let go on a time that has passed: nothing opens, nothing is written", not p.query_selector("#dwNew") and f.data() == n)
    f.stroke((x(1000), q[1]), (x(1000), q[1] - 160))
    check("f. a stroke up over the horizon scrolls the page and picks nothing", p.evaluate("scrollY") > 60 and not p.query_selector("#dwNew") and f.data() == n, p.evaluate("scrollY"))
    p.evaluate("() => { scrollTo(0, 0); document.getElementById('dwDrag').focus(); }")
    for _ in range(3):
        p.keyboard.press("ArrowRight")
    check("f. the arrow keys walk the hours and say them", "PM" in (p.get_attribute("#dwDrag", "aria-valuetext") or "") or "AM" in (p.get_attribute("#dwDrag", "aria-valuetext") or ""), p.get_attribute("#dwDrag", "aria-valuetext"))
    p.keyboard.press("Escape")
    k = 0
    while f.can_undo() and k < 9:
        f.undo()
        k += 1
    d = f.data()
    check("f. Undo takes both changes back: the first save is there again", k == 2 and not lost(TASKS, d["t"]) and len(d["t"]) == len(TASKS) and not lost(STATE["events"], d["s"]["events"]), k)
    check("f. 0 console errors, taps >= 44 px, no sideways scroll", not f.errs and not AK.taps(p) and AK.no_sideways(p), [f.errs[:3], AK.taps(p)[:4]])
    f.ctx.close()
    f = Phone(br, origin, SAVE, theme="light", at="2026-12-24T22:30:00-05:00")
    p = f.p
    txt = p.inner_text("#wcSlot")
    p.click("#wcSlot .dw-go")
    p.wait_for_timeout(250)
    t5 = f.task("t5")
    check("f. late at night it offers tomorrow, and the task goes there whole (due and block)", "tomorrow" in txt and t5["block"]["day"] == t5["due"] == "2026-12-25" and not f.errs, [txt, t5])
    f.ctx.close()


def empty_day(br, origin):
    """nothing planned: one line instead of blank hours, and the free block offers a real thing (the agency bot's drafts to approve), never an invented one,
    never cold calls (12-26: he does not dial strangers) and nothing at all while a last day to trade is still open"""
    f = Phone(br, origin, {})
    p = f.p
    p.wait_for_timeout(800)
    check("f. an empty day is one line, no ribbon; the ribbon opens on a tap", "Free until 10 PM" in p.inner_text("#wcSched") and not p.query_selector(".wc-rb"), p.inner_text("#wcSched"))
    Q = p.evaluate("async () => { try { return (await (await fetch('agency_bot.json')).json()).queue.map((x) => [x.channel, x.stage]); } catch (e) { return []; } }")
    drafts = sum(x[1] == "drafted" for x in Q)
    want = f"Do: Approve {drafts} agency drafts, 30 min" if drafts >= 3 else "What goes there"
    txt = p.inner_text("#wcSlot")
    check("f. a Thursday 10:42 with nothing of his own to do: the agency drafts that really wait for his yes, else what goes there; no cold calls", want in txt and "Call " not in txt, [drafts, txt])
    if drafts >= 3:
        p.click("#wcSlot .dw-go")
        p.wait_for_timeout(250)
        check("f. after a change there is one Undo, in the message; the round one comes when it is gone", p.is_visible("#toast button") and not p.is_visible("#wcUndo") and f.can_undo())
        check("f. what he just booked is not suggested as his focus or in the top 3", "agency drafts" not in p.inner_text("#wcTop3") and "Pick your one thing for today" in p.inner_text("#wcFocus"), p.inner_text("#wcTop3"))
        T = f.data()["t"]
        check("f. Book it: one task, today at 10:45, half an hour; not offered twice; Undo takes it back", len(T) == 1 and (T[0]["due"], T[0]["est"], T[0]["block"]) == (DAY, 30, {"day": DAY, "start": "10:45", "end": "11:15"}) and "agency drafts" not in p.inner_text("#wcSlot"), T)
        f.undo()
        check("f. after Undo nothing is saved", f.data()["t"] == [], f.data()["t"])
    r = p.evaluate("async () => { const D = await import(new URL((await (await fetch('wcday.js')).text()).match(/wcdawn\\.js\\?v=\\d+/)[0], location.href).href), o = (d, h, l = 60) => D.shopsOpen(d, h * 60, l); return ["
                   "[o('2026-12-29', 10), o('2026-12-24', 9), o('2026-12-28', 16), o('2026-07-06', 10), o('2026-11-19', 10), o('2027-01-04', 10)], "
                   "[o('2026-12-25', 10), o('2026-12-26', 10), o('2026-12-27', 10), o('2026-12-29', 8.5), o('2026-12-29', 16.5), o('2026-07-03', 10), o('2027-07-05', 10), o('2027-12-31', 10), o('2027-01-01', 10), o('2027-01-18', 10), o('2027-02-15', 10), o('2027-05-31', 10), o('2026-09-07', 10), o('2026-10-12', 10), o('2026-11-26', 10), o('2026-11-27', 10)]]; }")
    check("f. calls only while shops are open: working days 9 AM - 5 PM New York, never a weekend, a US holiday or the day it is kept on", all(r[0]) and not any(r[1]), r)
    p.click("#wcSched .dw-open")
    p.wait_for_timeout(250)
    check("f. a tap shows the hours, free time to tap", p.query_selector(".wc-rb .rb-free button") is not None and not f.errs and not AK.taps(p), [f.errs[:3], AK.taps(p)[:4]])
    f.ctx.close()
    for name, at, due in (("Christmas Day", "2026-12-25T10:00:00-05:00", False), ("a Saturday", "2026-12-26T10:00:00-05:00", False), ("Tue Dec 29, 10 AM", "2026-12-29T10:00:00-05:00", True)):
        f = Phone(br, origin, {}, at=at)
        f.p.wait_for_timeout(600)
        txt = f.p.inner_text("#wcSlot")
        check(f"f. {name}: " + ("a last day to trade is open, so nothing else is pushed at him" if due else "the desk work, no calls"), ("What goes there" if due else want) in txt and "Call " not in txt and not f.errs, [txt, f.errs[:2]])
        f.ctx.close()


def sky(br, origin):
    """the words over the picture, against the real pixels behind them (the brightest 5 % of each box), at five times of the day"""
    import io
    from PIL import Image
    lin = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4  # noqa: E731
    lum = lambda c: sum(k * lin(v / 255) for k, v in zip((.2126, .7152, .0722), c[:3]))  # noqa: E731
    bad, n = [], 0
    for hm in ("00:30", "06:50", "11:59", "17:30", "19:10"):
        f = Phone(br, origin, SAVE, at=f"2026-12-24T{hm}:00-05:00")
        f.p.wait_for_timeout(1500)
        R = f.p.evaluate("""() => { const out = []; for (const e of document.querySelectorAll('.wc-head h1, .wc-sub, .wc-dnav a span, #dwSay .hs-k, #dwSay .hs-line, #dwSay .hs-sub, #dwDays button')) {
          const r = document.createRange(); r.selectNodeContents(e); const q = r.getBoundingClientRect(); if (q.width > 1) out.push([e.textContent.trim().slice(0, 20), q.x, q.y, q.width, q.height, getComputedStyle(e).color.match(/[\\d.]+/g).map(Number)]); }
          const w = innerWidth, y = document.getElementById('wcDawn').getBoundingClientRect().bottom - 112 * w / 402; out.push(['the hours', 20, y + 24, w - 40, 14, [195, 206, 226]]);
          document.querySelectorAll('.wc-head, .wc-dnav, #dwSay, #dwDays, #dwView canvas').forEach((e) => { e.style.visibility = 'hidden'; e.querySelectorAll('*').forEach((k) => { k.style.visibility = 'hidden'; }); }); return out; }""")
        im = Image.open(io.BytesIO(f.p.screenshot())).convert("RGB")
        for name, x, y, w, hh, col in R:
            px = sorted(lum(c) for c in im.crop((int(x), int(y), int(x + w), int(y + hh))).get_flattened_data())
            c = (lum(col) + .05) / (px[int(len(px) * .95)] + .05)
            n += 1
            if c < 4.5:
                bad.append((hm, name, round(c, 2)))
        f.ctx.close()
    check(f"f. every word over the picture >= 4.5:1 against the pixels really behind it, at 5 times of the day ({n} measured)", n > 50 and not bad, bad[:8])


def browser():
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            horizon(br, origin)
            empty_day(br, origin)
            sky(br, origin)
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
            f.quiet()
            u = p.evaluate("() => { const r = document.getElementById('wcUndo').getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { ok: !!(e && e.closest('#wcUndo')), away: document.getElementById('wcAdd').classList.contains('away') }; }")
            check("d. scrolled down Add tucks away and Undo stays, tappable", u["ok"] and u["away"], u)
            f.open()
            n = 0
            while f.can_undo() and n < 30:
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
