"""DASH v5 lane "accounts": THE ACCOUNTS WALL (nq/x-accounts.js / .css, lab nq/lab-accounts.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_accounts [--static]

The lab loads the v5 design kit (nq/x-design.css / .js, lane "design"). Until the lead lands it on pc, this test serves the kit from the
local files when present, else from git (origin/dash-design); without either, the module's own plain stand-ins draw the wall.
  a. static: the V5 budget (x-accounts.js <= 60 KB, .css <= 20 KB), no 3D (no WebGL / perspective / rotateX / preserve-3d), OLYMPUS NIGHT
     fallbacks only (no cyan / brown / olive), reduced motion off, text only through textContent, the maths imported (acctcore / nqdesk /
     payready / goals_model / roicore), window.NQX.accounts.mount, the HIDE rule on the inputs (business/accounts.json too)
  b. browser 390 x 844, ?demo=1: 4 tiles named by lane only; balance, today's $, room $ + floor gauge, the ring to pass / payout, consistency,
     traded days, the armed pill, source + age; ONE account count for the page ("4 accounts · 3 armed · 1 on"); the fleet (room $900,
     evals +$2,040 = 34% of $6K, banked $0, net from the ledger); ATLAS's 50% rule breached (58%), the Rapid's 30% rule and 3/4 days;
     compact: the 4th tile ends inside ~1 phone screen; a tap opens the kit's bottom sheet (rules + payout date math), Escape closes it;
     no sideways scroll, none of the wall's own text under 12 px, taps >= 44 px, nothing off the site, no console error, CLS < 0.05
  c. the REAL PC post of 2026-11-27 + a BLITZ row added to business/accounts.json: no last-4, no BLITZ / acctc, no PC account names
     (the 7-day banner too); ATLAS the MFFU way (+$401 from $0), its consistency from the payout tracker
  d. 1440 x 900: at least 2 tile columns, no sideways scroll
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
JS, CSS, LAB = (os.path.join(NQ, f) for f in ("x-accounts.js", "x-accounts.css", "lab-accounts.html"))
POST = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")
BIZ = os.path.join(ROOT, "tools", "web_public", "business", "accounts.json")
SMALL = """() => { const out = []; const w = document.createTreeWalker(document.getElementById('wall'), NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.textContent.trim(); if (!t) continue; const e = n.parentElement;
    if (!e || !e.offsetParent || !/(^|\\s)xa-/.test(e.className)) continue; const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < 12) out.push(t.slice(0, 30) + ' ' + fs); } return out; }"""
TAPS = """() => [...document.querySelectorAll('#wall [role=button], #wall button, .x-sheet:not([hidden]) .x-sheet__close')].filter((e) => e.offsetParent)
  .map((e) => e.getBoundingClientRect()).filter((r) => r.width < 43.5 || r.height < 43.5).length"""
TILES = """() => { const q = (s, r) => (r || document).querySelector(s), t = (s, r) => (q(s, r) || {}).textContent || '';
  return [...document.querySelectorAll('.xa-tile')].map((x) => ({ key: x.dataset.key, stage: x.dataset.stage, name: t('.xa-nml b', x), bal: t('.xa-bal', x),
    today: t('.xa-tod', x), room: t('.xa-huge', x), gauge: !!q('.x-bar', x), ring: t('.x-ring__val', x), cons: t('.xa-cons', x),
    consFull: (q('.xa-cbar', x) || { getAttribute: () => '' }).getAttribute('aria-label') || '', consBad: !!q('.xa-cbad', x),
    days: t('.xa-days', x), daysFull: (q('.xa-days', x) || {}).title || '', pill: t('.x-pill', x), src: t('.xa-src', x), age: !!q('.xa-src .x-age', x) })); }"""


def kit_overrides():
    """the design kit (lane design) for the lab: the local files, else origin/dash-design, else nothing (the module's stand-ins)"""
    ov = {}
    for f in ("x-design.css", "x-design.js"):
        if os.path.exists(os.path.join(NQ, f)):
            continue
        r = subprocess.run(["git", "show", f"origin/dash-design:tools/web_public/nq/{f}"], capture_output=True, cwd=ROOT)
        if r.returncode == 0:
            ov[f"/nq/{f}"] = r.stdout
    return ov


def part_a():
    js, css, lab = AK.read(JS), AK.read(CSS), AK.read(LAB)
    check("a. V5 budget: x-accounts.js <= 60 KB, x-accounts.css <= 20 KB", len(js.encode()) <= 60_000 and len(css.encode()) <= 20_000, (len(js.encode()), len(css.encode())))
    check("a. no 3D in this lane: no WebGL, three.js, perspective, rotateX / rotateY, preserve-3d",
          not re.search(r"webgl|three\.module|getContext\(|perspective|rotate[XY]|preserve-3d", js + css, re.I))
    hexes = set(h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", css))
    bad = [h for h in hexes if h in {"#00ffff", "#22d3ee", "#06b6d4", "#0891b2", "#67e8f9", "#8b4513", "#a0522d", "#808000", "#6b8e23", "#556b2f"}]
    check("a. OLYMPUS NIGHT: colours from the kit's --x-* tokens, fallbacks = the owner's (#f1c14b gold, #77db89 mint, #4d2e76 violet), no cyan / brown / olive",
          not bad and "var(--x-" in css and all(c in hexes for c in ("#f1c14b", "#77db89", "#4d2e76")), (bad, sorted(hexes)))
    check("a. reduced motion: every animation and transition off", "@media (prefers-reduced-motion: reduce)" in css and "animation: none !important" in css)
    check("a. text only through textContent (no innerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + lab))
    imps = re.findall(r"from '\./([a-z_0-9]+)\.js", js)
    check("a. the maths is reused, not forked: nqdesk, clock7, acctcore, goals_model, roicore, payready imported",
          {"nqdesk", "clock7", "acctcore", "goals_model", "roicore", "payready"} <= set(imps), imps)
    check("a. window.NQX.accounts.mount + the lab mounts it alone inside an x-root with the kit loaded",
          "window.NQX.accounts = { mount" in js and "NQX.accounts.mount(" in lab and "x-design.css" in lab and "x-design.js" in lab and 'class="x-root"' in lab)
    check("a. defence in depth: BLITZ / acctc / acctrb filtered from business/accounts.json before the model, never a last-4 drawn",
          "blitz|acctc|acctrb" in js and "S.biz.accounts).filter" in js and ".l4" not in js.split("// ---------------------------------------------------------------------------------------------- drawing")[-1])


def part_b(br, origin):
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.add_init_script("""window.__cls = 0; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
      .observe({ type: 'layout-shift', buffered: true }); } catch (e) {}""")
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    p.wait_for_timeout(700)
    p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
    tiles = p.evaluate(TILES)
    T = {x["key"]: x for x in tiles}
    kit = p.evaluate("!!(window.NQX && window.NQX.design && window.NQX.design.bar)")
    check("b. 4 tiles named by lane only: Builder 50K, ATLAS 25K, 25K #2, Rapid #1 (demo, labelled), drawn with the v5 kit",
          [x["name"] for x in tiles] == ["Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"] and p.evaluate("document.getElementById('wall').dataset.state") == "demo" and kit, (tiles, kit))
    check("b. every tile: balance + today's $, room $ + floor gauge, the ring, consistency, days, the armed pill, NinjaTrader + an age chip",
          all(x["bal"] and "today" in x["today"] and x["room"].startswith("$") and x["gauge"] and x["ring"] and x["cons"] and x["days"] and x["pill"] and "NinjaTrader" in x["src"] and x["age"]
              for x in tiles), tiles)
    cnt = p.evaluate("(document.querySelector('.xa-count') || {}).textContent")
    check("b. ONE account count for the page: 4 accounts · 3 armed · 1 on (real accounts, not lanes or bots)", cnt == "4 accounts · 3 armed · 1 on", cnt)
    a = T.get("atlas", {})
    check("b. ATLAS funded the MFFU way (+$890 from $0, +$164 today), $460 to MFFU's first ask; the 50% rule breached (58%, $138 more in the full line)",
          a.get("bal", "").startswith("+$890") and "+$164" in a.get("today", "") and a.get("stage") == "funded" and a.get("ring") == "$460" and a.get("consBad")
          and "58%/50%" in a.get("cons", "") and "$138 more" in a.get("consFull", ""), a)
    r = T.get("rapid1", {})
    check("b. the Rapid: 30% rule (43%/30%), 3/4 traded days, armed pill ON (not armed)",
          "43%/30%" in r.get("cons", "") and r.get("days") == "3/4 days" and "4 needed" in r.get("daysFull", "") and r.get("pill") == "ON", r)
    z = T.get("zlarior", {})
    check("b. Builder 50K eval: $51,240, room $1,860, $1,760 to pass, no consistency rule in the eval, ARMED",
          z.get("bal", "").startswith("$51,240") and z.get("room") == "$1,860" and z.get("ring") == "$1,760" and "No consistency rule" in z.get("cons", "") and z.get("pill") == "ARMED", z)
    f = p.evaluate("() => [...document.querySelectorAll('.xa-fleet .x-metric')].map((m) => [...m.children].map((c) => c.textContent))")
    F = {x[0]: x[1:] for x in f}
    line = p.evaluate("document.querySelector('.xa-today').textContent")
    check("b. fleet: room $900, evals +$2,040 (34% of $6K), banked $0, net -$315 and the ledger's spend $295-$315, today +$390",
          F.get("Room", [""])[0] == "$900" and F.get("Evals", [""])[0] == "+$2,040" and "34% of $6K" in F.get("Evals", ["", ""])[1]
          and F.get("Banked", [""])[0] == "$0" and F.get("Net", [""])[0] == "-$315" and "$295-$315" in line and "+$390" in line, (f, line))
    h = p.evaluate("() => { const t = [...document.querySelectorAll('.xa-tile')]; return Math.round(t[t.length - 1].getBoundingClientRect().bottom - document.getElementById('wall').getBoundingClientRect().top); }")
    check("b. compact (lead: one screen for 4-6 tiles): the fleet + all 4 tiles end within 940 px of the wall's top", h <= 940, h)
    ring = p.evaluate("""() => [...document.querySelectorAll('.xa-tile .x-ring')].map((w) => { const R = w.getBoundingClientRect(), cx = R.left + R.width / 2, cy = R.top + R.height / 2;
      const c = w.querySelector('circle'), vb = R.width / 100, inner = (+c.getAttribute('r') - +c.getAttribute('stroke-width') / 2) * vb;
      let worst = 0; for (const e of w.querySelectorAll('.x-ring__val, .x-ring__lbl')) { const rg = document.createRange(); rg.selectNodeContents(e); const r = rg.getBoundingClientRect();
        for (const [x, y] of [[r.left, r.top], [r.right, r.top], [r.left, r.bottom], [r.right, r.bottom]]) worst = Math.max(worst, Math.hypot(x - cx, y - cy) - inner); }
      return Math.round(worst * 10) / 10; })""")
    check("b. lead polish 1: the ring's $ and its label sit inside the ring's inner circle (no text on the arc)", ring and max(ring) <= 0, ring)
    src = p.evaluate("""() => [...document.querySelectorAll('.xa-tile')].map((x) => { const n = x.querySelector('.xa-nml').getBoundingClientRect(), s = x.querySelector('.xa-src').getBoundingClientRect(),
      b = x.querySelector('.xa-bal').getBoundingClientRect(); return s.top >= n.bottom - 1 && b.top >= s.bottom - 1 && s.height < 26; })""")
    check("b. lead polish 2: the source + age chip sit on one small line under the title, above the balance line", all(src), src)
    check("b. phone: no sideways scroll, none of the wall's own text under 12 px, every tap target >= 44 px", AK.no_sideways(p) and not p.evaluate(SMALL) and p.evaluate(TAPS) == 0,
          (p.evaluate(SMALL)[:6], p.evaluate(TAPS)))
    AK.shot(p, "dash-accounts-wall-390")
    p.click('.xa-tile[data-key="atlas"]')
    p.wait_for_timeout(500)
    s = p.evaluate("""() => { const b = document.querySelector('.x-sheet.xa-sheet');
      return b ? { open: !b.hidden, role: b.getAttribute('role'), modal: b.getAttribute('aria-modal'), title: (b.querySelector('.x-sheet__title') || {}).textContent, text: b.textContent,
        rules: b.querySelectorAll('.xa-rules dt').length } : null; }""")
    check("b. a tap opens the kit's bottom sheet: dialog, ATLAS 25K, the Builder 25K funded rules (buffer $1,100, 50%, 80%) and the payout date math",
          s and s["open"] and s["role"] == "dialog" and s["modal"] == "true" and s["title"] == "ATLAS 25K" and s["rules"] >= 8 and "$1,100" in s["text"] and "50%" in s["text"]
          and "80%" in s["text"] and "First request" in s["text"] and "Projected" in s["text"], s and {k: v for k, v in s.items() if k != "text"})
    check("b. the sheet's close button is a 44 px tap", p.evaluate(TAPS) == 0, p.evaluate(TAPS))
    p.keyboard.press("Escape")
    p.wait_for_timeout(450)
    check("b. Escape closes the sheet", p.evaluate("document.querySelector('.x-sheet.xa-sheet').hidden"))
    p.click('.xa-tile[data-key="rapid1"]')
    p.wait_for_timeout(450)
    rt = p.evaluate("document.querySelector('.x-sheet.xa-sheet').textContent")
    check("b. the Rapid's sheet: Rapid EOD 25K rules (30%, 4 traded days, $500 daily option)", "Rapid EOD 25K evaluation" in rt and "30%" in rt and "4 traded days" in rt and "$500" in rt)
    AK.shot(p, "dash-accounts-sheet-390")
    cls = p.evaluate("window.__cls")
    check("b. nothing off the site, no console error, layout shift < 0.05", not off and not errs and cls < 0.05, (off[:4], errs[:4], cls))
    ctx.close()


def part_c(br, origin):
    post = AK.read(POST)
    biz = json.loads(AK.read(BIZ))
    biz["accounts"].append({"key": "blitz", "pc": ["acctc", "acctrb1"], "name": "BLITZ", "plan": "MFFU Builder 25K", "stage": "eval", "status": "live"})
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    p.evaluate("""([post, biz]) => { const w = document.getElementById('wall'); window.__wall.destroy();
      window.__wall = window.NQX.accounts.mount(w, { base: './', feed: { lite: JSON.parse(post), home: {}, biz: JSON.parse(biz), payday: null, forecast: null } }); }""", [post, json.dumps(biz)])
    p.wait_for_function("document.getElementById('wall').dataset.state === 'live' && document.querySelectorAll('.xa-tile').length > 0", timeout=30000)
    txt = p.evaluate("document.getElementById('wall').textContent")
    d = json.loads(post)
    l4s = [r.get("l4") for r in d.get("mf", {}).get("a", []) if r.get("l4")]
    leaks = [x for x in l4s if x in txt] + [w for w in ("BLITZ", "Blitz", "acctc", "acctrb", "Zlarior", "MFFU 50K Eval", "mffu50k_eval", "b25k_2") if w in txt]
    check("c. the real 2026-11-27 post + a BLITZ row in accounts.json: no last-4, no BLITZ / acctc, no PC account names (banner too)", not leaks, leaks)
    a = p.evaluate("""() => { const x = document.querySelector('.xa-tile[data-key="atlas"]'); return x ? { bal: x.querySelector('.xa-bal').textContent,
      cons: x.querySelector('.xa-cbar') ? x.querySelector('.xa-cbar').getAttribute('aria-label') : '', stage: x.dataset.stage,
      names: [...document.querySelectorAll('.xa-nml b')].map((e) => e.textContent), n: document.querySelectorAll('.xa-tile').length } : null; }""")
    check("c. ATLAS the MFFU way (+$401 from $0) with its consistency from the payout tracker (best $514), 4 tiles by lane name",
          a and a["bal"].startswith("+$401") and "$514" in a["cons"] and a["stage"] == "funded" and a["n"] == 4
          and set(a["names"]) == {"Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"}, a)
    spent = p.evaluate("document.querySelector('.xa-today').textContent")
    check("c. lead polish 3: the spend is read from nq/roi_ledger.json (served here with e6-walk's $489.40-$509.40), never hard-coded", "Spent $489-$509" in spent, spent)
    AK.shot(p, "dash-accounts-real-390")
    check("c. no console error on the real post", not errs, errs[:4])
    ctx.close()


def part_e(br, origin):
    """lead 12-03 (QA on real live data): the TRIMMED post (no "accounts" list: the evals sit in life.acc, filtered by mf.a ids)"""
    d = json.loads(AK.read(POST))
    d.pop("accounts", None)
    d["life"]["acc"]["x:ghost9"] = {"label": "Old Builder 25K", "stage": "eval", "bal": 24100}      # a removed account: never shown (not in mf.a)
    for gb in d["pc"]["glance"]["bots"]:                    # lead 12-03: brain_glance.extra sends the extra accounts' room (NinjaTrader anchor)
        if gb["id"] == "b25k_2":
            gb["room"] = 987
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    p.evaluate("""([post, biz]) => { const w = document.getElementById('wall'); window.__wall.destroy();
      window.__wall = window.NQX.accounts.mount(w, { base: './', feed: { lite: JSON.parse(post), home: {}, biz: JSON.parse(biz), payday: null, forecast: null } }); }""",
               [json.dumps(d), AK.read(BIZ)])
    p.wait_for_function("document.getElementById('wall').dataset.state === 'live' && document.querySelectorAll('.xa-tile').length > 0", timeout=30000)
    p.wait_for_timeout(300)
    T = {x["key"]: x for x in p.evaluate(TILES)}
    check("e. trimmed post: 25K #2 ($25,019) and Rapid #1 ($24,995) read from life.acc, armed from the PC's ar block (not NO REPORT); the ghost row stays out",
          T.get("fresh25", {}).get("bal", "").startswith("$25,019") and T.get("rapid1", {}).get("bal", "").startswith("$24,995")
          and T.get("fresh25", {}).get("pill") == "ARMED" and T.get("rapid1", {}).get("pill") == "ARMED" and len(T) == 4, T)
    check("e. the room of the extra accounts from the PC's glance rows: 25K #2 $987 (99% of $1,000); the Rapid's glance row has none -> 'room: not reported'",
          T.get("fresh25", {}).get("room") == "$987" and T.get("rapid1", {}).get("room") == "-"
          and "not reported" in p.evaluate("document.querySelector('.xa-tile[data-key=\"rapid1\"] .xa-rof').textContent"), (T.get("fresh25"), T.get("rapid1")))
    cnt = p.evaluate("document.querySelector('.xa-count').textContent")
    ev = p.evaluate("() => [...document.querySelectorAll('.xa-fleet .x-metric')].map((m) => [...m.children].map((c) => c.textContent)).find((x) => x[0] === 'Evals')")
    check("e. ONE armed source (ar): 4 accounts · 4 armed; the fleet's Evals counts all 3 evals (of $6K)", cnt == "4 accounts · 4 armed" and ev and "of $6K" in ev[2], (cnt, ev))
    a = T.get("atlas", {})
    check("e. ATLAS: the ring = $ to the FIRST payout at MFFU's minimum ($1,350 - $401 = $949), labelled 1st payout",
          a.get("ring") == "$949" and "1st payout" in p.evaluate("document.querySelector('.xa-tile[data-key=\"atlas\"] .x-ring__lbl').textContent"), a)
    p.click('.xa-tile[data-key="atlas"]')
    p.wait_for_timeout(450)
    sh = p.evaluate("document.querySelector('.x-sheet.xa-sheet').textContent")
    i1, i2 = sh.find("$250 at $1,350"), sh.find("$1,000 at $2,100")
    check("e. the sheet says the same, in that order: 1st payout $250 at $1,350, then $1,000 at $2,100 (no 'ask the max' goal)",
          0 <= i1 < i2 and "Our plan" in sh and "ask the max" not in sh and "To 1st payout" in sh, (i1, i2))
    check("e. no console error", not errs, errs[:3])
    ctx.close()


def part_d(br, origin):
    ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900)
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    p.wait_for_timeout(500)
    cols = p.evaluate("getComputedStyle(document.querySelector('.xa-grid')).gridTemplateColumns.split(' ').length")
    check("d. 1440: at least 2 tile columns, no sideways scroll, no console error", cols >= 2 and AK.no_sideways(p) and not errs, (cols, errs[:3]))
    AK.shot(p, "dash-accounts-1440")
    ctx.close()


def main():
    part_a()
    if "--static" not in sys.argv:
        try:
            import playwright  # noqa: F401
        except ImportError:
            print("  (playwright not installed: browser parts skipped)")
            return AK.finish()
        ledger = {"v": 1, "updated": "2026-12-03", "total_usd": {"lo": 489.4, "hi": 509.4}, "accounts": []}   # e6-walk's total (lead: never hard-code it)
        srv, origin = AK.serve({"/home.json": None, "/nq/roi_ledger.json": json.dumps(ledger), **kit_overrides()})
        try:
            with AK.browser() as br:
                part_b(br, origin)
                part_c(br, origin)
                part_d(br, origin)
                part_e(br, origin)
        finally:
            srv.shutdown()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
