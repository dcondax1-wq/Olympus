"""DASH v7 lane "core": the CORE supercomputer section (nq/x-core.js + .css, lab nq/lab-core.html, data nq/core.json from
tools/core_build.py). Paper only, read only, no network.

    python -X utf8 -m tests.test_dash_core [--shots]

  a. builder: core.json is rebuilt from its sources; every account number equals nq/payfan.json, the LIT study equals
     research/lab/montecarlo.json, fleet plan K equals research/fleetplan-*/results.json; a value missing from the source is null
     (never made up); no BLITZ; lane names only (no "Zlarior", no broker id digits)
  b. static: palette, textContent only (no innerHTML), GET only, no own WebGL context (only NQX.gl.view), js <= 140 KB
  c. browser 390 x 844 (node playwright, chromium.launch() with no options): the headline + tiles show exactly core.json's numbers on every tab, "—" where the
     data has none (eval payout P50), never BLITZ; 3D on = the shared engine draws (1 view); ?gl=off = the SVG poster (fan paths drawn);
     no sideways scroll, taps >= 44 px, 0 console errors; long tasks from our JS (3D off) <= 120 ms. --shots: research/handoff/2026-12-03/dash7/core/
"""
from __future__ import annotations

import functools
import glob
import http.server
import json
import os
import re
import shutil
import subprocess
import tempfile
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash8", "core")
FAILS: list = []
DASH = "—"


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:500]}"))
    if not ok:
        FAILS.append(name)


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def fmt_int(n):
    return f"{abs(round(n)):,}"


def usd(n, signed=False):
    if n is None:
        return DASH
    return ("-$" if n < 0 else "+$" if signed and n > 0 else "$") + fmt_int(n)


def pct(n):
    return DASH if n is None else f"{round(n * 10) / 10:.1f}%"


def part_a():
    tdir = tempfile.mkdtemp()
    tmp, dtmp = os.path.join(tdir, "core.json"), os.path.join(tdir, "district.json")
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "core_build.py"), tmp, dtmp], capture_output=True, text=True, timeout=120)
    check("a. core_build runs", r.returncode == 0, r.stderr[-400:])
    dist, dpub = load(dtmp), load(os.path.join(NQ, "district.json"))
    check("a. district: the published district.json = a fresh build (only its made time differs)", {k: v for k, v in dist.items() if k != "made"} == {k: v for k, v in dpub.items() if k != "made"})
    ok, bad = True, []
    for t in dist["towers"]:
        h = load(os.path.join(NQ, "hubs", t["id"] + ".json"))
        sc = h.get("score") or {}
        rows = [r for r in h.get("today") or [] if r.get("k")]
        own = h.get("headline", "") + " ".join(str(r.get("v")) for r in rows)
        words = [x for x in re.split(r"\s+", t["stat"]["v"]) if x] if t.get("stat") else []
        good = (t["asof"] == h.get("asof") and t["headline"] == h.get("headline") and t["rows"] == [{"k": r.get("k"), "v": r.get("v"), "why": r.get("why")} for r in rows[:5]]
                and (t["score"] is None or (t["score"]["hits"] == sc.get("hits") and t["score"]["tries"] == sc.get("tries") and t["score"]["pct"] == round(100.0 * sc["hits"] / sc["tries"], 1)))
                and all(x in own for x in words))   # the short stat is made only of the hub's own words / numbers
        ok = ok and good
        if not good:
            bad.append(t["id"])
    check("a. district: every tower = its hub file (asof, headline, rows, hits / tries, stat words from the hub's own text)", ok and len(dist["towers"]) >= 5, bad)
    check("a. district: no BLITZ, no account ids", not re.search(r"blitz|zlarior|\d{6,}", json.dumps(dist), re.I))
    fresh, pub = load(tmp), load(os.path.join(NQ, "core.json"))
    check("a. the published core.json = a fresh build (only its made time differs)", {k: v for k, v in fresh.items() if k != "made"} == {k: v for k, v in pub.items() if k != "made"})
    core, pf, mc = load(os.path.join(NQ, "core.json")), load(os.path.join(NQ, "payfan.json")), load(os.path.join(ROOT, "research", "lab", "montecarlo.json"))
    txt = json.dumps(core)
    check("a. no BLITZ, no 'Zlarior', no broker ids", not re.search(r"blitz|zlarior|MFFU[A-Z]{2,}\d|\d{6,}", txt, re.I), re.findall(r"blitz|zlarior|\d{6,}", txt, re.I)[:5])
    check("a. a 'made' date", bool(re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC", core.get("made", ""))), core.get("made"))
    src = {("Builder 50K" if k == "Zlarior 50K" else "25K #2" if k == "Zlarior 25K #2" else k): v for k, v in pf["accounts"].items() if "blitz" not in k.lower()}
    acc = {a["name"]: a for a in core["accounts"]}
    check("a. accounts = payfan's (lane names)", sorted(acc) == sorted(src), (sorted(acc), sorted(src)))
    ok = True
    for name, a in acc.items():
        s = src[name]
        ev = s.get("stage") == "eval"
        same = (a["fan"] == {k: s["fan"][k] for k in ("p10", "p50", "p90")} and a["n"] == pf["n"] and a["ruin"] == s.get("blowup_pct")
                and a["pass_odds"] == (s.get("p_pass_by_end") if ev else None) and a["pass_median"] == (s.get("pass_median_session") if ev else None)
                and a["first_odds"] == s.get("p_first_by_end") and a["made"] == pf["built"][:10]
                and a["payout_p50"] == (s["fan"]["p50"][-1] if not ev else None))
        ok = ok and same
    check("a. every account number equals payfan.json (eval payout P50 = null, not made up)", ok)
    pp = load(os.path.join(NQ, "payfan_paths.json"))
    check("a. sample paths live in payfan_paths.json (same run), payfan.json stays small (< 12 KB, no paths)",
          os.path.getsize(os.path.join(NQ, "payfan.json")) < 12 * 1024 and not any("paths" in v for v in pf["accounts"].values())
          and pp["built"] == pf["built"] and all(len(pp["accounts"].get(a["paths_key"], [])) >= 48 for a in acc.values()), os.path.getsize(os.path.join(NQ, "payfan.json")))
    check("a. the fan starts from today's PC balances when payfan read them (asof = state)", core.get("state_source") is not None, core.get("state_source"))
    lit = next(s for s in core["studies"] if s["id"] == "lit")
    check("a. LIT study = montecarlo.json (n, pass 60, median days, fail 60, date)", (lit["n"], lit["pass_odds"], lit["median_days"], lit["ruin"], lit["made"]) ==
          (next(c for c in mc["cases"] if c["mode"] == "live")["n"], mc["prob"]["pass_60"], mc["prob"]["pass_days_median"], mc["prob"]["fail_60"], mc["built"][:10]), lit)
    check("a. LIT paths are the study's own sample (every 6th)", [p["y"] for p in lit["paths"]] == [[round(v - 50000) for v in q["days"]] for q in mc["paths"][::6]])
    fd = sorted(glob.glob(os.path.join(ROOT, "research", "fleetplan-*")))[-1]
    fk = load(os.path.join(fd, "results.json"))["main"]["K 2 Rapids now, re-buy every dead Rapid + re-buy Builders"]["H2"]
    fl = next(s for s in core["studies"] if s["id"] == "fleet")
    check("a. fleet K = results.json (d120 P10/P50/P90/mean, below $0)", (fl["points"][-1]["p10"], fl["points"][-1]["p50"], fl["points"][-1]["p90"], fl["points"][-1]["mean"], fl["below0"]) ==
          (fk["d120"]["p10"], fk["d120"]["p50"], fk["d120"]["p90"], fk["d120"]["net"], fk["p_net_below0"]), fl["points"][-1])
    check("a. total = sum of the runs", core["total"] == sum(a["n"] for a in core["accounts"]) + sum(s["n"] for s in core["studies"]), core["total"])
    return core


def part_b():
    js = open(os.path.join(NQ, "x-core.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "x-core.css"), encoding="utf-8").read()
    check("b. js <= 140 KB, css <= 20 KB", len(js.encode()) <= 140 * 1024 and len(css.encode()) <= 20 * 1024, (len(js), len(css)))
    check("b. no innerHTML / eval", "innerHTML" not in js and not re.search(r"\beval\(", js))
    check("b. no own WebGL context (only NQX.gl.view)", "getContext" not in js and "WebGLRenderer" not in js and "NQX.gl" in js and "G.view(" in js)
    check("b. GET only", not re.search(r"method\s*:\s*['\"](POST|PUT|DELETE)", js, re.I))
    check("b. BLITZ only as the filter / the rule note", "blitz" not in css.lower() and len(re.findall(r"blitz", js, re.I)) == js.count("/blitz/i") + js.count("BLITZ never appears"))
    check("b. palette: no brown / olive", not re.search(r"#(8b4513|a0522d|808000|6b8e23|556b2f)", css, re.I))
    check("b. reduced motion honoured", "prefers-reduced-motion" in css and "low()" in js)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def expected(core):
    """the headline + tile texts each tab must show (mirrors x-core.js's views() on core.json)."""
    out = {}
    pp = load(os.path.join(NQ, "payfan_paths.json"))
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    def day(s):
        return f"{mon[int(s[5:7]) - 1]} {int(s[8:10])}" if s else DASH
    for a in core["accounts"]:
        ev = a["stage"] == "eval"
        head = ([pct(a["pass_odds"]), DASH if a["pass_median"] is None else f"{round(a['pass_median'])} days", pct(a["ruin"])] if ev
                else [pct(a["first_odds"]), day(a["first_median_date"]), usd(a["payout_p50"])])
        stats = ([pct(a["first_odds"]), day(a["first_median_date"]), None, str(len(pp["accounts"][a["paths_key"]]))] if ev
                 else [pct(a["ruin"]), usd(a["start"], True), None, str(len(pp["accounts"][a["paths_key"]]))])
        out["a:" + a["name"]] = {"n": fmt_int(a["n"]) + " futures", "head": head, "stats": stats, "ev": ev}
    lit = next(s for s in core["studies"] if s["id"] == "lit")
    out["lit"] = {"n": fmt_int(lit["n"]) + " futures", "head": [pct(lit["pass_odds"]), f"{round(lit['median_days'])} days", pct(lit["ruin"])],
                  "stats": [pct(s["pass"]) for s in lit["steps"]] + [usd(lit["dd_p90"])]}
    fl = next(s for s in core["studies"] if s["id"] == "fleet")
    last = fl["points"][-1]
    out["fleet"] = {"n": fmt_int(fl["n"]) + " futures", "head": [usd(last["p50"], True), usd(last["mean"], True), pct(fl["below0"])],
                    "stats": [usd(p["p50"], True) for p in fl["points"]]}
    return out


BJS = r"""
const { chromium } = require('playwright');
(async () => {
  const [base, shots, keysJson] = process.argv.slice(1), keys = JSON.parse(keysJson), out = {};
  const lt = "(() => { window.__lt = 0; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.__lt = Math.max(window.__lt, e.duration); })).observe({ type: 'longtask', buffered: true }); } catch (e) {} })();";
  const read = () => ({ side: document.documentElement.scrollWidth - document.documentElement.clientWidth, text: document.body.innerText,
    total: (document.querySelector('.xcore-sims .xcore-num') || {}).textContent, n: (document.querySelector('.xcore-chip--n') || {}).textContent,
    head: [...document.querySelectorAll('.xcore-h__v')].map((e) => e.textContent), stats: [...document.querySelectorAll('.xcore-stat__v')].map((e) => e.textContent),
    tabs: [...document.querySelectorAll('.xcore-tab')].map((e) => e.getAttribute('data-k')),
    small: [...document.querySelectorAll('.xcore button')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).length,
    poster: document.querySelectorAll('.xcore-poster polyline').length, drawn: !!document.querySelector('.xcore-gl.nqgl-drawn'),
    gl: window.NQX.gl && NQX.gl.stats ? (({ quality, live, views }) => ({ quality, live, views }))(NQX.gl.stats()) : null, lt: window.__lt });
  const b = await chromium.launch();
  for (const [name, q] of [['3d', ''], ['poster', '?gl=off']]) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: shots ? 2 : 1 });
    await ctx.addInitScript(lt);
    const pg = await ctx.newPage(), errs = [], o = { tabs: {} };
    pg.on('pageerror', (e) => errs.push(String(e))); pg.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
    await pg.goto(base + q); await pg.waitForFunction(() => document.querySelectorAll('.xcore-stat__v').length > 0, null, { timeout: 20000 });
    await pg.waitForTimeout(600); o.first = await pg.evaluate(read);
    for (const k of keys) {
      await pg.click(`.xcore-tab[data-k="${k}"]`); await pg.waitForTimeout(450);
      await pg.waitForFunction(() => ![...document.querySelectorAll('.xcore-h__v,.xcore-stat__v,.xcore-chip--n')].some((e) => /[\u2580-\u259f]/.test(e.textContent)), null, { timeout: 8000 }).catch(() => {});   // numbers done decoding
      o.tabs[k] = await pg.evaluate(read); delete o.tabs[k].text;
      if (shots && name === '3d') { await pg.waitForTimeout(1500); await pg.screenshot({ path: `${shots}/core-390-${k.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}.png` }); }
    }
    await pg.click(`.xcore-tab[data-k="${keys[0]}"]`); await pg.waitForTimeout(name === '3d' ? 9000 : 600);
    o.last = await pg.evaluate(read);
    o.sum = await pg.evaluate(() => NQX.core.summary({ base: new URL('.', location.href).href }));
    await pg.evaluate(() => window.scrollTo(0, 0)); await pg.waitForTimeout(300);
    o.dist = await pg.evaluate(() => ({ items: [...document.querySelectorAll('.xcd-item__v')].map((e) => e.textContent), tags: [...document.querySelectorAll('.xcd-tag:not(.xcd-tag--core) .xcd-tag__v')].map((e) => e.textContent),
      core: (document.querySelector('.xcd-tag--core .xcd-tag__v') || {}).textContent, posterTowers: document.querySelectorAll('.xcd-poster rect').length, drawn: !!document.querySelector('.xcd-gl.nqgl-drawn') }));
    if (shots && name === '3d') await pg.screenshot({ path: `${shots}/district-390${name === '3d' ? '' : '-poster'}.png` });
    if (name === 'poster') { if (shots) await pg.screenshot({ path: `${shots}/district-390-poster.png` }); }
    await pg.click('.xcd-item >> nth=0'); await pg.waitForTimeout(1200);
    o.sheet = await pg.evaluate(() => { const s = document.querySelector('.xcd-sheet'); return { open: !s.hidden, text: s.innerText }; });
    if (shots && name === '3d') await pg.screenshot({ path: `${shots}/district-390-open.png` });
    await pg.click('.xcd-close'); await pg.waitForTimeout(300);
    o.closed = await pg.evaluate(() => document.querySelector('.xcd-sheet').hidden);
    if (shots) await pg.screenshot({ path: `${shots}/core-390${name === '3d' ? '' : '-poster'}.png` });
    o.errs = errs; out[name] = o; await ctx.close();
  }
  await b.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.log(JSON.stringify({ fatal: String(e) })); });
"""


def part_c(core, shots):
    exe = shutil.which("node")
    if not exe or subprocess.run([exe, "-e", "require('playwright')"], capture_output=True).returncode:
        print("SKIP c. browser part: no node playwright")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    exp = expected(core)
    if shots:
        os.makedirs(SHOTS, exist_ok=True)
    try:
        r = subprocess.run([exe, "-e", BJS, f"http://127.0.0.1:{srv.server_address[1]}/nq/lab-core.html", SHOTS if shots else "", json.dumps(list(exp))],
                           capture_output=True, text=True, timeout=240, cwd=ROOT)
    finally:
        srv.shutdown()
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        check("c. browser run", False, r.stderr[-600:])
        return
    if "fatal" in out:
        check("c. browser run", False, out["fatal"])
        return
    for name, o in out.items():
        f = o["first"]
        check(f"c. {name}: tabs = 3 accounts + 2 studies, no BLITZ", f["tabs"] == list(exp) and "blitz" not in f["text"].lower(), f["tabs"])
        check(f"c. {name}: total futures = core.json", f["total"] == fmt_int(core["total"]), f["total"])
        for k, e in exp.items():
            t = o["tabs"][k]
            st_ok = len(t["stats"]) == len(e["stats"]) and all(x is None or x == y for x, y in zip(e["stats"], t["stats"]))
            check(f"c. {name} {k}: headline + tiles = core.json", t["n"] == e["n"] and t["head"] == e["head"] and st_ok, (t["n"], t["head"], t["stats"], e))
        la = o["last"]
        check(f"c. {name}: no sideways scroll, taps >= 44 px", la["side"] <= 0 and la["small"] == 0, (la["side"], la["small"]))
        if name == "3d":
            check("c. 3d: the shared engine draws the core (2 views in ONE context: district + sims)", la["drawn"] and la["gl"] and la["gl"]["views"] == 2, la["gl"])
            print(f"INFO c. 3d: longest task {la['lt']:.0f} ms (software GL in this container; motion owns the device budget)")
        else:
            check("c. poster: 3D off, the SVG fan is drawn", not la["drawn"] and la["poster"] >= 3 and la["gl"]["quality"] == "off", (la["poster"], la["gl"]))
            check("c. poster: no long task > 120 ms from our JS", la["lt"] <= 120, la["lt"])
        dist = load(os.path.join(NQ, "district.json"))
        dd = o.get("dist") or {}
        check(f"c. {name}: district list = each tower's stat, tower tags = its hit rate, core = the odds", dd.get("items") == [t["stat"]["v"] for t in dist["towers"]]
              and dd.get("tags") == [(f"{round(t['score']['pct'] * 10) / 10:.1f}%").replace(".0%", "%") if t.get("score") else DASH for t in dist["towers"]]
              and dd.get("core") == dist["odds"]["stat"]["v"], dd)
        if name == "poster":
            check("c. poster: the district's SVG towers are drawn", dd.get("posterTowers") == len(dist["towers"]) and not dd.get("drawn"), dd)
        else:
            check("c. 3d: the district view draws in the shared engine", dd.get("drawn"), dd)
        t0 = dist["towers"][0]
        check(f"c. {name}: tap a hub -> its sheet (headline, track record, source, age), back closes it", o["sheet"]["open"] and t0["headline"] in o["sheet"]["text"]
              and "nq/hubs/" + t0["id"] + ".json" in o["sheet"]["text"] and o["closed"], o["sheet"]["text"][:200])
        b50 = next(a for a in core["accounts"] if a["name"] == "Builder 50K")
        check(f"c. {name}: NQX.core.summary = core.json (Builder 50K run)", {k: v for k, v in o["sum"].items() if k != "accounts"} == {"sims": core["total"], "passOdds": b50["pass_odds"] / 100, "medianDays": b50["pass_median"],
              "asOf": b50["made"], "label": "Builder 50K"} and len(o["sum"]["accounts"]) == 3, o["sum"])
        check(f"c. {name}: 0 console errors", not o["errs"], o["errs"][:3])


def main():
    shots = "--shots" in sys.argv
    core = part_a()
    part_b()
    part_c(core, shots)
    print(f"\n{len(FAILS)} failed" if FAILS else "\nALL PASS")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
