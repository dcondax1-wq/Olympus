"""PAYOUT READINESS card + ORDER PROBLEM banner (e6-prop 2026-12-03). The PC's status post carries two blocks no phone card read:
"pr" (engine/payout_ready: per account $ to pass / to the next payout / to every MFFU limit + one plain line, lv ok / warn / bad) and
"op" (tools/pc_report.order_problems: {lane: [t, reason]}, the last order problem per NinjaTrader lane). tools/web_public/nq/prcore.js
draws a compact "Payout readiness" card on NQ Accounts and a red banner on the NQ home while a problem is < 24 h old. Offline.
  a. static: prcore.js textContent only, GET only, no storage, no outside address; both pages carry the mount + the script
  b. node: prRows on the REAL engine/payout_ready.build output (the accounts-screen fixture: 5 accounts), the lines coloured by lv;
     opBanner: < 24 h shown (newest first, account names from the lane tags, Rapid #2 / #3 too), older hidden, BLITZ (acctc) hidden,
     ids scrubbed, junk input -> null
  c. Playwright 390 + 1440: Accounts shows the card (5 rows, red / gold / mint), the NQ home shows the red banner; an old "op" = no
     banner; taps >= 44 px, no sideways scroll, nothing off the site, no console error
    python -X utf8 -m tests.test_prop_cards
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests.test_accounts_screen import NOW, ndjson, post  # noqa: E402

check = AK.check
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")


def fixture(op_age_h=2.0):
    """(core, exts): the accounts-screen post + "pr" built by the real engine + "op" (Rapid #3's ATLAS lane `op_age_h` ago, BLITZ's
    account C 1 h ago, the 50K 30 h ago)"""
    from engine import payout_ready as PR
    core, exts = post()
    merged = dict(core)
    merged.update(exts[0]["x"])
    exts[0]["x"]["pr"] = PR.build(merged, now=NOW)
    exts[0]["x"]["op"] = {"acctr3": [int(NOW - op_age_h * 3600), "entry rejected by NinjaTrader: order MFFUEV12345678 not filled"],
                          "acctc": [int(NOW - 3600), "BLITZ stop moved"], "lit": [int(NOW - 30 * 3600), "stop moved by hand"]}
    return core, exts


def part_a():
    js = AK.read(os.path.join(NQ, "prcore.js"))
    bad = r"\.innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|https?://|method:|XMLHttpRequest|WebSocket|sendBeacon|document\.cookie|localStorage|sessionStorage"
    check("a. prcore.js: textContent only, GET only, no storage, no outside address", not re.search(bad, js) and "textContent" in js, re.findall(bad, js)[:4])
    acc, home = AK.read(os.path.join(NQ, "accounts.html")), AK.read(os.path.join(NQ, "index.html"))
    check("a. NQ Accounts carries <section id=prCard hidden> + prcore.js after the feed; NQ home <section id=opBanner role=alert hidden> + prcore.js",
          'id="prCard"' in acc and acc.index("nqfeed.js") < acc.index("prcore.js") and 'id="opBanner" role="alert" hidden' in home
          and home.index("nqfeed.js") < home.index("prcore.js"))
    css = AK.read(os.path.join(NQ, "prop.css"))
    check("a. prop.css: NQ Summit (#0f1012, gold #4baff1, mint #77db89; no violet), no brown / olive",
          all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"olive|brown|marble", css, re.I))


HARNESS = r"""
const fs = require('fs');
const P = require(process.argv[2]), IN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), out = {};
out.rows = P.prRows(IN.lite);
out.card = P.prCard(IN.lite, IN.now);
out.op = P.opBanner(IN.lite, IN.now);
out.opOld = P.opBanner(IN.old, IN.now);
out.junk = [P.opBanner(null, IN.now), P.opBanner({ op: 'x' }, IN.now), P.opBanner({ op: { lit: [null, 'x'], atlas: 'bad' } }, IN.now), P.prRows({ pr: { a: 'x' } }), P.prCard(null, IN.now)];
out.lanes = ['lit', 'atlas', 'acctb', 'acctr', 'acctr2', 'acctr3', 'rapid', 'rapid2', 'rapid3', 'b25k_2', 'b25k_2x', 'acctc', 'blitzlane', 'new_#', 'acctrb', 'acctrb2', 'acctrb3', 'acct_rb3'].map(P.laneName);
process.stdout.write(JSON.stringify(out));
"""


def part_b():
    exe = shutil.which("node")
    if not exe:
        print("  (node not installed: part b skipped)")
        return
    core, exts = fixture()
    lite = dict(core); lite.update(exts[0]["x"])
    old = copy.deepcopy(lite); old["op"] = {"acctr3": [NOW - 25 * 3600, "entry rejected"]}
    tmp = tempfile.mkdtemp(prefix="prop-")
    try:
        hp, ip = os.path.join(tmp, "h.cjs"), os.path.join(tmp, "in.json")
        open(hp, "w", encoding="utf-8").write(HARNESS)
        json.dump({"lite": lite, "old": old, "now": NOW}, open(ip, "w", encoding="utf-8"))
        r = subprocess.run([exe, hp, os.path.join(NQ, "prcore.js"), ip], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-1500:])
        return
    o = json.loads(r.stdout)
    rows = o["rows"]
    check("b. prRows on the real payout_ready output: 5 accounts, worst first, lv kept (Rapid red, 25K #2 gold, rest mint), the name said once",
          [x["name"] for x in rows] == ["Rapid EOD 25K", "Zlarior 25K #2", "ATLAS 25K funded", "Zlarior 50K", "Rapid EOD 25K #2"]
          and [x["lv"] for x in rows] == ["bad", "warn", "ok", "ok", "ok"] and rows[0]["line"].startswith("$1,500 to pass")
          and rows[2]["stage"] == "Funded" and "payout #1 ($1,000)" in rows[2]["line"], rows)
    c = o["card"] or {}
    check("b. prCard: level red, '1 account near a limit', no age note on a 4-minute-old post", c.get("level") == "bad" and c.get("sum") == "1 account near a limit" and c.get("age") == "", c)
    b = o["op"] or {}
    check("b. opBanner: the Rapid EOD 25K #3 problem 2 h ago (red); BLITZ's account C hidden; the 30 h old 50K one left out; the account id scrubbed",
          b.get("level") == "bad" and b.get("title") == "Order problem on Rapid EOD 25K #3 (2 h ago)" and len(b.get("lines") or []) == 1
          and "MFFUEV" not in json.dumps(b) and "12345678" not in json.dumps(b) and "BLITZ" not in json.dumps(b), b)
    check("b. an order problem 25 h old: no banner; junk input: no banner / no rows, never a throw", o["opOld"] is None and o["junk"] == [None, None, None, [], None], (o["opOld"], o["junk"]))
    check("b. lane names: lit / atlas / acctb / acctr(2/3) / rapid(2/3) / b25k_2(x); BLITZ lanes (acctc, blitz*, BLITZ on the Rapids acctrb*) hidden",
          o["lanes"] == ["Zlarior 50K", "ATLAS 25K funded", "ATLAS 25K funded", "Rapid EOD 25K", "Rapid EOD 25K #2", "Rapid EOD 25K #3", "Rapid EOD 25K",
                         "Rapid EOD 25K #2", "Rapid EOD 25K #3", "Zlarior 25K #2", "Zlarior 25K #2", None, None, "New #", None, None, None, None], o["lanes"])


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    at = dt.datetime.fromtimestamp(NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    srv, origin = AK.serve({"/home.json": None})
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (1440, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": ndjson(*fixture())})
                p.goto(f"{origin}/nq/accounts.html?at={at}")
                p.wait_for_function("!document.getElementById('prCard').hidden && document.querySelectorAll('#prCard .pr-row').length", timeout=60000)
                p.wait_for_timeout(500)
                o = p.evaluate("""() => { const b = document.getElementById('prCard'), rows = [...b.querySelectorAll('.pr-row')];
                    return { lv: b.dataset.level, n: rows.length, lvs: rows.map((r) => r.dataset.lv), txt: b.textContent,
                             col: rows.map((r) => getComputedStyle(r.querySelector('.pr-ln')).color), w: b.getBoundingClientRect().width }; }""")
                check(f"c. {w} px Accounts: the Payout readiness card, 5 rows coloured red / amber / mint by lv",
                      o["n"] == 5 and o["lv"] == "bad" and o["lvs"] == ["bad", "warn", "ok", "ok", "ok"] and "Payout readiness" in o["txt"]
                      and o["col"][2] == "rgb(119, 219, 137)" and o["col"][1] == "rgb(241, 152, 75)", o)
                check(f"c. {w} px Accounts: taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                      not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (AK.taps(p)[:4], off[:3], errs[:3]))
                ctx.close()
                for name, age in (("fresh", 2.0), ("old", 25.0)):
                    ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": ndjson(*fixture(op_age_h=age))})
                    p.goto(f"{origin}/nq/?welcome=0&intro=0&at={at}")
                    if name == "fresh":
                        p.wait_for_function("!document.getElementById('opBanner').hidden", timeout=60000)
                    else:
                        p.wait_for_function("window.NQ_PR && document.readyState === 'complete'", timeout=60000)
                        p.wait_for_timeout(3000)
                    o = p.evaluate("() => { const b = document.getElementById('opBanner'), r = b.getBoundingClientRect(); return { hidden: b.hidden, txt: b.textContent, top: r.top + scrollY, w: r.width }; }")
                    if name == "fresh":
                        check(f"c. {w} px NQ home: the red banner names Rapid EOD 25K #3, near the top, inside the screen",
                              not o["hidden"] and "Order problem on Rapid EOD 25K #3 (2 h ago)" in o["txt"] and o["w"] <= w and "BLITZ" not in o["txt"], o)
                        check(f"c. {w} px NQ home: no sideways scroll, nothing off the site, no console error from the banner",
                              AK.no_sideways(p) and not off and not [e for e in errs if "prcore" in e or "NQ_PR" in e], (off[:3], errs[:3]))
                    else:
                        check(f"c. {w} px NQ home: a 25 h old order problem -> no banner", o["hidden"], o)
                    ctx.close()
    finally:
        srv.shutdown()


def main():
    part_a()
    part_b()
    if "--static" not in sys.argv:
        part_c()
    AK.finish()


if __name__ == "__main__":
    main()
