"""THE PLANNER, all of the 12-26 parts together (captain's test): a made-up busy week, every part on.

    python -X utf8 -m tests.test_w26_p_cap        (no network: every request off the local port is aborted)

a. THE CONTRACT: every part in plx/manifest.json is a real file with id, title, line, known slots and mount(); ids are unique.
b. SIMPLER, NOT FULLER: with every part at its default, no planner tab is taller than it was before the wave (+ a small allowance).
c. every tab and every part's own page (#x/<id>): 0 console errors, no sideways scroll, taps >= 44 px, in both themes, phone and desktop.
d. OPENING WRITES NOTHING to his plan: tasks, events, goals and habits are the same after a walk through every page.
e. ONE BROKEN PART never breaks the page: the rest of Today still draws.
f. an empty phone draws every tab.
g. AN OLD PHONE: a save the way older planners wrote it (bare rows, no new fields, a running habit log, his own decision list) opens in every
   tab and every part's page, then one task is ticked: nothing he saved is gone or changed. The Settings export holds the parts' entries too.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests.w26_week import SAVE  # noqa: E402

check = AK.check
PLX = os.path.join(AK.WEB, "renaissance", "plx")
SLOTS = {"today-top", "today-mid", "today-end", "week-top", "week-end", "goals-top", "goals-end", "later-top", "more-top"}
NOW = "2026-12-28T08:10:00-05:00"
# page height at 402 x 874 with this same week on the planner of 12-26 17:00, before the wave (pixels)
BEFORE = {"daily": 3130, "weekly": 2342, "goals": 1470, "tasks": 1309, "more": 1837}
OLD = {
    "ren.planner.tasks": json.dumps([{"text": "From the very first planner", "done": False}, {"id": "o2", "text": "Old task with an id", "done": False, "due": "2026-12-28", "note": "keep me", "tags": ["old"], "prio": 2},
                                     {"id": "o3", "text": "Done long ago", "done": True, "doneAt": 1780000000000}, {"id": "o4", "text": "Every month", "done": False, "due": "2027-01-31", "recur": {"f": "month", "n": 1}, "created": 1780000000000}]),
    "ren.planner.v2": json.dumps({"events": [{"id": "oe", "title": "Rent", "cal": "personal", "day": "2026-12-01", "start": "09:00", "end": "09:30", "repeat": "monthly", "note": "n"}], "goals": [{"id": "og", "title": "Old goal", "level": "year", "why": "because"}],
                                  "projects": [{"id": "op", "name": "Old project", "status": "active", "notes": "pn"}], "habits": [{"id": "oh", "name": "Stretch"}], "habitLog": {"2026-12-20": {"oh": 1}, "2026-12-21": {"oh": 1}},
                                  "notes": [{"id": "on", "title": "T", "text": "Two\nlines"}], "reviews": [{"id": "or", "kind": "evening", "day": "2026-12-20", "a": {"wins": "w"}}],
                                  "focus": [{"id": "of", "task": "o3", "title": "Done long ago", "start": 1780000000000, "mins": 25}], "prefs": {"wake": "07:00", "sleep": "22:00", "daySet": True}}),
    "ren.planner.exec": json.dumps({"decisions": [{"id": "od", "title": "Chose A"}]}),
}
READ = "() => ({ t: localStorage['ren.planner.tasks'], s: localStorage['ren.planner.v2'] })"


def manifest():
    with open(os.path.join(PLX, "manifest.json"), encoding="utf-8") as f:
        m = json.load(f)
    return m if isinstance(m, list) else m.get("modules") or m.get("mods") or []


def contract():
    ms = manifest()
    ids = [m["id"] for m in ms]
    check("a. the list of parts has no double id", len(ids) == len(set(ids)) and len(ids) >= 1, ids)
    bad = []
    for m in ms:
        f = str(m.get("file") or m.get("src") or m.get("url") or m["id"] + ".js").split("?")[0]
        f = os.path.join(PLX, os.path.basename(f))
        if not os.path.exists(f):
            bad.append(m["id"] + ": no file " + os.path.basename(f))
            continue
        src = open(f, encoding="utf-8").read()
        if not re.search(r"export\s+(default|\{[^}]*as default)", src) or "mount" not in src:
            bad.append(m["id"] + ": no default export with mount()")
        for s in m.get("slots") or []:
            if s not in SLOTS:
                bad.append(f"{m['id']}: unknown slot {s}")
        r = subprocess.run(["node", "--input-type=module", "--check"], input=src, capture_output=True, text=True)
        if r.returncode:
            bad.append(m["id"] + ": " + r.stderr[:160])
    check(f"a. all {len(ms)} parts keep the contract", not bad, bad)
    return ids


class Phone:
    def __init__(self, br, origin, save, theme="dark", w=402, h=874, block=None):
        ph = w < 700
        self.ctx = br.new_context(viewport={"width": w, "height": h}, is_mobile=ph, has_touch=ph, timezone_id="America/New_York")
        self.ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
        if block:
            self.ctx.route(block[0], lambda r: r.fulfill(status=200, content_type="text/javascript", body=block[1]))
        self.origin, self.errs = origin, []
        p = self.p = self.ctx.new_page()
        p.on("pageerror", lambda e: self.errs.append(str(e)))
        p.on("console", lambda m: self.errs.append(m.text) if m.type == "error" and "Failed to load" not in m.text and "net::ERR" not in m.text else None)
        p.goto(origin + "/renaissance/base.css")
        p.evaluate("([s, th]) => { for (const k in s) localStorage[k] = s[k]; localStorage['ren.theme'] = th; }", [save, theme])
        p.clock.install(time=NOW)

    def open(self, route):
        self.p.goto(self.origin + "/renaissance/planner.html?nointro=1&r=" + route.replace("/", "-") + "#" + route)
        self.p.wait_for_function("() => document.getElementById('view') && document.getElementById('view').innerText.trim().length > 20", timeout=15000)
        self.p.wait_for_timeout(1400)


def walk(theme, w, h, ids):
    """one browser of its own (runs beside the others): every tab, every part's page"""
    out = []
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            f = Phone(br, origin, SAVE, theme, w, h)
            f.open("daily")
            first = f.p.evaluate(READ)
            bad = {}
            tall = {}
            for r in list(BEFORE) + ["more/settings"] + ["x/" + i for i in ids]:
                f.errs.clear()
                f.open(r)
                why = [e[:160] for e in f.errs]
                if not AK.no_sideways(f.p):
                    why.append("sideways scroll")
                why += AK.taps(f.p)[:5] if w < 700 else []
                if any(s in f.p.inner_text("#view") for s in ("could not be drawn", "not on this phone yet", "This part stopped")):
                    why.append("not drawn: " + f.p.inner_text("#view")[:80])
                if why:
                    bad[r] = why
                tall[r] = f.p.evaluate("document.documentElement.scrollHeight")
            name = f"{theme} {w}"
            out.append((f"c. {name}: every tab and every part's page is clean", not bad, bad))
            last = f.p.evaluate(READ)
            same = [k for k in ("tasks", "events", "goals", "habits", "notes", "projects") if (json.loads(first["t"]) if k == "tasks" else json.loads(first["s"]).get(k)) != (json.loads(last["t"]) if k == "tasks" else json.loads(last["s"]).get(k))]
            out.append((f"d. {name}: looking around changed nothing in his plan", not same, same))
            if w < 700:
                over = {r: [tall[r], b] for r, b in BEFORE.items() if tall[r] > b * 1.05}
                out.append((f"b. {name}: no tab is longer than before the wave", not over, over))
    finally:
        srv.shutdown()
    return out


def broken(ids):
    out = []
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            f = Phone(br, origin, SAVE, block=(f"**/plx/{ids[0]}.js*", "export default { id: '%s', title: 'x', line: 'x', slots: ['today-top','today-mid','today-end','week-top','goals-top','more-top'], mount() { throw new Error('broken on purpose'); } }" % ids[0]))
            f.open("daily")
            t = f.p.inner_text("#view")
            out.append((f"e. a broken part ({ids[0]}) leaves Today standing", "Work shift" in t and "Your day" in t, t[:300]))
            f = Phone(br, origin, {})
            bad = {}
            for r in BEFORE:
                f.open(r)
                if f.errs:
                    bad[r] = list(f.errs)
                    f.errs.clear()
            out.append(("f. an empty phone: every tab draws, 0 errors", not bad, bad))
            f = Phone(br, origin, OLD)
            for r in list(BEFORE) + ["more/settings"] + ["x/" + i for i in ids]:
                f.open(r)
            f.open("daily")
            f.p.locator('#view [data-id="o2"] .wc-check').first.evaluate("(e) => e.click()")
            f.p.wait_for_timeout(400)
            now = f.p.evaluate("() => Object.fromEntries(Object.keys(localStorage).map((k) => [k, localStorage[k]]))")
            lost = [k for k in OLD if k not in now]
            a, b = json.loads(OLD["ren.planner.tasks"]), {t["text"]: t for t in json.loads(now["ren.planner.tasks"])}
            lost += [f"{t['text']}.{k}" for t in a for k, v in t.items() if b.get(t["text"], {}).get(k) != v and not (t.get("id") == "o2" and k in ("done", "status"))]
            sa, sb = json.loads(OLD["ren.planner.v2"]), json.loads(now["ren.planner.v2"])
            for k in ("events", "goals", "projects", "habits", "notes", "reviews", "focus"):
                rows = {x["id"]: x for x in sb.get(k) or []}
                lost += [f"{k}.{x['id']}.{q}" for x in sa.get(k) or [] for q, v in x.items() if rows.get(x["id"], {}).get(q) != v]
            lost += [f"habitLog.{d}" for d, v in sa["habitLog"].items() if sb["habitLog"].get(d) != v]
            if json.loads(now["ren.planner.exec"]) != json.loads(OLD["ren.planner.exec"]):
                lost.append("ren.planner.exec")
            out.append(("g. an old phone's save: after every tab, every part and one tick, nothing he saved is gone or changed", not lost and b["Old task with an id"]["done"] and not f.errs, [lost, f.errs[:3]]))
            f.p.evaluate("() => window.OlyPlx.store('habits').set({ checks: { '2026-12-28': { sleep: 7 } } })")
            f.open("more/settings")
            t = f.p.evaluate("() => document.getElementById('view').textContent")
            out.append(("g. the Settings export names the parts' entries", "olympus.plx.habits" in t, t[-300:]))
    finally:
        srv.shutdown()
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["part"]:
        a = json.loads(sys.argv[2])
        print("\n@@" + json.dumps(broken(a["ids"]) if a["do"] == "broken" else walk(*a["do"], a["ids"])))
        sys.exit(0)
    ids = contract()
    jobs = [["dark", 402, 874], ["light", 402, 874], ["dark", 1440, 900], "broken"]

    def run(j):
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "tests.test_w26_p_cap", "part", json.dumps({"do": j, "ids": ids})], capture_output=True, text=True, cwd=AK.ROOT)
        if "\n@@" not in r.stdout:
            return [(f"the walk {j} finished", False, r.stderr[-600:])]
        return json.loads(r.stdout.split("\n@@")[1])
    with cf.ThreadPoolExecutor(4) as ex:
        for rows in ex.map(run, jobs):
            for n, ok, info in rows:
                check(n, ok, info)
    AK.finish()
