"""The Audit + Ops & Data pages of Aegis (tools/web_public/aegis/audit.html, ops.html; night-d-ops 2026-12-10): real lane files through one generic renderer.

  a. static: the files, no markup from data, no network, no fixture under a real lane name, every fixture follows the Site JSON contract and is < 200 KB
  b. the pure cores in node (researchcore.js, opscore.js): junk safety, separate ARGUS signals, "not in the post" is never a guess
  c. Chromium 390 x 844: every fixture renders without errors (4 finding kinds with distinct chips, tables scroll INSIDE their card, no sideways page scroll),
     a missing real file = a calm "not run yet" card, ARGUS shows separate signals from a laid-in post, the Aegis home links both pages
    python -X utf8 -m tests.test_aegis_research            (--static: parts a and b only)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "aegis")
LANES = ("summary", "autopsy", "litbase", "regime", "fleet", "health", "livegap", "brainacc", "coverage", "market_state")


def test_static():
    need = ("audit.html", "ops.html", "audit.js", "ops.js", "research.js", "researchcore.js", "opscore.js", "research.css")
    check("a. the files: " + ", ".join(need), all(os.path.isfile(os.path.join(D, n)) for n in need), [n for n in need if not os.path.isfile(os.path.join(D, n))])
    data = os.path.join(D, "data")
    names = sorted(os.listdir(data)) if os.path.isdir(data) else []
    check("a. aegis/data holds ONLY <lane>.fixture.json fixtures from this lane (real names are the research lanes' files)", all(n.endswith(".fixture.json") or n in {f"{l}.json" for l in LANES} for n in names), names)
    check("a. a fixture exists for every lane", all(f"{l}.fixture.json" in names for l in LANES), names)
    bad = []
    for l in LANES:
        p = os.path.join(data, f"{l}.fixture.json")
        if not os.path.isfile(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        if os.path.getsize(p) > 200_000 or d.get("v") != 1 or d.get("lane") != l or d.get("status") not in ("done", "partial", "insufficient_data") or "FIXTURE" not in d.get("title", ""):
            bad.append(l)
    check("a. every fixture follows the envelope (v 1, lane, status, labelled FIXTURE, < 200 KB)", not bad, bad)
    src = "".join(AK.read(os.path.join(D, n)) for n in need if n.endswith(".js"))
    code = re.sub(r"//[^\n]*", "", src)
    check("a. no markup from data, no network beyond the lane files, no storage, no cookies",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|document\.cookie|https?://", code), "")
    for n in ("researchcore.js", "opscore.js"):
        c = re.sub(r"//[^\n]*", "", AK.read(os.path.join(D, n)))
        check(f"a. {n} is pure (no document / window / fetch), Safari 16 safe", not re.search(r"\bdocument\.|\bwindow\.|\bfetch\(|\(\?<[=!]|\.at\(", c))
    html = AK.read(os.path.join(D, "audit.html")) + AK.read(os.path.join(D, "ops.html"))
    check("a. both pages: one h1 each, viewport-fit=cover, the kit and Aegis css, a polite status line", html.count("<h1") == 2 and html.count("viewport-fit=cover") == 2 and html.count('role="status"') == 2 and html.count("aegis.css") == 2 and html.count("research.css") == 2)
    check("a. the Aegis home links both pages", 'href="audit.html"' in AK.read(os.path.join(D, "index.html")) and 'href="ops.html"' in AK.read(os.path.join(D, "index.html")))
    cat = AK.read(os.path.join(AK.WEB, "olympus", "gate-catalog.js"))
    check("a. both pages are SPOTS in gate-catalog.js", "'aegis/audit.html'" in cat and "'aegis/ops.html'" in cat)


HARNESS = r"""
Promise.all([import(process.argv[2]), import(process.argv[3])]).then(([R, O]) => {
  const o = {}, fs = require('fs');
  const fx = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
  const n = R.normalize(fx, 'autopsy');
  o.norm = [n.lane, n.status, n.cards.length, n.tables.length, n.findings.map((f) => f.kind), n.next.length, n.files];
  o.junk = [R.normalize(null), R.normalize('x'), R.normalize({ v: 2 }), R.normalize([], 'a')];
  const j = R.normalize({ v: 1, title: '<img src=x onerror=1>', cards: 'no', tables: [{ columns: ['a'], rows: [['1', '2', '3'], 'bad'] }], findings: [{ text: 'z', kind: 'weird' }, { text: '' }, 7], files: ['../x', 'https://e.com/a', 'research/a.md'], status: 'zzz' }, 'fleet');
  o.clean = [j.title, j.cards.length, j.tables[0].rows, j.findings, j.files, j.status, j.lane];
  o.verdict = ['VALID STRATEGY LOSS', 'REJECT', 'PROMISING BUT UNVALIDATED', 'ADOPT? (owner yes)', 'INVALID SIGNAL', '', 'HEALTHY'].map(R.verdictLevel);
  o.age = [R.ageText(0, 30000), R.ageText(0, 7200000), R.ageText(null), R.isOld(0, 4 * 86400000), R.isOld(0, 86400000)];
  const now = 1790000600, lite = { t: 1790000000, pc: { running: true }, reporter: { t: 1790000500, server: true, nt: false, market_open: true, problems: ['nt_down'] }, ar: { lit: [1, 1], atlas: [1, 0], blitz: [0, 0] }, pc_verdict: { code: 'FEED', reason: 'no bars' } };
  const a = O.argusSignals(lite, now), by = Object.fromEntries(a.rows.map((r) => [r.id, [r.value, r.level]]));
  o.argus = [by.reporter, by.bot, by.beat, by.bars, by.nt, by.version, a.arm.map((r) => [r.id, r.value]), a.argus];
  const e = O.argusSignals({}, now), eb = Object.fromEntries(e.rows.map((r) => [r.id, r.value]));
  o.empty = [eb.bot, eb.nt, eb.bars, eb.version, eb.position, O.argusSignals(null).none];
  const g = O.argusSignals({ reporter: { t: now }, argus: { state: 'recovering', incidents: [{ t: 5, text: 'x' }, 'bad'] } }, now).argus;
  o.watch = [g.state, g.level, g.known, g.incidents.length, O.argusSignals({ argus: { state: 'WAT' } }, now).argus.known];
  console.log(JSON.stringify(o));
});
"""


def test_cores():
    p = os.path.join(AK.ROOT, "tests", "_aegis_research_harness.cjs")
    fx = os.path.join(D, "data", "autopsy.fixture.json")
    try:
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run(["node", p, "file://" + os.path.join(D, "researchcore.js"), "file://" + os.path.join(D, "opscore.js"), fx], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        check("b. node is not installed: cores skipped", True)
        return
    finally:
        if os.path.exists(p):
            os.remove(p)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        check("b. the node harness ran", False, (r.stdout + r.stderr)[-600:])
        return
    check("b. normalize: the fixture keeps its cards, tables, the 4 finding kinds in order, next steps, files", o["norm"][:3] == ["autopsy", "done", 4] and o["norm"][3] == 1 and o["norm"][4] == ["evidence", "math", "hypothesis", "unverified"] and o["norm"][5] == 2, o["norm"])
    check("b. junk (null, a string, v 2, an array) is not an envelope -> the 'not run yet' card", o["junk"] == [None, None, None, None], o["junk"])
    check("b. odd input is cleaned: no cards from a string, extra cells cut, an unknown kind = unverified, empty / non-object findings dropped, web or .. paths dropped, an odd status = partial",
          o["clean"][1] == 0 and o["clean"][2] == [["1"]] and o["clean"][3] == [{"text": "z", "kind": "unverified"}] and o["clean"][4] == ["research/a.md"] and o["clean"][5] == "partial" and o["clean"][6] == "fleet", o["clean"])
    check("b. verdict colours: loss/promising/adopt? are cautious, reject/invalid are red, healthy green", o["verdict"] == ["ok", "bad", "warn", "warn", "bad", "info", "ok"], o["verdict"])
    check("b. ages in words; a report is old after 3 days", o["age"] == ["just now", "2 h ago", "time unknown", True, False], o["age"])
    a = o["argus"]
    check("b. ARGUS signals are separate: reporter 1.7 min, bot running, beat, bars FEED STALE (bad), NinjaTrader no (bad), version 'not in the post' (warn), armed per bot",
          a[0][1] == "ok" and a[1] == ["running", "ok"] and a[2][1] == "ok" and a[3] == ["FEED STALE", "bad"] and a[4] == ["no", "bad"] and a[5] == ["not in the post", "warn"]
          and a[6] == [["ar_lit", "armed"], ["ar_atlas", "on, not armed"]], a)   # 2026-12-10: a hidden bot (BLITZ) never gets a row
    e = o["empty"]
    check("b. an empty post never invents a signal: every one says 'not in the post'; no post at all = none", e[:5] == ["not in the post"] * 5 and e[5] is True, e)
    check("b. the watchdog state is checked against the nine known words; unknown words are flagged", o["watch"] == ["RECOVERING", "warn", True, 1, False], o["watch"])


def go(p, origin, page, q, hook):
    p.goto(f"{origin}/aegis/{page}{q}")
    p.wait_for_function(f"window.{hook} && window.{hook}.ready()", timeout=30000, polling=200)
    p.wait_for_timeout(300)


def lane_probe(p):
    return p.evaluate("""() => { const l = document.querySelector('#lane'); const sc = [...document.querySelectorAll('.rs-scroll')];
      return { st: document.querySelector('#lane').dataset.state, h2: (l.querySelector('h2') || {}).textContent || '', fixture: !!l.dataset.fixture, chips: [...l.querySelectorAll('.rs-find .rs-chip')].map((c) => c.className.split(' ').find((x) => x.startsWith('k-'))),
        cards: l.querySelectorAll('.rs-card').length, tbl: sc.length, empty: l.querySelectorAll('.rs-empty').length, inner: sc.map((s) => s.scrollWidth >= s.clientWidth), over: sc.every((s) => s.getBoundingClientRect().right <= innerWidth + 1) }; }""")


def test_page():
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("c. page tests skipped: no Playwright", True)
        return
    srv, origin = AK.serve()
    NOREAL = {f"/aegis/data/{l}.json": None for l in LANES}   # 2026-12-10: the real lane files exist now; these checks lay in their absence (404)
    srvN, oN = AK.serve(NOREAL)
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin)
            go(p, origin, "audit.html", "?fixture=1", "AUDIT")
            names = p.evaluate("() => [...document.querySelectorAll('#lanes button')].map((b) => b.dataset.lane)")
            check("c. The Audit (fixture): eight lane buttons (night summary first), each with a verdict chip", names == ["summary", "autopsy", "litbase", "regime", "fleet", "health", "livegap", "brainacc"] and p.evaluate("() => [...document.querySelectorAll('#lanes button')].every((b) => b.querySelector('.rs-chip'))"), names)
            for lane in names:
                p.evaluate("(l) => window.AUDIT.show(l)", lane)
                p.wait_for_timeout(80)
                pr = lane_probe(p)
                check(f"c. {lane} fixture renders: title, FIXTURE label, no sideways page scroll at 390 px, tables scroll inside their card", pr["h2"].startswith("FIXTURE") and pr["fixture"] and AK.no_sideways(p) and pr["over"] and not errs, (pr, errs[:2]))
                AK.shot(p, f"audit-{lane}")
            p.evaluate("() => window.AUDIT.show('autopsy')")
            pr = lane_probe(p)
            check("c. autopsy: 4 cards, a wide table that scrolls inside its card, the four finding kinds each with a distinct chip", pr["cards"] == 4 and pr["tbl"] == 1 and pr["chips"] == ["k-evidence", "k-math", "k-hypothesis", "k-unverified"], pr)
            wide = p.evaluate("() => { const s = document.querySelector('.rs-scroll'); return s.scrollWidth > s.clientWidth; }")
            check("c. the wide table is wider than its card (so it scrolls there) while the page does not", wide and AK.no_sideways(p), wide)
            t = AK.taps(p)
            check("c. every tap target is at least 44 px ", not t, t[:4])
            check("c. nothing off the origin", not off, off[:3])
            ctx.close()

            # real names missing -> calm "not run yet" cards, never an error
            ctx, p, errs, seen, off = AK.page(br, oN)
            go(p, oN, "audit.html", "", "AUDIT")
            pr = lane_probe(p)
            nav = p.evaluate("() => [...document.querySelectorAll('#lanes button')].map((b) => b.textContent)")
            check("c. no real lane file yet: every lane shows a calm 'not run yet' card, the fixture is NOT used, no console error", pr["st"] == "missing" and pr["empty"] == 1 and not pr["fixture"] and all("not run yet" in n for n in nav) and AK.no_sideways(p) and not errs, (pr, nav, errs[:2]))
            ctx.close()

            # a real-name file is shown without the FIXTURE label
            body = open(os.path.join(D, "data", "fleet.fixture.json"), encoding="utf-8").read().replace("FIXTURE: ", "")
            srv2, o2 = AK.serve({**NOREAL, "/aegis/data/fleet.json": body})
            ctx, p, errs, seen, off = AK.page(br, o2)
            go(p, o2, "audit.html", "?lane=fleet", "AUDIT")
            pr = lane_probe(p)
            check("c. a real aegis/data/fleet.json renders as the real thing: not labelled FIXTURE; the other lanes stay 'not run yet'", pr["st"] == "done" and not pr["fixture"] and not pr["h2"].startswith("FIXTURE") and p.evaluate("() => window.AUDIT.has('fleet') && !window.AUDIT.has('autopsy')"), pr)
            ctx.close()
            srv2.shutdown()

            junk = {f"/aegis/data/{k}.json": v for k, v in (("autopsy", "not json"), ("litbase", '{"v":1,"cards":"x","findings":[{"text":"<b>hi</b>","kind":"math"}]}'))}
            srv3, o3 = AK.serve({**NOREAL, **junk})
            ctx, p, errs, seen, off = AK.page(br, o3)
            go(p, o3, "audit.html", "?lane=litbase", "AUDIT")
            tx = p.evaluate("() => [document.querySelector('.rs-find > span:not(.rs-chip)').textContent, !!document.querySelector('.rs-find b')]")
            check("c. a broken file = 'not run yet'; markup in a finding stays text", tx == ["<b>hi</b>", False] and not errs, (tx, errs[:2]))
            ctx.close()
            srv3.shutdown()

            ctx, p, errs, seen, off = AK.page(br, origin)
            go(p, origin, "ops.html", "?fixture=1", "OPS")
            sig = p.evaluate("() => [...document.querySelectorAll('#argusRows li')].map((l) => l.dataset.sig)")
            check("c. Ops (fixture): ARGUS shows separate signals (reporter, bot, server, heartbeat, bars, NinjaTrader, market, position, version), armed per bot, the watchdog state and incident",
                  all(s in sig for s in ("reporter", "bot", "server", "beat", "bars", "nt", "position", "version")) and p.evaluate("() => document.querySelectorAll('#argusArm li').length") == 2
                  and p.evaluate("() => !document.querySelector('#argusBox').hidden && document.querySelector('#argusInc li') !== null"), sig)
            cv = p.evaluate("() => [document.querySelector('#coverage h2').textContent, document.querySelector('#market h2').textContent]")
            check("c. CHRONOS coverage and ATHENA market state render through the same renderer", cv[0].startswith("FIXTURE") and cv[1].startswith("FIXTURE") and AK.no_sideways(p) and not errs, (cv, errs[:2]))
            AK.shot(p, "ops-fixture")
            p.evaluate("() => window.OPS.setLive({ t: 1790000000, pc: { running: false }, reporter: { t: 1790000000, server: false, nt: false, market_open: true, problems: ['bot_down'], why: 'server exited' } }, 1790000100)")
            st = p.evaluate("() => [document.querySelector('#argusRows [data-sig=bot] .v').textContent, document.querySelector('#argusRows [data-sig=bot]').className, document.querySelector('#argusRows [data-sig=nt]').className, !document.querySelector('#argusFlag').hidden, document.querySelector('#argusBox').hidden, document.querySelector('#argusRows [data-sig=why]') !== null]")
            check("c. a bad post: bot stopped, NinjaTrader no, both red and separate; 'needs attention' strip; the 'why' shows; no watchdog box when the post has none", st == ["stopped", "bad", "bad", True, True, True], st)
            p.evaluate("() => window.OPS.setLive(null)")
            nn = p.evaluate("() => document.querySelector('#argusRows').textContent")
            check("c. no post at all: 'no post reachable', nothing guessed", "no post reachable" in nn and AK.no_sideways(p), nn)
            ctx.close()

            ctx, p, errs, seen, off = AK.page(br, oN)
            go(p, oN, "ops.html", "", "OPS")
            miss = p.evaluate("() => document.querySelectorAll('.rs-empty').length")
            check("c. Ops with no real files and the feed unreachable: two calm 'not run yet' cards, ARGUS says no post reachable, no sideways scroll, no console error", miss == 2 and AK.no_sideways(p) and not errs and "no post reachable" in p.evaluate("() => document.querySelector('#argusRows').textContent"), (miss, errs[:2]))
            ctx.close()

            ctx, p, errs, seen, off = AK.page(br, origin)
            AK.open_app(p, origin, "aegis", "?demo=1", hook="AEGIS")
            hl = p.evaluate("() => [document.querySelector('#goAudit').getAttribute('href'), document.querySelector('#goOps').getAttribute('href'), document.querySelector('#goAudit').getBoundingClientRect().height]")
            check("c. the Aegis home has clear 'The Audit' and 'Ops & Data' entries (>= 44 px)", hl[:2] == ["audit.html", "ops.html"] and hl[2] >= 44 and AK.no_sideways(p), hl)
            ctx.close()
    finally:
        srv.shutdown()
        srvN.shutdown()


if __name__ == "__main__":
    test_static()
    test_cores()
    if "--static" not in sys.argv:
        test_page()
    AK.finish()
