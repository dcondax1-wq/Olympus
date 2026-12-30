"""Agency tab, calm (12-13 night, owner: "The marketing I don't want effects").

    python -X utf8 -m tests.test_agency_calm          (about 15 s; no network)

a. static: renaissance/agency-all.html (the tab before 12-28) has no rise-in cards and no glossy orb; modern.css (only the Agency uses it) has no @keyframes,
   no hover lift, no coloured glow on the badges, and stops every animation on the page (.t-modern *).
b. browser 390x844 and 1280x900: 0 running animations outside the tab bar, 0 page errors, no sideways scroll; the AI Assistant box
   (it used to do nothing) and its two chips ask JARVIS: more.html?q=<the question>.
"""
from __future__ import annotations

import os
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
check = AK.check


def static():
    html, css = AK.read(os.path.join(REN, "agency-all.html")), AK.read(os.path.join(REN, "modern.css"))
    check("a. agency-all.html: no rise-in cards, no orb; the ask box is a real form to more.html (name q)",
          " rise" not in re.sub(r"<script.*?</script>", "", html, flags=re.S) and "m-orb" not in html and 'action="more.html"' in html and 'name="q"' in html)
    check("a. modern.css: no @keyframes, no hover lift, no glow on the badges; every animation stopped (.t-modern *)",
          "@keyframes" not in css and "translateY(-2px)" not in css and not re.search(r"\.m-badge\.\w+ \{[^}]*box-shadow", css)
          and ".t-modern *, .t-modern *::before, .t-modern *::after { animation: none !important; }" in css)


def browser():
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (1280, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h)
                p.goto(f"{origin}/renaissance/agency-all.html", wait_until="load")
                p.wait_for_timeout(600)
                n = p.evaluate("document.getAnimations().filter((a) => { const t = a.effect && a.effect.target; return !(t && t.closest && t.closest('.tabbar')); }).length")
                check(f"b. {w}px: 0 running animations, 0 page errors, no sideways scroll", n == 0 and not errs and AK.no_sideways(p), (n, errs[:2]))
                if w == 390:
                    p.fill("#ask", "how close is ATLAS to a payout")
                    with p.expect_navigation() as nav:                  # the asked address (more.html then tidies ?q= away once it has read it)
                        p.press("#ask", "Enter")
                    u1 = unquote(nav.value.url)
                    p.goto(f"{origin}/renaissance/agency-all.html", wait_until="load")
                    with p.expect_navigation() as nav:
                        p.click(".m-ai .m-chip >> nth=1")
                    u2 = unquote(nav.value.url)
                    check("b. the AI Assistant box and its chips ask JARVIS (more.html?q=...)",
                          u1.endswith("/renaissance/more.html?q=how close is ATLAS to a payout") and u2.endswith("/renaissance/more.html?q=Who should I write to first?"), (u1, u2))
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
