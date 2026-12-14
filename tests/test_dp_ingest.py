"""Data Port ingestion: the learning pipeline, its permanent history, Neural Streams and the Learning Journal (dp-ingest 2026-12-14,
docs/DATAPORT.md). tools/dp/learn.py -> research/dataport/{ledger.jsonl, state.json, reports/} + renaissance/dp/data/{sources,
streams, journal}.json -> renaissance/dp/streams.html (+ streams.js / streams.css / streamscore.js) and dp/journal.html (+ .js / .css).

    python -X utf8 -m tests.test_dp_ingest            (~1-2 min; the browser part under /tmp/olympus_browser.lock when run by run_area)
    python -X utf8 -m tests.test_dp_ingest --static   (no browser)

a. pipeline: learn.py --check is fresh (a run would add nothing: idempotent); the ledger is append-only JSON lines with unique event
   keys = state.json's keys, kinds from the fixed list, times that are the items' own dates / commit dates (no wall clock); every
   source lists id, name, paths, threshold, observed_at, stage counts that never grow from one stage to the next; the Planner is
   phone-only and reads nothing; a daily report exists for each ledger day; the git metadata is the only thing --check ignores.
b. privacy: no hidden bot (the no-blitz pattern) and 0 site_privacy findings in the ledger, state, reports or the 3 site files; the
   wording says indexing, never "AI training"; the pages fetch nothing outside the site and use no Math.random.
c. pure geometry (node, streamscore.js): the same layout twice, no NaN, strands inside the box, bundle widths shrink stage by stage,
   the replay uses only real ledger events, date-only times never shift, freshness says phone-only / stale honestly.
d. browser, phone 393 x 852 (+ 375 / 390 / 402 / 430) and 1200: 0 console errors, no sideways scroll, every tap >= 44 px, nothing under
   the tab bar, one source button per source with its real count, the stage chips = the totals, the inspector opens on a tap above the
   tab bar with the source's real numbers, reduced motion = no replay, static = no replay button, full = a replay labelled with a real
   event time that stops by itself; the journal shows the newest ledger day first with its real counts, the kind filter works,
   "more days" pages, and the strip jumps to a day.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tests import agora_kit as AK  # noqa: E402

DP = os.path.join(AK.WEB, "renaissance", "dp")
DATA = os.path.join(DP, "data")
HIST = os.path.join(ROOT, "research", "dataport")
check = AK.check
BOT_RX = re.compile(r"(?<![a-z])(?:blitz|acctc(?![a-z])|acctrb\d*(?![a-z]))", re.I)
T_RX = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$")
STAGES = ["received", "validated", "classified", "indexed", "linked", "available"]
KINDS = {"record", "link", "correction", "rejected", "tested", "discovery", "contradiction", "question", "proposal"}


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def jload(name):
    return json.loads(rd(os.path.join(DATA, name)))


# ---------------------------------------------------------------------------------------------------------------- a. pipeline
def pipeline_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "dp", "learn.py"), "--check"], cwd=ROOT, capture_output=True, text=True, timeout=600)
    check("a. learn.py --check: fresh (running it again would add nothing)", r.returncode == 0 and "fresh" in r.stdout, r.stdout + r.stderr)
    lines = [ln for ln in rd(os.path.join(HIST, "ledger.jsonl")).splitlines() if ln.strip()]
    evs = [json.loads(ln) for ln in lines]
    keys = [e.get("e") for e in evs]
    check("a. ledger: JSON lines with e / t / k / s / id, unique event keys", evs and all(e.get("e") and e.get("t") and e.get("k") and e.get("s") and e.get("id") for e in evs)
          and len(set(keys)) == len(keys), len(evs))
    check("a. ledger: kinds from the fixed list, links name both ends", all(e["k"] in KINDS for e in evs) and all(e.get("b") for e in evs if e["k"] == "link"))
    bad_t = [e["t"] for e in evs if not T_RX.match(str(e["t"]))]
    check("a. ledger: every time is an item's own date or a commit time (no wall clock, no free text)", not bad_t, bad_t[:5])
    st = json.loads(rd(os.path.join(HIST, "state.json")))
    check("a. state.json keys = the ledger's event keys (seen hashes)", set(st.get("keys", [])) == set(keys))
    check("a. state.json: each indexed record's hash | status", isinstance(st.get("items"), dict) and len(st["items"]) > 1000
          and all("|" in v for v in list(st["items"].values())[:200]))
    days = sorted({e["t"][:10] for e in evs})
    miss = [d for d in days if not os.path.exists(os.path.join(HIST, "reports", f"{d}.md"))]
    check("a. a daily learning report for every ledger day", not miss, miss[:5])
    rep = rd(os.path.join(HIST, "reports", f"{days[-1]}.md"))
    check("a. the report says what it is: indexing, not model training", "indexing, not model training" in rep and rep.startswith(f"# Learning report {days[-1]}"))

    src = jload("sources.json")
    srows = src.get("sources", [])
    check("a. sources.json: v 1, asof, src files, rows with id / name / kind / paths / threshold / observed_at / counts / git",
          src.get("v") == 1 and src.get("asof") and src.get("src") and len(srows) >= 12
          and all(all(k in s for k in ("id", "name", "kind", "paths", "threshold_h", "observed_at", "counts", "git", "errors_n")) for s in srows))
    ids = [s["id"] for s in srows]
    need = {"vault", "research", "findings", "strategy", "archive", "trading", "kgraph", "nexus", "chronos", "athena", "prometheus", "money", "planner", "git"}
    check("a. every authorized source is listed (vault, research, findings, strategy, archive, trading, graph, Nexus, CHRONOS, ATHENA, "
          "PROMETHEUS, money machines, git history, Planner)", need <= set(ids), sorted(need - set(ids)))
    pl = next((s for s in srows if s["id"] == "planner"), {})
    check("a. the Planner is phone-only: listed, nothing read, nothing counted", pl.get("phone_only") is True and pl.get("counts", {}).get("received") == 0
          and pl.get("state_vs_asof") == "phone-only")
    mn = next((s for s in srows if s["id"] == "money"), {})
    check("a. money machines: the repo's samples are received but fail validation (demo data is never indexed)",
          mn.get("counts", {}).get("received", 0) > 0 and mn.get("counts", {}).get("validated") == 0 and mn.get("errors_n", 0) > 0)

    sd = jload("streams.json")
    check("a. streams.json: 6 stages in order, 3 measured units", [s["id"] for s in sd.get("stages", [])] == STAGES
          and [u["id"] for u in sd.get("units", [])] == ["n", "b", "ev"])
    mono = []
    for s in sd["sources"]:
        for u in ("n", "b", "ev"):
            vals = [s[u][k] for k in STAGES]
            if any(vals[i] < vals[i + 1] for i in range(5)):
                mono.append((s["id"], u, vals))
    check("a. per source and unit, a stage never holds more than the one before (measured, monotone)", not mono, mono[:3])
    tot = sd["totals"]
    check("a. stream totals = the sum of the sources", all(tot[u][k] == sum(s[u][k] for s in sd["sources"]) for u in ("n", "b", "ev") for k in STAGES))
    drops_ok = all(sum(d["n"] for d in s.get("drops", {}).get(k, [])) == s["n"][STAGES[i - 1]] - s["n"][k]
                   for s in sd["sources"] for i, k in enumerate(STAGES) if i and k != "linked")
    check("a. every record that stops at a stage has a reason (drops add up)", drops_ok)
    check("a. recent events are real ledger events (same id, time and kind)", sd.get("recent") and all(
        any(e["id"] == r["id"] and e["t"] == r["t"] and e["k"] == r["k"] for e in evs) for r in sd["recent"]))
    check("a. the ledger summary = the ledger", sd["ledger"]["events"] == len(evs))

    jd = jload("journal.json")
    jdays = jd.get("days", [])
    check("a. journal.json: days newest first, one per ledger day, counts = the ledger's", [d["d"] for d in jdays] == sorted(days, reverse=True)
          and all(sum(d["n"].values()) == sum(1 for e in evs if e["t"][:10] == d["d"]) for d in jdays[:20]))
    check("a. journal totals = the ledger by kind", jd.get("totals") == {k: sum(1 for e in evs if e["k"] == k) for k in sorted({e['k'] for e in evs})})

    # the git metadata is all --check ignores (the ship commits a source file, then checks again: no loop)
    from tools.dp import learn as LN
    a = {"x": 1, "git": {"synced_at": "2026-01-01"}, "rows": [{"git": {"revisions": 1}, "n": 2}]}
    b = {"x": 1, "git": {"synced_at": "2026-02-02"}, "rows": [{"git": {"revisions": 9}, "n": 2}]}
    check("a. --check ignores only the git sync metadata", LN._strip_git(a) == LN._strip_git(b) and LN._strip_git({"x": 2}) != LN._strip_git({"x": 1}))
    return evs


# ---------------------------------------------------------------------------------------------------------------- b. privacy
def privacy_checks():
    files = [os.path.join(HIST, "ledger.jsonl"), os.path.join(HIST, "state.json")] + [os.path.join(DATA, f) for f in ("sources.json", "streams.json", "journal.json")]
    files += [os.path.join(HIST, "reports", f) for f in sorted(os.listdir(os.path.join(HIST, "reports")))]
    hits = [os.path.relpath(p, ROOT) for p in files if BOT_RX.search(rd(p))]
    check("b. no hidden bot anywhere in the history or the site files", not hits, hits[:5])
    import site_privacy as SP
    try:
        can = SP.canaries()
    except Exception:  # noqa: BLE001
        can = SP.canaries(git=False, handles=False)
    found = []
    for p in files:
        found += SP.scan_text(rd(p), os.path.relpath(p, ROOT), can)
    check("b. site_privacy scan: 0 findings (no account ids, emails, secrets, handles)", not found, found[:3])
    pages = {f: rd(os.path.join(DP, f)) for f in ("streams.html", "streams.js", "streams.css", "streamscore.js", "journal.html", "journal.js", "journal.css")}
    allt = "\n".join(pages.values())
    check("b. wording: indexing, never 'AI training'", "not model training" in allt and not re.search(r"\bAI training\b|\btrains? (the|a) model\b", allt, re.I))
    check("b. the pages name no hidden bot", not BOT_RX.search(allt))
    check("b. no outside hosts, no random numbers, no timers that loop (animation only replays real events)",
          not re.search(r"https?://", pages["streams.js"] + pages["journal.js"] + pages["streamscore.js"])
          and "Math.random" not in allt and "setInterval" not in allt)
    for name in ("streams", "journal"):
        html = pages[f"{name}.html"]
        check(f"b. {name}.html: the page skeleton (dp.css + {name}.css + {name}.js with ?v=, noindex, dark)",
              f'href="dp.css?v=' in html and f'href="{name}.css?v=' in html and f'src="{name}.js?v=' in html and 'name="robots" content="noindex"' in html)
        imports = re.findall(r"from '([^']+)'", pages[f"{name}.js"])
        check(f"b. {name}.js: module imports carry ?v=", imports and all("?v=" in i for i in imports), imports)
    py = rd(os.path.join(ROOT, "tools", "dp", "learn.py")) + rd(os.path.join(ROOT, "tools", "dp", "learn_sources.py"))
    check("b. learn.py reads no wall clock (no now / today / time.time)", not re.search(r"datetime\.now|date\.today|time\.time\(|utcnow", py))


# ---------------------------------------------------------------------------------------------------------------- c. geometry (node)
HARNESS = r"""
const fs = require('fs');
(async () => {
  const M = await import(process.argv[2]);
  const doc = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  const out = {};
  for (const W of [349, 361, 1170]) {
    for (const u of ['records', 'bytes', 'events']) {
      const a = M.layout(doc, u, W, { rowH: 44 });
      const b = M.layout(doc, u, W, { rowH: 44 });
      const pts = a.strands.flatMap((s) => s.pts);
      out[`${W}-${u}`] = {
        same: JSON.stringify(a) === JSON.stringify(b),
        nan: pts.some((p) => !Number.isFinite(p[0]) || !Number.isFinite(p[1])),
        inside: pts.every((p) => p[0] >= -0.5 && p[0] <= W + 0.5 && p[1] >= -0.5 && p[1] <= a.H + 0.5),
        strands: a.strands.length,
        gates: a.gates.map((g) => g.total),
        rows: a.rows.length,
        mono: a.rows.every((r, i) => { const n = a.strands.filter((s) => s.src === i); return n.length === r.n0; }),
        startAtHub: a.strands.every((s) => Math.abs(s.pts[0][0] - a.x0) < 0.01 && Math.abs(s.pts[0][1] - a.rows[s.src].y) < 0.01),
      };
    }
  }
  const lay = M.layout(doc, 'records', 361, { rowH: 44 });
  const plan = M.replayPlan(doc, lay, 12);
  out.plan = plan.map((p) => ({ t: p.ev.t, k: p.ev.k, s: p.ev.s, id: p.ev.id, src: lay.rows[p.strand.src].id, upto: p.upto, n: p.strand.pts.length }));
  out.time = [M.timeLabel('2026-12-14'), M.timeLabel('2026-01-02'), M.timeLabel(null)];
  const now = Date.parse('2026-12-20T00:00:00Z');
  out.fresh = [M.freshness({ phone_only: true }, now).state, M.freshness({ observed_at: '2026-12-19', threshold_h: 72 }, now).state,
    M.freshness({ observed_at: '2026-12-10', threshold_h: 72 }, now).state, M.freshness({ observed_at: null, n: { received: 3 } }, now).state];
  out.missing = M.value({ n: { received: 1 } }, 'bytes', 'received');
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def geometry_checks():
    import shutil
    import tempfile
    exe = shutil.which("node")
    if not exe:
        check("c. node is here for the geometry checks", False, "node not found")
        return
    tmp = tempfile.mkdtemp(prefix="dp-ingest-")
    try:
        core = os.path.join(tmp, "streamscore.mjs")
        shutil.copy(os.path.join(DP, "streamscore.js"), core)
        h = os.path.join(tmp, "h.cjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, core, os.path.join(DATA, "streams.json")], capture_output=True, text=True, timeout=120)
        if r.returncode:
            check("c. the geometry harness runs", False, r.stderr[-600:])
            return
        out = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sd = jload("streams.json")
    lay = [v for k, v in out.items() if "-" in k]
    check("c. the same data and width always give the same layout (stable positions)", all(v["same"] for v in lay))
    check("c. no NaN, every strand inside the box", all(not v["nan"] and v["inside"] for v in lay))
    check("c. one row per source, its strands = its row's strand count, every strand starts at its source node",
          all(v["rows"] == len(sd["sources"]) and v["mono"] and v["startAtHub"] for v in lay))
    check("c. gate totals = the measured totals", out["349-records"]["gates"] == [sd["totals"]["n"][k] for k in STAGES]
          and out["349-bytes"]["gates"] == [sd["totals"]["b"][k] for k in STAGES])
    check("c. hundreds of fine strands at desktop width, tens at least on the phone", out["1170-records"]["strands"] >= 60 and out["349-records"]["strands"] >= 40,
          (out["1170-records"]["strands"], out["349-records"]["strands"]))
    rec = {(e["t"], e["k"], e["s"], e["id"]) for e in sd["recent"]}
    check("c. the replay uses only real recent ledger events, each on a strand of its own source",
          out["plan"] and all((p["t"], p["k"], p["s"], p["id"]) in rec and p["src"] == p["s"] and 0 < p["upto"] < p["n"] for p in out["plan"]), out["plan"][:2])
    check("c. date-only times stay dates (no timezone shift); a missing time says so", out["time"] == ["Dec 14, 2026", "Jan 2, 2026", "date unknown"], out["time"])
    check("c. freshness: phone-only, current, stale, no valid data (never 'running')", out["fresh"] == ["phone-only", "current", "stale", "no valid data"], out["fresh"])
    check("c. a unit that was not measured is missing (null), never 0", out["missing"] is None)


# ---------------------------------------------------------------------------------------------------------------- d. browser
UNDER_TAB = """() => { const nav = document.querySelector('nav.tabbar'); if (!nav) return ['no tab bar'];
  window.scrollTo(0, document.documentElement.scrollHeight); const top = nav.getBoundingClientRect().top; const bad = [];
  const last = [...document.querySelectorAll('main.dp-page > *')].pop(); const r = last.getBoundingClientRect();
  if (r.bottom > top + 1) bad.push((last.className || last.tagName) + ' ' + Math.round(r.bottom) + ' > ' + Math.round(top));
  window.scrollTo(0, 0); return bad; }"""


def streams_browser(br, origin, sd):
    srcs = sd["sources"]
    for w in (393, 375, 390, 402, 430, 1200):
        ctx, p, errs, _seen, off = AK.page(br, origin, w=w, h=852 if w < 900 else 900, storage={"dp.motion": "static"})
        p.goto(f"{origin}/renaissance/dp/streams.html")
        p.wait_for_function("window.DPSTREAMS && window.DPSTREAMS.ready()", timeout=60000)
        p.wait_for_timeout(400)
        names = p.eval_on_selector_all(".st-src .st-name", "els => els.map((e) => e.textContent.trim())")
        check(f"d. streams {w}: one source button per source, real names", names == [s["name"] for s in srcs], names[:4])
        gates = p.eval_on_selector_all(".st-gate .st-gv", "els => els.map((e) => e.textContent.trim().replace(/,/g, ''))")
        check(f"d. streams {w}: the stage chips show the measured totals", gates == [str(sd["totals"]["n"][k]) for k in STAGES], gates)
        check(f"d. streams {w}: the canvas draws (non-empty strands)", p.evaluate("""() => { const c = document.querySelector('.st-base');
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 0) n++; return n; }""") > 2000)
        check(f"d. streams {w}: no sideways scroll", AK.no_sideways(p))
        check(f"d. streams {w}: every tap >= 44 px", not AK.taps(p), AK.taps(p)[:6])
        check(f"d. streams {w}: nothing under the tab bar", not p.evaluate(UNDER_TAB), p.evaluate(UNDER_TAB))
        if w in (393, 1200):
            p.click(".st-src >> nth=0")
            p.wait_for_timeout(500)
            sh = p.evaluate("""() => { const s = document.querySelector('.st-sheet'); const r = s.getBoundingClientRect(); const nav = document.querySelector('nav.tabbar').getBoundingClientRect();
              return { open: s.classList.contains('open'), title: s.querySelector('h2').textContent, bottom: r.bottom, tab: nav.top, text: s.textContent }; }""")
            v = srcs[0]
            check(f"d. streams {w}: a tap on a source opens its inspector above the tab bar", sh["open"] and sh["title"] == v["name"] and sh["bottom"] <= sh["tab"] + 1, sh["bottom"])
            check(f"d. streams {w}: the inspector shows the real numbers, jobs and delays", f"{v['n']['received']:,}" in sh["text"] and "Jobs" in sh["text"]
                  and "Delays" in sh["text"] and v["jobs"][0] in sh["text"])
            check(f"d. streams {w}: inspector taps >= 44 px", not AK.taps(p), AK.taps(p)[:6])
            p.click(".st-close")
            p.wait_for_timeout(300)
            p.click(".st-gate >> nth=3")
            p.wait_for_timeout(400)
            st = p.evaluate("() => document.querySelector('.st-sheet h2').textContent")
            check(f"d. streams {w}: a tap on a stage opens the stage inspector", st == "Indexed", st)
        if w == 393:
            AK.shot(p, "streams_393")
            check("d. streams: static motion = no replay button", p.evaluate("() => document.querySelector('.st-replay').hidden"))
        check(f"d. streams {w}: 0 console errors, nothing fetched outside the site", not errs and not off, (errs + off)[:3])
        ctx.close()
    # full motion: a replay of real events, once, labelled with real times; reduced: nothing travels
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852, storage={"dp.motion": "full"})
    p.goto(f"{origin}/renaissance/dp/streams.html")
    p.wait_for_function("window.DPSTREAMS && window.DPSTREAMS.ready()", timeout=60000)
    p.wait_for_timeout(1600)
    cap = p.evaluate("() => document.querySelector('.st-cap').textContent")
    check("d. streams full motion: the replay runs and names a real event", "Replaying" in cap and any(s["name"] in cap for s in srcs), cap)
    p.wait_for_timeout(12000)
    done = p.evaluate("() => ({ cap: document.querySelector('.st-cap').textContent, r: window.DPSTREAMS.state.replay })")
    check("d. streams full motion: the replay stops by itself (no ambient animation)", "Replayed" in done["cap"] and (done["r"] or {}).get("done") is True, done["cap"])
    check("d. streams full motion: 0 console errors", not errs, errs[:3])
    ctx.close()
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852, reduced=True)
    p.goto(f"{origin}/renaissance/dp/streams.html")
    p.wait_for_function("window.DPSTREAMS && window.DPSTREAMS.ready()", timeout=60000)
    p.wait_for_timeout(1500)
    check("d. streams reduced motion (the phone's setting): nothing travels", p.evaluate("() => !window.DPSTREAMS.state.replay"))
    ctx.close()


def journal_browser(br, origin, jd):
    first = jd["days"][0]
    for w in (393, 375, 390, 402, 430, 1200):
        ctx, p, errs, _seen, off = AK.page(br, origin, w=w, h=852 if w < 900 else 900, storage={"dp.motion": "static"})
        p.goto(f"{origin}/renaissance/dp/journal.html")
        p.wait_for_function("window.DPJOURNAL && window.DPJOURNAL.ready()", timeout=60000)
        p.wait_for_timeout(300)
        d0 = p.evaluate("() => document.querySelector('.jr-day').id")
        check(f"d. journal {w}: the newest ledger day first", d0 == f"d-{first['d']}", d0)
        n = p.evaluate("() => document.querySelectorAll('.jr-day').length")
        check(f"d. journal {w}: a page of days", n == min(12, len(jd["days"])), n)
        hdr = p.evaluate("() => document.querySelector('.jr-day .jr-dh p').textContent")
        check(f"d. journal {w}: the day's real counts", all(f"{v:,} " in hdr for v in first["n"].values()), hdr)
        check(f"d. journal {w}: no sideways scroll", AK.no_sideways(p))
        check(f"d. journal {w}: every tap >= 44 px", not AK.taps(p), AK.taps(p)[:6])
        check(f"d. journal {w}: nothing under the tab bar", not p.evaluate(UNDER_TAB), p.evaluate(UNDER_TAB))
        if w == 393:
            AK.shot(p, "journal_393")
            k = next((k for k in ("rejected", "correction", "question") if jd["totals"].get(k)), None)
            p.click(f".jr-kind[data-k='{k}']")
            p.wait_for_timeout(300)
            days = p.evaluate("() => [...document.querySelectorAll('.jr-day')].map((d) => d.id.slice(2))")
            want = [d["d"] for d in jd["days"] if d["n"].get(k)][:12]
            check(f"d. journal: the '{k}' filter shows only days with that kind", days == want, (days[:3], want[:3]))
            p.click(".jr-kind[data-k='']")
            p.wait_for_timeout(200)
            p.click(".jr-more")
            p.wait_for_timeout(300)
            n2 = p.evaluate("() => document.querySelectorAll('.jr-day').length")
            check("d. journal: 'more days' pages in older days", n2 == min(24, len(jd["days"])), n2)
            p.evaluate("() => window.scrollTo(0, 0)")
            box = p.evaluate("() => { const r = document.querySelector('.jr-strip').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
            p.mouse.click(box[0] + box[2] * 0.02, box[1] + box[3] / 2)
            p.wait_for_timeout(500)
            check("d. journal: a tap on the strip jumps to a day", p.evaluate("() => !!document.querySelector('.jr-day.jr-hit')"))
        check(f"d. journal {w}: 0 console errors, nothing fetched outside the site", not errs and not off, (errs + off)[:3])
        ctx.close()


def main():
    static = "--static" in sys.argv
    pipeline_checks()
    privacy_checks()
    geometry_checks()
    if not static:
        sd, jd = jload("streams.json"), jload("journal.json")
        srv, origin = AK.serve()
        try:
            with AK.browser() as br:
                streams_browser(br, origin, sd)
                journal_browser(br, origin, jd)
        finally:
            srv.shutdown()
    AK.finish()


if __name__ == "__main__":
    main()
