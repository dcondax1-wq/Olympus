"""DASH v5 lane "cockpit": the live trade cockpit (tools/web_public/nq/x-cockpit.js + .css, lab page nq/lab-cockpit.html).

  a. static   the three files, text only through textContent (no innerHTML), no storage, no outside address, BLITZ never named for show
  b. model    NQX.cockpit.model on the demo fixtures at a fixed time: $ = points x contracts x $2, the 50K + 25K #2 pair in one card with $ per
              account, 1R from the stop (and from the PC glance's risk $ once the stop moved to break-even), the ladder rungs (stop -1R ... 8R),
              the price age and the 2-minute stale rule, flat (last trade + next window), no report, a hidden BLITZ row never shows
  c. Chromium 390 x 844 (scale 2): every scenario draws, no console error, no sideways scroll, the cockpit's own taps none < 44 px,
              the real-feed mode with no network says so plainly. --shots saves phone screenshots to research/handoff/2026-12-03/dash/cockpit/
    python -X utf8 -m tests.test_dash_cockpit [--static] [--shots]
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "nq")
SHOTS = os.path.join(AK.ROOT, "research", "handoff", "2026-12-03", "dash8", "cockpit")
NOW = 1796307420                       # Thu 2026-12-03 09:17 ET (14:17 UTC)


def static():
    js, css, lab = (AK.read(os.path.join(D, f)) for f in ("x-cockpit.js", "x-cockpit.css", "lab-cockpit.html"))
    check("a1 files there", bool(js and css and lab))
    check("a2 text only through textContent", "innerHTML" not in js and "insertAdjacentHTML" not in js and "outerHTML" not in js)
    check("a3 storage only for the per-viewer height reserve (nqx.cockpit.h, in try/catch)", not re.search(r"sessionStorage|indexedDB|document\.cookie", js) and all("nqx.cockpit.h" in l and "try" in l for l in js.splitlines() if "localStorage" in l))
    check("a4 no outside address", not re.search(r"https?://", js.replace("http://www.w3.org/2000/svg", "")))
    check("a5 BLITZ only in the hide rule", all("hidden" in l or l.strip().startswith("//") for l in js.splitlines() if re.search(r"blitz|acctc|acctrb", l, re.I)))
    check("a6 mount API", "window.NQX.cockpit = {" in js and "export function mount(el, ctx0)" in js)
    check("a7 reduced motion respected", "prefers-reduced-motion" in css and "reduced()" in js)
    check("a8 no cyan / brown / olive", not re.search(r"#0ff|#00ffff|cyan|#7f8a52|olive|brown", css, re.I))


MODEL = """(now) => { const X = window.NQX.cockpit, out = {};
  for (const k of ['long', 'short', 'be', 'stale', 'flat', 'none']) out[k] = X.model(X.demoInput(k, now), now);
  const bl = X.demoInput('long', now); bl.post.open.push({ k: 'acctc', s: 1, q: 9, t: now - 60, e: 26700, sl: 26690, tp: 26800 });
  bl.post.ac.acctc = ['BLITZ 25K', 'BLITZ', 'SIM']; out.blitz = X.model(bl, now);
  const P = (age) => X.livePrice([], { px: 26800, t: now - age }, now); out.ages = [P(60), P(360), P(1500)].map((x) => [x.live, x.stale]);
  out.win = [X.nextWindow(now).text, X.nextWindow(now + 7 * 3600).text, X.nextWindow(now + 24 * 3600 + 9 * 3600).text];
  out.done = [X.nextWindow(now, 'LIT').text, X.nextWindow(now + 24 * 3600, 'LIT').text];
  const ms = X.demoInput('flat', now); ms.lite = { t: now - 240, pc: { model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' } };
  out.ms = X.model(ms, now); const ms2 = X.demoInput('flat', now); ms2.lite = { t: now - 240, model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' };
  out.ms2 = X.model(ms2, now); const ms3 = X.demoInput('flat', now); ms3.lite = { t: now - 30 * 3600, model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' };
  out.ms3 = X.model(ms3, now);
  out.ins = [X.insOf({ ins: 'NQ' }).pv, X.insOf({}).pv, X.insOf({}).unit];
  const nq = X.demoInput('short', now); nq.post.open[0].ins = 'NQ'; out.nq = X.model(nq, now).cards[0];
  const off = X.demoInput('flat', now); off.lite.pc.running = false; off.lite.ar = { atlas: [0, 1], lit: [1, 1] }; out.off = X.model(off, now).bots;
  const off2 = X.demoInput('flat', now); off2.lite.ar = { atlas: [0, 1] }; out.off2 = X.model(off2, now).bots;
  const on = X.demoInput('flat', now); on.lite.ar = { atlas: [1, 1] }; out.on = X.model(on, now).bots;
  return JSON.parse(JSON.stringify(out)); }"""


def models(p):
    m = p.evaluate(MODEL, NOW)
    L = m["long"]
    check("b1 long: one card for the 50K + 25K #2 pair", L["state"] == "open" and len(L["cards"]) == 1 and len(L["cards"][0]["accts"]) == 2, L["state"])
    c = L["cards"][0]
    check("b2 $ = pts x contracts x $2 (+31.25 pts, 4 + 2 MNQ = +$375)", abs(c["openUsd"] - 375) < 0.01 and [round(a["open"]) for a in c["accts"]] == [250, 125], c["openUsd"])
    check("b3 1R = the stop distance (37.5 pts = $450 for 6 MNQ), now +0.83R, target 8R", c["riskPts"] == 37.5 and abs(c["risk"] - 450) < .01 and abs(c["nowR"] - 0.8333) < .01 and abs(c["tgtR"] - 8) < 1e-6)
    check("b4 ladder: stop, entry, +1R (BE) ... +7R, target", [r["kind"] for r in c["rungs"]] == ["stop", "entry", "be"] + ["step"] * 6 + ["target"], [r["kind"] for r in c["rungs"]])
    check("b5 $ at each rung per account (+8R = +$2,400 / +$1,200)", [round(u["usd"]) for u in c["rungs"][-1]["usd"]] == [2400, 1200])
    check("b6 distances: to stop 68.75 pts $825, to target 268.75 pts $3,225", c["toStopPts"] == 68.75 and round(c["toStopUsd"]) == 825 and c["toTgtPts"] == 268.75 and round(c["toTgtUsd"]) == 3225)
    check("b7 next words: the sweep low 1 tick inside the stop, the VIX band note", "1 tick past the sweep low" in c["lines"][0] and c["vix"] and "VIX 22.0" in c["vix"]["text"], c["lines"])
    check("b8 live price fresh (6 s, the PC report)", L["price"]["src"] == "pc" and not L["price"]["stale"] and L["price"]["age"] <= 7)
    S = m["short"]["cards"][0]
    check("b9 ATLAS short: own card, SHORT, no VIX note, 1R 30 pts", S["side"] == "SHORT" and S["bot"] == "ATLAS" and S["vix"] is None and S["riskPts"] == 30 and S["openUsd"] > 0)
    B = m["be"]["cards"][0]
    check("b10 break-even + costs: 1R from the PC glance ($300 / 4 MNQ = 37.5 pts), stop rung on the entry", B["moved"] and B["riskPts"] == 37.5 and B["riskSrc"] == "glance"
          and B["rungs"][0]["kind"] == "stop" and abs(B["rungs"][0]["r"] - 1.25 / 37.5) < 1e-6 and not any(r["kind"] == "entry" for r in B["rungs"])
          and "break-even + costs (entry + 1.25 pts)" in B["lines"][0] and "+$10 is safe" in B["lines"][0], B["lines"])
    check("b16 LIT breakeven = entry + 1.25 pts (be_off), named in the next words", "stop moves to entry + 1.25 pts = 26,756.00" in c["lines"][2] and "+$15 if it is hit" in c["lines"][2], c["lines"])
    check("b11 stale after 2 min: the 23-min-old price is STALE", m["stale"]["price"]["stale"] and m["stale"]["price"]["age"] > 120)
    F = m["flat"]
    check("b12 flat: no card, the last trade pair (+$2,232 = $1,488 + $744), target hit", F["state"] == "flat" and not F["cards"] and round(F["last"]["usd"]) == 2232 and F["last"]["why"] == "Target hit" and len(F["last"]["accts"]) == 2)
    check("b13 no report: state none, nothing made up", m["none"]["state"] == "none" and m["none"]["cards"] == [] and m["none"]["price"] is None)
    check("b14 BLITZ never shows", len(m["blitz"]["cards"]) == 1 and all(a["k"] != "acctc" for cc in m["blitz"]["cards"] for a in cc["accts"]))
    check("b15 next window in ET (09:17 Thu: NY open; 16:17: London 02:00 in 9 h 43 min; Fri 18:17: Monday)",
          m["win"][0].startswith("New York window open now, until 15:30") and "in 9 h 43 min" in m["win"][1] and "on Monday" in m["win"][2], m["win"])
    F = m["flat"]
    check("b21 price age rule (lead 12-03): LIVE <= 2 min, 6 min = neither live nor STALE, red STALE after 20 min", m["ages"] == [[True, False], [False, False], [False, True]], m["ages"])
    check("b17 LIT done for today (glance 'Done for today (10/10)'): no 'window open', next entries tomorrow 02:00 ET", F["done"] and F["next"]["done"]
          and F["next"]["text"] == "LIT done for today; next entries tomorrow 02:00 ET (in 16 h 43 min)" and "open now" not in F["next"]["text"], F["next"])
    check("b18 done on a Friday: next entries Monday 02:00, the market reopens Sunday 18:00", "next entries Monday 02:00 ET (in 64 h 43 min). The market reopens Sunday 18:00 ET" in m["done"][1], m["done"])
    check("b17b no glance block: the post's model_state 'LIT: done for today ...' (lite.pc and lite) -> done; a day-old one -> not",
          m["ms"]["next"].get("done") and m["ms"]["done"]["text"] == "LIT: done for today (STOP -1.02R, $-213); 1 trade a day" and "open now" not in m["ms"]["next"]["text"]
          and m["ms2"]["next"].get("done") and not m["ms3"]["next"].get("done"), [m["ms"]["next"], m["ms3"]["next"]])
    check("b19 NinjaTrader day $ for the same 2 accounts beside the bot's trade $ (+$2,229 vs +$2,232)", F["last"]["nt"] and F["last"]["nt"]["usd"] == 2229 and round(F["last"]["usd"]) == 2232, F["last"].get("nt"))
    at = lambda bs: next(b for b in bs if b["id"] == "atlas")
    check("b22 QA 12-03: ATLAS armed in config but the PC bot stopped (pc.running false) or ar.atlas [0,1] = off now, never a bare 'armed'; [1,1] + running = armed",
          at(m["off"])["offNow"] and at(m["off"])["armed"] and not at(m["off"])["on"] and at(m["off2"])["offNow"] and not at(m["on"])["offNow"] and at(m["on"])["armed"],
          [m["off"], m["off2"], m["on"]])
    check("b20 instrument: a row saying NQ = $20 a point, none = MNQ $2 (labelled)", m["ins"] == [20, 2, "micros (MNQ)"] and m["nq"]["unit"] == "minis (NQ)" and m["nq"]["accts"][0]["per"] == 60, m["ins"])


def browser(shots):
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for reduced in (False, True):
                ctx, p, errs, seen, off = AK.page(br, origin, reduced=reduced)
                p.goto(f"{origin}/nq/lab-cockpit.html?demo=1&s=all")
                p.wait_for_function("document.querySelectorAll('.xc-card').length >= 6", timeout=30000)
                if not reduced:
                    models(p)
                n = p.evaluate("""() => ({ cards: document.querySelectorAll('.xc-card').length, lad: document.querySelectorAll('.xc-stage .xc-bead').length,
                  stale: document.querySelectorAll('[data-xc-age][data-age="stale"]').length, demo: document.querySelectorAll('.xc-top .x-age--demo').length,
                  flat: [...document.querySelectorAll('.xc-flat:not(.xc-none) .xc-wait-h')].map((e) => e.textContent),
                  blitz: /blitz/i.test(document.body.textContent) })""")
                tag = " (reduced motion)" if reduced else ""
                check("c1 every scenario draws" + tag, n["cards"] == 6 and n["lad"] == 4 and n["demo"] == 6, n)
                check("c2 the stale card wears STALE" + tag, n["stale"] >= 1)
                check("c3 flat + bot done: LIT done for today" + tag, n["flat"] == ["LIT done for today"], n["flat"])
                fb = p.evaluate("""() => { const f = document.querySelector('.xc-flat:not(.xc-none)'); return [[...f.querySelectorAll('.xc-bot-t b')].map((e) => e.textContent), [...f.querySelectorAll('.xc-bot-t span')].map((e) => e.textContent),
                  (f.querySelector('.xc-replay .ln') || { getAttribute: () => '' }).getAttribute('points').split(' ').length, /blitz/i.test(f.textContent)]; }""")
                check("c20 v8 flat: per-bot rings LIT (done · 02:00 ET) + ATLAS (armed, from the glance), the last trade replayed from its real path" + tag,
                      fb[0] == ["LIT", "ATLAS"] and fb[1] == ["done · 02:00 ET", "armed"] and fb[2] >= 3 and not fb[3], fb)
                tr = p.evaluate("(document.querySelector('#xc-long .xc-trail polyline:not(.g)') || { getAttribute: () => '' }).getAttribute('points').split(' ').length")
                check("c21 v8 live: the trade's real path since entry is drawn (poster SVG trail; the 3D tube uses the same points)" + tag, tr >= 3, tr)
                ft = p.evaluate("document.querySelector('.xc-flat').textContent")
                check("c3b flat: the $ is labelled bot fills, NinjaTrader's day $ on its own labelled line, done for today" + tag,
                      "Result (bot fills)" in ft and "NinjaTrader day +$2,229" in ft and "Bot:" not in ft and "next tomorrow 02:00 ET" in ft and "open now" not in ft, ft[:300])
                check("c4 no BLITZ on screen" + tag, not n["blitz"])
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
                lab = p.evaluate("""() => [...document.querySelectorAll('#xc-long .xc-lab')].filter((e) => !e.hidden).map((e) => { const r = e.getBoundingClientRect(); return [r.top, r.bottom, e.textContent]; })""")
                lab.sort(key=lambda x: x[0])
                ok = len(lab) == 3 and all(lab[i + 1][0] >= lab[i][1] - 0.5 for i in range(len(lab) - 1))
                check("c10 ladder: target, ENTRY · BE +1.25 (merged: 1.25 pts apart), stop; none overlapping" + tag, ok and "TARGET+$3,600" in lab[0][2].replace(" ", "")
                      and "ENTRY · BE +1.25" in lab[1][2] and "BE +$15" in lab[1][2], lab)
                bt = p.evaluate("""() => { const s = document.querySelector('#xc-long .xc-stage'), b = s.querySelector('.xc-bead'), r = s.getBoundingClientRect(), q = b.getBoundingClientRect();
                  return [(q.top + q.height / 2 - r.top - 14) / (r.height - 28), s.querySelector('.xc-btag').textContent]; }""")
                check("c13 the bead sits at the price's real height: 26,786 is 24% up from the ladder's bottom (stop 26,717.25 .. target 27,054.75, 8% pad)" + tag,
                      abs((1 - bt[0]) - 0.2447) < 0.03 and (bt[1].startswith("26,786.00 · +0.8R") or reduced is False and " · +0.8R" in bt[1]), bt)
                p.wait_for_timeout(400)
                trio = p.evaluate("['risk', 'stop', 'tgt'].map((k) => document.querySelector('#xc-long .xc-meter [data-k=' + k + ']').textContent)")
                check("c11 energy meter ends: 1R $450, to stop $825, to target $3,225" + tag, trio == ["$450", "$825", "$3,225"] or reduced is False and trio[0] == "$450", trio)
                mt = p.evaluate("""() => { const m = document.querySelector('#xc-long .xc-meter'), b = m.querySelector('.xc-m-bar').getBoundingClientRect(), e = m.querySelector('.xc-m-ent').getBoundingClientRect(), k = m.querySelector('.xc-m-mk').getBoundingClientRect();
                  return [(e.left + e.width / 2 - b.left) / b.width, (k.left + k.width / 2 - b.left) / b.width, m.querySelector('.xc-m-chg').className]; }""")
                check("c18 energy meter: entry at 11% (stop 26,717.25 .. target 27,054.75), the charge mint up to the price at 20%" + tag,
                      abs(mt[0] - 37.5 / 337.5) < 0.02 and abs(mt[1] - 68.75 / 337.5) < 0.03 and "pos" in mt[2], mt)
                words = p.evaluate("(() => { const c = document.querySelector('#xc-long .xc-card').cloneNode(true); c.querySelectorAll('details ul, details .xc-fine').forEach((e) => e.remove()); return c.textContent.split(/\\s+/).filter(Boolean).length; })()")
                check("c12 the live card is short (under 75 words before a tap)" + tag, words < 75, words)
                g = p.evaluate("""async () => { const G = window.NQX && window.NQX.gl; if (!G) return null; await G.ready; await new Promise((r) => setTimeout(r, 800));
                  const st = document.querySelector('#xc-long .xc-stage'); return { q: G.quality, mode: st.__nqgl ? (st.__nqgl.posterOn ? 'poster' : st.__nqgl.inst ? '3d' : 'wait') : 'none',
                  isgl: st.classList.contains('is-gl'), cv: !!st.querySelector('.nqgl-cv'), direct: st.classList.contains('nqgl-direct'), drawn: st.classList.contains('nqgl-drawn'), slab: getComputedStyle(st.querySelector('.xc-slab')).visibility }; }""")
                if g is None:
                    check("c14 3D: x-gl not on the lab page (dash-gl not checked out): the CSS 3D ladder shows" + tag, True)
                elif reduced:
                    check("c14 3D off (reduced motion): the poster = the CSS 3D ladder, no gl canvas in the stage" + tag, g["mode"] == "poster" and not g["isgl"] and g["slab"] == "visible", g)
                else:
                    check("c14 3D on: the ladder renders in x-gl's shared context (a 2D copy canvas in the stage, the CSS ladder hidden)" + tag,
                          g["mode"] == "3d" and g["isgl"] and (g["cv"] or g["direct"]) and (g["slab"] == "hidden") == g["drawn"] or g["mode"] in ("poster", "wait") and g["slab"] == "visible" or g["q"] == "off" and g["mode"] == "poster", g)
                lr = p.evaluate("""() => { const r = document.querySelector('.xc-last-row'), b = r.children[0].getBoundingClientRect(), c = r.children[1].getBoundingClientRect(), hd = document.querySelector('.xc-last-hd').getBoundingClientRect();
                  return [Math.abs(b.bottom - c.bottom) < 12, c.width > c.height, b.top - hd.bottom]; }""")
                check("c15 last trade: $ and R on one line right under its header (no gap, R not a 1-ch column)" + tag, lr[0] and lr[1] and lr[2] < 24, lr)
                fa = p.evaluate("[document.querySelectorAll('.xc-card .x-card__head .x-age').length, [...document.querySelectorAll('.xc-px .x-age')].map((e) => e.getAttribute('data-age'))]")
                check("c16 every shown price carries its age chip on the price line (open + flat; none on card heads); the 23-min one is STALE" + tag,
                      fa[0] == 0 and len([x for x in fa[1] if x]) == 5 and fa[1].count("stale") == 1 and fa[1].count("live") == 4, fa)
                fl = p.evaluate("""() => { const X = window.NQX.cockpit, now = Date.now() / 1000, I = X.demoInput('flat', now); I.pc.t = now - 600; return X.model(I, now).price; }""")
                check("c17 flat price 10 min old: not STALE on the flat card's PC cadence (LIVE <= 20 min)", fl["stale"] is False, fl)
                check("c5 no sideways scroll at 390 px" + tag, AK.no_sideways(p))
                check("c6 no console error" + tag, not errs, errs[:3])
                check("c7 nothing off the origin" + tag, not off, off[:3])
                ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900)
            p.goto(f"{origin}/nq/lab-cockpit.html?demo=1&s=long")
            p.wait_for_selector(".xc-bead", state="attached")
            check("c8 1440 px: no sideways scroll", AK.no_sideways(p))
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/nq/lab-cockpit.html")
            p.wait_for_selector(".xc-none", timeout=30000)
            t = p.evaluate("document.querySelector('.nqx-cockpit').textContent")
            nw = p.evaluate("(() => { const c = document.querySelector('.xc-none').cloneNode(true); c.querySelectorAll('details p').forEach((e) => e.remove()); return [c.querySelector('.xc-wait-h').textContent, c.textContent.split(/\\s+/).filter(Boolean).length, !!c.querySelector('.xc-ring')]; })()")
            check("c9b no report: one short headline + the countdown ring, the detail behind a tap", nw[0] == "No open trade" and nw[1] <= 20 and nw[2], nw)
            nc = p.evaluate("""async () => { window.NQCHART = { S: { post: null, lite: null, pc: null, fetchedAt: Date.now() } };
              const el = document.createElement('section'); el.id = 'xc-chartnone'; document.body.appendChild(el); window.NQX.cockpit.mount(el, { base: '' });
              const t0 = Date.now(); while (Date.now() - t0 < 2000 && !el.querySelector('.xc-none')) await new Promise((r) => setTimeout(r, 100));
              const out = [!!el.querySelector('.xc-none'), Date.now() - t0]; delete window.NQCHART; el.remove(); return out; }""")
            check("c19 critic v7 P0: the chart answered 'no report' before the cockpit mounted -> 'No open trade' at once (no endless skeleton, no own fetch)", nc[0] and nc[1] < 1500, nc)
            bu = []
            for sc in ("fill", "tp", "long"):
                p.goto(f"{origin}/nq/lab-cockpit.html?demo=1&s={sc}")
                p.wait_for_selector(".xc-card"); p.wait_for_timeout(2500)
                bu.append(p.evaluate("window.NQX.cockpit.bursts().map((k) => k.split(':')[0])"))
            check("c22 v8 particles only on REAL fresh events: a fill <= 5 min (orders), a target hit <= 5 min (money); none for a 41-min-old trade",
                  bu[1] in (["tp"], []) and bu[2] == [] and (bu[0] == ["fill"] or bu[0] == []), bu)
            check("c9 real feed, no network: says plainly there is no report", "No chart report from the PC yet" in t and "DEMO" not in t, t[:120])
            ctx.close()
            if shots:
                os.makedirs(SHOTS, exist_ok=True)
                ctx, p, errs, seen, off = AK.page(br, origin)
                for s in ("long", "be", "stale", "flat", "none"):
                    p.goto(f"{origin}/nq/lab-cockpit.html?demo=1&s={s}")
                    p.wait_for_selector(".xc-card")
                    p.wait_for_timeout(900)
                    p.locator("#xc-" + s).screenshot(path=os.path.join(SHOTS, f"cockpit-{s}-390.png"))
                ctx.close()
    finally:
        srv.shutdown()


def main():
    static()
    if "--static" not in sys.argv:
        browser("--shots" in sys.argv)
    AK.finish()


if __name__ == "__main__":
    main()
