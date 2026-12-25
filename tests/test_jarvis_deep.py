"""JARVIS Deep + AETHER retired (2026-12-20, owner: "Start phase 2 finish Jarvis"; phases 4 and 5 of the JARVIS plan).

    python -X utf8 -m tests.test_jarvis_deep            (static + node, ~5 s, no network, no browser)
    python -X utf8 -m tests.test_jarvis_deep --build    (+ an offline build of the Claude-app page in a temp folder: needs npx esbuild)

a. jarvis/deep-brain.js (node, a fixture model): narrow questions answer from the records with sources; open ones ("should ...") go to
   Claude; the packet has the accounts and the rules and no secrets; docs search finds the payout rule; the website hand-off is a
   claude.ai/new link with the rules, the data and the question, under 8,000 characters.
b. tools/jarvis_deep.py: the page template's markers, the config goes in as JSON (no "<"), the bundle goes in without a "</script",
   know.json is one record per line, the docs pack is privacy-masked (no owner name / email / handle, no private file, the coders'
   manual left out), Personal files never enter the snapshot list; the capabilities object is the one in docs/JARVIS_DEEP.md and
   holds no tool that sends or deletes.
c. the page (tools/jarvis_deep/page.html + deep.js): every element deep.js reads exists; title, search line, viewport tag; light and
   dark tokens; no gold, no purple background; "Send to Claude Code" only after an in-page confirm, through fire_trigger alone
   (no page is ever given send_message); never trades, arms or sizes (no such words as actions).
d. AETHER retired: aether/ keeps only a redirect to the JARVIS tab; its old modules and builder are gone; the map and the JARVIS tab
   link JARVIS Deep instead of the preview.
f. tests/test_jarvis_deep_brain.mjs (node): the desk's tools, the number check, web without private words, think hard, his apps, memory.
The screen itself: tests/test_jarvis_deep_page.cjs (a browser and a mock Claude; run by --build when node has playwright).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
WEB = AK.WEB
DEEP = os.path.join(ROOT, "tools", "jarvis_deep")

NODE = r"""
import * as B from './tools/web_public/jarvis/deep-brain.js';
const R = { et: (t) => ({ hm: '9:30 AM', md: 'Dec 20' }), ago: (s) => Math.round(s / 60) + ' min ago', usd: (x, s) => (x == null ? '-' : (s && x > 0 ? '+' : '') + '$' + Math.round(x).toLocaleString('en-US')),
  usd0: (x, s) => (x == null ? '-' : (s && x > 0 ? '+' : '') + '$' + Math.round(x).toLocaleString('en-US')), priorities: () => [{ text: 'Rapids need a trade', due: 'Tue' }], brief: () => [{ t: 'Market opens 6 PM.' }] };
const m = { now: 1766226600, headline: 'Bots are live and flat.', pc: { state: 'flat', label: 'Live · flat', sub: 'market closed', heardT: 1766226000 },
  accounts: [{ name: 'Zlarior 50K', bot: 'lit', kind: 'eval', balance: 51456, profit: 1456, toGo: 1544, goalWord: 'to pass', room: 1377 },
             { name: 'ATLAS funded', kind: 'funded', balance: 532, profit: 532, toGo: 818, goalWord: 'to first payout', room: 649 }],
  atlas: { balance: 532, toGo: 818 }, trades: [], money: { paid: 0, spent: 600, net: -600, sim: 3200 }, events: [{ title: 'CPI', dayWord: 'Tue', at: '8:30 AM' }], decisions: { n: 2, top: [{ q: 'Turn on the ATLAS break-even stop?' }] }, ops: { has: true, text: 'All good' } };
const know = [{ d: 'docs/ACCOUNT_RULES.md', h: 'ATLAS payouts', x: 'The first payout is $250 at $1,350 on a 25K funded account.' }, { d: 'STRATEGY.md', h: 'LIT', x: 'Stops 1 tick beyond the sweep.' }];
const acc = B.answer('how are my accounts', m, R, { bot: 'Zlarior' });
const open = B.answer('should I turn on the break-even stop?', m, R, {});
const pay = B.answer('how close is ATLAS to payout?', m, R, {});
const pk = B.packet(m, R, { bot: 'Zlarior' });
const s1 = B.searchKnow('payout 25K minimum', know), s2 = B.searchKnow('zzqx', know);
const rd = B.readKnow('ACCOUNT_RULES', '', know);
const url = B.handoffUrl('Plan my strategy week', m, R, {}, 'Gamma: calm.');
const big = B.handoffUrl('x'.repeat(2000), m, R, {}, 'What JARVIS answered: ' + 'the Rapids are armed but missing from NinjaTrader; '.repeat(80));
console.log(JSON.stringify({ acc, open, pay, pk, s1, s2, rd, url, big, rules: B.RULES, empty: B.answer('brief me', null, R, {}) }));
"""


def node_brain():
    r = subprocess.run(["node", "--input-type=module", "-e", NODE], capture_output=True, text=True, timeout=60, cwd=ROOT)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("a. deep-brain.js runs in node", False, (r.stdout + r.stderr)[-400:])
        return
    acc = o["acc"] or {}
    check("a. a narrow question answers from the records, with the PC report as its source",
          "Zlarior 50K $51,456" in acc.get("text", "") and "$1,544 to pass" in acc.get("text", "") and any("PC report" in s for s in acc.get("sources", [])), acc)
    check("a. an open question ('should ...') is left to Claude (no records answer)", o["open"] is None, o["open"])
    check("a. the payout answer uses MFFU's rule ($250 at $1,350; balance counted from $0)", "$250" in o["pay"]["text"] and "$1,350" in o["pay"]["text"], o["pay"])
    check("a. no data yet: says it is loading, invents nothing", "loading" in o["empty"]["text"].lower(), o["empty"])
    pk = o["pk"]
    check("a. the packet: accounts, money buckets, the rules; JARVIS never trades/arms/sizes", "Zlarior 50K" in pk and "drawdown room $1,377" in pk
          and "not real money" in pk and "never places trades" in pk, pk[:300])
    check("a. docs search finds the payout rule; nonsense finds nothing; read returns the section",
          o["s1"] and o["s1"][0]["doc"] == "docs/ACCOUNT_RULES.md" and o["s2"] == [] and "$1,350" in o["rd"], (o["s1"][:1], o["s2"]))
    u = o["url"]
    from urllib.parse import unquote
    q = unquote(u.split("?q=", 1)[-1])
    check("a. hand-off: a claude.ai/new link with the rules, the data and the question, under 8,000 characters",
          u.startswith("https://claude.ai/new?q=") and "You are JARVIS" in q and "Zlarior 50K" in q and "Question: Plan my strategy week" in q
          and "Gamma: calm." in q and len(u) < 8000, len(u))
    big = o["big"]
    check("a. hand-off: a huge question + answer still makes a link of at most 7,000 characters (the data part shrinks; the rules and question stay)",
          len(big) <= 7000 and "You%20are%20JARVIS" in big and "Question%3A%20xxx" in big, len(big))
    check("a. the rules: plain words, no invented numbers, never trades / arms / sizes, sim profit is not money",
          all(k in o["rules"] for k in ("Never invent numbers", "cannot place trades", "not real money")), o["rules"][:200])


def builder():
    from tools import jarvis_deep as J, site_privacy as sp
    tpl = open(os.path.join(DEEP, "page.html"), encoding="utf-8").read()
    html = J.page("const a = '</script>'; export {};", {"trigger": "t<x>", "built": 1})
    check("b. the template has its two markers; the config goes in as JSON with no raw '<'; the bundle never closes the script early",
          "/*CFG*/" in tpl and "<!--BUNDLE-->" in tpl and '"trigger":"t\\u003cx>"' in html and "'<\\/script>'" in html
          and html.count("</script>") == html.count("<script"), html[-200:])
    check("b. the built page is a whole UTF-8 document (published as a file, nothing else names its encoding)",
          html.startswith("<!DOCTYPE html>") and '<meta charset="utf-8">' in html[:200] and html.count("<body>") == 1 and html.rstrip().endswith("</html>"), html[:200])
    doc = open(os.path.join(ROOT, "docs", "JARVIS_DEEP.md"), encoding="utf-8").read()
    m = re.search(r"```json\n(.*?)```", doc, re.S)
    check("b. docs/JARVIS_DEEP.md holds the exact capabilities object of the builder", bool(m) and json.loads(m.group(1)) == J.CAPABILITIES)
    tools = {t for x in J.CAPABILITIES["mcp"]["servers"] for t in x["tools"]}
    check("b. no declared tool sends mail, deletes, or writes to Notion", tools == {"search_threads", "get_thread", "create_draft", "notion-search", "notion-fetch",
          "notion-calendar-list-events", "fire_trigger"}, sorted(tools))
    lj = J.lines_json([{"d": "a", "x": "<b>"}, {"d": "b", "x": "y"}])
    check("b. know.json: one JSON array, one record per line, no raw '<'", json.loads(lj) == [{"d": "a", "x": "<b>"}, {"d": "b", "x": "y"}]
          and lj.count("\n") == 4 and "<" not in lj, lj)
    paths = J.hub_paths()
    check("b. the snapshot carries the data hubs (nq/hubs/*.json) and never a Personal file", any(p.startswith("nq/hubs/") for p in paths)
          and not any("personal" in p.lower() for p in paths), paths[:6])
    know, left_out = J.knowledge()
    text = " ".join(k["x"] for k in know).lower()
    vals = [v for _, v in sp.canaries(git=True)]
    vals += [v.split("@")[0] for v in vals if "@" in v and len(v.split("@")[0]) >= 6]
    check("b. docs pack: 100+ docs, under the cap, the coders' manual left out", len({k["d"] for k in know}) >= 100 and len(text) <= J.KNOW_CAP
          and not any(k["d"] == "docs/CLAUDE_REFERENCE.md" for k in know), f"{len(know)} sections")
    check("b. docs pack: no owner name, email or handle (git canaries + the email user part), no private file",
          not any(v and len(v) >= 4 and v.lower() in text for v in vals) and not any(sp.private_file(k["d"]) for k in know), f"left out {left_out}")
    src = open(os.path.join(ROOT, "tools", "jarvis_deep.py"), encoding="utf-8").read()
    live = open(os.path.join(WEB, "renaissance", "ren-live.js"), encoding="utf-8").read()
    check("b. the build takes ren-live.js's network refresh loop out of its copy (the line it removes is still there)", J.REN_LOOP in live and "REN_LOOP" in src)


def page_static():
    tpl = open(os.path.join(DEEP, "page.html"), encoding="utf-8").read()
    js = open(os.path.join(DEEP, "deep.js"), encoding="utf-8").read()
    br = open(os.path.join(DEEP, "brain.js"), encoding="utf-8").read()
    ids = set(re.findall(r"\$\('([A-Za-z0-9_-]+)'\)", js))
    have = set(re.findall(r'\bid="([^"]+)"', tpl))
    check(f"c. every element deep.js reads ({len(ids)}) is on the page", ids and ids <= have, sorted(ids - have))
    check("c. title + search line + viewport-fit tag; light and dark tokens; a body background",
          tpl.startswith("<title>JARVIS Deep</title>") and 'name="claude:search"' in tpl and 'name="claude:viewport-fit-sides"' in tpl
          and "light-dark(" in tpl and ":root[data-theme=dark]" in tpl and "background:var(--bg)" in tpl)
    low = tpl.lower()
    check("c. no gold (no gold / champagne / amber words or gold hexes) and no purple background",
          not re.search(r"gold|champagne|#d4af37|#c9a227|#ffd700|#b8860b|#e6c87a", low) and not re.search(r"background[^;]*(#a855f7|#7c3aed|purple|violet)", low))
    check("c. Send to Claude Code: an in-page confirm first, then only fire_trigger on Claude Code Remote; an unclear outcome is never resent",
          "openConfirm" in js and "'Claude Code Remote'" in js and "send_message" not in js and "'fire_trigger'" in js
          and set(re.findall(r"tryTool\('([a-z_]+)'", js)) == {"fire_trigger"} and "Not sure it arrived" in js)
    check("c. Claude calls: tools only where limits() offers them, no cache with tools, every error code has plain words",
          "lim.tools" in br and "cache = false" in br and all(c in js for c in ("not_granted", "rate_limited", "refused", "cancelled")))
    check("c. never an action that trades, arms or sizes (only the plain-words limits say those words)",
          not re.search(r"(place_?order|arm_?bot|set_?size|live phrase)", js, re.I))
    check("c. Phase 2/3 in Deep: Personal + Google answered as Private (no Send, no Claude), fix-it runs on the snapshot's time with the bot light's pure checks",
          "c_(gcal|gmail|work|bills|dates|personal)" in js and "priv = how === 'Private'" in js and "!q || priv" in js
          and "import BOTLIGHT from '../renaissance/botlight.js'" in js and "SNAP.t" in js and "feed: () => null" in js)


def aether_retired():
    ae = os.path.join(WEB, "aether")
    left = sorted(os.listdir(ae)) if os.path.isdir(ae) else []
    ix = open(os.path.join(ae, "index.html"), encoding="utf-8").read() if "index.html" in left else ""
    check("d. aether/ keeps only index.html, a redirect to the JARVIS tab", left == ["index.html"] and "renaissance/more.html" in ix
          and ("location.replace" in ix or "http-equiv=\"refresh\"" in ix), left)
    gone = [p for p in ("tools/aether_artifact.py", "tests/test_aether.py", "docs/AETHER.md") if os.path.exists(os.path.join(ROOT, p))]
    check("d. the old builder, its test and its doc are gone (tools/jarvis_deep.py, this test, docs/JARVIS_DEEP.md replace them)",
          not gone and os.path.isfile(os.path.join(ROOT, "docs", "JARVIS_DEEP.md")), gone)
    rooms = open(os.path.join(WEB, "renaissance", "rooms.js"), encoding="utf-8").read()
    more = open(os.path.join(WEB, "renaissance", "more.html"), encoding="utf-8").read()
    check("d. the map and the JARVIS tab no longer link the preview; the JARVIS tab links JARVIS Deep (the Claude app)",
          "../aether/" not in rooms and "../aether/" not in more and re.search(r'href="https://claude\.ai/artifact/[A-Za-z0-9]+"[^>]*>.*?JARVIS Deep', more, re.S))


def brain_node():
    r = subprocess.run(["node", os.path.join("tests", "test_jarvis_deep_brain.mjs")], capture_output=True, text=True, timeout=120, cwd=ROOT)
    bad = [x for x in r.stdout.splitlines() if x.startswith("FAIL")]
    check("f. the desk, the brain, his apps, memory and voice in node: " + (r.stdout.strip().splitlines() or ["no output"])[-1], r.returncode == 0 and not bad, "\n".join(bad)[:800] or r.stderr[-400:])


def build_offline():
    out = tempfile.mkdtemp(prefix="jdeep-test-")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "jarvis_deep.py"), out, "--offline"], capture_output=True, text=True, timeout=600, cwd=ROOT)
    pg = os.path.join(out, "page")
    ok = r.returncode == 0 and all(os.path.isfile(os.path.join(pg, f)) for f in ("index.html", "snapshot.json", "know.json", "data/index.json", "data/find.json"))
    check("e. --build: an offline build writes the page, the snapshot, the docs and the dashboards' data", ok, (r.stdout + r.stderr)[-400:])
    if not ok:
        return
    h = open(os.path.join(pg, "index.html"), encoding="utf-8").read()
    check("e. --build: the page carries the bundle and the config, no ?v= imports left",
          '<script type="module">' in h and "window.JARVIS_DEEP_CFG = {" in h and not re.search(r"from\"\.[^\"]*\?v=", h))
    ix = json.load(open(os.path.join(pg, "data", "index.json"), encoding="utf-8"))
    pub = json.load(open(os.path.join(out, "publish.json"), encoding="utf-8"))
    miss = [f["src"] for f in ix["files"].values() if not os.path.isfile(os.path.join(pg, f["src"]))]
    lost = [f for d in ix["dashboards"] for f in d["files"] if f not in ix["files"]]
    check("e. --build: every dashboard's files are in the folder", len(ix["dashboards"]) >= 40 and not miss and not lost, (len(ix["dashboards"]), miss[:3], lost[:3]))
    check("e. --build: publish.json lists every file once (at most 256) and they exist", 5 < len(pub["files"]) <= 256
          and len({f["as"] for f in pub["files"]}) == len(pub["files"]) == sum(len(F) for _b, _d, F in os.walk(pg)) and all(os.path.isfile(f["path"]) for f in pub["files"]), len(pub["files"]))
    text = "".join(open(os.path.join(b, f), encoding="utf-8").read() for b, _d, F in os.walk(pg) for f in F if f.endswith(".json"))
    check("e. --build: no hidden bot and no email address in the data", not re.search(r"blitz", text, re.I) and not re.search(r"[\w.]+@(gmail|icloud|yahoo|outlook|hotmail)\.com", text, re.I))
    r = subprocess.run(["node", os.path.join("tests", "test_jarvis_deep_page.cjs"), pg], capture_output=True, text=True, timeout=240, cwd=ROOT)
    if "Cannot find module 'playwright'" in r.stderr:
        print("  (screen test skipped: node has no playwright here)")
        return
    bad = [x for x in r.stdout.splitlines() if x.startswith("FAIL")]
    check("e. --build: the screen with a mock Claude: " + (r.stdout.strip().splitlines() or ["no output"])[-1], r.returncode == 0 and not bad, "\n".join(bad)[:800] or r.stderr[-400:])


if __name__ == "__main__":
    node_brain()
    builder()
    page_static()
    aether_retired()
    brain_node()
    if "--build" in sys.argv:
        build_offline()
    AK.finish()
