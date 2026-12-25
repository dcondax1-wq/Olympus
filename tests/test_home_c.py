"""HOME C, THE DAY LINE (renaissance/home-c.html, home-c.js, home-c-line.js, home-c.css; home wave 12-25, docs/HOME_WAVE_1225.md).

    python -X utf8 -m tests.test_home_c        (~30 s; node + a local copy of the site, no network)

a. static: the NOW rule is the wallet's own, word for word; sizes of the loop, still and pictures; no line tells him to arm or start the bot.
b. home-c-line.js in node: Christmas closed, a short day, a day outside the calendar = no market mark, the 7-day groups, news in dollars, the
   planner, bills (due today needs him, overdue is told apart), an empty phone invents nothing.
c. browser 402x874 (home_c_page_check.js): 0 page errors, every rooms.js page linked, search, taps 44 px, no sideways scroll, words over the picture 4.5:1 or
   better; a finger drags the line ahead and it comes back; a day tap holds, 'Back to now' returns; a tap on a label opens its page;
   #trading opens that list; Back lands where he left; Reduce Motion draws the line with no video; frame time; the film runs and leaves.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests.test_rooms_map import rooms  # noqa: E402
from tools.gold_scan import JS as GOLD  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
check = AK.check


def read(n):
    with open(os.path.join(REN, n), encoding="utf-8") as f:
        return f.read()


def static():
    cut = lambda s: s.split("/*NOW:", 1)[1].split("/*END NOW*/", 1)[0]
    check("a. the 'what needs me' rule is the wallet's, word for word", cut(read("home-c.js")) == cut(read("wallet.js")))
    kb = lambda n: os.path.getsize(os.path.join(REN, "assets", n)) / 1024
    check("a. loop under 3.5 MB, still under 250 KB", kb("hs-home-c-summit.mp4") < 3584 and kb("hs-home-c-summit.webp") < 250, (kb("hs-home-c-summit.mp4"), kb("hs-home-c-summit.webp")))
    words = re.sub(r"/\*.*?\*/|<!--.*?-->", " ", read("home-c.js") + read("home-c-line.js") + read("home-c.html"), flags=re.S)
    check("a. nothing tells him to arm, start the bot or place an order", not re.search(r"START_BOT|live phrase|\barm (it|the|your|live)\b|place an order", words, re.I))
    check("a. every link of the page's own code is a real file", not [h for h in set(re.findall(r"href: '([^'#]+)", read("home-c-line.js")) + re.findall(r"', '([\w./-]+\.html)', \(\)", read("home-c.js"))) if not os.path.exists(os.path.normpath(os.path.join(REN, h)))])


NODE = r"""
import { readFileSync } from 'fs';
const L = await import('file://' + process.argv[2] + '/home-c-line.js');
const cal = { generated: { from: '2026-01-01', to: '2027-12-31' }, events: [{ date: '2026-12-25', kind: 'holiday', title: 'Christmas Day: US markets closed' }, { date: '2026-12-24', kind: 'early', time: '13:00', title: 'Early close' }] };
const at = (s) => Date.parse(s), T = (l) => l.items.map((i) => i.title), out = {};
const base = { now: at('2026-12-25T14:00:00Z'), cal, m: null };
const e = L.line(base); out.empty = { mine: e.mine, late: e.late.length, kinds: [...new Set(e.items.map((i) => i.kind))], first: e.items[0].title, firstT: new Date(e.items[0].t).toISOString(), second: e.items[1].title + ' ' + new Date(e.items[1].t).toISOString() };
out.state = L.state(base.now, cal, String); out.short = L.market('2026-12-24', cal); out.shortB = new Date(out.short.b).toISOString();
const none = L.line({ now: base.now, cal: null }); out.noCal = [none.items.filter((i) => /Market/.test(i.title)).length, none.sessions.length, L.state(base.now, null, String)];
const m = { pc: { heardT: 100 }, k7: { hard: '2026-12-28', n: 5, due: 2, on: true }, events: [] };
const review = (t) => ({ feed_t: t, weeks: [{ clock: ['2026-12-28', '2026-12-28', '2026-12-29', '2026-12-29', '2026-12-29'].map((hard) => ({ hard })) }] });
const keep = (l) => l.items.filter((i) => i.kind === 'keep').map((i) => [i.title, i.need, new Date(i.t).toISOString()]);
out.k7 = keep(L.line({ ...base, m, review: review(100) })); out.k7old = keep(L.line({ ...base, m: { ...m, pc: { heardT: 9999 } }, review: review(100) }));
out.news = L.line({ ...base, hub: { events: [{ date: '2026-12-30', time: '14:00', impact: 'high', title: 'FOMC minutes (Dec)', react: 'f' }, { date: '2026-12-30', time: '10:00', impact: 'low', title: 'Small' }], reactions: { f: { m60: 50, n: 30 } } } }).items.filter((i) => i.kind === 'news');
const personal = { bills: [{ name: 'Phone', amount: 65, due: '2026-12-25', every: 'month' }, { name: 'Gas', amount: 40, due: '2026-12-25', every: 'month', autopay: true }, { name: 'Old', amount: 10, due: '2026-12-20', every: 'once' }] };
const b = L.line({ ...base, personal }); out.bills = b.items.filter((i) => i.kind === 'bill').map((i) => [i.title, i.need]); out.late = b.late;
const p = L.line({ ...base, plan: { kind: 'olympus-planner', v: 2, events: [{ id: 'e', title: 'Gym', cal: 'fitness', day: '2026-12-26', start: '18:00', end: '19:00', repeat: 'none' }], prefs: {} }, tasks: [{ id: 't', text: 'Call', due: '2026-12-26', time: '09:30' }, { id: 'd', text: 'Done one', due: '2026-12-26', done: true }] }); out.plan = T({ items: p.items.filter((i) => i.kind === 'plan') }); out.mine = p.mine;
out.junk = L.line({ ...base, plan: 5, tasks: 'x', personal: [], money: { recur: 'x' }, home: { shifts: 3 }, google: 1, hub: [], review: 7, trading: 'x' }).items.length === e.items.length;
const real = (f) => JSON.parse(readFileSync(process.argv[3] + f, 'utf8')); const rc = real('/pythia/events.json'); out.realXmas = L.market('2026-12-25', rc); out.realNY = L.market('2027-01-01', rc); out.realMon = L.market('2026-12-28', rc).open;
out.week = e.week.map((i) => i.title); out.shortK7 = keep(L.line({ ...base, now: at('2026-12-23T14:00:00Z'), m: { ...m, k7: { ...m.k7, hard: '2026-12-24' } } }))[0][2]; out.needs = [L.needs('2026-12-28', cal), L.needs('2026-12-24', cal)]; out.nyWeek = L.line({ now: base.now, cal: rc }).week.map((i) => i.title); out.off = ['down', 'none', undefined, 'flat'].map((state) => keep(L.line({ ...base, m: { ...m, pc: { heardT: 100, state }, events: [{ kind: 'own', time: '15:33', date: '2026-12-28' }] } })).length);
out.span = [L.span(30e3 / 2), L.span(45 * 6e4), L.span(110 * 6e4), L.span(3 * 864e5)];
console.log(JSON.stringify(out));
"""


def path():
    """The line goes round the mountain for real: parts of it are behind rock, it stays on a phone's screen, and it runs from the foot to the summit."""
    s = read("home-c.js")
    rp = json.loads(s.split("const RP = ", 1)[1].split(";", 1)[0])
    hid = sum(1 for q in rp if not q[2]) / len(rp)
    check("a. the path: foot to summit, on screen, about a third behind the rock, nearer = wider", rp[0][1] > 1100 and rp[-1][1] < 600 and all(60 < q[0] < 1020 for q in rp) and .2 < hid < .45 and rp[0][3] > rp[-1][3], (rp[0], rp[-1], hid))
    check("a. no words that say the keep-alive runs by itself", "Keep-alive is on" not in re.sub(r"/\*NOW:.*?/\*END NOW\*/", "", s, flags=re.S) + read("home-c-line.js") + read("home-c.html"))


def pure():
    r = subprocess.run([shutil.which("node"), "--input-type=module", "-", REN, AK.WEB], input=NODE, capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": "America/New_York"})
    if r.returncode:
        return check("b. home-c-line.js runs in node", False, r.stderr[-600:])
    o = json.loads(r.stdout)
    check("b. Christmas: closed, next is Sunday 6 PM futures, then Monday 9:30; an empty phone invents nothing", o["state"] == "Market closed for Christmas" and o["empty"]["first"] == "NQ futures reopen" and o["empty"]["firstT"] == "2026-12-27T23:00:00.000Z" and o["empty"]["second"] == "Market opens 2026-12-28T14:30:00.000Z" and o["empty"]["kinds"] == ["market"] and not o["empty"]["mine"], (o["state"], o["empty"]))
    check("b. a short day closes at 1:00 PM New York", o["short"]["early"] and o["shortB"] == "2026-12-24T18:00:00.000Z", o["shortB"])
    check("b. no calendar = no market mark and no claim", o["noCal"] == [0, 0, ""], o["noCal"])
    check("b. the 7-day groups: the first needs him, the later one too when the file is fresh, never from a stale file", [x[:2] for x in o["k7"]] == [["Bot on by now for 2 accounts", True], ["Bot on by now for 3 accounts", False]] and o["k7"][0][2] == "2026-12-28T20:15:00.000Z" and len(o["k7old"]) == 1, (o["k7"], o["k7old"]))
    check("b. the bot must be on before 3:15 PM ET; a short day names no hour; a stopped or silent bot promises no keep-alive trade", o["needs"] == ["Needs the bot on before 3:15 PM ET", "Needs the bot on that day"] and o["off"] == [1, 1, 1, 2] and o["shortK7"] == "2026-12-24T14:30:00.000Z", (o["needs"], o["off"], o["shortK7"]))
    check("b. the week list leaves out the daily open and close, and says the holiday", o["week"] == [] and o["nyWeek"] == ["Market closed for New Year"], (o["week"], o["nyWeek"]))
    check("b. big news only, its usual move in dollars", len(o["news"]) == 1 and o["news"][0]["title"] == "Fed minutes" and "50 points" in o["news"][0]["sub"] and "$100" in o["news"][0]["sub"], o["news"])
    check("b. a bill due today needs him, one that pays itself does not, an old one is overdue", ["Phone $65", True] in o["bills"] and ["Gas $40", False] in o["bills"] and [x["name"] for x in o["late"]] == ["Old"], (o["bills"], o["late"]))
    check("b. planner events and tasks in order, done ones left out", o["plan"] == ["Call", "Gym"] and o["mine"], o["plan"])
    check("b. broken saved data changes nothing", o["junk"])
    check("b. the site's real calendar: Christmas and New Year closed, Monday open", not o["realXmas"]["open"] and not o["realNY"]["open"] and o["realNY"]["known"] and o["realMon"], (o["realXmas"], o["realNY"]))
    check("b. the countdown words", o["span"] == ["now", "in 45 min", "in 1 h 50 min", "in 3 days"], o["span"])


def browser():
    """The page itself, in a phone-sized Chromium: tests/home_c_page_check.js (node's own Playwright)."""
    srv, origin = AK.serve(overrides={})
    env = {**os.environ, "HC_ORIGIN": origin, "HC_TAPS": AK.TAPS, "HC_GOLD": GOLD, "HC_PAGES": json.dumps([it["href"] for r in rooms() for it in r["items"]])}
    try:
        r = subprocess.run([shutil.which("node"), os.path.join(ROOT, "tests", "home_c_page_check.js")], capture_output=True, text=True, timeout=240, env=env)
    finally:
        srv.shutdown()
    lines = [json.loads(x[4:]) for x in r.stdout.splitlines() if x.startswith("@@@ ")]
    for x in lines:
        check("c. " + x["name"], x["ok"], x.get("info"))
    print("     " + " ".join(x for x in r.stdout.splitlines() if not x.startswith("@@@ ")))
    check("c. the page check ran to its end", r.returncode == 0 and len(lines) >= 18, (r.returncode, len(lines), r.stderr[-500:]))


if __name__ == "__main__":
    static()
    path()
    pure()
    browser()
    AK.finish()
