"""BRAIN NOW: the Market Brain live during the session (brain-live 2026-12-02, team "Market Brain").
marketcore.js live() / track() / fromBars() / tick() / grade(), nq/brainnow.js + brainnow.css (the strip on nq/index.html #brainNow and
nq/market.html), the end-of-day grade card on market.html (nq/hubs/today_grade.json from tools/hubs/grade_all.py).

  a. static: textContent only, GET only, OLYMPUS NIGHT colours, 44 px taps, one commented block on the NQ home, market.html tags,
     grade_all.py writes only nq/hubs/today_grade.json (never control/command.json), today_grade.json follows the shape
  b. node (marketcore.js) on synthetic hubs for Wed 2026-12-02: session clock (sessionDay / phase incl. Friday evening + weekend),
     the seen tracker (new session resets, an older post never moves it back), bars -> high / low per window, range used vs forecast
     ("Used 310 of ~480 pts (65%); room left ~170 pts = $340/MNQ."), called levels hit / not yet / miss / right, London window,
     gap to settle before / during / after, news countdown + p50 / p80 band and "came out N min ago", forecasts for another day,
     no feed / stale feed, junk never throws, the grade card reader
  c. python: grade_all.combine() counts only proven calls, a failing grader is listed and counts nothing
  d. browser 390x844 + 1440x900 (market.html + NQ home): live, no feed, stale feed, day plan hub missing, no hubs at all: no sideways
     scroll, no page error, GET only, taps >= 44 px, the right strip texts; the grade card
Run: python -X utf8 -m tests.test_brain_live          (--no-browser skips d)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RESULTS = []
DAY = "2026-12-02"                       # a Wednesday, EST (UTC-5)


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


def et(hm, day=DAY):
    """epoch s of an ET wall time on `day` (December: UTC-5)"""
    import datetime as dt
    h, m = map(int, hm.split(":"))
    return int(dt.datetime.fromisoformat(f"{day}T{h:02d}:{m:02d}:00-05:00").timestamp())


def hubs(day=DAY):
    """the four hubs the live layer reads, in the real contract's shape, for `day`"""
    return {
        "index": {"hubs": ["dayplan", "news", "liquidity", "intermarket"], "asof": f"{day}T08:00:00-05:00"},
        "dayplan": {"id": "dayplan", "title": "Day plan", "asof": f"{day}T09:25:00-05:00", "headline": "Expect a ~480-pt day; direction a coin flip.",
                    "today": [{"k": "NY RTH range", "v": "480 pts ($960/MNQ), middle half 380-600", "why": "x"},
                              {"k": "Overnight high taken in RTH", "v": "62%", "why": "x"}, {"k": "Overnight low taken in RTH", "v": "70%", "why": "x"},
                              {"k": "PDH taken in RTH", "v": "already taken before the cut", "why": "x"}, {"k": "PDL taken in RTH", "v": "under 5%", "why": "x"},
                              {"k": "Gap fill (touch prior close)", "v": "69%", "why": "x"}, {"k": "Trend day", "v": "no edge (usual 33%)", "why": "x"},
                              {"k": "London plan: London takes the Asia high", "v": "80%", "why": "x"}, {"k": "London plan: London takes the Asia low", "v": "9%", "why": "x"}],
                    "stats": [], "score": {"hits": 69, "tries": 100, "what": "x"}, "src": "tools/hubs/build_dayplan.py", "method": "x",
                    "levels": [{"price": 26300, "name": "Prior day high (PDH)", "kind": "pdh"}, {"price": 25500, "name": "Prior day low (PDL)", "kind": "pdl"},
                               {"price": 25900, "name": "Prior RTH close (gap fill)", "kind": "close"}, {"price": 26080, "name": "Asia high", "kind": "asia"},
                               {"price": 25760, "name": "Asia low", "kind": "asia"}, {"price": 26100, "name": "Overnight high", "kind": "overnight"},
                               {"price": 25750, "name": "Overnight low", "kind": "overnight"}],
                    "plan": {"day": day, "cut": "09:25 ET (NY)"}},
        "intermarket": {"id": "intermarket", "title": "Cross-market", "asof": f"{day}T08:00:00-05:00", "headline": "Range about 800.", "today": [], "stats": [],
                        "score": {"hits": 57, "tries": 100, "what": "x"}, "src": "tools/hubs/build_intermarket.py", "method": "x", "levels": [],
                        "forecast": {"for": day, "range": 800, "range_lo": 500, "range_hi": 1250}},
        "liquidity": {"id": "liquidity", "title": "Liquidity", "asof": f"{day}T08:00:00-05:00", "for_session": day, "price": 25950, "headline": "x",
                      "today": [{"k": "Draw", "v": "DOWN to 25,700 (20-day value low) 46%", "why": "x"}], "stats": [], "score": {"hits": 65, "tries": 100, "what": "x"},
                      "src": "tools/hubs/build_liquidity.py", "method": "x", "levels": [{"price": 25700, "name": "20-day value low", "kind": "VAL", "p_touch": 0.46}]},
        "news": {"id": "news", "title": "News", "asof": f"{day}T08:00:00-05:00", "headline": "x", "today": [], "stats": [], "score": {"hits": 80, "tries": 100, "what": "x"},
                 "src": "tools/hubs/build_news.py", "method": "x", "levels": [], "atr14": 900.0,
                 "next": [{"date": day, "time": "13:00", "kind": "claims"}, {"date": "2026-12-04", "time": "08:30", "kind": "nfp"}],
                 "kinds": {"claims": {"n": 241, "mv15": {"exc_med_u": 2.0, "exc_p80_u": 3.0}, "mv60": {"exc_med_u": 3.0, "exc_p80_u": 5.0}},
                           "nfp": {"n": 37, "mv15": {"exc_med_u": 5.0, "exc_p80_u": 7.0}, "mv60": {"exc_med_u": 6.0, "exc_p80_u": 9.0}}}},
    }


def bars(upto="10:45", day=DAY):
    """5-min bars [t, o, h, l, c]: evening 25800-26100 (overnight high), London 25780-26090 (takes the Asia high 26080, not the low 25760),
    RTH from 09:30: 25700-26010 = 310 pts (takes the overnight low 25750 + the settle 25900, not the overnight high 26100)"""
    import datetime as dt
    prev = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    out = [[et("19:00", prev), 25900, 26100, 25800, 25950], [et("23:00", prev), 25950, 25990, 25820, 25900],
           [et("03:00", day), 25900, 26090, 25780, 26000], [et("08:00", day), 26000, 26040, 25950, 26000],
           [et("09:30", day), 26000, 26010, 25930, 25950], [et("10:00", day), 25950, 25960, 25700, 25720]]
    if upto >= "10:30":
        out.append([et("10:30", day), 25720, 25800, 25710, 25780])
    if upto >= "15:00":
        out.append([et("15:00", day), 25780, 25850, 25760, 25800])
    return out


def static():
    for f in ("brainnow.js", "brainnow.css", "marketcore.js", "market.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown / olive", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "brainnow.css"), encoding="utf-8").read()
    check("a. brainnow.css: #9d59ee + #f1c14b + #77db89, 44 px rows and link, reduced motion",
          all(c in css for c in ("#9d59ee", "#f1c14b", "#77db89")) and css.count("min-height:44px") >= 2 and "prefers-reduced-motion" in css)
    js = open(os.path.join(NQ, "brainnow.js"), encoding="utf-8").read()
    check("a. brainnow.js: reads hubs/, NQ_FEED, the bars (nqbars.js), status_feed.json; nothing else; no writes but its own cache key",
          "NQ_FEED" in js and "nqbars.js" in js and "hubs/" in js and set(re.findall(r"localStorage\.(\w+)", js)) <= {"getItem", "setItem"}
          and "command.json" not in js and "olympus.brainnow.seen.v1" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    check("a. NQ home: ONE #brainNow block with its own brain-live comment, its css + marketcore + brainnow tags, after the news strip",
          idx.count('id="brainNow"') == 1 and "<!-- brain-live 2026-12-02: BRAIN NOW" in idx and "brainnow.css?v=" in idx and "brainnow.js?v=" in idx
          and "marketcore.js?v=" in idx and idx.index('id="newsStrip"') < idx.index('id="brainNow"'))
    mk = open(os.path.join(NQ, "market.html"), encoding="utf-8").read()
    check("a. market.html: #brainNow + grade card, pc_feed + nqfeed before brainnow, marketcore before market.js",
          'id="brainNow"' in mk and 'id="gradeCard"' in mk and mk.index("nqfeed.js") < mk.index("brainnow.js") and mk.index("marketcore.js?v=") < mk.index("market.js?v="))
    ga = open(os.path.join(ROOT, "tools", "hubs", "grade_all.py"), encoding="utf-8").read()
    check("a. grade_all.py: writes only nq/hubs/today_grade.json, never control/ or live files",
          '"today_grade.json"' in ga and "control" not in ga and "live_model" not in ga)
    p = os.path.join(NQ, "hubs", "today_grade.json")
    if os.path.exists(p):
        g = json.load(open(p, encoding="utf-8"))
        ok = {"day", "asof", "right", "calls", "hubs"} <= set(g) and 0 <= g["right"] <= g["calls"] and all({"id", "right", "calls", "items"} <= set(h) for h in g["hubs"])
        raw = open(p, encoding="utf-8").read()
        check("a. nq/hubs/today_grade.json: the shape, right <= calls, no account ids / emails", ok and not re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}", raw, re.I), g.get("text"))


NODE = r"""
const M = require(process.argv[1]), F = JSON.parse(require('fs').readFileSync(0, 'utf8')), out = {};
const H = F.hubs, ix = H.index, view = (now, h) => M.view(ix, h || H, { now });
const L = (now, tk, bars, seen, h) => M.live(view(now, h), tk, M.mergeTrk(M.fromBars(bars, now), seen || null), { now });
const t = F.t;
out.clock = [M.sessionDay(t.fri19), M.sessionDay(t.sat12), M.sessionDay(t.sun19), M.sessionDay(t.wed1745), M.sessionDay(t.wed18), M.phase(t.sat12), M.phase(t.wed0800), M.phase(t.wed1045), M.phase(t.wed1630), M.phase(t.wed1730), M.phase(t.sun19)];
let s = M.track(null, 25950, t.wed1045 - 600); s = M.track(s, 26010, t.wed1045 - 300); const s2 = M.track(s, 25000, t.wed1045 - 900); const s3 = M.track(s, 25990, t.wed1045 + 86400);
out.track = { day: s.day, hi: s.glx.hi, lo: s.glx.lo, rth: s.rth, n: s.n, older: s2.glx.lo, next: s3.day, nextN: s3.n, junk: M.track(null, 'x', 1) };
const fb = M.fromBars(F.bars, t.wed1045); out.fb = { glx: fb.glx, lon: fb.lon, rth: fb.rth, src: fb.src, none: M.fromBars(F.bars, t.thu1045) };
out.tick = [M.tick({ price: 25800, t: 100 }, F.bars), M.tick(null, null), M.tick({ price: 25800, t: t.wed1045 }, F.bars)];
const tk = { price: 25780, t: t.wed1045 - 60, src: 'PC report' };
out.rth = L(t.wed1045, tk, F.bars);
out.pre = L(t.wed0800, { price: 26000, t: t.wed0800 - 60 }, F.barsPre);
out.post = L(t.wed1630, { price: 25800, t: t.wed1630 - 60 }, F.barsAll);
out.postSeen = L(t.wed1630, { price: 25800, t: t.wed1630 - 60 }, null, (() => { let q = null; [25950, 25700, 26010, 25800].forEach((p, i) => { q = M.track(q, p, t.wed1045 + i * 600); }); return q; })());
out.newsJust = L(t.wed1312, tk, F.bars).news;
out.newsLate = L(t.thu1000, null, null).news;
out.none = L(t.wed1045, null, null);
out.stale = L(t.wed1045, { price: 25780, t: t.wed1045 - 3 * 3600 }, F.bars);
const old = JSON.parse(JSON.stringify(H)); old.dayplan.plan.day = '2026-12-01'; old.intermarket.forecast['for'] = '2026-12-01'; old.liquidity.for_session = '2026-12-01';
out.old = L(t.wed1045, tk, F.bars, null, old);
const nodp = JSON.parse(JSON.stringify(H)); delete nodp.dayplan; out.nodp = L(t.wed1045, tk, F.bars, null, nodp);
out.empty = M.live(M.view(null, {}, { now: t.wed1045 }), null, null, { now: t.wed1045 });
let junk = 'ok';
try { [null, 1, 'x', { cards: 'x' }, { cards: [{ id: 'dayplan', raw: { today: 'x', levels: [null], plan: 3 } }, { id: 'news', raw: { next: [1, { date: 'x' }], kinds: 3, atr14: 'a' } }] }].forEach((v) => {
  [null, { price: 'x' }, { price: 25000, t: 'q' }].forEach((k) => { JSON.stringify(M.live(v, k, { day: 'x', glx: 3 }, { now: t.wed1045 })); }); });
  JSON.stringify(M.fromBars([[1], 'x', [t.wed1045, 1, 'a', 2, 3]], t.wed1045)); M.mergeTrk(3, null); M.tick('x', 'y');
} catch (e) { junk = String(e && e.stack || e); }
out.junk = junk;
out.grade = [M.grade(F.grade, { now: t.wed1045 }), M.grade(null), M.grade({ right: 9, calls: 3 }), M.grade('x')];
console.log(JSON.stringify(out));
"""


def node():
    times = {"fri19": et("19:00", "2026-11-27"), "sat12": et("12:00", "2026-11-28"), "sun19": et("19:00", "2026-11-29"), "wed1745": et("17:45"),
             "wed18": et("18:00"), "wed0800": et("08:00"), "wed1045": et("10:45"), "wed1312": et("13:12"), "wed1630": et("16:30"), "wed1730": et("17:30"),
             "thu1045": et("10:45", "2026-12-03"), "thu1000": et("10:00", "2026-12-03")}
    grade = {"day": "2026-12-01", "asof": "2026-12-01T17:30:00-05:00", "right": 5, "calls": 7, "note": "only proven calls",
             "hubs": [{"id": "dayplan", "right": 4, "calls": 5, "items": [{"name": "Overnight low taken in RTH", "call": "yes (70%)", "got": "yes", "hit": True}]},
                      {"id": "intermarket", "right": 1, "calls": 2, "items": [], "note": "regime not counted"}]}
    fx = {"hubs": hubs(), "t": times, "bars": bars("10:45"), "barsPre": [b for b in bars("10:45") if b[0] < times["wed0800"]], "barsAll": bars("15:00"), "grade": grade}
    r = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "marketcore.js")], input=json.dumps(fx), capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        check("b. node runs", False, r.stderr[-900:])
        return
    o = json.loads(r.stdout)
    check("b. session clock: Fri 19:00 + Sat + Sun 19:00 -> Monday's session, 17:45 same day, 18:00 next day; phases",
          o["clock"] == ["2026-11-30", "2026-11-30", "2026-11-30", DAY, "2026-12-03", "closed", "pre", "rth", "post", "closed", "pre"], o["clock"])
    tr = o["track"]
    check("b. seen tracker: high / low of the prices seen, RTH bucket, an older post never moves it, a new session starts fresh, junk = null",
          tr["day"] == DAY and tr["hi"] == 26010 and tr["lo"] == 25950 and tr["rth"] == {"hi": 26010, "lo": 25950} and tr["n"] == 2 and tr["older"] == 25950
          and tr["next"] == "2026-12-03" and tr["nextN"] == 1 and tr["junk"] is None, tr)
    fb = o["fb"]
    check("b. bars -> session / London / RTH high + low; another day's bars = null",
          fb["glx"] == {"hi": 26100, "lo": 25700} and fb["lon"] == {"hi": 26090, "lo": 25780} and fb["rth"] == {"hi": 26010, "lo": 25700} and fb["src"] == "bars" and fb["none"] is None, fb)
    check("b. tick: the newest of the status post and the last bar's close; nothing = null",
          o["tick"][0]["src"] == "PC bars" and o["tick"][0]["price"] == 25780 and o["tick"][1] is None and o["tick"][2]["src"] == "PC report", o["tick"])
    R = o["rth"]
    check("b. RTH 10:45: range used 310 of ~480 (65%), room ~170 pts = $340/MNQ, from the day plan's NY range",
          R["range"]["text"] == "Used 310 of ~480 pts (65%); room left ~170 pts = $340/MNQ." and R["range"]["from"] == "Day plan" and R["feed"] == "ok" and R["phase"] == "rth",
          R["range"].get("text"))
    st = {x["name"]: (x["status"], x["right"], x["pText"]) for x in R["takes"]}
    check("b. RTH: called levels: overnight low + gap fill taken (right), overnight high + PDL not yet, PDH taken before the call, Asia high taken in London, draw 25,700 hit",
          st.get("Overnight low") == ("hit", True, "70%") and st.get("Gap fill (prior close)") == ("hit", True, "69%") and st.get("Overnight high") == ("open", None, "62%")
          and st.get("PDL") == ("open", None, "under 5%") and st.get("PDH", ("",))[0] == "before" and st.get("Asia high (London)") == ("hit", True, "80%")
          and st.get("Asia low (London)") == ("miss", True, "9%") and st.get("Draw: 20-day value low") == ("hit", False, "46%"), st)
    check("b. RTH: ladder marks + gap filled + direction a coin flip + summary line",
          R["levelsHit"] >= 3 and R["gap"]["status"] == "filled" and "coin flip" in R["direction"] and "Levels called: 4 of 8 taken, 4 of 5 resolved calls right" in R["line"], (R["levelsHit"], R["gap"], R["line"]))
    check("b. news: next = jobless claims in 2 h 15 min with its 60-min band scaled by sqrt(ATR) (90 / 150 pts = $180 / $300 per MNQ)",
          R["news"]["text"].startswith("Next: Jobless claims in 2 h 15 min (13:00 ET).") and "half the time 90+ pts, 4 in 5 under 150 ($180 / $300 per MNQ)" in R["news"]["text"],
          R["news"]["text"])
    check("b. news: 12 min after -> 'came out 12 min ago', next day -> NFP with its date", o["newsJust"]["text"].startswith("Jobless claims came out 12 min ago.")
          and o["newsLate"]["text"].startswith("Next: Jobs report (NFP) in 22 h 30 min (08:30 ET, 12/04)."), (o["newsJust"]["text"], o["newsLate"]["text"]))
    P = o["pre"]
    check("b. pre-market 08:00: range = whole session vs the 800-pt forecast, RTH calls wait for 09:30, gap counts from 09:30",
          P["range"]["from"] == "Other markets" and P["range"]["text"].startswith("Used 320 of ~800 pts (40%)") and P["gap"]["status"] == "pre"
          and "counts from 09:30" in P["gap"]["text"] and {x["status"] for x in P["takes"] if x["win"] == "rth" and x["status"] != "before"} == {"wait"},
          (P["range"].get("text"), P["gap"], [(x["name"], x["status"]) for x in P["takes"]]))
    Q = o["post"]
    qs = {x["name"]: (x["status"], x["right"]) for x in Q["takes"]}
    check("b. after 16:00 with bars: overnight high NOT taken = miss (the 62% call was wrong), PDL miss (right), gap stays filled",
          qs.get("Overnight high") == ("miss", False) and qs.get("PDL") == ("miss", True) and Q["gap"]["status"] == "filled" and Q["range"]["from"] == "Day plan", qs)
    qs2 = {x["name"]: x["status"] for x in o["postSeen"]["takes"]}
    check("b. after 16:00 with only seen prices: an untouched level is 'unseen', never claimed a miss; hilo says 'seen'",
          qs2.get("Overnight high") == "unseen" and o["postSeen"]["hilo"]["src"] == "seen" and "can miss spikes" in o["postSeen"]["hilo"]["srcText"], (qs2, o["postSeen"]["hilo"]))
    N = o["none"]
    check("b. no feed: forecasts only (says so), no levels marked, range = forecast with 'no high / low for today yet', news still counts down",
          N["feed"] == "none" and N["feedText"].startswith("No live price from the PC yet") and N["levelsHit"] == 0 and "no high / low for today yet" in N["range"]["text"]
          and N["news"]["text"].startswith("Next: Jobless claims"), (N["feedText"], N["range"]["text"]))
    S = o["stale"]
    check("b. stale feed (3 h): says so with its age, bars still mark the levels", S["feed"] == "stale" and S["feedText"].startswith("PC price is 3 h old")
          and S["levelsHit"] >= 3, S["feedText"])
    O = o["old"]
    check("b. forecasts for yesterday: range says 'from 2026-12-01: treat as rough', no called levels, gap says the settle is old",
          "forecast is from 2026-12-01" in O["range"]["text"] and O["takes"] == [] and O["gap"]["status"] == "old", (O["range"]["text"], O["gap"]))
    D = o["nodp"]
    check("b. day plan hub missing: range falls back to Other markets' session forecast, no called levels, no gap line",
          D["range"]["from"] == "Other markets" and D["range"]["text"].startswith("Used 400 of ~800 pts (50%)") and all(x["from"] != "Day plan" for x in D["takes"]) and not D["gap"]["ok"],
          D["range"].get("text"))
    E = o["empty"]
    check("b. no hubs at all: plain texts, nothing invented", E["range"]["ok"] is False and E["takes"] == [] and E["news"]["ok"] is False and E["feed"] == "none", E["range"])
    check("b. junk never throws", o["junk"] == "ok", o["junk"])
    g = o["grade"]
    check("b. grade(): 'Tue 12/01: the brain called 5 of 7 right (71%)', rows per hub, junk / missing / impossible -> no grade",
          g[0]["ok"] and g[0]["text"] == "Tue 12/01: the brain called 5 of 7 right (71%)." and g[0]["tone"] == "good" and g[0]["rows"][0]["title"] == "Day plan"
          and g[0]["rows"][0]["items"][0]["hit"] is True and not g[1]["ok"] and g[1]["text"].startswith("No grade yet") and not g[2]["ok"] and not g[3]["ok"], g[0].get("text"))


def python_part():
    sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
    import grade_all as G
    parts = {"dayplan": {"day": DAY, "pieces": {
        "N_onl": {"name": "Overnight low taken in RTH", "edge": True, "p": 0.7, "y": 1, "hit": True},
        "N_onh": {"name": "Overnight high taken in RTH", "edge": True, "p": 0.62, "y": 0, "hit": False},
        "N_trend": {"name": "Trend day", "edge": False, "p": 0.3, "y": 1, "hit": False},
        "N_pdh": {"name": "PDH", "edge": True, "skip": "already taken before the cut"},
        "N_rth_range": {"name": "NY RTH range", "edge": True, "q": [380, 480, 600], "y": 410.5, "hit": True}}},
        "intermarket": {"range_band": [500, 1250], "range_fc": 800, "range_actual": 600, "range_in_band": True, "regime_hit": False, "dir_hit": True},
        "liquidity": {"error": "no bars for that session"},
        "news": {"events": [{"time": "08:30", "name": "Jobless claims", "h15": {"p80": 100, "real": 120, "in80": False}, "h60": {"p80": 150, "real": 120, "in80": True}}]}}
    r = G.combine(DAY, parts, now=0)
    by = {h["id"]: h for h in r["hubs"]}
    check("c. grade_all.combine: only proven calls count (no-edge trend + skipped PDH out; regime / direction never), a failing grader counts 0 with its error",
          r["right"] == 4 and r["calls"] == 6 and r["text"] == "the brain called 4 of 6 right" and by["dayplan"]["calls"] == 3 and by["intermarket"]["calls"] == 1
          and by["liquidity"]["calls"] == 0 and by["liquidity"]["note"].startswith("not graded: no bars") and by["news"]["right"] == 1 and by["news"]["calls"] == 2, r)
    r2 = G.combine(DAY, {}, now=0)
    check("c. grade_all.combine with nothing: 0 calls, 'no scored calls', never raises", r2["calls"] == 0 and r2["text"] == "no scored calls", r2["text"])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP d. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    H = hubs()
    now = et("10:45")
    grade = {"day": "2026-12-01", "asof": "2026-12-02T08:00:00-05:00", "right": 5, "calls": 7, "note": "Only proven calls count.",
             "hubs": [{"id": "dayplan", "right": 4, "calls": 5, "items": [{"name": "Overnight low taken in RTH", "call": "yes (70%)", "got": "yes", "hit": True},
                                                                            {"name": "Overnight high taken in RTH", "call": "yes (62%)", "got": "no", "hit": False}]},
                      {"id": "news", "right": 1, "calls": 2, "items": []}]}
    read = """() => { const q = (s) => [...document.querySelectorAll(s)], b = document.getElementById('brainNow');
      const small = q('a,button,summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height && r.height < 44 && b.contains(e); }).map((e) => e.textContent.trim().slice(0, 30));
      const g = document.getElementById('gradeSay');
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, shown: !b.hidden && b.getBoundingClientRect().height > 40,
        feed: b.dataset.feed, text: b.innerText, takes: q('#brainNow .bn-t').map((x) => x.dataset.status), fill: (b.querySelector('.bn-fill') || {style: {}}).style.width,
        link: (b.querySelector('.bn-go') || null) && b.querySelector('.bn-go').getBoundingClientRect().height, grade: g ? g.textContent : null,
        grows: q('.grow').length, small, body: document.body.innerText }; }"""
    modes = [("live", "market", 390), ("live", "market", 1440), ("nofeed", "market", 390), ("stale", "market", 390), ("nodayplan", "market", 390),
             ("nohubs", "market", 390), ("live", "home", 390), ("live", "home", 1440)]
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for mode, page, w in modes:
                ctx = br.new_context(viewport={"width": w, "height": 844 if w < 500 else 900})
                lite = None if mode == "nofeed" else {"kind": "le-live", "t": now - (3 * 3600 if mode == "stale" else 60), "price": 25780}
                fx = {"lite": lite, "bars": None if mode in ("nofeed", "stale") else bars("10:45"), "now": now}
                ctx.add_init_script(f"window.BRAIN_NOW_FIXTURE = {json.dumps(fx)};")
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.route("**/ntfy.sh/**", lambda route: route.abort())

                def serve(route, _req=None, mode=mode):
                    nm = route.request.url.split("/hubs/")[1].split(".json")[0]
                    if nm == "today_grade":
                        return route.fulfill(status=200, content_type="application/json", body=json.dumps(grade)) if mode == "live" else route.fulfill(status=404, body="no")
                    if mode == "nohubs" or (mode == "nodayplan" and nm == "dayplan") or nm not in H:
                        return route.fulfill(status=404, body="no")
                    return route.fulfill(status=200, content_type="application/json", body=json.dumps(H[nm]))
                pg.route("**/nq/hubs/*.json*", serve)
                pg.goto(base + ("/nq/market.html" if page == "market" else "/nq/index.html"), wait_until="domcontentloaded")
                pg.wait_for_function("() => { const b = document.getElementById('brainNow'); return b && !b.hidden && b.textContent.indexOf('Brain now') >= 0 }", timeout=25000)
                pg.wait_for_timeout(1200)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                if os.environ.get("BRAIN_SHOTS"):
                    pg.locator("#brainNow").screenshot(path=os.path.join(os.environ["BRAIN_SHOTS"], f"{mode}-{page}-{w}.png"))
                out[f"{mode}-{page}-{w}"] = o
                ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        check(f"d. {k}: strip shown, no sideways scroll, no page error, GET only, taps >= 44 px, no NaN / undefined",
              v["shown"] and v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and not re.search(r"NaN|undefined|\[object", v["text"]),
              (v["shown"], v["side"], v["errs"][:2], v["sends"][:3], v["small"]))
    for k in ("live-market-390", "live-market-1440", "live-home-390", "live-home-1440"):
        v = out[k]
        check(f"d. {k}: range used 310 of ~480, bar at 65%, called levels with taken / not yet, next news countdown, gap filled, coin flip",
              "Used 310 of ~480 pts (65%); room left ~170 pts = $340/MNQ." in v["text"] and v["fill"] == "65%" and v["feed"] == "ok"
              and "hit" in v["takes"] and "open" in v["takes"] and "Next: Jobless claims in 2 h 15 min" in v["text"] and "Gap filled" in v["text"] and "coin flip" in v["text"],
              (v["text"][:500], v["fill"], v["takes"]))
    for k in ("live-home-390", "live-home-1440"):
        check(f"d. {k}: the 'Open the Market Brain' link is >= 44 px", (out[k]["link"] or 0) >= 44, out[k]["link"])
    for k in ("live-market-390", "live-market-1440"):
        check(f"d. {k}: grade card 'Tue 12/01: the brain called 5 of 7 right (71%).' with a row per hub", (out[k]["grade"] or "").startswith("Tue 12/01: the brain called 5 of 7 right (71%)")
              and out[k]["grows"] == 2, (out[k]["grade"], out[k]["grows"]))
    v = out["nofeed-market-390"]
    check("d. no feed: says 'No live price from the PC yet', forecast range only, news still counts down, grade card says no grade yet",
          v["feed"] == "none" and "No live price from the PC yet" in v["text"] and "no high / low for today yet" in v["text"] and "Next: Jobless claims" in v["text"]
          and (v["grade"] or "").startswith("No grade yet"), v["text"][:400])
    v = out["stale-market-390"]
    check("d. stale feed: says 'PC price is 3 h old'", v["feed"] == "stale" and "PC price is 3 h old" in v["text"], v["text"][:300])
    v = out["nodayplan-market-390"]
    check("d. day plan hub missing: range from the session forecast (Used 400 of ~800), no gap line, the page still renders the rest",
          "Used 400 of ~800 pts (50%)" in v["text"] and "Gap" not in v["text"].split("Direction")[0].split("News")[-1], v["text"][:400])
    v = out["nohubs-market-390"]
    check("d. no hubs at all: the strip says the hub files are not there yet", "hub files are not on the site yet" in v["text"], v["text"][:300])


def main() -> int:
    static()
    node()
    python_part()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
