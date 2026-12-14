"""Data Port strategy workspaces (dp-strategy 2026-12-14): Capital Network, Opportunity Atlas, Decision Network, Memory Timeline.

    python -X utf8 -m tests.test_dp_strategy            # static + builders + data + planner-write (node) + browser pass
    python -X utf8 -m tests.test_dp_strategy --fast     # everything but the browser pass

a. the pages: skeleton (dp.css?v=1, own css/js ?v=1, module), dpshell import, no outside hosts, no hidden bot named
b. the builders: `--check` fresh (deterministic: a fresh build equals the published file), sizes
c. the data: real money only (totals = the CSV sums, owner prices), sim apart, no private data (tools/dp/common.leaks), shapes
d. the Planner write (node): plannerAdd keeps every other part of the store, backs it up, refuses odd / full / duplicate stores,
   Undo removes only its project, and the Planner's own normState keeps the new project
e. the browser (393x852 + 375/390/402/430 + 1200): 0 console errors, no sideways scroll, taps >= 44 px, nothing under the tab bar,
   real data on screen, data strings never become markup, the Planner flow end to end (add, undo) on a seeded store
Read only: serves the site folder on a local port, aborts every request off it, writes only into a temp folder.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from tests import agora_kit as AK

ROOT = AK.ROOT
DP = os.path.join(AK.WEB, "renaissance", "dp")
PAGES = ("capital", "opportunity", "decision", "timeline")
HOOK = {"capital": "DP_CAPITAL", "opportunity": "DP_OPPORTUNITY", "decision": "DP_DECISION", "timeline": "DP_TIMELINE"}
HIDDEN = re.compile("bl" + "itz", re.I)          # the hidden bot's name, spelled apart so this file never names it whole
sys.path.insert(0, os.path.join(ROOT, "tools", "dp"))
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
        AK.check(f"a.{p}: skeleton (dp.css?v=1, {p}.css?v=1, module {p}.js?v=1, viewport-fit, theme)",
                 'href="dp.css?v=1"' in html and f'href="{p}.css?v=1"' in html and f'<script type="module" src="{p}.js?v=1">' in html
                 and "viewport-fit=cover" in html and '<main class="dp-page">' in html)
        AK.check(f"a.{p}: uses the shared shell (dpshell.js?v=1, mountShell id '{p}')",
                 "dpshell.js?v=1" in js and f"mountShell({{ id: '{p}' }})" in js)
        hosts = re.findall(r"https?://[^\s'\"`)]+", js + css + html)
        AK.check(f"a.{p}: no outside hosts in the code", all(h.startswith("http://www.w3.org/2000/svg") for h in hosts), hosts)
        AK.check(f"a.{p}: the hidden bot is never named", not HIDDEN.search(js + css + html))
        AK.check(f"a.{p}: no localStorage access outside try/catch (only per-viewer conveniences + the guarded Planner write)",
                 all("try" in js[max(0, m.start() - 160):m.start()] or "storage" in js[max(0, m.start() - 160):m.start()]
                     for m in re.finditer(r"localStorage\.", js)))
        AK.check(f"a.{p}: a ready hook for the suites (window.{HOOK[p]})", f"window.{HOOK[p]} =" in js)
    op = AK.read(os.path.join(DP, "opportunity.js"))
    AK.check("a.opportunity: the Planner write never touches the Planner's own backup key or tasks",
             "ren.planner.backup" not in op and "ren.planner.tasks" not in op and "PREV_KEY = 'dp.planner.prev'" in op)


# ---------------------------------------------------------------------------------------------------------------- b. builders
def builders():
    for p in PAGES:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "dp", f"{p}_build.py"), "--check"], capture_output=True, text=True, cwd=ROOT, timeout=300)
        AK.check(f"b.{p}_build --check: fresh (a fresh build equals the published file)", r.returncode == 0 and "fresh" in r.stdout, r.stdout + r.stderr[-400:])
        size = os.path.getsize(os.path.join(DP, "data", f"{p}.json"))
        AK.check(f"b.{p}.json under 300 KB ({size // 1024} KB)", size < 300_000)


# ------------------------------------------------------------------------------------------------------------------- c. data
def csv_rows(rel):
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def money(v):
    try:
        return float(str(v).replace("$", "").replace(",", ""))
    except ValueError:
        return None


def data_checks():
    docs = {p: data(p) for p in PAGES}
    for p, d in docs.items():
        AK.check(f"c.{p}: contract (v 1, asof, src)", d.get("v") == 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("asof") or "")) and d.get("src"))
        AK.check(f"c.{p}: no private data (common.leaks)", not common.leaks(d), common.leaks(d)[:3])
        raw = json.dumps(d, ensure_ascii=False)
        AK.check(f"c.{p}: the hidden bot is never named", not HIDDEN.search(raw))
        AK.check(f"c.{p}: no e-mail address", not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw))
    c = docs["capital"]
    t = c.get("totals") or {}
    exp = [r for r in csv_rows("research/business/expenses.csv") if (money(r.get("amount_usd")) or 0) > 0]
    spent = round(sum(money(r.get("amount_usd")) for r in exp), 2)
    pay = [r for r in csv_rows("research/business/payouts.csv") if money(r.get("received_usd")) is not None]
    paid = round(sum(money(r.get("received_usd")) for r in pay), 2)
    AK.check(f"c.capital: real spent = expenses.csv sum (${spent})", round((t.get("spent") or {}).get("usd") or 0, 2) == spent, t.get("spent"))
    AK.check(f"c.capital: real paid = payouts.csv sum (${paid}, {len(pay)} rows)", round((t.get("paid") or {}).get("usd") or 0, 2) == paid and (t.get("paid") or {}).get("n") == len(pay), t.get("paid"))
    raw = json.dumps(c)
    AK.check("c.capital: owner's real prices (Builder 50K $91.80, 25K $43 / $63), never list prices",
             91.8 in (c.get("prices") or {}).get("builder50k", []) and {43, 63} <= set((c.get("prices") or {}).get("builder25k", [])), c.get("prices"))
    AK.check("c.capital: the never-bought Rapid EOD 50K #3 is not counted as spent or drafted",
             not any(re.search(r"50K\s*#\s*3", str(r.get("what", ""))) for r in c.get("records", []))
             and any(re.search(r"50K\s*#\s*3", str(r.get("what", ""))) for r in c.get("excluded", [])))
    sim = c.get("sim") or {}
    AK.check("c.capital: sim / eval balances sit in their own block, labelled, never in the real totals",
             "Not money until a payout" in str(sim.get("rule")) and isinstance(sim.get("accounts"), list) and sim["accounts"] and "sim" not in json.dumps(t).lower())
    AK.check("c.capital: unrecorded flows are null (shown as not recorded), never 0",
             all(f.get("usd") is None for f in c.get("flows", []) if f.get("state") in ("none", "not_recorded")) and any(f.get("state") in ("none", "not_recorded") for f in c.get("flows", [])))
    o = docs["opportunity"]
    files_ok = all(os.path.exists(os.path.join(ROOT, f.get("src") or f.get("file"))) for op in o["opps"] for k in ("estimates", "costs", "demand", "assumptions", "dependencies", "risks", "next", "evidence") for f in op.get(k, []))
    AK.check(f"c.opportunity: {len(o['opps'])} opportunities, every fact cites a file that exists", len(o["opps"]) >= 10 and files_ok)
    AK.check("c.opportunity: every $ figure in an estimate is labelled ESTIMATE / About",
             all(re.match(r"(ESTIMATE|About|\$0 to send)", f["text"]) for op in o["opps"] for f in op.get("estimates", [])),
             [f["text"][:60] for op in o["opps"] for f in op.get("estimates", []) if not re.match(r"(ESTIMATE|About|\$0 to send)", f["text"])][:3])
    AK.check("c.opportunity: related ids resolve; Planner departments are the Planner's own", all(r in {x["id"] for x in o["opps"]} for x in o["opps"] for r in x.get("related", []))
             and all(x["dept"] in ("trading", "mercury", "business", "money", "work", "personal", "fitness") for x in o["opps"]))
    dd = docs["decision"]
    ids = {x["id"] for x in dd["decisions"]}
    AK.check(f"c.decision: {len(ids)} decisions, unique ids, every related link resolves",
             len(ids) == len(dd["decisions"]) and all(r["id"] in ids for x in dd["decisions"] for r in x.get("related", [])))
    AK.check("c.decision: hypothetical (study) and actual (record) are separate fields; pending ones have no actual date",
             all("hypo" in x and "actual" in x for x in dd["decisions"]) and all(not x["actual"]["date"] for x in dd["decisions"] if x["status"] in ("open", "waiting")))
    tl = docs["timeline"]
    ev = tl["events"]
    AK.check(f"c.timeline: {len(ev)} dated events, sorted, kinds known, none after asof",
             len(ev) > 100 and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["t"]) for e in ev) and [e["t"] for e in ev] == sorted(e["t"] for e in ev)
             and {e["k"] for e in ev} <= {k["id"] for k in tl["kinds"]} and max(e["t"] for e in ev) <= tl["asof"])
    AK.check("c.timeline: trading weeks only per bot aggregates (never a single fill)",
             all(set(r) <= {"bot", "n", "src", "usd", "won"} for e in ev if e["k"] == "trading" for r in e.get("rows", [])))


# ---------------------------------------------------------------------------------------------------------- d. planner (node)
HARNESS = r"""
const [opp, core] = process.argv.slice(2);
const O = await import(opp), C = await import(core);
const mem = (init) => { const m = new Map(Object.entries(init || {})); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { m.set(k, String(v)); }, removeItem: (k) => m.delete(k), m }; };
const opp1 = { id: 'agency', title: 'Local websites agency', dept: 'business', summary: 'x', estimates: [{ text: 'ESTIMATE: $1', src: 'a.json', line: 2 }], next: [{ text: 'Do one thing' }, { text: 'Then another' }], risks: [{ text: 'It may not sell' }], files: ['a.json'] };
const out = {};
// a real-looking Planner store with other data
const st = C.normState({ kind: 'olympus-planner', v: 2, projects: [{ id: 'p1', name: 'Mine', dept: 'work', status: 'active', created: '2026-12-01' }], goals: [{ id: 'g1', title: 'Goal', level: 'year' }] });
const before = JSON.stringify(st);
const s1 = mem({ 'ren.planner.v2': before, 'ren.planner.backup': 'PLANNER-OWN', 'ren.planner.tasks': '[1]' });
const r1 = O.plannerAdd(s1, opp1, '2026-12-14', 1765700000000);
const after = JSON.parse(s1.getItem('ren.planner.v2'));
out.added = r1.ok && after.projects.length === 2 && after.projects[1].id === 'dpoagency';
out.othersKept = JSON.stringify(after.goals) === JSON.stringify(st.goals) && after.projects[0].name === 'Mine' && s1.getItem('ren.planner.backup') === 'PLANNER-OWN' && s1.getItem('ren.planner.tasks') === '[1]';
out.backup = JSON.parse(s1.getItem('dp.planner.prev')).raw === before;
const norm = C.normState(after);
const p = norm.projects.find((x) => x.id === 'dpoagency');
out.normKeeps = !!p && p.name === 'Local websites agency' && p.dept === 'business' && p.milestones.length === 2 && p.risks.length === 1 && p.created === '2026-12-14';
out.dup = O.plannerAdd(s1, opp1, '2026-12-14', 1).code === 'exists';
const u = O.plannerUndo(s1, 'dpoagency', 2);
const back = JSON.parse(s1.getItem('ren.planner.v2'));
out.undo = u.ok && back.projects.length === 1 && back.projects[0].id === 'p1' && JSON.stringify(back.goals) === JSON.stringify(st.goals);
// odd stores are left exactly as they were
for (const [name, raw] of [['garbage', '{not json'], ['array', '[]'], ['projectsNotArray', '{"projects":{}}']]) {
  const s = mem({ 'ren.planner.v2': raw });
  const r = O.plannerAdd(s, opp1, '2026-12-14', 1);
  out['refuse_' + name] = !r.ok && s.getItem('ren.planner.v2') === raw && s.getItem('dp.planner.prev') === null;
}
const full = { kind: 'olympus-planner', v: 2, projects: Array.from({ length: 60 }, (_, i) => ({ id: 'p' + i, name: 'P' + i })) };
const sf = mem({ 'ren.planner.v2': JSON.stringify(full) });
out.refuseFull = O.plannerAdd(sf, opp1, '2026-12-14', 1).code === 'full' && sf.getItem('ren.planner.v2') === JSON.stringify(full);
// no Planner yet: a minimal store the Planner fills in on open
const s0 = mem({});
out.fresh = O.plannerAdd(s0, opp1, '2026-12-14', 1).ok && C.normState(JSON.parse(s0.getItem('ren.planner.v2'))).projects.length === 1;
// a phone that refuses the write: nothing changes
const sr = mem({ 'ren.planner.v2': before }); const real = sr.setItem; let n = 0;
sr.setItem = (k, v) => { if (k === 'ren.planner.v2') throw new Error('QuotaExceeded'); real(k, v); n++; };
out.refuseWrite = !O.plannerAdd(sr, opp1, '2026-12-14', 1).ok && sr.getItem('ren.planner.v2') === before;
// the read-back fails (a store that silently drops the write): restored
const sv = mem({ 'ren.planner.v2': before }); const rs = sv.setItem;
sv.setItem = (k, v) => { if (k === 'ren.planner.v2' && String(v).includes('dpoagency')) return; rs(k, v); };
out.verify = O.plannerAdd(sv, opp1, '2026-12-14', 1).code === 'verify' && sv.getItem('ren.planner.v2') === before;
console.log(JSON.stringify(out));
"""


def planner():
    exe = shutil.which("node")
    if not exe:
        AK.check("d.planner: node is available", False, "no node")
        return
    tmp = tempfile.mkdtemp(prefix="dps-")
    try:
        shutil.copy(os.path.join(DP, "opportunity.js"), os.path.join(tmp, "opportunity.mjs"))
        shutil.copy(os.path.join(AK.WEB, "renaissance", "plancore.js"), os.path.join(tmp, "plancore.mjs"))
        h = os.path.join(tmp, "h.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "./opportunity.mjs", "./plancore.mjs"], capture_output=True, text=True, timeout=60, cwd=tmp)
        if r.returncode:
            AK.check("d.planner: harness ran", False, r.stderr[-800:])
            return
        out = json.loads(r.stdout.strip().splitlines()[-1])
        for k, v in out.items():
            AK.check(f"d.planner: {k}", v is True, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------------------------------------------- e. browser
UNDER_TAB = """() => { const tb = document.querySelector('nav.tabbar'); if (!tb) return 'no tab bar';
  window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' });
  const top = tb.getBoundingClientRect().top, kids = [...document.querySelectorAll('main.dp-page > *')].filter((e) => e.getBoundingClientRect().height);
  const last = kids[kids.length - 1]; if (!last) return 'empty';
  const b = Math.max(...[...last.querySelectorAll('*')].map((e) => e.getBoundingClientRect().bottom), last.getBoundingClientRect().bottom);
  return b <= top + 1 ? '' : `last content ends at ${Math.round(b)}, tab bar starts ${Math.round(top)}`; }"""
REAL = {
    "capital": "$91.80",
    "opportunity": "Local websites agency",
    "decision": "decisions on record",
    "timeline": "What Olympus knew on",
}
POISON_KEYS = {"title", "short", "s", "q", "question", "text", "summary", "label", "what", "note", "name", "sub"}


def poison(obj):
    if isinstance(obj, dict):
        return {k: (v + '<img id="xss" src="x">' if k in POISON_KEYS and isinstance(v, str) else poison(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [poison(x) for x in obj]
    return obj


def browser():
    srv, origin = AK.serve()
    bad = {p: json.dumps(poison(data(p))) for p in PAGES}
    srv2, origin2 = AK.serve({f"/renaissance/dp/data/{p}.json": bad[p] for p in PAGES})
    try:
        with AK.browser() as br:
            for w, hgt in ((393, 852), (375, 667), (390, 844), (402, 874), (430, 932), (1200, 860)):
                for p in PAGES:
                    ctx, pg, errs, seen, off = AK.page(br, origin, w, hgt, reduced=(w == 390))
                    try:
                        pg.goto(f"{origin}/renaissance/dp/{p}.html")
                        pg.wait_for_function(f"window.{HOOK[p]} && window.{HOOK[p]}.ready()", timeout=30000, polling=200)
                        pg.wait_for_timeout(1100 if w == 393 else 500)
                        tag = f"e.{p} {w}x{hgt}"
                        AK.check(f"{tag}: 0 console errors", not errs, errs[:3])
                        AK.check(f"{tag}: no sideways scroll", AK.no_sideways(pg))
                        t = AK.taps(pg)
                        AK.check(f"{tag}: every tap target >= 44 px", not t, t[:6])
                        AK.check(f"{tag}: real data on screen ({REAL[p]!r})", REAL[p] in pg.inner_text("main"))
                        u = pg.evaluate(UNDER_TAB)
                        AK.check(f"{tag}: nothing under the tab bar", not u, u)
                        AK.check(f"{tag}: no request off the site", not off, off[:3])
                        if w == 393:
                            if p == "capital":
                                n = pg.evaluate("[...document.querySelectorAll('.cap-svg .strand')].reduce((s, p) => s + (p.getAttribute('d').match(/M/g) || []).length, 0)")
                                AK.check(f"{tag}: the Sankey draws measured strands ({n} strands, 1 per $ unit)", n > 20, n)
                            if p == "opportunity":
                                planner_flow(pg, tag)
                            if p == "decision":
                                n0 = pg.evaluate("document.querySelector('.dc-focus h3').textContent")
                                pg.evaluate("document.querySelector('.dc-row[data-id=\"buy-rapid50-now\"]').click()")
                                pg.wait_for_timeout(300)
                                rel = pg.evaluate("document.querySelectorAll('.dc-fsvg g.rel').length")
                                if rel:
                                    pg.evaluate("document.querySelector('.dc-fsvg g.rel').dispatchEvent(new MouseEvent('click', { bubbles: true }))")
                                    pg.wait_for_timeout(300)
                                n1 = pg.evaluate("document.querySelector('.dc-focus h3').textContent")
                                AK.check(f"{tag}: focus moves (list -> decision -> its related decision)", rel > 0 and n1 != n0 and "Rapid" in n1, (rel, n0[:40], n1[:40]))
                                AK.check(f"{tag}: hypothetical and actual both drawn", pg.evaluate("!!document.querySelector('.dc-fsvg .e.ac') && !!document.querySelector('.dc-hy') && !!document.querySelector('.dc-ac')"))
                            if p == "timeline":
                                before = pg.evaluate("document.querySelector('.tl-kgrid b').textContent")
                                pg.evaluate("(() => { const r = document.getElementById('tl-at'); r.value = '300'; r.dispatchEvent(new Event('input', { bubbles: true })); })()")
                                pg.wait_for_timeout(400)
                                after = pg.evaluate("document.querySelector('.tl-kgrid b').textContent")
                                lst = pg.evaluate("[...document.querySelectorAll('.tl-ev .m span:first-child')].map((e) => e.textContent).slice(0, 3)")
                                AK.check(f"{tag}: the slider moves what Olympus knew ({before} -> {after} state updates)", before != after, (before, after, lst))
                                for z in ("Day", "Month", "Year", "Week"):
                                    pg.evaluate(f"[...document.querySelectorAll('.tl-zoom button')].find((b) => b.textContent === '{z}').click()")
                                    pg.wait_for_timeout(150)
                                AK.check(f"{tag}: every zoom draws its lanes", pg.evaluate("document.querySelectorAll('.tl-svg rect.b').length") > 5 and not errs, errs[:2])
                    finally:
                        ctx.close()
            for p in PAGES:      # data strings never become markup
                ctx, pg, errs, seen, off = AK.page(br, origin2, 393, 852)
                try:
                    pg.goto(f"{origin2}/renaissance/dp/{p}.html")
                    pg.wait_for_function(f"window.{HOOK[p]} && window.{HOOK[p]}.ready()", timeout=30000, polling=200)
                    pg.wait_for_timeout(600)
                    if p == "opportunity":
                        pg.evaluate("document.querySelector('.op-card').click()")
                        pg.wait_for_timeout(300)
                    AK.check(f"e.{p}: data strings stay text (no markup from data)", pg.evaluate("!document.getElementById('xss')") and "<img" in pg.inner_text("body"))
                finally:
                    ctx.close()
    finally:
        srv.shutdown()
        srv2.shutdown()


def planner_flow(pg, tag):
    seed = json.dumps({"kind": "olympus-planner", "v": 2, "projects": [{"id": "p1", "name": "Mine", "dept": "work", "status": "active"}], "goals": [{"id": "g1", "title": "G"}]})
    pg.evaluate("(s) => localStorage.setItem('ren.planner.v2', s)", seed)
    pg.evaluate("document.querySelector('.op-card[data-opp=\"agency\"]').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelector('.dp-sheet [data-act=\"planner\"]').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelector('.dp-sheet [data-act=\"add\"]').click()")
    pg.wait_for_timeout(250)
    st = json.loads(pg.evaluate("localStorage.getItem('ren.planner.v2')"))
    prev = json.loads(pg.evaluate("localStorage.getItem('dp.planner.prev')") or "{}")
    AK.check(f"{tag}: Planner flow adds one project, keeps the rest, keeps a copy", [p["id"] for p in st["projects"]] == ["p1", "dpoagency"] and st.get("goals") == [{"id": "g1", "title": "G"}] and prev.get("raw") == seed,
             (st.get("projects"), prev.get("raw", "")[:80]))
    msg = pg.evaluate("document.querySelector('.op-msg') && document.querySelector('.op-msg').textContent")
    AK.check(f"{tag}: Planner flow tells what happened", bool(msg) and "Planner" in msg, msg)
    pg.evaluate("document.querySelector('.dp-sheet [data-act=\"undo\"]').click()")
    pg.wait_for_timeout(250)
    st = json.loads(pg.evaluate("localStorage.getItem('ren.planner.v2')"))
    AK.check(f"{tag}: Undo removes only that project", [p["id"] for p in st["projects"]] == ["p1"] and st.get("goals") == [{"id": "g1", "title": "G"}], st.get("projects"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)


def main():
    static()
    builders()
    data_checks()
    planner()
    if "--fast" not in sys.argv:
        browser()
    AK.finish()


if __name__ == "__main__":
    main()
