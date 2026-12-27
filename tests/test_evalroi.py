"""EVAL ECONOMICS (day-evalroi 2026-11-27): tools/roi_build.py -> nq/roi.json, nq/roicore.js, nq/roi.html, the Accounts card.

    python -X utf8 -m tests.test_evalroi [--static]

  a. roi.json = tools/roi_build.build() from the stored sims; the owner's REAL prices ($91.80 / $63 / $97.20 / $165, never list); MFFU slots;
     the CHECKED numbers (12-26, the fills the bot really gets): the 50K brings back $0.72-$1.06 per $1 and the 25K $0.38-$0.60 in a market
     like 2021-25; the line says buy no eval now and never repeats November's "$54 per $1" (12-27: that claim was live and untrue)
  b. roicore (node): $ per $1 good / bad, payback months, the slot line; earned = the PC's funded trackers' "pt" (none = "no payout
     recorded yet", never $0 made up as a payout); spent = $295.00-$315.00 (one 25K's price not recorded: a range, not a guess)
  c. browser 390 x 844: roi.html shows the best move, spent / paid / net, 4 plan cards, the caveat; taps >= 44 px, no sideways scroll,
     no text under 12 px, nothing off the site, no console error; the Accounts page shows the card linking to roi.html
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests import test_accounts_screen as TA  # noqa: E402
from tools import roi_build as RB  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")


def part_a():
    F = json.load(open(os.path.join(NQ, "roi.json"), encoding="utf-8"))
    B = RB.build()
    strip = lambda d: {k: v for k, v in d.items() if k != "made"}  # noqa: E731
    check("a. roi.json = roi_build.build() from the stored sims (rebuild it after a new run)", strip(F) == strip(B))
    P = {r["name"]: r for r in F["rows"]}
    check("a. the owner's real prices: Builder 50K $91.80, 25K $63, Rapid EOD 25K $97.20, Rapid EOD 50K $165",
          [P[n]["price"] for n in ("Builder 50K", "Builder 25K", "Rapid EOD 25K", "Rapid EOD 50K")] == [91.8, 63.0, 97.2, 165.0], P.keys())
    check("a. MFFU sim-funded slots today (e6-walk 2026-12-03, lead: funded accounts only, an eval uses none): ATLAS 25K is the one funded -> "
          "Builder 50K 1 free, Builder 25K 1, Rapid EOD 25K 3, Rapid EOD 50K 3; 1 of 5 used",
          [P[n]["free"] for n in ("Builder 50K", "Builder 25K", "Rapid EOD 25K", "Rapid EOD 50K")] == [1, 1, 3, 3] and F["slots"] == {"used": 1, "cap": 5})
    b = F["best"]
    C = {n: P[n]["checked"] for n in P}
    check("a. checked: 50K $0.72-$1.06 per $1 like 2021-25 ($1.48-$2.06 with 1 week in 10 like 2026), 25K $0.38-$0.60 ($0.83-$1.24); the Rapids only have "
          "an upper limit", C["Builder 50K"]["old"] == [0.72, 1.06] and C["Builder 50K"]["mix"] == [1.48, 2.06] and C["Builder 25K"]["old"] == [0.38, 0.6]
          and C["Builder 25K"]["mix"] == [0.83, 1.24] and all(C[n]["old"][0] is None and C[n]["pays"] is None for n in ("Rapid EOD 25K", "Rapid EOD 50K")), C)
    check("a. the line says buy no eval now, with his rule and the true $; no $54, no '6 months' promise, no plan named as the next buy",
          b["key"] is None and b["head"] == "Buy no eval now" and "no new eval until one is lost" in b["line"] and "$0.72 to $1.06" in b["line"] + b["short"]
          and not any(w in b["line"] + b["short"] for w in ("$54", "6 months", "Best next buy", "Rapid")), b)
    check("a. the caveat is true: every plan's 6-month net is negative in a 2025-like market (and positive in a 2026-like one)",
          all(r["markets"]["Y25"]["net6"] < 0 < r["markets"]["H2"]["net6"] for r in F["rows"]), [(r["name"], r["markets"]["Y25"]["net6"]) for r in F["rows"]])


def node(js):
    r = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, cwd=NQ, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return json.loads(r.stdout)


def part_b():
    o = node("""
import * as C from './roicore.js'; import fs from 'fs';
const roi = JSON.parse(fs.readFileSync('roi.json'));
const none = C.model(roi, null), paid = C.model(roi, { mf: { a: [{ id: 'atlas', f: { pt: 800, pn: 1 } }, { id: 'x', f: { pn: 0 } }] } }), zero = C.model(roi, { mf: { a: [{ id: 'atlas', f: { pn: 0, pt: 0 } }] } });
console.log(JSON.stringify({ none: { e: none.earnedText, spent: none.spent.text, net: none.net, rows: none.rows }, paid: { e: paid.earnedText, net: paid.net }, zero: zero.earnedText, cav: none.caveat }));
""")
    R = {r["name"]: r for r in o["none"]["rows"]}
    z = R["Builder 50K"]
    check("b. a plan card shows the checked numbers, never November's $38: $0.72 to $1.06, at most 7 in 100 ever pay, 1 free slot",
          z["oldText"] == "$0.72 to $1.06" and z["mixText"] == "$1.48 to $2.06" and any("at most 7 in 100" in l for l in z["lines"])
          and z["slot"] == "1 free MFFU slot" and z["verdict"].startswith("About breaks even at best") and "goodPer" not in z, z)
    check("b. the 25K loses money like 2021-25 (red); a Rapid says 'less than' and 'not proven'",
          R["Builder 25K"]["lvl"] == "bad" and "Loses money" in R["Builder 25K"]["verdict"] and R["Rapid EOD 50K"]["oldText"] == "less than $1.63"
          and "Not proven" in R["Rapid EOD 50K"]["verdict"] and R["Rapid EOD 50K"]["free"], (R["Builder 25K"], R["Rapid EOD 50K"]))
    check("b. spent so far = $392 (5 accounts, the purchases he confirmed on Dec 21); no tracker = 'none recorded yet'; net = -$392.20",
          o["none"]["spent"] == "$392" and o["none"]["e"] == "none recorded yet" and o["none"]["net"] == {"lo": -392.2, "hi": -392.2}, o["none"])
    check("b. paid to you = the trackers' pt ($800 from 1 payout -> net +$407.80); a tracker with 0 payouts = '$0 so far'",
          o["paid"]["e"] == "$800 from 1 payout" and o["paid"]["net"] == {"lo": 407.8, "hi": 407.8} and o["zero"].startswith("$0 so far"), (o["paid"], o["zero"]))
    check("b. the caveat: nobody knows the next market, do not plan on the higher number, LIT is paused", "do not plan on the higher number" in o["cav"] and "LIT is paused" in o["cav"])


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    at = dt.datetime.fromtimestamp(TA.NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    srv, origin = AK.serve({"/home.json": None})
    SMALL = """() => { const out = []; const w = document.createTreeWalker(document.getElementById('app'), NodeFilter.SHOW_TEXT);
      for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.textContent.trim(); if (!t) continue; const e = n.parentElement;
        if (!e || !e.offsetParent) continue; const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < 12) out.push(t.slice(0, 30) + ' ' + fs); } return out; }"""
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": TA.ndjson(*TA.post())})
            p.goto(f"{origin}/nq/roi.html")
            p.wait_for_function("window.NQ_ROI && window.NQ_ROI.ready()", timeout=60000)
            p.wait_for_timeout(300)
            o = p.evaluate("""() => ({ best: document.getElementById('best').textContent, plans: document.querySelectorAll('.rp').length,
                bestCard: (document.querySelector('.rp.best h2') || {}).textContent, so: document.getElementById('sofar').textContent, cav: document.getElementById('caveat').textContent })""")
            check("c. roi.html 390: 'You hold 5 accounts (1 funded)', 'Buy no eval now', spent on today's 5 accounts $392, "
                  "4 plan cards (none marked as a buy), the caveat",
                  "You hold 5 accounts (1 funded)." in o["best"] and "Buy no eval now" in o["best"] and "$54" not in o["best"] and o["plans"] == 4
                  and not o["bestCard"] and "Spent on today's 5 accounts" in o["so"] and "$392" in o["so"] and "$412" not in o["so"] and "do not plan" in o["cav"], o)
            check("c. roi.html: taps >= 44 px, no sideways scroll, no text under 12 px, nothing off the site, no console error",
                  not AK.taps(p) and AK.no_sideways(p) and not p.evaluate(SMALL) and not off and not errs, (AK.taps(p)[:3], p.evaluate(SMALL)[:3], off[:2], errs[:2]))
            if "--shots" in sys.argv:
                sd = os.path.join(ROOT, "research", "handoff", "2026-11-27", "evalroi", "shots"); os.makedirs(sd, exist_ok=True)
                p.screenshot(path=os.path.join(sd, "roi-390.png")); p.screenshot(path=os.path.join(sd, "roi-390-full.png"), full_page=True)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": TA.ndjson(*TA.post())})
            p.goto(f"{origin}/nq/accounts.html?at={at}")
            p.wait_for_function("window.NQ_ACCOUNTS && window.NQ_ACCOUNTS.ready()", timeout=60000)
            c = p.evaluate("() => { const a = document.getElementById('roiCard'); return a ? { hidden: a.hidden, href: a.getAttribute('href'), t: a.textContent } : null; }")
            check("c. Accounts: the eval economics card links to roi.html and says buy no eval now, with the true $", c and not c["hidden"] and c["href"] == "roi.html"
                  and "Buy no eval now" in c["t"] and "$0.72 to $1.06" in c["t"] and "$54" not in c["t"] and not errs, c)
            ctx.close()
    finally:
        srv.shutdown()


def main():
    part_a()
    part_b()
    if "--static" not in sys.argv:
        part_c()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
