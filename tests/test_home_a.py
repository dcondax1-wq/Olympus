"""HOME = THE MOUNTAIN (owner 2026-12-25 "Put Mountain live", his pick of four): renaissance/home.html + home-a.css / .js.

    python -X utf8 -m tests.test_home_a            (--static: no browser)
a. static: the hooks other code binds to, the pictures' sizes, only links to pages that exist, the first picture is preloaded
b. node: the sentence of the day (sayLine) and the next thing (nowLine): a trade, a payout, the 7-day rule with the bot on / unknown / PC off, paused, closed
d. node: the 7-day rule's last days at 15 New York times, PC off and with a post (12-26: Monday read 'PC silent', Thursday pointed at Jan 4)
c. browser 402 x 874: seven picture tiles with one fact each, one video at a time, 44 px taps, no sideways scroll at 320 / 402 / 768 / 1280, light + dark,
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
IDS = ["trading", "data", "jarvis", "planner", "money", "agency", "personal"]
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
    miss = [i for i in ("wname", "wdate", "wnow", "wfind", "wres", "wchart", "wstack", "wall", "walln", "pfcard", "pfcLine", "pfcSpark", "pfcTrack", "forge") if f'id="{i}"' not in h]
    check("a. every hook of the old Home is on the page (name, date, next thing, find, chart, tiles, every page, Spider Picks, the film)", not miss and "data-botlight" in h, miss)
    refs = {r.split("#")[0].split("?")[0] for r in re.findall(r"(?:href|src)[=:] ?[\"']([^\"'#:$]+\.(?:html|css|js|webp)[^\"']*)", h + js)}
    gone = [r for r in sorted(refs) if not os.path.exists(os.path.normpath(os.path.join(REN, r)))]
    check(f"a. all {len(refs)} files and pages it names exist", len(refs) > 20 and not gone, gone)
    kb = lambda f: os.path.getsize(os.path.join(REN, "assets", f)) / 1024
    check("a. the hero: picture < 250 KB, loop < 3.5 MB; each tile: picture < 80 KB, loop < 800 KB",
          kb("hs-home-a.webp") < 250 and kb("hs-home-a.mp4") < 3500 and all(kb(f"hs-home-a-{i}.webp") < 80 and kb(f"hs-home-a-{i}.mp4") < 800 for i in IDS))
    check("a. the first picture is preloaded and nothing comes from another site, except the Inter font today's Home loads too", any("hs-home-a.webp" in t and "preload" in t for t in re.findall(r"<link[^>]+>", h)) and not re.search(r'(?:src|href)="https?://(?!fonts\.(?:googleapis|gstatic)\.com)', h) and not re.search(r'<script[^>]+https?:', h))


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
          o["on"]["s"] == o["off"] == "Needs the bot on before 3:15\u00a0PM\u00a0ET." and o["unk"] == "Needs the bot on that day.", o)
    check("b. the sentence: closed says when it reopens; paused says until when; a loss is said plainly; a live trade first; no data is no claim",
          o["s1"]["t"] == "The market is closed for Christmas" and "Sun 6:00 PM" in o["s1"]["s"] and "no strategy trades until Tue Jan 5" in o["s2"]["t"] and o["s3"]["t"] == "Down $120 today"
          and "trade is on" in o["s4"]["t"] and "$85" in o["s4"]["s"] and o["s5"]["t"] == "The market is open", o)


def deadlines():
    """12-26: MFFU's last days to trade on the big card, with the PC off and with a real post (the page's own model + nowLine, at a fake New York time)"""
    src = """
import fs from 'node:fs'; import { pathToFileURL } from 'node:url';
const [REN] = process.argv.slice(2), R = await import(pathToFileURL(REN + '/ren-live.js').href), js = fs.readFileSync(REN + '/home-a.js', 'utf8'), num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const nowLine = new Function('num', js.slice(js.indexOf('/*NOW:'), js.indexOf('/*END NOW*/')) + ';return nowLine;')(num);
const N = [['atlas', 'ATLAS 25K', 28], ['rapid', 'Rapid EOD 25K', 28], ['b25k_2', 'Zlarior 25K #2', 29], ['mffu50k_eval', 'Zlarior 50K', 29], ['rapid2', 'rapid2', 29]], all = N.map((n) => n[1]);
const review = { weeks: [{ clock: N.map(([, name, d]) => ({ name, last_fill: `2026-12-${d - 7}`, hard: `2026-12-${d}`, on: true })) }] }, by = '3:15 PM ET';
const goals = { week: [{ date: '2026-12-28', what: 'x', k7: { names: all.slice(0, 2), before: by } }, { date: '2026-12-29', what: 'x', k7: { names: all.slice(2), before: by, if: "Monday's trades were missed" } },
  { date: '2026-12-31', what: 'x', k7: { names: all, before: by, act: true } }, { date: '2027-01-04', what: 'x', k7: { names: all, before: by, if: "Thursday's trades were missed" } }] };
const off = { days: ['2026-12-26', '2026-12-27'] }, sec = (s) => Date.parse(s + ':00-05:00') / 1000;
const post = (t, hard, act, armed) => ({ t: t - 60, pc: { running: true, position: false, model_state: 'paused' }, pc_verdict: { code: 'OK', t: t - 60 }, reporter: { t: t - 60, nt: true, market_open: true, problems: [] },
  ar: Object.fromEntries(N.map((n) => [n[0], [1, armed]])), ep: { until: sec('2027-01-05T00:00'), label: 'Tue Jan 5', ka: true }, mf: { a: N.map((n) => ({ id: n[0], nm: n[1], eq: [0, 100] })) }, k7: { a: N.map((n) => ({ id: n[0], nm: n[1], hard: hard || `2026-12-${n[2]}`, act, on: true })) } });
const at = (s, p) => { const t = sec(s), m = R.model({ home: null, lite: p ? post(t, ...p) : null, review: p ? null : review, goals, off, board: { accounts: [['zlarior', 51238], ['atlas', 25429]].map(([key, balance]) => ({ key, balance, src: 'PC last report', src_t: t - 86400 })) }, bars: [] }, t), l = nowLine(m, [{ text: 'his task' }], 'LIT', ''); return { t: l.t, s: l.s, tone: l.tone, head: m.headline, pr: R.priorities(m)[0].text, ev: m.events.filter((e) => e.kind === 'own').map((e) => [e.date, e.time, e.title]) }; };
console.log(JSON.stringify({ sat: at('2026-12-26T18:00'), sun: at('2026-12-27T20:00'), mon11: at('2026-12-28T11:00'), mon1450: at('2026-12-28T14:50'), mon1530: at('2026-12-28T15:30'), mon17: at('2026-12-28T17:00'), tue: at('2026-12-29T10:00'), thu: at('2026-12-31T15:00'), jan4: at('2027-01-04T10:00'),
  on: at('2026-12-28T11:00', ['', '2026-12-28', 1]), unarmed: at('2026-12-28T11:00', ['', '2026-12-28', 0]), done: at('2026-12-28T16:30', ['2027-01-04', '2026-12-31', 1]), thuOn: at('2026-12-31T15:00', ['2027-01-04', '2026-12-31', 1]), wedOn: at('2026-12-30T17:00', ['2027-01-04', '2026-12-31', 1]), thuDone: at('2026-12-31T16:30', ['2027-01-07', '2027-01-06', 1]) }));"""
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as f:
        f.write(src)
    r = subprocess.run(["node", f.name, REN], capture_output=True, text=True, timeout=30)
    os.unlink(f.name)
    if r.returncode:
        return check("d. node runs the model and the big card", False, r.stderr[-500:])
    o = json.loads(r.stdout.replace("\u00a0", " "))
    two = lambda k: [o[k]["t"], o[k]["s"]]  # noqa: E731
    check("d. PC off, Mon Dec 28, 11:00 and 14:50: the deadline is the big card, never 'PC silent'",
          two("mon11") == two("mon1450") == ["2 accounts need a trade today", "The PC is off. Bot on before 3:15 PM ET."] and o["mon11"]["tone"] == "bad", [o["mon11"], o["mon1450"]])
    check("d. 15:30: 15 minutes past the time it still says what helps; 17:00: check those two, and the 3 of tomorrow",
          two("mon1530")[1] == "The PC is off. Bot on right now: the trades stop at 3:48 PM ET." and two("mon17") == ["Check 2 accounts in the MFFU app", "Today was the last day to trade and no trade is reported. 3 more need one tomorrow: bot on before 3:15 PM ET."], [o["mon1530"], o["mon17"]])
    check("d. days are New York dates: Sunday 8 PM says tomorrow (UTC is Monday already), Saturday the date",
          two("sun") == ["2 accounts need a trade tomorrow", "The PC is off. Bot on before 3:15 PM ET tomorrow."] and two("sat") == ["2 accounts need a trade by Mon Dec 28", "Needs the bot on before 3:15 PM ET."], [o["sun"], o["sat"]])
    check("d. Tue Dec 29 and Mon Jan 4 count only when the trade before was missed, and say so",
          two("tue") == ["3 accounts may need a trade today", "Only if Monday's trades were missed. The PC is off. Bot on before 3:15 PM ET."]
          and two("jan4") == ["5 accounts may need a trade today", "Only if Thursday's trades were missed. The PC is off. Bot on before 3:15 PM ET."], [o["tue"], o["jan4"]])
    check("d. Thu Dec 31: the day the bot trades, never only Jan 4; PC on = keep it on, PC off = bot on",
          two("thuOn") == ["Keep the PC on: 5 accounts trade today at 3:33 PM", "The bot does it by itself. Leave the PC and bot on until 4 PM ET."]
          and two("thu") == ["5 accounts need a trade today", "The PC is off. Bot on before 3:15 PM ET. Last day: Mon Jan 4."] and two("wedOn")[0] == "Keep the PC on: 5 accounts trade tomorrow at 3:33 PM", [o["thuOn"], o["thu"], o["wedOn"]])
    check("d. PC on Monday: all five trade at 3:33 PM; a bot that is on but not armed is no promise",
          two("on")[0] == "Keep the PC on: 5 accounts trade today at 3:33 PM" and two("unarmed") == ["2 accounts need a trade today", "The bot is on, but not armed. No trade goes out like this. Ask Claude before 3:15 PM ET."], [o["on"], o["unarmed"]])
    check("d. a real post that shows the trades clears the warning, on the card, in the headline and in the list",
          two("done")[0] == two("thuDone")[0] == "his task" and not re.search("today|tomorrow", o["done"]["head"] + o["done"]["pr"]) and all(e[0] > "2026-12-28" for e in o["done"]["ev"]) and all(e[0] >= "2027-01-06" for e in o["thuDone"]["ev"]), [o["done"], o["thuDone"]])
    check("d. the same words lead the headline (JARVIS 'brief me') and the priorities", all(o[k]["head"].startswith(". ".join(two(k))) and o[k]["pr"] == ". ".join(two(k)) for k in ("mon11", "tue", "thu", "jan4")), o["mon11"])
    check("d. the calendar (Planner, week, hub) says 3:15 PM, never 4:00 PM", o["mon11"]["ev"] == [["2026-12-28", "15:15", "Bot on by 3:15 PM: 2 accounts need a trade"], ["2026-12-29", "15:15", "Bot on by 3:15 PM: 3 accounts need a trade, only if Monday's trades were missed"]]
          and o["jan4"]["ev"] == [["2027-01-04", "15:15", "Bot on by 3:15 PM: 5 accounts need a trade, only if Thursday's trades were missed"]], [o["mon11"]["ev"], o["jan4"]["ev"]])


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
    deadlines()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{'FAILED: ' + ', '.join(FAILS) if FAILS else 'all home-a checks passed'}")
    sys.exit(1 if FAILS else 0)
