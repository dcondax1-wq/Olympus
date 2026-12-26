"""Wave 12-26, lane q-tests: the CAUSES behind the ten red suites, checked in seconds (no browser, no network).

    python -X utf8 -m tests.test_w26_q_tests

  a. "current page" is one list: every folder the one map (renaissance/rooms.js) links to is kept by olympus/gate-nav.js, by JARVIS's search
     (jarvis/answers.js) and by tests/test_no_old_nav.py. Deep Field and Kalshi Lab were in the map only: a tap from an NQ page went Home.
  b. every app of jarvis/apps.js has its own transition line
  c. the starter vault is what a fresh build gives, never names the hidden paper bot, never shows an account's last digits, and ship rebuilds it
  d. a week with no backtest file says "not checked" and gets no grade (it said "the twin took no trade" and got an A)
  e. the Decide states learn_night accepts are the ones test_decide accepts
  f. phone_e2e builds its site from this checkout (its old clone needs a login), and all ten suites belong to an area, so a landing runs them
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
RES: list = []
TEN = ("jarvis_hub", "jarvis_transitions", "jarvis_core", "fit_edge", "phone_e2e", "jarvis_home", "no_old_nav", "nq_week", "obsidian_pack", "learn_night")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


def folders(src, name):
    m = re.search(name + r"\s*=\s*(?:re\.compile\(r\"|/)\^\(((?:[a-z0-9_-]+\|)+[a-z0-9_-]+)\)\$", src)
    return set(m.group(1).split("|")) if m else set()


def main() -> int:
    rooms = {m for m in re.findall(r'"href":\s*"\.\./([a-z0-9_-]+)/', rd("tools", "web_public", "renaissance", "rooms.js"))}
    lists = {"olympus/gate-nav.js": folders(rd("tools", "web_public", "olympus", "gate-nav.js"), "KEEP"),
             "jarvis/answers.js": folders(rd("tools", "web_public", "jarvis", "answers.js"), "CURRENT"),
             "tests/test_no_old_nav.py": folders(rd("tests", "test_no_old_nav.py"), "KEEP")}
    miss = {k: sorted(rooms - v) for k, v in lists.items() if not v or rooms - v}
    check(f"a. all {len(rooms)} folders the map links to are current pages for the link fixer, JARVIS's search and the old-screen guard", len(rooms) >= 8 and not miss, miss)

    apps = set(re.findall(r"^\s*app\('([a-z0-9]+)',", rd("tools", "web_public", "jarvis", "apps.js"), re.M))
    reg = re.search(r"export const REGISTRY = \{(.*?)\n\};", rd("tools", "web_public", "jarvis", "transitions.js"), re.S).group(1)
    rows = set(re.findall(r"^\s*(\w+):\s*\{ kind:", reg, re.M))
    check(f"b. all {len(apps)} apps have a transition of their own", len(apps) >= 24 and apps <= rows, sorted(apps - rows))

    from tools import obsidian_pack as OP
    from tools import ship
    pack, man = OP.build()
    stale = [n for n, d in OP.dump(pack, man).items() if rd("tools", "web_public", "mind", "starter", n) != d]
    text = json.dumps([pack, man], ensure_ascii=False)
    check("c. the starter vault is fresh, without the hidden bot's name and without any account digits",
          not stale and not OP.HIDDEN.search(text) and not re.search(r"MFFU[A-Z]*(?:…|\.{2,3})?\d{3,}", text), stale)
    check("c. ship rebuilds the starter vault when its sources change", sum(1 for t, _ in ship.BUILDERS if t == "tools/obsidian_pack.py") == 3)
    s = OP.public("ATLAS + BLITZ (account C). [[BLITZ research]]")
    check("c. the hidden bot's name becomes plain words, links stay whole", s == "ATLAS + the paper scalper. [[The paper scalper research]]", s)

    from tools import week_review as W
    fx = json.loads(rd("tests", "fixtures", "nq_week_replay.json"))["days"]
    now, old = 1795791900, W.replay_day             # Fri 2026-11-27 10:05 ET
    try:
        W.replay_day = lambda d: None
        gone = W.build(now=now, offline=True, lite={}, prev={})["weeks"]
        W.replay_day = lambda d: fx.get(d)
        kept = W.build(now=now, offline=True, lite={}, prev={})["weeks"]
    finally:
        W.replay_day = old
    check("d. no backtest file: 'not checked' on every account, no letter", all(a["verdict"].startswith("not checked") for w in gone for a in w["twin"])
          and all(w["grade"]["letter"] == "-" for w in gone if not w["current"]), [w["grade"]["letter"] for w in gone])
    check("d. with the files the check runs and the week gets its letter", any(a["expected"] for w in kept for a in w["twin"])
          and any(w["grade"]["letter"] in "ABCD" for w in kept), [w["grade"]["letter"] for w in kept])

    st = {f: set(re.findall(r'"(\w+)"', re.search(r'd\.get\("status"\) in \(("open"[^)]*)\)', rd("tests", f)).group(1))) for f in ("test_learn_night.py", "test_decide.py")}
    check("e. learn_night and test_decide accept the same card states", st["test_learn_night.py"] == st["test_decide.py"], st)

    e2e = rd("tests", "test_phone_e2e.py")
    check("f. phone_e2e uses the checkout's own site build unless --clone is typed", "if not ARGS.clone:" in e2e and 'add_argument("--clone", action="store_true"' in e2e)
    from tests import run_area as R
    lost = [t for t in TEN if not any(t in v for v in R.AREAS.values())]
    check("f. all ten suites belong to an area", not lost, lost)

    # g. the replays side by side (tests/par.py) give what the plain loop gives, in order, and a failing copy is never lost
    from tests import par
    n, seen = 3, []
    jobs = [5, 1, 4, 2, 3]
    same = par.fork_map(lambda x: {"x": x * n}, jobs) == [{"x": x * n} for x in jobs] == par.fork_map(lambda x: {"x": x * n}, jobs, procs=1)
    par.run_parts([lambda: seen.append(("a", True)), lambda: seen.append(("b", False))], seen)
    try:
        par.fork_map(lambda x: 1 // x, [1, 0])
        lost_error = True
    except (RuntimeError, ZeroDivisionError):
        lost_error = False
    try:
        par.spawn(lambda: os._exit(3)).result() if par.CAN and par.PROCS > 1 else 1 // 0
        lost_death = True
    except (RuntimeError, ZeroDivisionError):
        lost_death = False
    check("g. side by side = one after the other, results in order, a failed or dead copy fails the suite",
          same and seen == [("a", True), ("b", False)] and not lost_error and not lost_death, (same, seen, lost_error, lost_death))
    check("g. every day / month is in exactly one stretch", all(sum(par.chunks(range(k), c), []) == list(range(k)) for k in (1, 7, 206) for c in (1, 4, 16)))
    # h. no suite can hide: a test file is in an area, retired with a reason, or in `run_area.py rest`
    every = {f[5:-3] for f in os.listdir(os.path.join(ROOT, "tests")) if f.startswith("test_") and f.endswith(".py")}
    named = {x.split(":")[0] for v in R.AREAS.values() for x in v}
    check("h. every test file is in an area, in 'rest', or left out by name with a reason",
          every <= named | set(R.rest_suites()) | set(R.RETIRED) | set(R.REST_NOT), sorted(every - named - set(R.rest_suites()))[:5])
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
