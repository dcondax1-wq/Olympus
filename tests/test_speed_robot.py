"""tools/speed_robot.py: the arithmetic and the page list (no browser, < 1 s), plus one small real page when Chromium + Playwright are here.

    python -X utf8 -m tests.test_speed_robot            all
    python -X utf8 -m tests.test_speed_robot --plain    without the browser
"""
from __future__ import annotations

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import speed_robot as S  # noqa: E402

FAILS, N = [], 0


def ok(what, cond, got=""):
    global N
    N += 1
    if not cond:
        FAILS.append(what)
        print("FAIL " + what, got)


def plain():
    p = S.rooms()
    ok("Home first", p[0] == "renaissance/home.html", p[:2])
    ok("a page once (planner has 4 sections)", p.count("renaissance/planner.html") == 1 and len(p) == len(set(p)))
    ok("folder links keep the slash", "nq/" in p and "journal/" in p)
    for x in p:
        f = os.path.join(S.SITE, x, "index.html") if x.endswith("/") else os.path.join(S.SITE, x)
        ok("page exists: " + x, os.path.exists(f))
        ok("page has a lane: " + x, S.lane_of(x) != "lead", S.lane_of(x))
    ok("usable = first paint when nothing blocks", S.usable(300, 200, []) == 300)
    ok("a 60 ms task does not block a tap", S.usable(300, 200, [[400, 60]]) == 300)
    ok("a 300 ms task does", S.usable(300, 200, [[400, 300]]) == 700)
    ok("a late task after 1 s of quiet does not count", S.usable(300, 200, [[2000, 300]]) == 300)
    ok("tasks before the paint do not count", S.usable(900, 200, [[100, 300]]) == 900)
    ok("fps", S.fps([0, 20, 40, 60]) == 50.0 and S.fps([]) == 0.0 and S.fps([5]) == 0.0)
    ok("work cap", S.cap(5) == 60 and S.cap(40) == 25)
    good = {"page": "a", "use": 900, "lt_max": 90, "gl": 0, "fps_idle": 60, "fps_scroll": 59, "fps_fx": 58}
    ok("a good page passes", S.judge(good) == [] and S.score(good) == 0)
    ok("a slow page fails on each line", [k for k, _ in S.judge(dict(good, use=2500, lt_max=300, work_scroll=30))] == ["use", "lt_max", "fps_scroll"])
    ok("light script + few frames = drawing, not proven", [k for k, _ in S.judge(dict(good, fps_scroll=30))] == ["paint_scroll"])
    ok("a big 2D canvas is drawing too, never a script verdict", [k for k, _ in S.judge(dict(good, mpx=3.0, work_fx=45, fps_fx=12))] == ["paint_fx"])
    gl = dict(good, gl=1, fps_idle=4, fps_fx=4, cpu_lt_max=80, cpu_work_idle=6, cpu_work_scroll=6, cpu_work_fx=6)
    ok("WebGL: the software card's fps is not a verdict", S.judge(gl) == [], S.judge(gl))
    ok("WebGL: too much script is", [k for k, _ in S.judge(dict(gl, cpu_work_idle=30))] == ["fps_idle"])
    ok("a page that does not open is the worst", S.score({"page": "x", "error": "404"}) > S.score(dict(good, use=20000, lt_max=5000)))
    ok("median of rounds", S.median_row([{"use": 1, "page": "a"}, {"use": 9, "page": "a"}, {"use": 3, "page": "a"}])["use"] == 3)
    ok("noise is not slower", S.slower(dict(good, fcp=300, kb=100), dict(good, fcp=340, kb=110, use=1000)) == [])
    ok("a heavier page is slower", [k for k, _, _ in S.slower(dict(good, fcp=300, kb=100), dict(good, fcp=700, kb=300, use=1500))] == ["fcp", "use", "kb"])
    ok("fewer frames and more jumping are slower", [k for k, _, _ in S.slower(dict(good, cls=0), dict(good, cls=.4, fps_fx=30))] == ["fps_fx", "cls"])
    ok("a page that broke is slower", S.slower(good, {"page": "a", "error": "x"}) != [])
    ok("table has every row", len(S.table([good, gl])) == 4)


PAGE = """<!doctype html><meta name=viewport content="width=device-width"><h1>Hello</h1><div style="height:3000px">x</div>
<script>setTimeout(function busyLoop(){var t=performance.now();while(performance.now()-t<%d);},50)</script>"""


def browser():
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        print("SKIP browser part: no playwright for Python here")
        return
    with tempfile.TemporaryDirectory() as d:
        for n, ms in (("fast.html", 0), ("slow.html", 700)):
            with open(os.path.join(d, n), "w", encoding="utf-8") as fh:
                fh.write(PAGE % ms)
        rows, _ = S.work((d, None, ["fast.html", "slow.html"], 1, 4, True))
    fast, slow = rows
    ok("the light page is inside the budget", S.judge(fast) == [], fast)
    ok("the busy loop is found", slow["lt_max"] >= 600 and any(k == "lt_max" for k, _ in S.judge(slow)), slow)
    names = str((slow.get("why") or {}).get("tasks"))
    ok("and named with its file and line", "slow.html:2 busyLoop" in names, names[:300])


if __name__ == "__main__":
    plain()
    if "--plain" not in sys.argv:
        browser()
    print(f"{N - len(FAILS)} passed, {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)
