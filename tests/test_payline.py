"""PAYOUT LINE FROM NINJATRADER (find-site-payline 2026-12-02, on h2-payoutcard-rt). Node + Chromium, no network.

The funded card's balance is NinjaTrader's (engine/nt_money) but the payout coach's cycle profit came from the bot's book (mf f.cp):
with NinjaTrader at +$883 and the book at +$401, Board / Payouts said "cycle profit $401, need $949 more". pc_feed.payoutLines now
counts the first cycle from the funded start (no payout yet), so the coach sees NinjaTrader's $883; after a payout the book's cycle
start stays. The Board names the line its "to payout" $ is for (MFFU's $1,350 first ask, while Accounts / Live show the $2,100 max).

  a. node: payoutLines on an ATLAS card at NinjaTrader's +$883 (book f.cp $401, no payout): to_target $467 to the $1,350 line,
     cycle profit $883 in the coach's text, payout_line 1350; the same with a payout taken (pn 1): the book's cycle start kept
  b. Chromium 390 x 844: the Board's ATLAS row says "To the $1,350 ask" $467 (not "To payout" $949)

    python -X utf8 -m tests.test_payline [--static]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
WEB = AK.WEB


def card(pn):
    return ({"atlas": {"status": "funded", "plan": "MFFU Builder 25K funded", "balance": 25883.0, "mll": 1000, "room": 1000, "src": "nt"}},
            {"mf": {"a": [{"id": "atlas", "f": {"cp": 401, "bd": 514, "cd": 2, "ef": "2026-11-20", "pn": pn, "fm": 1}}]}})


def part_a():
    js = """
const path = require('path'); globalThis.window = globalThis;
const F = require(path.join(process.argv[1], 'pc_feed.js')), C = require(path.join(process.argv[1], 'business', 'payoutcoach.js'));
const run = (b, l) => { F.payoutLines(b, [], l, C, '2026-12-02'); return { to: b.atlas.to_target, line: b.atlas.payout_line, text: b.atlas.payout_text }; };
const X = JSON.parse(process.argv[2]);
console.log(JSON.stringify({ first: run(X[0][0], X[0][1]), paid: run(X[1][0], X[1][1]) }));
"""
    r = subprocess.run(["node", "-e", js, WEB, json.dumps([card(0), card(1)])], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("a. node ran", False, r.stderr[-600:])
        return
    o = json.loads(r.stdout)
    f, p = o["first"], o["paid"]
    check("a. no payout yet: NinjaTrader's +$883 is the cycle profit: $467 to the $1,350 first-ask line (was $949 from the book's $401)",
          f["to"] == 467 and f["line"] == 1350, f)
    check("a. with a payout taken (pn 1): the book's cycle start is kept (cycle profit $401: best day $514 needs $627 more for 50%), the $2,100 line",
          p["to"] == 627 and p["line"] == 2100, p)


def part_c():
    """e2-bestday 2026-12-03: the PC's payout card "pyc.bd" (NinjaTrader's own best day this cycle) wins over the book's f.bd for the 50% rule."""
    js = """
const path = require('path'); globalThis.window = globalThis;
const F = require(path.join(process.argv[1], 'pc_feed.js')), C = require(path.join(process.argv[1], 'business', 'payoutcoach.js'));
const X = JSON.parse(process.argv[2]);
const run = (pyc) => { const b = X[0], l = { ...X[1], ...(pyc ? { pyc } : {}) }; F.payoutLines(b, [], l, C, '2026-12-02'); return { to: b.atlas.to_target, text: b.atlas.payout_text }; };
console.log(JSON.stringify({ book: run(null), nt: run({ s: 'building', bd: 300, bdb: 514 }), hi: run({ s: 'building', bd: 700, bdb: 514 }), bad: run({ s: 'building', bd: 'x' }) }));
"""
    r = subprocess.run(["node", "-e", js, WEB, json.dumps(card(1))], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("c. node ran", False, r.stderr[-600:])
        return
    o = json.loads(r.stdout)
    check("c. no pyc.bd: the book's best day $514 (needs $627 more for 50% of $401)", o["book"]["to"] == 627, o["book"])
    check("c. lead RT D3: pyc.bd $300 under the book's $514 = the book's $514 still counts (the conservative side): $627 more", o["nt"]["to"] == 627, o["nt"])
    check("c. pyc.bd $700 over the book's $514 = $700 counts: $999 more (2 x 700 - 401)", o["hi"]["to"] == 999, o["hi"])
    check("c. a junk pyc.bd falls back to the book's", o["bad"]["to"] == 627, o["bad"])


def part_b():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    P = json.load(open(os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json"), encoding="utf-8"))
    d = int(time.time()) - 90 - P["t"]
    t0 = P["t"]

    def shift(o):
        if isinstance(o, dict):
            return {k: shift(v) for k, v in o.items()}
        if isinstance(o, list):
            return [shift(v) for v in o]
        if isinstance(o, int) and not isinstance(o, bool) and t0 - 40 * 86400 < o < t0 + 86400:
            return o + d
        return o
    P = shift(P)
    P["board"]["atlas"].update(balance=25883.0, profit=883.0, room=1000.0, src="nt")
    nd = json.dumps({"event": "message", "time": P["t"], "message": json.dumps(P)}) + "\n"
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": nd})
            p.goto(f"{origin}/board/")
            p.wait_for_timeout(4000)
            t = p.evaluate("document.body.innerText")
            lines = [x for x in t.splitlines()]
            i = next((k for k, x in enumerate(lines) if x.startswith("To the $1,350 ask")), None)
            check("b. Board at 390: ATLAS 'To the $1,350 ask' $467 (NinjaTrader's +$883), no 'To payout' $949, no page error",
                  i is not None and lines[i + 1].strip() == "$467" and "$949" not in t and AK.no_sideways(p) and not errs,
                  ([x for x in lines if "ask" in x or "payout" in x.lower()][:8], errs[:2]))
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    part_a()
    part_c()
    if "--static" not in sys.argv:
        part_b()
    AK.finish()
