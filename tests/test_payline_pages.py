"""PAYOUT CYCLE FROM NINJATRADER on the pages (find-site-payline 2026-12-02). Chromium 390 x 844, no network.

ATLAS funded with NinjaTrader at +$883 (engine/nt_money laid it over board.atlas) while the bot's book (mf f.cp) says the cycle made
$401: the Payouts page, the MFFU center and the Accounts page's payout card counted the cycle from the book ("best day $514 = 128% of
$401"). Before the first payout (pn 0) the cycle starts at the funded start, so the cycle profit is NinjaTrader's $883 (best day $514 =
58%); the book's $401 must not show as the cycle profit.

    python -X utf8 -m tests.test_payline_pages
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check


def post():
    P = json.load(open(os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json"), encoding="utf-8"))
    t0, d = P["t"], int(time.time()) - 90 - P["t"]

    def shift(o):
        if isinstance(o, dict):
            return {k: shift(v) for k, v in o.items()}
        if isinstance(o, list):
            return [shift(v) for v in o]
        if isinstance(o, int) and not isinstance(o, bool) and t0 - 40 * 86400 < o < t0 + 86400:
            return o + d
        return o
    P = shift(P)
    P["board"]["atlas"].update(balance=25883.0, profit=883.0, room=1000.0, to_target=467.0, src="nt")   # NinjaTrader's numbers
    return json.dumps({"event": "message", "time": P["t"], "message": json.dumps(P)}) + "\n"


def main():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: skipped)")
        return
    nd = post()
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for page in ("nq/payouts.html", "business/mffu.html"):
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": nd})
                p.goto(f"{origin}/{page}")
                p.wait_for_timeout(4500)
                t = p.evaluate("document.body.innerText")
                hits = [x for x in t.splitlines() if "514" in x or "cycle" in x.lower() or "883" in x]
                check(f"{page}: ATLAS's cycle counted from NinjaTrader's +$883 (best day $514 = 58%), never '128%' of the book's $401; no page error",
                      "128" not in t and any("883" in x for x in t.splitlines()) and not errs, (hits[:8], errs[:2]))
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
    AK.finish()
