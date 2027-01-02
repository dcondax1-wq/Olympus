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
g. the guard (fake canaries): a planted mail, name, handle, account id, secret or street stops the build in data and in page code, the
   site's own public address does not; practice samples out, streets masked; face/build.py is used when it is there, today's page when
   not; sub folders (mind/**) keep their path; the site's files come eight at a time, in order, the repo's copy as the fallback.
f. tests/test_jarvis_deep_brain.mjs (node): the desk's tools, the number check, web without private words, think hard, his apps, memory.
The screen itself: tests/test_jarvis_deep_page.cjs (a browser and a mock Claude; run by --build when node has playwright).
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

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


# since 2027-01-01 face/build.py makes the page (its own screen tests: test_p0101_appface_*). The one-bundle page before it is then tested on a small template
NEWFACE = os.path.isfile(os.path.join(DEEP, "face", "build.py"))
OLDPAGE = "<title>JARVIS Deep</title>\n<style>p{margin:0}</style>\n<p>page</p>\n<script>window.JARVIS_DEEP_CFG = /*CFG*/{}/*END CFG*/;</script>\n<!--BUNDLE-->\n"


def old_page():
    return OLDPAGE if NEWFACE else open(os.path.join(DEEP, "page.html"), encoding="utf-8").read()


def builder():
    from tools import jarvis_deep as J, site_privacy as sp
    tpl, tdir = old_page(), tempfile.mkdtemp(prefix="jdeep-tpl-")
    with patched(J, SRC=put(tdir, {"page.html": tpl})):
        html = J.page("const a = '</script>'; export {};", {"trigger": "t<x>", "built": 1})
    shutil.rmtree(tdir, ignore_errors=True)
    check("b. the template has its two markers; the config goes in as JSON with no raw '<'; the bundle never closes the script early",
          "/*CFG*/" in tpl and "<!--BUNDLE-->" in tpl and '"trigger":"t\\u003cx>"' in html and "'<\\/script>'" in html
          and html.count("</script>") == html.count("<script"), html[-200:])
    check("b. the built page is a whole UTF-8 document (published as a file, nothing else names its encoding)",
          html.startswith("<!DOCTYPE html>") and '<meta charset="utf-8">' in html[:200] and html.count("<body>") == 1 and html.rstrip().endswith("</html>"), html[:200])
    doc = open(os.path.join(ROOT, "docs", "JARVIS_DEEP.md"), encoding="utf-8").read()
    m = [json.loads(x) for x in re.findall(r"```json\n(.*?)```", doc, re.S)]
    check("b. docs/JARVIS_DEEP.md holds the exact capabilities objects of both pages, in this order: phone and browser, computer", m == [J.capabilities(), J.capabilities(True)])
    check("b. capabilities: the browser's own listening (speech) beside dictation and tts", all(J.CAPABILITIES.get(k) == {} for k in ("speech", "dictation", "tts", "db", "user")))
    tools = {t for x in J.CAPABILITIES["mcp"]["servers"] for t in x["tools"]}
    check("b. no declared tool sends mail, changes or deletes; Notion only gains a new page or event, after his yes", tools == {"search_threads", "get_thread", "create_draft", "notion-search", "notion-fetch",
          "notion-calendar-list-events", "fire_trigger", "notion-create-pages", "notion-calendar-create-events"}, sorted(tools))
    lj = J.lines_json([{"d": "a", "x": "<b>"}, {"d": "b", "x": "y"}])
    check("b. know.json: one JSON array, one record per line, no raw '<'", json.loads(lj) == [{"d": "a", "x": "<b>"}, {"d": "b", "x": "y"}]
          and lj.count("\n") == 4 and "<" not in lj, lj)
    paths = J.hub_paths()
    check("b. the snapshot carries the data hubs (nq/hubs/*.json) and never a Personal file", any(p.startswith("nq/hubs/") for p in paths)
          and not any("personal" in p.lower() for p in paths), paths[:6])
    know, left_out = J.knowledge()
    text = J.OWN_HOST_RX.sub("<site>", " ".join(k["x"] for k in know)).lower()      # the site's own public address is allowed (J.SITE_HOST)
    vals = [v for _, v in sp.canaries(git=True)]
    vals += [v.split("@")[0] for v in vals if "@" in v and len(v.split("@")[0]) >= 6]
    check("b. docs pack: 100+ docs, under the cap, the coders' manual left out", len({k["d"] for k in know}) >= 100 and len(text) <= J.KNOW_CAP
          and not any(k["d"] == "docs/CLAUDE_REFERENCE.md" for k in know), f"{len(know)} sections")
    check("b. docs pack: no owner name, email or handle (git canaries + the email user part), no private file",
          not any(v and len(v) >= 4 and v.lower() in text for v in vals) and not any(sp.private_file(k["d"]) for k in know), f"left out {left_out}")
    src = open(os.path.join(ROOT, "tools", "jarvis_deep.py"), encoding="utf-8").read()
    live = open(os.path.join(WEB, "renaissance", "ren-live.js"), encoding="utf-8").read()
    check("b. the build takes ren-live.js's network refresh loop out of its copy (the line it removes is still there)", J.REN_LOOP in live and "REN_LOOP" in src)


@contextlib.contextmanager
def patched(obj, **kw):
    old = {k: getattr(obj, k) for k in kw}
    for k, v in kw.items():
        setattr(obj, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(obj, k, v)


def put(folder, files):
    for rel, text in files.items():
        p = os.path.join(folder, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(text)
    return folder


def run_main(J, out, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = J.main([out, *args])
    return rc, buf.getvalue()


def guard_planted(tmp):
    """invented values only; put together here so that no scan of this file trips over them"""
    from tools import jarvis_deep as J, site_privacy as sp
    at = "@" + "gmail.com"
    own = J.SITE_HOST.split(".")[0].rsplit("-", 1)[0]            # the worst case, made up: a canary that also matches inside the site's address
    mail, name, mail2 = "quilltester77" + at, "Quill Testerson", own + at
    fake = [("a git author email", mail), ("a git author name", name), ("a git author email", mail2)]
    page = f"<!DOCTYPE html><html><body><a href='{J.SITE}/renaissance/more.html'>x</a><script>const C={{site:'{J.SITE}'}}</script></body></html>"
    data = json.dumps({"url": J.SITE + "/nq/", "h": J.SITE_HOST + ". Open it."})
    n = [0]

    def look(files):
        n[0] += 1
        return J.guard(put(os.path.join(tmp, f"g{n[0]}"), files))
    with patched(sp, canaries=lambda *a, **k: list(fake)):
        clean = look({"index.html": page, "face3d.js": f"const a='{J.SITE}/x.json';", "data/index.json": data})
        check("g. guard: the site's own public address is no finding, in the page, its code and the data", clean == [], clean)
        plants = {
            "a mail in the data": {"data/a.json": json.dumps({"x": "write to " + mail})},
            "a name in the data": {"data/a.json": json.dumps({"x": "by " + name.upper()})},
            "a name right after a line break": {"know.json": json.dumps([{"x": "Notes\n" + name}])},
            "a name with a dot for the space": {"data/a.json": json.dumps({"x": name.replace(" ", ".")})},
            "a mail's user part (the handle)": {"data/a.json": json.dumps({"x": "ask quilltester77 first"})},
            "the handle after a line break": {"data/a.json": json.dumps({"x": "ask\nquilltester77"})},
            "a mail in the page": {"index.html": page + mail},
            "a name in the page": {"index.html": page + name},
            "a name in the face's code": {"face3d.js": f"const who='{name}'"},
            "the mail that starts like the site's address": {"index.html": page + mail2},
            "that handle alone": {"index.html": page + f"<i>{own}</i>"},
            "that handle as a repo": {"data/a.json": json.dumps({"x": "github.com/" + J.SITE_HOST.split(".")[0] + "/thing"})},
            "the site's address inside another one": {"index.html": page + f"https://{J.SITE_HOST}.evil.example/"},
            "an account id in the data": {"data/a.json": json.dumps({"x": "MFFUEVBLDR" + "123456789"})},
            "an account id in the page": {"index.html": page + "MFFUEVBLDR" + "123456789"},
            "a secret in the data": {"data/a.json": json.dumps({"x": "ghp_" + "a1B2" * 9})},
            "a secret in the page": {"index.html": page + "ghp_" + "a1B2" * 9},
            "a street address in the data": {"data/a.json": json.dumps({"x": "12 Maple " + "Street"})},
            "the hidden bot in the data": {"data/a.json": json.dumps({"x": "BL" + "ITZ"})},
        }
        got = {k: look(v) for k, v in plants.items()}
        missed = [k for k, v in got.items() if not v]
        check(f"g. guard: every planted private thing is found ({len(plants)})", not missed, missed)
        said = " ".join(x for v in got.values() for x in v).lower()
        check("g. guard: a finding names file and kind, never the value", not any(v in said for v in (mail, name.lower(), "quilltester77", own, "123456789", "a1b2a1b2")), said[:300])

        # main(): the same through the whole builder, with a small pretend data set
        src = put(os.path.join(tmp, "src"), {"page.html": old_page()})
        small = lambda x: ({"t": 1, "site": J.SITE, "dashboards": [], "files": {"nq/a.json": {"src": "data/nq__a.json"}}}, {"nq/a.json": {"x": x}}, [{"d": "nq/a.json", "h": ".", "x": "row"}])   # noqa: E731
        base = dict(SRC=src, snapshot=lambda *a: {"t": 1766000000, "raw": {"home": {}}}, knowledge=lambda: ([{"d": "a.md", "h": "A", "x": "text"}], []),
                    bundle=lambda t: ("export const OLD = 1;", ["CONNECT"], []))
        out = os.path.join(tmp, "out")
        with patched(J, dashboards=lambda *a: small("fine"), **base):
            rc, said = run_main(J, out, "--offline", "--trigger", "trig_x")
        pub = json.load(open(os.path.join(out, "publish.json"), encoding="utf-8"))
        html = open(os.path.join(out, "page", "index.html"), encoding="utf-8").read()
        check("g. main without face/build.py: today's page (page.html + the bundle + the config), a clean build", rc == 0 and "const OLD = 1" in html and '"trigger":"trig_x"' in html
              and "privacy check: clean" in said and {f["as"] for f in pub["files"]} == {"index.html", "snapshot.json", "know.json", "data/index.json", "data/find.json", "data/nq__a.json"}, said[-300:])
        for what, x in (("mail", "write to " + mail), ("name", "by " + name)):
            with patched(J, dashboards=lambda *a, x=x: small(x), **base):
                rc, said = run_main(J, out, "--offline")
            check(f"g. main: a planted {what} stops the build: nothing to publish is left, the value is not printed", rc == 1 and "STOPPED" in said and not os.path.exists(os.path.join(out, "page"))
                  and not os.path.exists(os.path.join(out, "publish.json")) and mail not in said and name not in said, said[:300])

        put(src, {"face/build.py": "import json, os\ndef write(folder, cfg):\n"
                  "    assert os.path.isdir(os.path.join(folder, 'data'))\n"
                  "    open(os.path.join(folder, 'index.html'), 'w').write('<!DOCTYPE html><html><head><script type=\"application/json\" id=\"claude-artifacts-manifest\">{\"permissions\":[\"full-access\"]}</script></head>NEWFACE ' + json.dumps(cfg) + '</html>')\n"
                  "    open(os.path.join(folder, 'face3d.js'), 'w').write('export const three = 1;')\n    return ['mind', 'hands']\n"})
        boom = lambda t: (_ for _ in ()).throw(AssertionError("the old bundle ran"))   # noqa: E731
        with patched(J, dashboards=lambda *a: small("fine"), **{**base, "bundle": boom}):
            rc, said = run_main(J, out, "--offline")
        pub = json.load(open(os.path.join(out, "publish.json"), encoding="utf-8"))
        html = open(os.path.join(out, "page", "index.html"), encoding="utf-8").read()
        check("g. main with face/build.py: its write(folder, cfg) makes the page, its extra file is in the publish list, its modules are named", rc == 0 and "NEWFACE" in html
              and f'"trigger": "{J.TRIGGER}"' in html and J.SITE in html and "face3d.js" in {f["as"] for f in pub["files"]} and "modules mind, hands" in said, said[-300:])
        check("g. the page for phone and browser: web search declared, never a permission list for the computer, whatever the face wrote", "claude-artifacts-manifest" not in html
              and "full-access" not in html and pub["capabilities"]["sample"].get("webSearch") is True and "desktop" not in pub["capabilities"] and '"computer"' not in html, html[:300])
        with patched(J, dashboards=lambda *a: small("fine"), **{**base, "bundle": boom}):
            rc, said = run_main(J, out, "--offline", "--computer", "--web-link", "https://claude.ai/artifact/abc123")
        pub2 = json.load(open(os.path.join(out, "publish.json"), encoding="utf-8"))
        html2 = open(os.path.join(out, "page", "index.html"), encoding="utf-8").read()
        check("g. --computer: the other page: one permission list, before every script, the desktop capability, and no web search", rc == 0 and html2.count("claude-artifacts-manifest") == 1
              and html2.index("full-access") < html2.index("NEWFACE") and pub2["capabilities"].get("desktop") == {} and "webSearch" not in pub2["capabilities"]["sample"]
              and '"computer": true' in html2 and pub2["title"] != pub["title"], said[:300])
        check("g. --web-link: the address of the other JARVIS is on the computer's page only; an address elsewhere stops the build", '"webLink": "https://claude.ai/artifact/abc123"' in html2 and "webLink" not in html
              and run_main(J, out, "--offline", "--computer", "--web-link", "https://evil.example/x")[0] == 2)

        put(src, {"face/build.py": "def write(folder, cfg):\n    open(folder + '/index.html', 'w').write('x')\n    open(folder + '/face3d.js', 'w').write('// by " + name + "')\n"})
        with patched(J, dashboards=lambda *a: small("fine"), **{**base, "bundle": boom}):
            rc, said = run_main(J, out, "--offline")
        check("g. main with face/build.py: a name in the face's own files stops the build too", rc == 1 and "face3d.js" in said and not os.path.exists(os.path.join(out, "page")), said[:300])

        # the data copy before the guard
        spx, _can, extra = J._extra_masks()
        d = J.clean_doc("nq/x.json", {"a": f"by {name}, {mail}\n12 Maple " + "Street, open " + J.SITE + "/nq/", "12 Maple " + "Street": [own, 3, None, True]}, spx, extra)
        t = json.dumps(d)
        check("g. data copy: name, mail, handle and street masked (values, keys, after a line break); the site's own link still works", name not in t and mail not in t and "Maple" not in t
              and J.SITE + "/nq/" in d["a"] and d["<address>"] == ["<private>", 3, None, True], t)


def samples_and_modules(tmp):
    from tools import jarvis_deep as J
    yes = [{"sample": True, "x": 1}, {"demo": True}, {"_about": "made up", "samples": [{"sample": True, "name": "A"}, {"sample": True}]}, [{"sample": True}]]
    no = [{"x": 1}, {"rows": [{"sample": True}, {"real": 1}]}, {"examples": [{"sample": True}], "accounts": {"lit": 1}}, [], None, {"rows": []}, {"sample": 40}]
    check("g. practice samples: marked files and lists of marked records go; real records beside a sample stay", all(J.practice(x) for x in yes) and not any(J.practice(x) for x in no),
          ([J.practice(x) for x in yes], [J.practice(x) for x in no]))
    fac = json.load(open(os.path.join(WEB, "agency", "factory", "samples.json"), encoding="utf-8"))
    check("g. agency/factory/samples.json (invented clients with streets) is out twice: by its name and by its marks", J.practice(fac) and bool(J.NOT_DATA.search("agency/factory/samples.json")))

    src = put(os.path.join(tmp, "src3"), {
        "deep.js": "import './brain.js?v=3';\nimport { mind } from './mind/index.js?v=2';\nexport { mind };", "brain.js": "export const top = 1;",
        "mind/index.js": "import { top } from '../brain.js?v=3';\nimport * as now from '../../jarvis/now.js';\nexport * from './brain.js';\nexport const mind = [top, now];\nexport const late = () => import('./sub/far.js');",
        "mind/brain.js": "export const inner = 2;", "mind/sub/far.js": "import '../../brain.js';"})
    t = os.path.join(tmp, "tree")
    with patched(J, SRC=src):
        seen = J._copy_tree(t, "deep/mods.js", "export const A = 1;")
        J._copy_tree(t, J.ENTRY, None, seen)
    rd = lambda rel: open(os.path.join(t, rel), encoding="utf-8").read() if os.path.isfile(os.path.join(t, rel)) else ""   # noqa: E731
    check("g. module copy: sub folders keep their path (mind/brain.js is not brain.js), '../' and '../../jarvis/' resolve, ?v= is gone",
          {"deep/deep.js", "deep/brain.js", "deep/mind/index.js", "deep/mind/brain.js", "deep/mind/sub/far.js", "jarvis/now.js"} <= seen
          and "top = 1" in rd("deep/brain.js") and "inner = 2" in rd("deep/mind/brain.js") and rd("jarvis/now.js") and "?v=" not in rd("deep/mind/index.js") + rd("deep/deep.js"), sorted(seen))
    today = J._copy_tree(os.path.join(tmp, "tree2"), "deep/mods.js", "")
    with patched(J, SRC=put(os.path.join(tmp, "src4"), {f: open(os.path.join(DEEP, f), encoding="utf-8").read() for f in os.listdir(DEEP) if f.endswith(".js")})):
        J._copy_tree(os.path.join(tmp, "tree2"), J.ENTRY, None, today)
    if not NEWFACE:                                           # the new deep.js reads them through the face's own parts
        check("g. module copy: today's modules are all there", {"deep/" + f for f in ("deep.js", "brain.js", "desk.js", "extras.js", "apps.js")} <= today, sorted(today))


def fetching():
    from tools import jarvis_deep as J
    lock, now, most = threading.Lock(), [0], [0]

    def slow(site, rel, timeout=20, from_repo=None):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.002 * (int(rel) * 7 % 11))                # the answers come back in another order than they were asked
        with lock:
            now[0] -= 1
        return {"n": rel}
    rels = [str(i) for i in range(60)]
    with patched(J, fetch_json=slow):
        got = J.fetch_all("https://x", iter(rels))
    check("g. fetch: several at a time (at most eight), the order asked is the order kept", got == [(r, {"n": r}) for r in rels] and 1 < most[0] <= 8 == J.FETCHERS, most[0])
    miss = []
    got = dict(J.fetch_all("http://127.0.0.1:9", ["business/goals.json", "nq/no-such-file.json"], False, miss))
    check("g. fetch: no answer from the site = the repo's copy, and the builder knows which", got["business/goals.json"] == J._repo_json("business/goals.json") is not None
          and got["nq/no-such-file.json"] is None and miss == ["business/goals.json"], miss)
    one = J.rooms()[:1]
    jitter = lambda site, rel, timeout=20, from_repo=None: (time.sleep(0.001 * (len(rel) % 5)), J._repo_json(rel))[1]   # noqa: E731
    with patched(J, rooms=lambda: one, fetch_json=jitter, hub_paths=lambda: ["nq/hubs/news.json", "nq/hubs/edge.json"]):
        a, b = J.dashboards(J.SITE, False, 1766000000), J.dashboards(J.SITE, True, 1766000000)
    check("g. fetch: the same data gives the same files in the same order, fetched or read", json.dumps(a) == json.dumps(b) and len(a[1]) >= 2, (list(a[1])[:4], list(b[1])[:4]))
    keys = {k for f in a[0]["files"].values() for k in f}
    check("g. data/index.json says only page, file and age", set(a[0]) == {"t", "site", "dashboards", "files"} and keys <= {"src", "t", "asof", "cut"}, sorted(keys))


def new_page_static():
    """what must hold whoever makes the page: every script of ours that goes into it"""
    js = {os.path.relpath(os.path.join(b, f), DEEP): open(os.path.join(b, f), encoding="utf-8").read() for b, d, F in os.walk(DEEP) for f in F if f.endswith(".js") and "vendor" not in b}
    calls = lambda rx: sorted({f for f, t in js.items() if re.search(rx, t)})   # noqa: E731
    check("c. no script of the page can message a chat or send a mail: one task starter is the only door out", not calls(r"['\"](send_message|send_email|send_mail|reply_all|create_trigger|update_trigger)['\"]")
          and calls(r"'fire_trigger'"), calls(r"['\"](send_message|send_email|send_mail|reply_all|create_trigger|update_trigger)['\"]"))
    check("c. no script of the page has an action that trades, arms or sizes", not calls(r"(?i)\b(place_?order|arm_?bot|set_?size)\b"), calls(r"(?i)\b(place_?order|arm_?bot|set_?size)\b"))
    print("  (the page before face/build.py: its own screen checks are skipped; the new screen has test_p0101_appface_* and test_p0101_apphands_page)")


def page_static():
    if NEWFACE:
        return new_page_static()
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
    from tools import jarvis_deep as J
    tmp = tempfile.mkdtemp(prefix="jdeep-mind-")
    src = put(os.path.join(tmp, "src"), {f: open(os.path.join(DEEP, f), encoding="utf-8").read() for f in os.listdir(DEEP) if f.endswith((".js", ".html"))})
    put(src, {"mind/index.js": "import * as B from '../brain.js';\nimport * as now from '../../jarvis/now.js';\nexport const MIND = ['mind-is-in', Object.keys(B).length, Object.keys(now).length];\nwindow.MIND = MIND;"})
    open(os.path.join(src, "deep.js"), "a", encoding="utf-8").write("\nimport './mind/index.js';\n")
    os.makedirs(os.path.join(tmp, "b"))
    try:
        if not NEWFACE:
            with patched(J, SRC=src):
                js, _have, mods = J.bundle(os.path.join(tmp, "b"))
            check("e. --build: today's bundle takes mind/** in when deep.js imports it", "mind-is-in" in js and "deep/mind/index.js" in mods, mods)
    except Exception as e:  # noqa: BLE001
        check("e. --build: today's bundle takes mind/** in when deep.js imports it", False, e)
    shutil.rmtree(tmp, ignore_errors=True)
    out = tempfile.mkdtemp(prefix="jdeep-test-")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "jarvis_deep.py"), out, "--offline"], capture_output=True, text=True, timeout=600, cwd=ROOT)
    pg = os.path.join(out, "page")
    ok = r.returncode == 0 and all(os.path.isfile(os.path.join(pg, f)) for f in ("index.html", "snapshot.json", "know.json", "data/index.json", "data/find.json"))
    said = r.stdout
    check("e. --build: an offline build writes the page, the snapshot, the docs and the dashboards' data", ok, (r.stdout + r.stderr)[-400:])
    if not ok:
        return
    h = open(os.path.join(pg, "index.html"), encoding="utf-8").read()
    check("e. --build: the page carries its code and the config, no ?v= imports left",
          (J.TRIGGER in h and "<script" in h if NEWFACE else '<script type="module">' in h and "window.JARVIS_DEEP_CFG = {" in h) and not re.search(r"from\"\.[^\"]*\?v=", h))
    ix = json.load(open(os.path.join(pg, "data", "index.json"), encoding="utf-8"))
    pub = json.load(open(os.path.join(out, "publish.json"), encoding="utf-8"))
    miss = [f["src"] for f in ix["files"].values() if not os.path.isfile(os.path.join(pg, f["src"]))]
    lost = [f for d in ix["dashboards"] for f in d["files"] if f not in ix["files"]]
    check("e. --build: every dashboard's files are in the folder", len(ix["dashboards"]) >= 40 and not miss and not lost, (len(ix["dashboards"]), miss[:3], lost[:3]))
    check("e. --build: publish.json lists every file once (at most 256) and they exist", 5 < len(pub["files"]) <= 256
          and len({f["as"] for f in pub["files"]}) == len(pub["files"]) == sum(len(F) for _b, _d, F in os.walk(pg)) and all(os.path.isfile(f["path"]) for f in pub["files"]), len(pub["files"]))
    text = "".join(open(os.path.join(b, f), encoding="utf-8").read() for b, _d, F in os.walk(pg) for f in F if f.endswith(".json"))
    check("e. --build: no hidden bot and no email address in the data", not re.search(r"blitz", text, re.I) and not re.search(r"[\w.]+@(gmail|icloud|yahoo|outlook|hotmail)\.com", text, re.I))
    if NEWFACE:
        check("e. --build: the mind is in the page, not the small stand-in", "modules" in said and "mind" in said, said[-400:])
        return
    r = subprocess.run(["node", os.path.join("tests", "test_jarvis_deep_page.cjs"), pg], capture_output=True, text=True, timeout=240, cwd=ROOT)
    if "Cannot find module 'playwright'" in r.stderr:
        print("  (screen test skipped: node has no playwright here)")
        return
    bad = [x for x in r.stdout.splitlines() if x.startswith("FAIL")]
    check("e. --build: the screen with a mock Claude: " + (r.stdout.strip().splitlines() or ["no output"])[-1], r.returncode == 0 and not bad, "\n".join(bad)[:800] or r.stderr[-400:])


if __name__ == "__main__":
    node_brain()
    builder()
    work = tempfile.mkdtemp(prefix="jdeep-unit-")
    try:
        guard_planted(work)
        samples_and_modules(work)
        fetching()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    page_static()
    aether_retired()
    brain_node()
    if "--build" in sys.argv:
        build_offline()
    AK.finish()
