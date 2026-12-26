"""THE PLANNER'S PLACES AND ITS LENGTH (wave 12-26, p-look).    python -X utf8 -m tests.test_w26_p_look    (no network)

a. the nine slots stand on their pages, an empty one takes 0 px, a missing plx/host.js breaks nothing
b. a part mounts once: a redraw keeps its node, the half-typed line in it and the keyboard focus
c. a part's own page (#x/<id>): its title, a back link to where he came from, one page() per visit, leave() after
d. each thing once: Today's timed tasks stand on the day and fold in Tasks; Week's deadlines name no task again; nothing is lost
e. looking around writes nothing to his plan
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests.w26_week import SAVE  # noqa: E402

check = AK.check
SLOTS = ["today-top", "today-mid", "today-end", "week-top", "week-end", "goals-top", "goals-end", "later-top", "more-top"]
HOST = """let n = 0, pages = 0;
export function scan(root) { for (const s of root.querySelectorAll('[data-plx]')) if (!s.firstChild) { n++; const i = document.createElement('input'); i.id = 'i-' + s.dataset.plx; i.setAttribute('aria-label', 'x'); i.style.height = '44px'; s.appendChild(i); } window.N = n; }
export function page(id, el) { if (id !== 'foo') return false; pages++; window.PAGES = pages; el.textContent = 'foo page'; return { title: 'Foo', line: 'the line' }; }
export function leave(id) { window.LEFT = id; }"""


def phone(br, o, body):
    ctx = br.new_context(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True, timezone_id="America/New_York")
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(o) else r.abort())
    ctx.route("**/plx/host.js*", lambda r: r.fulfill(status=200, content_type="text/javascript", body=body) if body else r.fulfill(status=404, body=""))
    p, errs = ctx.new_page(), []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.on("console", lambda m: errs.append(m.text) if m.type == "error" and "Failed to load" not in m.text and "net::ERR" not in m.text else None)
    p.goto(o + "/renaissance/base.css")
    p.evaluate("(s) => { for (const k in s) localStorage[k] = s[k]; }", SAVE)
    p.clock.install(time="2026-12-28T08:10:00-05:00")
    p.goto(o + "/renaissance/planner.html?nointro=1#daily")
    p.wait_for_function("() => window.PLANNER && document.getElementById('wcChecklist')", timeout=20000)
    p.wait_for_timeout(1800)
    return p, errs


def slots(p):
    out = {}
    for r in ("daily", "weekly", "goals", "tasks", "more"):
        p.evaluate("(r) => PLANNER.go(r)", r)
        p.wait_for_timeout(250)
        out.update(p.evaluate("() => Object.fromEntries([...document.querySelectorAll('#view [data-plx]')].map((s) => [s.dataset.plx, s.offsetHeight]))"))
    return out


def main():
    srv, o = AK.serve()
    try:
        with AK.browser() as br:
            p, errs = phone(br, o, None)
            first = p.evaluate("() => [localStorage['ren.planner.tasks'], localStorage['ren.planner.v2']]")
            s = slots(p)
            check("a. no host: the nine places stand, each 0 px, no page error", sorted(s) == sorted(SLOTS) and not any(s.values()) and not errs, (s, errs))
            p.evaluate("location.hash = '#x/foo'")
            p.wait_for_timeout(400)
            check("a. no host: a part's page says calmly that it is not here", "not on this phone yet" in p.inner_text("#view") and not errs, p.inner_text("#view"))
            p.evaluate("PLANNER.go('daily')")
            d = p.evaluate("""() => { const c = document.getElementById('wcChecklist'), f = [...c.querySelectorAll('details')].find((x) => /on your day above/.test(x.textContent));
              return { loose: [...c.querySelectorAll(':scope > .wc-list [data-id]')].map((e) => e.dataset.id), fold: f ? [...f.querySelectorAll('[data-id]')].map((e) => e.dataset.id) : [], card: (document.querySelector('#wcSlot .dw-main span') || {}).textContent || '', names: f ? [...f.querySelectorAll('[data-id] .t')].map((e) => e.textContent) : [], day: [...document.querySelectorAll('.rb-it[data-id]')].map((e) => e.dataset.id) }; }""")
            check("d. Today: a task on the ribbon is not listed again, nor the one the card over the page offers: they wait in the fold; the loose ones are listed", d["fold"] and all(i in d["day"] or n in d["card"] for i, n in zip(d["fold"], d["names"])) and not set(d["loose"]) & set(d["day"]) and len(d["loose"]) + len(d["fold"]) == 6, d)
            gap = p.evaluate("() => [...document.querySelectorAll('.rb-card .wc-meta')].map((m) => { const a = m.children[0], b = m.children[1]; return b ? b.getBoundingClientRect().left - a.getBoundingClientRect().right : 9; }).concat([...document.querySelectorAll('.rb-card .wd')].map((w) => (w.scrollWidth > w.clientWidth + 1 ? -1 : 9)))")
            check("d. the ribbon: a gap between the time and the word beside it, the word is never cut", min(gap) >= 6, gap)
            p.evaluate("PLANNER.go('weekly')")
            w = p.evaluate("() => ({ t: [...document.querySelectorAll('#wcTasks > .wc-list .t, #wcTasks > details .t')].map((e) => e.textContent), d: [...document.querySelectorAll('#wcDeadlines b')].map((e) => e.textContent), g: [...document.querySelectorAll('#wcGoals .t')].map((e) => e.textContent) })")
            due = [t["text"] for t in json.loads(first[0]) if not t.get("done") and t.get("due") and t["due"] <= "2027-01-03"]
            check("d. Week: every task due this week is there (six, the rest behind one line), and no deadline repeats a task or a weekly goal", set(due) <= set(w["t"]) and not set(w["d"]) & (set(w["t"]) | set(w["g"])), (due, w))
            p.click("#wcDeadlines >> text=All deadlines")
            p.wait_for_timeout(300)
            check("d. all deadlines stay one tap away, with the add button", "Renew car insurance" in p.inner_text("#sheet") and "Add deadline" in p.inner_text("#sheet"), p.inner_text("#sheet")[:300])
            last = p.evaluate("() => [localStorage['ren.planner.tasks'], localStorage['ren.planner.v2']]")
            check("e. looking around left his tasks and his plan as they were", all(json.loads(last[0])[i][k] == v for i, t in enumerate(json.loads(first[0])) for k, v in t.items()) and all(json.loads(last[1]).get(k) == json.loads(first[1]).get(k) for k in ("events", "goals", "habits", "projects", "notes")))
            p.context.close()

            p, errs = phone(br, o, HOST)
            s = slots(p)
            check("a. with a host: every place is filled", len(s) == 9 and all(v >= 44 for v in s.values()) and not errs, (s, errs))
            p.evaluate("PLANNER.go('daily')")
            p.fill("#i-today-mid", "half")
            r = p.evaluate("() => { const a = document.getElementById('i-today-mid'); PLANNER.A.render(); PLANNER.A.render(); const b = document.getElementById('i-today-mid'); return [a === b, b.value, document.activeElement === b, window.N]; }")
            check("b. two redraws: the same node, 'half' still typed, still focused, nothing mounted twice", r == [True, "half", True, 9], r)
            p.evaluate("PLANNER.go('weekly')")
            p.evaluate("location.hash = '#x/foo'")
            p.wait_for_timeout(400)
            p.evaluate("PLANNER.A.render()")
            r = p.evaluate("() => [location.hash, wcTitle.textContent, wcSub.textContent, wcBack.innerText.trim(), wcBack.hidden, view.innerText.trim(), window.PAGES]")
            check("c. #x/foo: the part's title, no second line, a link back to Week, drawn once", r == ["#x/foo", "Foo", "", "Week", False, "foo page", 1], r)
            p.click("#wcBack")
            p.wait_for_timeout(300)
            check("c. back: Week again, the part was told", p.evaluate("() => [location.hash, window.LEFT]") == ["#weekly", "foo"] and not errs, errs)

            # Add and Undo in the header row, and in the bar on top while scrolled: tappable, apart, over no words
            HIT = """() => ['wcAdd', 'wcUndo'].map((i) => { const e = document.getElementById(i), r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
              return { ok: !!(t && t.closest('#' + i)) && r.width >= 44 && r.height >= 44, l: r.left, r: r.right, t: r.top, b: r.bottom }; })"""
            for width in (402, 375):
                p.set_viewport_size({"width": width, "height": 874})
                for r in ("daily", "weekly"):
                    p.evaluate("(r) => { scrollTo(0, 0); PLANNER.go(r); if (document.getElementById('wcUndo').hidden) { PLANNER.A.tasks[0].note = 'x'; PLANNER.A.commit ? PLANNER.A.commit() : 0; } PLANNER.A.onUndo({ label: 'the test' }); }", r)
                    seen = []
                    for y in (0, 600):
                        p.evaluate("(y) => scrollTo(0, y)", y)
                        p.wait_for_timeout(500)
                        p.evaluate("() => { const t = document.getElementById('toast'); if (t) t.remove(); }")
                        a, u = p.evaluate(HIT)
                        seen.append(a["ok"] and u["ok"] and u["r"] <= a["l"] + 1 and a["b"] <= 60 and u["b"] <= 60)
                    p.evaluate("() => scrollTo(0, 0)")
                    p.wait_for_timeout(300)
                    clear = p.evaluate("() => { const u = document.getElementById('wcUndo').getBoundingClientRect(), g = document.createRange(); return ['wcTitle', 'wcSub'].every((i) => { const e = document.getElementById(i); if (!e.offsetWidth || e.offsetWidth < 3) return true; g.selectNodeContents(e); const q = g.getBoundingClientRect(); return q.right <= u.left || q.bottom <= u.bottom - 8 - 30 || q.top >= u.bottom - 8; }); }")
                    check(f"f. {r} at {width}: Add and Undo stand side by side on top, also from the middle of the page, both tappable, clear of the title and the date", all(seen) and clear, (seen, clear))
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
    AK.finish()
