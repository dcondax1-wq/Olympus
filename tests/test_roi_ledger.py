"""ACCOUNTS ROI LEDGER (h6-roi 2026-12-02): nq/roi_ledger.json + nq/roiledger.js on nq/roi.html, the NQ page's More door.

    python -X utf8 -m tests.test_roi_ledger [--static]

  a. static: textContent only, GET only, no storage, no outside address; ledger = lane names only (no MFFU / NinjaTrader id), the
     owner's real prices only ($91.80 / $63 / $43 / $97.20 / $165), its cost range = roi.json "spent" (the two never drift); one More door
  b. core (node): cost range with the unknown $43 / $63 25K, resets add to the cost, payouts paid ("pt") are the only cash, the funded
     profit x split is "if paid out" only, net + ROI; buy next = the PC's fleet line "fl", else roi.json's best
  c. browser 390 x 844 and 1440 x 900: ledger rows, live buy-next line, the existing eval-economics page still draws; taps >= 44 px,
     no sideways scroll, nothing off the site, no console error
"""
from __future__ import annotations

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
REAL_PRICES = {91.8, 63.0, 43.0, 97.2, 165.0}
FL = {"s": "4 MFFU accounts, 4 of 5 funded slots planned. Next: buy a Rapid EOD 50K ($165 CLUB) from payout money", "n": 4, "sl": "4/5"}


def post():
    core, exts = TA.post()
    core["board"]["atlas"].update(balance=25883.0, profit=883.0, src="nt")
    for r in exts[0]["x"]["mf"]["a"]:
        if r["id"] == "atlas":
            r["f"] = {"cp": 883, "pn": 0, "fm": 1}
    exts[0]["x"]["fl"] = FL
    return core, exts


def lite():
    core, exts = post()
    out = dict(core)
    out.update(exts[0]["x"])
    return out


HARNESS = r"""
import * as C from "%s";
const doc = JSON.parse(process.argv[2]), lite = JSON.parse(process.argv[3]), roi = JSON.parse(process.argv[4]);
const L = C.ledger(doc, lite);
const doc2 = JSON.parse(JSON.stringify(doc)); doc2.accounts[0].resets = [{ day: '2026-11-30', usd: 91.8 }];
const buy = { best: { line: 'Best next buy: a Rapid EOD 50K at $165.00.' } }, rule = { rule: 'No new eval until one is lost (your rule).' };
const lite2 = JSON.parse(JSON.stringify(lite)); lite2.mf.a.find((r) => r.id === 'atlas').f.pt = 800; lite2.mf.a.find((r) => r.id === 'atlas').f.pn = 1;
console.log(JSON.stringify({ L, reset: C.ledger(doc2, lite).rows[0], paid: C.ledger(doc, lite2), fl: C.buyNext(lite, buy), nofl: C.buyNext({}, buy), rule: C.buyNext(lite, rule), real: C.buyNext(lite, roi), none: C.buyNext(null, null), empty: C.ledger(null, null).total }));
"""


def node(doc, li, roi):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.mjs")
        open(p, "w").write(HARNESS % os.path.join(NQ, "roiledger.js").replace("\\", "/"))
        r = subprocess.run(["node", p, json.dumps(doc), json.dumps(li), json.dumps(roi)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            print(r.stderr)
        return json.loads(r.stdout or "{}")


def part_a():
    h, js, css, raw = (AK.read(os.path.join(NQ, f)) for f in ("roi.html", "roiledger.js", "roiledger.css", "roi_ledger.json"))
    doc, roi = json.loads(raw), json.loads(AK.read(os.path.join(NQ, "roi.json")))
    bad = r"\.innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|https?://|method:|XMLHttpRequest|WebSocket|sendBeacon|document\.cookie|localStorage|sessionStorage"
    check("a. roiledger.js: textContent only, GET only, no storage, no outside address", not re.search(bad, js) and "textContent" in js, re.findall(bad, js)[:4])
    check("a. roi.html loads the ledger section + module, no outside address", 'id="ledger"' in h and 'src="roiledger.js' in h and not re.search(r"https?://", h))
    check("a. NQ Summit colors (no violet), no text under 12 px", all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e"))
          and not [m for m in re.findall(r"font-size:\s*(\d+)px", css) if int(m) < 12])
    check("a. ledger: lane names only, no MFFU / NinjaTrader id, no private name", not re.search(r"MFFU(EV|SF)\d|\b\d{6,}\b|demetrades|@", raw))
    prices = {a["usd"] for a in doc["accounts"]} | {a.get("usd_hi") for a in doc["accounts"] if a.get("usd_hi")} | {a.get("usd_lo") for a in doc["accounts"] if a.get("usd_lo")}
    check("a. the owner's real prices only (never list prices)", prices <= REAL_PRICES, prices)
    t = doc["total_usd"]
    check("a. ledger total = roi.json 'spent' ($392.20-$412.20, the same 5 accounts: + Rapid EOD 25K #2 from 2026-12-03; #3 was never bought, owner 12-07)", len(doc["accounts"]) == len(roi["spent"]) and t["lo"] == roi["spent_lo"] and t["hi"] == roi["spent_hi"], t)
    idx = AK.read(os.path.join(NQ, "index.html"))
    i = idx.index('id="moreCard"')
    check("a. the NQ page: ONE 'Accounts ROI' door in the More card", idx.count('href="roi.html#ledger"') == 1 and 'href="roi.html#ledger"' in idx[i:idx.index("</section>", i)])


def part_b():
    doc = json.loads(AK.read(os.path.join(NQ, "roi_ledger.json")))
    roi = json.loads(AK.read(os.path.join(NQ, "roi.json")))
    o = node(doc, lite(), roi)
    rows = {r["lane"]: r for r in o.get("L", {}).get("rows", [])}
    at = rows.get("ATLAS 25K", {})
    check("b. 5 rows by lane name; ATLAS funded: cost $43-$63, $0 paid, funded profit $883 (NT), if paid out $706.40 (80%)",
          len(rows) == 5 and at.get("stage") == "funded" and at["cost"] == {"lo": 43, "hi": 63} and at.get("paid") == 0 and at.get("funded") == 883
          and at.get("fsrc") == "nt" and at.get("ifPaid") == 706.4, at)
    check("b. ATLAS cash net -$63 to -$43 = ROI -100%; evals have no funded profit", at["net"] == {"lo": -63, "hi": -43} and at["roi"] == {"lo": -100, "hi": -100}
          and rows["Zlarior 50K"]["funded"] is None and rows["Zlarior 50K"]["ifPaid"] == 0, (at["net"], at["roi"]))
    T = o["L"]["total"]
    check("b. totals: 5 accounts, cost $392.20-$412.20 (the file's real total range), net = -cost, if paid out +$706.40 -> +$294.20 to +$314.20",
          T["n"] == 5 and T["cost"] == {"lo": 392.2, "hi": 412.2} and T["net"] == {"lo": -412.2, "hi": -392.2} and T["ifPaid"] == 706.4
          and T["netIf"] == {"lo": 294.2, "hi": 314.2}, T)
    check("b. a reset adds its price to the account's cost", o["reset"]["cost"] == {"lo": 183.6, "hi": 183.6} and o["reset"]["resets"] == 1, o["reset"])
    pa = {r["lane"]: r for r in o["paid"]["rows"]}["ATLAS 25K"]
    check("b. an $800 payout paid = cash: ATLAS net +$737 to +$757, ROI 1170%-1760%", pa["net"] == {"lo": 737, "hi": 757} and pa["roi"] == {"lo": 1170, "hi": 1760}, pa)
    check("b. buy next = the PC's fleet line (with slots), else roi.json's best, else an honest 'not sent'",
          o["fl"]["src"] == "fleet" and "Rapid EOD 50K" in o["fl"]["text"] and o["fl"]["slots"] == "4/5" and o["nofl"]["src"] == "roi"
          and "Rapid EOD 50K" in o["nofl"]["text"] and o["none"]["src"] is None, (o["fl"], o["nofl"]))
    check("b. while he may not buy (12-26: roi.json holds his rule, no best buy), the rule wins over an old 'buy next' line from the PC",
          o["rule"] == {"src": "rule", "text": "No new eval until one is lost (your rule).", "slots": None} and (o["real"]["src"] == "rule") == ("best" not in roi), (o["rule"], o["real"]))
    check("b. no ledger = empty totals, no throw", o["empty"]["n"] == 0)


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    core, exts = post()
    for name, w, h in [("390", 390, 844), ("1440", 1440, 900)]:
        srv, origin = AK.serve({})
        try:
            with AK.browser() as br:
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": TA.ndjson(core, exts)})
                p.add_init_script(f"Date.now = () => {TA.NOW * 1000};")
                p.goto(f"{origin}/nq/roi.html#ledger")
                p.wait_for_function("document.querySelectorAll('#ledger .lg-row').length === 5 && /No new eval until one is lost/.test(document.getElementById('ledger').textContent)"
                                    " && window.NQ_ROI && window.NQ_ROI.ready()", timeout=60000, polling=250)
                o = p.evaluate("""() => ({ txt: document.getElementById('ledger').textContent, plans: document.querySelectorAll('#plans .rp').length,
                    best: document.getElementById('best').textContent })""")
                check(f"c. {name}: 6 ledger rows (ATLAS FUNDED $883 NT), his no-buy rule (no old 'buy next' line), the eval-economics cards still drawn",
                      "ATLAS 25K" in o["txt"] and "FUNDED" in o["txt"] and "$883 NT" in o["txt"] and "Funded slots planned" not in o["txt"] and "Rapid EOD 50K ($165" not in o["txt"] and o["plans"] >= 4
                      and "You hold 5 accounts (1 funded)" in o["best"] and "in use" not in o["best"], (o["txt"][:300], o["plans"]))
                check(f"c. {name}: no account id on the page", not re.search(r"MFFU(EV|SF)\d|\b\d{6,}\b", o["txt"]))
                check(f"c. {name}: taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                      not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (AK.taps(p)[:4], off[:3], errs[:3]))
                if os.environ.get("RL_SHOT"):
                    p.screenshot(path=os.environ["RL_SHOT"] + f"-{name}.png", full_page=True)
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
