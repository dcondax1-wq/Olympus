"""PAYOUT TRACKER PAGE (h6-payouts 2026-12-02): nq/payouts.html, nq/payoutscore.js, nq/payouts.js, the NQ page's More door.

    python -X utf8 -m tests.test_payouts_page [--static]

  a. static: textContent only, GET only, no storage, no outside address, OLYMPUS NIGHT, >= 12 px text; ONE door in the More card
  b. core (node, the real business/payoutcoach.js): ATLAS funded = profit $883, buffer $1,100, first payout at MFFU's minimum line
     $1,350 (owner's first_at_min), $467 to go, best day %, 3 of 2 days, earliest request day, history from the PC tracker;
     a funded Rapid EOD = $500 min over the $1,100 buffer, 90% split, no consistency rule; evals sorted by $ to pass with the
     Rapid's 30% best-day rule; BLITZ never listed; a missing field is named
  c. browser 390 x 844 and 1440 x 900: hero, funded card, eval bars; taps >= 44 px, no sideways scroll, no console error, nothing off site
  d. no PC post at all (a fresh phone, the PC off past ntfy's 12 h; day-1218-themes): the page is built from the last PC report the site
     published (board/board.json, payoutscore.js fromBoard), labelled with its time, read only: ATLAS $532 from $0, the $1,350 first-payout
     line, NOT YET, days / best day named as not in the report; the hidden bot, a plan-only row and a row from the future left out;
     no board file -> the waiting line stays (nothing made up)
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
const board = JSON.parse(process.argv[3]), snap = C.fromBoard(board, %d), S = C.model(snap, null, coach, "%s");
const over = C.model(C.fromBoard({ accounts: [{ key: 'f2', name: 'Builder 25K funded', plan: 'MFFU Builder 25K', stage: 'funded', balance: 26500, src: 'PC last report', src_t: 1797555364, pc: ['f2'] }] }, %d), null, coach, "%s");
const none = [C.fromBoard(null), C.fromBoard({ accounts: [] }), C.fromBoard({ accounts: [{ key: 'p', name: 'P', plan: 'MFFU Builder 25K', balance: null, src: 'plan', plan_only: true }] })];
console.log(JSON.stringify({ M, rap, miss, snap, S, over, none }));
"""


# day-1218-themes: the Board's published copy (board/board.json) as tools/board.py publish writes it: the PC's last report per account
SNAP_T = 1797555364                                 # Thu, Dec 17 2026, 7:56 PM New York
SNAP_NOW = SNAP_T + 50000                           # Fri morning: the PC is off, ntfy's 12 h are over
BOARD = {"v": 1, "kind": "olympus-board", "t": SNAP_NOW, "src": "cloud", "pc": {"t": None, "stale": True}, "accounts": [
    {"key": "zlarior", "name": "Zlarior", "plan": "MFFU Builder 50K", "status": "live", "stage": "eval", "balance": 51456.04, "room": 1376.94, "floor": 50079.1,
     "to_pass": 1543.96, "target_balance": 53000.0, "src": "PC last report", "src_t": SNAP_T - 6, "pc": ["mffu50k_eval", "lit"], "chip": "eval", "plan_only": False},
    {"key": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K (funded)", "status": "live", "stage": "funded", "balance": 25532.06, "room": 649.1, "floor": 24882.96,
     "to_pass": None, "src": "PC last report", "src_t": SNAP_T - 6, "pc": ["atlas", "acct_b"], "chip": "funded", "plan_only": False},
    {"key": "rapid2", "name": "Rapid EOD 25K (#2)", "plan": "", "status": "live", "stage": "eval", "balance": 24888.86, "room": 869.0, "to_pass": 1611.14,
     "src": "PC last report", "src_t": SNAP_T, "pc": [], "not_in_plan": True, "chip": "eval", "plan_only": False},
    {"key": "blitz", "name": "BLITZ", "plan": "paper", "stage": "eval", "balance": 50300.0, "src": "PC last report", "src_t": SNAP_T, "pc": ["acct_c"]},
    {"key": "plan25", "name": "Builder 25K (planned)", "plan": "MFFU Builder 25K", "stage": "eval", "balance": None, "src": "plan", "plan_only": True},
    {"key": "late", "name": "Clock ahead", "plan": "MFFU Builder 25K", "stage": "eval", "balance": 25100.0, "src": "PC last report", "src_t": SNAP_NOW + 86400, "pc": ["late"]}]}


def node(li):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.mjs")
        open(p, "w").write(HARNESS % (os.path.join(NQ, "payoutscore.js").replace("\\", "/"), COACH.replace("\\", "/"), TODAY, TODAY, TODAY, SNAP_NOW, TODAY, SNAP_NOW, TODAY))
        r = subprocess.run(["node", p, json.dumps(li), json.dumps(BOARD)], capture_output=True, text=True, timeout=60)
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
          all(c in css for c in ("#0f1012", "#1a1b1e", "#2a2d31", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"olive|brown|marble", css, re.I)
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
    part_d_node(o)


def part_d_node(o):
    sn, S = o.get("snap") or {}, o.get("S") or {}
    acc = sn.get("accounts") or []
    check("d. fromBoard: the PC's last report = 3 accounts (Zlarior 50K, ATLAS funded, Rapid #2), newest time kept; BLITZ, a plan-only row and a row from the future left out",
          sn.get("t") == SNAP_T and [a["id"] for a in acc] == ["mffu50k_eval", "atlas", "rapid2"] and all(a.get("snap") and a.get("src") == "PC last report" for a in acc)
          and not any(re.search(r"blitz|acct_c|late|plan25", a["id"] + a["name"], re.I) for a in acc), sn)
    F = S.get("funded") or []
    a = F[0] if F else {}
    check("d. ATLAS from the last report: profit $532 (from $0), buffer $1,100, the first payout at MFFU's minimum line $1,350, $818 to go, NOT YET, $0 to ask",
          [f["id"] for f in F] == ["atlas"] and abs((a.get("profit") or 0) - 532.06) < 0.01 and a.get("buffer") == 1100 and a.get("line") == 1350 and a.get("first_at_min")
          and a.get("verdict") == "not_yet" and a.get("request") == 0 and any("$818" in w for w in a.get("why", [])) and a.get("snap"), a)
    check("d. ATLAS: what the report cannot say is named, never made up: days this cycle and the best day missing, no earliest day, no best-day %, 5 payouts left (the plan's record)",
          a.get("missing") == ["days traded this cycle", "the best day"] and a.get("days") is None and a.get("earliest") is None and a.get("cons") is None
          and a.get("payouts_left") == 5, a)
    E = S.get("evals") or []
    r = {e["id"]: e for e in E}
    check("d. evals from the report, sorted by $ to pass: Zlarior 50K $1,544 ($1,456 of $3,000), Rapid #2 $1,611 (its target from balance + to pass, the Rapid plan from its name)",
          [e["id"] for e in E] == ["mffu50k_eval", "rapid2"] and abs(r["mffu50k_eval"]["to_pass"] - 1543.96) < 0.01 and abs(r["mffu50k_eval"]["profit"] - 1456.04) < 0.01
          and r["rapid2"]["plan"] == "Rapid EOD 25K" and abs(r["rapid2"]["to_pass"] - 1611.14) < 0.01 and r["rapid2"]["name"] == "Rapid EOD 25K (#2)", [(e["id"], e["to_pass"], e["plan"]) for e in E])
    ov = ((o.get("over") or {}).get("funded") or [{}])[0]
    check("d. a funded account over the line in an old report: CHECK ON MFFU, $0 asked from here (the days and the 50% rule come with the next post)",
          ov.get("verdict") == "check" and ov.get("request") == 0 and ov.get("profit") == 1500 and "next post" in " ".join(ov.get("why", [])), ov)
    check("d. no board, an empty one or plan rows only -> nothing (the page keeps the waiting line)", o.get("none") == [None, None, None], o.get("none"))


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


def part_d_browser():
    try:
        import playwright  # noqa: F401
    except ImportError:
        return
    for name, board in (("report", json.dumps(BOARD)), ("none", None)):
        srv, origin = AK.serve({"/board/board.json": board})
        try:
            with AK.browser() as br:
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": ""})
                p.add_init_script(f"Date.now = () => {SNAP_NOW * 1000};")
                p.goto(f"{origin}/nq/payouts.html")
                want = "snap" if board else "empty"
                p.wait_for_function(f"document.getElementById('app').dataset.state === '{want}'", timeout=60000, polling=250)
                p.wait_for_timeout(300)
                o = p.evaluate("""() => ({ chip: document.getElementById('src').textContent, hero: document.getElementById('hero').textContent,
                    f: document.querySelectorAll('#funded .po-card').length, e: document.querySelectorAll('#evals .po-card').length,
                    atlas: (document.getElementById('f-atlas') || {}).textContent || '', body: document.body.textContent,
                    funded: document.getElementById('funded').textContent })""")
                if board:
                    check("d. 390: no PC post -> the last PC report, labelled 'Last PC report Dec 17, 7:56 PM' and read only; ATLAS $532 of the $1,350 line, NOT YET, the best day and what it asks for; 2 eval cards",
                          o["chip"] == "Last PC report Dec 17, 7:56 PM" and "The bot is off: last PC report, Dec 17, 7:56 PM" in o["hero"]
                          and "Best day $676" in o["hero"] and "half the profit or less" in o["hero"] and "$1,352" in o["hero"]      # 2 x $676: MFFU's 50% rule and o["f"] == 1 and o["e"] == 2
                          and "$532" in o["atlas"] and "$1,350" in o["atlas"] and "NOT YET" in o["atlas"] and "127%" in o["atlas"]                    # $676 of $532
                          and "after the 1st trade" not in o["atlas"], o)
                    check("d. 390: never the hidden bot, an account id or a row from the future; taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                          not re.search(r"BLITZ|acct_|Clock ahead|planned|MFFU(EV|SF)\d", o["body"]) and not AK.taps(p) and AK.no_sideways(p) and not off and not errs,
                          (re.findall(r"BLITZ|acct_|Clock ahead|planned", o["body"]), AK.taps(p)[:3], off[:2], errs[:3]))
                else:
                    check("d. 390: no PC post and no published report -> the waiting line stays ('Waiting for the PC'), $0 nowhere invented",
                          o["chip"] == "Waiting for the PC" and "Waiting for the PC post" in o["funded"] and o["f"] == 0 and o["e"] == 0 and not errs, o)
                ctx.close()
        finally:
            srv.shutdown()


def main():
    part_a()
    part_b()
    if "--static" not in sys.argv:
        part_c()
        part_d_browser()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
