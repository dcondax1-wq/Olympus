"""The JARVIS HUD (night-jarvis 2026-12-13, owner: "Jarvis should look like actual Jarvis"): jarvis/hud.js + hud.css on the full JARVIS
(jarvis/index.html) and, compact, on the JARVIS tab (renaissance/more.html), with the shared answer engine jarvis/answers.js.

    python -X utf8 -m tests.test_jarvis_hud                 (about 1 min; no network: every request off the local port is aborted or mocked)
    JARVIS_SHOTS=<dir> python -X utf8 -m tests.test_jarvis_hud   also saves the screenshots (390 x 844, device scale 2)

a. static: hud.js is one ES module (mountHud + dataOf), no import, no library, no outside host, no innerHTML, no shadowBlur; it pauses when the
   page is hidden / the HUD is off screen and honours prefers-reduced-motion; hud.css: ice blue #5fd6ff / #2aa8ff on black with the gold
   #4baff1 accent, no text under 12 px; no film / comic names or logos anywhere in the HUD; Jarvis loads hud.css without blocking the first paint
   and hud.js / answers.js only by import() (not eager JS); more.html keeps fullscreen.js, the 5-tab bar, and loads the HUD + the engine.
b. browser, the full JARVIS at 390 x 844 on a FIXTURE PC report: the HUD is the first thing on the screen with its canvas drawing, the live
   numbers in its panels (Zlarior 50K $49,193 / $3,807 to pass / $1,025 room, ATLAS +$401 / $949 to the first payout, 2/3 armed, today
   +$514), the boot line, the state follows Jarvis (thinking while it answers); 0 page errors, no sideways scroll.
c. reduced motion: one still frame (the frame count does not grow), the motion flag off.
d. the JARVIS tab (more.html) at 390 x 844: the compact HUD with the same live numbers, the ask box answers through the shared engine with an
   "Open <page>" link, more.html?q=... is asked at once and the address cleaned, the tab bar still goes to Trading; 0 page errors, no sideways scroll.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests import test_jarvis_answers as TA  # noqa: E402

WEB = AK.WEB
check = AK.check
SHOTS = os.environ.get("JARVIS_SHOTS", "")
NAMES = re.compile(r"marvel|iron ?man|stark|avengers|tony|arc reactor", re.I)


def static():
    js, css = AK.read(os.path.join(WEB, "jarvis", "hud.js")), AK.read(os.path.join(WEB, "jarvis", "hud.css"))
    ix, more = AK.read(os.path.join(WEB, "jarvis", "index.html")), AK.read(os.path.join(WEB, "renaissance", "more.html"))
    hosts = sorted(set(re.findall(r"https?://[^\s\"'`)<>]+", js + css)))
    check("a. hud.js: one ES module (mountHud + dataOf), no import / library, no outside host, no innerHTML, no shadowBlur (phone speed)",
          "export function mountHud(" in js and "export function dataOf(" in js and not re.search(r"^\s*import\s", js, re.M) and "import(" not in js
          and not hosts and "innerHTML" not in js and "shadowBlur" not in js, hosts)
    check("a. hud.js: one frame loop that stops when hidden / off screen (visibilitychange + IntersectionObserver), <= 30 fps, prefers-reduced-motion = a still frame",
          "requestAnimationFrame" in js and "document.hidden" in js and "IntersectionObserver" in js and "prefers-reduced-motion" in js and "now - last >= 32" in js)
    sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", css)]
    check("a. hud.css: ice blue #5fd6ff / #2aa8ff on black, the gold #4baff1 accent, text >= 12 px, reduced motion stops the caret",
          all(c in css for c in ("#5fd6ff", "#2aa8ff", "#4baff1", "background: #000")) and sizes and min(sizes) >= 12 and "prefers-reduced-motion" in css, min(sizes) if sizes else None)
    check("a. original artwork: no film / comic names or logos in the HUD files", not NAMES.search(js + css))
    check("a. jarvis/index.html: the HUD host first on the home (room held from the first frame), hud.css not render-blocking, hud.js + answers.js by import() only",
          'id="jhudHost"' in ix and re.search(r'href="hud\.css(\?v=\w+)?" media="print"', ix) and re.search(r"import\('\./hud\.js(\?v=\w+)?'\)", ix) and re.search(r"load\('answers', '\./answers\.js(\?v=\w+)?'", ix)
          and '<script type="module" src="./hud.js' not in ix and '<script type="module" src="./answers.js' not in ix and ix.find('id="jhudHost"') < ix.find('id="hero"'))
    check("a. more.html: fullscreen.js kept, the 5-tab bar (JARVIS current), the hero's host + jarvis-home.css / .js (home wave 12-25: the rings of the film) + answers.js, ?q= read and cleaned",
          "fullscreen.js" in more and 'href="more.html" aria-current="page"' in more and 'id="jhud"' in more and "jarvis-home.css" in more
          and "jarvis-home.js" in more and "../jarvis/answers.js" in more and 'searchParams.get("q")' in more and "history.replaceState" in more)


READ = """() => { const h = document.querySelector('.jhud'); if (!h) return null; const t = (s) => [...h.querySelectorAll(s)].map((e) => e.textContent).join(' | ');
  const r = h.getBoundingClientRect(), cv = h.querySelector('canvas') || document.querySelector('#jview canvas'), card = h.closest('section'), ct = card ? card.getBoundingClientRect().top : 0;
  return { panels: t('.jhud-p') || [...document.querySelectorAll('#jfacts .jhud-p')].map((e) => [...e.children].map((c) => c.textContent).join(' ')).join(' | '), boot: t('.jhud-bt'), mid: t('.jhud-mid'), state: h.dataset.state, motion: h.dataset.motion, top: Math.round(r.top), intop: Math.round(r.top - ct), h: Math.round(r.height),
    cv: cv ? [cv.width, cv.height] : null, frames: window.__jhud ? window.__jhud.frames : -1 }; }"""


def shot(p, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        p.screenshot(path=os.path.join(SHOTS, name + ".png"))


def jarvis(br, origin):
    ctx, p, errs, off = TA.open_page(br, origin, "/jarvis/", storage={"jfx": "low"})   # the bank turns Jarvis's effects off (= a still HUD); here they are on, low
    p.wait_for_function("document.documentElement.dataset.ready === '1'", timeout=90000)
    p.wait_for_function("(() => { const p = document.querySelector('.jhud-p-z .jhud-pv'); return p && /\\$/.test(p.textContent); })()", timeout=30000)
    p.evaluate("window.scrollTo(0, 0)")
    p.wait_for_timeout(1500)
    a = p.evaluate(READ)
    p.wait_for_timeout(1000)
    b = p.evaluate(READ)
    check("b. jarvis: the HUD is the first thing on the screen (top <= 140 px, >= 420 px tall), its canvas drawn at the phone's scale, frames running",
          a and a["top"] <= 140 and a["h"] >= 420 and a["cv"] and a["cv"][0] >= 600 and b["frames"] > a["frames"] and a["motion"] == "on", a)
    need = [r"\$49,19\d", r"\$3,807 to pass", r"\$1,025 room", r"\+\$401", r"\$949 to 1st payout", r"2/3 armed", r"\+\$514"]
    check("b. jarvis: the live numbers on the HUD (Zlarior 50K balance / to pass / room, ATLAS +$401 / $949 to the first payout, 2/3 armed, today +$514)",
          all(re.search(x, a["panels"]) for x in need), [x for x in need if not re.search(x, a["panels"])] + [a["panels"]])
    check("b. jarvis: the boot line (Good ... All systems online.) and the NQ price in the middle", re.search(r"^Good (morning|afternoon|evening)\. All systems online\.$", a["boot"]) and "26,261" in a["mid"], a)
    shot(p, "hud_idle")
    p.evaluate("() => { window.__hudStates = []; const h = document.querySelector('.jhud'); new MutationObserver(() => window.__hudStates.push(h.dataset.state)).observe(h, { attributes: true, attributeFilter: ['data-state'] }); }")
    ans = TA.ask_jarvis(p, "how much room does ATLAS have")
    states = p.evaluate("window.__hudStates")
    check("b. jarvis: the HUD follows Jarvis's state (thinking while it answers), the answer carries an Open link",
          "thinking" in states and re.search(r"\$1,401", ans["text"]) and any("renaissance/mffu.html" in h for h in ans["links"]), [states, ans])
    p.evaluate("window.scrollTo(0, 0)")
    p.evaluate("() => { window.__jhud.setState('listening'); let k = 0; window.__lv = setInterval(() => window.__jhud.setLevel(0.45 + 0.5 * Math.abs(Math.sin(k++ / 2))), 90); }")
    p.wait_for_timeout(700)
    lst = p.evaluate(READ)
    check("b. jarvis: listening = the waveform ring live (state listening, LISTENING in the middle)", lst["state"] == "listening" and "LISTENING" in lst["mid"], lst)
    shot(p, "hud_listening")
    p.evaluate("() => { clearInterval(window.__lv); window.__jhud.setState('idle'); }")
    for i, q in enumerate(("how are my accounts", "how many hot leads do I have", "what's on today")):
        r = TA.ask_jarvis(p, q)
        check(f"b. jarvis: '{q}' answered with an Open link", r["text"] and r["links"], r)
        if SHOTS:
            p.evaluate("(() => { const m = [...document.querySelectorAll('#talk .msg.j')].pop(); if (m) m.scrollIntoView({ block: 'center' }); })()")
            p.wait_for_timeout(300)
            shot(p, f"answer_jarvis_{i + 1}")
    pe = [e for e in errs if "Failed to load" not in e]
    check("b. jarvis: 0 page errors, no sideways scroll", not pe and AK.no_sideways(p), pe[:3])
    ctx.close()


def reduced(br, origin):
    st = dict(TA.STORAGE)
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion="reduce")
    ctx.add_init_script("".join("try { localStorage.setItem(%r, %r); } catch (e) {}" % (k, v) for k, v in st.items()))
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else (r.fulfill(status=200, content_type="application/json", body=TA.ndjson(TA.lite())) if TA.TOPIC in r.request.url else r.abort()))
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.clock.install(time=TA.NOW)
    p.goto(origin + "/renaissance/more.html", wait_until="load")
    p.wait_for_function("(() => { const p = document.querySelector('#jfacts [data-k=z] .jhud-pv'); return p && /\\$/.test(p.textContent); })()", timeout=30000)
    p.wait_for_timeout(500)
    a = p.evaluate(READ)
    for _ in range(4):                                  # a fact that arrives late on a busy computer draws the still picture once more; a film would never pass this
        p.wait_for_timeout(1500)
        b, was = p.evaluate(READ), a
        if b["frames"] == was["frames"]:
            break
        print("   still picture drawn again:", was["frames"], "->", b["frames"])
        a = b
    check("c. reduced motion: the HUD holds still (motion off, no new frames in 1.5 s), the boot line shown whole at once",
          a["motion"] == "off" and b["frames"] == a["frames"] and (a["boot"].endswith("All systems online.") or (a["boot"].endswith(".") and b["boot"] == a["boot"])), [a, b])   # 12-26: when something matters today the watch's line stands there
    check("c. reduced motion: 0 page errors", not errs, errs[:3])
    ctx.close()


def more(br, origin):
    ctx, p, errs, off = TA.open_page(br, origin, "/renaissance/more.html")
    p.wait_for_function("document.getElementById('ans').dataset.ready === '1'", timeout=30000)
    p.wait_for_function("(() => { const p = document.querySelector('#jfacts [data-k=z] .jhud-pv'); return p && /\\$/.test(p.textContent); })()", timeout=30000)
    p.wait_for_timeout(1200)
    p.evaluate("() => { document.getElementById('factsBox').open = true; }")   # 12-25: the numbers live in the "Right now" fold: open it, then the same check on what he sees
    p.wait_for_timeout(300)
    seen = p.evaluate("() => { const f = document.getElementById('jfacts'); return [Math.round(f.getBoundingClientRect().height), f.innerText.replace(/\\s+/g, ' ')]; }")
    a = p.evaluate(READ)
    need = [r"\$49,19\d", r"\$3,807 to pass", r"\+\$401", r"\$949 to 1st payout", r"2/3 armed"]
    check("d. more.html: the compact HUD at the top of the JARVIS card with the live numbers, canvas drawing",
          a and a["intop"] <= 40 and a["top"] <= 230 and a["cv"] and all(re.search(x, a["panels"]) for x in need) and a["frames"] > 0
          and seen[0] > 80 and all(re.search(x, seen[1], re.I) for x in need), (a, seen))
    p.evaluate("() => { document.getElementById('factsBox').open = false; scrollTo(0, 0); }")
    box = p.evaluate("(() => { const i = document.getElementById('q').getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); return [Math.round(i.bottom), Math.round(t.top)]; })()")
    check("d. more.html: the ask box is on the first screen, above the tab bar (390 x 844)", box[0] < box[1], box)
    shot(p, "more_idle")
    r = TA.ask_more(p, "how far is ATLAS from its first payout")
    check("d. more.html: the ask box answers through the shared engine ($949) with an Open link to the MFFU center",
          "$949" in r["text"] and any("renaissance/mffu.html" in h for h in r["links"]), r)
    p.evaluate("window.scrollTo(0, document.getElementById('ans').getBoundingClientRect().top + scrollY - 260)")
    shot(p, "answer_more_payout")
    pe = [e for e in errs if "Failed to load" not in e]
    check("d. more.html: 0 page errors, no sideways scroll, every tap target >= 44 px in the JARVIS card",
          not pe and AK.no_sideways(p) and not [x for x in AK.taps(p) if "jv" in x or "jlink" in x or "sugg" in x], [pe[:3], AK.taps(p)])
    p.click('.tabbar a[href="trading.html"]')
    p.wait_for_url(re.compile(r"/renaissance/trading\.html"), timeout=15000)
    check("d. more.html: the tab bar still works (Trading opens)", "/renaissance/trading.html" in p.url, p.url)
    ctx.close()
    # ?q= from the Agency tab's AI Assistant box: asked at once, the address cleaned
    ctx, p, errs, off = TA.open_page(br, origin, "/renaissance/more.html?q=how%20many%20hot%20leads")
    p.wait_for_function("+(document.getElementById('ans').dataset.n || 0) >= 1", timeout=30000)
    r = p.evaluate("({ q: document.getElementById('ansq').textContent, a: document.getElementById('ansa').textContent, url: location.href, links: [...document.querySelectorAll('#ansLinks a')].map((a) => a.href) })")
    check("d. more.html?q=...: asked at once (the question over the answer, the answer: 82 hot leads, Open Leads), the address cleaned",
          r["q"] == "how many hot leads" and re.search(r"\b82\b", r["a"]) and "?q=" not in r["url"] and r["url"].endswith("/renaissance/more.html") and any("agency/leads/" in h for h in r["links"]), r)
    p.evaluate("window.scrollTo(0, document.getElementById('ans').getBoundingClientRect().top + scrollY - 260)")
    shot(p, "answer_more_leads")
    check("d. more.html?q=...: 0 page errors", not [e for e in errs if "Failed to load" not in e], errs[:3])
    ctx.close()


def main():
    static()
    srv, origin = TA.serve()
    try:
        with AK.browser() as br:
            jarvis(br, origin)
            reduced(br, origin)
            more(br, origin)
    finally:
        srv.shutdown()
    AK.finish()


if __name__ == "__main__":
    main()
