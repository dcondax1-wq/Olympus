"""DASH v8 lane "worlds": NQ CITY (nq/x-city.js loader -> x-city-m.js, x-city.css, lab nq/lab-city.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_city [--static]

  a. static: lane js (city + worlds + landscape) <= 140 KB, no WebGL context of its own, textContent only, HIDE on the trades, NQX.city.mount
  b. 390x844 @2x, ?demo=1: towers = the demo bars, lakes with full/taken, ships = the demo trades, 4 districts by lane name with $ + age chip,
     DEMO said, a district opens its sheet, taps >= 44 px, no console error, no BLITZ / id digits, no sideways scroll, the 3D drew,
     the city's own frame work < 8 ms
  c. ?gl=off: the 2D poster (never blank)
  e. type=module loader, no live bars: the city from the dated futures file (PD high / low lakes, no ships)
Screenshots (390, deviceScaleFactor 2) -> research/handoff/2026-12-03/dash8/worlds/.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests.test_dash_worlds import ARGS, FAILS, NQ, check, read, serve  # noqa: E402

SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash8", "worlds")
TAPS = """() => [...document.querySelectorAll('.xc button, .x-sheet:not([hidden]) .x-sheet__close')].filter((e) => e.offsetParent)
  .map((e) => e.getBoundingClientRect()).filter((r) => r.width < 43.5 || r.height < 43.5).length"""


def static() -> None:
    files = ("x-city.js", "x-city-m.js", "x-worlds-m.js", "x-worlds-landm.js", "x-worlds.js", "x-worlds-land.js")
    size = sum(os.path.getsize(os.path.join(NQ, f)) for f in files)
    check(f"a. lane js {size // 1024} KB <= 140 KB", size <= 140 * 1024)
    code = read(os.path.join(NQ, "x-city-m.js")) + read(os.path.join(NQ, "x-city.js"))
    check("a. no WebGL context of its own (NQX.gl.view)", "getContext('webgl" not in code and "WebGLRenderer" not in code and "G.view(" in code)
    check("a. text via textContent only", "innerHTML" not in code)
    check("a. BLITZ / acctc / acctrb dropped from the trades", "blitz|acctc|acctrb" in read(os.path.join(NQ, "x-worlds-landm.js")))
    check("a. NQX.city.mount", "NS.city" in code and "export function mount" in code)


def browser() -> None:
    from playwright.sync_api import sync_playwright
    os.makedirs(SHOTS, exist_ok=True)
    s = serve()
    base = f"http://127.0.0.1:{s.server_address[1]}/nq/lab-city.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        try:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            p = ctx.new_page()
            errs: list[str] = []
            p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(base + "?demo=1")
            p.wait_for_function("() => document.querySelectorAll('.xc-dist').length >= 4 && __city.model() && __city.model().city", timeout=25000)
            try:
                p.wait_for_selector(".xc-view.nqgl-drawn", state="attached", timeout=20000)
            except Exception:
                pass
            p.wait_for_timeout(3000)
            m = p.evaluate("""() => { const M = __city.model(); return { bars: M.city.bars.length, towers: M.layout.towers.length, lakes: M.layout.lakes.map(l => [l.label, l.taken]),
              ships: M.layout.ships.length, d: M.districts.map(x => x.name), demo: M.demo, chip: document.querySelector('.xc-chip').textContent,
              ages: document.querySelectorAll('.xc-dist .x-age').length, drawn: !!document.querySelector('.xc-view.nqgl-drawn'), sx: document.documentElement.scrollWidth,
              cost: NQX.city.cost ? NQX.city.cost() : null } }""")
            check("b. towers = the session's bars", m["bars"] > 10 and m["towers"] == m["bars"], m["bars"])
            check("b. lakes at the levels, each full or taken (which ones depends on the demo clock)", len(m["lakes"]) >= 2 and all(isinstance(t, bool) for _, t in m["lakes"]), m["lakes"])
            check("b. ships = the demo trades", m["ships"] >= 1, m["ships"])
            check("b. 4 districts by lane name", set(m["d"]) == {"Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"}, m["d"])
            check("b. DEMO said + age chips on the districts", m["demo"] and m["chip"] == "DEMO" and m["ages"] == 4, m)
            check("b. the 3D drew (shared engine)", m["drawn"])
            full = len([1 for _, t in m["lakes"] if not t])
            check("b. every 3D label plate inside the card (12 px both sides)", m["cost"] and m["cost"].get("platesOut") == 0, m["cost"])
            check("b. a label plate per district + per full pool in the 3D", m["cost"] and m["cost"]["plates"] == 4 + full, (m["cost"], full))
            check("b. the city's own frame work < 8 ms", m["cost"] and m["cost"]["frames"] > 20 and m["cost"]["max"] < 8, m["cost"])
            check("b. no sideways scroll", m["sx"] <= 390, m["sx"])
            p.screenshot(path=os.path.join(SHOTS, "city-390.png"))
            p.click(".xc-dist[data-key='atlas']")
            p.wait_for_timeout(700)
            sh = p.evaluate("() => { const s = document.querySelector('.xw-sheet:not([hidden])'); return s ? s.innerText : '' }")
            check("b. a district opens its numbers (ATLAS $890, DEMO)", "$890" in sh and "demo" in sh.lower(), sh[:200])
            check("b. taps >= 44 px", p.evaluate(TAPS) == 0)
            p.keyboard.press("Escape")
            txt = p.evaluate("() => document.body.innerText")
            check("b. no BLITZ / acctc / acctrb", not re.search(r"blitz|acctc|acctrb", txt, re.I))
            check("b. no account-id digits", not re.search(r"(?<![\d$,.])\d{6,}(?![\d,])", txt), re.findall(r"\d{6,}", txt)[:3])
            six = p.evaluate("""async () => { await NQX.worlds.ready; const acc = (key, name, plan, bal) => ({ key, name, plan, start: 25000, stage: 'eval', funded: false, has: true, balance: bal,
                room: { usd: 900, pct: 90, of: 1000, lvl: 'ok' }, payouts: { n: 0 }, armed: 'on', source: 'pc', ageS: 60, progress: null, today: 0 });
              const S = { accounts: [acc('zlarior', 'Builder 50K', 'Builder 50K', 51240), acc('atlas', 'ATLAS 25K', 'Builder 25K', 890), acc('fresh25', '25K #2', 'Builder 25K', 25240),
                acc('rapid1', 'Rapid #1', 'Rapid EOD 25K', 25560), acc('rapid2', 'Rapid #2', 'Rapid EOD 25K', 25000), acc('rapid3', 'Rapid #3', 'Rapid EOD 25K', 25000), acc('acctc', 'BLITZ', 'x', 1)] };
              return NQX.worlds.planetsFromSnap(S).map(x => x.name) }""")
            check("b. the 2 new Rapid EOD 25K become districts with no code change (BLITZ never)", len(six) == 6 and "Rapid #3" in six and "BLITZ" not in six, six)
            sp = p.evaluate("""() => { const B = []; for (let i = 0; i < 200; i++) { const c = 27000 + Math.sin(i / 9) * 60 + i * 0.4; B.push([1796000000 + i * 300, c, c + 4, c - 4, c + 1]); }
              B[120] = [B[120][0], 25000, 25010, 24990, 25000];   // one stray print
              const L = NQX.city.layout({ bars: B, levels: [], trades: [] }), xs = L.towers.map(t => t.x).sort((a, b) => a - b);
              return { spread: xs[Math.round(xs.length * 0.95)] - xs[Math.round(xs.length * 0.05)], cx: L.cx } }""")
            check("b. a stray print does not squeeze the city into a corner (live r3)", sp["spread"] > 4 and abs(sp["cx"]) < 2.5, sp)
            check("b. no console error", not errs, errs[:3])
            ctx.close()

            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            p = ctx.new_page()
            p.goto(base + "?demo=1&gl=off")
            p.wait_for_function("() => __city.model() && __city.model().city", timeout=25000)
            p.wait_for_timeout(2000)
            po = p.evaluate("() => { const c = document.querySelector('.xc-poster canvas'); return { cv: !!c, h: c ? c.getBoundingClientRect().height : 0 } }")
            check("c. 3D off: the 2D city poster (never blank)", po["cv"] and po["h"] > 200, po)
            p.screenshot(path=os.path.join(SHOTS, "city-poster-390.png"))
            ctx.close()

            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            page = ('<!doctype html><html data-nqgl-ambient="1"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                    '<link rel="stylesheet" href="x-gl.css?v=4"><link rel="stylesheet" href="x-city.css?v=4"></head><body><section id="c"></section>'
                    '<script src="x-gl.js?v=2"></script><script type="module" src="x-city.js?v=10"></script>'
                    '<script type="module">window.__c = NQX.city.mount(document.getElementById("c"), {});</script></body></html>')
            ctx.route(re.compile(r".*/nq/__city\.html$"), lambda r: r.fulfill(status=200, content_type="text/html", body=page))
            p = ctx.new_page()
            e3: list[str] = []
            p.on("pageerror", lambda e: e3.append(str(e)))
            p.goto(base.replace("lab-city.html", "__city.html"))
            try:
                p.wait_for_function("() => window.__c && __c.model() && __c.model().city", timeout=25000)
            except Exception:
                pass
            e = p.evaluate("() => { const M = window.__c && __c.model(); return M && M.city ? { src: M.city.src, n: M.city.bars.length, lakes: M.city.levels.map(l => l.k), ships: M.city.trades.length } : null }")
            check("e. no live bars: the city from the futures file (PD high / low lakes, no ships)", e and e["src"] == "file" and e["n"] > 100 and {"pdh", "pdl"} <= set(e["lakes"]) and e["ships"] == 0, e)
            check("e. no page error (type=module loader)", not e3, e3[:3])
            ctx.close()
        finally:
            b.close()
            s.shutdown()


def main() -> int:
    static()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
