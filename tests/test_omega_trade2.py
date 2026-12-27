"""OMEGA trade round 2 (night-omega-trade2 2026-12-08): HADES, the stress lab (tools/web_public/omega/hades.* + hadesdata.js, data
omega/data/nemesis.json), the Titan link to it, and Titan's optional 3D ribbon (omega/ribbon3d.js).

  a. static   hades.html: data-ag-nonav, kit.css + kit.js, theme-color, robots noindex, perf.js first; no hidden bot's name, no 6+ digit
              number, no absolute URL, nothing that posts; Titan links to hades.html; the 3D module is loaded only on demand (import()).
  b. model    (in the browser, the committed nemesis.json) the lead line per bot comes from the file's numbers (LIT: 2 bars late cuts
              Jul-Dec base -> delay2, the neighbours' median about half of live; ATLAS: every random exit tweak made money in both 2026
              halves); a SAMPLE file where +2 ticks loses money says so; no oracle "forecast" unless it beat the base rate on the check half.
  c. pages    Hades at 393 and 375, both modes: 0 page errors, no sideways scroll, "Backtest research, not money", every whole-dollar
              amount on the page is a number from the file; with the file missing: "waiting for data" and no $ amount at all.
              Titan: the 3D button only on tier 'full' in Immersive, off by default; turning it on draws the ribbon (or, without WebGL,
              falls back to the flat chart with a note) and turning it off brings the flat chart back; 0 page errors.

    python -X utf8 -m tests.test_omega_trade2            (--static: only a.)
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
OM = os.path.join(WEB, "omega")
MINE = ["hades.html", "hades.css", "hades.js", "hadesdata.js", "ribbon3d.js"]
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(name):
    with open(os.path.join(OM, name), encoding="utf-8") as fh:
        return fh.read()


def nemesis():
    with open(os.path.join(OM, "data", "nemesis.json"), encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------------------------------------ a. static
def test_static():
    h = read("hades.html")
    check("a. hades.html: data-ag-nonav, kit.css + module hades.js, theme-color #04070a (the near-black of 12-26), robots noindex, perf.js before the kit",
          "data-ag-nonav" in h and 'href="kit.css' in h and re.search(r'<script type="module" src="hades\.js', h)
          and re.search(r'name="theme-color" content="#04070a"', h, re.I) and 'name="robots" content="noindex"' in h and h.find("perf.js") < h.find("kit.css"))
    js = read("hades.js")
    check("a. hades.js imports ./kit.js + ./hadesdata.js and reads only omega/data/nemesis.json",
          "from './kit.js'" in js and "from './hadesdata.js'" in js and re.findall(r"getJSON\('([^']+)'", js) == ["omega/data/nemesis.json"], re.findall(r"getJSON\('([^']+)'", js))
    bad = {}
    for f in MINE:
        s = read(f)
        hits = [w for w, rx in (("hidden bot", r"blitz"), ("6+ digit number", r"\d{6,}"), ("rapid #3", r"rapid ?eod ?50k ?#?3|rapid3"), ("absolute URL", r"https?://"),
                                ("a POST / order", r"\b(?:place_?order|submitOrder|method:\s*'(?:POST|PUT|DELETE)')")) if re.search(rx, s, re.I)]
        if hits:
            bad[f] = hits
    check(f"a. {len(MINE)} files: no hidden bot's name, no 6+ digit id, no rapid #3, no absolute URL, nothing that posts", not bad, bad)
    t, tj = read("titan.html"), read("titan.js")
    check("a. Titan links to hades.html ('How tough are the bots?') and loads the 3D module only on demand",
          'href="hades.html"' in t and "How tough are the bots?" in t and "import('./ribbon3d.js')" in tj and not re.search(r"^import .*ribbon3d", tj, re.M))


# ------------------------------------------------------------------------------------------------ the browser part
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


SAMPLE = {"v": 1, "built": "2026-12-08T00:00:00Z", "rule": "SAMPLE for the test. missed fills = 50 seeded random drops.",
          "bots": [{"bot": "LIT", "plateau": "SAMPLE: 50 random joint changes.", "verdict": "SAMPLE: fragile to costs. More words.",
                    "scenarios": [{"name": n, "period": p, "net_usd": v, "pf": 1.1} for n, vals in (("base", (1000, 800, -50)), ("slip+2", (300, -120, -900)))
                                  for p, v in zip(("2026H1", "2026H2", "2021-25"), vals)],
                    "neighbourhood": [], "overfit": {}}],
          "regimes": [], "oracle": {"verdict": "INCONCLUSIVE", "base_rate": 0.2, "features": ["pre0930"],
                                    "2026H2": {"n": 10, "brier_model": 0.15, "brier_base": 0.16, "logloss_model": 0.40, "logloss_base": 0.45}}}

MODEL = r"""async (sample) => {
  const H = await import('./hadesdata.js');
  const r = await fetch('./data/nemesis.json'); const d = await r.json();
  const out = { heads: d.bots.map((b) => H.facts(b).head), rows: d.bots.map((b) => H.rows(b).map((x) => x.key)) };
  out.sample = H.facts(sample.bots[0]);
  out.sampleOracle = H.oracle(sample);
  out.oracle = H.oracle(d);
  out.reg = H.regimes(d).head;
  out.of = d.bots.map((b) => H.overfit(b).pbo.map((x) => x.v));
  return out;
}"""


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    d = nemesis()
    jsr = lambda v: int(math.floor(abs(v) + 0.5))   # JS Math.round on |v| (Python's round() is banker's rounding)  # noqa: E731
    usd = lambda v: ("−" if v < 0 else "") + "$" + f"{jsr(v):,}"  # noqa: E731
    allowed = set()

    def walk(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            allowed.add(f"{jsr(x):,}")
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(d)
    allowed |= {"1,000"}   # the deflated-Sharpe line "if ~1,000 were ever tried" (the file's dsr_2026_n1000)
    allowed |= {"800", "250"}   # the backtest sizes (LIT $800 risk a trade, ATLAS $250 a trade): research/atomic/ROUND2.md, named on the page
    with sync_playwright() as pw:
        br = BK.launch(pw) if BK else pw.chromium.launch()

        def page(path, w=393, h=852, mode="immersive", missing=False):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE, service_workers="block")
            ctx.add_init_script(f"try {{ localStorage.setItem('omega.mode', '{mode}'); localStorage.setItem('olympus.installhint.v1', '1'); }} catch (e) {{}}")
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
            ctx.route(re.compile(r"^http://127\.0\.0\.1:\d+/(home|money/truth|nq/brief)\.json"), lambda r: r.fulfill(status=404, body="not here"))
            if missing:
                ctx.route("**/omega/data/nemesis.json*", lambda r: r.fulfill(status=404, body="not here"))
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/omega/{path}", wait_until="networkidle", timeout=45000)
            pg.wait_for_timeout(600)
            return ctx, pg, errs

        # b. the model
        ctx, pg, errs = page("hades.html")
        m = pg.evaluate(MODEL, SAMPLE)
        ctx.close()
        lit = next(b for b in d["bots"] if b["bot"] == "LIT")
        sc = {(s["name"], s["period"]): s["net_usd"] for s in lit["scenarios"]}
        want_lit = f"entering 2 bars late cuts Jul-Dec from {usd(sc[('base', '2026H2')])} to {usd(sc[('delay2', '2026H2')])}"
        check("b. LIT's line: fine with worse fills; 2 bars late cuts Jul-Dec base -> delay2 (the file's $); expect about half (neighbours' median / live)",
              m["heads"][0].startswith("LIT: fine with worse fills and missed trades") and want_lit in m["heads"][0] and "expect about half the backtest live" in m["heads"][0], m["heads"][0])
        at = next(b for b in d["bots"] if b["bot"] == "ATLAS")
        n_at = re.search(r"(\d+) random joint changes", at["plateau"]).group(1)
        check(f"b. ATLAS's line: every one of {n_at} random exit tweaks made money in both 2026 halves (cloud share = 1 in both)",
              f"every one of {n_at} random exit tweaks made money in both 2026 halves" in m["heads"][1]
              and at["cloud"]["2026H1"]["share_profitable"] == 1 and at["cloud"]["2026H2"]["share_profitable"] == 1, m["heads"][1])
        check("b. scenario rows: base, ticks, late, commission, missed-fill bands and the neighbourhood band for each bot",
              all({"base", "slip+1", "slip+2", "comm x1.5", "miss10", "miss20", "cloud"} <= set(r) for r in m["rows"]), m["rows"])
        check("b. SAMPLE where +2 ticks loses money in Jul-Dec: the line says a 2026 half turns negative (never 'fine')",
              "turn a 2026 half negative" in m["sample"]["head"] and "fine with" not in m["sample"]["head"], m["sample"])
        check("b. oracle: INCONCLUSIVE -> no usable forecast, even when the check half looks better (the verdict decides)",
              m["oracle"]["usable"] is False and m["sampleOracle"]["usable"] is False and m["oracle"]["head"].startswith("No usable forecast"), (m["oracle"]["head"], m["sampleOracle"]))
        check("b. regimes: 0 of 6 validated -> don't gate either bot; PBO read from the file", m["reg"].startswith("0 of 6 regime rules validated") and m["of"][0] == [lit["overfit"]["pbo_2026"], lit["overfit"]["pbo_all"]], (m["reg"], m["of"]))

        # c. Hades pages
        for w, h in ((393, 852), (375, 667)):
            for mode in ("immersive", "terminal"):
                ctx, pg, errs = page("hades.html", w, h, mode)
                if mode == "immersive":
                    pg.click("#per button[data-p='2021-25']")
                    pg.wait_for_timeout(200)
                r = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, t: document.body.innerText })")
                amounts = set(re.findall(r"\$(\d{1,3}(?:,\d{3})+|\d{2,3})(?![\d.k])", r["t"]))
                stray = sorted(a for a in amounts if a not in allowed)
                check(f"c. hades {w}x{h} {mode}: 0 page errors, no sideways scroll, 'Backtest research, not money', every $ amount is in the file",
                      not errs and r["sw"] <= r["iw"] and "Backtest research, not money" in r["t"] and len(amounts) > 20 and not stray,
                      (errs[:2], r["sw"], r["iw"], len(amounts), stray[:8]))
                ctx.close()
        ctx, pg, errs = page("hades.html", missing=True)
        t = pg.evaluate("() => document.body.innerText")
        check("c. hades with nemesis.json missing: 'waiting for data', no $ amount, 0 page errors",
              "waiting for data" in t and not re.search(r"\$\d", t) and not errs, (errs[:2], re.findall(r"\$\d[\d,]*", t)[:5]))
        ctx.close()
        ctx, pg, errs = page("hades.html")
        pg.click(".h-more")
        pg.wait_for_timeout(500)
        sh = pg.evaluate("() => { const s = document.querySelector('.o-sheet'); return s ? s.innerText : ''; }")
        check("c. hades: the full-picture sheet shows the verdict, the plateau text and every setting tried",
              "verdict" in sh.lower() and lit["plateau"][:40] in sh and len(re.findall(r"\(-20%\)|\(\+20%\)", sh)) >= 4 and not errs, (sh[:200], errs[:2]))
        ctx.close()

        # c. Titan: the link + the optional 3D ribbon
        ctx, pg, errs = page("titan.html?oly-tier=lite")
        r = pg.evaluate("() => ({ b: document.getElementById('b3d').hidden, link: !!document.querySelector('a.t-tough[href=\"hades.html\"]') })")
        check("c. titan (tier lite): no 3D button; the 'How tough are the bots?' link is there", r["b"] is True and r["link"] and not errs, (r, errs[:2]))
        ctx.close()
        ctx, pg, errs = page("titan.html?oly-tier=full", mode="terminal")
        r = pg.evaluate("() => getComputedStyle(document.getElementById('b3d')).display")
        check("c. titan Terminal: the 3D button is not offered", r == "none", r)
        ctx.close()
        ctx, pg, errs = page("titan.html?oly-tier=full")
        before = pg.evaluate("() => ({ hidden: document.getElementById('b3d').hidden, pressed: document.getElementById('b3d').getAttribute('aria-pressed'), w3d: document.getElementById('w3d').hidden })")
        pg.click("#b3d")
        pg.wait_for_timeout(1200)
        on = pg.evaluate("""() => ({ pressed: document.getElementById('b3d').getAttribute('aria-pressed'), w3d: document.getElementById('w3d').hidden,
            cv: getComputedStyle(document.getElementById('cv')).display, cap: document.getElementById('cap3d').innerText, note: document.getElementById('chartNote').innerText,
            sw: document.documentElement.scrollWidth, iw: innerWidth })""")
        drew = on["pressed"] == "true" and on["w3d"] is False and on["cv"] == "none" and "3D" in on["cap"] and "bars" in on["cap"]
        fell = on["pressed"] == "false" and on["cv"] != "none" and "3D is off" in on["note"]
        check("c. titan (tier full): 3D off by default; on -> the ribbon of the same bars with its caption (or, no WebGL, the flat chart + a note)",
              before == {"hidden": False, "pressed": "false", "w3d": True} and (drew or fell) and on["sw"] <= on["iw"] and not errs, (before, on, errs[:2]))
        if drew:
            pg.click("#b3d")
            pg.wait_for_timeout(300)
            off = pg.evaluate("() => ({ pressed: document.getElementById('b3d').getAttribute('aria-pressed'), w3d: document.getElementById('w3d').hidden, cv: getComputedStyle(document.getElementById('cv')).display })")
            check("c. titan: 3D off again -> the flat chart is back", off == {"pressed": "false", "w3d": True, "cv": "block"} and not errs, (off, errs[:2]))
        ctx.close()
        br.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        try:
            from tests import pw_skip
        except Exception:  # noqa: BLE001
            pw_skip = None
        if not (pw_skip and pw_skip.missing("the browser part (b. model, c. pages)")):
            test_browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
