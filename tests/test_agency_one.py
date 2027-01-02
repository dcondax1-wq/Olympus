"""The Agency tab, one trade and one job (night 12-28, owner: "stick with one thing that's gonna work"): renaissance/agency.html +
agency-one.js / agency-onecore.js / agency-roof.js / agency-one.css + agency_one.json. The trade is roofers. The tab before it lives on as agency-all.html.

    python -X utf8 -m tests.test_agency_one            (about 1 minute; no network)
    python -X utf8 -m tests.test_agency_one --static   (parts a and b only)

a. static: one trade in one file, prices = the price book, nothing on the page writes markup, calls, texts, emails or sends; the quiet door,
   the theme button and the six tabs are there, no intro; no text under 14 px
b. node, agency-onecore.js: who is next and in what order, three tries and never a fourth, "no" and "do not call" always win, real numbers only
   (0 is 0), one shingle a call, the weather sentence, the pasted list and the bot's private call sheet, the money
c. browser 390 and 1440, dark and light: the first screen holds the shop, the reason, the button and the roof; swipe, arrows, call sheet, log,
   undo, the visit, do not call, own list, private sheet; no page errors, nothing wider than the screen, no weather / no file / no WebGL / reduced motion all work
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
    html, js, core, roof, css = (AK.read(os.path.join(REN, f)) for f in ("agency.html", "agency-one.js", "agency-onecore.js", "agency-roof.js", "agency-one.css"))
    roof += AK.read(os.path.join(REN, "agency-life.js"))      # what moves by itself in the picture of the house
    book = {p["id"]: p for p in json.loads(AK.read(os.path.join(AK.ROOT, "agency/pricebook.json")))["packages"]}
    o = CFG["offer"]
    b = book[o["package"]]
    check("a. the price is the price book's", (o["setup"], o["monthly"], o["min_months"]) == (b["setup"], b["monthly"], b["min_months"]), o)
    says = json.dumps(CFG)
    check("a. no price is typed into the words: they come from the offer (only the price of a roof is a figure from outside)", set(re.findall(r"\$[\d,]+", says)) == {"$14,000"}, re.findall(r"\$[\d,]+", says))
    kit = json.loads(AK.read(os.path.join(AK.ROOT, "agency", "roofing_kit.json")))
    plain = lambda t: re.sub(r"[^a-z0-9$]+", " ", t.replace(" with {agency}", "").replace("{area}", CFG["area"]["town"]).lower()).strip()
    mine = {k: plain(" ".join([CFG["say"]["hello"], CFG["say"]["fact"][k], CFG["say"]["look"]])) for k in ("none", "down", "weak")}
    check("a. the words, the price and the three tries are the sales kit's (agency/roofing_kit.json; the agency name stays out until he picks one)", mine == {x["id"]: plain(x["say"]) for x in kit["openers"]}
          and [kit["offer"][k] for k in ("setup", "monthly", "min_months")] == [o["setup"], o["monthly"], o["min_months"]] and kit["rules"]["try_days"] == CFG["try_days"] and kit["rules"]["per_day"] == CFG["day_goal"]
          and [f["say"] for f in next(x for x in kit["openers"] if x["id"] == "weak")["facts"]] == [f["say"] for f in CFG["facts"]], (mine, kit["openers"]))
    ours = "".join(AK.read(os.path.join(REN, n)) for n in ("agency.html", "agency_one.json", "agency-one.js", "agency-onecore.js", "agency-roof.js", "agency-life.js"))
    check("a. where he is stays rough: a town for the maps and one decimal for the forecast (whole degrees put it 36 miles off), no key called home or place, no exact spot in any file of the page", set(CFG["area"]) == {"town", "lat", "lon"} and all(round(CFG["area"][k], 1) == CFG["area"][k] for k in ("lat", "lon"))
          and not {"home", "place"} & set(CFG) and "{home}" not in says and not re.search(r"\b39\.[2-6]\d|\b77\.[2-6]\d|\b(?:his|my|your) (?:home|house|address|street)\b", ours, re.I), CFG["area"])
    check("a. the picture never moves with the page's scrolling or the phone's tilt (owner 2027-01-01)", not re.search(r"""addEventListener\(\s*['"](?:scroll|deviceorientation|devicemotion)['"]|onscroll|scrollY|pageYOffset""", js + roof), re.findall(r".{0,40}scrollY.{0,40}", js + roof))
    check("a. nothing a roofer may not promise is in the words", not re.search(r"free roof|deductible|insurance claim|guarantee|#1|number one|our clients|other clients", says, re.I))
    check("a. the trade file holds no phone, email or street", not re.search(r"\d{3}[-. ]\d{4}|@|\b\d+ [A-Z]\w+ (St|Street|Ave|Rd|Road)\b", says))
    check("a. the sample, its pictures and its films are there", all(os.path.isfile(os.path.join(AK.WEB, "agency/demos", p)) for p in
          (CFG["sample"]["id"] + "/index.html", *(f"cards/{CFG['sample']['id']}-{w}.{x}" for w in ("phone", "wide") for x in ("webp", "mp4")))) and f'data-show="{CFG["sample"]["id"]}"' in html)
    film = {(w, l): [os.path.getsize(os.path.join(REN, "roof", f"{w}-{l}-{k}.webp")) for k in ("back", "bare", "felt", "full", "lit")] for w in ("phone", "wide") for l in ("eve", "day")}
    check("a. the film of the house: five pictures for each screen and light, a phone's first view under 260 KB, a computer's under 520 KB", all(sum(v[:4]) < (260_000 if k[0] == "phone" else 520_000) for k, v in film.items()) and "'./roof/'" in roof, {"/".join(k): sum(v[:4]) // 1024 for k, v in film.items()})
    blur = re.findall(r"--blur: url\(data:image/webp;base64,([A-Za-z0-9+/=]+)\)", css)
    check("a. the first blink: four tiny blurred copies of the house, under 2 KB together, so nothing pops in on a slow phone", len(blur) == 4 and sum(map(len, blur)) < 2000, [len(b) for b in blur])
    cr = json.loads(AK.read(os.path.join(REN, "roof", "credits.json")))
    check("a. the pictures are our own renders, every borrowed part is free and named", "rendered by us" in cr["made"] and all(x["license"] == "CC0" and x["source"].startswith("https://polyhaven.com/") for x in cr["free_parts"]))
    check("a. the stills for a phone that cannot draw: bare and finished, dark and light, phone and computer, under 60 KB each", all(0 < os.path.getsize(os.path.join(REN, "roof", f"{a}-{b}{c}.webp")) < 60_000 and f"roof/{a}-{b}{c}.webp" in css for a in ("bare", "home") for b in ("dark", "light") for c in ("", "-wide")))
    check("a. no script writes markup", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + core + roof))
    hosts = set(re.findall(r"https?://([\w.-]+)", js + core + roof))
    check("a. two outside addresses only: the weather, and the search he taps himself", hosts == {"api.open-meteo.com", "www.google.com"}, hosts)
    check("a. it never sends: no POST, mailto, sms, beacon or window.open", not re.search(r"method:|mailto:|sms:|sendBeacon|XMLHttpRequest|WebSocket|window\.open", js))
    check("a. the core is pure", not re.search(r"\bdocument\.|\bwindow\.|fetch\(|localStorage|setTimeout|https?://", core))
    check("a. one door to everything else, the list, the theme button, no intro (parked by the owner 12-28)", 'href="agency-all.html"' in html and "data-theme-slot" in html and 'intro' not in re.sub(r'<!--.*?-->', '', html, flags=re.S) and html.count("agency-all.html\"><b>") == 1)
    nav = html[html.index('<nav class="tabbar"'):]
    check("a. six tabs, Agency lit", re.findall(r'<li><a href="([^"]+)"', nav) == ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"] and '<a href="agency.html" aria-current="page">' in nav)
    old = AK.read(os.path.join(REN, "agency-all.html"))
    check("a. the tab before it is whole and leads back", 'class="hs-back" href="agency.html"' in old and 'id="ab-deck"' in old and 'id="samples"' in old and "intro.js" not in old)
    gone = [h for h in re.findall(r'<a\b[^>]*href="([^"#]+)', html) if not os.path.exists(os.path.join(REN, h.split("?")[0]))]
    check("a. every link on the page opens a file that is there", not gone, gone)
    m, top = CFG["mail"], html[html.index('id="a1-hero"'):html.index('id="a1-sample"') if 'id="a1-sample"' in html else html.index('class="a1-sample"')]
    check("a. the first screen is the emails (12-30: he does not dial strangers): the count is a number in the file, never typed into the page", isinstance(m["written"], int) and m["written"] >= 0 and not re.search(r"\b(?:one|two|three|four|five|\d+) emails?\b", re.sub(r"<!--.*?-->", "", html, flags=re.S) + js, re.I) and 'data-mode="mail"' in html and "Your emails are written" in top)
    check("a. it says what they wait for, and that nobody gets one before he presses send", len(m["needs"]) == 3 and "PO box" in m["line"] and "until you press send" in top)
    check("a. every sentence for JARVIS leaves without a referrer, so it waits in the line for his own tap", all(x.endswith(" ") for x in (m["start"]["ask"], *(n["ask"] for n in m["needs"]))) and 'rel="noreferrer"' in top and "a.rel = 'noreferrer'" in js)
    check("a. the calls are one quiet row, still there", html.count("Calls, if you ever want them") == 1 and 'id="a1-file-in"' in html and "'#calls'" in js)
    px = [float(x) for x in re.findall(r"font(?:-size)?:[^;}]*?([\d.]+)px", css)]
    check("a. no text under 14 px", min(px) >= 14, sorted(set(px))[:3])


HARNESS = r"""
import * as C from './core.mjs'; import fs from 'node:fs';
const cfg = JSON.parse(fs.readFileSync('cfg.json')), o = {}, T = (s) => Date.parse(s), NOW = T('2026-12-29T16:00:00Z'), DAY = '2026-12-29', TRY = cfg.try_days;   // Tuesday 11 am
const bot = { kind: 'agency-bot', queue: [{ id: 'a1', name: 'Alpha Roofing', town: 'Frederick', trade: 'Roofing', site: 'none', score: 9 }, { id: 'r1', name: 'Heat', trade: 'HVAC', score: 99 }, { id: 'b1', name: 'Beta Roofs', town: 'Urbana', trade: 'roofer', site: 'down', score: 20 },
  { id: '<x>', name: 'Bad', trade: 'roofing' }, { id: 'c1', name: '', trade: 'roofing' }, null, { id: 'd1', name: 'Delta <b>Roofs</b>', trade: 'roofing', site: 'weird', score: 3 }], top: [{ id: 'a1', name: 'Twice', trade: 'roofing' }] };
const S = C.fromBot(bot, cfg); o.shops = S.map((s) => s.id + '|' + s.name + '|' + s.site); o.junk = [C.fromBot(null, cfg), C.fromBot('x', cfg), C.fromBot({ kind: 'other', queue: [1] }, cfg)].map((x) => x.length);
o.hidden = [C.hidden({ name: 'A roofer in Urbana (name on your private sheet)' }), C.hidden(S[0])];
const L = (...e) => ({ log: e.map(([id, k, t, d]) => ({ id, k, t: T(t), d })) }), due = (st, m, now = NOW) => C.plan(S, st, m, now, TRY).due.map((s) => s.id + ':' + (s.st.stage || s.st.do)), word = (st, now = NOW) => C.plan(S, st, {}, now, TRY).all.find((s) => s.id === 'b1').st.word;
o.fresh = due({}, {});
o.none = [due(L(['b1', 'none', '2026-12-29T15:00:00Z']), {}), due(L(['b1', 'none', '2026-12-26T15:00:00Z']), {}, T('2026-12-28T16:00:00Z')), due(L(['b1', 'none', '2026-12-26T15:00:00Z']), {})];
o.tries = [word(L(['b1', 'none', '2026-12-21T15:00:00Z'], ['b1', 'none', '2026-12-24T15:00:00Z'])), word(L(['b1', 'none', '2026-12-21T15:00:00Z'], ['b1', 'none', '2026-12-24T15:00:00Z'], ['b1', 'none', '2026-12-28T15:00:00Z'])), word(L(['b1', 'none', '2026-12-29T15:00:00Z']))];
o.order = due(L(['d1', 'show', '2026-12-29T15:00:00Z'], ['a1', 'later', '2026-12-28T15:00:00Z']), {});
o.play = C.plan(S, L(['d1', 'later', '2026-12-28T15:00:00Z'], ['b1', 'visit', '2026-12-28T15:01:00Z', '2026-12-31'], ['a1', 'none', '2026-12-29T15:00:00Z']), {}, NOW, TRY).play.map((s) => s.id + ':' + s.st.word);
const S2 = C.parseList('Beta Roofs, Urbana, (301) 555-0142\nNew Fake, Frederick'), car = (st, m = {}) => C.carry(S2, st, m, NOW, TRY).map((s) => [s.id.replace(/^own-/, ''), s.name, s.phone, C.standing(s, st.log, m[s.id], NOW, TRY).word].join('|'));
const LN = (...e) => ({ log: e.map(([id, n, w, k, t, d]) => ({ id, n, w, k, t: T(t), d })) });
o.carry = [car(LN()), car(LN(['b1', 'BETA roofs', 'Urbana', 'later', '2026-12-29T15:00:00Z'], ['z1', 'Zeta Fake', 'Urbana', 'visit', '2026-12-29T15:00:00Z', '2026-12-30'], ['y1', 'Gone Fake', '', 'no', '2026-12-28T15:00:00Z']), { z1: { s: 'interested', p: '+12405550199' } }),
  car(LN(), { b1: { s: 'dnc', n: 'Beta Roofs' }, q1: { s: 'called', n: 'Other Page Fake' } }), car(LN(['b1', 'Beta Roofs', 'Hagerstown', 'none', '2026-12-29T15:00:00Z'])).length];
const year = LN(...Array.from({ length: 4000 }, (_, i) => ['m' + i % 1500, 'M', '', 'none', new Date(T('2026-01-02T15:00:00Z') + i * 71e5).toISOString()])), t0 = performance.now(); for (let i = 0; i < 6; i++) { C.numbers(year, NOW); C.roof(year, NOW, 200); } C.carry(S, year, {}, NOW, TRY); o.year = Math.round(performance.now() - t0);
o.visit = [word(L(['b1', 'show', '2026-12-29T15:00:00Z'], ['b1', 'visit', '2026-12-29T15:01:00Z', '2026-12-30'])), due(L(['b1', 'visit', '2026-12-28T15:01:00Z', '2026-12-29']), {})[0], due(L(['b1', 'visit', '2026-12-28T15:01:00Z', 'junk']), {})[0]];
o.back = [word(L(['b1', 'later', '2026-12-29T15:00:00Z'])), word({ log: C.setDay(L(['b1', 'later', '2026-12-29T15:00:00Z']), 'b1', 'later', '2027-03-01').log }), due({ log: C.setDay(L(['b1', 'later', '2026-12-28T15:00:00Z']), 'b1', 'later', '2026-12-29').log }, {})[0], C.numbers(C.setDay(L(['b1', 'later', '2026-12-29T15:00:00Z']), 'b1', 'later', '2027-03-01'), NOW).calls, C.setDay(L(['b1', 'no', '2026-12-29T15:00:00Z']), 'b1', 'later', '2027-03-01').log[0].d || ''];
o.sent = [due(L(['d1', 'sent', '2026-12-29T15:00:00Z']), {}), due(L(['d1', 'sent', '2026-12-24T15:00:00Z']), {})];
o.no = [due(L(['b1', 'no', '2026-12-01T15:00:00Z']), {}), due({}, { b1: { s: 'dnc' }, a1: { s: 'notinterested' } })];
o.other_app = due({}, { a1: { s: 'called', t: T('2026-12-28T15:00:00Z') }, d1: { s: 'interested', t: T('2026-12-28T15:00:00Z') } });
o.zero = C.numbers({}, NOW); o.nums = C.numbers(L(['a1', 'none', '2026-12-29T15:00:00Z'], ['a1', 'none', '2026-12-25T15:00:00Z'], ['b1', 'show', '2026-12-29T15:01:00Z'], ['b1', 'visit', '2026-12-29T15:02:00Z', '2026-12-29'], ['b1', 'sent', '2026-12-29T15:03:00Z'], ['d1', 'no', '2026-12-30T03:00:00Z']), NOW);
o.late = C.numbers(L(['a1', 'none', '2026-12-30T04:30:00Z']), T('2026-12-30T04:40:00Z')).today + '/' + C.numbers(L(['a1', 'none', '2026-12-30T04:30:00Z']), T('2026-12-30T05:10:00Z')).today;   // his day ends at midnight in Maryland
const many = (n, t = '2026-12-20T15:00:00Z') => Array.from({ length: n }, (_, i) => ['m' + i, 'none', new Date(T(t) + i * 1000).toISOString()]), R = (...e) => { const r = C.roof(L(...e), NOW, 200); return [r.n, r.n0, +r.full].join('/'); };
o.roof = [R(), R(...many(3), ['a1', 'none', '2026-12-29T15:00:00Z']), R(...many(200)), R(...many(201)), R(...many(9), ['a1', 'yes', '2026-12-29T15:00:00Z']), R(...many(9), ['a1', 'yes', '2026-12-28T15:00:00Z'], ['b1', 'none', '2026-12-29T15:00:00Z'])];
o.lit = [C.roof(L(['a1', 'none', '2026-12-28T15:00:00Z'], ['b1', 'show', '2026-12-29T15:01:00Z'], ['b1', 'visit', '2026-12-29T15:02:00Z', '2026-12-30'], ['d1', 'no', '2026-12-29T15:03:00Z']), NOW, 200).lit.join(), C.roof({}, NOW, 200).lit.length];
o.logjunk = [C.parseLog('{bad').log.length, C.parseLog(null).log.length, C.parseLog({ log: [{ id: 'a', k: 'zz', t: 1 }, { id: '<', k: 'no', t: 1 }, { id: 'a', k: 'no', t: 'x' }, { id: 'a', k: 'no', t: 5 }] }).log.length];
const wx = (gust, rain, snow, code) => C.weather({ current: { weather_code: code }, daily: { time: ['2026-12-27', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31'], wind_gusts_10m_max: gust, precipitation_sum: rain, snowfall_sum: snow } }, cfg, NOW), z = [0, 0, 0, 0, 0];
o.wx = [wx(z, z, z, 63), wx(z, z, z, 73), wx([20, 51.6, 60, 10, 10], z, z, 1), wx([10, 10, 10, 10, 48], z, z, 1), wx(z, [0, 0, 0, .6, 0], z, 1), wx(z, z, [0, 0, 0, 0, 3], 1), wx([44, 44, 44, 44, 44], [1, 1, .1, .1, .1], z, 1)].map((w) => w.line); o.sky = [wx(z, z, z, 63), wx(z, z, z, 73), wx(z, z, z, 2)].map((w) => w.rain + '' + w.snow).join();
o.nowx = [C.weather({}, cfg, NOW).line, C.weather(null, { ...cfg, weather: null }, NOW).line];
const dry = { line: '' }; o.why = [C.why(S[0], { stage: 'new' }, dry, cfg, DAY), C.why(S[1], { stage: 'new' }, wx(z, z, z, 63), cfg, DAY), C.why(S[1], { stage: 'new' }, dry, cfg, '2026-07-01'), ...['book', 'visit', 'ask', 'back'].map((stage) => C.why(S[1], { stage, since: DAY }, dry, cfg, DAY)), C.why(S[1], { stage: 'again', since: '2026-12-25', n: 2, of: 3 }, dry, cfg, DAY), C.why({ site: '', note: 'saw a tarp on their van' }, {}, dry, cfg, DAY)];
const v = C.blanks(cfg, 'Sam', DAY); o.words = ['new', 'book', 'visit', 'ask', 'back', 'again'].map((stage) => C.opener(S[1], { stage }, cfg, v)).concat([C.opener({ site: '' }, {}, cfg, C.blanks(cfg, '', DAY)), C.opener({ site: 'weak' }, {}, cfg, C.blanks(cfg, 'Sam', DAY, cfg.facts[0].say)), cfg.back_at.map((b) => C.fill(b.you, v)), [C.fill(cfg.offer.why, v)]]).map((w) => w.join(' '));
o.friday = C.blanks(cfg, '', '2026-12-31').visit;      // the day after New Year's Eve is a holiday, then the weekend
o.list = C.parseList('1. North Fake Roofing, Frederick, (301) 555-0142, no website\n- Second Fake, LLC, Urbana, 240-555-0199\n\n   \nThird Fake | Middletown | site is down\n12345\nNorth Fake Roofing, Frederick, 301.555.0142\n' + 'x'.repeat(400)).map((s) => [s.name, s.town, s.phone, s.site, s.note].join('|'));
const card = (n, m, t) => `<article><h2>${n}</h2><p class=m>${m}</p><a class=btn2 href="https://www.google.com/maps/search/?api=1&amp;query=x">1. Look on Google Maps</a><a class=btn href="tel:+1${t}">2. Call</a><details><pre>say</pre></details></article>`;
const sheet = '<html><body><h1>Today</h1>' + card('Fake &amp; Sons Roofing', 'Urbana \u00b7 8 miles \u00b7 no website found', '3015550142') + card('O&#x27;Fake <b>Roofs</b>', 'Frederick &middot; in town &middot; their website does not open', '2405550199') + card('No Phone', 'Urbana \u00b7 3 miles \u00b7 weak website', '12') + '</body></html>', copied = 'Roofers, nearest first (2)\nFake & Sons Roofing\nUrbana \u00b7 8 miles \u00b7 weak website\n1. Look on Google Maps\nTheir website\n2. Call (301) 555-0142\nWhat to say\nOther Fake\nFrederick \u00b7 in town \u00b7 no website found\n1. Look on Google Maps\n2. Call (240) 555-0199';
o.sheet = [sheet, copied].map((t) => C.parseList(t).map((s) => [s.name, s.town, s.miles, s.phone, s.site].join('|'))); const row = 'Fake & Sons, Roofing | Urbana | (301) 555-0142 | 8 miles | no website found\nO\'Fake Roofs | Frederick | (240) 555-0199 | in town | their website does not open | https://fake.example/\nWeak Fake | Maryland | (301) 555-0111 | 12 miles | weak website | https://weak.example/a\n', show = (t) => C.parseList(t).map((s) => [s.name, s.town, s.miles, s.phone, s.site, s.note, s.web].join('|'));
o.twin = [show(row), show('Here are your 3 roofers for today:\n```\n' + row + '```\nWant me to add more?'), show('| Name | Town | Phone | Far | Why |\n|---|---|---|---|---|\n' + row.trim().split('\n').map((l) => '| **' + l.replace(' |', '** |') + ' |').join('\n')), show('New Fake, Frederick\nOther Fake, Urbana, MD, 301-555-0123, saw a tarp')]; o.same = C.parseList(row)[0].id === C.parseList(card('Fake &amp; Sons, Roofing', 'Urbana \u00b7 8 miles \u00b7 no website found', '3015550142'))[0].id;
o.bot = C.parseList(fs.readFileSync('twin.txt', 'utf8')).map((s) => [s.name, s.town, s.miles, s.phone, s.site, s.note, s.web].join('|'));
o.nosheet = [C.parseList('<html><body><p>Some other file, 1</p></body></html>').length, C.parseList('').length];
o.web = ['https://fake.example/a?b=1', 'javascript:alert(1)', 'http://u:p@fake.example/', 'fake', 'data:text/html,x'].map((u) => C.parseList(sheet.replace('2. Call', 'x</a><a class=btn2 href="' + u + '" rel=x>Their website'))[0].web + '|' + C.cleanList({ shops: [{ id: 'a', name: 'Fake', web: u }] })[0].web);
o.kept = C.cleanList(JSON.stringify({ v: 1, shops: C.parseList(sheet) })).map((s) => C.where(s)).join('/') + '/' + C.cleanList('nope').length;
o.goal = [C.goal(cfg, { clients: 0 }, { mrr: 0 }), C.goal(cfg, { clients: 2 }, {}), C.goal(cfg, { clients: 0 }, { mrr: 6000 })].map((g) => [g.mrr, g.pct, g.more].join('/'));
console.log(JSON.stringify(o));
"""


def core():
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(os.path.join(REN, "agency-onecore.js"), os.path.join(t, "core.mjs"))
        shutil.copy(os.path.join(REN, "agency_one.json"), os.path.join(t, "cfg.json"))
        from agency import focus as F
        with open(os.path.join(t, "twin.txt"), "w", encoding="utf-8") as f:
            f.write(F.sheet_text([{"name": "Fake | Sons,  Roofing", "town": "Urbana", "phone": "(301) 555-0142", "miles": 8.4, "site": "none", "website": ""}, {"name": "O'Fake Roofs", "town": "", "phone": "(240) 555-0199", "miles": .4, "site": "weak", "website": "https://fake.example/a"}]))
        with open(os.path.join(t, "h.mjs"), "w", encoding="utf-8") as f:
            f.write(HARNESS)
        r = subprocess.run(["node", "h.mjs"], cwd=t, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        check("b. the core runs in node", False, r.stderr[-900:])
        return
    o = json.loads(r.stdout)
    m, off = CFG["offer"]["monthly"], CFG["offer"]
    check("b. only this trade's shops, best first, no junk, no double", o["shops"] == ["b1|Beta Roofs|down", "a1|Alpha Roofing|none", "d1|Delta b Roofs /b|"] and o["junk"] == [0, 0, 0], o["shops"])
    check("b. 'name on your private sheet' is a count, not a shop", o["hidden"] == [True, False], o["hidden"])
    check("b. a fresh list is called from the top", o["fresh"] == ["b1:new", "a1:new", "d1:new"], o["fresh"])
    check("b. no answer: out of the way, back on day 3 (never on a weekend)", o["none"][0] == o["none"][1] == ["a1:new", "d1:new"] and o["none"][2][-1] == "b1:again", o["none"])
    check("b. the third try is the last one", o["tries"] == ["Try 3 of 3", "Three tries, no answer", "Try again Monday"], o["tries"])
    check("b. who wants to see it comes first, then the call back, then the new ones", o["order"] == ["d1:book", "a1:back", "b1:new"], o["order"])
    check("b. a visit waits for its day and is first in line on it", o["visit"] == ["Visit tomorrow", "b1:visit", "b1:visit"], o["visit"])
    check("b. a new call sheet keeps who he already tried or promised, with their number; a no stays a no under another id; a namesake in another town is another shop", o["carry"][0] == ["betaroofs3015550142|Beta Roofs|3015550142|Not called yet", "newfakefrederick|New Fake||Not called yet"] and o["carry"][1] == ["b1|Beta Roofs|3015550142|Call back tomorrow", "newfakefrederick|New Fake||Not called yet", "z1|Zeta Fake|2405550199|Visit tomorrow"] and o["carry"][2][0] == "b1|Beta Roofs|3015550142|Said no" and len(o["carry"][2]) == 2 and o["carry"][3] == 3, o["carry"])
    check("b. a year of calls (4,000) is still quick to count", o["year"] < 1500, o["year"])
    check("b. who he is talking to: call-backs and visits only, the nearest day first", o["play"] == ["d1:Call back", "b1:Visit Thursday"], o["play"])
    check("b. a call back waits for the day they asked for, tomorrow if they named none, and is still one call", o["back"] == ["Call back tomorrow", "Call back Mar 1", "b1:back", 1, ""], o["back"])
    check("b. after he showed it: quiet for two working days, then ask for the yes, first in line", o["sent"][0] == ["b1:new", "a1:new"] and o["sent"][1][0] == "d1:ask", o["sent"])
    check("b. a no and a do-not-call are never shown again", o["no"] == [["a1:new", "d1:new"], ["d1:new"]], o["no"])
    check("b. marks from the other agency pages count", o["other_app"] == ["d1:book", "b1:new"], o["other_app"])
    check("b. 0 is 0", set(o["zero"].values()) == {0}, o["zero"])
    check("b. the numbers are counted from the log", o["nums"] == {"today": 3, "calls": 4, "talked": 2, "show": 1, "clients": 0} and o["late"] == "1/0" and o["logjunk"] == [0, 0, 1], (o["nums"], o["late"], o["logjunk"]))
    check("b. the roof: a shingle a call, 200 reach the ridge, then the next roof; a client finishes it", o["roof"] == ["0/0/0", "4/3/0", "200/200/1", "1/1/0", "200/200/1", "1/0/0"], o["roof"])
    check("b. the calls that said \"show me\" are the lit shingles", o["lit"] == ["1", 0], o["lit"])
    check("b. no wind speed on the page: the forecast service said 62 mph on 12-28 where the airport measured about 37", "mph" not in json.dumps(CFG))
    check("b. the weather, only when it matters to a roofer", [w[:22] for w in o["wx"]] == ["It's raining, so they ", "It's snowing, so they ", "It was windy yesterday", "Strong wind is forecas", "Rain tomorrow, so they", "Snow on Thursday, so t", ""] and o["sky"] == "10,01,00" and o["nowx"] == ["", ""], (o["wx"], o["sky"], o["nowx"]))
    check("b. the reason is two facts at most, and never empty", o["why"][0] == "Their website does not open. Winter is slow for roofers, so they have time to talk." and "raining" in o["why"][1] and "leaks" in o["why"][2] and "try 2 of 3" in o["why"][7] and o["why"][8].startswith("Saw a tarp on their van. ") and all(w and w[0].isupper() and w.endswith(".") and "undefined" not in w and "{" not in w and "  " not in w for w in o["why"]), o["why"])
    check("b. what he says has no blank in it and says it is a sales call", all("{" not in w and "undefined" not in w and "  " not in w for w in o["words"]) and "sales call" in o["words"][0] and "[your name]" in o["words"][6] and "Sam" in o["words"][0] and "too small to read" in o["words"][7], o["words"])
    need = {f"${off['setup']}", f"${off['setup'] // 2}", f"${m}", f"${off['setup'] + off['min_months'] * m:,}", f"${off['setup'] + 12 * m:,}", "$14,000"}
    check("b. every price he says is the offer's arithmetic", set(re.findall(r"\$[\d,]*\d", " ".join(o["words"]))) == need, re.findall(r"\$[\d,]*\d", " ".join(o["words"])))
    check("b. nobody is visited on a holiday or a weekend", o["friday"] == "Monday", o["friday"])
    check("b. his own list: name, town, phone, what he noticed; junk lines and doubles left out", o["list"][:3] == ["North Fake Roofing|Frederick|3015550142|none|no website", "Second Fake, LLC|Urbana|2405550199||", "Third Fake|Middletown||down|site is down"] and len(o["list"]) == 4, o["list"])
    rows = ["Fake & Sons, Roofing|Urbana|8|3015550142|none||", "O'Fake Roofs|Frederick|1|2405550199|down||https://fake.example/", "Weak Fake|Maryland|12|3015550111|weak||https://weak.example/a"]
    check("b. the plain-text twin (today.txt) is read the same: bare, copied with the talk around it, or as a chat table; a comma list with a state in it too", o["twin"][:3] == [rows] * 3 and o["twin"][3] == ["New Fake|Frederick|||||", "Other Fake|Urbana||3015550123||saw a tarp|"] and o["same"], o["twin"])
    check("b. what the bot writes into today.txt is what the page reads: name, town, miles, number, what is wrong, their website", o["bot"] == ["Fake Sons, Roofing|Urbana|8|3015550142|none||", "O'Fake Roofs|Maryland|1|2405550199|weak||https://fake.example/a"], o["bot"])
    check("b. the bot's private call sheet is read, as the file or copied off the screen", o["sheet"] == [["Fake & Sons Roofing|Urbana|8|3015550142|none", "O'Fake Roofs|Frederick|1|2405550199|down"], ["Fake & Sons Roofing|Urbana|8|3015550142|weak", "Other Fake|Frederick|1|2405550199|none"]] and o["nosheet"] == [0, 0] and o["kept"] == "Urbana, 8 miles/Frederick/0", (o["sheet"], o["nosheet"], o["kept"]))
    check("b. a shop's website is a plain web address or nothing", o["web"] == ["https://fake.example/a?b=1|https://fake.example/a?b=1", "|", "|", "|", "|"], o["web"])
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
