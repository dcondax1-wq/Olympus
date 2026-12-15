"""PAYOUT TRACKER PAGE (h6-payouts 2026-12-02): nq/payouts.html, nq/payoutscore.js, nq/payouts.js, the NQ page's More door.

    python -X utf8 -m tests.test_payouts_page [--static]

  a. static: textContent only, GET only, no storage, no outside address, OLYMPUS NIGHT, >= 12 px text; ONE door in the More card
  b. core (node, the real business/payoutcoach.js): ATLAS funded = profit $883, buffer $1,100, first payout at MFFU's minimum line
     $1,350 (owner's first_at_min), $467 to go, best day %, 3 of 2 days, earliest request day, history from the PC tracker;
     a funded Rapid EOD = $500 min over the $1,100 buffer, 90% split, no consistency rule; evals sorted by $ to pass with the
     Rapid's 30% best-day rule; BLITZ never listed; a missing field is named
  c. browser 390 x 844 and 1440 x 900: hero, funded card, eval bars; taps >= 44 px, no sideways scroll, no console error, nothing off site
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests import test_accounts_screen as TA  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
COACH = os.path.join(ROOT, "tools", "web_public", "business", "payoutcoach.js")
TODAY = "2026-12-02"


def post():
    core, exts = TA.post()
    core["board"]["atlas"].update(balance=25883.0, profit=883.0, src="nt")
    core["accounts"][2]["eval"].update(balance=25340.0)
    for r in exts[0]["x"]["mf"]["a"]:
        if r["id"] == "atlas":
            r.update(lt="2026-12-02", f={"cp": 883, "bd": 340, "cd": 3, "ef": "2026-11-20", "pn": 0, "ft": "2026-11-18", "fm": 1})
        if r["id"] == "rapid":
            r.update(td=2, bd=["2026-12-02", 340])
        if r["id"] == "mffu50k_eval":
            r.update(td=9)
    exts[0]["x"]["mf"]["a"].append({"id": "blitz_paper", "nm": "BLITZ", "f": {"cp": 9}})
    return core, exts


def lite():
    core, exts = post()
    out = dict(core)
    out.update(exts[0]["x"])
    return out


HARNESS = r"""
import * as C from "%s";
import { createRequire } from "module";
const coach = createRequire(import.meta.url)("%s");
const lite = JSON.parse(process.argv[2]);
const M = C.model(lite, null, coach, "%s");
const rap = C.funded({ id: 'rapid9', name: 'Rapid EOD 25K funded', plan: 'rapid', card: null, acc: { eval: { balance: 1800 } }, row: { f: { pn: 1, pt: 450 } }, biz: { funded: { payouts: [{ day: '2026-11-30', usd: 500 }] } } }, coach, "%s");
const miss = C.funded({ id: 'x', name: 'X', plan: 'builder25k', card: null, acc: null, row: {}, biz: null }, coach, "%s");
console.log(JSON.stringify({ M, rap, miss }));
"""


def node(li):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.mjs")
        open(p, "w").write(HARNESS % (os.path.join(NQ, "payoutscore.js").replace("\\", "/"), COACH.replace("\\", "/"), TODAY, TODAY, TODAY))
        r = subprocess.run(["node", p, json.dumps(li)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            print(r.stderr)
        return json.loads(r.stdout or "{}")


def part_a():
    h, js, cj, css = (AK.read(os.path.join(NQ, f)) for f in ("payouts.html", "payouts.js", "payoutscore.js", "payouts.css"))
    bad = r"\.innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|https?://|method:|XMLHttpRequest|WebSocket|sendBeacon|document\.cookie|localStorage|sessionStorage"
    check("a. payouts.js / payoutscore.js: textContent only, GET only, no storage, no outside address; the core has no fetch / DOM",
          not re.search(bad, js + cj) and "textContent" in js and "fetch(" not in cj and "document." not in cj, re.findall(bad, js + cj)[:4])
    check("a. payouts.html: phone viewport, one h1, polite chip, feed + coach before the module, no outside address",
          "viewport-fit=cover" in h and h.count("<h1") == 1 and 'aria-live="polite"' in h and h.index("payoutcoach.js") < h.index('src="payouts.js') and not re.search(r"https?://", h))
    check("a. NQ Summit colors (no violet), no brown / olive, no text under 12 px",
          all(c in css for c in ("#0f1012", "#1a1b1e", "#2a2d31", "#f1c14b", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"olive|brown|marble", css, re.I)
          and not [m for m in re.findall(r"font-size:\s*(\d+)px", css) if int(m) < 12])
    idx = AK.read(os.path.join(NQ, "index.html"))
    i = idx.index('id="moreCard"')
    check("a. the NQ page: ONE door to payouts.html, in the More card", idx.count('href="payouts.html"') == 1 and 'href="payouts.html"' in idx[i:idx.index("</section>", i)])
    check("a. no account id / private name in the page files", not re.search(r"MFFU(EV|SF)\d|demetrades|@gmail", h + js + cj))


def part_b():
    o = node(lite())
    M = o.get("M", {})
    F = M.get("funded", [])
    a = F[0] if F else {}
    check("b. one funded account (ATLAS), BLITZ never listed", [f["id"] for f in F] == ["atlas"] and not any("blitz" in e["id"] for e in M.get("evals", [])), [f.get("id") for f in F])
    check("b. ATLAS: profit $883 (NT), buffer $1,100, first payout at the minimum line $1,350, $0 now, NOT YET, $467 more named",
          a.get("profit") == 883 and a.get("src") == "nt" and a.get("buffer") == 1100 and a.get("line") == 1350 and a.get("request") == 0
          and a.get("verdict") == "not_yet" and any("$467" in w for w in a.get("why", [])), a)
    check("b. ATLAS: best day 38.5% of the cycle (OK under 50%), 3 of 2 days, earliest request Nov 20, 5 payouts left, trade-by date",
          a.get("cons") == 38.5 and a.get("cons_ok") and a.get("days") == 3 and a.get("days_need") == 2 and a.get("earliest") == "2026-11-20"
          and a.get("payouts_left") == 5 and a.get("trade_by") == "2026-12-08", a)
    check("b. history from the PC tracker: 0 taken", a.get("history", {}).get("n") == 0)
    E = M.get("evals", [])
    check("b. evals sorted by $ to pass: 25K #2 ($1,476), Rapid ($1,160), Rapid #2, 50K ($3,786) order by $",
          [e["to_pass"] for e in E] == sorted(e["to_pass"] for e in E) and {e["id"]: e["to_pass"] for e in E}.get("mffu50k_eval") == 3786
          and {e["id"]: e["to_pass"] for e in E}.get("rapid") == 1160, [(e["id"], e["to_pass"]) for e in E])
    r = next((e for e in E if e["id"] == "rapid"), {})
    check("b. Rapid eval: 2 of 4 days, best day $340 = 22.7% of the $1,500 target (OK, cap $450), progress 22.7%",
          r.get("days") == 2 and r.get("days_need") == 4 and r.get("cons", {}).get("pct") == 22.7 and r["cons"]["ok"] and r["cons"]["cap"] == 450
          and abs(r.get("progress", 0) - 0.2267) < 0.001, r)
    rp = o.get("rap", {})
    check("b. funded Rapid EOD: $1,800 profit -> $700 over the buffer, can ask $700, $630 to you (90%), no consistency rule, history list",
          rp.get("request") == 700 and rp.get("to_you") == 630 and rp.get("cons") is None and rp.get("verdict") == "ready"
          and rp.get("history", {}).get("n") == 1 and rp["history"]["paid"] == 450 and len(rp["history"]["list"]) == 1, rp)
    ms = o.get("miss", {})
    check("b. no balance = 'no data' with the coach's plain line, never a made-up $", ms.get("verdict") == "no_data" and "the balance" in ms.get("missing", []), ms)


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    core, exts = post()
    at = dt.datetime.fromtimestamp(TA.NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name, w, h in [("390", 390, 844), ("1440", 1440, 900)]:
        srv, origin = AK.serve({})
        try:
            with AK.browser() as br:
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": TA.ndjson(core, exts)})
                p.add_init_script(f"Date.now = () => {TA.NOW * 1000};")
                p.goto(f"{origin}/nq/payouts.html?at={at}")
                p.wait_for_function("document.getElementById('app').dataset.state === 'ready'", timeout=60000, polling=250)
                o = p.evaluate("""() => ({ hero: document.getElementById('hero').textContent, f: document.querySelectorAll('#funded .po-card').length,
                    e: document.querySelectorAll('#evals .po-card').length, bars: document.querySelectorAll('.po-bar').length,
                    atlas: (document.getElementById('f-atlas') || {}).textContent || '' })""")
                check(f"c. {name}: hero, 1 funded card (ATLAS $883, line $1,350, NOT YET, history), 4 eval cards with bars",
                      "Ask for now" in o["hero"] and o["f"] == 1 and o["e"] == 4 and o["bars"] >= 5 and "$883" in o["atlas"] and "$1,350" in o["atlas"]
                      and "NOT YET" in o["atlas"] and "Payout history" in o["atlas"], o)
                check(f"c. {name}: taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                      not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (AK.taps(p)[:4], off[:3], errs[:3]))
                if os.environ.get("PO_SHOT"):
                    p.screenshot(path=os.environ["PO_SHOT"] + f"-{name}.png", full_page=True)
                ctx.close()
        finally:
            srv.shutdown()
    # find-site-tradeby 2026-12-02: the 7-day line on Wed, Dec 2 after a last trade on Wed, Nov 25 (MFFU's last day TODAY) and Tue, Nov 24
    # (past): never the passed 'Trade by Tue, Dec 1'
    srv, origin = AK.serve({})
    try:
        with AK.browser() as br:
            for lt, want in (("2026-11-25", "TODAY Wed, Dec 2 is MFFU's last day"), ("2026-11-24", "PAST: 8 days without a trade (MFFU's last day was Tue, Dec 1)")):
                c2, e2 = post()
                for r in e2[0]["x"]["mf"]["a"]:
                    if r["id"] == "atlas":
                        r["lt"] = lt
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": TA.ndjson(c2, e2)})
                p.goto(f"{origin}/nq/payouts.html?at=2026-12-02T17:00:00Z")     # the page's clock: Wed, Dec 2 12:00 ET
                p.wait_for_function("document.getElementById('app').dataset.state === 'ready'", timeout=60000, polling=250)
                t = p.evaluate("(document.getElementById('f-atlas') || {}).textContent || ''")
                check(f"c. last trade {lt}, today Dec 2: ATLAS's 7-day line says '{want[:40]}...', not 'Trade by Tue, Dec 1'",
                      want in t and "Trade by Tue, Dec 1" not in t and not errs, (t[-300:], errs[:2]))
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
