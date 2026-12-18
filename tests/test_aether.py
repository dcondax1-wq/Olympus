"""AETHER (2026-12-14): the visual contract and the live behaviour of tools/web_public/aether/.

    python -X utf8 -m tests.test_aether          (about 40 s; no network)

a. static: the three approved baselines are byte-identical to the AETHER package (tests/fixtures/aether/SHA256SUMS.txt); aether.css
   starts with the reference CSS unchanged; the app has no owner name, no secrets, no outside address except the claude.ai hand-off.
b. pixel parity (the package's protocol): 393x852 CSS px, DPR 1, reduced motion, fixture mode -> screenshot vs baseline, a pixel
   "differs" when a channel is off by more than 0.2 (51/255); at most 1% may differ (maxDiffPixelRatio 0.01). Side-by-side + diff
   images land in tests/out/aether/ (not committed).
c. live mode on fixture data (the bots suite's PC post): 375/390/393/402/430 px and desktop: no sideways scroll, no overlap between the
   core, transcript, controls and the nav, 0 page errors, 0 outside requests; real numbers on screen, never the demo texts.
d. the free brain: data questions answer from the records with sources; an open question hands off to claude.ai with the data attached;
   Machine shows telemetry from the PC post (unknown stays unknown); the fixture never shows live data.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

APP = os.path.join(AK.WEB, "aether")
FIX = os.path.join(AK.ROOT, "tests", "fixtures", "aether")
OUT = os.path.join(AK.ROOT, "tests", "out", "aether")
check = AK.check
DEMO = re.compile(r"Illustrative interaction preview|DESIGN REFERENCE|DEMO ONLY|illustrative department node|Concept only")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def static():
    sums = {}
    for line in AK.read(os.path.join(FIX, "SHA256SUMS.txt")).splitlines():
        h, n = line.split()
        sums[n.lstrip("*")] = h
    check("a. the three baselines are the package's bytes (SHA256SUMS)", len(sums) == 3 and all(sha(os.path.join(FIX, n)) == h for n, h in sums.items()), str(sums))
    css = AK.read(os.path.join(APP, "aether.css"))
    ref = css.split("/* ---- AETHER additions", 1)[0].strip()
    check("a. aether.css starts with the reference CSS unchanged", hashlib.sha256(ref.encode()).hexdigest() == AK.read(os.path.join(FIX, "REF_CSS.sha256")).strip())
    src = "".join(AK.read(os.path.join(APP, f)) for f in os.listdir(APP) if f.endswith((".js", ".html", ".css")))
    check("a. no owner name, no key, no outside address but the claude.ai hand-off", not re.search(r"Demetri|sk-ant|api[_-]?key|Bearer ", src, re.I)
          and set(re.findall(r"https?://[a-z0-9.-]+", src)) <= {"https://claude.ai", "http://www.w3.org"}, str(set(re.findall(r"https?://[a-z0-9.-]+", src))))
    check("a. AETHER never places trades or changes risk (no order or arm calls in its code)", not re.search(r"place_?order|/arm\b|live_model|fetch\([^)]*(order|arm)", src, re.I))


def parity(br, origin):
    from PIL import Image
    import numpy as np
    os.makedirs(OUT, exist_ok=True)
    for name, q in (("core-speaking", "?fixture=speaking"), ("core-listening", "?fixture=listening"), ("cortex", "?fixture=speaking&tab=cortex")):
        ctx = br.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=1, reduced_motion="reduce")
        p = ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
        p.goto(f"{origin}/aether/{q}", wait_until="load")
        p.wait_for_timeout(400)
        shot = os.path.join(OUT, f"{name}-actual.png")
        p.screenshot(path=shot)
        ctx.close()
        a = np.asarray(Image.open(shot).convert("RGB"), dtype=np.int16)
        b = np.asarray(Image.open(os.path.join(FIX, f"{name}-393x852.png")).convert("RGB"), dtype=np.int16)
        bad = np.abs(a - b).max(axis=2) > 51
        diff = Image.fromarray(np.where(bad[..., None], [255, 40, 90], (a * 0.25).astype(np.int16)).astype(np.uint8))
        side = Image.new("RGB", (393 * 3 + 16, 852), (40, 40, 40))
        side.paste(Image.fromarray(b.astype(np.uint8)), (0, 0)); side.paste(Image.fromarray(a.astype(np.uint8)), (401, 0)); side.paste(diff, (802, 0))
        side.save(os.path.join(OUT, f"{name}-side-by-side.png"))
        check(f"b. {name}: {bad.mean() * 100:.2f}% of pixels differ (limit 1%), 0 errors", bad.mean() <= 0.01 and not errs, f"{bad.mean():.4f} {errs[:2]}")


def live(br, origin, feed):
    from tests.test_ascend_bots import TOPIC
    BOX = """() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return b.height ? b : null; };
      const order = ['.core', '#state', '#transcript', '.segments', '.controls', '.nav'].map(r).filter(Boolean), bad = [];
      for (let i = 1; i < order.length; i++) if (order[i].top < order[i - 1].bottom - 0.5) bad.push(i);
      return bad; }"""
    for w, h in ((375, 667), (390, 844), (393, 852), (402, 874), (430, 932), (1280, 900)):
        ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={TOPIC: feed})
        p.goto(f"{origin}/aether/", wait_until="load")
        p.wait_for_function("window.AETHER && window.AETHER.model && window.AETHER.model.pc && window.AETHER.model.pc.heardT", timeout=30000, polling=200)
        p.wait_for_timeout(300)
        txt = p.evaluate("document.body.innerText")
        check(f"c. {w}x{h}: no sideways scroll, no overlap, 0 errors, 0 outside requests", AK.no_sideways(p) and p.evaluate(BOX) == [] and not errs and not off, f"{errs[:2]} {off[:2]} {p.evaluate(BOX)}")
        check(f"c. {w}x{h}: live text, never the demo labels", not DEMO.search(txt) and "PREVIEW · READ-ONLY" in txt, txt[:200])
        if w == 390:
            brain(p)
        ctx.close()


def brain(p):
    def ask(q):
        p.evaluate("(q) => window.AETHER.ask(q)", q)
        p.wait_for_timeout(250)
        return p.evaluate("[document.getElementById('state').textContent, document.getElementById('transcript').textContent, (document.getElementById('src') || {}).textContent || '', [...document.querySelectorAll('#src a')].map((a) => a.href)]")
    st, t, s, _ = ask("How far is ATLAS from its first payout?")
    check("d. payout question: answered from the records ($777 shown, $1,350 line, $573 away), with sources", st == "From your records" and "$777" in t and "$1,350" in t and "$573" in t and "PC report" in s, t)
    st, t, s, _ = ask("what needs my attention today")
    check("d. attention question: a numbered list from the records", st == "From your records" and t.startswith("1. "), t)
    st, t, s, links = ask("Should I buy a second prop account this month?")
    q = unquote(links[0]) if links else ""
    check("d. an open question goes to Claude (claude.ai/new) with the question and the live data attached", st == "This one needs Claude" and q.startswith("https://claude.ai/new?q=")
          and "Should I buy a second prop account" in q and "ATLAS" in q and "$777" in q, q[:160])
    p.click("[data-tab=machine]")
    m = p.evaluate("document.getElementById('machines').innerText")
    check("d. Machine: telemetry from the PC post (bot running, bars fresh), unconnected parts say so", "Bot running" in m and "Bars fresh" in m and "Not connected" in m, m)
    p.click("[data-tab=cortex]")
    p.click("#graph [aria-label=Trading]")
    c = p.evaluate("document.getElementById('cxRecords').innerText + ' | ' + document.getElementById('graphnote').textContent")
    check("d. Cortex: tapping Trading lists real account records with their source", "ATLAS" in c and "source: PC report" in c, c[:200])
    p.click("[data-tab=memory]")
    mm = p.evaluate("document.getElementById('memory').innerText")
    check("d. Memory: the questions asked are kept on this phone and can be forgotten", "Should I buy a second prop account" in mm and "Forget my history" in mm, mm[:200])
    K = [{"d": "docs/ACCOUNT_RULES.md", "h": "Payouts", "x": "First payout at MFFU's minimum: $250 at $1,350 on a 25K."},
         {"d": "STATE.md", "h": "Live", "x": "LIT trades the Builder 50K."}]
    r = p.evaluate("async (K) => { const b = await import(new URL('brain.js?v=a3', location.href).href); return [b.searchKnow('when is the first payout on my 25K', K), b.readKnow('ACCOUNT_RULES', 'pay', K), b.searchKnow('zzz', K)]; }", K)
    check("d. docs search (Claude-app build): the payout question finds the payout rule, read_olympus_doc returns it, nonsense finds nothing",
          r[0] and r[0][0]["doc"] == "docs/ACCOUNT_RULES.md" and "$1,350" in r[1] and r[2] == [], str(r)[:200])


def docs_pack():
    """the docs AETHER carries into the Claude app: privacy-masked, nothing private, under the cap"""
    sys.path.insert(0, AK.ROOT)
    from tools import aether_artifact as A, site_privacy as sp
    know, left_out = A.knowledge()
    text = " ".join(k["x"] for k in know).lower()
    vals = [v for _, v in sp.canaries(git=True)]
    vals += [v.split("@")[0] for v in vals if "@" in v and len(v.split("@")[0]) >= 6]
    check("e. docs pack: 100+ docs, under 1.4 MB, the coders' manual left out", len({k["d"] for k in know}) >= 100 and len(text) <= A.KNOW_CAP
          and not any(k["d"] == "docs/CLAUDE_REFERENCE.md" for k in know), f"{len(know)} sections")
    check("e. docs pack: no owner name, email or handle (git canaries + the email user part), no private file",
          not any(v and len(v) >= 4 and v.lower() in text for v in vals) and not any(sp.private_file(k["d"]) for k in know), f"left out {left_out}")


def fixture_never_live(br, origin, feed):
    from tests.test_ascend_bots import TOPIC
    ctx, p, errs, seen, off = AK.page(br, origin, w=393, h=852, mock={TOPIC: feed})
    p.goto(f"{origin}/aether/?fixture=listening", wait_until="load")
    p.wait_for_timeout(800)
    txt = p.evaluate("document.body.innerText")
    check("d. fixture mode: labelled demo, no live data loaded or shown", "DEMO ONLY" in txt and "$777" not in txt and not any("home.json" in u or "truth.json" in u for u in seen), txt[:120])
    ctx.close()


def main():
    from tests.test_ascend_bots import fixtures, ndjson
    static()
    docs_pack()
    now = int(time.time()) - 60
    lite, trades, review, news, money, replay = fixtures(now)
    srv, origin = AK.serve(overrides={"/money/truth.json": json.dumps(money), "/nq/news_week.json": json.dumps(news), "/home.json": json.dumps({"v": 1})})   # home.json is built at publish; the PC post fills it
    try:
        with AK.browser() as br:
            parity(br, origin)
            live(br, origin, ndjson(lite))
            fixture_never_live(br, origin, ndjson(lite))
    finally:
        srv.shutdown()
    AK.finish()


if __name__ == "__main__":
    main()
