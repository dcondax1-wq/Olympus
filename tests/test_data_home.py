"""The Data home screen (renaissance/data.html, h-data 2026-12-25): python -X utf8 -m tests.test_data_home [--static]
a. nq/threads.json = data/NQ_5m.csv (real sessions, newest last, no made-up tail); the page's parts are in order and nothing he could reach is gone
b. data-facts.js in node: the words for a day, the next release, what changed (first look, new session, nothing new, missing files)
c. a phone: the field draws, a sideways drag walks back, Newest day returns, a tap picks the thread under the finger, an up / down swipe
   scrolls the page, keys work; a second look compares with the first; without threads.json or WebGL the page still reads; taps, fit, errors
"""
import base64
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tools")]
import agora_kit as AK  # noqa: E402

check, REN = AK.check, os.path.join(ROOT, "tools", "web_public", "renaissance")
HUBS = "terrain vol calendar brain liquidity gamma twins scout earnings rates".split()


def read(*p):
    with open(os.path.join(REN, *p), encoding="utf-8") as fh:
        return fh.read()


def static():
    import threads_build as TB
    d = json.loads(read("..", "nq", "threads.json"))
    days = d["days"]
    check("a. threads.json is in step with data/NQ_5m.csv", d == json.loads(json.dumps(TB.build(TB.read_days()))))
    check("a. 100+ sessions, weekdays, each once, newest last", len(days) >= 100 and [s["d"] for s in days] == sorted({s["d"] for s in days}) and d["asof"] == days[-1]["d"])
    check("a. each thread is as long as its day (no made-up tail), prices make sense",
          all(len(base64.b64decode(s["t"])) == s["n"] <= d["bins"] and s["l"] <= min(s["o"], s["c"]) and s["h"] >= max(s["o"], s["c"]) and s["v"] > 0 for s in days))
    html, css = read("data.html"), read("data.css")
    order = [html.find(x) for x in ('id="dtView"', 'id="wlThree"', 'id="dtDoor"', 'id="dtNews"', 'id="dtNext"', 'id="dtBell"', 'id="dtNowF"', 'class="dt-hubs"', 'class="dt-room"', 'id="dtHero"', 'id="dtHold"', 'id="dtSources"')]
    check('a. the folds are shut and hold the rest', html.count('<details class="hs-fold') == 5 and '<details open' not in html)
    check("a. the page's order: hero, three to look at, the way to every hub, what changed, next, bell, numbers, hubs, room, graph, folds", -1 not in order and order == sorted(order), order)
    hrefs = set(re.findall(r'href="([^"#]+\.html)"', html))
    want = {f"hubs/{h}.html" for h in HUBS} | {"dataroom.html", "graph.html", "brainview.html", "more.html", "home.html"}
    check("a. every place he could reach is still a link", want <= hrefs, want - hrefs)
    check("a. a live fact slot on each hub tile", re.findall(r'data-fact="(\w+)"', html) == HUBS)
    check("a. text 13 px or larger", not [x for x in re.findall(r"font-size:\s*([\d.]+)px", css) if float(x) < 13])
    still = os.path.join(REN, "assets", "hs-data-still.webp")
    check("a. the first picture: there, under 250 KB, preloaded", os.path.getsize(still) < 250_000 and "assets/hs-data-still.webp" in html)


NODE = r"""
const M = await import(process.argv[1]), f = JSON.parse(process.argv[2]);
const now = { day: '2026-12-25', min: 600 }, was = M.sessionBefore(f), is = M.snapshot(f, now), copy = (o) => JSON.parse(JSON.stringify(o));
const flip = copy(f); flip.gamma.last.gex = -2;
console.log(JSON.stringify({ day: M.dayWords(f.threads.days[1], 0), old: M.dayWords(f.threads.days[0], 1), next: M.nextThing(f, now), later: M.nextThing(f, { day: '2026-12-30', min: 850 }), eve: M.nextThing(f, { day: '2027-01-07', min: 0 }), rows: M.numberRows([{ v: '±356 pts', k: '$712 per MNQ', when: 'one-day move, VXN Thu Dec 24' }, { v: 'Dec 30', k: 'FOMC minutes', when: 'Wed' }], { day: '2026-12-22', right: 9, calls: 12 }),
  first: M.changes(was, f, now), none: M.changes(is, f, now), flip: M.changes(is, flip, now), rel: M.changes(is, f, { day: '2026-12-31', min: 0 }), empty: [M.changes({}, {}, now), M.hubFacts({}, now), M.snapshot({}, now)], facts: M.hubFacts(f, now) }));
"""


def words():
    f = {"threads": {"days": [{"d": "2026-12-22", "o": 100, "h": 150, "l": 50, "c": 60, "top": 570, "end": 1020}, {"d": "2026-12-23", "o": 60, "h": 300, "l": 40, "c": 200, "top": 580, "end": 910}]},
         "terrain": {"expected": {"pts": 356.2}, "band": [{"pts": 417}], "latest": {"d": "2026-12-23", "range": 260}}, "gamma": {"last": {"gex": 5.1}, "rows": [["a", 6.2], ["b", 5.1]], "streak": {"days": 6}},
         "events": {"reactions": {"nfp": {"m60": 62}}, "events": [{"date": "2027-01-08", "time": "08:30", "impact": "high", "react": "nfp"}]}, "news": {"events": [{"date": "2026-12-30", "time": "14:00", "title": "FOMC minutes (Dec meeting)", "impact": "high"}, {"date": "2027-01-08", "time": "08:30", "title": "Jobs report", "impact": "high"}]}}
    r = subprocess.run(["node", "--input-type=module", "-e", NODE, "file://" + os.path.join(REN, "data-facts.js"), json.dumps(f)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("b. data-facts.js runs in node", False, r.stderr[-400:])
        return
    o = json.loads(r.stdout)
    check("b. the newest day: its range, its open to last, and that the last bar on file is 3:10 PM", o["day"]["line"] == "NQ rose 140 points." and o["day"]["sub"] == "From its open to 3:10 PM ET, the last bar on file. High to low: 260 points.", o["day"])
    check("b. an older day: the result first, the range second", o["old"]["line"] == "NQ fell 40 points." and re.match(r"From open to close\. High to low: [\d,]+ points, busiest at 9:30 AM ET\.$", o["old"]["sub"]) and o["old"]["ago"] == "One session earlier", o["old"])
    check("b. next: the release in days; once its time has passed, the one after", o["next"]["b"] == "Fed minutes in 5 days" and o["next"]["soon"] is False and o["later"]["b"] == "Jobs report in 9 days", [o["next"], o["later"]])
    check("b. the day before: it says so, with the usual first hour in points and $ on one micro", o["eve"]["soon"] and o["eve"]["b"] == "Jobs report tomorrow" and "62 points, $124 on one micro" in o["eve"]["s"], o["eve"])
    check("b. NQ in numbers: plain titles, the forecast score, no second release", o["rows"] == [{"k": "Expected one-day move", "v": "±356 pts", "s": "$712 per MNQ, VXN Thu Dec 24"}, {"k": "Day forecasts right", "v": "9 of 12", "s": "Tue Dec 22. Up or down is never forecast"}], o["rows"])
    check("b. first look: against the session before, from the files", [x["id"] for x in o["first"]] == ["nq", "exp"] and o["first"][0]["em"] == "+140 pts" and o["first"][1]["em"] == "\u221215%", o["first"])
    check("b. nothing new: no line", o["none"] == [], o["none"])
    check("b. dealer gamma flips; a release passes", [x["id"] for x in o["flip"]] == ["gex"] and "Next up: Jobs report" == o["rel"][0]["b"], [o["flip"], o["rel"]])
    check("b. missing files say nothing at all", o["empty"] == [[], {}, {}], o["empty"])
    check("b. the clock tile names the release after the next one", o["facts"].get("calendar") == "Then Jobs report, Jan 8", o["facts"].get("calendar"))
    check("b. hub facts only where there is a number", set(o["facts"]) == {"terrain", "calendar", "gamma"}, o["facts"])


def phone():
    srv, origin = AK.serve()
    url, F = origin + "/renaissance/data.html?intro=0", "DATAPAGE.field()"
    try:
        with AK.browser() as br:
            ctx, p, errs, _s, off = AK.page(br, origin, w=402, h=874)
            p.goto(url)
            p.wait_for_function("window.DATAPAGE && DATAPAGE.ready() && DATAPAGE.field()", timeout=60000)
            p.wait_for_function(f"{F}.gl && {F}.draws() > 3 && {F}.at() < .05", timeout=60000)
            box = p.locator("#dtView").bounding_box()
            lit = p.evaluate("""() => { const v = document.querySelector('#dtView canvas'), c = document.createElement('canvas'); c.width = 100; c.height = 135; const x = c.getContext('2d');
                return new Promise((r) => requestAnimationFrame(() => { x.drawImage(v, 0, 0, 100, 135); const d = x.getImageData(0, 0, 100, 135).data; let n = 0; for (let i = 0; i < d.length; i += 4) n += d[i] + d[i + 1] + d[i + 2] > 90; r(n / 13500); })); }""")
            check("c. the field draws in WebGL and settles on the newest day", 0.08 < lit < 0.9, lit)
            say = p.evaluate("(() => { const s = document.querySelector('#dtSay').getBoundingClientRect(), n = document.querySelector('#wlThree').getBoundingClientRect(), a = document.querySelector('#wlThree a').getBoundingClientRect(); return [s.top, s.bottom, n.top, a.bottom, innerHeight]; })()")
            check("c. the words and the first thing worth a look are on the first screen, not on each other", say[1] <= say[2] and say[3] < say[4] - 60, say)
            check("c. the picture says what a thread is, and marks 9:30 AM at the crest", "How much NQ traded" in p.inner_text("#dtNow") and "9:30 AM" in p.inner_text(".dt-open930"))
            check("c. a file that stops early is called the newest on file, never the last session", p.inner_text("#dtDayTag").startswith("Newest on file: ") and "Last session" not in p.inner_text("body"))
            y = box["y"] + 180
            p.mouse.move(80, y); p.mouse.down()  # noqa: E702
            for x in range(90, 190, 10):
                p.mouse.move(x, y)
            p.mouse.up()
            st = p.evaluate("[document.querySelector('#dtNow').dataset.mode, +document.querySelector('#dtView').getAttribute('aria-valuenow'), document.querySelector('#dtDayL').textContent, document.querySelector('#dtDayTag').textContent, scrollY]")
            check("c. a sideways drag walks back through the days and says what NQ did", st[0] == "day" and 5 <= st[1] <= 8 and re.match(r"NQ (rose|fell) [\d,]+ points\.", st[2]) and st[3] == f"{st[1]} sessions earlier" and st[4] == 0, st)
            p.click("#dtNewest")
            p.wait_for_function(f"{F}.at() < .02", timeout=30000)
            check("c. Newest day brings today's words back", p.evaluate("[document.querySelector('#dtNow').dataset.mode, document.querySelector('#dtNewest').hidden]") == ["now", True])
            ty = p.evaluate(f"{F}.y(6, 120)")
            p.mouse.click(box["x"] + 120, box["y"] + ty)
            k = p.evaluate("+document.querySelector('#dtView').getAttribute('aria-valuenow')")
            check("c. a tap picks the thread under the finger", 4 <= k <= 8, k)
            p.focus("#dtView"); p.keyboard.press("ArrowRight")  # noqa: E702
            k2 = p.evaluate("+document.querySelector('#dtView').getAttribute('aria-valuenow')")
            p.keyboard.press("Escape")
            check("c. keys: right = one day back, Esc = the newest", k2 == k + 1 and p.evaluate("document.querySelector('#dtNow').dataset.mode") == "now", [k, k2])
            check("c. up and down belongs to the page", p.evaluate("getComputedStyle(document.querySelector('#dtView')).touchAction") == "pan-y")
            facts = p.evaluate("[...document.querySelectorAll('[data-fact]')].filter((e) => /\\d/.test(e.textContent)).length")
            check("c. at least 8 hub tiles carry a live number", facts >= 8, facts)
            rows = p.evaluate("[document.querySelectorAll('#dtNewsL a').length, document.querySelector('#dtNewsT').textContent]")
            check("c. first look: 1 to 3 lines since the session before", 1 <= rows[0] <= 3 and rows[1].startswith("since "), rows)
            check("c. taps 44 px, no sideways scroll", not AK.taps(p) and AK.no_sideways(p), AK.taps(p))
            p.evaluate("(() => { const l = JSON.parse(localStorage.getItem('dt.look')); l.t -= 864e5; localStorage.setItem('dt.look', JSON.stringify(l)); })()")
            p.reload(); p.wait_for_function("window.DATAPAGE && DATAPAGE.ready() && !/Comparing/.test(document.querySelector('#dtNewsL').textContent)", timeout=60000)  # noqa: E702
            check("c. a look a day later with the same files: nothing new, and it says so", "Nothing new since your last look" in p.inner_text("#dtNewsL"), p.inner_text("#dtNewsL"))
            check("c. 0 errors, nothing off the site", not errs and not off, errs[:3] + off[:3])
            ctx.close()
            ctx, p, errs, _s, off = AK.page(br, origin, w=402, h=874)
            p.goto(url.replace("intro=0", "intro=1"))
            hid = p.evaluate("getComputedStyle(document.querySelector('#dtSay')).opacity")
            p.wait_for_function("!document.getElementById('dtIntro') && !document.querySelector('#dtNow').dataset.film && getComputedStyle(document.querySelector('#dtSay')).opacity === '1'", timeout=60000)
            check("c. film to page: the words wait for the field, then come", hid == "0" and p.evaluate(f"{F}.at()") < .05 and not errs, [hid, errs[:2]])
            ctx.close()
            for name, kw, q, gone in (("reduced motion", {"reduced": True}, "", None), ("no threads file", {}, "", "**/nq/threads.json*")):
                ctx, p, errs, _s, off = AK.page(br, origin, w=375, h=667, **kw)
                if gone:
                    p.route(gone, lambda r: r.abort())
                p.goto(url + q); p.wait_for_function("window.DATAPAGE && DATAPAGE.ready()", timeout=60000); p.wait_for_timeout(700)  # noqa: E702
                o = p.evaluate("({ line: document.querySelector('#dtNowL').textContent, img: document.querySelector('#dtView img').naturalWidth, d: DATAPAGE.field() ? DATAPAGE.field().draws() : -1 })")
                p.wait_for_timeout(600)
                d2 = p.evaluate("DATAPAGE.field() ? DATAPAGE.field().draws() : -1")
                check(f"c. {name}, 375 px: the picture and the words are there, nothing loops, it fits", "NQ" in o["line"] and o["img"] == 1206 and d2 == o["d"] and AK.no_sideways(p), [o, d2])
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    words()
    if "--static" not in sys.argv:
        phone()
    AK.finish()
