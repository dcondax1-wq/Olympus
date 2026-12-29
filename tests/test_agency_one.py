"""The Agency tab, one trade and one job (night 12-28, owner: "stick with one thing that's gonna work"): renaissance/agency.html +
agency-one.js / agency-onecore.js / agency-dial.js / agency-one.css + agency_one.json. The tab before it lives on as agency-all.html.

    python -X utf8 -m tests.test_agency_one            (about 1 minute; no network)
    python -X utf8 -m tests.test_agency_one --static   (parts a and b only)

a. static: one trade in one file, prices = the price book, nothing on the page writes markup, calls, texts, emails or sends; the quiet door,
   the theme button, the intro and the six tabs are there; no text under 14 px
b. node, agency-onecore.js: who is next and in what order, never a third call, "no" and "do not call" always win, real numbers only (0 is 0),
   the weather sentence, the pasted list, the money
c. browser 390 and 1440, dark and light: the first screen holds the shop, the reason and the button; ring, arrows, buttons, call sheet, log,
   undo, do not call, own list; no page errors, nothing wider than the screen, no weather / no file / no WebGL / reduced motion all work
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

REN, check = os.path.join(AK.WEB, "renaissance"), AK.check
CFG = json.loads(AK.read(os.path.join(REN, "agency_one.json")))


def static():
    html, js, core, dial, css = (AK.read(os.path.join(REN, f)) for f in ("agency.html", "agency-one.js", "agency-onecore.js", "agency-dial.js", "agency-one.css"))
    book = {p["id"]: p for p in json.loads(AK.read(os.path.join(AK.ROOT, "agency/pricebook.json")))["packages"]}
    o = CFG["offer"]
    check("a. the price is the price book's", (o["setup"], o["monthly"]) == (book[o["package"]]["setup"], book[o["package"]]["monthly"]), o)
    says = json.dumps(CFG)
    check("a. every price he says out loud is the offer's", {int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", says)} <= {o["setup"], o["monthly"], 0}, re.findall(r"\$[\d,]+", says))
    check("a. the trade file holds no phone, email or street", not re.search(r"\d{3}[-. ]\d{4}|@|\b\d+ [A-Z]\w+ (St|Street|Ave|Rd|Road)\b", says))
    check("a. the sample, its pictures and its films are there", all(os.path.isfile(os.path.join(AK.WEB, "agency/demos", p)) for p in
          (CFG["sample"]["id"] + "/index.html", *(f"cards/{CFG['sample']['id']}-{w}.{x}" for w in ("phone", "wide") for x in ("webp", "mp4")))) and f'data-show="{CFG["sample"]["id"]}"' in html)
    check("a. no script writes markup", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + core + dial))
    hosts = set(re.findall(r"https?://([\w.-]+)", js + core + dial))
    check("a. two outside addresses only: the weather, and the search he taps himself", hosts == {"api.open-meteo.com", "www.google.com"}, hosts)
    check("a. it never sends: no POST, mailto, sms, beacon or window.open", not re.search(r"method:|mailto:|sms:|sendBeacon|XMLHttpRequest|WebSocket|window\.open", js))
    check("a. the core is pure", not re.search(r"\bdocument\.|\bwindow\.|fetch\(|localStorage|setTimeout|https?://", core))
    check("a. one door to everything else, the list, the theme button, the intro", 'href="agency-all.html"' in html and "data-theme-slot" in html and 'data-intro-id="agency"' in html and html.count("agency-all.html\"><b>") == 1)
    nav = html[html.index('<nav class="tabbar"'):]
    check("a. six tabs, Agency lit", re.findall(r'<li><a href="([^"]+)"', nav) == ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"] and '<a href="agency.html" aria-current="page">' in nav)
    old = AK.read(os.path.join(REN, "agency-all.html"))
    check("a. the tab before it is whole and leads back", 'class="hs-back" href="agency.html"' in old and 'id="ab-deck"' in old and 'id="samples"' in old and "intro.js" not in old)
    gone = [h for h in re.findall(r'<a\b[^>]*href="([^"#]+)', html) if not os.path.exists(os.path.join(REN, h))]
    check("a. every link on the page opens a file that is there", not gone, gone)
    px = [float(x) for x in re.findall(r"font(?:-size)?:[^;}]*?([\d.]+)px", css)]
    check("a. no text under 14 px", min(px) >= 14, sorted(set(px))[:3])


HARNESS = r"""
import * as C from './core.mjs'; import fs from 'node:fs';
const cfg = JSON.parse(fs.readFileSync('cfg.json')), o = {}, T = (s) => Date.parse(s), NOW = T('2026-12-29T16:00:00Z');   // Tuesday 11 am
const bot = { kind: 'agency-bot', queue: [{ id: 'a1', name: 'Alpha Air', town: 'Frederick', trade: 'HVAC', site: 'none', score: 9 }, { id: 'r1', name: 'Roof', trade: 'roofing', score: 99 }, { id: 'b1', name: 'Beta Heating', town: 'Urbana', trade: 'HVAC', site: 'down', score: 12 },
  { id: '<x>', name: 'Bad', trade: 'HVAC' }, { id: 'c1', name: '', trade: 'HVAC' }, null, { id: 'd1', name: 'Delta <b>Cooling</b>', trade: 'HVAC', site: 'weird', score: 3 }], top: [{ id: 'a1', name: 'Twice', trade: 'HVAC' }] };
const S = C.fromBot(bot, cfg); o.shops = S.map((s) => s.id + '|' + s.name + '|' + s.site); o.junk = [C.fromBot(null, cfg), C.fromBot('x', cfg), C.fromBot({ kind: 'other', queue: [1] }, cfg)].map((x) => x.length);
const L = (...e) => ({ log: e.map(([id, k, t]) => ({ id, k, t: T(t) })) }), due = (st, m, now = NOW) => C.plan(S, st, m, now).due.map((s) => s.id + ':' + (s.st.stage || s.st.do));
o.fresh = due({}, {});
o.none_today = due(L(['b1', 'none', '2026-12-29T15:00:00Z']), {});
o.none_fri = [due(L(['b1', 'none', '2026-12-25T15:00:00Z']), {}, T('2026-12-28T16:00:00Z')), due(L(['b1', 'none', '2026-12-25T15:00:00Z']), {})];
o.third = due(L(['b1', 'none', '2026-12-21T15:00:00Z'], ['b1', 'none', '2026-12-23T15:00:00Z']), {});
o.order = due(L(['d1', 'show', '2026-12-29T15:00:00Z'], ['a1', 'later', '2026-12-28T15:00:00Z']), {});
o.sent = [due(L(['d1', 'sent', '2026-12-29T15:00:00Z']), {}), due(L(['d1', 'sent', '2026-12-25T15:00:00Z']), {})];
o.no = [due(L(['b1', 'no', '2026-12-01T15:00:00Z']), {}), due({}, { b1: { s: 'dnc' }, a1: { s: 'notinterested' } })];
o.other_app = due({}, { a1: { s: 'called', t: T('2026-12-28T15:00:00Z') }, d1: { s: 'interested', t: T('2026-12-28T15:00:00Z') } });
o.zero = C.numbers({}, NOW); o.nums = C.numbers(L(['a1', 'none', '2026-12-29T15:00:00Z'], ['a1', 'none', '2026-12-25T15:00:00Z'], ['b1', 'show', '2026-12-29T15:01:00Z'], ['b1', 'sent', '2026-12-29T15:02:00Z'], ['d1', 'no', '2026-12-30T03:00:00Z']), NOW);
o.late = C.numbers(L(['a1', 'none', '2026-12-30T04:30:00Z']), T('2026-12-30T04:40:00Z')).today + '/' + C.numbers(L(['a1', 'none', '2026-12-30T04:30:00Z']), T('2026-12-30T05:10:00Z')).today;   // his day ends at midnight in Maryland
o.logjunk = [C.parseLog('{bad').log.length, C.parseLog(null).log.length, C.parseLog({ log: [{ id: 'a', k: 'zz', t: 1 }, { id: '<', k: 'no', t: 1 }, { id: 'a', k: 'no', t: 'x' }, { id: 'a', k: 'no', t: 5 }] }).log.length];
const wx = (lo, hi, code) => C.weather({ current: { temperature_2m: 30.4, weather_code: code }, daily: { time: ['2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02'], temperature_2m_min: lo, temperature_2m_max: hi } }, cfg, NOW);
const cold = wx([20, 30, 25, 13.6, 18], [40, 40, 40, 40, 40], 73), hot = wx([60, 60, 60, 60, 60], [80, 84, 95.2, 90, 80], 0); o.wx = [cold.line, cold.snow, hot.line, wx([40, 40, 40, 40, 40], [50, 50, 50, 50, 50], 63).line, wx([40, 40, 40, 40, 40], [50, 50, 50, 50, 50], 63).rain, C.weather(null, cfg, NOW).line];
o.tonight = wx([5, 20, 25, 25, 25], [40, 40, 40, 40, 40], 0).line; o.months = { ...cfg, weather: null } && C.weather({}, { ...cfg, weather: null }, NOW).line;
o.why = [C.why(S[0], { stage: 'new' }, cold, cfg, '2026-12-29'), C.why(S[1], { stage: 'new' }, { line: '' }, cfg, '2026-12-29'), C.why(S[1], { do: 'show', since: '2026-12-29' }, cold, cfg, '2026-12-29'), C.why(S[1], { stage: 'again', since: '2026-12-25' }, cold, cfg, '2026-12-29'), C.why({ ...S[1], note: 'three trucks, no way to book' }, { stage: 'new' }, cold, cfg, '2026-12-29')];
o.words = ['new', 'ask', 'back'].map((stage) => C.opener(S[1], { stage }, cold, cfg, 'Sam')).concat([C.opener(S[1], { do: 'show' }, cold, cfg, ''), C.opener({ name: 'X', town: '', site: '' }, { stage: 'new' }, { line: '', say: '' }, cfg, '')]).map((w) => w.join(' '));
o.list = C.parseList('1. North Fake Air, Frederick, (301) 555-0142, no website\n- Second Fake, LLC, Urbana, 240-555-0199\n\n   \nThird Fake | Middletown | site is down\n12345\nNorth Fake Air, Frederick, 301.555.0142\n' + 'x'.repeat(400)).map((s) => [s.name, s.town, s.phone, s.site, s.note].join('|').slice(0, 90));
o.kept = C.cleanList(JSON.stringify({ v: 1, shops: C.parseList('North Fake Air, Frederick, (301) 555-0142, no website') })).length + '/' + C.cleanList('nope').length;
o.goal = [C.goal(cfg, { clients: 0 }, { mrr: 0 }), C.goal(cfg, { clients: 2 }, {}), C.goal(cfg, { clients: 0 }, { mrr: 6000 })].map((g) => [g.mrr, g.pct, g.more].join('/'));
console.log(JSON.stringify(o));
"""


def core():
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(os.path.join(REN, "agency-onecore.js"), os.path.join(t, "core.mjs"))
        shutil.copy(os.path.join(REN, "agency_one.json"), os.path.join(t, "cfg.json"))
        with open(os.path.join(t, "h.mjs"), "w", encoding="utf-8") as f:
            f.write(HARNESS)
        r = subprocess.run(["node", "h.mjs"], cwd=t, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        check("b. the core runs in node", False, r.stderr[-900:])
        return
    o = json.loads(r.stdout)
    m = CFG["offer"]["monthly"]
    check("b. only this trade's shops, best first, no junk, no double", o["shops"] == ["b1|Beta Heating|down", "a1|Alpha Air|none", "d1|Delta b Cooling /b|"] and o["junk"] == [0, 0, 0], o["shops"])
    check("b. a fresh list is called from the top", o["fresh"] == ["b1:new", "a1:new", "d1:new"], o["fresh"])
    check("b. no answer: out of the way, back after two working days, never a third call", o["none_today"] == ["a1:new", "d1:new"] and "b1:again" not in o["none_fri"][0] and o["none_fri"][1][-1] == "b1:again" and o["third"] == ["a1:new", "d1:new"], (o["none_today"], o["none_fri"], o["third"]))
    check("b. who wants to see it comes first, then the call back, then the new ones", o["order"] == ["d1:show", "a1:back", "b1:new"], o["order"])
    check("b. after he showed it: quiet for two working days, then ask for the yes, first in line", o["sent"][0] == ["b1:new", "a1:new"] and o["sent"][1][0] == "d1:ask", o["sent"])
    check("b. a no and a do-not-call are never shown again", o["no"] == [["a1:new", "d1:new"], ["d1:new"]], o["no"])
    check("b. marks from the other agency pages count", o["other_app"] == ["d1:show", "b1:new"], o["other_app"])
    check("b. 0 is 0", set(o["zero"].values()) == {0}, o["zero"])
    check("b. the numbers are counted from the log", o["nums"] == {"today": 3, "calls": 4, "talked": 2, "show": 1, "clients": 0} and o["late"] == "1/0" and o["logjunk"] == [0, 0, 1], (o["nums"], o["late"], o["logjunk"]))
    check("b. the weather, in his words and only when it matters", o["wx"] == ["It drops to 14\u00b0 Thursday night.", 1, "It hits 95\u00b0 on Thursday.", "", 1, ""] and o["tonight"] == "It drops to 20\u00b0 tonight.", (o["wx"], o["tonight"]))
    check("b. the reason is two facts at most, and never empty", o["why"][0].startswith("It drops to 14\u00b0 Thursday night, and ") and all(w and w[0].isupper() and w.endswith(".") and "undefined" not in w and "{" not in w for w in o["why"]) and o["why"][4].startswith("Three trucks, no way to book."), o["why"])
    check("b. what he says has no blank in it and says it is a sales call", all("{" not in w and "undefined" not in w and "  " not in w for w in o["words"]) and "sales call" in o["words"][0] and "[your name]" in o["words"][4] and "Sam" in o["words"][0], o["words"])
    check("b. his own list: name, town, phone, what he noticed; junk lines and doubles left out", o["list"][:3] == ["North Fake Air|Frederick|3015550142|none|no website", "Second Fake, LLC|Urbana|2405550199||", "Third Fake|Middletown||down|site is down"] and len(o["list"]) == 4 and o["kept"] == "1/0", o["list"])
    check("b. the money is plain arithmetic", o["goal"] == [f"0/0/{-(-5000 // m)}", f"{2 * m}/{round(2 * m / 50)}/{-(-(5000 - 2 * m) // m)}", "6000/100/0"], o["goal"])


def browser():
    """tests/test_agency_one.cjs (Node's Playwright: it is on the cloud machines as it is) prints the same [PASS] / [FAIL] lines"""
    r = subprocess.run(["node", os.path.join(AK.ROOT, "tests", "test_agency_one.cjs")], capture_output=True, text=True, encoding="utf-8", timeout=600)
    rows = re.findall(r"^\[(PASS|FAIL)\] (.*)$", r.stdout, re.M)
    for ok, name in rows:
        check(name, ok == "PASS")
    check("c. the browser part ran to its end", r.returncode in (0, 1) and "DONE" in r.stdout and len(rows) > 40, (len(rows), r.stderr[-600:]))


if __name__ == "__main__":
    static()
    core()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
