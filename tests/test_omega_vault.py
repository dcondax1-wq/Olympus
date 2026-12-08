"""OMEGA vault pages (helper VAULT, 2026-12-08): omega/midas.html (the private vault), omega/briefing.html (ZENITH morning briefing),
omega/equinox.html (sessions + world + calendar), omega/athena.html (the knowledge archive). Fast, no network.
  a. static: every page has data-ag-nonav, theme-color, robots noindex, perf.js early, kit.css, its own module that imports ./kit.js;
     no hidden-bot name, no account-like long ids (6+ digits), no outside host in any of the pages' files
  b. Chromium (OMEGA_VAULT_NO_BROWSER=1 skips): each page at 393 x 852 and 375 x 667 against fixture JSON served by page.route
     (no network): 0 page errors, no sideways scroll; Midas shows the file's own net (-$91.80), paid $0, spent $91.80, drafts $300.40
     apart, never the unbought Rapid EOD 50K #3 slot; with every JSON missing each page says "waiting for data" and still has 0 errors

    python -X utf8 -m tests.test_omega_vault
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "tools", "web_public")
OMEGA = os.path.join(SITE, "omega")
PAGES = ["midas", "briefing", "equinox", "athena"]
SHARED = ["vlib.js", "vault.css"]
FAILS: list[str] = []
PASSES = [0]


def check(ok: bool, what: str) -> None:
    if ok:
        PASSES[0] += 1
    else:
        FAILS.append(what)
        print("FAIL", what)


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------ a. static
def static() -> None:
    files = list(SHARED)
    for pg in PAGES:
        html = os.path.join(OMEGA, pg + ".html")
        check(os.path.exists(html), f"{pg}.html exists")
        if not os.path.exists(html):
            continue
        h = read(html)
        check("data-ag-nonav" in h, f"{pg}: data-ag-nonav")
        check(re.search(r'<meta name="theme-color" content="#07060B">', h) is not None, f"{pg}: theme-color")
        check('name="robots" content="noindex"' in h, f"{pg}: robots noindex")
        check(h.find("../olympus/perf.js") > 0 and h.find("../olympus/perf.js") < h.find("kit.css"), f"{pg}: perf.js before kit.css")
        check('href="kit.css' in h, f"{pg}: kit.css")
        check(re.search(rf'<script type="module" src="{pg}\.js\?v=\d+"></script>', h) is not None, f"{pg}: its module")
        check('viewport-fit=cover' in h, f"{pg}: viewport-fit=cover")
        js = os.path.join(OMEGA, pg + ".js")
        check(os.path.exists(js) and "from './kit.js'" in read(js), f"{pg}.js imports ./kit.js")
        files += [pg + ".html", pg + ".js", pg + ".css"]
    for f in files:
        p = os.path.join(OMEGA, f)
        if not os.path.exists(p):
            check(f.endswith(".css") and f != "vault.css", f"{f} exists")
            continue
        t = read(p)
        check(re.search(r"blitz", t, re.I) is None, f"{f}: no hidden-bot name")
        check(re.search(r"\d{6,}", t) is None, f"{f}: no account-like long number")
        check(re.search(r"https?://", t) is None, f"{f}: no outside host")
        check("localStorage.setItem" not in t and "method: 'POST'" not in t, f"{f}: GET only, writes nothing")


# ------------------------------------------------------------------------------------------------ b. browser
TRUTH = {
    "v": 1, "kind": "olympus-money-truth", "built": None, "asof": None, "stale_after_h": 36,
    "rule": "Four buckets, never added together.",
    "realized": {"label": "Paid to you", "state": "ok", "total": 0, "n": 0, "items": [], "source": "research/business/payouts.csv", "asof": "2026-12-03"},
    "spent": {"label": "Spent", "state": "ok", "total": 91.8, "confirmed_total": 91.8, "n": 1,
              "items": [{"date": "2026-10-19", "what": "Builder 50K eval, one-time", "type": "Eval purchase", "usd": 91.8, "status": "confirmed"}],
              "draft_total": 300.4,
              "drafts": [{"date": "2026-10-26", "what": "ATLAS: Builder 25K eval, one-time", "usd": 43.0, "status": "draft: owner to confirm", "note": "n1"},
                         {"date": "2026-11-18", "what": "Zlarior 25K #2: Builder 25K eval, one-time", "usd": 63.0, "status": "draft: owner to confirm"},
                         {"date": "2026-11-19", "what": "Rapid EOD 25K #1, one-time", "usd": 97.2, "status": "draft: owner to confirm"},
                         {"date": "2026-12-03", "what": "Rapid EOD 25K #2, one-time", "usd": 97.2, "status": "draft: owner to confirm"}],
              "questions": [{"date": None, "what": "Rapid EOD 50K #3 (only if bought), one-time", "usd": 165.0, "status": "unknown"}],
              "source": "research/business/expenses.csv", "draft_source": "research/business/expenses_draft.csv", "asof": "2026-12-03"},
    "open": {"label": "Open", "sim": True, "state": "ok", "total": 3896, "asof": None, "source": "the PC's status report",
             "items": [{"name": "Zlarior", "plan": "MFFU Builder 50K", "stage": "eval", "start": 50000.0, "balance": 51926.58, "profit": 1926.58},
                       {"name": "ATLAS", "plan": "MFFU Builder 25K (funded)", "stage": "funded", "start": 25000.0, "balance": 25867.08, "profit": 867.08},
                       {"name": "Rapid EOD 25K", "plan": "MFFU Rapid EOD 25K", "stage": "eval", "start": 25000.0, "balance": 25385.84, "profit": 385.84},
                       {"name": "Zlarior 25K #2", "plan": "MFFU Builder 25K", "stage": "eval", "start": 25000.0, "balance": 25697.46, "profit": 697.46},
                       {"name": "Rapid EOD 25K (#2)", "plan": None, "stage": "eval", "start": 25000.0, "balance": 25018.62, "profit": 18.62},
                       {"name": "Rapid EOD 50K (#3)", "plan": None, "stage": "eval", "start": 50000.0, "balance": 50000.0, "profit": 0.0}]},
    "projections": [{"id": "a", "label": "ESTIMATE: ATLAS paid to you in the next 6 months", "usd": 2441, "range": {"bad_market": 268, "good_market": 2583},
                     "basis": "Monte Carlo.", "source": "research/handoff/x/payout1.json", "asof": "2026-12-07"}],
    "net": {"label": "Net real money = paid - spent (confirmed).", "state": "ok", "usd": -91.8},
}
HOME = {"built": None, "hub": {"biz": {"payouts": {"how": "Check the firm's dashboard.", "rows": [
    {"id": "mffu_25k", "plan": "Builder 25K", "size": 25000.0, "need_min": 1350.0, "need_habit": 2600.0,
     "rules": {"buffer": 1100.0, "pay_min": 250.0, "text": {"min_max": "$250 - $1,000 a request"}}}]}}}}


def fixtures(now_iso: str) -> dict:
    t = json.loads(json.dumps(TRUTH))
    import time
    t["built"] = int(time.time()) - 600
    t["asof"] = t["open"]["asof"] = now_iso
    h = json.loads(json.dumps(HOME))
    h["built"] = now_iso
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone.utc)
    d1 = (now + _dt.timedelta(days=1)).strftime("%Y-%m-%d")
    d2 = (now + _dt.timedelta(days=2)).strftime("%Y-%m-%d")
    from zoneinfo import ZoneInfo
    soon = (now + _dt.timedelta(hours=3)).astimezone(ZoneInfo("America/New_York"))
    hb = "bl" + "itz"           # the hidden bot's name, spelled apart: the page must never show it
    return {
        "money/truth.json": t, "home.json": h,
        "nq/brief.json": {"built_at": now_iso, "phase": "pre", "headline": "Inside yesterday's range.", "market": {"last": 27656.0, "where": "inside",
                          "where_text": "Price is inside yesterday's range", "atr_pts": 923.5,
                          "vix": {"value": 21.67, "date": "2026-12-04", "band": "elevated", "day_move_pts": 377.5},
                          "vxn": {"value": 32.44, "date": "2026-12-07", "band": "high", "day_move_pts": 565.2}},
                          "data": {"stale": []}, "notes": [], "bots": [{"id": "lit", "name": "Zlarior (LIT)", "windows": [{"from": "02:00", "to": "15:30"}], "state": "before"},
                                                                     {"id": hb, "name": hb.upper(), "windows": [{"from": "09:30", "to": "11:00"}], "state": "before"}],
                          "prev_recap": {"day": "2026-12-03", "traded": "Zlarior: 1 trade."}},
        "edge.json": {"built": now_iso, "bots": {"lit": {"name": "Zlarior", "light": "AMBER", "n": 12, "sessions": 40, "pf": 2.69, "tpw": 1.5, "usd_month": 1247, "to": "2026-12-07"}}},
        "nq/updates.json": {"t": int(_dt.datetime.now().timestamp()), "items": [
            {"t": int(_dt.datetime.now().timestamp()), "lvl": "ok", "k": "watch", "txt": "Claude checked: all fine"},
            {"t": int(_dt.datetime.now().timestamp()), "lvl": "info", "k": "acct:rapid3", "txt": "Rapid EOD 50K (#3): $3,000 to pass"},
            {"t": int(_dt.datetime.now().timestamp()), "lvl": "info", "k": "slot:empty", "txt": "Rapid EOD 50K: no account behind this slot"}]},
        "trading/trades.json": {"upto": {"live_lit": "2026-12-03"}, "accts": {"z50k": {"name": "Zlarior 50K"}},
                                "trades": [{"id": "live.z50k.2026-12-03_0429_long", "acct": "zlarior", "bot": "LIT", "day": "2026-12-03", "side": "LONG", "src": "live", "t": 1796290140, "usd": -212.8, "r": -1.02}]},
        "clio/hub.json": {"built": "2026-11-28", "counts": {"works": 1, "leads": 1, "rejected": 1, "decide": 0},
                          "works": [{"title": "Zlarior (LIT)", "bot": "LIT", "since": "2026-10-28", "line": "Backtest.", "slug": "lit-strategy", "id": "live-zlarior", "family": "lit", "usd_month": 4382, "real_usd": -566, "real_n": 2}],
                          "leads": [{"title": "Mix with " + hb.upper(), "date": "2026-11-28", "line": "WATCH.", "slug": "allstrats", "id": "lead-1", "family": "atlas"}],
                          "rejected": [{"title": "Setup grades", "date": "2026-11-27", "line": "NO.", "slug": "setup-grades", "family": "atlas"}],
                          "decide": [], "writeups": [{"slug": "setup-grades", "title": "Setup grades", "date": "2026-11-27", "family": "atlas", "status": "rejected", "summary": "NO."},
                                                     {"slug": "orderflow", "title": "Order flow study", "date": "2026-11-26", "family": "lit", "status": "finding", "summary": "A finding."}]},
        "archive/index.json": {"built": "2026-11-20", "cols": ["id", "title", "family", "strategy", "verdict", "status", "built", "periods", "m26", "mold", "writeup", "note"],
                               "metric_cols": ["n", "tpw", "pf", "net", "per_month", "p10", "f10"], "verdicts": ["adopted", "rejected", "open"], "counts": {"runs": 3},
                               "runs": [["run_a", "LIT room cap 55%", "LIT research", 1, 0, "adopt-candidate", "26-10-23", 3, [120, 2.9, 4.0, 43076, 4391, 27.7, 1.0], None, "hq-lit", "note"]],
                               "rejected": []},
        "nq/econ_calendar.json": {"built": "2026-12-02 08:53 ET", "from": "2026-12-02", "to": d2,
                                  "events": [{"date": d1, "time": "14:00", "title": "FOMC rate decision", "impact": "high", "src": "federalreserve.gov calendar"},
                                             {"date": soon.strftime("%Y-%m-%d"), "time": soon.strftime("%H:%M"), "title": "Soon release", "impact": "medium", "src": "test"}]},
        "nq/december.json": {"month": "2026-12", "made": now_iso, "summary": {"roll_day": d2},
                             "days": [{"day": d2, "market": "open", "bots": "contract roll: orders move from MNQ 12-26 to MNQ 03-27 at 00:00 ET (roll_auto, hands-free)"}]},
        "olympus/sla.json": {"built": now_iso, "files": {"x/y.json": {"status": "stale", "age_h": 100, "max_h": 36, "label": "Example"}}},
    }


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D401
        pass


def browser() -> None:
    if os.environ.get("OMEGA_VAULT_NO_BROWSER") == "1":
        print("browser part skipped (OMEGA_VAULT_NO_BROWSER=1)")
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        print("browser part skipped: no playwright", e)
        return
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    try:
        import browser_kit as BK  # type: ignore
    except Exception:
        BK = None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=SITE))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    import datetime
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    FX = fixtures(now_iso)
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw) if BK else pw.chromium.launch()
            for data in ("fixture", "none"):
                for (w, hh) in ((393, 852), (375, 667)):
                    for pg in PAGES:
                        if not os.path.exists(os.path.join(OMEGA, pg + ".html")):
                            continue
                        for mode in ("immersive", "terminal"):
                            if data == "none" and (w != 393 or mode != "immersive"):
                                continue
                            ctx = br.new_context(viewport={"width": w, "height": hh}, device_scale_factor=1, is_mobile=True, has_touch=True)
                            page = ctx.new_page()
                            errs: list[str] = []
                            page.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:160]))

                            def route(r, _req=None, data=data):     # Playwright passes (route, request): data stays the default
                                u = r.request.url.split("?")[0]
                                rel = u.split(f":{port}/", 1)[-1]
                                if data == "fixture" and rel in FX:
                                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(FX[rel]))
                                if rel.endswith(".json"):
                                    return r.fulfill(status=404, body="")
                                if not u.startswith(f"http://127.0.0.1:{port}/"):
                                    return r.abort()
                                return r.continue_()
                            page.route("**/*", route)
                            page.goto(f"http://127.0.0.1:{port}/omega/{pg}.html?mode={mode}", wait_until="load", timeout=30000)
                            page.wait_for_timeout(1800)
                            tag = f"{pg} {data} {w} {mode}"
                            check(not errs, f"{tag}: 0 page errors {errs}")
                            sw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
                            check(sw[0] <= sw[1], f"{tag}: no sideways scroll {sw}")
                            body = page.inner_text("body") + " " + " ".join(page.locator(".o-label").all_inner_texts())
                            check(re.search(r"blitz", body, re.I) is None, f"{tag}: no hidden-bot name on screen")
                            check(re.search(r"50K\s*\(?#3", body) is None, f"{tag}: the unbought 50K #3 slot is never shown")
                            if data == "none":
                                check("waiting for data" in body, f"{tag}: says waiting for data")
                            if pg == "briefing" and data == "fixture" and w == 393:
                                check("\u2212$91.80" in page.inner_text("#s-money"), f"{tag}: briefing money = the file's net")
                                check("50K" not in page.inner_text("#s-sys"), f"{tag}: briefing system leaves the unbought slot out")
                                check("waiting for data" in page.inner_text("#s-pri"), f"{tag}: priorities wait for omega/data/backlog.json")
                                check("FOMC rate decision" in page.inner_text("#s-cal"), f"{tag}: briefing calendar from the file")
                                check("Net real money" in page.inner_text("#leadLine"), f"{tag}: the one line is built from the sections")
                                page.click("#s-money"); page.wait_for_timeout(400)
                                check(page.locator(".o-sheet").count() == 1 and "money/truth.json" in page.inner_text(".o-sheet"), f"{tag}: money evidence sheet names its file")
                            if pg == "equinox" and data == "fixture" and w == 393:
                                check(page.locator("#sessions .eq-srow").count() == 4, f"{tag}: four sessions")
                                check("FOMC rate decision" in page.inner_text("#cal"), f"{tag}: calendar event from the file")
                                check("MNQ 03-27" in page.inner_text("#roll"), f"{tag}: roll from nq/december.json")
                                check("32.44" in page.inner_text("#vol"), f"{tag}: VXN from nq/brief.json")
                                if mode == "immersive":
                                    check(page.locator(".eq-dial svg path.eq-arc").count() >= 3, f"{tag}: the world-clock ring has session arcs")
                                    check(page.locator(".eq-dial svg rect.eq-ev").count() >= 1, f"{tag}: a release 3 h away sits on the ring")
                            if pg == "athena" and data == "fixture" and w == 393:
                                check(page.locator("#res .at-row").count() == 5, f"{tag}: 5 records in All (the duplicate write-up once) ({page.locator('#res .at-row').count()})")
                                page.fill("#q", "order flow"); page.wait_for_timeout(400)
                                check(page.locator("#res .at-row").count() == 1, f"{tag}: search narrows to 1")
                                page.click("#res .at-row"); page.wait_for_timeout(400)
                                check("research/writeups/orderflow.md" in page.inner_text(".o-sheet"), f"{tag}: evidence names the repo path")
                                check(page.locator('.o-sheet a[href*="clio/?read=orderflow"]').count() == 1, f"{tag}: evidence links the Clio page")
                            if pg == "midas" and data == "fixture" and w == 393:
                                check(page.inner_text("#netV").strip() == "−$91.80", f"{tag}: net is the file's -$91.80 ({page.inner_text('#netV')!r})")
                                check(page.inner_text("#paid .mv-val").strip() == "$0", f"{tag}: paid $0")
                                check(page.inner_text("#spent .mv-val").strip() == "$91.80", f"{tag}: spent $91.80")
                                check("$300.40" in page.inner_text("#drafts"), f"{tag}: drafts $300.40 apart")
                                check(page.locator("#open .mv-orow").count() == 5, f"{tag}: 5 real accounts in open")
                                check("not money" in page.inner_text("#open").lower(), f"{tag}: open says not money")
                                check("$483 to go" in page.inner_text("#payout"), f"{tag}: ATLAS payout road from the published rule")
                                check("ESTIMATE" in page.inner_text("#estH").upper(), f"{tag}: estimates labelled")
                                check(page.locator("#ledger .mv-lrow").count() == 5, f"{tag}: ledger 1 confirmed + 4 drafts")
                            ctx.close()
    finally:
        srv.shutdown()


def main() -> int:
    static()
    browser()
    print(f"test_omega_vault: {PASSES[0]} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
