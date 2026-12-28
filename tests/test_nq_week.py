"""day-weekreview 2026-11-27: the WEEK IN REVIEW page (tools/web_public/nq/week.html / week.js / weekcore.js / week.css) + its builder tools/week_review.py.
  a. static: files, read only (no innerHTML / storage / eval / sends), no outside URL, OLYMPUS NIGHT (no cyan / brown), sw.js / build_web_dashboard.py / apps untouched
  b. builder (offline, a fixed clock, a synthetic feed post): 4 weeks; the quiet week says so; Nov 16 week = Zlarior -$129 matched, Rapid EOD missed (not armed), ATLAS 3 trades;
     the rejected-setup ring grows across builds; no account number anywhere; payout + 7-day clock + waiting-for from the feed; file < 180 KB
  c. node (weekcore.js): empty doc, default week, picker labels, $ / R words, grade view, payout %
  d. browser 390x844 + 1440x900 (the builder's own output served as nq/week_review.json): every section, 4 weeks selectable and the page changes, honest empty + error
     states, text >= 12 px, taps >= 44, no sideways scroll, nothing off the site, no console error. --shots -> research/handoff/2026-11-27/week/shots/
Run: python -X utf8 -m tests.test_nq_week [--shots]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-11-27", "week", "shots")
ET = ZoneInfo("America/New_York")
NOW = int(dt.datetime(2026, 11, 27, 10, 5, tzinfo=ET).timestamp())


def rd(n):
    with open(os.path.join(NQ, n), encoding="utf-8") as fh:
        return fh.read()


def fixture_lite() -> dict:
    """A trimmed copy of the PC's public status post (shape only; the account numbers are the real shape, to prove they never reach the page)."""
    return {"v": 1, "kind": "le-live", "t": NOW - 30, "model_state": "LIT: watching for a sweep (MFFUEVBLDR…7316)",
            "board": {"today": "2026-11-27", "lit": {"window": {"text": "entry window open until 13:00 ET"}},
                      "atlas": {"balance": 25401.38, "floor": 24401.38, "room": 1000.0, "profit": 401.38, "to_target": 948.62, "today_pnl": 0.0, "window": {"text": "entry window open until 11:00 ET"}},
                      "trades": [{"acct": "atlas", "src": "live", "key": "ema_lon_vix", "member": "EMA", "day": "2026-11-20", "entry_t": 1795164300, "exit_t": 1795176603, "side": "SHORT", "qty": 1, "exit": "TARGET", "r": 6.635, "usd": 514.18, "open": False},
                                 {"acct": "atlas", "src": "live", "key": "macd_sweep", "member": "MACD", "day": "2026-11-18", "entry_t": 1794995400, "exit_t": 1794996603, "side": "SHORT", "qty": 2, "exit": "STOP", "r": -1.044, "usd": -112.8, "open": False},
                                 {"acct": "atlas", "src": "paper", "key": "sr_nyreclaim", "member": "S/R", "day": "2026-11-17", "entry_t": 1794928500, "exit_t": 1794928800, "side": "LONG", "qty": 4, "exit": "STOP", "r": -1.022, "usd": -441.6, "open": False}]},
            "accounts": [{"id": "mffu50k_eval", "eval": {"balance": 49177.52, "room": 1009.32, "to_target": 3822.48, "profit": -822.48}, "pnl": {"week": 0, "today": 0}},
                         {"id": "b25k_2", "eval": {"balance": 25019.24, "room": 995.62, "to_target": 1480.76, "profit": 19.24}, "pnl": {"week": 0, "today": 0}},
                         {"id": "rapid", "eval": {"balance": 24995.24, "room": 995.24, "to_target": 1504.76, "profit": -4.76}, "pnl": {"week": 0, "today": 0}}],
            "at": {"a": [{"id": "atlas", "l4": "7350", "tr": [[1794995400, 1794996603, -1, 2, 27395.5, 27422.5, 27179.5, "STOP", -112.8, -1.04], [1795164300, 1795176603, -1, 1, 26380.75, 26419.5, 26122.75, "TARGET", 514.18, 6.63]]}]},
            "mf": {"a": [{"id": "atlas", "nm": "ATLAS 25K funded", "sd": "2026-11-17", "l4": "7350", "f": {"cp": 401, "bd": 514, "cd": 2}}, {"id": "rapid", "sd": "2026-11-20"}, {"id": "b25k_2", "sd": "2026-11-18"}]},
            "k7": {"a": [{"id": "atlas", "nm": "ATLAS 25K funded", "lf": "2026-11-25", "dl": "2026-12-01", "hard": "2026-12-02", "left": 5, "lvl": "ok", "on": True},
                         {"id": "rapid", "nm": "Rapid EOD 25K", "lf": "2026-11-25", "dl": "2026-12-01", "hard": "2026-12-02", "left": 1, "lvl": "warn", "on": True}]},
            "arm": {"a": [["Zlarior (LIT)", "...7316", 1, 1, ""], ["Rapid EOD 25K", "...7372", 1, 1, ""]]},
            "pc": {"glance": {"bots": [{"id": "lit", "name": "Zlarior", "on": True, "armed": True, "stage": "Displacement (4/10)", "wait": "Long setup forming: swept NY low (6.89 ATR)"},
                                        {"id": "atlas", "name": "ATLAS", "on": True, "armed": True, "mode": "ATLAS MFFUSFBLDR…7350", "wait": "MACD: Armed (long) at 26,269 account ...7350"}]}},
            "glog": {"lit": [["09:45", "Swept Tokyo low 26,232.25 (0.11 ATR deep; ✗ LIT needs 0.5)"]], "atlas": [["09:45", "S/R: 09:45 Asia low swept (long): no - idm"]]},
            "ofp": {"d": "2026-11-27", "n": 1, "o": 1, "R": 0, "ln": "OF paper Nov 27: 1 trade, +0.0R, 1 open"}, "ck": {"pl": [["BLITZ", "off", "off (hidden, paper only)"]]}}


def part_a():
    h, j, c, k = rd("week.html"), rd("week.js"), rd("week.css"), rd("weekcore.js")
    check("a. files exist: week.html / week.js / weekcore.js / week.css + the builder", all(os.path.exists(os.path.join(NQ, n)) for n in ("week.html", "week.js", "weekcore.js", "week.css")) and os.path.exists(os.path.join(ROOT, "tools", "week_review.py")))
    check("a. read only: no innerHTML / storage / eval / sends / sockets", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|localStorage|sessionStorage|eval\(|new Function|XMLHttpRequest|sendBeacon|WebSocket|method:\s*['\"]POST", j + k))
    check("a. no outside URL in the page, script or css", not re.search(r"https?://", h + j + k + c.replace("http://www.w3.org", "")), "")
    check("a. no inline script, loads weekcore.js before week.js", "<script>" not in h and h.index("weekcore.js") < h.index("week.js"))
    check("a. NQ Summit: page #0f1012, gold #4baff1, mint #77db89; no violet / cyan / brown / olive / marble", all(x in c.lower() for x in ("#0f1012", "#4baff1", "#77db89")) and not any(v in c.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"cyan|brown|olive|marble|#00[eEfF][0-9a-fA-F]{3}\b|#0ff", c))
    check("a. text sizes in the css are all >= 12 px", not [m for m in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)px", c) if float(m) < 12])
    check("a. the 4 weeks are selectable (nav.wk-picker) + a Grade at the end", "wk-picker" in h and h.index('id="next"') < h.index('id="gradeBox"'))
    d = subprocess.run(["git", "diff", "--name-only", "HEAD~0"], cwd=ROOT, capture_output=True, text=True).stdout
    check("a. sw.js / build_web_dashboard.py / jarvis/apps.js untouched", not any(x in d for x in ("sw.js", "tools/build_web_dashboard.py", "jarvis/apps.js")), d)


def frozen_replay() -> dict:
    """day -> the twins' replay day. nq/replay/ is a rolling 35-day window, so the November weeks this suite is pinned to left it on
    12-25 and two checks went red; the days are frozen in tests/fixtures/ (see its "about")."""
    with open(os.path.join(ROOT, "tests", "fixtures", "nq_week_replay.json"), encoding="utf-8") as fh:
        return json.load(fh)["days"]


def part_b():
    from tools import week_review as W
    days = frozen_replay()
    W.replay_day = lambda d: days.get(d)
    lite = fixture_lite()
    doc = W.build(now=NOW, offline=True, lite=lite, prev={})
    ws = doc["weeks"]
    check("b. four weeks, newest first, the current one flagged", len(ws) == 4 and ws[0]["current"] and not any(w["current"] for w in ws[1:]) and ws[0]["key"] == "2026-11-23", [w["key"] for w in ws])
    w0, w1 = ws[0], ws[1]
    check("b. this week: quiet and SAYS so (no trades, twins found none, rejected setups counted)", w0["totals"]["n"] == 0 and ("Quiet week" in w0["headline"] or "No live trades" in w0["headline"]) and w0["totals"]["setups_rejected"] > 0, w0["headline"])
    check("b. Thanksgiving Thu Nov 26 + the Nov 27 half day are marked", any("early" in (d.get("note") or "") or d["state"] == "closed" for d in w0["days"]), w0["days"])
    acc = {a["id"]: a for a in w1["accounts"]}
    check("b. Nov 16 week: Zlarior 50K -$129 (1 loss, a LOST line), ATLAS funded = 2 trades +$401.38 (= the PC tracker); the Nov 17 eval trade listed apart; paper one flagged", acc["z50k"]["usd"] == -129.4 and acc["z50k"]["n"] == 1 and acc["z50k"]["trades"][0]["why"].startswith("LOST")
          and acc["atlas25"]["n"] == 2 and round(acc["atlas25"]["usd"], 2) == 401.38 and acc["atlas25"].get("eval_usd") == 1791.89 and any(c.get("mode") == "paper" for c in acc["atlas25"]["trades"]), (acc["z50k"]["usd"], acc["atlas25"]["n"]))
    check("b. ATLAS cards carry entry / stop / target from the feed (at) and a WON line", any(c.get("target") and c["why"].startswith("WON") for c in acc["atlas25"]["trades"]))
    tw = {t["id"]: t for t in w1["twin"]}
    check("b. bot = backtest: Zlarior 50K matched; Rapid EOD Nov 20 skipped by design (best-day cap; money audit 11-27 corrected the old 'not armed')", tw["z50k"]["missed"] == 0 and tw["z50k"]["matched"] == 1 and tw["rapid"]["rows"] and any(k in tw["rapid"]["rows"][0]["text"].lower() for k in ("by design", "best-day")), tw["rapid"]["rows"])
    check("b. the 25K #2 / Rapid twin check starts at their own first day (nothing 'missed' before they existed)", tw["z25k2"]["expected"] == 0 or all(r["day"] >= "2026-11-18" for r in tw["z25k2"]["rows"]), tw["z25k2"]["rows"])
    check("b. the PC-off week (Nov 9-13) says why (bot not running) and the grade is not an A", "bot not running" in json.dumps(ws[2]["twin"]) and ws[2]["grade"]["letter"] != "A")
    check("b. this week's grade = process only: quiet + matching, Rapid's 7-day clock at 1 day = B (money is not in the letter)", w0["grade"]["letter"] == "B" and any(r["k"] == "Money" for r in w0["grade"]["rows"]))
    check("b. payout (ATLAS 401 of its $1,350 first payout at MFFU's minimum, e6-minfirst; best day 128% = not yet OK), 7-day clock (Rapid warn), waiting-for (2 bots)",
          w0["payout"]["profit"] == 401 and w0["payout"]["ratio_ok"] is False and (w0["payout"]["ask"], w0["payout"]["at"]) == (250.0, 1350.0) and 900 < w0["payout"]["need"] < 1000
          and any(k["lvl"] == "warn" for k in w0["clock"]) and len(w0["waiting"]["bots"]) == 2, (w0["payout"], w0["clock"]))
    check("b. order-flow week (paper rows) + today's line; BLITZ off + paper-only wording", w0["of"]["rows_n"] > 0 and "OF paper" in w0["of"]["today"]["line"] and "paper" in w0["blitz"]["text"].lower())
    check("b. next week: Dec 4 jobs report listed (calendar file)", any("Payrolls" in e["title"] for e in w0["next"]["events"]), w0["next"])
    s = json.dumps(doc)
    check("b. no account number / broker account name / key anywhere in the file", not re.search(r"MFFU[A-Z]{4,}|\.\.\.\d{4}|…\d{4}|\"l4\"|svk|\"sg\"", s), re.findall(r"MFFU\w+|\.\.\.\d{4}|…\d{4}", s)[:5])
    check("b. file < 180 KB", len(s.encode()) < 180_000, len(s))
    # the glog ring grows across builds (the feed holds only the last 3 per bot)
    l2 = json.loads(json.dumps(lite))
    l2["glog"] = {"lit": [["10:10", "Swept Asia high 26,420 (0.2 ATR deep; ✗ LIT needs 0.5)"]], "atlas": []}
    doc2 = W.build(now=NOW + 1500, offline=True, lite=l2, prev=doc)
    live = doc2["weeks"][0]["rejected"]["live"]
    check("b. the rejected-setup ring keeps the old live rows and adds the new (3 rows) with the idm code spelled out", len(live) == 3 and any("no inducement" in g["text"] for g in live), [g["text"] for g in live])
    W.replay_day = lambda d: None                       # every day file aged out: never "matched", never a free A
    gone = W.build(now=NOW, offline=True, lite=lite, prev={})["weeks"]
    check("b. no backtest file for a week: every account says 'not checked', the grade is '-' (it said 'the twin took no trade' and gave an A)",
          all(a["checked"] is False and a["verdict"].startswith("not checked") for w in gone for a in w["twin"]) and gone[2]["grade"]["letter"] == "-"
          and not any("twin did not" in r["text"] for w in gone for a in w["twin"] for r in a["rows"]), (gone[2]["grade"], gone[1]["twin"][0]))
    W.replay_day = lambda d: days.get(d)
    off = W.build(now=NOW, offline=True, lite={}, prev={})
    check("b. no feed: still builds, says what is missing, no waiting / payout invented", off["weeks"][0]["waiting"] is None and off["weeks"][0]["payout"] is None and any("live feed" in m for m in off["sources"]["missing"]), off["sources"])
    return doc, off


NODE = r"""
const C = require(process.argv[2]); const doc = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const out = {};
out.emptyPick = C.pick({}, 'x'); out.emptyHero = C.hero(null); out.emptyGrade = C.gradeView(null); out.emptyRej = C.rejectedEmpty(null);
out.def = C.pick(doc, 'nope').key; out.pk = C.pickerRows(doc, doc.weeks[1].key, Date.parse('2026-11-27T21:00:00Z')).map(p => [p.label, p.active]);
out.usd = [C.usd(514.18), C.usd(-112.8), C.usd(0), C.usd(null), C.usd(-5, false), C.usd(1234567)]; out.r = [C.r(6.635), C.r(-1.04), C.r(null)];
out.hero = C.hero(doc.weeks[0]); out.hero1 = C.hero(doc.weeks[1]); out.dots = C.dayDots(doc.weeks[0]).map(d => d.tone);
out.pay = C.payoutPct(doc.weeks[0].payout); out.age = [C.age(1000, 1000 + 30).text, C.age(1000, 1000 + 7200).level, C.age(1000, 1000 + 200000).level];
out.card = C.cardTitle({side: 'short', qty: 2, setup: 'MACD'}); out.when = C.cardWhen({day: '2026-11-18', in_hm: '04:50', out_hm: '05:08'});
out.tw = [C.twinStatus('missed').e, C.twinStatus('weird').t]; out.why = C.whyBar([{why: 'a', n: 4, n_would: 2, would: 1.5, wins: 1}, {why: 'b', n: 2, n_would: 0, would: 0, wins: 0}]);
out.clock = C.clockRows([{name: 'x', left: 1, lvl: 'warn', due: 'd'}, {name: 'y', left: 5, lvl: 'ok'}, {name: 'z'}]).map(c => c.tone + '|' + c.text);
console.log(JSON.stringify(out));
"""


def part_c(doc):
    import tempfile
    d = tempfile.mkdtemp()
    drv, dj = os.path.join(d, "drv.js"), os.path.join(d, "doc.json")
    open(drv, "w").write(NODE)
    json.dump(doc, open(dj, "w"))
    r = subprocess.run(["node", drv, os.path.join(NQ, "weekcore.js"), dj], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("c. node ran", False, r.stderr[-400:]); return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    check("c. empty doc: no throw; an honest 'no week data' hero, 'No grade' view, 'no setups' line", o["emptyPick"] is None and o["emptyHero"]["empty"] and "No week data" in o["emptyHero"]["line"] and o["emptyGrade"]["empty"] and "No setups" in o["emptyRej"], o["emptyHero"])
    check("c. default week = this week; picker: This week / Last week / dated, the chosen one active", o["def"] == doc["weeks"][0]["key"] and [p[0] for p in o["pk"]][:2] == ["This week", "Last week"] and [p[1] for p in o["pk"]] == [False, True, False, False], o["pk"])
    check("c. $ and R words", o["usd"] == ["+$514", "-$113", "+$0", "-", "-$5", "+$1,234,567"] and o["r"] == ["+6.6R", "-1.0R", ""], (o["usd"], o["r"]))
    check("c. quiet week hero = $0, flat, 4 stat tiles; Nov 16 week hero is a dollar sum", o["hero"]["big"] == "$0" and o["hero"]["tone"] == "flat" and len(o["hero"]["stats"]) == 4 and o["hero1"]["big"].startswith(("+", "-")), (o["hero"], o["hero1"]["big"]))
    check("c. day dots: 5 days, Thanksgiving week shows early-halt days as quiet / past", len(o["dots"]) == 5, o["dots"])
    check("c. payout 30% of the way (401 of the $1,350 first payout); age words; card title + when", o["pay"] == 30 and o["age"][0] == "built just now" and o["age"][1] == "ok" and o["age"][2] == "bad" and "SHORT" in o["card"] and "11/18 04:50→05:08 ET" == o["when"], o)
    check("c. twin status icons; unknown status does not throw; why-bars scale to the biggest", o["tw"][0] == "❌" and o["tw"][1] == "weird" and o["why"][0]["pct"] == 100 and o["why"][1]["pct"] == 50 and "1 of 2" in o["why"][0]["would"], o["why"])
    check("c. clock rows: warn at 1 day left is 'bad', ok is ok, missing data says so", o["clock"][0].startswith("bad|") and o["clock"][1].startswith("ok|") and "no clock data" in o["clock"][2], o["clock"])


SIZES = """() => { const bad = []; for (const e of document.querySelectorAll('body *')) { if (e.closest('script,style') ) continue;
  const own = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()); if (!own) continue;
  const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue; const r = e.getBoundingClientRect(); if (!r.width) continue;
  if (parseFloat(cs.fontSize) < 12) bad.push(e.className + ':' + parseFloat(cs.fontSize)); } return bad.slice(0, 6); }"""


def part_d(doc):
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)"); return
    shots = "--shots" in sys.argv
    bad_doc = json.loads(json.dumps(doc)); bad_doc["weeks"] = []
    runs = [("full-390", 390, 844, doc), ("full-1440", 1440, 900, doc), ("empty-390", 390, 844, bad_doc), ("error-390", 390, 844, None)]
    for name, w, h, dd in runs:
        srv, origin = AK.serve({"/nq/week_review.json": json.dumps(dd) if dd is not None else None})
        try:
            with AK.browser() as br:
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h)
                p.goto(f"{origin}/nq/week.html?at=2026-11-27T21:00:00Z")   # day-appqa: the fixture's Friday (This / Last week follow the clock)
                p.wait_for_function("document.getElementById('app').dataset.state !== 'loading'", timeout=60000)
                p.wait_for_timeout(500)
                o = p.evaluate("""() => ({ state: document.getElementById('app').dataset.state, hero: document.getElementById('hero').textContent, picks: document.querySelectorAll('.wk-pick').length,
                  secs: [...document.querySelectorAll('.wk-card')].map((e) => e.id), trades: document.querySelectorAll('.wk-trade').length, grade: !!document.querySelector('#grade .wk-grade-l'),
                  gradeLast: document.querySelector('.wk-card:last-of-type') === document.getElementById('grade'), chip: document.getElementById('src').textContent,
                  big: (document.querySelector('.wk-big') || {}).textContent, txt: document.getElementById('app').textContent })""")
                if name.startswith("full"):
                    need = ["accts", "rejected", "twin", "waiting", "clock", "of", "next", "grade"]   # BLITZ hidden: no card (fix-blitzpublic)
                    check(f"d. {name}: every section drawn (accounts, rejected, missed vs backtest, waiting, clock + payout, order flow, next week, grade; no BLITZ card) + 4 week buttons",
                          o["state"] == "ready" and o["picks"] == 4 and all(s in o["secs"] for s in need) and "blitz" not in o["secs"], (o["secs"], o["picks"]))
                    check(f"d. {name}: quiet week says so, $0 big number, a Grade card with a letter, the rejected-setups card on the page",
                          ("Quiet week" in o["hero"] or "No live trades" in o["hero"]) and o["big"] == "$0" and o["grade"] and "Setups the bots rejected" in o["txt"], o["hero"][:120])
                    check(f"d. {name}: no account number on the page", not re.search(r"MFFU[A-Z]{4,}|\.\.\.\d{4}|…\d{4}", o["txt"]))
                    p.click(".wk-pick:nth-child(2)")
                    p.wait_for_timeout(300)
                    o2 = p.evaluate("() => ({ big: document.querySelector('.wk-big').textContent, trades: document.querySelectorAll('.wk-trade').length, on: document.querySelector('.wk-pick.on b').textContent, txt: document.getElementById('app').textContent, waiting: !!document.getElementById('waiting').firstChild })")
                    check(f"d. {name}: tap 'Last week' = the Nov 16 week (trade cards with a why line, Zlarior -$129, the missed Rapid trade, no 'waiting' card for a past week)",
                          o2["on"] == "Last week" and o2["trades"] >= 4 and "LOST" in o2["txt"] and "-$129" in o2["txt"] and "Missed" in o2["txt"] and not o2["waiting"], (o2["big"], o2["trades"]))
                    p.click(".wk-pick:nth-child(3)")
                    p.wait_for_timeout(300)
                    t3 = p.evaluate("() => document.getElementById('app').textContent")
                    check(f"d. {name}: tap the Nov 9 week = the PC-off weeks's misses explained", "bot not running" in t3)
                    p.click(".wk-pick:nth-child(1)")
                    p.wait_for_timeout(200)
                elif name.startswith("empty"):
                    check("d. empty-390: no weeks = state 'empty' + an honest 'No week data yet' hero, no throw", o["state"] == "empty" and "No week data yet" in o["hero"] and o["picks"] == 0, o)
                else:
                    check("d. error-390: week_review.json missing = 'No data' chip + a plain error line", "No data" in o["chip"] and "Could not read" in o["hero"], o)
                bad = p.evaluate(SIZES)
                check(f"d. {name}: no text under 12 px, taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                      not bad and not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (bad, AK.taps(p)[:4], off[:3], errs[:3]))
                if shots:
                    os.makedirs(SHOTS, exist_ok=True)
                    p.screenshot(path=os.path.join(SHOTS, f"week-{name}.png"), full_page=True)
                ctx.close()
        finally:
            srv.shutdown()


def part_e():
    """12-16 (owner: "add all of those data things"): carry-forward of past feed cards (PC off = no "at" block), the reviewed trades'
    lines + what break-even saved, break-even exits counted as their own (not wins)."""
    from tools import week_review as W
    days = ["2026-12-14", "2026-12-15", "2026-12-16"]
    base = {"day": "2026-12-15", "mode": "live", "src": "feed", "exit": "BE", "r": 0.001}
    c1 = dict(base, acct="z50k", side="SHORT", qty=1, in_hm="03:50", in_t=1797324600, entry=26415.5, stop=26476.5, usd=0.1, why="x")
    c2 = dict(base, acct="z50k", side="LONG", qty=3, in_hm="06:25", in_t=1797333900, entry=26380.25, stop=26340.75, usd=0.3, why="x")
    led = dict(base, acct="z50k", side="LONG", qty=1, in_hm="09:00", src="ledger", usd=50.0)
    old = dict(base, acct="z50k", side="LONG", qty=1, in_hm="09:00", day="2026-12-01", usd=10.0)
    tod = dict(base, acct="z50k", side="LONG", qty=1, in_hm="04:00", day="2026-12-16", usd=10.0)
    prev = {"weeks": [{"accounts": [{"trades": [c1, c2, led, old, tod]}]}]}
    got = W.carried_cards(prev, days, "2026-12-16", [])
    check("e. PC off: the previous file's feed cards for past days come back (2 break-evens on one account/day both kept)",
          sorted((c["side"], c["in_hm"]) for c in got) == [("LONG", "06:25"), ("SHORT", "03:50")], got)
    check("e. carry-forward skips ledger cards, days outside the window and today", all(c["src"] == "feed" and c["day"] == "2026-12-15" for c in got))
    again = W.carried_cards(prev, days, "2026-12-16", [dict(c1)])
    check("e. a card already there (same account / day / time / side) is not doubled", len(again) == 1 and again[0]["side"] == "LONG", again)
    rv = {"reviews": [{"day": "2026-12-15", "hm": "06:25", "side": "LONG", "pv": 2, "exit": "BE", "text": "Ran then fell: without break-even it would have lost {nobe}."}]}
    import tempfile
    rp = os.path.join(tempfile.mkdtemp(), "rv.json")
    with open(rp, "w") as fh:
        json.dump(rv, fh)
    cards = [dict(c2, why="x"), dict(c2, acct="z25k2", qty=2, why="x", exit=None), dict(c1, why="x")]
    W.add_reviews(cards, rp)
    check("e. review line: 3 MNQ on the 50K -> 'would have lost -$237', kept as be_saved 237; 2 MNQ on the 25K #2 -> -$158",
          "-$237" in cards[0]["review"] and cards[0]["be_saved"] == 237.0 and "-$158" in cards[1]["review"] and cards[1]["be_saved"] == 158.0, cards[:2])
    check("e. a card whose exit the feed lost gets the review's (BE -> the FLAT line); a card with no review stays as it was",
          cards[1]["why"].startswith("FLAT:") and "Review:" in cards[1]["why"] and "review" not in cards[2] and cards[2]["why"] == "x", cards[1:])
    fills = [{"src": "live", "ak": "z50k", "bot": "LIT", "side": "LONG", "t": 1797333900, "e": 26381.67, "s": 26340.75, "tg": 26696.25, "q": 3},
             {"src": "live", "ak": "atlas25f", "bot": "ATLAS", "side": "SHORT", "t": 1797324600, "e": 26416.0, "s": 26476.5, "q": 1},
             {"src": "live", "ak": "z50k", "bot": "ATLAS", "side": "SHORT", "t": 1797324600, "e": 26415.5, "s": 26476.5, "q": 1}]
    lrows = [{"acct": "z50k", "day": "2026-12-15", "qty": 3, "entry_t": 1797333900, "exit_t": 1797335460, "pnl": 0.3, "reason": "BE"},
             {"acct": "z50k", "day": "2026-12-15", "qty": 1, "entry_t": 1797324600, "exit_t": 1797332700, "pnl": 0.1, "reason": "BE"},
             {"acct": "atlas25", "day": "2026-12-15", "qty": 1, "entry_t": 1797324600, "exit_t": 1797332700, "pnl": 0.1, "reason": "BE"},
             {"acct": "z25k2", "day": "2026-12-15", "qty": 1, "entry_t": 1797324600, "exit_t": 1797332700, "pnl": 0.1, "reason": "BE", "dir": -1}]
    lc = W.cards_from_ledger(lrows, fills)
    check("e. ledger rows with no dir / prices (12-15): side, strategy and prices from the live fill (06:25 = LIT LONG, not LIT SHORT; "
          "03:50 on the 50K = ATLAS); a row with its own dir keeps it; no fill = no side, never a made-up SHORT",
          [(c["bot"], c["side"], c["entry"]) for c in lc] == [("LIT", "LONG", 26381.67), ("ATLAS", "SHORT", 26415.5), ("ATLAS", "SHORT", 26416.0), ("LIT", "SHORT", None)]
          and W.cards_from_ledger([dict(lrows[0], entry_t=1797000000)], fills)[0]["side"] is None, lc)
    nb = W.name_bots([{"acct": "z25k2", "bot": None, "side": "LONG", "in_t": 1797333900, "exit": "BE"},
                      {"acct": "z25k2", "bot": None, "side": "LONG", "in_t": 1797000000, "exit": "BE"}], fills)
    check("e. a feed card with no strategy takes the same signal's (12-15 06:25 on the 25K #2 = LIT); no matching fill = left empty",
          [c["bot"] for c in nb] == ["LIT", None], nb)
    sig = {"src": "live", "bot": "ATLAS", "m": "MACD", "side": "LONG", "t": 1796196600, "xt": 1796214120, "e": 27257.25, "s": 27236.25, "tg": 27427.5, "k": "TARGET", "r": 8.0}
    fl = [dict(sig, ak="z50k", q=3, usd=1014.3), dict(sig, ak="z25k2", q=1, usd=338.1), dict(sig, ak="rapid25", q=1, usd=338.1), dict(sig, ak="atlas25f", q=2, usd=676.2),
          dict(sig, ak="z50k", src="backtest", usd=9.0), dict(sig, ak="rapid2", acct="acctrb2", usd=9.0), dict(sig, ak="rapid2", bot="BL" + "ITZ", usd=9.0), dict(sig, ak="new_3f2a1c", usd=9.0),
          dict(sig, ak="z50k", t=1700000000, usd=9.0)]
    fc = W.cards_from_fills(fl, ["2026-12-02"], [{"acct": "rapid", "in_t": 1796196660}])
    check("e. fills no build saw (12-02): one card per ACCOUNT on a copied signal, not one per signal; the Rapid's feed card is not doubled; "
          "backtest rows, a hidden bot's tag, an unknown account and other days never show",
          [(c["acct"], c["usd"], c["bot"], c["side"], c["in_hm"], c["qty"]) for c in fc] == [("z50k", 1014.3, "ATLAS", "LONG", "02:30", 3), ("z25k2", 338.1, "ATLAS", "LONG", "02:30", 1),
                                                                                         ("atlas25", 676.2, "ATLAS", "LONG", "02:30", 2)], fc)
    rc = [{"acct": "atlas25", "mode": "live", "in_t": 1796196600, "usd": 676.2, "r": 7.77, "exit": "TARGET"}, {"acct": "rapid", "mode": "live", "in_t": 1796196600, "usd": 338.1}]
    W.real_cards(rc)
    check("e. Dec 2 on the funded account is NinjaTrader's -$1 (stop moved by hand), never the booked +$676.20; the other accounts keep their win", rc[0]["usd"] == -1.0 and rc[1]["usd"] == 338.1, rc)
    with open(os.path.join(NQ, "week_review.json"), encoding="utf-8") as fh:
        pub = json.load(fh)
    shown = [(c["acct"], c["in_t"], c["usd"]) for w in pub["weeks"] for a in w["accounts"] for c in a["trades"] if c.get("mode") == "live" and c.get("in_t")]
    pdays = {x["d"] for w in pub["weeks"] for x in w["days"]}
    lost = [f["id"] for f in W.live_fills() if f["day"] in pdays and W.fill_acct(f) != "unknown"
            and not any(a == W.fill_acct(f) and abs(t - f["t"]) <= 120 and abs(u - f["usd"]) < 0.02 for a, t, u in shown)]
    check("e. the published week_review.json holds every live fill of trading/trades.json in its four weeks, same $", not lost, lost)
    rv2 = os.path.join(tempfile.mkdtemp(), "rv2.json")
    with open(rv2, "w") as fh:
        json.dump(rv, fh)
    W.add_reviews(lc, rv2)
    check("e. the 06:25 ledger card now gets its review and break-even saving (3 MNQ x 40.92 pts x $2 = $245.52)",
          lc[0].get("be_saved") == 245.52 and "Review:" in lc[0]["why"], lc[0])
    hl = W.headline({"totals": {"n": 5, "wins": 0, "losses": 0, "flat": 5, "be_saved": 749.0, "usd": 0.8, "twin_trades": 0, "missed": 0, "setups_rejected": 0}})
    check("e. headline: break-evens are their own count, plus what break-even saved",
          hl == "5 live trades: 0 won, 0 lost, 5 at break-even, +$1 net across the accounts. Break-even saved about $749 vs the original stops.", hl)
    pw = {"built": "2026-12-15 21:01 ET", "weeks": [{"key": "2026-12-14", "payout": {"profit": 744.0}, "clock": [{"name": "ATLAS 25K"}],
                                                      "accounts": [{"id": "atlas25", "now": {"bal": 744.0}}, {"id": "z50k"}]}]}
    ws = [{"key": "2026-12-14", "current": True, "payout": None, "clock": None, "accounts": [{"id": "atlas25", "now": None}, {"id": "z50k", "now": None}]}]
    W.keep_live_blocks(ws, pw)
    check("e. PC off: this week's last known payout, 7-day clocks and balances stay, marked 'as of' the last build",
          ws[0]["payout"] == {"profit": 744.0} and ws[0]["clock"] and ws[0]["accounts"][0]["now"] == {"bal": 744.0}
          and ws[0]["accounts"][1]["now"] is None and ws[0]["asof"] == "2026-12-15 21:01 ET", ws)
    ws2 = [{"key": "2026-12-21", "current": True, "payout": None, "clock": None, "accounts": []}]
    W.keep_live_blocks(ws2, pw)
    check("e. a new week never takes last week's numbers", ws2[0]["payout"] is None and "asof" not in ws2[0], ws2)
    # 12-28: the owner traded every account by hand while the PC was silent
    H = {"day": "2026-12-28", "n": 2, "next": "2027-01-04"}
    ck = lambda: {"feed_t": None, "weeks": [{"clock": None}, {"clock": [{"name": "ATLAS 25K", "last_fill": "2026-12-21", "hard": "2026-12-28", "lvl": "bad"}, {"name": "rapid2", "last_fill": "2026-12-22", "hard": "2026-12-29", "lvl": "warn"}]}]}
    d1 = ck()
    n1, again = W.by_hand(d1, H), W.by_hand(d1, H)
    check("e. every account traded by hand: both clocks move to Jan 4, once, marked with 5 PM ET that day",
          n1 == 2 and again == 0 and all(c["last_fill"] == "2026-12-28" and c["hard"] == "2027-01-04" and c["lvl"] == "ok" and c["hand"] == 1798495200 for c in d1["weeks"][1]["clock"]), d1)
    d2, d3 = ck(), dict(ck(), feed_t=1798495200 + 60)
    check("e. one of two by hand, a PC post after that day, or no hand day at all: nothing moves",
          W.by_hand(d2, dict(H, n=1)) == 0 and W.by_hand(d3, H) == 0 and W.by_hand(d2, {}) == 0 and d2["weeks"][1]["clock"][0]["hard"] == "2026-12-28", (d2, d3))
    d4 = {"weeks": [{"clock": None}, {"clock": None}]}
    check("e. a new week built with the PC silent keeps the last known clocks", W.carry_clock(d4, d1) and len(d4["weeks"][0]["clock"]) == 2 and not W.carry_clock(ck(), d1), d4)
    with open(os.path.join(ROOT, "research", "livegap", "trade_reviews.json"), encoding="utf-8") as fh:
        rr = json.load(fh)
    check("e. the repo's trade_reviews.json parses: every review has day / hm / side / text",
          rr["reviews"] and all(all(r.get(k) for k in ("day", "hm", "side", "text")) for r in rr["reviews"]))


def main():
    part_a()
    doc, _ = part_b()
    part_c(doc)
    part_d(doc)
    part_e()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
