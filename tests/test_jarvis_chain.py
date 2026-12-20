"""JARVIS's AI brain on the JARVIS tab (owner 2026-12-19: "I want jarvis back. Our smart jarvis we had. That's connected to everything on olympus,
our bots, planner, data to the point it's a smart AI and can answer / assist with any fixes, or needs").

renaissance/more.html loads jarvis/chain.js: the old JARVIS's order (the dashboards' answers.js, the business feeds biz.js, then brain.js with the
assistant, the tools and SMART MODE on the owner's own free key). This suite drives the page at 390 x 844 in Chromium, the site served locally,
every outside request aborted except a FAKE Groq (api.groq.com answered here: no real key, nothing leaves the machine).

    flock -w 2400 /tmp/olympus_browser.lock python -X utf8 -m tests.test_jarvis_chain        (~1 min)

a. node: tests/test_jarvis_chain.mjs (the order, "no data" falls through, links to current pages only, every module optional, the real modules).
b. the page: the brain loads (status line "Basic brain"), the chips follow the brain ("Brief me" first), a dashboards question and a brain-only
   question (maths) are answered, the earlier answers list grows, "Brief me" briefs, 0 page errors, no sideways scroll, every new control >= 44 px.
c. the key card: a refused key is said and NOT kept; a good key is tested, kept on this phone only (localStorage 'jarvis.smart'), the status line
   says "Smart brain on · Groq", an open question gets the model's answer, the key goes only to api.groq.com (as the Bearer token); Turn off /
   Forget key work.
d. Siri / ?ask=: more.html?ask=... is answered through the brain and the address is cleaned.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests import test_jarvis_answers as TA  # noqa: E402  (its fixture world: the PC post, home.json, money, news, planner tasks)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.environ.get("JARVIS_CHAIN_SHOTS", "")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(detail)[:600]}"))


# ------------------------------------------------------------------ a. node
node = subprocess.run(["node", os.path.join(ROOT, "tests", "test_jarvis_chain.mjs")], capture_output=True, text=True, timeout=300)
tail = (node.stdout or "").strip().splitlines()[-1:] or [""]
check(f"a. node: the chain's own checks ({tail[0]})", node.returncode == 0, (node.stdout or "")[-1500:] + (node.stderr or "")[-500:])

# ------------------------------------------------------------------ b-d. the page
GOOD, BAD = "gsk_test_good_0123456789abcdef", "gsk_test_bad_0123456789abcdef"
groq_calls = []


def groq(route):
    req = route.request
    if req.method == "OPTIONS":
        route.fulfill(status=204, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "POST, OPTIONS"})
        return
    auth = req.headers.get("authorization", "")
    groq_calls.append({"url": req.url, "auth": auth})
    if BAD in auth:
        route.fulfill(status=401, headers={"Access-Control-Allow-Origin": "*"}, content_type="application/json",
                      body=json.dumps({"error": {"message": "Invalid API Key", "type": "invalid_request_error", "code": "invalid_api_key"}}))
        return
    body = {"id": "x", "object": "chat.completion", "model": "openai/gpt-oss-120b",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "OK. MOCK-SMART: keep the Rapids alive with one MNQ trade each before Tuesday."}}]}
    route.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*"}, content_type="application/json", body=json.dumps(body))


ASK = """async (q) => { const box = document.getElementById('ans'), n0 = +(box.dataset.n || 0);
  document.getElementById('q').value = q; document.getElementById('ask').requestSubmit();
  const t0 = Date.now(); while (+(box.dataset.n || 0) === n0 && Date.now() - t0 < 40000) await new Promise((r) => setTimeout(r, 100));
  return { text: document.getElementById('ansa').textContent, links: [...document.querySelectorAll('#ansLinks a')].map((a) => a.href), ms: Date.now() - t0 }; }"""
PILL = "() => ({ s: document.getElementById('bpill').dataset.s, t: document.getElementById('btxt').textContent })"
srv, origin = TA.serve()                                 # the answers bank's fixture world (the PC post over a stubbed ntfy, Fri 09:47 ET)
try:
    with AK.browser() as br:
        ctx, p, errs, off = TA.open_page(br, origin, "/renaissance/more.html", storage={"jarvis.speak": "off"})
        ctx.route("https://api.groq.com/**", groq)          # registered after the kit's catch-all: runs first (the fake Groq)
        p.wait_for_function("() => window.JARVIS_SMART && document.getElementById('bpill').dataset.s !== 'load'", timeout=60000)
        st = p.evaluate(PILL)
        check("b. the brain loads on the JARVIS tab: the status line says the basic brain (no key yet)", st["s"] == "basic" and "Basic brain" in st["t"]
              and p.evaluate("window.JARVIS_SMART.status().brain") == "brain", st)
        chips = p.evaluate("[...document.querySelectorAll('#sugg button')].map((b) => b.textContent)")
        check("b. the chips follow the brain: 'Brief me' first, no 'Open <old app>' chip", chips and chips[0] == "Brief me" and not any(c.lower().startswith("open") for c in chips), chips)
        r1 = p.evaluate(ASK, "how are my accounts")
        check("b. a dashboards question is answered with the PC report's numbers (not 'Thinking…', not the offline line)", r1["text"] and "Thinking" not in r1["text"]
              and "cannot reach" not in r1["text"] and "$" in r1["text"], r1)
        r2 = p.evaluate(ASK, "what is 12 times 7")
        check("b. a brain-only question (the assistant's maths) is answered on this page: the brain is live here", "84" in r2["text"], r2)
        hist = p.evaluate("[...document.querySelectorAll('#hist li b')].map((b) => b.textContent)")
        check("b. the earlier answers list grows (the last answer on screen, the one before it listed)", hist[:1] == ["how are my accounts"], hist)
        p.evaluate("[...document.querySelectorAll('#sugg button')].find((b) => b.textContent === 'Brief me').click()")
        p.wait_for_function("() => document.getElementById('ansq').textContent === 'Brief me' && !/Thinking/.test(document.getElementById('ansa').textContent)", timeout=40000)
        brief = p.evaluate("document.getElementById('ansa').textContent")
        check("b. 'Brief me' briefs from the PC report (the brain's briefing reads the live feed on this page)", len(brief) > 20 and "cannot reach" not in brief, brief[:300])
        small = [x for x in p.evaluate(AK.TAPS) if any(k in x for k in ("bpill", "btest", "bsave", "bkey", "bonoff", "bforget"))]
        check("b. no sideways scroll; the brain's controls are >= 44 px", p.evaluate(AK.SIDEWAYS) and not small, small)

        # c. the key card
        p.click("#bpill")
        check("c. the status line opens the key card (free steps, Test, Save)", p.is_visible("#bcard") and p.is_visible("#btest") and p.is_visible("#bsave")
              and "console.groq.com/keys" in p.inner_text("#bcard"))
        if SHOTS:
            p.screenshot(path=os.path.join(SHOTS, "jarvis_chain_card.png"), full_page=True)
        p.fill("#bkey", BAD)
        p.click("#bsave")
        p.wait_for_function("() => /refused|could not|did not/i.test(document.getElementById('bmsg').textContent)", timeout=30000)
        saved = p.evaluate("localStorage.getItem('jarvis.smart') || ''")
        check("c. a refused key is said and never kept", "refused" in p.inner_text("#bmsg") and BAD not in saved, {"msg": p.inner_text("#bmsg"), "saved": saved[:120]})
        p.fill("#bkey", GOOD)
        p.click("#btest")
        p.wait_for_function("() => /Works|refused|could not/i.test(document.getElementById('bmsg').textContent)", timeout=30000)
        check("c. Test: the good key works ('Works: Groq answered in …')", p.inner_text("#bmsg").startswith("Works: Groq"), p.inner_text("#bmsg"))
        p.click("#bsave")
        p.wait_for_function("() => /Saved/.test(document.getElementById('bmsg').textContent)", timeout=30000)
        st = p.evaluate(PILL)
        saved = json.loads(p.evaluate("localStorage.getItem('jarvis.smart') || 'null'") or "null") or {}
        check("c. Save: kept on this phone (localStorage), smart mode on, the field emptied, the status line 'Smart brain on · Groq'",
              (saved.get("keys") or {}).get("groq") == GOOD and saved.get("on") is True and p.input_value("#bkey") == "" and st["s"] == "smart" and "Groq" in st["t"], {"st": st, "saved": {k: v for k, v in saved.items() if k != "keys"}})
        n0 = len(groq_calls)
        r3 = p.evaluate(ASK, "what do you think I should focus on this week to grow the business and make more money")
        check("c. an open question gets the AI's answer (the fake Groq's words on the page)", "MOCK-SMART" in r3["text"], r3)
        calls = groq_calls[n0:]
        check("c. the key goes only to api.groq.com, as the Bearer token (never in an address)", calls and all(c["url"].startswith("https://api.groq.com/") and c["auth"] == "Bearer " + GOOD for c in calls)
              and not any(GOOD in u for u in off), calls[:2])
        r4 = p.evaluate(ASK, "how are my accounts")
        check("c. account numbers still come from the dashboards (no AI call for them)", "MOCK-SMART" not in r4["text"] and r4["text"], r4)
        p.click("#bonoff")
        st = p.evaluate(PILL)
        check("c. Turn off: the AI brain is off, the key stays", st["s"] == "basic" and "off" in st["t"] and p.is_visible("#bforget"), st)
        p.click("#bforget")
        saved = p.evaluate("localStorage.getItem('jarvis.smart') || ''")
        check("c. Forget key: the key is gone from this phone", GOOD not in saved and "Basic brain" in p.evaluate(PILL)["t"], saved[:200])
        if SHOTS:
            p.click("#bpill")
            p.screenshot(path=os.path.join(SHOTS, "jarvis_chain_page.png"), full_page=False)
        check("b. 0 page errors", not errs, errs[:6])
        ctx.close()

        # d. Siri / ?ask=
        ctx, p, errs, off = TA.open_page(br, origin, "/renaissance/more.html?ask=what%20is%2021%20times%202")
        p.wait_for_function("() => +(document.getElementById('ans').dataset.n || 0) > 0", timeout=60000)
        check("d. more.html?ask=... is answered through the brain (21 x 2 = 42) and the address is cleaned",
              "42" in p.inner_text("#ansa") and "ask=" not in p.url, {"a": p.inner_text("#ansa")[:200], "url": p.url})
        check("d. 0 page errors", not errs, errs[:6])
        ctx.close()
finally:
    srv.shutdown()

ok = sum(1 for _, x in results if x)
print(f"\n{ok}/{len(results)} passed")
sys.exit(0 if ok == len(results) else 1)
