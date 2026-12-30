"""HOME = THE MOUNTAIN (owner 2026-12-25 "Put Mountain live", his pick of four): renaissance/home.html + home-a.css / .js.

    python -X utf8 -m tests.test_home_a            (--static: no browser)
a. static: the hooks other code binds to, the pictures' sizes, only links to pages that exist, the first picture is preloaded
b. node: the sentence of the day (sayLine) and the next thing (nowLine): a trade, a payout, the 7-day rule with the bot on / unknown / PC off, paused, closed
c. browser 402 x 874: nine picture tiles with one fact each, one video at a time, 44 px taps, no sideways scroll at 320 / 402 / 768 / 1280, light + dark,
   find, folds by address, 'since you last looked', reduced motion, the opening film hands over and leaves nothing hidden, no page error
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
REN = os.path.join(WEB, "renaissance")
IDS = ["trading", "chart", "data", "jarvis", "obsidian", "planner", "money", "agency", "personal"]
FAILS: list = []


def check(name, ok, info=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  [{str(info)[:500]}]"))
    if not ok:
        FAILS.append(name)


def text(p):
    with open(os.path.join(REN, p), encoding="utf-8") as f:
        return f.read()


def static():
    h, js = text("home.html"), text("home-a.js")
    miss = [i for i in ("wname", "wdate", "wnow", "wfind", "wres", "wstack", "wall", "walln", "pfcard", "pfcLine", "pfcSpark", "pfcTrack", "forge") if f'id="{i}"' not in h]
    check("a. every hook of the old Home is on the page (name, date, next thing, find, tiles, every page, Spider Picks, the film)", not miss and "data-botlight" in h, miss)
    refs = {r.split("#")[0].split("?")[0] for r in re.findall(r"(?:href|src)[=:] ?[\"']([^\"'#:$]+\.(?:html|css|js|webp)[^\"']*)", h + js)}
    gone = [r for r in sorted(refs) if not os.path.exists(os.path.normpath(os.path.join(REN, r)))]
    check(f"a. all {len(refs)} files and pages it names exist", len(refs) > 20 and not gone, gone)
    kb = lambda f: os.path.getsize(os.path.join(REN, "assets", f)) / 1024
    check("a. the hero, tall and wide: picture < 250 KB, loop < 6 MB; each tile: picture < 80 KB, loop < 800 KB",
          all(kb(f"hs-home-peak{w}.webp") < 250 and kb(f"hs-home-peak{w}.mp4") < 6000 for w in ("", "-wide")) and all(kb(f"hs-home-a-{i}.webp") < 80 and kb(f"hs-home-a-{i}.mp4") < 800 for i in IDS))
    check("a. the first picture is preloaded and nothing comes from another site, except the Inter font today's Home loads too", sum("hs-home-peak" in t and "preload" in t and "media=" in t for t in re.findall(r"<link[^>]+>", h)) == 2 and not re.search(r'(?:src|href)="https?://(?!fonts\.(?:googleapis|gstatic)\.com)', h) and not re.search(r'<script[^>]+https?:', h))


def node():
    js = text("home-a.js")
    cut = lambda a, b: js.split(a, 1)[1].split("*/", 1)[1].split(b, 1)[0]
    helpers = js[js.index("const num ="):js.index("const REN =")].replace("const RM =", "const _rm =")
    src = helpers + "\n" + cut("/*NOW", "/*END NOW*/") + "\n" + cut("/*SAY", "/*END SAY*/") + """
const now = Date.UTC(2026, 11, 25, 15) / 1000, k7 = { hard: '2026-12-28', due: 2, n: 5, on: true };
const base = (x) => ({ now, pc: { state: 'flat', label: '' }, ops: { bot: { ok: true }, armed: {} }, keep7: k7, k7, atlas: null, trades: [], decisions: { n: 0 }, events: [], ...x });
const N = (m, by) => nowLine(m, [], 'LIT', by), shut = { open: false, words: 'Closed for Christmas. Reopens Sun 6:00 PM.' }, open = { open: true, words: '' };
console.log(JSON.stringify({
  trade: N(base({ pc: { state: 'trade' }, trades: [{ open: true, bot: 'lit', side: 'long' }] })).t,
  pay: N(base({ atlas: { toGo: 0 } })).t, on: N(base({}), '3:15 PM ET'), unk: N(base({ ops: null })).s, off: N(base({ pc: { state: 'down', planned: true } }), '3:15 PM ET').s,
  s1: sayLine(base({}), now, shut), s2: sayLine(base({ ops: { armed: { paused: 'Tue Jan 5' } } }), now, open), s3: sayLine(base({ today: { v: -120 } }), now, open),
  s4: sayLine(base({ pc: { state: 'trade' }, today: { v: 85 } }), now, open), s5: sayLine(null, now, open),
}));"""
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as f:
        f.write(src)
    r = subprocess.run(["node", f.name], capture_output=True, text=True, timeout=30)
    os.unlink(f.name)
    if r.returncode:
        return check("b. node runs the two pure blocks", False, r.stderr[-500:])
    o = json.loads(r.stdout)
    check("b. a trade first, then a payout, then the 7-day rule", "long now" in o["trade"] and "payout" in o["pay"] and o["on"]["t"].replace("\u00a0", " ") == "2 accounts need a trade by Mon Dec 28", o)
    check("b. the 7-day line always says it needs the bot on, with the to-do's time only when there is one; it never promises",
          o["on"]["s"] == o["off"] == "Start the bot by 2:45\u00a0PM\u00a0ET." and o["unk"] == "Needs the bot on that day.", o)
    check("b. the sentence: closed says when it reopens; paused says until when; a loss is said plainly; a live trade first; no data is no claim",
          o["s1"]["t"] == "The market is closed for Christmas" and "Sun 6:00 PM" in o["s1"]["s"] and "no strategy trades until Tue Jan 5" in o["s2"]["t"] and o["s3"]["t"] == "Down $120 today"
          and "trade is on" in o["s4"]["t"] and "$85" in o["s4"]["s"] and o["s5"]["t"] == "The market is open", o)


def browser():
    """the page itself in Chromium (node's Playwright, the one that is always here): tests/home_a_page_check.js prints [name, ok, info] lines"""
    r = subprocess.run(["node", os.path.join(ROOT, "tests", "home_a_page_check.js"), WEB], capture_output=True, text=True, timeout=150)
    n = 0
    for ln in r.stdout.splitlines():
        if ln.startswith("["):
            check(*json.loads(ln))
            n += 1
    check("c. the browser part ran to its end", r.returncode == 0 and n >= 12, (n, r.stderr[-400:]))


if __name__ == "__main__":
    static()
    node()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{'FAILED: ' + ', '.join(FAILS) if FAILS else 'all home-a checks passed'}")
    sys.exit(1 if FAILS else 0)
