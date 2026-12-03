"""DASH v7 lane FEATURES: the money widgets (nq/x-features.js / .css, lab nq/lab-features.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_features

  a. static: x-features.js <= 80 KB, no WebGL context of its own, text only (no innerHTML), NQX.features.mount, HIDE (BLITZ) filter,
     account numbers imported from the Accounts lane (x-accounts.js?v=10, no forked maths)
  b. 390 @2x ?demo=1: 4 holo cards (radar, payout, shield, streak), each with an age line, labelled DEMO; no console error, no sideways scroll,
     no long draw (> 120 ms) from our code
  c. the REAL 11-27 post + a BLITZ row + the served brief.json / trades.json: radar levels = brief bots[lit].watch with |level - price| pts and
     x $2/MNQ; payout $ and room $ = NQX.accounts.build() of the SAME feed (one number, one place); risk per trade = the last live trade's
     risk (trades.json) capped at 40% of the room; the hands-off score from lite.pc.remote.handsoff; no BLITZ / last-4 / PC names
  d. reduced motion: no running animation
Screenshots: research/handoff/2026-12-03/dash7/features/ (FEATURES_SHOTS=0 skips).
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
JS, CSS = os.path.join(NQ, "x-features.js"), os.path.join(NQ, "x-features.css")
POST = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")
BIZ = os.path.join(ROOT, "tools", "web_public", "business", "accounts.json")
BRIEF = os.path.join(NQ, "brief.json")
TRADES = os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash7", "features")


def shot(p, name):
    if os.environ.get("FEATURES_SHOTS") == "0":
        return
    os.makedirs(SHOTS, exist_ok=True)
    p.screenshot(path=os.path.join(SHOTS, name + ".png"), full_page=True)


def part_a():
    js, css = AK.read(JS), AK.read(CSS)
    check("a. x-features.js <= 80 KB, .css <= 24 KB", len(js.encode()) <= 80 * 1024 and len(css.encode()) <= 24 * 1024, (len(js), len(css)))
    check("a. no WebGL context of its own, no innerHTML, no storage, no outside URL",
          "getContext" not in js and "innerHTML" not in js and "localStorage" not in js and not re.search(r"https?://(?!www.w3.org/2000/svg)", js))
    check("a. NQX.features.mount + names, BLITZ filter, Accounts' build imported", "window.NQX.features" in js and "HIDE = /blitz" in js
          and "x-accounts.js" in js and "XA.build(" in js and "NQX.accounts" in js)
    check("a. reduced motion turns the motion off", "prefers-reduced-motion: reduce" in css)


KIT = {}


def new_page(br, origin, reduced=False):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                         reduced_motion="reduce" if reduced else "no-preference")
    off = []
    def route(r):
        u = r.request.url
        path = u[len(origin):].split("?")[0] if u.startswith(origin) else ""
        if path in KIT:     # design's v7 kit with its real type
            return r.fulfill(status=200, body=KIT[path], content_type="text/css" if path.endswith(".css") else "application/javascript")
        if u.startswith(origin):
            return r.continue_()
        if not AK.is_status_feed(u):     # the public PC status topic: sanctioned, still aborted
            off.append(u)
        r.abort()
    ctx.route("**/*", route)
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.on("console", lambda m: errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
    return ctx, p, errs, off


def drawn(p):
    p.wait_for_function("document.querySelectorAll('.xf-card').length === 4 && !document.querySelector('.xf-body .xf-empty[data-x]') "
                        "&& [...document.querySelectorAll('.xf-body')].every((b) => !/Loading/.test(b.textContent))", timeout=60000)
    p.wait_for_timeout(1200)
    p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")


def part_b(br, origin):
    ctx, p, errs, off = new_page(br, origin)
    p.goto(f"{origin}/nq/lab-features.html?demo=1")
    drawn(p)
    cards = p.evaluate("[...document.querySelectorAll('.xf-card')].map((c) => ({ n: c.dataset.xf, age: (c.querySelector('.x-age') || c.querySelector('.xf-age')).textContent, demo: !!c.querySelector('.xf-demo, .x-age--demo'), ms: +c.dataset.ms }))")
    check("b. 4 cards in order radar / payout / shield / streak, each with an age, each DEMO", [c["n"] for c in cards] == ["radar", "payout", "shield", "streak"]
          and all(c["age"] and c["age"] not in ("—", "no data") for c in cards) and all(c["demo"] for c in cards), cards)
    check("b. no draw over 120 ms", max(c["ms"] for c in cards) < 120, [c["ms"] for c in cards])
    txt = p.evaluate("document.getElementById('xf').innerText")
    check("b. demo numbers: shield 50K room $1,860, risk $744 (40%), payout $1,760 to pass; ATLAS 1st payout $250", "$1,860" in txt and "$744" in txt and "$1,760" in txt and "$250" in txt, txt[:300])
    check("b. no sideways scroll, no console error, nothing off the site", AK.no_sideways(p) and not errs and not off, (errs[:3], off[:3]))
    shot(p, "v7-features-demo-390")
    ctx.close()


def part_c(br, origin):
    post = json.loads(AK.read(POST))
    post.setdefault("pc", {})["remote"] = {"handsoff": {"week": "2026-11-23", "score": 75, "lost": 25, "n": 2, "usd": -120.0, "verdict": "Two step-ins",
                                                         "events": [{"when": "Mon 10:02 ET", "label": "Bot stopped by hand", "points": 10, "note": ""},
                                                                    {"when": "Tue 11:40 ET", "label": "Trade closed by hand", "points": 15, "note": ""}]}}
    biz = json.loads(AK.read(BIZ))
    biz["accounts"].append({"key": "blitz", "pc": ["acctc", "acctrb1"], "name": "BLITZ", "plan": "MFFU Builder 25K", "stage": "eval", "status": "live"})
    brief, trades = json.loads(AK.read(BRIEF)), json.loads(AK.read(TRADES))
    ctx, p, errs, off = new_page(br, origin)
    p.goto(f"{origin}/nq/lab-features.html?w=none")
    p.wait_for_function("window.NQX && window.NQX.features && window.NQX.accounts", timeout=60000)
    res = p.evaluate("""async ([post, biz, brief, trades]) => {
        const src = { lite: post, home: {}, biz, payday: null, forecast: null, ledger: null };
        const host = document.getElementById('xf'); host.textContent = '';
        window.__xf = NQX.features.mount(host, 'all', { src, brief, trades });
        await new Promise((r) => host.addEventListener('xf:drawn', r, { once: true }));
        await new Promise((r) => setTimeout(r, 700));      // the numbers decode in (300 ms)
        const acc = await NQX.accounts.load('./', src), t = Date.now() / 1000, W = NQX.accounts.build(acc, t), M = NQX.features.model({ acc, brief, trades }, t);
        return { M, tiles: W.tiles.map((x) => ({ key: x.key, big: x.ring.big, room: x.room.usd, funded: x.funded })), text: host.innerText,
                 pay: [...host.querySelectorAll('.xf-pay')].map((e) => ({ key: e.dataset.key, big: e.querySelector('.xf-pay-acc').textContent })) }; }""",
                     [post, biz, brief, trades])
    M, T = res["M"], {x["key"]: x for x in res["tiles"]}
    lit = next(b for b in brief["bots"] if b["id"] == "lit")
    price = M["radar"]["price"]["px"]
    want = sorted(({"name": w["name"], "dist": abs(w["price"] - price)} for w in lit["watch"]), key=lambda x: x["dist"])
    got = M["radar"]["levels"]
    check("c. radar = brief bots[lit].watch, |level - price| pts, x $2 per MNQ", [g["name"] for g in got] == [w["name"] for w in want]
          and all(abs(g["dist"] - w["dist"]) < 1e-6 and abs(g["usd"] - 2 * w["dist"]) < 1e-6 for g, w in zip(got, want)), (got[:2], want[:2]))
    check("c. radar price: the post is old -> the brief's last close", price == brief["market"]["last"], price)
    check("c. payout $ = the Accounts wall's ring (one number, one place)", all(r["big"].startswith(T[r["key"]]["big"] if T[r["key"]]["big"] != "-" else "—")
                                                                               or "can be asked" in r["big"] for r in res["pay"]) and len(res["pay"]) == len(T), (res["pay"], T))
    sh = {x["key"]: x for x in M["shield"]}
    check("c. shield room = the Accounts wall's room", all(sh[k]["room"] == T[k]["room"] for k in T), {k: (sh[k]["room"], T[k]["room"]) for k in T})
    for k in ("zlarior", "fresh25"):
        if k in sh and T[k]["room"] is not None and not T[k]["funded"]:
            mx = round(0.4 * T[k]["room"])
            dl = sh[k]["dayLeft"]
            if dl is not None and dl > 0:
                mx = min(mx, round(dl))
            check(f"c. {k}: max risk = 40% of room (<= daily loss left), losers at max = floor(room / max) (worst case leads)",
                  sh[k]["max"] == mx and sh[k]["worst"] == int(T[k]["room"] // mx), (sh[k]["max"], sh[k]["worst"], mx))
    check("c. ATLAS funded / Rapid: no published sizing rule -> no worst case ('—')", all(sh[k]["max"] is None for k in ("atlas", "rapid1") if k in sh))
    newest = sorted((x for x in post["board"]["trades"] if x["acct"] == "atlas" and x["src"] != "paper" and abs(x.get("r") or 0) >= 0.3), key=lambda x: x["exit_t"])[-1]
    check("c. last real trade: the PC post's newest (|usd / R|) before the older trades.json", sh["atlas"]["last"] and sh["atlas"]["last"]["src"] == "PC post"
          and sh["atlas"]["last"]["usd"] == round(abs(newest["usd"] / newest["r"])), (sh["atlas"]["last"], newest))
    check("c. payout: Accounts' $ shown once, tagged 'from Accounts'", res["text"].count("from Accounts") == len(T) and all(r["big"] for r in res["pay"]), res["text"][:200])
    st = M["streak"]
    check("c. hands-off score 75, 2 step-ins, from the PC post", st["score"] == 75 and len(st["events"]) == 2 and st["clean"] is False, st)
    leaks = [w for w in ("BLITZ", "Blitz", "acctc", "acctrb", "Zlarior", "mffu50k_eval", "b25k_2") if w in res["text"]]
    leaks += [r.get("l4") for r in post.get("mf", {}).get("a", []) if r.get("l4") and r.get("l4") in res["text"]]
    leaks += [d for d in re.findall(r"\b\d{4}\b", res["text"]) if any(d == str(a.get("a4")) for a in trades.get("accts", {}).values())]
    check("c. no BLITZ, no last-4, no PC names", not leaks, leaks)
    check("c. no console error, nothing off the site", not errs and not off, (errs[:3], off[:3]))
    shot(p, "v7-features-real-390")
    ctx.close()


def part_f(br, origin):
    ctx, p, errs, off = new_page(br, origin)
    p.goto(f"{origin}/nq/lab-features.html?w=none")
    p.wait_for_function("window.NQX && window.NQX.features", timeout=60000)
    R = p.evaluate("""([b]) => NQX.features.radar(b, { model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day | ATLAS: flat' }, Date.UTC(2026, 11, 3, 16, 0) / 1000)""",
                   [json.loads(AK.read(BRIEF))])
    check("f. radar: PC model_state 'LIT: done for today' -> no open window, 'LIT done today · next 02:00 ET'",
          not R["win"]["open"] and R["win"]["text"].startswith("LIT done today · next 02:00 ET") and "STOP -1.02R" in R["done"], R["win"])
    T = p.evaluate("""async ([b]) => { const host = document.getElementById('xf'); host.textContent = ''; const d = document.createElement('div'); host.appendChild(d);
        NQX.features.mount(d, 'radar-tile', { src: { lite: { model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day', t: Date.now() / 1000 }, home: {}, biz: null, payday: null, forecast: null, ledger: null }, brief: b, trades: null });
        await new Promise((r) => d.addEventListener('xf:drawn', r, { once: true })); await new Promise((r) => setTimeout(r, 900));
        return { v: d.querySelector('.xf-v').textContent, l: d.querySelector('.xf-l').textContent, done: !!d.querySelector('.xf-done') }; }""", [json.loads(AK.read(BRIEF))])
    check("f. Command tile: LIT done today -> 'LIT done · next …', dimmed (qa)", T["v"] == "LIT done" and T["l"].startswith("next") and T["done"], T)
    ctx.close()


def part_g(br, origin):
    """v8: tonight (a Rapid #2 row in the post -> found, steps from the post), payout countdowns (funded only, Accounts' $), next action"""
    post = json.loads(AK.read(POST))
    t = post["t"]
    post["accounts"].append({"id": "rapid2", "plan": "Rapid EOD 25K", "kind": "eval", "source": "pc", "live": True, "src": "nt",
                             "conn": {"present": True, "t": t, "running": True, "connected": True},
                             "eval": {"start_balance": 25000, "balance": 25000, "room": 1000, "mll": 1000, "to_target": 1500, "target_balance": 26500,
                                      "today": 0, "dll": 500, "dll_used": 0, "status": "open"}})
    biz, brief, trades = json.loads(AK.read(BIZ)), json.loads(AK.read(BRIEF)), json.loads(AK.read(TRADES))
    ctx, p, errs, off = new_page(br, origin)
    p.goto(f"{origin}/nq/lab-features.html?w=none")
    p.wait_for_function("window.NQX && window.NQX.features && window.NQX.accounts", timeout=60000)
    r = p.evaluate("""async ([post, biz, brief, trades]) => { const host = document.getElementById('xf'); host.textContent = '';
        const src = { lite: post, home: {}, biz, payday: null, forecast: null, ledger: null };
        NQX.features.mount(host, 'v8', { src, brief, trades });
        await new Promise((r) => host.addEventListener('xf:drawn', r, { once: true })); await new Promise((r) => setTimeout(r, 1500));
        const acc = await NQX.accounts.load('./', src), t = Date.now() / 1000, W = NQX.accounts.build(acc, t), M = NQX.features.model({ acc, brief, trades }, t);
        return { M, cards: [...host.querySelectorAll('.xf-card')].map((c) => c.dataset.xf), text: host.innerText,
                 funded: W.tiles.filter((x) => x.funded).map((x) => ({ key: x.key, big: x.ring.big })) }; }""", [post, biz, brief, trades])
    M = r["M"]
    check("g. v8 cards next / tonight / payouts", r["cards"] == ["next", "tonight", "payouts"], r["cards"])
    s2 = {x["key"]: x for x in M["tonight"]["slots"]}
    check("g. tonight: Rapid #2 found from the post (added + numbers ticked, arm '?' while the post has no armed state), Rapid #3 not yet",
          s2["rapid2"]["found"] and [st["done"] for st in s2["rapid2"]["steps"]] == [True, True, None, True, False] and not s2["rapid3"]["found"], s2)
    check("g. payout countdowns = funded only, $ = Accounts' ring", [x["key"] for x in M["payouts"]] == [x["key"] for x in r["funded"]]
          and all(("$" + format(x["left"], ",")) == f["big"] for x, f in zip(M["payouts"], r["funded"]) if x["left"]), (M["payouts"], r["funded"]))
    n = M["next"]
    check("g. next $: no payout ready, nothing OFF -> the funded account nearest its request (ATLAS: $ to go + the $250 request)",
          n["kind"] == "payout" and n["name"] == "ATLAS 25K" and n["ask"] == 250 and n["usd"] == M["payouts"][0]["left"], n)
    check("g. no BLITZ / PC names, no console error", not any(w in r["text"] for w in ("BLITZ", "rapid2", "Zlarior")) and not errs and not off, (errs[:3], off[:3]))
    shot(p, "v8-features-money-390")
    ctx.close()


def part_d(br, origin):
    ctx, p, errs, off = new_page(br, origin, reduced=True)
    p.goto(f"{origin}/nq/lab-features.html?demo=1")
    drawn(p)
    run = p.evaluate("document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.xf-root')).length")
    check("d. reduced motion: no running animation in the widgets, numbers still there", run == 0 and "$1,860" in p.evaluate("document.getElementById('xf').innerText"), run)
    ctx.close()


def part_e(br, origin):
    ctx, p, errs, off = new_page(br, origin)
    p.goto(f"{origin}/nq/lab-features.html?demo=1&tile=1")
    p.wait_for_function("document.querySelectorAll('.xf-tile').length === 2 && [...document.querySelectorAll('.xf-tile .xf-v')].length === 2", timeout=60000)
    p.wait_for_timeout(800)
    T = p.evaluate("""[...document.querySelectorAll('.xf-tile')].map((c) => { const r = c.getBoundingClientRect();
      return { n: c.dataset.xf, w: Math.round(r.width), h: Math.round(r.height), v: c.querySelector('.xf-v').textContent, l: c.querySelector('.xf-l').textContent, age: (c.querySelector('.x-age') || c.querySelector('.xf-age')).textContent }; })""")
    ok = len(T) == 2 and all(150 <= t["w"] <= 200 and 140 <= t["h"] <= 190 for t in T)
    check("e. Command tiles ~170 x 150: radar 'pts to the nearest level', shield 'losers' of the tightest account, each with an age", ok
          and T[0]["v"] == "140 pts" and "PDL" in T[0]["l"] and T[1]["v"].endswith("losers") and T[0]["age"] != "—", T)
    check("e. no console error, no sideways scroll", not errs and AK.no_sideways(p), errs[:3])
    shot(p, "v7-features-tiles-390")
    ctx.close()


def kit_overrides():
    """design's v7 kit (x-design / x-icons) from origin/dash7-design when that branch is here (never committed in this lane), else the local files"""
    import subprocess
    ov = {}
    for f in ("x-design.css", "x-design-more.css", "x-design.js", "x-icons.js"):
        r = subprocess.run(["git", "show", f"origin/dash7-design:tools/web_public/nq/{f}"], capture_output=True, cwd=ROOT)
        if r.returncode == 0:
            ov[f"/nq/{f}"] = r.stdout
    return ov


def main():
    part_a()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        print(f"  SKIP browser parts: {e}")
        return AK.finish()
    KIT.update(kit_overrides())
    srv, origin = AK.serve()
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        try:
            part_b(br, origin)
            part_c(br, origin)
            part_d(br, origin)
            part_e(br, origin)
            part_f(br, origin)
            part_g(br, origin)
        finally:
            br.close()
    srv.shutdown()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
