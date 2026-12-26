"""PLAN MY DAY / PLAN MY WEEK (plx/auto-core.js + plx/auto.js, wave 12-26 lane p-auto).

    python -X utf8 -m tests.test_w26_p_auto        (under a minute; no network)

a. THE ENGINE in node, on New York and Los Angeles time: 300 made-up days and 40 weeks where no block may ever sit on an event, a set time, another
   block, the time to get to a place, or outside his day; the same entries give the same plan; planning never changes his lists; the market
   holidays; slipped work, clashes, what-ifs, waiting tasks, lengths, his real pace, the last minute of the day.
b. THE PAGE in the workshop (plx/dev.html): nothing changes before the button; one press writes exactly the shown plan and no event; Undo brings
   back exactly the first save; a what-if writes nothing; a task sent to another day; no console error, no fault from the workshop's own check.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
DAY = "2026-12-28"
TASKS = [
    {"id": "t1", "text": "Send the proposal", "due": DAY, "prio": 1, "est": 45, "created": 1},
    {"id": "t2", "text": "Call the office", "due": DAY, "est": 20, "created": 2},
    {"id": "t3", "text": "Groceries", "status": "today", "created": 3},
    {"id": "t4", "text": "Renew insurance", "due": "2026-12-26", "prio": 2, "est": 30, "created": 4},
    {"id": "t5", "text": "Year review", "due": "2026-12-31", "est": 60, "prio": 2, "created": 5, "block": {"day": "2026-12-30", "start": "09:00", "end": "10:00"}},
    {"id": "t6", "text": "Old idea", "status": "someday", "created": 6},
]
STATE = {"events": [{"id": "e1", "title": "Work shift", "cal": "work", "day": DAY, "start": "09:00", "end": "13:00", "repeat": "none"},
                    {"id": "e2", "title": "Lunch with Sam", "cal": "personal", "day": DAY, "start": "14:00", "end": "15:00", "loc": "Main Street"}],
         "prefs": {"wake": "07:00", "sleep": "22:30", "daySet": True, "peak": "morning"}}


def engine():
    for tz in ("America/New_York", "America/Los_Angeles"):
        r = subprocess.run(["node", os.path.join(ROOT, "tests", "w26_p_auto_core.mjs")], capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": tz})
        if r.returncode:
            print((r.stdout + r.stderr)[-2500:])
        check(f"the engine, {tz}: {(r.stdout.strip().splitlines() or ['no output'])[-1]}", r.returncode == 0)


def page():
    srv, o = AK.serve()
    try:
        with AK.browser() as br:
            ctx = br.new_context(viewport=dict(width=402, height=874), is_mobile=True, has_touch=True, timezone_id="America/New_York")
            ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(o) else r.abort())
            p, errs = ctx.new_page(), []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.on("console", lambda m: errs.append(m.text) if m.type == "error" and "Failed to load" not in m.text and "net::ERR" not in m.text else None)
            p.goto(o + "/renaissance/base.css")
            p.evaluate("""([t, s, d]) => { const L = localStorage; L['plxdev.ren.planner.tasks'] = t; L['plxdev.ren.planner.v2'] = s; L['plxdev.plx.dev.kind'] = 'normal|' + d; L['plxdev.olympus.plx.habits'] = JSON.stringify({ checks: { [d]: { energy: 2 } } }) }""", [json.dumps(TASKS), json.dumps(STATE), DAY])
            url = o + f"/renaissance/plx/dev.html?m=auto&panel=0&now={DAY}T08:10"
            p.goto(url + "#weekly")
            line = p.locator('[data-mod="auto"] .au-line')
            line.wait_for(timeout=8000)
            check("Week shows one line, 72 px or less, one button", line.count() == 1 and line.bounding_box()["height"] <= 72 and line.locator("button").count() == 1)
            get = "() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks')), s: JSON.parse(localStorage.getItem('ren.planner.v2')) })"
            strip = "async (x) => { const C = (window.PLXC = window.PLXC || await import(new URL('../plancore.js', location.href).href)), s = C.normState(x.s); delete s.updated; delete s.migrated; return JSON.stringify([C.normTasks(x.t), s]) }"
            p.evaluate("() => window.OlyPlx && 1")
            first = p.evaluate(strip, p.evaluate(get))
            line.locator("button").tap()
            p.locator(".au-hero h2").wait_for()
            check("its button opens the seven days", p.locator(".au-day").count() == 7)
            p.evaluate("location.hash = '#x/auto/2027-02-10'")
            p.wait_for_timeout(300)
            check("a link opens any later day", "Wednesday 10" in p.locator("#plxPage, #view").first.inner_text())
            p.evaluate(f"location.hash = '#x/auto/{DAY}'")
            p.locator(".au-row.p").first.wait_for()
            shown = p.eval_on_selector_all(".au-row.p", "e => e.map(x => [x.dataset.id, x.querySelector('.tm').textContent])")
            check(f"the page shows a plan for the four open tasks ({len(shown)})", {x[0] for x in shown} == {"t1", "t2", "t3", "t4"})
            check("a low day written in Habits is asked about first, not switched on", p.locator(".au-chips button").first.inner_text() == "I am tired" and p.locator('.au-chips [aria-pressed="true"]').count() == 0)
            p.locator(".au-chips button").first.tap()
            p.wait_for_timeout(350)
            check("a what-if says what changes", len(p.locator(".au-then").inner_text()) > 8)
            p.locator(".au-chips button").first.tap()
            p.locator('.au-row.p[data-id="t3"]').tap()
            p.locator("#sheet .wc-tabs button", has_text="Wed 30").tap()
            p.wait_for_timeout(300)
            check("a task sent to another day leaves the list and is named", p.locator('.au-row.p[data-id="t3"]').count() == 0 and "Groceries" in p.locator("#plxPage, #view").first.inner_text())
            check("nothing is saved before the button", p.evaluate(strip, p.evaluate(get)) == first)
            faults = p.evaluate("() => PLX_CHECK().map((x) => x.k + ': ' + x.t)")
            check(f"no fault on the page {faults[:3]}", not faults)
            want = dict(p.eval_on_selector_all(".au-row.p", "e => e.map(x => [x.dataset.id, x.querySelector('.tm').textContent])"))
            p.locator(".au-acts button").first.tap()
            p.wait_for_timeout(400)
            s = p.evaluate(get)
            t = {x["id"]: x for x in s["t"]}

            def word(hm):
                h, m = int(hm[:2]), hm[3:]
                return f"{h % 12 or 12}:{m} {'AM' if h < 12 else 'PM'}"
            check("one press writes exactly the plan on the screen", all(t[i]["block"] and word(t[i]["block"]["start"]) == w for i, w in want.items()))
            check("the task sent away is on that day, block and date", t["t3"]["due"] == "2026-12-30" and t["t3"]["block"]["day"] == "2026-12-30")
            check("what already had its time and what sleeps in Someday is as it was", t["t5"]["block"] == TASKS[4]["block"] and t["t6"]["block"] is None)
            check("no event moved", [(e["start"], e["end"]) for e in s["s"]["events"]] == [("09:00", "13:00"), ("14:00", "15:00")])
            p.locator("#toast button").first.tap()
            p.wait_for_timeout(400)
            back = p.evaluate(strip, p.evaluate(get))
            at = next((i for i, (a, b) in enumerate(zip(first, back)) if a != b), -1)
            check("one Undo brings back exactly the first save", back == first, [first[max(0, at - 60):at + 60], back[max(0, at - 60):at + 60]])
            check(f"no console error {errs[:2]}", not errs)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    engine()
    page()
    AK.finish()
