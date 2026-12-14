"""Data Port research workspaces (dp-research 2026-12-14): Research Genome, Intelligence Matrix, Market Intelligence, Evidence Explorer.

    python -X utf8 -m tests.test_dp_research            # static + builders + data + permanence + browser pass (~4-6 min)
    python -X utf8 -m tests.test_dp_research --fast     # everything but the browser pass

a. the pages: skeleton (dp.css?v=1, own css/js ?v=1, module), dpshell import + mountShell id, no outside hosts, no hidden bot named,
   storage only in try/catch, a ready hook for the suites
b. the builders: `--check` fresh (deterministic: a fresh build equals the published files, the genome's seen ledger included), gz sizes
c. the data: no hidden bot, no private data (tools/site_privacy via tools/dp/common.leaks), shapes; the matrix cells = the aggregate of
   the trades they list (recomputed here), missing cells are null (never a zero); market links end on real nodes and strategy counts
   = the matrix trades; every evidence source file exists, its line exists, the excerpt is <= 200 chars and is in that line, verified
   claims recompute within tolerance, every commit resolves in git; every genome run / item id is unique, every hypothesis lists real runs
d. permanence: a rejection that vanished from its source (a fake row in a temp copy of the seen ledger) is still published as kept
e. the browser (393x852 + 375/390/402/430 + 1200): 0 console errors, no sideways scroll, taps >= 44 px, nothing under the tab bar, real
   data on screen, no request off the site; at 393 each workspace's sheet opens from its own interaction (genome tap, matrix cell with
   its records, market node, evidence claim); no idle animation loop; reduced motion at 390; data strings never become markup
Read only: serves the site folder on a local port, aborts every request off it, writes only into a temp folder.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import subprocess
import sys
import tempfile

from tests import agora_kit as AK

ROOT = AK.ROOT
DP = os.path.join(AK.WEB, "renaissance", "dp")
PAGES = ("genome", "matrix", "market", "evidence")
BUILDERS = ("genome", "matrix", "market", "evidence")      # the order tools/ship.py runs them (market + evidence read genome.json)
FILES = ("genome", "genome_detail", "matrix", "market", "evidence")
HOOK = {"genome": "DP_GENOME", "matrix": "DP_MATRIX", "market": "DP_MARKET", "evidence": "DP_EVIDENCE"}
GZ_MAX = {"genome": 260_000, "genome_detail": 260_000, "matrix": 90_000, "market": 30_000, "evidence": 140_000}
HIDDEN = re.compile("bl" + "itz", re.I)          # the hidden bot's name, spelled apart so this file never names it whole
sys.path.insert(0, os.path.join(ROOT, "tools", "dp"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import common  # noqa: E402


def data(name):
    with open(os.path.join(DP, "data", f"{name}.json"), encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------------------------------------------------------- a. pages
def static():
    for p in PAGES:
        html = AK.read(os.path.join(DP, f"{p}.html"))
        js = AK.read(os.path.join(DP, f"{p}.js"))
        css = AK.read(os.path.join(DP, f"{p}.css"))
        AK.check(f"a.{p}: skeleton (dp.css?v=1, {p}.css?v=1, module {p}.js?v=1, viewport-fit, dark)",
                 'href="dp.css?v=1"' in html and f'href="{p}.css?v=1"' in html and f'<script type="module" src="{p}.js?v=1">' in html
                 and "viewport-fit=cover" in html and re.search(r'<main class="dp-page[ "]', html) is not None)
        AK.check(f"a.{p}: uses the shared shell (dpshell.js?v=1, mountShell id '{p}')", "dpshell.js?v=1" in js and f"mountShell({{ id: '{p}' }})" in js)
        hosts = re.findall(r"https?://[^\s'\"`)]+", js + css + html)
        AK.check(f"a.{p}: no outside hosts in the code", all(h.startswith("http://www.w3.org/2000/svg") for h in hosts), hosts)
        AK.check(f"a.{p}: the hidden bot is never named", not HIDDEN.search(js + css + html))
        AK.check(f"a.{p}: localStorage only inside try/catch (a per-viewer convenience)",
                 all("try" in js[max(0, m.start() - 160):m.start()] for m in re.finditer(r"localStorage\.", js)))
        AK.check(f"a.{p}: a ready hook for the suites (window.{HOOK[p]})", f"window.{HOOK[p]} =" in js)
        AK.check(f"a.{p}: an honest empty state when its data file is missing", "dp-empty" in js and "missing" in js)
    g = AK.read(os.path.join(DP, "genome.js"))
    AK.check("a.genome: no idle frame loop (redraws only on interaction)", "requestAnimationFrame(() => { raf = 0; draw(); })" in g and "setInterval" not in g)


# ---------------------------------------------------------------------------------------------------------------- b. builders
def builders():
    for p in BUILDERS:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "dp", f"{p}_build.py"), "--check"], capture_output=True, text=True, cwd=ROOT, timeout=600)
        AK.check(f"b.{p}_build --check: fresh (a fresh build equals the published file)", r.returncode == 0 and "fresh" in r.stdout and "STALE" not in r.stdout,
                 r.stdout[-400:] + r.stderr[-400:])
    for f in FILES:
        with open(os.path.join(DP, "data", f"{f}.json"), "rb") as fh:
            gz = len(gzip.compress(fh.read(), 6))
        AK.check(f"b.{f}.json gzipped under {GZ_MAX[f] // 1000} KB ({gz // 1000} KB)", gz < GZ_MAX[f])


# ------------------------------------------------------------------------------------------------------------------- c. data
def agg(rows, low):
    if not rows:
        return None
    n = len(rows)
    wins = [x["u"] for x in rows if x["u"] > 0]
    gl = -sum(x["u"] for x in rows if x["u"] < 0)
    return {"n": n, "win": round(100.0 * len(wins) / n, 1), "pf": round(sum(wins) / gl, 2) if gl > 0 else None, "net": round(sum(x["u"] for x in rows)),
            "avg_r": round(sum(x["r"] for x in rows) / n, 3), "first": rows[0]["t"][:10], "last": rows[-1]["t"][:10], "low": n < low}


def in_period(t, per):
    return per == "all" or (per == "2026" and t[:4] == "2026") or (per == "2021-25" and "2021" <= t[:4] <= "2025")


def data_checks():
    for f in FILES + ("../../../../../research/dataport/genome_seen",):
        path = os.path.normpath(os.path.join(DP, "data", f"{f}.json"))
        raw = AK.read(path)
        nm = os.path.basename(path)
        AK.check(f"c.{nm}: the hidden bot is never named", not HIDDEN.search(raw))
        AK.check(f"c.{nm}: no private data (site_privacy scan)", not common.leaks(json.loads(raw)))
    # genome
    g = data("genome")
    ids = [r["id"] for r in g["runs"]] + [x["id"] for h in g["hyps"] for x in (h.get("items") or [])]
    AK.check(f"c.genome: every run / item id is unique ({len(ids)})", len(ids) == len(set(ids)))
    runs = {r["id"] for r in g["runs"]}
    AK.check("c.genome: every hypothesis lists only real runs", all(r in runs for h in g["hyps"] for r in (h.get("runs") or [])))
    AK.check("c.genome: statuses are live / tested / rejected / insufficient", {h["st"] for h in g["hyps"]} <= {"live", "tested", "rejected", "insufficient"})
    AK.check(f"c.genome: counts match the lists ({g['counts'].get('hypotheses')} hypotheses, {g['counts'].get('runs')} runs)",
             g["counts"].get("hypotheses") == len(g["hyps"]) and g["counts"].get("runs") == len(g["runs"]))
    seen = json.loads(AK.read(os.path.join(ROOT, "research", "dataport", "genome_seen.json")))
    pub = set(ids) | {h["id"] for h in g["hyps"]}
    miss = [x["id"] for x in seen["items"] if x["id"] not in pub and ("w:" + x["id"]) not in pub]
    AK.check(f"c.genome: every rejection in the seen ledger is published ({len(seen['items'])} kept)", not miss, miss[:5])
    hyp = {h["id"] for h in g["hyps"]}
    AK.check(f"c.genome: duplicate pairs point at real hypotheses ({len(g['dups'])})", all(d["a"] in hyp and d["b"] in hyp for d in g["dups"]))
    # matrix: cells = the aggregate of their records; missing = null, never a zero
    m = data("matrix")
    bad, cells = [], 0
    for mx in m["matrices"]:
        if mx["id"] in ("regime", "session"):
            cols = [c["id"] for c in mx["cols"]]
            for per in mx["cells"]:
                for ri, s in enumerate(mx["rows"]):
                    for ci, c in enumerate(cols):
                        rows = [t for t in m["trades"] if t["s"] == s and t[mx["key"]] == c and in_period(t["t"], per)]
                        cells += 1
                        if mx["cells"][per][ri][ci] != agg(rows, m["low"]):
                            bad.append((mx["id"], per, s, c))
    AK.check(f"c.matrix: every trade cell = the aggregate of its records ({cells} cells)", not bad, bad[:4])
    zeros = [(mx["id"], i, j) for mx in m["matrices"] for i, row in enumerate(mx["cells"] if isinstance(mx["cells"], list) else []) for j, c in enumerate(row)
             if c is not None and (c.get("n") == 0 or c.get("days") == 0)]
    AK.check("c.matrix: missing cells are null, never a zero record", not zeros, zeros[:4])
    res = next(x for x in m["matrices"] if x["id"] == "research")
    AK.check("c.matrix: research cells flag < 5 runs as low and never list more runs than they count",
             all(c is None or (c["low"] == (c["n"] < 5) and len(c["recs"]) <= c["n"]) for row in res["cells"] for c in row))
    AK.check("c.matrix: the caution is about association, not proof", "not proof" in m["caution"])
    # market
    k = data("market")
    nodes = {n["id"]: n for n in k["nodes"]}
    AK.check(f"c.market: every link ends on a real node ({len(k['links'])})", all(l["a"] in nodes and l["b"] in nodes for l in k["links"]))
    per_s = {}
    for t in m["trades"]:
        per_s[t["s"]] = per_s.get(t["s"], 0) + 1
    AK.check("c.market: each strategy's trade count = the matrix ledgers", all(nodes["s:" + s]["stats"]["n"] == n for s, n in per_s.items()), per_s)
    AK.check("c.market: live fills stay private (aggregate only, no count)", all(l["n"] == 0 for l in k["links"] if l["b"] == "o:live"))
    AK.check("c.market: GEX only from the real file, as an association", k["gex"]["file"] == "data/GEX_1d.csv" and "not proof" in k["gex"]["how"]
             and os.path.exists(os.path.join(ROOT, "data", "GEX_1d.csv")))
    # evidence
    e = data("evidence")
    probs, lines_cache = [], {}
    for c in e["claims"]:
        s = c.get("src") or {}
        fp = os.path.join(ROOT, s.get("file", ""))
        if not os.path.isfile(fp):
            probs.append(("no file", c["id"], s.get("file")))
            continue
        if len(s.get("excerpt") or "") > 201:
            probs.append(("long excerpt", c["id"]))
        if s.get("line"):
            if fp not in lines_cache:
                with open(fp, encoding="utf-8") as fh:
                    lines_cache[fp] = fh.read().splitlines()
            L = lines_cache[fp]
            ex = (s.get("excerpt") or "").rstrip("…").strip()[:60]
            norm = lambda x: re.sub(r"[^a-z0-9]+", "", x.lower())   # noqa: E731
            if s["line"] > len(L) or (ex and norm(ex)[:30] not in norm(" ".join(L[s["line"] - 1:s["line"] + 2]))):
                probs.append(("excerpt not on its line", c["id"], s["file"], s["line"]))
    AK.check(f"c.evidence: every source file + line exists and holds its excerpt ({len(e['claims'])} claims)", not probs, probs[:4])
    import evidence_build as EB
    ver = [c for c in e["claims"] if c["ev"] == "verified"]
    AK.check(f"c.evidence: verified claims recompute within the builder's stated tolerance ({len(ver)})",
             ver and all(EB.close(c["calc"]["claimed"], c["calc"]["recomputed"], c["metric"]) for c in ver))
    off = [c["id"] for c in e["claims"] if c["kind"] == "performance" and c.get("calc") and any(x["kind"] == "recomputation" for x in c.get("con") or [])
           and EB.close(c["calc"]["claimed"], c["calc"]["recorded"], c["metric"])]
    AK.check("c.evidence: a conflict with its own file really differs from the file", not off, off[:3])
    AK.check("c.evidence: conflicting claims list what conflicts", all(c.get("con") for c in e["claims"] if c["ev"] == "conflicting"))
    commits = sorted({c["prov"]["commit"] for c in e["claims"] if c.get("prov", {}).get("commit")})
    r = subprocess.run(["git", "cat-file", "--batch-check"], input="\n".join(commits) + "\n", capture_output=True, text=True, cwd=ROOT, timeout=60)
    missing = [ln for ln in r.stdout.splitlines() if ln.endswith("missing")]
    AK.check(f"c.evidence: every provenance commit resolves in git ({len(commits)})", r.returncode == 0 and not missing, missing[:3])


# --------------------------------------------------------------------------------------------------------------- d. permanence
def permanence():
    import genome_build as G
    old = G.SEEN
    with tempfile.TemporaryDirectory() as tmp:
        seen = json.loads(AK.read(str(old)))
        fake = {"id": "zz_dp_research_gone", "kind": "item", "fam": "filters", "title": "A rejected idea whose source line was removed",
                "date": "2026-01-02", "why": "test row (tests/test_dp_research.py)", "src": "docs/TESTED_AND_REJECTED.md"}
        seen["items"].append(fake)
        p = os.path.join(tmp, "genome_seen.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(seen, fh)
        G.SEEN = type(old)(p)
        try:
            doc, _detail, seen_doc = G.build_all()
        finally:
            G.SEEN = old
    kept = [x for h in doc["hyps"] if h.get("kind") == "kept" for x in (h.get("items") or []) if x["id"] == fake["id"]]
    AK.check("d.permanence: a rejection gone from its source is still published (kept, marked gone)", len(kept) == 1 and kept[0].get("gone") is True, kept)
    AK.check("d.permanence: the seen ledger keeps the row", any(x["id"] == fake["id"] for x in seen_doc["items"]))


# ---------------------------------------------------------------------------------------------------------------- e. browser
UNDER_TAB = """() => { const tb = document.querySelector('nav.tabbar'); if (!tb) return 'no tab bar';
  window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' });
  const top = tb.getBoundingClientRect().top, kids = [...document.querySelectorAll('main.dp-page > *')].filter((e) => e.getBoundingClientRect().height);
  const last = kids[kids.length - 1]; if (!last) return 'empty';
  const b = Math.max(...[...last.querySelectorAll('*')].map((e) => e.getBoundingClientRect().bottom), last.getBoundingClientRect().bottom);
  return b <= top + 1 ? '' : `last content ends at ${Math.round(b)}, tab bar starts ${Math.round(top)}`; }"""
REAL = {"genome": "stored backtests", "matrix": "backtest trades", "market": "LIT trades read", "evidence": "claims traced"}
RAF = "window.__raf = 0; (() => { const o = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = (f) => { window.__raf++; return o(f); }; })();"
POISON_KEYS = {"text", "t", "lab", "label", "title", "name", "sub", "excerpt", "line", "why"}


def poison(obj):
    if isinstance(obj, dict):
        return {k: (v + '<img id="xss" src="x">' if k in POISON_KEYS and isinstance(v, str) else poison(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [poison(x) for x in obj]
    return obj


def sheet_open(pg):
    return pg.evaluate("(() => { const s = document.querySelector('.dp-sheet.open'); if (!s) return ''; const r = s.getBoundingClientRect(); return r.height > 40 ? s.textContent : ''; })()")


def interact(pg, p, tag):
    if p == "genome":
        g = data("genome")
        hid = next(h["id"] for h in g["hyps"] if h["kind"] == "runs" and len(h["runs"]) > 5)
        ok = pg.evaluate(f"window.DP_GENOME.select({json.dumps(hid)})")
        pg.wait_for_timeout(400)
        t = sheet_open(pg)
        AK.check(f"{tag}: a hypothesis opens its variants, results and sources", ok and all(w in t for w in ("Parameter variants", "Sources")), t[:200])
        pg.keyboard.press("Escape")
        pg.evaluate("window.DP_GENOME.detail()")
        ok = pg.evaluate(f"window.DP_GENOME.select({json.dumps(g['runs'][0]['id'])})")
        pg.wait_for_timeout(500)
        t = sheet_open(pg)
        AK.check(f"{tag}: a run opens its recorded metrics (2026 vs 2021-25)", ok and "Profit factor" in t and "2021-25" in t, t[:200])
        pg.keyboard.press("Escape")
        pg.fill("#rgq", "stop")
        pg.wait_for_timeout(300)
        n = pg.evaluate("document.querySelectorAll('#rgres button').length")
        pg.evaluate("document.querySelector('#rgres button') && document.querySelector('#rgres button').click()")
        pg.wait_for_timeout(400)
        AK.check(f"{tag}: search finds and opens a node ({n} results)", n > 0 and bool(sheet_open(pg)))
        pg.keyboard.press("Escape")
        pg.fill("#rgq", "")
        pg.evaluate("document.querySelector('.rg-dups button').click()")
        pg.wait_for_timeout(300)
        t = sheet_open(pg)
        AK.check(f"{tag}: a likely-duplicate pair opens side by side", "Compare two experiments" in t, t[:160])
        pg.keyboard.press("Escape")
    elif p == "matrix":
        pg.evaluate("document.querySelector('.mx-cell[data-r=\"0\"][data-c=\"0\"]').click()")
        pg.wait_for_timeout(300)
        t = sheet_open(pg)
        AK.check(f"{tag}: a cell opens its sample, units, dates, calculation and records", all(w in t for w in ("Trades (n)", "Dates", "Units", "Calculation", "Records behind it")), t[:200])
        n_rows = pg.evaluate("document.querySelectorAll('.dp-sheet.open .mx-trades tbody tr').length")
        n_cell = pg.evaluate("window.DP_MATRIX.state().picked && 1")
        AK.check(f"{tag}: the records table lists trades ({n_rows})", n_rows > 0 and n_cell == 1)
        pg.keyboard.press("Escape")
        pg.evaluate("document.querySelector('[data-m=\"research\"]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('.mx-cell[data-r=\"0\"]:not(.miss)').click()")
        pg.wait_for_timeout(300)
        t = sheet_open(pg)
        AK.check(f"{tag}: a research cell lists its runs with Genome links", "Records behind it" in t and pg.evaluate("document.querySelectorAll('.dp-sheet.open a[href^=\"genome.html?id=\"]').length") > 0, t[:200])
        pg.keyboard.press("Escape")
        pg.evaluate("document.querySelector('[data-m=\"session\"]').click()")
        pg.evaluate("document.querySelector('[data-p=\"all\"]').click()")
        pg.wait_for_timeout(200)
        sess = next(x for x in data("matrix")["matrices"] if x["id"] == "session")
        nulls = sum(1 for row in sess["cells"]["all"] for c in row if c is None)
        hatched = pg.evaluate("document.querySelectorAll('.mx-cell.miss').length")
        AK.check(f"{tag}: every missing cell is hatched, not a zero ({hatched} of {nulls})", hatched == nulls and nulls > 0 and "missing" in pg.inner_text("main"))
        pg.evaluate("document.querySelector('[data-m=\"regime\"]').click()")
    elif p == "market":
        ok = pg.evaluate("window.DP_MARKET.open('s:LIT')")
        pg.wait_for_timeout(300)
        t = sheet_open(pg)
        AK.check(f"{tag}: a node opens its trades, connections and research", ok and all(w in t for w in ("Trades (n)", "Connections", "Research on it")), t[:200])
        n = pg.evaluate("document.querySelectorAll('.mk-links path').length")
        AK.check(f"{tag}: the flow draws every connection ({n})", n == len(data("market")["links"]))
        pg.keyboard.press("Escape")
    elif p == "evidence":
        cid = next(c["id"] for c in data("evidence")["claims"] if c["ev"] == "conflicting" and c.get("calc"))
        ok = pg.evaluate(f"window.DP_EVIDENCE.open({json.dumps(cid)})")
        pg.wait_for_timeout(300)
        t = sheet_open(pg)
        AK.check(f"{tag}: a claim opens source, calculation, conflicts and provenance", ok and all(w in t for w in ("Source", "Calculation", "Conflicting records", "Provenance", "Recomputed")), t[:200])
        pg.keyboard.press("Escape")
        before = pg.evaluate("window.DP_EVIDENCE.shown()")
        pg.evaluate("document.querySelector('[data-ev=\"conflicting\"]').click()")
        pg.wait_for_timeout(150)
        after = pg.evaluate("window.DP_EVIDENCE.shown()")
        AK.check(f"{tag}: the evidence filters narrow the claims ({before} -> {after})", after < before)
        pg.evaluate("document.querySelector('[data-ev=\"conflicting\"]').click()")


def browser():
    srv, origin = AK.serve()
    srv2, origin2 = AK.serve({f"/renaissance/dp/data/{f}.json": json.dumps(poison(data(f))) for f in FILES})
    try:
        with AK.browser() as br:
            for w, hgt in ((393, 852), (375, 667), (390, 844), (402, 874), (430, 932), (1200, 860)):
                for p in PAGES:
                    ctx, pg, errs, seen, off = AK.page(br, origin, w, hgt, reduced=(w == 390))
                    ctx.add_init_script(RAF)
                    try:
                        pg.goto(f"{origin}/renaissance/dp/{p}.html")
                        pg.wait_for_function(f"window.{HOOK[p]} && window.{HOOK[p]}.ready()", timeout=60000, polling=200)
                        pg.wait_for_timeout(1200 if w == 393 else 600)
                        tag = f"e.{p} {w}x{hgt}"
                        AK.check(f"{tag}: 0 console errors", not errs, errs[:3])
                        AK.check(f"{tag}: no sideways scroll", AK.no_sideways(pg))
                        t = AK.taps(pg)
                        AK.check(f"{tag}: every tap target >= 44 px", not t, t[:6])
                        AK.check(f"{tag}: real data on screen ({REAL[p]!r})", REAL[p] in pg.inner_text("main"))
                        u = pg.evaluate(UNDER_TAB)
                        AK.check(f"{tag}: nothing under the tab bar", not u, u)
                        AK.check(f"{tag}: no request off the site", not off, off[:3])
                        if w in (393, 1200):
                            r0 = pg.evaluate("window.__raf")
                            pg.wait_for_timeout(1000)
                            r1 = pg.evaluate("window.__raf")
                            AK.check(f"{tag}: no idle animation loop ({r1 - r0} frames in 1 s idle)", r1 - r0 <= 1)
                        if w == 393 or (w == 1200 and p in ("matrix", "market")):
                            interact(pg, p, tag)
                            t = AK.taps(pg)
                            AK.check(f"{tag}: taps >= 44 px after opening details", not t, t[:6])
                            AK.check(f"{tag}: still 0 console errors after the interactions", not errs, errs[:3])
                    finally:
                        ctx.close()
            for p in PAGES:      # data strings never become markup
                ctx, pg, errs, seen, off = AK.page(br, origin2, 393, 852)
                try:
                    pg.goto(f"{origin2}/renaissance/dp/{p}.html")
                    pg.wait_for_function(f"window.{HOOK[p]} && window.{HOOK[p]}.ready()", timeout=60000, polling=200)
                    pg.wait_for_timeout(700)
                    if p == "market":
                        pg.evaluate("window.DP_MARKET.open('l:buildup')")
                    if p == "evidence":
                        pg.evaluate(f"window.DP_EVIDENCE.open({json.dumps(data('evidence')['claims'][0]['id'])})")
                    pg.wait_for_timeout(300)
                    AK.check(f"e.{p}: data strings stay text (no markup from data)", pg.evaluate("!document.getElementById('xss')") and "<img" in pg.inner_text("body"))
                finally:
                    ctx.close()
    finally:
        srv.shutdown()
        srv2.shutdown()


def main():
    static()
    builders()
    data_checks()
    permanence()
    if "--fast" not in sys.argv:
        browser()
    AK.finish()


if __name__ == "__main__":
    main()
