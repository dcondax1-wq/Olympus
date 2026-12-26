"""THE MONEY TRUTH (CHARON, ASC-001 / ASC-002 / ASC-184, day-ascB 2026-12-07): tools/money/truth_build.py -> money/truth.json, read by
olympus/moneytruth.js on Home (the real-money line) and business/truth.html (the Money Truth page).
  a. builder on a synthetic tree: realized == sum(payouts.csv received_usd) to the cent; spent = confirmed expenses.csv only (drafts and
     "did you buy it?" rows listed apart, a draft equal to a confirmed row never counted twice); net = paid - spent confirmed (open and
     estimates never in it); open = PC-reported eval / funded profit only (no plan / typed number, no failed account, no BLITZ, NT-style
     funded balance vs MFFU-from-$0 both right); every projection = "ESTIMATE..." label + source + asof date; nothing PC-less = "waiting"
  b. the real repo: realized == sum of research/business/payouts.csv; spent == sum of expenses.csv; the ASC-002 draft uses only the
     owner's prices (Builder 50K $91.80, 25K $63 / $43, Rapid EOD 25K $97.20, Rapid EOD 50K $165), never a list price; the file is public-safe
     (no account key, no email, no BLITZ)
  c. CLI: --site writes <site>/money/truth.json, --print writes nothing, --accounts reads a board-style list
  d. node, the pure part: the line on a fixture renders exactly "Paid $0 · Spent $91.80 · Net -$91.80 · Open (sim) +$3,896"; an unknown part
     says "waiting for data"; no file = all four waiting; a file older than stale_after_h is stale (greyed), a fresh one is not
  e. static: Home has ONE #realMoney (data-moneytruth="line", fixed height from the first paint, taps to business/truth.html) + its loader from
     GATE_BASE; the loader fetches only money/truth.json; ES5 only; the page has one section per bucket
  f. Chromium 390 x 844 (MONEYTRUTH_NO_BROWSER=1 skips; run_area takes the browser lock): Home line text exactly the fixture's, same height
     and the shortcuts below it do not move when the numbers land (CLS 0), no sideways scroll; an old file greys it; the Money Truth page
     shows the four buckets with every estimate labelled

    python -X utf8 -m tests.test_money_truth
"""
from __future__ import annotations

import csv
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.money import truth_build as TB  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
LOADER = os.path.join(WEB, "olympus", "moneytruth.js")
PAGE_JS = os.path.join(WEB, "business", "truth.js")
RES: list = []
TMP = tempfile.mkdtemp(prefix="money_truth_test_")
OWNER_PRICES = {91.8, 63.0, 43.0, 97.2, 165.0}
LIST_PRICES = {153.0, 105.0, 162.0, 275.0}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  -> " + str(info)[:600]))


def put(rel, text):
    p = os.path.join(TMP, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text if isinstance(text, str) else json.dumps(text))
    return p


BOARD = [  # board-style rows (tools/board.py gather "accounts"); numbers made up for the test
    {"name": "Zlarior", "plan": "MFFU Builder 50K", "stage": "eval", "balance": 51000.25, "src": "PC live", "src_t": 1796670000},
    {"name": "ATLAS", "plan": "MFFU Builder 25K (funded)", "stage": "funded", "balance": 25500.5, "src": "PC live", "src_t": 1796670000},
    {"name": "Funded from zero", "plan": "MFFU Builder 25K (funded)", "stage": "funded", "balance": 300.0, "src": "PC live", "src_t": 1796670000},
    {"name": "Rapid EOD 25K", "plan": "MFFU Rapid EOD 25K", "stage": "eval", "balance": 24900.0, "src": "PC live", "src_t": 1796670000},
    {"name": "Plan only 25K", "plan": "MFFU Builder 25K", "stage": "eval", "balance": 26000.0, "src": "PLAN (owner, Nov 17)", "src_t": 1796600000},
    {"name": "Lost 25K", "plan": "MFFU Builder 25K", "stage": "failed", "balance": 24000.0, "src": "PC live", "src_t": 1796670000},
    {"name": "BLITZ 50K", "plan": "MFFU Builder 50K", "stage": "eval", "balance": 52000.0, "src": "PC live", "src_t": 1796670000},
    {"name": "No size", "plan": "", "stage": "eval", "balance": 1000.0, "src": "PC live", "src_t": 1796670000},
]


def synthetic():
    pay = put("biz/payouts.csv", "date,firm,account,requested_usd,received_usd,method,note\n"
              "2026-12-20,MyFundedFutures (MFFU),a,250,200.10,ach,\n2026-12-28,MyFundedFutures (MFFU),a,1000,800.05,ach,\n2026-12-29,X,a,100,,ach,pending\n")
    exp = put("biz/expenses.csv", "date,firm,account,type,description,amount_usd,code,note\n"
              "2026-10-19,MFFU,mffu_50k,Eval purchase,Builder 50K,91.80,c,\n2026-10-26,MFFU,mffu_25k_atlas,Eval purchase,Builder 25K,43.00,c,\n")
    dr = put("biz/expenses_draft.csv", "date,firm,account,type,description,amount_usd,code,note,status\n"
             "2026-10-19,MFFU,mffu_50k,Eval purchase,Builder 50K,91.80,c,,confirmed\n"
             "2026-10-26,MFFU,mffu_25k_atlas,Eval purchase,Builder 25K,43.00,c,,draft: owner to confirm\n"
             "2026-11-18,MFFU,mffu_25k_2,Eval purchase,Builder 25K #2,63.00,c,,draft: owner to confirm\n"
             ",MFFU,mffu_rapid50_3,Eval purchase,Rapid 50K,165.00,c,,unknown: did you buy it?\n")
    p1 = put("p1.json", {"made": "2026-12-07 20:09", "n": 1000, "rows": {"A: $1,350": {"H1": {"cash_6m_mean": 2583}, "H2": {"cash_6m_mean": 2441}, "REF": {"cash_6m_mean": 268}},
                                                                         "B: $1,600": {"H1": {"cash_6m_mean": 2731}, "H2": {"cash_6m_mean": 2528}, "REF": {"cash_6m_mean": 281}}}})
    pp = put("pp.json", {"built": "2026-11-16 02:34", "atlas": {"usd_month": {"H1": 568.0, "H2": 382.0, "REF": -2.0}}})
    return dict(payouts=pay, expenses=exp, draft=dr, payout1=p1, payout_plan=pp)


# ------------------------------------------------------------------------------------------------ a. builder
def part_builder():
    P = synthetic()
    T = TB.build(BOARD, now=1796673000, **P)
    rz, sp, op, nt = T["realized"], T["spent"], T["open"], T["net"]
    check("a. realized == sum(payouts.csv received_usd) to the cent (a row with no received amount is not paid)",
          rz["total"] == 1000.15 and rz["n"] == 2 and rz["state"] == "ok", rz)
    check("a. spent = confirmed expenses.csv only; the draft equal to a confirmed row is not counted twice; the 'did you buy it?' row is a question, in no total",
          sp["confirmed_total"] == 134.8 and sp["total"] == 134.8 and sp["draft_total"] == 63.0 and len(sp["drafts"]) == 1 and len(sp["questions"]) == 1
          and all(d["status"] == "draft: owner to confirm" for d in sp["drafts"]) and sp["questions"][0]["status"].startswith("unknown"), sp)
    check("a. net = paid - spent confirmed (open profit and estimates never in it)", nt["usd"] == round(1000.15 - 134.8, 2) and nt["state"] == "ok", nt)
    names = [i["name"] for i in op["items"]]
    prof = {i["name"]: i["profit"] for i in op["items"]}
    check("a. open = PC-reported eval / funded profit only: no plan or typed number, no failed account, no BLITZ, no size-less row",
          names == ["Zlarior", "ATLAS", "Funded from zero", "Rapid EOD 25K"], names)
    check("a. open profit = balance - start (50K / 25K); a funded NinjaTrader balance ($25,500.50) and an MFFU-from-$0 one ($300) both right; total in whole $",
          prof == {"Zlarior": 1000.25, "ATLAS": 500.5, "Funded from zero": 300.0, "Rapid EOD 25K": -100.0} and op["total"] == 1701 and op["sim"] is True
          and "NOT money" in op["label"], (prof, op["total"]))
    G = {"hold": {"until": "2027-01-05"}}
    was, held = TB.projections(P["payout1"], P["payout_plan"], goals={}, day="2026-12-10"), TB.projections(P["payout1"], P["payout_plan"], goals=G, day="2026-12-26")
    after = TB.projections(P["payout1"], P["payout_plan"], goals={}, day="2027-02-01")
    new = json.load(open(P["payout_plan"], encoding="utf-8"))
    with open(os.path.join(TMP, "pp-new.json"), "w", encoding="utf-8") as fh:
        json.dump({**new, "built": "2027-01-20 02:00"}, fh)
    back = TB.projections(P["payout1"], os.path.join(TMP, "pp-new.json"), goals={}, day="2027-02-01")
    A = json.load(open(TB.H.ATLAS, encoding="utf-8"))
    check("a. while trading is on hold (12-26: $2,441 in 6 months from Dec 7 beside the Money plan's $1,126): one estimate, the ATLAS-only month, id kept, its typical run next to the average",
          [p["id"] for p in held] == ["atlas_month"] and held[0]["usd"] == A["rows"]["H2"]["usd_month"] and held[0]["typical"] == round(A["rows"]["H2"]["p50_6m"] / 6)
          and held[0]["asof"] == A["made"] and held[0]["range"]["bad_market"] == A["rows"]["REF"]["usd_month"], held)
    check("a. the old runs stay out after the hold too, and a run made after it comes back by itself", after == held and [p["usd"] for p in back] == [382.0] and back[0]["asof"] == "2027-01-20", (after, back))
    pj = was
    check("a. every projection: label starts 'ESTIMATE', has source + asof (a date) + basis; never a total key in the file",
          len(pj) == 3 and all(p["label"].startswith("ESTIMATE") and p["source"] and DATE.match(str(p["asof"])) and "Not a promise" in p["basis"] for p in pj + held)
          and "total" not in json.dumps(pj), pj)
    check("a. the four buckets live apart: realized / spent / open / projections + net, kind + built + stale_after_h",
          T["kind"] == "olympus-money-truth" and T["built"] == 1796673000 and T["stale_after_h"] == 36 and set(T) >= {"realized", "spent", "open", "projections", "net"})
    W = TB.build(None, **P)
    check("a. no PC report: open says 'waiting for data' (total None), the other buckets still known",
          W["open"]["state"] == "waiting" and W["open"]["total"] is None and "waiting for data" in W["open"]["note"] and W["net"]["state"] == "ok")
    M = TB.build(None, **{**P, "payouts": os.path.join(TMP, "missing.csv"), "expenses": os.path.join(TMP, "missing2.csv")})
    check("a. no payouts / expenses file: realized + spent + net 'waiting' (never a made-up $0 net)",
          M["realized"]["state"] == "waiting" and M["spent"]["state"] == "waiting" and M["net"]["usd"] is None and M["net"]["state"] == "waiting")


# ------------------------------------------------------------------------------------------------ b. the real repo
def part_real():
    T = TB.build(None)
    with open(TB.PAYOUTS, encoding="utf-8") as fh:
        rec = round(sum(float(r["received_usd"]) for r in csv.DictReader(fh) if (r.get("received_usd") or "").strip()), 2)
    with open(TB.EXPENSES, encoding="utf-8") as fh:
        exp = round(sum(float(r["amount_usd"]) for r in csv.DictReader(fh) if (r.get("amount_usd") or "").strip()), 2)
    check("b. real: realized == sum(research/business/payouts.csv received_usd)", T["realized"]["total"] == rec, (T["realized"]["total"], rec))
    check("b. real: spent confirmed == sum(research/business/expenses.csv), net == paid - spent", T["spent"]["confirmed_total"] == exp and T["net"]["usd"] == round(rec - exp, 2))
    with open(TB.DRAFT, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    amts = {round(float(r["amount_usd"]), 2) for r in rows}
    check("b. ASC-002 draft: owner's prices only (91.80 / 63 / 43 / 97.20 / 165), never a list price (153 / 105 / 162 / 275)",
          amts <= OWNER_PRICES and not (amts & LIST_PRICES), amts)
    # owner 2026-12-21 answered the draft: rows now read 'confirmed <date> (in expenses.csv)' or 'not bought (owner confirmed <date>)'
    check("b. ASC-002 draft: every row is confirmed (already in expenses.csv), 'not bought' (owner answered), 'draft: owner to confirm' or 'unknown: did you buy it?'; nothing asserted",
          all(r["status"].startswith(("confirmed", "not bought (owner confirmed", "draft: owner to confirm", "unknown:")) for r in rows) and len(rows) >= 5, [r["status"] for r in rows])
    check("b. an answered row is never asked again: no 'not bought' row among the questions, no 'confirmed' row among the drafts",
          not any("Rapid EOD 50K #3" in q.get("what", "") for q in T["spent"].get("questions", [])) and not T["spent"].get("drafts"), (T["spent"].get("questions"), T["spent"].get("drafts")))
    s = json.dumps(T)
    check("b. public-safe: no account key (mffu_...), no email, no BLITZ in the built file",
          "mffu_" not in s and "@" not in s and "blitz" not in s.lower(), re.findall(r"mffu_\w+|\S+@\S+|blitz", s, re.I)[:5])
    check("b. real: every projection labelled ESTIMATE + source + asof", all(p["label"].startswith("ESTIMATE") and p["source"] and DATE.match(str(p["asof"])) for p in T["projections"]))


# ------------------------------------------------------------------------------------------------ c. CLI
def part_cli():
    site = os.path.join(TMP, "site")
    acc = put("acc.json", {"accounts": BOARD})
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = TB.main(["--site", site, "--accounts", acc])
    out = os.path.join(site, "money", "truth.json")
    T = json.load(open(out, encoding="utf-8")) if os.path.isfile(out) else {}
    check("c. --site <dir> writes <dir>/money/truth.json; --accounts reads a board-style list", rc == 0 and T.get("open", {}).get("total") == 1701, buf.getvalue()[-300:])
    before = set(os.listdir(os.path.join(site, "money")))
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = TB.main(["--print", "--out", os.path.join(TMP, "nope.json")])
    check("c. --print shows the four buckets and writes nothing", rc == 0 and "Paid" in buf.getvalue() and "Open sim" in buf.getvalue()
          and not os.path.exists(os.path.join(TMP, "nope.json")) and set(os.listdir(os.path.join(site, "money"))) == before)


# ------------------------------------------------------------------------------------------------ d. node
FIX = {"v": 1, "kind": "olympus-money-truth", "built": 1796673000, "stale_after_h": 36,
       "realized": {"state": "ok", "total": 0.0, "n": 0, "items": []},
       "spent": {"state": "ok", "total": 91.8, "confirmed_total": 91.8, "draft_total": 300.4, "drafts": [], "questions": [{}], "items": []},
       "open": {"state": "ok", "total": 3896, "items": []}, "projections": [],
       "net": {"state": "ok", "usd": -91.8}}


def node(js: str) -> str:
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    return (r.stdout or "").strip() + (r.stderr or "").strip()


def part_node():
    if not shutil.which("node"):
        check("d. node present", False, "no node")
        return
    js = (f"var M=require({json.dumps(LOADER)});var F={json.dumps(FIX)};var now=1796673000*1000;"
          "var o={};o.line=M.line(F,now).text;o.stale=M.line(F,now).stale;o.old=M.line(F,now+40*3600*1000).stale;"
          "var G=JSON.parse(JSON.stringify(F));G.open={state:'waiting',total:null,items:[]};o.wait=M.line(G,now).text;"
          "o.none=M.line(null,now).text;o.nonefoot=M.line(null,now).foot;o.foot=M.line(F,now).foot;"
          "o.u=[M.usd(0),M.usd(91.8),M.usd(-91.8),M.usd(3896,true),M.usd(1234.5),M.usd(-0.004),M.usd(null)];"
          "console.log(JSON.stringify(o));")
    out = node(js)
    try:
        o = json.loads(out.splitlines()[-1])
    except (ValueError, IndexError):
        check("d. node ran", False, out)
        return
    check("d. the fixture renders exactly 'Paid $0 · Spent $91.80 · Net -$91.80 · Open (sim) +$3,896'",
          o["line"] == "Paid $0 · Spent $91.80 · Net -$91.80 · Open (sim) +$3,896", o["line"])
    check("d. an unknown part says 'waiting for data'; no file = all four waiting + 'not built yet'",
          o["wait"].endswith("Open (sim) waiting for data") and o["none"].count("waiting for data") == 4 and "not built yet" in o["nonefoot"], (o["wait"], o["none"]))
    check("d. stale: a file 40 h old (> 36 h) is stale, a fresh one is not; the foot names the drafts to confirm",
          o["old"] is True and o["stale"] is False and "+$300.40 in purchases to confirm" in o["foot"], o)
    check("d. usd(): $0, $91.80, -$91.80, +$3,896, $1,234.50, $0 (no '-$0'), waiting for data",
          o["u"] == ["$0", "$91.80", "-$91.80", "+$3,896", "$1,234.50", "$0", "waiting for data"], o["u"])


# ------------------------------------------------------------------------------------------------ e. static
def strip_comments(js):
    return re.sub(r"/\*.*?\*/", "", re.sub(r"(?m)^\s*//.*$", "", js), flags=re.S)


def part_static():
    html = open(os.path.join(WEB, "gate", "index.html"), encoding="utf-8").read()
    ld, pj = open(LOADER, encoding="utf-8").read(), open(PAGE_JS, encoding="utf-8").read()
    page = open(os.path.join(WEB, "business", "truth.html"), encoding="utf-8").read()
    m = re.search(r'<a class="g-realm" id="realMoney"[^>]*>', html)
    check("e. Home: ONE #realMoney, data-moneytruth=line, taps to business/truth.html, a cell per bucket (.mt-paid/.mt-spent/.mt-net/.mt-open)",
          html.count('id="realMoney"') == 1 and m and 'data-moneytruth="line"' in m.group(0) and 'href="business/truth.html"' in m.group(0)
          and all(f'class="g-rm-c mt-{k}"' in html for k in ("paid", "spent", "net", "open")))
    check("e. Home: fixed height from the first paint (CLS 0) and a stale look; it sits right under Right now, before Your shortcuts",
          re.search(r"\.g-realm \{[^}]*height: \d+px", html) and ".g-realm[data-stale]" in html and html.index('id="rnow"') < html.index('id="realMoney"') < html.index('id="topSec"'))
    check("e. Home: the loader comes from GATE_BASE (works at gate/ and the site root), new tag ?v=1",
          "(window.GATE_BASE || '') + 'olympus/moneytruth.js?v=1'" in html)
    urls = re.findall(r"'([^']*\.json)'", strip_comments(ld))
    check("e. the loader reads only money/truth.json, writes nothing (no POST, no storage), no outside address",
          urls == ["money/truth.json"] and "POST" not in ld and "localStorage" not in ld and "http" not in strip_comments(ld), urls)
    code = strip_comments(ld) + strip_comments(pj)
    es6 = [p for p in (r"=>", r"\blet\s", r"\bconst\s", r"`", r"\bclass\s+\w+\s*[{e]", r"\.\.\.\w") if re.search(p, code)]
    check("e. ES5 only in moneytruth.js + business/truth.js (Safari 12)", not es6, es6)
    check("e. Money Truth page: one section per bucket, loads the loader then truth.js, text only (no innerHTML)",
          all(f'data-bucket="{b}"' in page for b in ("realized", "open", "spent", "projections")) and page.index("moneytruth.js") < page.index("truth.js?v=1")
          and "innerHTML" not in ld + pj)


# ------------------------------------------------------------------------------------------------ f. browser
def serve(truth: dict | None):
    body = None if truth is None else json.dumps(truth).encode()

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=WEB, **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.split("?")[0] == "/money/truth.json":
                if body is None:
                    self.send_error(404)
                    return
                time.sleep(0.4)                   # the numbers land after the first paint: the line must not move anything
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            return super().do_GET()

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"


def part_browser():
    if os.environ.get("MONEYTRUTH_NO_BROWSER") == "1":
        print("[SKIP] f. browser (MONEYTRUTH_NO_BROWSER=1)")
        return
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"[SKIP] f. browser ({e.__class__.__name__})")
        return
    fresh = dict(FIX, built=int(time.time()) - 600)
    old = dict(FIX, built=int(time.time()) - 40 * 3600)
    with sync_playwright() as pw:
        br = BK.launch(pw)
        for label, truth in (("fresh", fresh), ("old", old), ("missing", None)):
            s, base = serve(truth)
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, reduced_motion="reduce")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/gate/index.html?mode=terminal", wait_until="domcontentloaded")
            pg.wait_for_selector("#realMoney")
            first = pg.evaluate("() => { var r = document.getElementById('realMoney').getBoundingClientRect(); return [Math.round(r.height), Math.round(document.getElementById('topSec').getBoundingClientRect().top)]; }")
            pg.wait_for_function("() => document.getElementById('realMoney').getAttribute('data-state') !== 'loading'", timeout=15000)
            pg.wait_for_timeout(300)
            r = pg.evaluate("""() => { var b = document.getElementById('realMoney'), r = b.getBoundingClientRect();
                return { text: [].map.call(b.querySelectorAll('.g-rm-c'), function (c) { return c.querySelector('small').textContent + ' ' + c.querySelector('b').textContent; }).join(' · '),
                         h: Math.round(r.height), top: Math.round(document.getElementById('topSec').getBoundingClientRect().top), stale: b.hasAttribute('data-stale'),
                         usd: [].map.call(b.querySelectorAll('.g-rm-c'), function (c) { return c.getAttribute('data-usd'); }),
                         href: b.getAttribute('href'), wide: document.documentElement.scrollWidth, bottom: Math.round(r.bottom) }; }""")
            if label == "fresh":
                check("f. 390: the Home line reads exactly the fixture's numbers, each bucket's value in data-usd",
                      r["text"] == "Paid $0 · Spent $91.80 · Net -$91.80 · Open (sim) +$3,896" and r["usd"] == ["0", "91.8", "-91.8", "3896"] and not r["stale"], r)
                check("f. 390: CLS 0: the line's height and the shortcuts below it do not move when the numbers land; no sideways scroll; on the first screen",
                      [r["h"], r["top"]] == first and r["wide"] <= 390 and r["bottom"] <= 844, (first, r))
                check("f. the tap goes to the Money Truth page", r["href"].endswith("business/truth.html"), r["href"])
            elif label == "old":
                check("f. a 40 h old file greys the line (data-stale)", r["stale"] and "Spent $91.80" in r["text"], r)
            else:
                check("f. no file yet: all four parts say 'waiting for data', no page error, still no layout shift",
                      r["text"].count("waiting for data") == 4 and [r["h"], r["top"]] == first and not errs, (r, errs))
            if label == "fresh":
                pg.goto(base + "/business/truth.html", wait_until="domcontentloaded")
                pg.wait_for_function("() => document.querySelector('[data-bucket=\"spent\"] .mt-big').getAttribute('data-usd') !== ''", timeout=15000)
                t = pg.evaluate("""() => ({ secs: [].map.call(document.querySelectorAll('section.mt-card'), function (s) { return s.getAttribute('data-bucket'); }),
                    big: [].map.call(document.querySelectorAll('section.mt-card .mt-big'), function (b) { return b.textContent; }),
                    net: document.getElementById('netV').textContent, wide: document.documentElement.scrollWidth })""")
                check("f. Money Truth page at 390: the four buckets in order with their own numbers, net = paid - spent, no sideways scroll",
                      t["secs"] == ["realized", "open", "spent", "projections"] and t["big"] == ["$0", "+$3,896", "$91.80"] and t["net"] == "-$91.80" and t["wide"] <= 390, t)
            ctx.close()
            s.shutdown()
        br.close()


def main():
    try:
        part_builder()
        part_real()
        part_cli()
        part_node()
        part_static()
        part_browser()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
