"""DASH v5 lane "accounts": THE ACCOUNTS WALL (nq/x-accounts.js / .css, lab nq/lab-accounts.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_accounts [--static]

  a. static: OLYMPUS NIGHT only (no cyan / brown / olive hex), every animation off under reduced motion, text only through textContent
     (no innerHTML / insertAdjacentHTML / document.write), the maths imported from acctcore / nqdesk / payready / goals_model / roicore
     (no forked rule numbers for room / goal), window.NQX.accounts.mount exposed
  b. browser 390 x 844, ?demo=1: 4 tiles named by lane only (Builder 50K, ATLAS 25K, 25K #2, Rapid #1), each with balance, room gauge,
     progress ring, consistency, traded days, today's $, armed pill, data source + age; the fleet strip (funded room $900, eval progress
     $2,040 of $6,000, payouts banked, spent vs earned from the ledger); ATLAS's 50% rule breached in the example (best $514 of $890 =
     58%, $138 more), the Rapid's 30% rule + 3 of 4 days; a tap opens the bottom sheet (rules + payout date math), Escape closes it;
     no sideways scroll, no text under 12 px, taps >= 44 px, nothing off the site, no console error
  c. the REAL PC post of 2026-11-27 (tests/fixtures/nq_home): no broker last-4, no BLITZ / acctc, no person's name anywhere on the wall;
     ATLAS shows MFFU's way (+$401 from $0), its consistency from the payout tracker
  d. 1440 x 900: at least 2 tile columns, no sideways scroll
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
JS, CSS, LAB = (os.path.join(NQ, f) for f in ("x-accounts.js", "x-accounts.css", "lab-accounts.html"))
POST = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")
SMALL = """() => { const out = []; const w = document.createTreeWalker(document.getElementById('wall'), NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.textContent.trim(); if (!t) continue; const e = n.parentElement;
    if (!e || !e.offsetParent) continue; const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < 12) out.push(t.slice(0, 30) + ' ' + fs); } return out; }"""
TAPS = """() => [...document.querySelectorAll('#wall [role=button], #wall button, .xa-sheet button')].filter((e) => e.offsetParent)
  .map((e) => e.getBoundingClientRect()).filter((r) => r.width < 43.5 || r.height < 43.5).length"""


def part_a():
    js, css, lab = AK.read(JS), AK.read(CSS), AK.read(LAB)
    hexes = set(h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", css))
    bad = [h for h in hexes if h in {"#00ffff", "#22d3ee", "#06b6d4", "#0891b2", "#67e8f9", "#8b4513", "#a0522d", "#808000", "#6b8e23", "#556b2f"}]
    check("a. OLYMPUS NIGHT: the owner's colours are there (black, #16131e, #3e255e / #4d2e76, #9d59ee, #f1c14b, #77db89), no cyan / brown / olive",
          not bad and all(c in hexes for c in ("#16131e", "#3e255e", "#4d2e76", "#9d59ee", "#f1c14b", "#77db89")), (bad, sorted(hexes)))
    check("a. reduced motion: every animation and transition off", "@media (prefers-reduced-motion: reduce)" in css and "animation: none !important" in css)
    check("a. text only through textContent (no innerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + lab))
    imps = re.findall(r"from '\./([a-z_0-9]+)\.js", js)
    check("a. the maths is reused, not forked: nqdesk, clock7, acctcore, goals_model, roicore, payready imported",
          {"nqdesk", "clock7", "acctcore", "goals_model", "roicore", "payready"} <= set(imps), imps)
    check("a. window.NQX.accounts.mount + a lab page that mounts it alone", "window.NQX.accounts = { mount" in js and "NQX.accounts.mount(" in lab)
    check("a. never shows the last 4 / BLITZ: no l4 read for display, a HIDE rule for blitz / acctc / acctrb",
          ".l4" not in js.split("// ---------------------------------------------------------------------------------------------- drawing")[-1] and "blitz|acctc|acctrb" in js)


def part_b(br, origin):
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    p.wait_for_timeout(500)
    p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
    o = p.evaluate("""() => { const q = (s, r) => (r || document).querySelector(s), t = (s, r) => (q(s, r) || {}).textContent || '';
      const tiles = [...document.querySelectorAll('.xa-tile')].map((x) => ({ key: x.dataset.key, stage: x.dataset.stage, name: t('.xa-nm b', x),
        bal: t('.xa-big', x), room: t('.xa-huge', x), ring: t('.xa-rmid b', x), cons: t('.xa-cons .xa-s', x), consBad: x.querySelector('.xa-cons').classList.contains('xa-bad'),
        days: t('.xa-days .xa-s', x), today: t('.xa-tod b', x), pill: t('.xa-pill', x), src: t('.xa-src', x), gauge: !!q('.xa-gauge .xa-gfill', x), svg: !!q('.xa-ring svg', x) }));
      const f = [...document.querySelectorAll('.xa-fleet .xa-stat')].map((s) => [t('.xa-k', s), t('.xa-v', s), t('.xa-s', s)]);
      return { tiles, f, state: document.getElementById('wall').dataset.state, age: t('.xa-fleet .xa-age') }; }""")
    T = {x["key"]: x for x in o["tiles"]}
    check("b. 4 tiles named by lane only: Builder 50K, ATLAS 25K, 25K #2, Rapid #1 (demo, labelled EXAMPLE)",
          [x["name"] for x in o["tiles"]] == ["Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"] and o["state"] == "demo" and "EXAMPLE" in o["age"], o)
    check("b. every tile: balance, room $ + gauge, a progress ring, today's $, the armed pill, the data source + age",
          all(x["bal"] and x["room"].startswith("$") and x["gauge"] and x["svg"] and x["ring"] and x["today"] and x["pill"] and "NinjaTrader" in x["src"] and "ago" in x["src"]
              for x in o["tiles"]), o["tiles"])
    a = T.get("atlas", {})
    check("b. ATLAS funded the MFFU way: +$890 from $0, stage FUNDED, $460 to MFFU's first ask; the 50% rule breached (best $514 = 58%, $138 more)",
          a.get("bal") == "+$890" and a.get("stage") == "funded" and a.get("ring") == "$460" and a.get("consBad") and "58%" in a.get("cons", "") and "$138 more" in a.get("cons", ""), a)
    r = T.get("rapid1", {})
    check("b. the Rapid: 30% rule (best $240 = 43% of $560, $240 more), 3 traded days of 4 needed, armed pill ON (not armed)",
          "max 30%" in r.get("cons", "") and "$240 more" in r.get("cons", "") and r.get("days", "").startswith("3 traded days") and "4 needed" in r.get("days", "") and r.get("pill") == "ON", r)
    z = T.get("zlarior", {})
    check("b. Builder 50K eval: $51,240, room $1,860, $1,760 to pass, no consistency rule in the eval, ARMED",
          z.get("bal") == "$51,240" and z.get("room") == "$1,860" and z.get("ring") == "$1,760" and "No consistency rule" in z.get("cons", "") and z.get("pill") == "ARMED", z)
    F = {k: (v, s) for k, v, s in o["f"]}
    check("b. fleet: funded room $900, eval progress $2,040 of $6,000, payouts banked $0, spent vs earned from the ledger ($295-$315)",
          F.get("Funded room", ("",))[0] == "$900" and F.get("Eval progress", ("",))[0] == "+$2,040" and "$6,000" in F.get("Eval progress", ("", ""))[1]
          and F.get("Payouts banked", ("",))[0] == "$0" and "$295-$315" in F.get("Spent vs earned", ("", ""))[1], o["f"])
    check("b. phone: no sideways scroll, no text under 12 px, every tap target >= 44 px", AK.no_sideways(p) and not p.evaluate(SMALL) and p.evaluate(TAPS) == 0,
          (p.evaluate(SMALL)[:6], p.evaluate(TAPS)))
    AK.shot(p, "dash-accounts-wall-390")
    p.click('.xa-tile[data-key="atlas"]')
    p.wait_for_timeout(450)
    s = p.evaluate("""() => { const w = document.querySelector('.xa-sheetwrap'), b = document.querySelector('.xa-sheet');
      return { open: !w.hidden, role: b.getAttribute('role'), modal: b.getAttribute('aria-modal'), text: b.textContent, rules: b.querySelectorAll('.xa-rules dt').length,
        math: b.querySelectorAll('.xa-math li').length }; }""")
    check("b. a tap opens the bottom sheet: role dialog, Builder 25K funded rules (buffer $1,100, 50% best day, 80%), the payout date math (first request date, projected)",
          s["open"] and s["role"] == "dialog" and s["modal"] == "true" and s["rules"] >= 8 and "$1,100" in s["text"] and "50%" in s["text"] and "80%" in s["text"]
          and "First request" in s["text"] and "Projected" in s["text"], {k: v for k, v in s.items() if k != "text"})
    AK.shot(p, "dash-accounts-sheet-390")
    p.keyboard.press("Escape")
    p.wait_for_timeout(400)
    check("b. Escape closes the sheet", p.evaluate("document.querySelector('.xa-sheetwrap').hidden"))
    p.click('.xa-tile[data-key="rapid1"]')
    p.wait_for_timeout(450)
    rt = p.evaluate("document.querySelector('.xa-sheet').textContent")
    check("b. the Rapid's sheet: Rapid EOD 25K rules (30%, 4 traded days, $500 daily option)", "Rapid EOD 25K evaluation" in rt and "30%" in rt and "4 traded days" in rt and "$500" in rt)
    check("b. nothing off the site, no console error", not off and not errs, (off[:4], errs[:4]))
    ctx.close()


def part_c(br, origin):
    post = AK.read(POST)
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-tile", timeout=30000)
    biz = AK.read(os.path.join(ROOT, "tools", "web_public", "business", "accounts.json"))
    p.evaluate("""([post, biz]) => { const w = document.getElementById('wall'); window.__wall.destroy();
      window.__wall = window.NQX.accounts.mount(w, { base: './', feed: { lite: JSON.parse(post), home: {}, biz: JSON.parse(biz), payday: null, forecast: null,
        ledger: { updated: '2026-12-02', total_usd: { lo: 295, hi: 315 } } } }); }""", [post, biz])
    p.wait_for_function("document.getElementById('wall').dataset.state === 'live' && document.querySelectorAll('.xa-tile').length > 0", timeout=30000)
    txt = p.evaluate("document.getElementById('wall').textContent")
    d = json.loads(post)
    l4s = [r.get("l4") for r in d.get("mf", {}).get("a", []) if r.get("l4")]
    leaks = [x for x in l4s if x in txt] + [w for w in ("BLITZ", "acctc", "acctrb", "Zlarior", "MFFU 50K Eval", "mffu50k_eval", "b25k_2") if w in txt]
    check("c. the real 2026-11-27 post: no broker last-4, no BLITZ / acctc, no bot or broker account names on the wall", not leaks, leaks)
    a = p.evaluate("""() => { const x = document.querySelector('.xa-tile[data-key="atlas"]'); return x ? { bal: x.querySelector('.xa-big').textContent,
      cons: x.querySelector('.xa-cons .xa-s').textContent, stage: x.dataset.stage, names: [...document.querySelectorAll('.xa-nm b')].map((e) => e.textContent) } : null; }""")
    check("c. ATLAS the MFFU way (+$401 from $0) with its consistency from the payout tracker (best $514), tiles by lane name",
          a and a["bal"] == "+$401" and "$514" in a["cons"] and a["stage"] == "funded" and set(a["names"]) <= {"Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"}, a)
    AK.shot(p, "dash-accounts-real-390")
    check("c. no console error on the real post", not errs, errs[:4])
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
        srv, origin = AK.serve({"/home.json": None})
        try:
            with AK.browser() as br:
                part_b(br, origin)
                part_c(br, origin)
                part_d(br, origin)
        finally:
            srv.shutdown()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
