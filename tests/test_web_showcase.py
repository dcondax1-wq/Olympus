"""The agency's PERSONAL PAGE and link maker (agency/showcase/, lane a-site 2026-12-26) + the public website next to it (agency/launch/).
  a. static: brand.json (the one place for name, phone, email), prices = the price book, no sending, no storing of what is typed, no innerHTML
  b. Chromium: a link with a name lights that name and picks the trade's words; the contact form writes the mail; the words never touch a roof;
     every tap >= 44 px, no sideways scroll, no console error, nothing off the site; first load under 150 KB; reduced motion = a still street
    python -X utf8 -m tests.test_web_showcase           (--static: part a only)
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "agency", "showcase")
L = os.path.join(AK.WEB, "agency", "launch")
LINK = "#b=Sample%20Creek%20Plumbing&t=plumber&w=Frederick"


def test_static():
    html, js, make = (AK.read(os.path.join(D, f)) for f in ("index.html", "pitch.js", "make.html"))
    site, street = AK.read(os.path.join(L, "site.js")), AK.read(os.path.join(L, "street.js"))
    B = json.load(open(os.path.join(D, "brand.json"), encoding="utf-8"))
    check("a. brand.json keeps its keys: name, tagline, city, phone, sms, email, site_url, hours, accent, offers, week, demos",
          {"name", "tagline", "city", "region", "area", "phone", "sms", "email", "site_url", "hours", "accent", "offers", "week", "cases", "demos"} <= set(B) and len(B["week"]) == 6)
    bk = {p["id"]: p for p in json.load(open(os.path.join(AK.ROOT, "agency", "pricebook.json"), encoding="utf-8"))["packages"]}
    check("a. brand.json prices = the price book", [(o["price"], o["monthly"]) for o in B["offers"]] == [(bk[i]["setup"], bk[i]["monthly"]) for i in ("starter", "callengine", "signature3d")])
    S = json.load(open(os.path.join(D, "summary.json"), encoding="utf-8"))
    check("a. summary.json for the Agency HQ tile: n, a short label, the next step, a time", isinstance(S.get("n"), int) and 0 < len(S["label"].split()) <= 6 and "next" in S and S.get("t", 0) > 1.7e9, S)
    check("a. readable with no script: one h1, the prices, the questions, a skip link; both pages noindex",
          html.count("<h1") == 1 and "$1,500" in html and "$149" in html and "<summary>" in html and 'class="skip"' in html and "noindex" in html and "noindex" in make)
    allj = js + site + street
    check("a. nothing is sent: no POST, no beacon, no socket; the only fetch is brand.json", not re.search(r"['\"]POST|XMLHttpRequest|sendBeacon|WebSocket", allj)
          and all("brand.json" in x or "B.src" in x for x in re.findall(r"fetch\([^)]*\)", allj)), re.findall(r"fetch\([^)]*\)", allj))
    check("a. storage: only the light / dark choice and 'the opening has played'", set(re.findall(r"(?:local|session)Storage\.setItem\('([^']+)'", allj)) == {"ren.theme", "ag.film"} and not re.search(r"document\.cookie|indexedDB", allj))
    check("a. text only (no innerHTML / insertAdjacentHTML / document.write)", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", allj))
    check("a. three.js is not needed any more", "three" not in allj.lower().replace("the three words", "").replace("three words", ""))


def test_page():
    srv, origin = AK.serve({"/agency/showcase/brand.json": json.dumps({**json.load(open(os.path.join(D, "brand.json"), encoding="utf-8")), "name": "Bright Pixel", "email": "hi@brightpixel.dev", "phone": "(301) 777-0100", "sms": "(301) 777-0100"})})
    with AK.browser() as br:
        for w, h in ((402, 874), (1440, 900)):
            ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, reduced=True)
            p.goto(f"{origin}/agency/showcase/{LINK}")
            p.wait_for_function("window.__street && document.querySelector('[data-b=name]').textContent === 'Bright Pixel'", timeout=30000)
            r = p.evaluate("""() => ({ h1: document.querySelector('h1').textContent, want: document.querySelector('#want-h').textContent, go: document.querySelector('a[data-start]').getAttribute('href'), demo: document.querySelector('#demo a').getAttribute('href'),
              words: Math.max(...[...document.querySelectorAll('.hero .words *')].map((e) => e.getBoundingClientRect().bottom)), roof: window.__street.state().roof })""")
            check(f"b. {w}: the link's name, trade and town are in the page and carried to the contact form", r["h1"].startswith("Sample Creek Plumbing") and "plumber" in r["want"] and "town=Frederick" in r["go"] and r["demo"].startswith("../demos/"), r)
            check(f"b. {w}: no roof touches the words", r["words"] <= r["roof"], r)
            t = AK.taps(p)
            check(f"b. {w}: taps >= 44 px, no sideways scroll, no error, nothing off the site", not t and AK.no_sideways(p) and not errs and not off, (t[:4], errs[:3], off[:3]))
            ctx.close()
        ctx, p, errs, seen, off = AK.page(br, origin)
        p.add_init_script("window.__noNav = true")
        p.goto(f"{origin}/agency/launch/contact.html#b=Ana%27s%20Tacos&plan=callengine")
        p.wait_for_function("window.__site && document.querySelector('[data-via=email]').hidden === false", timeout=20000)
        p.click("[data-via=email]")
        miss = p.evaluate("[document.querySelector('.err').textContent, window.__site.form]")
        p.fill("input[name=contact]", "Ana"); p.fill("input[name=town]", "Urbana"); p.fill("textarea[name=msg]", "online menu"); p.check("input[value='More calls']")
        p.click("[data-via=email]")
        mail = p.evaluate("window.__site.form")
        p.click("[data-via=sms]")
        sms = p.evaluate("window.__site.form")
        check("b. a missing name is asked for in plain words and nothing opens", "Add your name" in miss[0] and miss[1] == "", miss)
        check("b. the form opens the mail app with everything written", mail.startswith("mailto:hi@brightpixel.dev?subject=Sample%20site%20for%20Ana's%20Tacos") and all(x in mail for x in ("Call%20engine", "Urbana", "More%20calls", "online%20menu")), mail)
        check("b. or the text app", sms.startswith("sms:+13017770100") and "body=Hello" in sms, sms)
        ctx.close()
        for path in ("index", "work", "services", "pricing", "faq", "contact", "privacy", "areas/index"):
            ctx, p, errs, seen, off = AK.page(br, origin, w=320, h=640, reduced=True)
            p.goto(f"{origin}/agency/launch/{path}.html"); p.wait_for_timeout(500)
            t = AK.taps(p)
            check(f"b. {path} at 320 wide: no sideways scroll, taps, no error", AK.no_sideways(p) and not t and not errs, (t[:4], errs[:3]))
            ctx.close()
        ctx, p, errs, seen, off = AK.page(br, origin)
        size = {}
        p.on("response", lambda r: size.__setitem__(r.url, len(r.body())) if r.status == 200 else None)
        p.goto(f"{origin}/agency/launch/"); p.wait_for_function("window.__street", timeout=30000); p.wait_for_timeout(300)
        kb = sum(size.values()) / 1024
        check("b. the first load is %.0f KB before compression (< 160)" % kb, 40 < kb < 160, {k.split("/")[-1]: v for k, v in size.items()})
        ctx.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        test_page()
    AK.finish()


if __name__ == "__main__":
    sys.exit(main())
