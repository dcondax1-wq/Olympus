"""A WHOLE WEEK LIVED IN THE PLANNER, by touch, with every part on (captain's test, wave 12-26; the week is made up: tests/w26_week.py).

    python -X utf8 -m tests.test_w26_p_week       (about a minute; no network)

Monday morning: one sentence through Add, Plan my week, Undo, plan again. Each day: Today opens clean, a habit is ticked, the planned tasks are
ticked, on Tuesday a focus session runs past a closed page. Each evening: Close the day in three steps. Sunday: the week's review is written
and saved. Then the backup: everything out, an empty phone, everything back. After every day: no task lost, no task doubled, no two of his
planned blocks on top of each other or on a fixed event, 0 console errors.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests.test_w26_p_cap import Phone  # noqa: E402
from tests.w26_week import SAVE, W  # noqa: E402

check = AK.check
SHOTS = os.environ.get("W26_SHOTS")
mins = lambda s: int(s[:2]) * 60 + int(s[3:])  # noqa: E731


def data(f):
    return f.p.evaluate("() => [JSON.parse(localStorage['ren.planner.tasks']), JSON.parse(localStorage['ren.planner.v2'])]")


def at(f, day, hm):
    f.p.clock.set_system_time(f"{day}T{hm}:00-05:00")


def shot(f, n):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        f.p.wait_for_timeout(500)
        f.p.screenshot(path=os.path.join(SHOTS, n + ".png"))


def clash(tasks, events, day):
    """his planned blocks against each other and against fixed events of that day (one-off ones and the weekday gym)"""
    dow = W.index(day)
    fx = [(mins(e["start"]), mins(e["end"]), e["title"]) for e in events if e.get("start") and e.get("end") and (e["day"] == day or (e.get("repeat") == "weekdays" and dow < 5 and e["day"] <= day))]
    bl = [(mins(t["block"]["start"]), mins(t["block"]["end"]), t["text"]) for t in tasks if (t.get("block") or {}).get("day") == day]
    out = []
    for i, a in enumerate(bl):
        for b in bl[i + 1:] + fx:
            if a[0] < b[1] and b[0] < a[1]:
                out.append(f"{a[2]} / {b[2]}")
    return out


def week(br, origin):
    f = Phone(br, origin, SAVE)
    p = f.p
    p.set_default_timeout(8000)
    start = {t["id"] for t in data(f)[0]}
    at(f, W[0], "08:10")
    f.open("daily")
    p.evaluate("() => document.getElementById('wcAdd').click()")
    box = p.locator("#sheet textarea, #sheet input[type=text]").first
    box.fill("Send the invoice to Harbor Dental wednesday 2pm 15 min !1")
    box.press("Enter")
    p.wait_for_timeout(400)
    t = [x for x in data(f)[0] if x["id"] not in start]
    check("Mon: one sentence became one task with its day, time, length and priority", len(t) == 1 and (t[0]["text"], t[0]["due"], t[0]["time"], t[0]["est"], t[0]["prio"]) == ("Send the invoice to Harbor Dental", W[2], "14:00", 15, 1), t)
    ids = {x["id"] for x in data(f)[0]}
    before = data(f)[0]

    f.open("x/auto/week")
    shot(f, "1-plan-week")
    p.get_by_role("button", name="Plan my week").click()
    p.wait_for_timeout(500)
    d = data(f)
    n = len([x for x in d[0] if x.get("block")])
    bad = {day: c for day in W for c in [clash(d[0], d[1]["events"], day)] if c}
    check("Mon: Plan my week gave at least 6 tasks a time, and nothing sits on top of anything", n >= 6 and not bad, [n, bad])
    f.open("daily")
    p.locator("#wcUndo").click()
    p.wait_for_timeout(400)
    check("Mon: one Undo (after a reload) brings back exactly the list from before", data(f)[0] == before)
    f.open("x/auto/week")
    p.get_by_role("button", name="Plan my week").click()
    p.wait_for_timeout(400)

    for i, day in enumerate(W):
        name = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[i]
        why = []
        at(f, day, "08:15")
        f.open("daily")
        shot(f, f"2-{name}-morning")
        dot = p.locator('[data-plx="today-mid"] .plx-habits button')
        if dot.count() > 1:
            dot.nth(1).click()
            p.wait_for_timeout(250)
        else:
            why.append("no habit line")
        if len(data(f)[1]["habitLog"].get(day) or {}) != 1:
            why.append(f"habit tick not saved: {data(f)[1]['habitLog'].get(day)}")
        if name == "Tue":
            task = next((x["id"] for x in data(f)[0] if x["id"] == "t3"), "")
            f.open("x/focus/" + task)
            p.get_by_role("button", name="Start 25 min").first.click()
            p.wait_for_timeout(400)
            shot(f, "3-focus")
            p.goto(origin + "/renaissance/base.css")
            at(f, day, "08:55")
            f.open("daily")
            log = [x for x in data(f)[1]["focus"] if x.get("task") == "t3"]
            if len(log) != 1 or (log[0].get("mins") or log[0].get("actual")) != 25:
                why.append(f"focus: {log}")
        # he does what was planned for the day, except the last one; ticks go through the planner's own tick
        at(f, day, "17:30")
        f.open("daily")
        todo = [x["id"] for x in data(f)[0] if not x["done"] and (x.get("block") or {}).get("day") == day]
        for tid in todo[:-1] if len(todo) > 1 else todo:
            b = p.locator(f'#view [data-id="{tid}"] .wc-check').first
            if b.count():
                b.evaluate("(e) => e.click()")
                p.wait_for_timeout(150)
        # the evening
        at(f, day, "21:10")
        f.open("daily")
        end = p.locator('[data-plx="today-end"]')
        try:
            p.wait_for_function("() => /Close the day/.test((document.querySelector('[data-plx=\"today-end\"]') || {}).innerText || '')", timeout=6000)
        except Exception:
            pass
        if "Close the day" not in end.inner_text():
            why.append("no evening card at 21:10: " + end.inner_text()[:60])
        f.open("x/review/tonight")
        for _ in range(6):
            body = p.locator("#view .rv-night")
            if "Day closed" in body.inner_text():
                break
            if body.get_by_role("button", name="Close the day").count():
                shot(f, f"4-{name}-evening")
                body.get_by_role("button", name="Close the day").last.click()
            elif body.locator(".rv-foot .wc-btn", has_text="tomorrow").count():
                body.locator(".rv-foot .wc-btn", has_text="tomorrow").first.click()
            else:
                body.locator(".rv-foot .wc-btn").first.click()
            p.wait_for_timeout(300)
        if "Day closed" not in p.inner_text("#view"):
            why.append("the evening did not close: " + p.inner_text("#view")[:120])
        d = data(f)
        now = [x["id"] for x in d[0]]
        if not ids <= set(now) or len(now) != len(set(now)):
            why.append(f"tasks lost {ids - set(now)} or doubled")
        ids |= set(now)
        for q in W[i:]:
            c = clash([x for x in d[0] if not x["done"]], d[1]["events"], q)
            if c:
                why.append(f"{q}: {c}")
        if f.errs:
            why.append(f.errs[:3])
            f.errs.clear()
        check(f"{name}: the day from morning to closed ({len([x for x in d[0] if x['done']])} done so far)", not why, why)

    at(f, W[6], "21:40")
    f.open("x/review/week")
    shot(f, "5-week-review")
    txt = p.inner_text("#view")
    done = [x["text"] for x in data(f)[0] if x["done"]]
    p.get_by_role("button", name="Save this review").click()
    p.wait_for_timeout(400)
    rv = [r for r in data(f)[1]["reviews"] if r["kind"] == "weekly" and r["day"] == W[0]]
    check("Sun: the week's review is written from his own entries and saved once", len(rv) == 1 and any(x in txt for x in done), [rv[:1], txt[:200]])
    f.open("x/review/year")
    shot(f, "6-year")
    f.open("goals")
    shot(f, "7-goals")
    f.open("weekly")
    shot(f, "8-week")

    old = f.p.evaluate("() => Object.fromEntries(Object.entries(localStorage).filter(([k]) => /^(ren\\.planner\\.(tasks|v2)|olympus\\.plx\\.)/.test(k) && !/\\.bad$/.test(k)))")
    bk = f.p.evaluate("() => JSON.stringify(window.OlyPlx.backup())")
    g = Phone(br, origin, {})
    g.p.clock.set_system_time(f"{W[6]}T21:45:00-05:00")
    g.open("daily")
    g.p.evaluate("(b) => window.OlyPlx.restore(b)", bk)
    g.p.wait_for_timeout(600)
    new = data(g)
    parts = g.p.evaluate("() => Object.keys(localStorage).filter((k) => k.startsWith('olympus.plx.')).sort()")
    lost = [k for k in old if k.startswith("olympus.plx.") and k not in parts]
    same = {x["id"]: x["text"] for x in new[0]} == {x["id"]: x["text"] for x in json.loads(old["ren.planner.tasks"])}
    check("the backup brings the whole planner back on an empty phone, every part's entries too", same and not lost and new[1]["habitLog"] == json.loads(old["ren.planner.v2"])["habitLog"], [lost, len(new[0])])
    check("0 console errors at the end", not f.errs and not g.errs, [f.errs[:3], g.errs[:3]])


if __name__ == "__main__":
    srv, o = AK.serve()
    try:
        with AK.browser() as b:
            week(b, o)
    finally:
        srv.shutdown()
    AK.finish()
