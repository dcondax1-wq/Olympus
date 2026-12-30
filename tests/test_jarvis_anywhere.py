"""JARVIS ON EVERY PAGE (owner 2026-12-25): jarvis/anywhere.js + anywhere.css (the button, the sheet) + anywhere-ask.js (what he answers).

    python -X utf8 -m tests.test_jarvis_anywhere            (static + five browser parts side by side, about a minute)
    python -X utf8 -m tests.test_jarvis_anywhere --static   (a second)

static : loaded once, late, by theme.js; the never list; under 12 KB before he taps; every page of rooms.js has its words; the same brain
         address as the JARVIS page; the page-question reader and "what changed" (node).
phone / desk : every page of rooms.js at 402x874 and 1440 wide, light and dark: the button or the never list; it covers no control at five
         scroll places; no page errors, no sideways scroll, no layout shift; only the two small files before a tap.
stage  : the button is still at rest and turns when woken; the glass shows the reply's own numbers; no WebGL and Reduce Motion still work.
sheet  : opens, closes (swipe, outside, Escape), focus, the page's place, the keyboard, films, print, frames, Reduce Motion.
ask    : the three page questions without a key, one history with the JARVIS page, Personal stays on the phone, voice.
The browser is the pre-installed Node Playwright (tests/jarvis_anywhere.cjs); no Python Playwright needed.
"""
import gzip
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import browser_lock  # noqa: E402
WEB = os.path.join(ROOT, "tools", "web_public")
BAD = []


def check(name, ok, got=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"   got: {str(got)[:900]}"), flush=True)
    if not ok:
        BAD.append(name)


def read(p):
    with open(os.path.join(WEB, p), encoding="utf-8") as f:
        return f.read()


NODE = r"""
import fs from 'fs'; import vm from 'vm';
const web = process.argv[1], M = await import('file://' + web + '/jarvis/anywhere-ask.js');
const rooms = JSON.parse(/\/\*ROOMS\*\/([\s\S]*?)\/\*END ROOMS\*\//.exec(fs.readFileSync(web + '/renaissance/rooms.js', 'utf8'))[1]);
const ids = [...new Set(rooms.flatMap((r) => r.items.map((i) => new URL(i.href, 'http://x/renaissance/').pathname.slice(1).replace(/index\.html$/, ''))))];
const w = { location: { href: 'http://x/renaissance/more.html' }, URL }; w.window = w; w.top = w; w.document = { currentScript: { src: 'http://x/jarvis/anywhere.js?v=1' }, documentElement: {} };
vm.runInNewContext(fs.readFileSync(web + '/jarvis/anywhere.js', 'utf8'), w); const never = w.JARVIS_ANY.never;
const ask = ['Explain this page', "What's this?", 'what am I looking at', 'What changed here?', 'is this good or bad', 'Is this page ok?', 'How are my accounts?', 'explain the consistency rule', 'What is this week looking like?', "what's new", 'is ATLAS good or bad for funded accounts in 2026?'];
const f = (p, h) => { const x = M.find(p, h, rooms); return [x.name, x.p || 0]; };
console.log(JSON.stringify({ missing: ids.filter((p) => !never(p) && !(M.PAGES[p] && M.PAGES[p].w && M.PAGES[p].q) && !(M.find(p, '', rooms).d || '').trim()), dead: Object.keys(M.PAGES).filter((p) => !fs.existsSync(web + '/' + p + (p.endsWith('/') ? 'index.html' : ''))), never: ids.filter(never),
  also: ['', 'index.html', 'jarvis/index.html', 'gate/index.html', 'renaissance/', 'renaissance/intros/film.html', 'renaissance/dataroom/reel.html', 'agency/demos/roofer/', 'agency/showcase/x/', 'agency/portal/index.html?x=1'].filter((p) => !never(p)),
  ask: ask.map(M.deictic), diff: M.changes({ Room: '$410', Same: '1' }, { Room: '$429', Same: '1', New: '3' }), who: [f('renaissance/planner.html', ''), f('renaissance/planner.html', '#tasks'), f('renaissance/personal.html', '#bills'), f('nq/', ''), f('renaissance/google-setup.html', '')], words: JSON.stringify(M.PAGES) }));
"""


def static():
    t, js, css, a = read("renaissance/theme.js"), read("jarvis/anywhere.js"), read("jarvis/anywhere.css"), read("jarvis/anywhere-ask.js")
    mini, stage = read("renaissance/jarvis-mini.js"), read("jarvis/anywhere-stage.js")
    check("theme.js loads it once, after the load event and an idle moment", t.count("anywhere.js") == 2 and "requestIdleCallback" in t and "W.addEventListener('load', ask)" in t)
    syn = [f for f in ("anywhere.js", "anywhere-ask.js", "anywhere-stage.js", "../renaissance/jarvis-mini.js") if subprocess.run(["node", "--check", os.path.join(WEB, "jarvis", f)], capture_output=True).returncode]
    check("all four scripts parse", not syn, syn)
    kb = sum(len(gzip.compress(x.encode())) for x in (js, css, mini)) / 1024
    check(f"button, sheet and small machine: under 12 KB before he taps ({kb:.1f} KB as sent)", kb < 12, kb)
    check("no outside address in any of the five", not re.search(r"https?://(?!x/)", js + css + a + mini + stage))
    check("a data page's words go in as text, never as markup", "innerHTML" not in a + mini + stage and js.count("innerHTML") == 1)
    check("the machine sleeps at rest: no timer, no endless CSS animation on the button", "setInterval" not in js + mini and "infinite" not in css)
    check("WebGL only from the sheet, given back when it closes", "webgl" not in (js + mini).lower().replace("no webgl", "").replace("without webgl", "") and "r.destroy()" in stage and "jm.close()" in js)
    check("the sheet wears his reactor: the real core (nexus), no second look and no picture file", "design: 'nexus'" in stage and "core-visual.js" in stage and ".webp" not in stage and "56,178" not in mini)
    v = re.search(r'import\("\.\./jarvis/chain\.js(\?v=\d+)"\)', read("renaissance/more.html"))
    check("the same brain address as the JARVIS page (one copy on the phone)", v and f"'./chain.js{v.group(1)}'" in a, v and v.group(1))
    paths = read("jarvis/chain.js")
    check("tap a number is loaded only when asked for", js.count("anywhere-point.js?v=") == 1 and "anywhere-point" not in t)
    for n in ("now", "connect", "answers"):
        m = re.search(rf"{n}: '(\./{n}\.js\?v=\d+)'", paths)
        check(f"the same {n}.js address as the brain's", m and m.group(1) in a, m and m.group(1))
    r = subprocess.run(["node", "--input-type=module", "-e", NODE, WEB], capture_output=True, text=True, timeout=30)
    o = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-600:]}
    check("every page of rooms.js has its words (its own, or its line in the map), or is on the never list", o.get("missing") == [] and o.get("dead") == [], o)
    check("the never list: his own page, films, full-screen 3D, client pages", sorted(o.get("never") or []) == ["agency/ads/", "agency/audit/", "agency/demos/", "agency/factory/", "agency/factory/make.html", "agency/portal/desk.html", "deepfield/",
          "jarvis/bizpack/room.html", "jarvis/coach/", "jarvis/voice.html", "renaissance/brainview.html",
          "renaissance/dataroom.html", "renaissance/graph.html", "renaissance/hubs/giant.html", "renaissance/more.html", "renaissance/observatory.html"] and o.get("also") == [], (o.get("never"), o.get("also")))
    check("page questions are told from other questions", o.get("ask") == ["explain", "explain", "explain", "changed", "good", "good", None, None, None, None, None], o.get("ask"))
    check("what changed: old and new, only what moved", o.get("diff") == ["Room: $410, now $429"], o.get("diff"))
    check("names from the one map; Personal and Google are phone only", o.get("who") == [["Planner", 1], ["Tasks", 1], ["Bills", 2], ["NQ desk", 0], ["", 2]], o.get("who"))
    w = o.get("words", "")
    check("plain words: no hidden bot, no order to arm or trade", not re.search(r"blitz|START_BOT|\barm\b|live phrase|buy now", w, re.I))


def browser():
    # run_area.py already holds the lock around this suite: asking for it again waited on ourselves for 40 minutes (12-26)
    mine = os.environ.get("OLY_BROWSER_LOCKED") or browser_lock.held_by_ancestor(browser_lock.DEFAULT)
    lock = ["flock", "-w", "2400", browser_lock.DEFAULT] if os.path.exists("/usr/bin/flock") and not mine else []
    # one lock for the five parts: they run side by side
    parts = ("phone", "desk", "sheet", "ask", "stage")
    cmd = "; ".join(f"node tests/jarvis_anywhere.cjs {p} & p{i}=$!" for i, p in enumerate(parts)) + "; r=0; " + "; ".join(f"wait $p{i} || r=1" for i in range(len(parts))) + "; exit $r"
    r = subprocess.run(lock + ["bash", "-c", cmd], cwd=ROOT, capture_output=True, text=True, timeout=2700)
    print(r.stdout.strip())
    n = r.stdout.count("[PASS]")
    if r.returncode or "[FAIL]" in r.stdout or n < 20:
        BAD.append("browser")
        print(r.stderr[-1500:])


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    print(f"jarvis anywhere: {'all green' if not BAD else str(len(BAD)) + ' failed'}")
    sys.exit(1 if BAD else 0)
