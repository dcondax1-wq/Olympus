"""ORACLE, the Data Port's evidence-grounded analyst (day-dp-d 2026-12-14, owner's Data Port Infinity brief, refs 09 + 05):
tools/dp/oracle_build.py -> renaissance/dp/data/oracle_index.json + briefing.json; renaissance/dp/oracle.html (+ oracle.js, oracle.css)
with the pure retrieval module renaissance/dp/oraclecore.js (BM25 + 1-2 hop graph walk over kgraph.json + date filters; no AI model).

    python -X utf8 -m tests.test_dp_oracle          (~1-2 min; the browser part takes /tmp/olympus_browser.lock when run by hand: see below)

a. data + code: --check in step; the index's shape (every record cut from a real repo file, kinds, sources, kg = kgraph.json); the
   briefing = the index's newest records per source window; the hidden bot nowhere; site_privacy --scan 0; ?v= tags; no outside host;
   oraclecore.js pure; never a confidence decimal or an "Uncertainty" number in the page.
b. node, oraclecore.js against the real files: one graph id per note (kgraph.json's nid column read by name from cols, else each vault
   path part slugged and joined by "/", as kgraph_build does; a fixture in another column order), every intent answers, group counts = the
   distinct records in them, every line is cut word for word from its record, every gold node a real note and every edge a real kgraph
   link, relationships walk real links, date filters hold, unknown words land in Insufficient Evidence, the assignment file format.
c. browser (393 x 852 + 375 / 390 / 402 / 430 / 1200): 0 console errors, the briefing renders from real records, the still graph draws
   (no kg-ready within 3 s), a kg-ready graph frame gets kg-focus with exactly the answer's ids + edges, its kg-focused "missing" is
   said in one line, its kg-select opens that note's records, ref-09 density (44 px header, chips in one row, 2 groups on the first
   screen), typing a question re-answers,
   chips / panels / related nodes / show-all / item details work, the assignment sheet downloads the bridge format, taps >= 44 px, no
   sideways scroll, nothing under the tab bar, reduced + static motion, no idle frame loop.
ORACLE_SHOTS=<dir> also writes oracle_<width>.png at 2x.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

DP = os.path.join(AK.WEB, "renaissance", "dp")
DATA = os.path.join(DP, "data")
KG = os.path.join(AK.WEB, "renaissance", "kgraph.json")
check = AK.check
PAGES = ("oracle.html", "oracle.js", "oracle.css", "oraclecore.js")


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------------------------------------ a. data + code
def data_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "dp", "oracle_build.py"), "--check"], capture_output=True, text=True, timeout=300)
    check("a. oracle_build.py --check: oracle_index.json + briefing.json are in step with the repo", r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr)
    raw = read(os.path.join(DATA, "oracle_index.json"))
    ix, br, kg = json.loads(raw), json.loads(read(os.path.join(DATA, "briefing.json"))), json.loads(read(KG))
    docs = ix.get("docs", [])
    kinds = {d["kind"] for d in docs}
    check("a. index shape: v 1, asof, src, docs [{id, kind, title, text, src}] with unique ids, the 6 file kinds, a source list",
          ix.get("v") == 1 and re.fullmatch(r"\d{4}-\d\d-\d\d", ix.get("asof", "")) and ix.get("src") and len(docs) > 300
          and len({d["id"] for d in docs}) == len(docs) and all(d.get("title") and d.get("src") for d in docs)
          and kinds == {"writeup", "rejected", "report", "ledger", "strategy", "decision"} and len(ix.get("sources", [])) >= 6, sorted(kinds))
    missing = sorted({d["src"] for d in docs if not os.path.exists(os.path.join(ROOT, d["src"]))})
    check("a. every record names a real repo file", not missing, missing[:5])
    check("a. dates are real ISO days (or none) and none is after the index's asof", all(re.fullmatch(r"\d{4}-\d\d-\d\d", d["date"]) and d["date"] <= ix["asof"] for d in docs if d.get("date")))
    check("a. kg = kgraph.json (the page reads notes + links from it at run time)", ix["kg"]["notes"] == len(kg["n"]) and ix["kg"]["links"] == len(kg["e"]) // 2, ix["kg"])
    notes = {row[0] for row in kg["n"]}
    check("a. every record's vault note is a real kgraph note", all(d["note"] in notes for d in docs if d.get("note")), [d["note"] for d in docs if d.get("note") and d["note"] not in notes][:5])
    ids = {d["id"] for d in docs}
    bdocs = br.get("records", [])
    check("a. briefing: v 1, the same asof, 10+ newest records, each one in the index and inside its source's window",
          br.get("v") == 1 and br.get("asof") == ix["asof"] and len(bdocs) >= 10
          and all(d["id"] in ids or d["kind"] == "note" for d in bdocs)
          and all(br["windows"][d["kind"]]["from"] <= d["date"] <= br["windows"][d["kind"]]["to"] for d in bdocs if d["kind"] in br["windows"]))
    sys.path.insert(0, os.path.join(ROOT, "tools", "dp"))
    import oracle_build as OB
    rows = OB.note_rows({"cols": ["nid", "name", "g", "deg", "x", "y", "title", "summary", "date", "c"], "n": [["a/b", "Note B", 3, 1, 0, 0, "", "s", "2026-12-01", 0]]})
    old = OB.note_rows({"n": [["Note C", "Title C", 2, 1, 0, 0, "s2", "2026-12-02"]]})
    check("a. the builder reads kgraph.json rows by the names in cols (dp-graph's order or the old one; title '' = name)",
          rows == [{"name": "Note B", "title": "Note B", "g": 3, "summary": "s", "date": "2026-12-01"}]
          and old == [{"name": "Note C", "title": "Title C", "g": 2, "summary": "s2", "date": "2026-12-02"}], (rows, old))
    gz = len(gzip.compress(raw.encode("utf-8"), 9))
    check(f"a. small: {len(raw) // 1024} KB, {gz // 1024} KB gzipped (< 300 KB)", gz < 300 * 1024)
    from engine import hidden_bots as HB
    hide = HB.hidden() or ("blitz",)
    blob = (raw + read(os.path.join(DATA, "briefing.json")) + "".join(read(os.path.join(DP, f)) for f in PAGES)).lower()
    check("a. the hidden bot is named nowhere (data, page, code)", not any(h.lower() in blob for h in hide))
    tmp = tempfile.mkdtemp(prefix="oracle-privacy-")
    try:
        for f in PAGES:
            shutil.copy(os.path.join(DP, f), tmp)
        for f in ("oracle_index.json", "briefing.json"):
            shutil.copy(os.path.join(DATA, f), tmp)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("a. site_privacy --scan of the data + the page: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    html, js, css, core = (read(os.path.join(DP, f)) for f in PAGES)
    check("a. oracle.html: dp.css?v=1, oracle.css?v=1, oracle.js?v=1 (module), the home-screen meta; oracle.js imports dpshell.js?v=1 + oraclecore.js?v=1",
          'href="dp.css?v=1"' in html and 'href="oracle.css?v=1"' in html and '<script type="module" src="oracle.js?v=1"' in html
          and "viewport-fit=cover" in html and "apple-mobile-web-app-capable" in html
          and "from './dpshell.js?v=1'" in js and "from './oraclecore.js?v=1'" in js)
    check("a. no outside host and nothing sent: no web address, XHR, WebSocket, sendBeacon, POST, cookie",
          not re.search(r"https?://|XMLHttpRequest|WebSocket|sendBeacon|method:\s*['\"]POST|document\.cookie", re.sub(r"http://www\.w3\.org/2000/svg", "", html + js + css + core)))
    check("a. oraclecore.js is pure (no document / window / fetch / localStorage) and Safari 16 safe (no lookbehind, no .at())",
          not re.search(r"\bdocument\.|\bwindow\.|\bfetch\(|\blocalStorage\b|\(\?<[=!]|\.at\(", re.sub(r"//[^\n]*", "", core)))
    check("a. never a made-up confidence: no 'Uncertainty' / 'confidence' number, no AI-model call; the info line says it does not make things up",
          not re.search(r"uncertainty|confidence\s*[:0-9]|score\s*[:0-9]", js + html, re.I) and "does not make things up" in js
          and not re.search(r"openai|anthropic|gemini|llm", js + core, re.I))
    check("a. voice through ../jarvis/tts.js; a waveform only from an AnalyserNode on real audio; the mic only with SpeechRecognition",
          "import('../../jarvis/tts.js')" in js and "createAnalyser" in js and "createMediaElementSource" in js and "SpeechRecognition" in js and "hidden>" in js)
    check("a. motion: animations only in motion 'full' (dpshell motion), dp.css stops all transitions in static; storage in try / catch",
          "motion.get() === 'full'" in js and 'html[data-dp-motion="static"] *' in read(os.path.join(DP, "dp.css"))
          and all("try" in ln for ln in js.splitlines() if "localStorage." in ln))
    return ix, kg


# ------------------------------------------------------------------------------------------------ b. node
HARNESS = r"""
const fs = require('fs');
(async () => {
  const OC = await import(process.argv[2]);
  const rd = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
  const index = rd(process.argv[3]), kgraph = rd(process.argv[4]), briefing = rd(process.argv[5]);
  const t0 = performance.now();
  const C = OC.buildCorpus({ index, kgraph, briefing, extras: {} });
  const buildMs = performance.now() - t0;
  const out = { buildMs, N: C.N, notes: C.notes.length, asks: {} };
  const nids = C.notes.map((n) => n.nid);
  out.nidUnique = new Set(nids).size === nids.length;
  // dp-graph's own id when kgraph.json carries the "nid" column (read by name from cols), else each vault path part slugged, joined by "/"
  const at = OC.colsOf(kgraph);
  const part = (n) => (kgraph.gdir ? kgraph.gdir[n.gi] : OC.GROUP_FOLDERS[n.group]) || '';
  out.nidSlug = C.notes.every((n) => n.nid === ((at.nid != null && kgraph.n[n.i][at.nid]) || (part(n) ? part(n) + '/' + n.id : n.id).split('/').map(OC.slug).join('/')));
  // fixtures: dp-graph's columns in ANOTHER order (so only by-name reading passes), an empty nid (the fallback), the old 8-field rows
  const fx = { cols: ['nid', 'name', 'g', 'deg', 'x', 'y', 'title', 'summary', 'date', 'c'], g: [['hub', 'Hubs', 1], ['account', 'Accounts', 1], ['trade', 'Trades', 1]],
    gdir: ['', 'Accounts', 'Trades'], e: [0, 1, 0, 2],
    n: [['custom/zeus', 'ZEUS Home', 0, 2, 0, 0, '', 'the hub', '', -1], ['accounts/account-atlas', 'Account ATLAS', 1, 1, 10, 0, '', '', '', 0],
      ['', 'Trade 2026-01-02 0200 ATLAS short', 2, 1, 5, 5, '', 'Trade: ATLAS short', '2026-01-02', 0]] };
  const fn = OC.notesFromKgraph(fx);
  const old = OC.notesFromKgraph({ g: fx.g, e: [0, 1], n: [['ZEUS Home', '', 0, 1, 0, 0, '', ''], ['Account ATLAS', '', 1, 1, 1, 1, '', '']] });
  out.fixture = { nids: fn.notes.map((n) => n.nid), ids: fn.notes.map((n) => n.id), titles: fn.notes.map((n) => n.title), dates: fn.notes.map((n) => n.date),
    groups: fn.notes.map((n) => n.group), adj: fn.adj, oldNids: old.notes.map((n) => n.nid), direct: OC.nidOf(['Account ATLAS'], 'account') };
  const links = new Set();
  for (let k = 0; k < kgraph.e.length; k += 2) { const a = kgraph.n[kgraph.e[k]], b = kgraph.n[kgraph.e[k + 1]]; links.add(a[0] + '\n' + b[0]); links.add(b[0] + '\n' + a[0]); }
  const norm = (s) => String(s).replace(/\s+/g, ' ').trim();
  const Q = JSON.parse(process.argv[6]);
  for (const [key, q] of Object.entries(Q)) {
    const t = performance.now();
    const a = OC.ask(C, q, { today: index.asof, clock: () => performance.now() });
    const ms = performance.now() - t;
    const items = OC.GROUPS.flatMap((g) => a.groups[g.key].map((x) => Object.assign({ g: g.key }, x)));
    const notExtractive = [];
    for (const it of items) {
      if (!it.doc) continue;
      const hay = norm(`${it.doc.title} ${it.doc.text} ${it.doc.status}`);
      for (const piece of it.text.split(/…|: /).map(norm).filter((p) => p.length >= 12)) if (!hay.includes(piece)) notExtractive.push(piece.slice(0, 80));
    }
    const countsOk = OC.GROUPS.every((g) => a.counts[g.key] === new Set(a.groups[g.key].flatMap((x) => x.records)).size);
    const byNid = new Map(C.notes.map((n) => [n.nid, n]));
    const realNodes = a.nodes.every((id) => byNid.has(id));
    const realEdges = a.edges.every(([x, y]) => byNid.has(x) && byNid.has(y) && links.has(byNid.get(x).id + '\n' + byNid.get(y).id));
    const recordsReal = items.every((it) => it.records.every((id) => C.byId.has(id)));
    const docDates = items.filter((it) => it.doc && it.doc.kind !== 'note').map((it) => it.doc.date || '');
    out.asks[key] = { intent: a.intent, ms, records: a.records, counts: a.counts, nodes: a.nodes.length, edges: a.edges.length, countsOk, realNodes, realEdges,
      recordsReal, notExtractive: notExtractive.slice(0, 3), lines: items.slice(0, 40).map((x) => [x.g, x.text]), noteIds: a.noteIds, dates: a.dates, docDates,
      speech: a.speech.length, trace: a.trace.length, sources: a.sources.length };
  }
  const asg = OC.assignment({ to: 'claude', title: 'Why did ATLAS stop?', question: 'Why did ATLAS stop?', evidence: ['accounts-account-atlas', 'accounts-account-atlas'], created: index.asof });
  out.assignment = { keys: Object.keys(asg), asg, name: OC.assignmentName(asg), chatgpt: OC.assignment({ to: 'chatgpt', question: 'x', created: 'bad' }) };
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
"""

QUESTIONS = {
    "brief": "What has Olympus learned today?",
    "rel": "How is ATLAS related to LIT?",
    "contra": "Which records contradict each other?",
    "stale": "Which sources are out of date?",
    "missing": "What information is missing?",
    "repeat": "Which research ideas were tested more than once?",
    "compare": "Compare the ATLAS experiments",
    "explain": "Explain how LIT trades",
    "opp": "What business opportunities have evidence?",
    "assign": "Prepare a research assignment on order flow",
    "dated": "research results in the last 7 days",
    "nothing": "zzqx flibbertigibbet",
}


def node_checks(ix):
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed (needed for the oraclecore.js checks)", False)
        return
    tmp = tempfile.mkdtemp(prefix="oracle-node-")
    try:
        core = os.path.join(tmp, "oraclecore.mjs")
        shutil.copy(os.path.join(DP, "oraclecore.js"), core)
        h = os.path.join(tmp, "harness.cjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, core, os.path.join(DATA, "oracle_index.json"), KG, os.path.join(DATA, "briefing.json"), json.dumps(QUESTIONS)],
                           capture_output=True, text=True, timeout=180)
        if r.returncode:
            check("b. the node harness runs", False, r.stderr[-800:])
            return
        out = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    A = out["asks"]
    print(f"   corpus {out['N']} records ({out['notes']} notes) built in {out['buildMs']:.0f} ms; asks: "
          + ", ".join(f"{k} {v['ms']:.0f} ms" for k, v in A.items()))
    check("b. one graph id per note: kgraph.json's nid column when it has one, else each vault path part slugged and joined by '/' (kgraph_build's rule); unique",
          out["nidUnique"] and out["nidSlug"])
    f = out["fixture"]
    check("b. fixture with dp-graph's nid column in another order: ids read BY NAME from cols, an empty nid falls back to the per-part '/' slug, title '' = name, old rows still work",
          f["nids"] == ["custom/zeus", "accounts/account-atlas", "trades/trade-2026-01-02-0200-atlas-short"]
          and f["ids"] == ["ZEUS Home", "Account ATLAS", "Trade 2026-01-02 0200 ATLAS short"] and f["titles"] == f["ids"] and f["dates"] == ["", "", "2026-01-02"]
          and f["groups"] == ["hub", "account", "trade"] and f["adj"] == [[1, 2], [0], [0]]
          and f["oldNids"] == ["zeus-home", "accounts/account-atlas"] and f["direct"] == "accounts/account-atlas", f)
    check("b. fast on a laptop: corpus < 1.5 s, every question < 600 ms", out["buildMs"] < 1500 and all(v["ms"] < 600 for v in A.values()), {k: round(v["ms"]) for k, v in A.items()})
    check("b. every intent is read as meant", [A[k]["intent"] for k in QUESTIONS] ==
          ["briefing", "relationships", "contradictions", "stale", "missing", "repeated", "compare", "explain", "opportunity", "assignment", "research", "search"],
          [A[k]["intent"] for k in QUESTIONS])
    check("b. group counts = the distinct records in each group; every record id is real",
          all(v["countsOk"] and v["recordsReal"] for v in A.values()), [k for k, v in A.items() if not (v["countsOk"] and v["recordsReal"])])
    check("b. every line is cut word for word from its record (extractive, nothing generated)",
          all(not v["notExtractive"] for v in A.values()), {k: v["notExtractive"] for k, v in A.items() if v["notExtractive"]})
    check("b. every gold node is a real note and every gold edge a real kgraph link", all(v["realNodes"] and v["realEdges"] for v in A.values()),
          [k for k, v in A.items() if not (v["realNodes"] and v["realEdges"])])
    b = A["brief"]
    check("b. briefing: 10+ newest records, vault notes highlighted, verified + supported lines, a spoken summary",
          b["records"] >= 10 and b["nodes"] >= 3 and b["counts"]["verified"] > 0 and b["counts"]["supported"] > 0 and b["speech"] > 40, b["counts"])
    rel = A["rel"]
    check("b. relationships: ATLAS and Zlarior (LIT) are both gold and joined by real links", "ATLAS" in rel["noteIds"] and "Zlarior (LIT)" in rel["noteIds"] and rel["edges"] >= 2, rel["noteIds"][:8])
    check("b. contradictions: records whose own words say refuted / contradicts land in Contradictions", A["contra"]["counts"]["contradictions"] >= 3, A["contra"]["counts"])
    check("b. stale sources: each source's newest date checked, lines in Verified Observations", A["stale"]["counts"]["verified"] >= 3 and A["stale"]["sources"] >= 3, A["stale"]["counts"])
    check("b. missing information: open decisions / thin evidence listed", A["missing"]["counts"]["hypotheses"] + A["missing"]["counts"]["insufficient"] >= 3, A["missing"]["counts"])
    check("b. repeated ideas: pairs of near-identical tested ideas found", any("Same idea twice?" in t for _g, t in A["repeat"]["lines"]), A["repeat"]["lines"][:2])
    check("b. compare / explain / opportunity / assignment each answer from 3+ records", all(A[k]["records"] >= 3 for k in ("compare", "explain", "opp", "assign")),
          {k: A[k]["records"] for k in ("compare", "explain", "opp", "assign")})
    d = A["dated"]
    check("b. a date filter holds: 'last 7 days' keeps only records dated inside it",
          d["dates"] and d["records"] > 0 and all(x and d["dates"]["from"] <= x <= d["dates"]["to"] for x in d["docDates"]), (d["dates"], d["docDates"][:5]))
    n = A["nothing"]
    check("b. unknown words: nothing invented, the gap is said in Insufficient Evidence", n["records"] == 0 and n["nodes"] == 0
          and any(g == "insufficient" and "No record mentions" in t for g, t in n["lines"]), n["lines"])
    a = out["assignment"]
    check("b. assignment file = the bridge format {kind, to, title, question, evidence, created}, evidence de-duplicated, a safe file name",
          a["keys"] == ["kind", "to", "title", "question", "evidence", "created"] and a["asg"]["kind"] == "assignment" and a["asg"]["to"] == "claude"
          and a["asg"]["evidence"] == ["accounts-account-atlas"] and re.fullmatch(r"assignment-[a-z0-9-]+-\d{4}-\d\d-\d\d\.json", a["name"])
          and a["chatgpt"]["to"] == "chatgpt" and a["chatgpt"]["created"] == "", a)


# ------------------------------------------------------------------------------------------------ c. browser
RAF = """window.__raf = 0; const _r = window.requestAnimationFrame.bind(window);
window.requestAnimationFrame = (f) => { window.__raf++; return _r(f); };"""
DENSE = """() => { const r = (e) => e.getBoundingClientRect();
  return { head: Math.round(r(document.querySelector('.dp-head')).height), ask: Math.round(r(document.getElementById('orAsk')).height),
    chipTops: [...document.querySelectorAll('.or-chip')].map((b) => Math.round(r(b).top)), chipH: [...document.querySelectorAll('.or-chip .or-cv')].map((v) => Math.round(r(v).height)),
    groupTops: [...document.querySelectorAll('.or-gh')].map((b) => Math.round(r(b).top)), tab: Math.round(r(document.querySelector('nav.tabbar')).top) }; }"""
UNDER_BAR = """() => { const bar = document.querySelector('nav.tabbar'); if (!bar) return ['no tab bar'];
  window.scrollTo(0, document.documentElement.scrollHeight); const top = bar.getBoundingClientRect().top, bad = [];
  const last = document.getElementById('orSrcLine'); const r = last.getBoundingClientRect();
  if (r.bottom > top + 0.5) bad.push('source line ' + Math.round(r.bottom) + ' > ' + Math.round(top));
  return bad; }"""
STILL = """() => { const c = document.getElementById('orCanvas'); const x = c.getContext('2d'); const d = x.getImageData(0, 0, c.width, c.height).data;
  let lit = 0, gold = 0; for (let i = 0; i < d.length; i += 16) { if (d[i] + d[i + 1] + d[i + 2] > 60) lit++; if (d[i] > 180 && d[i + 1] > 140 && d[i + 2] < 120) gold++; }
  return { lit, gold }; }"""
STUB = """<!doctype html><meta charset="utf-8"><title>graph stub</title><script>
// dp-graph's embed contract, as graph.js answers it: kg-ready once, kg-focused after each kg-focus (here: the first id is "not on the map")
window.got = [];
addEventListener('message', (e) => {
  if (e.source !== parent || e.origin !== location.origin) return;
  window.got.push(e.data);
  const d = e.data || {};
  if (d.type === 'kg-focus') parent.postMessage({ type: 'kg-focused', found: (d.ids || []).slice(1), missing: (d.ids || []).slice(0, 1), edges: (d.edges || []).length, dropped: [] }, location.origin);
});
parent.postMessage({ type: 'kg-ready', notes: 1023, links: 7062 }, location.origin);
</script>"""


def open_oracle(p, origin, q=""):
    p.goto(f"{origin}/renaissance/dp/oracle.html{q}")
    p.wait_for_function("window.ORACLE && window.ORACLE.ready() && window.ORACLE.corpus().full", timeout=60000, polling=200)
    p.wait_for_timeout(400)


def browser_checks(ix):
    shots = os.environ.get("ORACLE_SHOTS")
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            # 393 x 852: the primary phone
            ctx, p, errs, seen, off = AK.page(br, origin, 393, 852)
            ctx.add_init_script(RAF)
            # this context tests the still fallback: a graph page that never says kg-ready (since the landing, the real graph.html
            # does say it; that path is checked below with the real page and with the contract stub)
            p.route("**/renaissance/graph.html*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8",
                                                                       body="<!doctype html><meta charset=utf-8><title>silent graph</title>"))
            open_oracle(p, origin)
            a = p.evaluate("ORACLE.answer()")
            ui = p.evaluate("""() => ({ groups: [...document.querySelectorAll('.or-g')].map((g) => [g.dataset.g, g.querySelector('.or-nrec').textContent]),
              items: document.querySelectorAll('.or-it').length, info: document.querySelector('.or-info').textContent, title: document.getElementById('orTitle').textContent,
              rel: document.querySelectorAll('.or-node').length, count: document.getElementById('orCount').textContent })""")
            check("c. 393: the briefing answers from real records (groups with their record counts, related nodes, the info line)",
                  a["intent"] == "briefing" and a["records"] >= 10 and ui["items"] >= 8 and ui["rel"] == len(a["nodes"]) + 1
                  and "does not make things up" in ui["info"] and str(a["records"]) in ui["count"]
                  and all((f"{a['counts'][k]} record" in t) if a["counts"][k] else t == "none" for k, t in ui["groups"]), (a["counts"], ui))
            p.wait_for_timeout(3300)
            g = p.evaluate("ORACLE.graph()")
            px = p.evaluate(STILL)
            check("c. no kg-ready from the graph within 3 s: the still canvas draws kgraph.json with the answer's notes in gold",
                  g["mode"] == "static" and g["notes"] == ix["kg"]["notes"] and g["focus"] == a["nodes"] and px["lit"] > 200 and px["gold"] > 3, (g, px))
            check("c. 393: 0 console errors, nothing fetched from outside", not errs and not off, (errs[:3], off[:3]))
            check("c. 393: every tap >= 44 px, no sideways scroll, nothing under the tab bar", not AK.taps(p) and AK.no_sideways(p) and not p.evaluate(UNDER_BAR),
                  (AK.taps(p)[:6], p.evaluate(UNDER_BAR)))
            p.evaluate("window.scrollTo(0, 0)")
            p.wait_for_timeout(200)
            dense = p.evaluate(DENSE)
            check("c. 393 density (ref 09): header <= 48 px, the 4 chips in ONE row (30 px visual), search <= 40 px, the first 2 result groups start on the first screen",
                  dense["head"] <= 48 and len(set(dense["chipTops"])) == 1 and len(dense["chipTops"]) == 4 and dense["chipH"] == [30] * 4 and dense["ask"] <= 40
                  and len(dense["groupTops"]) >= 2 and dense["groupTops"][1] < dense["tab"], dense)
            p.evaluate("window.scrollTo(0, 0)")
            p.wait_for_timeout(300)
            if shots:
                p.screenshot(path=os.path.join(shots, "oracle_393.png"))
            p.evaluate("window.__raf = 0")
            p.wait_for_timeout(1200)
            check("c. no idle frame loop (motion only for real events)", p.evaluate("window.__raf") == 0, p.evaluate("window.__raf"))
            # typing a question
            p.fill("#orQ", "How is ATLAS related to LIT?")
            p.press("#orQ", "Enter")
            p.wait_for_function("ORACLE.answer().intent === 'relationships'", timeout=10000)
            a2 = p.evaluate("ORACLE.answer()")
            check("c. a typed question re-answers (relationships: ATLAS and Zlarior (LIT) gold, the URL keeps ?q=)",
                  "ATLAS" in a2["noteIds"] and "Zlarior (LIT)" in a2["noteIds"] and "q=" in p.url and p.evaluate("ORACLE.graph().focus").__len__() == len(a2["nodes"]))
            # related node chip -> graph selection
            p.locator(".or-node[data-node]:not([data-node=''])").first.click()
            p.wait_for_timeout(700)
            g2 = p.evaluate("ORACLE.graph()")
            check("c. a related-node chip selects that note in the graph (and only real retrieved notes are chips)", g2["sel"] in a2["nodes"], g2["sel"])
            # chips -> panels
            res = {}
            for k in ("sources", "trace", "auth"):
                p.click(f".or-chip[data-panel='{k}']")
                p.wait_for_timeout(150)
                res[k] = p.evaluate("[document.getElementById('orSide').classList.contains('open'), document.getElementById('orSide').textContent.length]")
            check("c. Sources / Trace Evidence / Search Authorized open their panels with content", all(v[0] and v[1] > 80 for v in res.values()), res)
            check("c. taps >= 44 px with a panel open", not AK.taps(p), AK.taps(p)[:6])
            # show all + item details
            p.goto(f"{origin}/renaissance/dp/oracle.html?q=" + "Which%20research%20ideas%20were%20tested%20more%20than%20once%3F")
            p.wait_for_function("window.ORACLE && ORACLE.ready() && ORACLE.corpus().full && ORACLE.answer().intent === 'repeated'", timeout=60000)
            p.goto(f"{origin}/renaissance/dp/oracle.html?q=Explain%20how%20LIT%20trades")
            p.wait_for_function("window.ORACLE && ORACLE.ready() && ORACLE.corpus().full && ORACLE.answer().intent === 'explain'", timeout=60000)
            more = p.locator(".or-more").first
            n0 = p.evaluate("[...document.querySelectorAll('.or-it')].filter((e) => e.offsetParent).length")
            if more.count():
                more.click()
                p.wait_for_timeout(200)
            n1 = p.evaluate("[...document.querySelectorAll('.or-it')].filter((e) => e.offsetParent).length")
            p.locator(".or-it[data-k] > .or-ib").first.click()
            p.wait_for_timeout(200)
            det = p.evaluate("(() => { const it = document.querySelector('.or-it.open'); return it && [it.querySelector('.or-det').textContent.length, it.querySelectorAll('.or-acts > *').length]; })()")
            check("c. 'Show all' reveals the rest; an item opens its record (full text, status, Show in graph / Open note)", n1 > n0 and det and det[0] > 40 and det[1] >= 1, (n0, n1, det))
            check("c. taps >= 44 px with groups expanded and an item open", not AK.taps(p), AK.taps(p)[:6])
            # assignment sheet
            p.click("#orAssign")
            p.wait_for_timeout(450)
            sheet = p.evaluate("ORACLE.assignment()")
            honest = p.evaluate("document.getElementById('orAH').textContent")
            with p.expect_download() as dl:
                p.click("#orSheet [data-act='download']")
            path = dl.value.path()
            with open(path, encoding="utf-8") as fh:
                got = json.load(fh)
            check("c. the assignment sheet: the bridge format with the answer's notes as evidence, honest words, a real download",
                  sheet and list(got) == ["kind", "to", "title", "question", "evidence", "created"] and got["kind"] == "assignment" and got["to"] == "claude"
                  and got["evidence"] == p.evaluate("ORACLE.answer().nodes") and "sends nothing by itself" in honest and "next session" in honest
                  and dl.value.suggested_filename.startswith("assignment-"), (got, dl.value.suggested_filename))
            p.click("#orSheet [data-to='chatgpt']")
            check("c. the sheet switches to ChatGPT", p.evaluate("ORACLE.assignment().to") == "chatgpt")
            check("c. taps >= 44 px with the sheet open; its buttons are on top (not under the tab bar)", not AK.taps(p) and p.evaluate(
                """[...document.querySelectorAll('#orSheet button')].every((b) => { const r = b.getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e && b.contains(e); })"""),
                AK.taps(p)[:6])
            p.click("#orSheet [data-close]")
            p.wait_for_timeout(400)
            check("c. after all that: still 0 console errors", not errs, errs[:3])
            ctx.close()

            # the REAL graph.html (dp-graph's embed mode, landed together 2026-12-14): it says kg-ready, ORACLE stays live, and every
            # note of the answer is on the map (same nid scheme on both sides)
            ctx, p, errs, seen, off = AK.page(br, origin, 393, 852)
            open_oracle(p, origin)
            try:
                p.wait_for_function("ORACLE.graph().mode === 'live' && ORACLE.graph().kgReady", timeout=20000, polling=250)
            except Exception:
                pass
            p.wait_for_timeout(1500)
            g = p.evaluate("ORACLE.graph()")
            check("c. the real graph.html answers kg-ready: ORACLE shows the live graph, every answer note on the map, 0 errors",
                  g["mode"] == "live" and g["kgReady"] and g["offMap"] == 0 and not errs, (g, errs[:3]))
            ctx.close()

            # the live graph contract: a frame that says kg-ready gets kg-focus with exactly the answer's ids and edges
            ctx, p, errs, seen, off = AK.page(br, origin, 393, 852)
            p.route("**/renaissance/graph.html*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=STUB))
            open_oracle(p, origin)
            p.wait_for_timeout(600)
            fr = next((f for f in p.frames if "graph.html" in f.url), None)
            got = fr.evaluate("window.got") if fr else []
            a = p.evaluate("ORACLE.answer()")
            last = [m for m in got if m.get("type") == "kg-focus"]
            check("c. kg-ready within 3 s: the live frame stays, and kg-focus carries exactly the answer's node ids + edges",
                  p.evaluate("ORACLE.graph().mode") == "live" and fr is not None and last and last[-1]["ids"] == a["nodes"]
                  and sorted(map(tuple, last[-1]["edges"])) == sorted(map(tuple, a["edges"])), (p.evaluate("ORACLE.graph()"), last[-1:] if last else got))
            p.wait_for_timeout(3000)
            check("c. a live frame is not replaced by the still canvas after 3 s; 0 errors", p.evaluate("ORACLE.graph().mode") == "live" and not errs, errs[:3])
            g = p.evaluate("ORACLE.graph()")
            check("c. kg-focused: the notes the map could not show are said in one honest line", g["offMap"] == 1 and "1 note not on the map" in g["legend"], g)
            pick = next((nid for nid, name in zip(a["nodes"], a["noteIds"]) if name.startswith("Kalshi")), a["nodes"][0])
            fr.evaluate("(id) => parent.postMessage({ type: 'kg-select', id, title: 'ignored text' }, location.origin)", pick)
            p.wait_for_function("ORACLE.answer().q.startsWith('Tell me about ')", timeout=10000)
            a3 = p.evaluate("ORACLE.answer()")
            check("c. kg-select: a note tapped in the live graph opens its own records (Tell me about <its kgraph title>, never the message's text)",
                  a3["records"] > 0 and "ignored text" not in a3["q"] and not errs, (a3["q"], a3["records"]))
            ctx.close()

            # the other phone widths + 1200
            for w, h in ((375, 812), (390, 844), (402, 874), (430, 932), (1200, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w, h)
                open_oracle(p, origin)
                side = p.evaluate("(() => { const s = document.getElementById('orSide'); return [getComputedStyle(s).display !== 'none', s.textContent.length]; })()")
                dense = p.evaluate(DENSE)
                ok = not errs and AK.no_sideways(p) and not AK.taps(p) and not p.evaluate(UNDER_BAR) and p.evaluate("ORACLE.answer().records") >= 10 \
                    and len(set(dense["chipTops"])) == 1
                if w >= 900:
                    ok = ok and side[0] and side[1] > 80
                check(f"c. {w}: 0 errors, no sideways scroll, taps >= 44 px, nothing under the tab bar, real answer, chips in one row" + (" , the side panel shows the sources" if w >= 900 else ""),
                      ok, (errs[:2], AK.taps(p)[:5], p.evaluate(UNDER_BAR), side, dense["chipTops"]))
                if shots and w in (375, 430):
                    p.evaluate("window.scrollTo(0, 0)")
                    p.wait_for_timeout(3400)
                    p.screenshot(path=os.path.join(shots, f"oracle_{w}.png"))
                ctx.close()

            # motion: reduced (the OS setting) and static (the saved choice)
            for label, kw in (("reduced", {"reduced": True}), ("static", {"storage": {"dp.motion": "static"}})):
                ctx, p, errs, seen, off = AK.page(br, origin, 393, 852, **kw)
                ctx.add_init_script(RAF)
                open_oracle(p, origin)
                mode = p.evaluate("document.documentElement.dataset.dpMotion")
                p.wait_for_timeout(3300)
                p.evaluate("window.__raf = 0")
                p.click(".or-sq button:nth-child(2)")
                p.wait_for_timeout(900)
                frames = p.evaluate("window.__raf")
                check(f"c. motion {label}: html[data-dp-motion={mode}], a new answer redraws the graph without an animation loop (<= 3 frames), 0 errors",
                      mode == label and frames <= 3 and not errs, (mode, frames, errs[:2]))
                ctx.close()
    finally:
        srv.shutdown()


def main():
    ix, _kg = data_checks()
    node_checks(ix)
    if os.environ.get("ORACLE_NO_BROWSER") != "1":
        browser_checks(ix)
    AK.finish()


if __name__ == "__main__":
    main()
