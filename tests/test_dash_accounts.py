"""DASH v6 lane "accounts": THE ACCOUNTS VAULTS (nq/x-accounts.js / .css, lab nq/lab-accounts.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_accounts [--static]

The lab loads the design kit (nq/x-design.css / .js, lane "design"): the local files when present, else origin/dash-design; without
either, the module's own stand-ins draw. The rings are SVG posters the shared 3D engine (lane gl, NQX.gl) may draw over.
  a. static: v6 budget (x-accounts.js <= 80 KB, .css <= 20 KB), NO WebGL context of its own (CSS 3D only, rings via NQX.gl.view, one view per card), OLYMPUS
     NIGHT only, reduced motion off, textContent only, the maths imported, window.NQX.accounts.mount, HIDE on the inputs
  b. 390, ?demo=1: 4 vaults by lane name; each: stage, armed, balance + today, source + age, the room hero, 3 rings (room % / to pass or
     the 1st payout / best day vs the rule or days); THE count (4 · 3 armed · 1 on); fleet odometers (room $900, evals +$2,040, banked $0,
     net -$315, spent from the ledger); ATLAS: the payout path today -> $250 at $1,350 -> $1,000 at $2,100, no ETA without the PC's card;
     the sheet: short rules (MLL, best day, min days), last trades (real only, paper out), the 7-day clock, Escape closes; CSS 3D tilt on;
     no sideways scroll, wall text >= 12 px (ring captions excepted), taps >= 44 px, no console error, nothing off the site, CLS < 0.05
  c. the REAL 11-27 post + a BLITZ row in accounts.json: no last-4 / BLITZ / PC names; ATLAS +$401 the MFFU way, best day from the tracker
  d. 1440: >= 2 vault columns, no sideways scroll
  e. the TRIMMED real post (life.acc + mf.a, no "accounts"): 25K #2 / Rapid from life, room from the PC glance (or "—"), armed from "ar"
  f. reduced motion: no tilt, odometers settle at once, still every number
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
    if (!e || !e.offsetParent || !/(^|\\s)xa-/.test(e.className) || e.closest('.xa-rmid, .xa-odo-r, .x-age')) continue; const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < 10.5) out.push(t.slice(0, 30) + ' ' + fs); } return out; }"""
TAPS = """() => [...document.querySelectorAll('#wall [role=button], #wall button, .x-sheet:not([hidden]) .x-sheet__close')].filter((e) => e.offsetParent)
  .map((e) => e.getBoundingClientRect()).filter((r) => r.width < 43.5 || r.height < 43.5).length"""
VAULTS = """() => { const t = (x, k) => { const e = x.querySelector('[data-k="' + k + '"]'); return e ? (e.getAttribute('aria-label') && e.classList.contains('xa-odo') ? e.getAttribute('aria-label') : e.textContent) : null; };
  const ring = (x, k) => { const e = x.querySelector('[data-k="' + k + '"]'); return e ? { v: (e.querySelector('.xa-cv') || e.querySelector('.xa-rmid b')).textContent, lab: (e.querySelector('.xa-rlab') || { textContent: '' }).textContent, aria: e.getAttribute('aria-label'), dn: e.classList.contains('xa-t-dn'), hero: e.classList.contains('xa-ring--hero') } : null; };
  return [...document.querySelectorAll('.xa-vault')].map((x) => ({ key: x.dataset.key, stage: x.dataset.stage, name: t(x, 'name'), st: t(x, 'stage'), armed: t(x, 'armed'),
    bal: t(x, 'bal'), today: t(x, 'today'), src: t(x, 'src'), age: !!x.querySelector('[data-k="age"].x-age'), room: t(x, 'room'),
    rRoom: ring(x, 'ring-room'), rGoal: ring(x, 'ring-goal'), rCons: ring(x, 'ring-cons'), rDays: ring(x, 'ring-days'), days: t(x, 'days'), k7: t(x, 'k7'),
    path: [...x.querySelectorAll('.xa-pnode')].map((n) => n.textContent), eta: !!x.querySelector('.xa-peta') })); }"""
FLEET = """() => Object.fromEntries([...document.querySelectorAll('.xa-fleet [data-k]')].map((e) => [e.dataset.k, e.getAttribute('aria-label') || e.textContent]))"""


def kit_overrides():
    ov = {}
    for f, br in (("x-design.css", "dash-design"), ("x-design-more.css", "dash-design"), ("x-design.js", "dash-design"), ("x-icons.js", "dash-design"), ("x-gl.css", "dash-gl"), ("x-gl.js", "dash-gl")):
        if os.path.exists(os.path.join(NQ, f)):
            continue
        r = subprocess.run(["git", "show", f"origin/{br}:tools/web_public/nq/{f}"], capture_output=True, cwd=ROOT)
        if r.returncode == 0:
            ov[f"/nq/{f}"] = r.stdout
    return ov


def part_a():
    js, css, lab = AK.read(JS), AK.read(CSS), AK.read(LAB)
    check("a. v8 budget: x-accounts.js <= 88 KB, x-accounts.css <= 24 KB", len(js.encode()) <= 88_000 and len(css.encode()) <= 24_000, (len(js.encode()), len(css.encode())))
    check("a. ONE WebGL context for the page: this lane makes none (no getContext / WebGLRenderer / three import); rings go through NQX.gl.view; tilt = design's CSS 3D",
          not re.search(r"getContext\(|WebGLRenderer|three\.module|new THREE", js) and "window.NQX.gl" in js and "tilt: true" in js)
    hexes = re.findall(r"#[0-9a-fA-F]{3,8}\b", css) + re.findall(r"'#[0-9a-fA-F]{6}'", js)
    sizes = [x for x in re.findall(r"font(?:-size)?:[^;]*?(\d+(?:\.\d+)?)px", css) if x not in ("11", "14", "18", "24")]
    check("a. design v6 rule 1: --x-* tokens only (no raw hex in x-accounts.css / the ring colours), type on the 5 roles (11 / 14 / 18 / 24 or --x-t-*)",
          not hexes and not sizes and "var(--x-t-body)" in css, (hexes, sizes))
    check("a. reduced motion: every animation / transition off and the 3D tilt flattened", "@media (prefers-reduced-motion: reduce)" in css and "animation: none !important" in css and "transform: none !important" in css)
    check("a. design: no text symbols for states (no ✓ × ✕ ✔ ✘ in the module: check / close icons or words)", not re.search(r"[✓×✕✔✘]", js), re.findall(r".{20}[✓×✕✔✘].{5}", js)[:3])
    check("a. text only through textContent (no innerHTML / insertAdjacentHTML / document.write)", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + lab))
    imps = re.findall(r"from '\./([a-z_0-9]+)\.js", js)
    check("a. the maths is reused: nqdesk, clock7, acctcore, goals_model, roicore, payready", {"nqdesk", "clock7", "acctcore", "goals_model", "roicore", "payready"} <= set(imps), imps)
    check("a. window.NQX.accounts.mount + the lab mounts it alone with the kit", "window.NQX.accounts = { mount" in js and "NQX.accounts.mount(" in lab and "x-design.js" in lab)
    check("a. BLITZ / acctc / acctrb filtered from accounts.json before the model, never a last-4 drawn",
          "blitz|acctc|acctrb" in js and "S.biz.accounts).filter" in js and ".l4" not in js.split("// ---------------------------------------------------------------------------------------------- drawing")[-1])


def lab(br, origin, w=390, h=844, reduced=False):
    ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, reduced=reduced)
    p.add_init_script("""window.__cls = 0; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
      .observe({ type: 'layout-shift', buffered: true }); } catch (e) {}""")
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-vault", timeout=30000)
    p.wait_for_timeout(900)
    p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
    return ctx, p, errs, off


def part_b(br, origin):
    ctx, p, errs, off = lab(br, origin)
    V = p.evaluate(VAULTS)
    T = {x["key"]: x for x in V}
    check("b. 4 vaults by lane name only (DEMO)", [x["name"] for x in V] == ["Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"] and p.evaluate("document.getElementById('wall').dataset.state") == "demo", V)
    check("b. every vault: stage, armed, balance + today, source + age chip, the room hero, the room ring and the goal ring",
          all(x["st"] and x["armed"] and x["bal"] and "today" in (x["today"] or "") and x["src"] and x["age"] and x["room"] and x["rRoom"] and x["rGoal"] for x in V), V)
    F = p.evaluate(FLEET)
    check("b. THE count: 4 accounts, 3 armed, 1 on", F.get("count") == "4 accounts, 3 armed, 1 on", F)
    check("b. fleet odometers: room $900, evals +$2,040, banked $0, net -$315, spent $295-$315 (ledger), today +$390",
          F.get("f-room") == "$900" and F.get("f-evals") == "+$2,040" and F.get("f-banked") == "$0" and F.get("f-net") == "-$315" and F.get("f-today") == "+$390"
          and "$295-$315" in p.evaluate("document.querySelector('.xa-fleet').textContent"), F)
    p.wait_for_timeout(1200)
    hero = p.evaluate("() => { const h = document.querySelector('.xa-hero0'); return { hero: !!h && h.classList.contains('x-hero'), txt: h.querySelector('.x-big__usd').textContent, age: !!h.querySelector('.x-age'),"
                      " head: !!document.querySelector('.xa-fleet .x-sechead'), tiles: document.querySelectorAll('.xa-fleet .x-tile').length }; }")
    check("b. design v6: a section head, ONE hero (funded room $900, settled, with its age chip), 4 stat tiles",
          hero["hero"] and hero["txt"] == "$900" and hero["age"] and hero["head"] and hero["tiles"] == 4, hero)
    z, a, r = T["zlarior"], T["atlas"], T["rapid1"]
    check("b. Builder 50K: $51,240, room $1,860, $1,760 to pass, no best-day rule -> the days ring, ARMED",
          z["bal"].startswith("$51,240") and z["room"] == "$1,860" and z["rGoal"]["v"] == "$1,760" and z["rCons"] is None and z["rDays"] and z["armed"] == "ARMED", z)
    check("b. ATLAS: +$890 profit, ring '1st payout' $460, best day 58% vs 50% in red",
          a["bal"].startswith("+$890") and a["rGoal"]["v"] == "$460" and a["rGoal"]["lab"] == "1st payout" and a["rCons"]["v"] == "58%" and a["rCons"]["dn"], a)
    check("b. ATLAS payout path: today +$890 -> $250 at $1,350 -> $1,000 at $2,100; no ETA without the PC's payout card",
          len(a["path"]) == 3 and "+$890" in a["path"][0] and "$250" in a["path"][1] and "$1,350" in a["path"][1] and "$1,000" in a["path"][2] and "$2,100" in a["path"][2] and not a["eta"], a["path"])
    check("b. Rapid: 43% vs 30% (red), 3/4 days, ON", r["rCons"]["v"] == "43%" and r["rCons"]["dn"] and r["days"] == "3/4" and r["armed"].startswith("ON"), r)
    check("b. phone: no sideways scroll, the lane's own text >= the 11 px caption role (the kit's labels are design's), taps >= 44 px", AK.no_sideways(p) and not p.evaluate(SMALL) and p.evaluate(TAPS) == 0, (p.evaluate(SMALL)[:6], p.evaluate(TAPS)))
    p.mouse.move(120, 520)
    tilt = p.evaluate("() => ({ c: [...document.querySelectorAll('.xa-vault')].every((v) => v.classList.contains('x-card') && v.classList.contains('x-tilt')), ico: document.querySelectorAll('.xa-vault svg.x-ico').length })")
    check("b. every vault is a design glass card with the CSS 3D tilt and design's icons", tilt["c"] and tilt["ico"] >= 4, tilt)
    p.wait_for_timeout(1500)
    g = p.evaluate("""() => ({ modes: [...document.querySelectorAll('.xa-main')].map((r) => r.__nqgl ? r.__nqgl.handle.mode : null),
      st: window.NQX.gl && NQX.gl.stats ? NQX.gl.stats() : null })""")
    check("b. the rings are views of the ONE shared engine (lane gl): every card's ring row is a view (3d / poster), one page canvas",
          g["st"] is not None and all(m in ("3d", "blit", "direct", "poster", "wait") for m in g["modes"]) and len(g["modes"]) == 4, g)
    nb = p.evaluate("""() => [...document.querySelectorAll('.xa-main')].map((m) => m.classList.contains('nqgl-drawn') || getComputedStyle(m.querySelector('.xa-rsvg')).visibility === 'visible')""")
    check("b. never blank: every vault's room ring is either drawn by gl (nqgl-drawn) or its SVG poster is visible (a view off screen waits)", nb and all(nb), nb)
    AK.shot(p, "v7-accounts-390")
    p.click('.xa-vault[data-key="atlas"]')
    p.wait_for_timeout(500)
    s = p.evaluate("""() => { const b = document.querySelector('.x-sheet.xa-sheet'); if (!b) return null;
      return { open: !b.hidden, role: b.getAttribute('role'), title: (b.querySelector('.x-sheet__title') || {}).textContent, text: b.textContent,
        dts: [...b.querySelectorAll('.xa-rules dt')].map((d) => d.textContent), trades: [...b.querySelectorAll('.xa-trades li')].map((l) => l.textContent), k7: b.querySelectorAll('.xa-k7s').length }; }""")
    check("b. the sheet: ATLAS 25K, short rules (Max loss, Best day, Min days), the 7-day clock (7 segments), the payout math",
          s and s["open"] and s["role"] == "dialog" and s["title"] == "ATLAS 25K" and {"Max loss", "Best day", "Min days"} <= set(s["dts"]) and s["k7"] == 7 and "First request" in s["text"], s and {k: v for k, v in s.items() if k != "text"})
    check("b. last trades: the 3 real ATLAS fills newest first (+$165, +$325, -$113), the paper one left out",
          s and len(s["trades"]) == 3 and "+$165" in s["trades"][0] and "+$325" in s["trades"][1] and "-$113" in s["trades"][2] and "999" not in "".join(s["trades"]), s and s["trades"])
    AK.shot(p, "v7-accounts-sheet-390")
    check("b. the sheet's close is a 44 px tap", p.evaluate(TAPS) == 0)
    p.keyboard.press("Escape")
    try: p.wait_for_function("document.querySelector('.x-sheet.xa-sheet').hidden", timeout=2500)   # a busy gl page can take > 450 ms
    except Exception: pass
    check("b. Escape closes the sheet", p.evaluate("document.querySelector('.x-sheet.xa-sheet').hidden"))
    off = [u for u in off if not re.match(r"https://fonts\.(googleapis|gstatic)\.com/", u)]   # Google Fonts: allowed by the brief (design's Space Grotesk)
    check("b. nothing off the site, no console error, CLS < 0.05", not off and not errs and p.evaluate("window.__cls") < 0.05, (off[:3], errs[:3], p.evaluate("window.__cls")))
    ctx.close()


def mount_with(p, lite, biz):
    p.evaluate("""([post, biz]) => { const w = document.getElementById('wall'); window.__wall.destroy();
      window.__wall = window.NQX.accounts.mount(w, { base: './', feed: { lite: JSON.parse(post), home: {}, biz: JSON.parse(biz), payday: null, forecast: null } }); }""", [lite, biz])
    p.wait_for_function("document.getElementById('wall').dataset.state === 'live' && document.querySelectorAll('.xa-vault').length > 0", timeout=30000)
    p.wait_for_timeout(900)   # every vault in, numbers done decoding (design v7, 300 ms)


def part_c(br, origin):
    post = AK.read(POST)
    biz = json.loads(AK.read(BIZ))
    biz["accounts"].append({"key": "blitz", "pc": ["acctc", "acctrb1"], "name": "BLITZ", "plan": "MFFU Builder 25K", "stage": "eval", "status": "live"})
    ctx, p, errs, off = lab(br, origin)
    mount_with(p, post, json.dumps(biz))
    txt = p.evaluate("document.getElementById('wall').textContent")
    l4s = [r.get("l4") for r in json.loads(post).get("mf", {}).get("a", []) if r.get("l4")]
    leaks = [x for x in l4s if x in txt] + [w for w in ("BLITZ", "Blitz", "acctc", "acctrb", "Zlarior", "MFFU 50K Eval", "mffu50k_eval", "b25k_2") if w in txt]
    check("c. the real 11-27 post + a BLITZ row: no last-4, no BLITZ, no PC names (the banner too)", not leaks, leaks)
    a = {x["key"]: x for x in p.evaluate(VAULTS)}.get("atlas")
    check("c. ATLAS +$401 the MFFU way, 1st payout $949, best day 128% from the tracker", a and a["bal"].startswith("+$401") and a["rGoal"]["v"] == "$949" and a["rCons"]["v"] == "128%", a)
    check("c. spent from the served roi_ledger.json (the fixture's $489.40-$509.40), never hard-coded", "$489-$509" in txt, txt[:200])
    p.wait_for_timeout(1200)
    AK.shot(p, "v7-accounts-real-390")
    check("c. no console error", not errs, errs[:3])
    ctx.close()


def part_d(br, origin):
    ctx, p, errs, off = lab(br, origin, w=1440, h=900)
    cols = p.evaluate("getComputedStyle(document.querySelector('.xa-grid')).gridTemplateColumns.split(' ').length")
    check("d. 1440: >= 2 vault columns, no sideways scroll, no console error", cols >= 2 and AK.no_sideways(p) and not errs, (cols, errs[:3]))
    sm = p.evaluate("""async () => { const a = await NQX.accounts.summary('./'), b = await NQX.accounts.summary('./');
      return { n: a.n, k: a.tiles.length, names: a.tiles.map((x) => x.name), same: JSON.stringify(a.tiles) === JSON.stringify(b.tiles), load: typeof NQX.accounts.load }; }""")
    check("d. frame's helper: NQX.accounts.summary(base) = the wall's own build (lane names, the count), load exported and shared (20 s cache)",
          sm["load"] == "function" and sm["n"] == sm["k"] and sm["same"] and set(sm["names"]) <= {"Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"}, sm)
    AK.shot(p, "v7-accounts-1440")
    ctx.close()


def part_e(br, origin):
    d = json.loads(AK.read(POST))
    d.pop("accounts", None)
    d["life"]["acc"]["x:ghost9"] = {"label": "Old Builder 25K", "stage": "eval", "bal": 24100}
    for gb in d["pc"]["glance"]["bots"]:
        if gb["id"] == "b25k_2":
            gb["room"] = 987
    ctx, p, errs, off = lab(br, origin)
    mount_with(p, json.dumps(d), AK.read(BIZ))
    T = {x["key"]: x for x in p.evaluate(VAULTS)}
    check("e. trimmed post: 25K #2 $25,019 / Rapid $24,995 from life.acc, ARMED from 'ar', the ghost row out",
          T["fresh25"]["bal"].startswith("$25,019") and T["rapid1"]["bal"].startswith("$24,995") and T["fresh25"]["armed"] == "ARMED" and T["rapid1"]["armed"] == "ARMED" and len(T) == 4, T)
    check("e. room from the PC glance: 25K #2 $987; the Rapid has none -> '—'", T["fresh25"]["room"] == "$987" and T["rapid1"]["room"] == "—", (T["fresh25"]["room"], T["rapid1"]["room"]))
    F = p.evaluate(FLEET)
    check("e. one armed source: 4 accounts, 4 armed; evals counts all 3", F.get("count") == "4 accounts, 4 armed" and "of $6,000" in p.evaluate("document.querySelector('.xa-fleet').textContent"), F)
    check("e. no console error", not errs, errs[:3])
    ctx.close()


def part_g(br, origin):
    """critic r0: numbers with NO known report time never read as a fresh green chip ("0s ago"); one-line banner"""
    d = json.loads(AK.read(POST))
    for k in ("t", "reporter"):
        d.pop(k, None)
    ctx, p, errs, off = lab(br, origin)
    mount_with(p, json.dumps(d), AK.read(BIZ))
    o = p.evaluate("""() => ({ chips: [...document.querySelectorAll('.xa-vault [data-k="age"]')].map((c) => [c.className, c.textContent]),
      ban: document.querySelector('.xa-banner') ? Math.round(document.querySelector('.xa-banner').getBoundingClientRect().height) : 0 })""")
    check("g. no report time -> no green / '0s ago' chip on any vault, the banner is one line (<= 40 px)",
          o["chips"] and all("fresh" not in c and "LIVE" not in t and "0s" not in t for c, t in o["chips"]) and o["ban"] <= 40, o)
    d2 = json.loads(AK.read(POST)); d2.pop("ar", None); d2.get("pc", {}).pop("glance", None)   # no armed state anywhere (the PC never said)
    mount_with(p, json.dumps(d2), AK.read(BIZ))
    o2 = p.evaluate("""() => ({ cnt: document.querySelector('[data-k="count"]').textContent, cls: document.querySelector('[data-k="count"]').className,
      today: document.querySelector('[data-k="f-today"]').textContent, sub: [...document.querySelectorAll('.xa-fleet .x-tile')].map((x) => x.textContent).find((x) => /Today/.test(x)) || '',
      vt: [...document.querySelectorAll('.xa-vault [data-k="today"]')].map((e) => e.textContent) })""")
    check("g. critic r3 / qa: no armed state in the post (no ar, no glance) -> 'armed —' grey (never '0 of 4'); an old report's day $ is not today's: Today '—' 'no report today', each vault 'today —'",
          o2["cnt"] == "armed —" and "xa-c-none" in o2["cls"] and o2["today"] == "—" and "no report today" in o2["sub"] and o2["vt"] and all(v == "today —" for v in o2["vt"]), o2)
    check("g. no console error", not errs, errs[:3])
    ctx.close()


def part_h(br, origin):
    """motion r1: mounting moves nothing. A slow feed keeps the skeleton up; the swap to the real vaults must not shift the page (CLS < 0.05)"""
    ctx, p, errs, off = lab(br, origin)
    p.evaluate("""() => { window.__cls = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift' });
      const w = document.getElementById('wall'); window.__wall.destroy(); window.__wall = window.NQX.accounts.mount(w, { base: './', demo: true }); }""")
    p.wait_for_selector(".xa-vault", timeout=30000)
    p.wait_for_timeout(900)
    o = p.evaluate("() => ({ cls: window.__cls, svg: [...document.querySelectorAll('.xa-rsvg')].every((s) => +s.getAttribute('width') > 0 && Math.round(s.getBoundingClientRect().width) === +s.getAttribute('width')) })")
    eq = p.evaluate("""() => { const css = (n) => parseFloat(getComputedStyle(document.querySelector('.xacc')).getPropertyValue(n));
      const f = document.querySelector('.xa-fleet').getBoundingClientRect().height, out = { fleet: [Math.round(f), css('--xa-hf')] };
      out.vaults = [...document.querySelectorAll('.xa-vault')].map((v) => [Math.round(v.getBoundingClientRect().height * 10) / 10, css(v.classList.contains('xa-mini') ? '--xa-hm' : v.classList.contains('xa-haspath') ? '--xa-hvf' : '--xa-hv')]);
      return out; }""")
    check("h. motion r9: every card = its placeholder by construction (content within the min height: fleet, each vault == its --xa-h* var)",
          abs(eq["fleet"][0] - eq["fleet"][1]) <= 1 and all(abs(h - want) <= 1 for h, want in eq["vaults"]), eq)
    check("h. mount = no page jump (CLS < 0.05 over the remount), every ring svg carries its fixed size (width / height attributes = its drawn size)", o["cls"] < 0.05 and o["svg"], o)
    # motion v8 r1: in the frame the host is a GRID item (.nqf-panel): it must fill its track from the first frame (margin auto shrank it to 0 px)
    g = p.evaluate("""async () => { const box = document.createElement('div'); box.style.cssText = 'display:grid;width:358px'; const h = document.createElement('section'); box.appendChild(h);
      document.querySelector('main').appendChild(box); const m = window.NQX.accounts.mount(h, { base: './', demo: true }); const w = [];
      for (let i = 0; i < 20; i++) { w.push(Math.round(h.getBoundingClientRect().width)); await new Promise((r) => requestAnimationFrame(r)); }
      m.destroy(); box.remove(); return w; }""")
    check("h. as a grid item (the frame's panel) the wall is full width from its first frame (never grows in = no tab-open shift)", set(g) == {358}, g)
    ctx.close()


def part_i(br, origin):
    """critic r1: Room is the ONE hero ring (124 px), the rest are 46 px chips; an account with no numbers is a short row, not a card of dashes"""
    d = json.loads(AK.read(POST))
    d.pop("accounts", None)
    d["life"]["acc"].pop("rapid", None)
    d["mf"]["a"] = [r for r in d["mf"]["a"] if r.get("id") != "rapid"]
    ctx, p, errs, off = lab(br, origin)
    o0 = p.evaluate("""() => [...document.querySelectorAll('.xa-vault')].map((v) => ({ hero: v.querySelectorAll('.xa-ring--hero').length, big: v.querySelector('.xa-ring--hero svg') ? v.querySelector('.xa-ring--hero svg').getBoundingClientRect().width : 0,
      bars: v.querySelectorAll('.xa-energy').length, cells: [...v.querySelectorAll('.xa-energy .xa-cells')].map((c) => c.querySelectorAll('i:not(.xa-etick)').length),
      holo: v.querySelectorAll('.xa-hud').length + v.querySelectorAll(':scope > .x-hud, :scope > .x-hud > *').length, sweep: !!v.querySelector(':scope > .xa-sweep, :scope > .x-edge') }))""")
    check("i. v7: every vault = a holo card (design v7's HUD brackets + edge light, else ours), ONE hero ring (Room, 124 px) + 2 energy bars of 18 cells",
          all(x["hero"] == 1 and round(x["big"]) == 124 and x["bars"] == 2 and x["cells"] == [18, 18] and x["holo"] >= 1 and x["sweep"] for x in o0), o0)
    ev = p.evaluate("""() => { const a = document.querySelector('.xa-vault[data-key="atlas"]'), z = document.querySelector('.xa-vault[data-key="zlarior"]');
      const lit = (v, k) => v.querySelectorAll('[data-k="' + k + '"] .xa-cells i.on').length;
      return { aGoal: lit(a, 'ring-goal'), aCons: lit(a, 'ring-cons'), consDn: a.querySelector('[data-k="ring-cons"]').classList.contains('xa-t-dn'),
        tick: !!a.querySelector('[data-k="ring-cons"] .xa-etick'), zGoal: lit(z, 'ring-goal'), coins: a.querySelectorAll('.xa-coin').length, gold: a.querySelectorAll('.xa-coin.on').length,
        coinTxt: (a.querySelector('[data-k="coins"] b') || {}).textContent, zCoins: !!z.querySelector('[data-k="coins"]'),
        shield: (a.querySelector('.xa-shield') || {}).textContent, shIco: !!a.querySelector('.xa-shield svg') }; }""")
    check("i. energy bars charge to the real %: ATLAS 1st payout 66% = 12/18 cells, best day 58% = 10/18 in red with the 50% rule tick; Builder 50K pass 41% = 7/18",
          ev["aGoal"] == 12 and ev["aCons"] == 10 and ev["consDn"] and ev["tick"] and ev["zGoal"] == 7, ev)
    check("i. payouts = gold coins: ATLAS 0 of 5 (5 empty slots, none gold, '0/5'); no coins on an eval; armed = a shield chip with its icon",
          ev["coins"] == 5 and ev["gold"] == 0 and ev["coinTxt"] == "0/5" and not ev["zCoins"] and ev["shield"] == "ARMED" and ev["shIco"], ev)
    mount_with(p, json.dumps(d), AK.read(BIZ))
    o = p.evaluate("""() => { const v = document.querySelector('.xa-vault[data-key="rapid1"]'); return v ? { mini: v.classList.contains('xa-mini'), h: Math.round(v.getBoundingClientRect().height),
      rings: v.querySelectorAll('.xa-ring').length, txt: v.textContent, marks: v.querySelectorAll('.x-age, .xa-arm').length } : null; }""")
    check("i. no numbers -> one short row ('not reported', <= 80 px, no rings), ONE status mark (the age chip)",
          o and o["mini"] and o["h"] <= 80 and o["rings"] == 0 and "not reported" in o["txt"] and o["marks"] <= 2, o)
    check("i. no console error", not errs, errs[:3])
    ctx.close()


def part_j(br, origin):
    """lead v7: NQX.accounts.snapshot() = the read-only numbers for worlds / features, the same build as the wall; lane names only"""
    ctx, p, errs, off = lab(br, origin)
    sn = p.evaluate("async () => JSON.parse(JSON.stringify(await NQX.accounts.snapshot('./', Date.now() / 1000, { demo: true })))")
    A = {a["key"]: a for a in sn["accounts"]}
    a = A.get("atlas", {})
    check("j. snapshot(): 4 accounts by lane name, THE count (3 armed), ATLAS funded +$890, 1st payout $460 to go to $1,350 then $1,000 at $2,100, room $900 (90%), best 58% vs 50%, payouts 0",
          sn["n"] == 4 and sn["armed"] == 3 and [x["name"] for x in sn["accounts"]] == ["Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"]
          and a.get("balance") == 890 and a["progress"]["toGo"] == 460 and a["progress"]["target"] == 1350 and a["progress"]["then"] == {"ask": 1000, "at": 2100}
          and a["start"] == 25000 and A["zlarior"]["start"] == 50000 and A["rapid1"]["plan"] == "Rapid EOD 25K"
          and a["room"]["usd"] == 900 and a["room"]["pct"] == 90 and a["best"]["pct"] == 58 and a["best"]["ok"] is False and a["payouts"]["n"] == 0 and sn["demo"], a)
    z = A.get("zlarior", {})
    check("j. snapshot(): Builder 50K eval $51,240, $1,760 to pass (target $3,000), armed; no ids / digits anywhere",
          z.get("balance") == 51240 and z["progress"]["toGo"] == 1760 and z["progress"]["target"] == 3000 and z["armed"] == "armed"
          and not re.search(r"mffu50k|b25k_2|acct|blitz|\d{4,}\b(?!\.)", json.dumps([x["key"] + x["name"] for x in sn["accounts"]]), re.I), z)
    tl = p.evaluate("() => { const W = NQX.accounts.build(NQX.accounts.demoFeed(Date.now() / 1000), Date.now() / 1000); return W.tiles.map((x) => [x.key, x.dll]); }")
    D = dict((k, v) for k, v in tl)
    check("j. features lane: each tile carries dll (acctcore.dllOf): Builder 50K $0 of $1,000, 25K #2 $86 of $600; snapshot has it too",
          D["zlarior"] and D["zlarior"]["of"] == 1000 and D["fresh25"] and D["fresh25"]["used"] == 86 and D["fresh25"]["of"] == 600 and A["fresh25"]["dll"]["used"] == 86, (D, A["fresh25"].get("dll")))
    check("j. no console error", not errs, errs[:3])
    ctx.close()


def part_k(br, origin):
    """lead v7: nq/x-accounts-day.js = THE day $ for Command's hero (tiny, 1 import, one fetch) and the SAME function the wall uses"""
    src = AK.read(os.path.join(NQ, "x-accounts-day.js"))
    imps = re.findall(r"^import .* from '([^']+)'", src, re.M)
    check("k. x-accounts-day.js is tiny and fetches NOTHING (it takes home.json + the post the page holds): <= 1 import, <= 9 KB, no fetch; x-accounts.js imports its dayView + dayOf + merged",
          len(imps) <= 1 and len(src.encode()) <= 9000 and not re.search(r"\bfetch\(|fetchLatest|XMLHttpRequest", src) and "import { dayOf, dayView, merged, lifeAccounts } from './x-accounts-day.js" in AK.read(JS), (imps, len(src.encode())))
    ctx, p, errs, off = lab(br, origin)
    post = json.loads(AK.read(POST))
    trim = json.loads(AK.read(POST)); trim.pop("accounts", None)
    o = p.evaluate("""async ([real, trim]) => { const D = await import('./x-accounts-day.js?v=3'); const now = Date.now() / 1000;
      const demo = NQX.accounts.demoFeed(now), W = NQX.accounts.build(demo, now), d = await D.get({ home: demo.home, post: demo.lite, nowS: now });
      const at = (p) => (p.reporter && p.reporter.t) || p.t, r1 = await D.get({ home: {}, post: real, nowS: at(real) + 60 }), w1 = NQX.accounts.build({ lite: real, home: {}, biz: null }, at(real) + 60);
      const r2 = await D.get({ home: {}, post: trim, nowS: at(trim) + 60 }), old = await D.get({ home: {}, post: real, nowS: at(real) + 3 * 86400 });
      return { demo: [d.usd, W.fleet.today, d.text, d.n, d.stale], real: [r1.usd, w1.fleet.today, r1.n], trim: [r2.usd, r2.n], old: [old.usd, old.stale, old.text] }; }""", [post, trim])
    check("k. the hero's day $ = the wall's Today: DEMO +$390 (4 accounts, NinjaTrader's fresh rows), the real 11-27 post $0 from 4 accounts on its own day, the trimmed post (glance rows) too",
          o["demo"][0] == 390 and o["demo"][0] == o["demo"][1] and o["demo"][2] == "+$390" and o["demo"][3] == 4 and not o["demo"][4]
          and o["real"][0] == 0 and o["real"][0] == o["real"][1] and o["real"][2] == 4 and o["trim"] == [0, 4], o)
    check("k. a report from an earlier trading day -> usd null, stale, '—' (the page-wide rule)", o["old"] == [None, True, "—"], o["old"])
    check("k. no console error", not errs, errs[:3])
    ctx.close()


def part_l(br, origin):
    """motion r7: never the same json twice: a live mount + NQX.accounts.summary() fetch each business json at most once, and home.json not at all
    when the page's head already started it (window.NQ_EARLY.json['../home.json'])"""
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    p.add_init_script("window.NQ_EARLY = { json: { '../home.json': Promise.resolve({ v: 1, board: {}, accounts: [] }) }, text: {} };")
    p.goto(f"{origin}/nq/lab-accounts.html")
    p.wait_for_function("document.getElementById('wall').dataset.state", timeout=30000)
    p.evaluate("async () => { await NQX.accounts.summary('./'); await NQX.accounts.summary('./'); }")
    p.wait_for_timeout(400)
    cnt = {k: sum(1 for u in seen if u.split("?")[0].endswith(k)) for k in ("/home.json", "/business/payday.json", "/business/forecast.json", "/business/accounts.json", "/nq/roi_ledger.json")}
    check("l. one fetch per json: home.json 0 (NQ_EARLY had it), payday / forecast / accounts / roi_ledger at most 1 each over mount + 2 summaries",
          cnt["/home.json"] == 0 and all(v <= 1 for k, v in cnt.items() if k != "/home.json"), cnt)
    ctx.close()


def part_m(br, origin):
    """design review 15:35: without pc_feed.js the cards read 'not reported' while Today said +$390. Now the post counts through the same
    light dayView either way: numbers on the cards, the hero's funded room, Today, all consistent; a funded account with no room never reads 'no funded account'"""
    ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
    ctx.route("**/pc_feed.js*", lambda r: r.fulfill(status=404, body=""))
    p.goto(f"{origin}/nq/lab-accounts.html?demo=1")
    p.wait_for_selector(".xa-vault", timeout=30000)
    p.wait_for_timeout(900)
    o = p.evaluate("""() => ({ pf: !!window.PC_FEED, hero: document.querySelector('.xa-hero0').textContent, today: document.querySelector('[data-k="f-today"]').textContent,
      mini: document.querySelectorAll('.xa-vault.xa-mini').length, rooms: [...document.querySelectorAll('.xa-vault [data-k="room"]')].map((e) => e.textContent) })""")
    check("m. no pc_feed.js: the 4 vaults still show their numbers (none 'not reported'), the hero $900 · 1 funded, Today +$390",
          not o["pf"] and o["mini"] == 0 and len(o["rooms"]) == 4 and "$900" in o["hero"] and "1 funded" in o["hero"].lower() and o["today"] == "+$390", o)
    ctx.close()


def part_n(br, origin):
    """lead v8: tonight's 2 new Rapid EOD 25K (rapid2 / rapid3) render from the post alone: full post and trimmed post (life.acc + glance)"""
    d = json.loads(AK.read(POST)); t = d["t"]
    full = json.loads(json.dumps(d))
    for rid in ("rapid2", "rapid3"):
        full["accounts"].append({"id": rid, "name": "Rapid EOD 25K", "plan": "Rapid EOD 25K", "kind": "eval", "source": "pc", "conn": {"present": True, "t": t},
            "eval": {"start_balance": 25000, "balance": 25000, "profit": 0, "to_target": 1500, "room": 1000, "mll": 1000, "dll": 500, "dll_used": 0, "today": 0, "status": "open"},
            "pnl": {"today": 0}, "trades": [], "days": []})
        full["mf"]["a"].append({"id": rid, "nm": "Rapid EOD 25K", "sd": "2026-11-27", "l4": "9999"})
        full["ar"][rid] = [1, 1]
    trim = json.loads(json.dumps(full)); trim.pop("accounts")
    for rid in ("rapid2", "rapid3"):
        trim["life"]["acc"][rid] = {"label": "Rapid EOD 25K", "stage": "eval", "bal": 25000}
        trim["pc"]["glance"]["bots"].append({"id": rid, "name": "Rapid EOD #" + rid[-1], "on": True, "armed": True, "day": 0, "room": 1000, "mll": 1000})
    ctx, p, errs, off = lab(br, origin)
    for name, post in (("full", full), ("trimmed", trim)):
        mount_with(p, json.dumps(post), AK.read(BIZ))
        v = {x["key"]: x for x in p.evaluate("[...document.querySelectorAll('.xa-vault')].map((v) => ({ key: v.dataset.key, t: v.innerText, nw: !!v.querySelector('.xa-new') }))")}
        ok = all(k in v and v[k]["nw"] and ("RAPID #" + k[-1]) in v[k]["t"].upper() and "$25,000" in v[k]["t"] for k in ("rapid2", "rapid3"))
        check(f"n. {name} post: Rapid #2 / #3 cards at $25,000, NEW · NO TRADES YET", ok, {k: v.get(k) for k in ("rapid2", "rapid3")})
        check(f"n. {name} post: the traded accounts are not marked NEW", not any(x["nw"] for k, x in v.items() if k not in ("rapid2", "rapid3")), [k for k, x in v.items() if x["nw"]])
        txt = p.evaluate("document.getElementById('wall').textContent")
        check(f"n. {name} post: no id / last-4 on screen", not [w for w in ("9999", "rapid2", "rapid3", "Rapid EOD #") if w in txt], txt[:160])
    check("n. no console error", not errs, errs[:3])
    ctx.close()


def part_o(br, origin):
    """v8 vault: the 7-day clock as an orbit, the money stream in the vault's gl view, the payout beacon only with the PC's own date"""
    ctx, p, errs, off = lab(br, origin)
    p.wait_for_timeout(5000)
    o = p.evaluate("""({ orb: document.querySelectorAll('.xa-orb').length, moons: document.querySelectorAll('.xa-orb .xa-om').length, now: document.querySelectorAll('.xa-onow').length,
      k7: document.querySelectorAll('[data-k="k7"]').length, beacon: document.querySelectorAll('.xa-beacon').length, eta: document.querySelectorAll('.xa-peta').length,
      flow: document.querySelectorAll('.xa-main.xa-flow').length })""")
    check("o. every 7-day clock is an orbit of 7 day-moons with today marked", o["orb"] == o["k7"] and o["orb"] > 0 and o["moons"] == 7 * o["orb"] and o["now"] == o["orb"], o)
    check("o. the payout beacon only where the PC gave a payout date (DEMO has none: 0 beacons, 0 ETA lines)", o["beacon"] == o["eta"], o)
    check("o. money flows toward the pass / payout target in the vault's own gl view (no context of its own)", o["flow"] >= 1, o)
    js = AK.read(JS)
    check("o. the beacon is drawn only inside the PC-date branch", re.search(r"if \(p\.eta\) \{[^}]*xa-beacon", js) is not None)
    check("o. no console error", not errs, errs[:3])
    ctx.close()


def part_p(br, origin):
    """qa 12-04 (live): ar = [on, armed]. Armed but not running ([0,1], or pc.running false) is never the green ARMED"""
    d = json.loads(AK.read(POST))
    d["ar"] = {k: [0, 1] for k in d.get("ar", {})} or {"lit": [0, 1], "atlas": [0, 1], "rapid": [0, 1], "b25k_2": [0, 1]}
    d.setdefault("pc", {})["running"] = False
    ctx, p, errs, off = lab(br, origin)
    mount_with(p, json.dumps(d), AK.read(BIZ))
    o = p.evaluate("""({ chip: document.querySelector('[data-k="count"]').textContent, go: document.querySelectorAll('.xa-a-go').length,
      pills: [...document.querySelectorAll('.xa-vault [data-k="armed"]')].map((x) => x.textContent), n: document.querySelectorAll('.xa-vault').length })""")
    n = o["n"]
    check("p. all bots armed but off (pc.running false, ar [0,1]): chip '0 of N on · N armed', no green ARMED anywhere, pills 'ARMED · OFF NOW'",
          o["chip"].startswith(f"0 of {n} on") and "armed" in o["chip"] and o["go"] == 0 and o["pills"] and all(x == "ARMED · OFF NOW" for x in o["pills"]), o)
    d["pc"]["running"] = True; d["ar"] = {k: [1, 1] for k in d["ar"]}
    mount_with(p, json.dumps(d), AK.read(BIZ))
    o = p.evaluate("({ go: document.querySelectorAll('.xa-vault .xa-a-go').length, idle: document.querySelectorAll('.xa-a-idle').length })")
    check("p. armed AND on ([1,1], running) = the green ARMED", o["go"] >= 1 and o["idle"] == 0, o)
    check("p. no console error", not errs, errs[:3])
    ctx.close()


def part_f(br, origin):
    ctx, p, errs, off = lab(br, origin, reduced=True)
    p.mouse.move(150, 500)
    p.wait_for_timeout(200)
    o = p.evaluate("""() => ({ tf: getComputedStyle(document.querySelector('.xa-vault')).transform, rx: document.querySelector('.xa-vault').style.getPropertyValue('--x-rx'),
      n: document.querySelectorAll('.xa-vault').length, room: document.querySelector('[data-k="f-room"]').getAttribute('aria-label') })""")
    pm = p.evaluate("[...document.querySelectorAll('.xa-main')].map((r) => [r.__nqgl ? r.__nqgl.handle.mode : 'none', getComputedStyle(r.querySelector('.xa-rsvg')).visibility])")
    check("f. reduced motion: the engine is off -> the SVG posters show (never blank)", pm and all(v == "visible" and m in ("poster", "none") for m, v in pm), pm)
    check("f. reduced motion: no tilt (flat transform), every number still there", o["tf"] in ("none", "") and not o["rx"] and o["n"] == 4 and o["room"] == "$900", o)
    ctx.close()


def main():
    part_a()
    if "--static" not in sys.argv:
        try:
            import playwright  # noqa: F401
        except ImportError:
            print("  (playwright not installed: browser parts skipped)")
            return AK.finish()
        ledger = {"v": 1, "updated": "2026-12-03", "total_usd": {"lo": 489.4, "hi": 509.4}, "accounts": []}
        srv, origin = AK.serve({"/home.json": None, "/nq/roi_ledger.json": json.dumps(ledger), **kit_overrides()})
        try:
            with AK.browser() as br:
                part_b(br, origin)
                part_c(br, origin)
                part_d(br, origin)
                part_e(br, origin)
                part_f(br, origin)
                part_g(br, origin)
                part_h(br, origin)
                part_i(br, origin)
                part_j(br, origin)
                part_k(br, origin)
                part_l(br, origin)
                part_m(br, origin)
                part_n(br, origin)
                part_o(br, origin)
                part_p(br, origin)
        finally:
            srv.shutdown()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
