"""OMEGA vault pages, round 2 (helper VAULT, 2026-12-08): omega/aegis.html (risk across the real accounts), omega/autopsy.html (trade
forensics of the real trades) and omega/mirror.html (live vs the replay twin), on the shared omega/tradelib.js. Fast, no network: the PC's 15-min post is served by page.route as an
ntfy line (status_feed.json -> a test topic), every other JSON from fixtures.
  a. static: data-ag-nonav, theme-color, robots noindex, perf.js early, kit.css, the page's own module importing ./kit.js; no hidden-bot
     name, no account-like long number, no outside host, nothing written (GET only) in any of the round-2 files
  b. Chromium (OMEGA_VAULT_NO_BROWSER=1 skips) at 393 x 852 and 375 x 667, both modes: 0 page errors, no sideways scroll, never the
     unbought Rapid EOD 50K #3 (rapid3) nor an account's last 4 digits from NinjaTrader's rows.
     AEGIS: 5 real accounts, 1 open position (NinjaTrader L2), Zlarior 50K room $1,847, three rooms marked ESTIMATE ($815 from the
     ledger's best close), the open loss counted ($960), the move panel prices the open L2 at -$200 for 50 pts and -$400 for 100 pts,
     LIT's cap $739 (40% of the room inside the $1,000 day) and ATLAS's $600, the same-minute proof and 5 clocks.
     AUTOPSY: 13 finished real trades (trades.json src live + nq/week_review.json + the PC's "at" / board.trades merged per account
     and minute; paper, backtest, the hidden bot and rapid3 left out), by bot LIT 7 / ATLAS 4 / not named 2, filters (6 losses, 2 of
     them "planned" in the review's own words), the dossier (odeon MFE, the paper twin, an unreviewed loss "not classified"), the whole
     "moved by hand" exit word, coverage "about +$543 unlisted" for the 25K #2.
     MIRROR: 2 of 4 twin trades taken, 2 missed (-$513.68 twin simulation), 1 live only, the Rapid #2 row from before it existed left
     out (1), two week chips, the rows of a week, the sheet says simulation / not money.
     With every JSON missing both pages say "waiting for data" and still have 0 errors.

    python -X utf8 -m tests.test_omega_vault2
"""
from __future__ import annotations

import datetime as _dt
import functools
import http.server
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "tools", "web_public")
OMEGA = os.path.join(SITE, "omega")
PAGES = ["aegis", "autopsy", "mirror"]
SHARED = ["vlib.js", "vault.css", "tradelib.js"]
FAILS: list[str] = []
PASSES = [0]
HB = "bl" + "itz"                      # the hidden bot's name, spelled apart: no page may show it
T1, T2, T0 = 1796290140, 1796397300, 1796196600   # Dec 3 04:29, Dec 4 10:15, Dec 2 02:30 ET (real entry minutes)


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
        check(0 < h.find("../olympus/perf.js") < h.find("kit.css"), f"{pg}: perf.js before kit.css")
        check(re.search(rf'<script type="module" src="{pg}\.js\?v=\d+"></script>', h) is not None, f"{pg}: its module")
        check("viewport-fit=cover" in h, f"{pg}: viewport-fit=cover")
        js = os.path.join(OMEGA, pg + ".js")
        check(os.path.exists(js) and "from './kit.js'" in read(js) and "from './tradelib.js'" in read(js), f"{pg}.js imports ./kit.js and ./tradelib.js")
        files += [pg + ".html", pg + ".js", pg + ".css"]
    for f in files:
        p = os.path.join(OMEGA, f)
        check(os.path.exists(p), f"{f} exists")
        if not os.path.exists(p):
            continue
        t = read(p)
        check(re.search(HB, t, re.I) is None, f"{f}: no hidden-bot name")
        check(re.search(r"\d{6,}", t) is None, f"{f}: no account-like long number")
        check(re.search(r"https?://", t) is None, f"{f}: no outside host")
        check("localStorage.setItem" not in t and "method: 'POST'" not in t and "method:'POST'" not in t, f"{f}: GET only, writes nothing")


# ------------------------------------------------------------------------------------------------ b. fixtures
def lite_post(now: int) -> dict:
    t = now - 300
    return {
        "v": 1, "kind": "le-live", "lite": True, "t": t, "price": 26605.25,
        "pc": {"running": True, "position": False, "t": t},
        "reporter": {"t": t, "server": True, "mode": "LIVE"},
        "board": {"t": t, "where": "pc",
                  "lit": {"id": "lit", "name": "Zlarior", "plan": "MFFU Builder 50K", "balance": 51926.58, "floor": 50079.1, "room": 1847.48, "mll": 2000,
                          "to_target": 1073.42, "profit": 1926.58, "today_pnl": 0, "status": "open", "session": 37, "dll": 1000, "dll_used": 0, "trades_today": 0, "max_day": 1},
                  "atlas": {"id": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K funded", "balance": 25867.08, "floor": 24882.96, "room": 984.12, "mll": 1000,
                            "profit": 867.08, "today_pnl": 0, "status": "funded", "dll": 600, "trades_today": 0, "max_day": 2},
                  "trades": [{"acct": "atlas", "src": "live", "member": "S/R", "entry_t": T2, "exit_t": T2 + 1922, "side": "LONG", "qty": 1,
                              "exit": "STOP (moved by hand)", "r": 1.987, "usd": -15.9, "open": False}]},
        "nt": {"t": t, "a": [["1234", "mffu50k_eval", "F", 0, 51927, 0, None], ["2345", "atlas", "F", 0, 867, 0, None], ["3456", "b25k_2", "F", 0, 25697, 0, None],
                             ["4567", "rapid", "F", 0, 25386, 0, None], ["5678", "rapid2", "L2", -40, 25019, 0, None], ["6789", "rapid3", "F", 0, 50000, 0, None]]},
        "k7": {"a": [{"id": "rapid3", "nm": "Rapid EOD 50K", "hard": "2026-12-10", "left": 1, "on": True},
                     {"id": "atlas", "nm": "ATLAS 25K funded", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 3, "on": True, "act": "2026-12-10"},
                     {"id": "b25k_2", "nm": "Zlarior 25K #2", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 3, "on": True},
                     {"id": "mffu50k_eval", "nm": "Zlarior 50K", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 2, "on": True},
                     {"id": "rapid", "nm": "Rapid EOD 25K", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 3, "on": True},
                     {"id": "rapid2", "nm": "Rapid EOD 25K #2", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 5, "on": False}]},
        "mf": {"t": t, "a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K", "sd": "2026-10-19", "eq": [1135, 2078, 1927]},
                             {"id": "b25k_2", "nm": "Zlarior 25K #2", "sd": "2026-11-18", "eq": [625, 543, 544, 882, 669, 697]},
                             {"id": "rapid", "nm": "Rapid EOD 25K", "sd": "2026-11-20", "eq": [-32, 272, 132, 30, 368, 386]},
                             {"id": "rapid2", "nm": "Rapid EOD 25K #2", "sd": "2026-12-04", "eq": [-1, 19]},
                             {"id": "rapid3", "nm": "Rapid EOD 50K", "sd": "2026-12-04"},
                             {"id": "atlas", "nm": "ATLAS 25K funded", "sd": "2026-11-17", "eq": [207, 883, 867]}]},
        "at": {"t": t, "a": [{"id": "mffu50k_eval", "tr": [[T1, T1 + 1380, 1, 2, 27386.75, 27334.75, 27685.63, "STOP", -212.8, -1.02]]},
                             {"id": "b25k_2", "tr": [[T1, T1 + 1380, 1, None, None, None, None, None, -212.8, None],
                                                     [T2, T2 + 3092, 1, 1, 26956.25, 26883, 27102.75, "HAND CLOSE", 28.56, None]]},
                             {"id": "rapid", "tr": [[T2, T2 + 3092, 1, 1, 26956.25, 26883, 27102.75, "HAND CLOSE", 18.06, None]]},
                             {"id": "rapid2", "tr": [[T2, T2 + 3092, 1, 1, 26956.25, 26883, 27102.75, "HAND CLOSE", 19.56, None],
                                                     [now - 900, None, 1, 2, 26700.0, 26650.0, 26900.0, None, None, None]]},
                             {"id": "rapid3", "tr": [[T2, T2 + 3092, 1, 1, 26956.25, 26883, 27102.75, "HAND CLOSE", 40.0, None]]},
                             {"id": "atlas", "tr": [[T2, T2 + 1922, 1, 1, 26956.25, 26883, 27102.75, "STOP (MOVED ", -15.9, 1.99]]}]},
        "life": {"acc": {"atlas": {"label": "ATLAS 25K", "stage": "funded"}, "lit": {"label": "Zlarior 50K", "stage": "eval"}, "rapid": {"label": "Rapid EOD 25K", "stage": "eval"},
                         "rapid2": {"label": "Rapid EOD 25K (#2)", "stage": "eval"}, "rapid3": {"label": "Rapid EOD 50K (#3)", "stage": "eval"},
                         "x:b25k_2": {"label": "Zlarior Builder 25K #2", "stage": "eval"}}},
    }


def fixtures(now: int) -> dict:
    iso = _dt.datetime.fromtimestamp(now - 600, _dt.timezone.utc).isoformat()
    live = lambda **k: {"src": "live", **k}     # noqa: E731
    return {
        "money/truth.json": {"v": 1, "kind": "olympus-money-truth", "built": now - 600, "asof": iso, "open": {"items": [
            {"name": "Zlarior 25K #2", "balance": 25697.46, "asof": iso}, {"name": "Rapid EOD 25K (#2)", "balance": 25018.62, "asof": iso},
            {"name": "Rapid EOD 50K (#3)", "balance": 50000.0, "asof": iso}]}},
        "home.json": {"lit_extra": {"sizing": {"mode": "two_week", "two_week": {"room_f": 0.4, "dll_cap": True}, "two_week_until": 80, "after_mode": "safe_eval", "safe_cap": 0.6}},
                      "board": {"where": "cloud", "atlas": {"max_micros": 20, "micros": {"what": "Sized at each entry from its own stop: one winner covers what is left to the target, capped by the room and the $600 daily loss, max 20 micros."}}}},
        "ledger/rules.json": {"limits": {"builder_50k": {"mll": 2000.0, "dll": 1000.0, "max_micros": 40, "comm_rt_micro": 1.9},
                                         "builder_25k": {"mll": 1000.0, "dll": 600.0, "max_micros": 20, "comm_rt_micro": 1.9}}},
        "nq/brief.json": {"bots": [{"id": "rapid", "name": "Rapid EOD 25K", "accounts": ["Rapid EOD 25K (eval)"], "size_rule": "Eval: LIT's two-week size on $1,500 / $1,000 floor / 20 micros, soft $500 day; ATLAS <= $250 a trade."}]},
        "odeon/trades_lite.json": {"trades": [{"id": "real.2026-10-28_0343_short", "src": "real", "mfe_usd": 405.0, "mfe_pts": 40.5, "mae_usd": 427.5, "mae_pts": 42.75, "plan_rr": 6.57, "held_min": 19, "target_label": "VIX band"}]},
        "trading/trades.json": {"upto": {"live_lit": "2026-12-03", "live_atlas": "2026-12-02"}, "trades": [
            live(acct="zlarior", ak="z50k", an="Zlarior 50K", bot="LIT", day="2026-10-28", e=29945.0, x=29987.75, s=29987.5, tg=29665.75, q=5, k="STOP", m="", r=-1.03, risk=425.0,
                 side="SHORT", t=1793173380, xt=1793174520, usd=-437.0, odeon="real.2026-10-28_0343_short", twin={"paper": {"k": "STOP", "q": 8, "side": "SHORT", "usd": -699.2}}),
            live(acct="zlarior", ak="z50k", an="Zlarior 50K", bot="LIT", day="2026-12-02", e=27257.25, x=27426.3, s=27236.25, tg=27427.5, q=3, k="TARGET", side="LONG", t=T0, xt=T0 + 17520, usd=1014.3),
            live(acct="zlarior", ak="acctb25k_2x", an="Account acctb25k_2x", bot="LIT", day="2026-12-02", e=27257.25, s=27236.25, q=1, k="TARGET", side="LONG", t=T0, usd=338.1),
            live(acct="atlas", ak="rapid25", an="Rapid 25K", bot="ATLAS", m="MACD", day="2026-12-02", e=27256.75, s=27236.25, q=1, k="TARGET", side="LONG", t=T0, usd=338.1),
            live(acct="atlas", ak="atlas25f", an="ATLAS funded 25K", bot="ATLAS", m="MACD", day="2026-12-02", e=27258.0, s=27236.25, q=2, k="TARGET", side="LONG", t=T0, usd=676.2),
            live(acct="zlarior", ak="z25k2", an="Zlarior 25K #2", bot="LIT", day="2026-12-03", e=27386.75, x=27333.55, s=27334.75, q=2, k="STOP", side="LONG", t=T1, usd=-212.8),
            live(acct="zlarior", ak="z50k", an="Zlarior 50K", bot="LIT", day="2026-12-03", e=27386.75, x=27333.55, s=27334.75, q=2, k="STOP", side="LONG", t=T1, usd=-212.8),
            live(acct="atlas", ak="atlas25f", an="ATLAS funded 25K", bot="ATLAS", m="EMA", day="2026-11-06", e=27035.5, x=27077.7, s=27078.75, q=2, k="STOP", side="SHORT", t=1793955600, usd=-168.81),
            {"src": "paper", "acct": "zlarior", "bot": "LIT", "t": 1793000000, "usd": 999.0, "side": "LONG", "q": 1},
            {"src": "backtest", "acct": "atlas", "bot": "ATLAS", "t": 1792000000, "usd": 555.0, "side": "LONG", "q": 1},
            live(acct=HB, ak=HB, an=HB.upper(), bot=HB.upper(), t=1796000000, usd=77.0, side="LONG", q=1, k="TARGET")]},
        "nq/week_review.json": {"v": 1, "built_t": now - 3600, "weeks": [
            {"key": "2026-11-30", "label": "Nov 30 - Dec 4", "accounts": [
                {"id": "z50k", "name": "Zlarior 50K", "trades": [
                    {"in_t": 1796022600, "day": "2026-11-30", "side": "SHORT", "qty": 3, "entry": 27126.25, "stop": 27166.75, "target": 26809.0, "usd": -245.7, "r": -1.01, "exit": "STOP",
                     "mode": "live", "src": "feed", "why": "LOST: price went back through the stop before the target: the planned loss (-1.0R), size follows the stop."},
                    {"in_t": T1, "day": "2026-12-03", "side": "LONG", "qty": 2, "usd": -212.8, "exit": "STOP", "mode": "live", "src": "feed", "why": "LOST: the stop was hit: the planned loss."}]},
                {"id": "rapid3", "name": "Rapid EOD 25K #3", "trades": [{"in_t": T2 + 60, "day": "2026-12-04", "side": "LONG", "qty": 1, "usd": 50.0, "exit": "TARGET", "mode": "live"}]}],
             "twin": [
                {"id": "z50k", "name": "Zlarior 50K", "rows": [
                    {"day": "2026-12-02", "hm": "05:34", "side": "long", "bot": "LIT", "twin_r": 0.01, "twin_usd": 1.2, "status": "matched", "live_usd": 1014.3, "text": "Taken: live +$1,014 vs the twin +$1."},
                    {"day": "2026-11-30", "hm": "02:10", "side": "SHORT", "bot": None, "twin_r": None, "twin_usd": None, "status": "extra", "live_usd": -245.7, "text": "Live traded -$246 where the twin did not."}]},
                {"id": "atlas25", "name": "ATLAS 25K", "rows": [
                    {"day": "2026-11-30", "hm": "02:10", "side": "short", "bot": "MACD", "twin_r": -1.03, "twin_usd": -257.5, "status": "missed", "live_usd": 0, "text": "Missed: the twin took this short."},
                    {"day": "2026-12-02", "hm": "02:30", "side": "long", "bot": "MACD", "twin_r": 7.96, "twin_usd": 1988.75, "status": "matched", "live_usd": 676.2, "text": "Taken."}]},
                {"id": "rapid2", "name": "Rapid EOD 25K #2", "rows": [
                    {"day": "2026-12-01", "hm": "03:00", "side": "long", "bot": "EMA", "twin_r": 0.0, "twin_usd": 0.2, "status": "missed", "live_usd": 0, "text": "Missed."}]},
                {"id": "rapid3", "name": "Rapid EOD 25K #3", "rows": [
                    {"day": "2026-12-02", "hm": "02:30", "side": "long", "bot": "MACD", "twin_r": 7.96, "twin_usd": 1988.75, "status": "missed", "live_usd": 0, "text": "Missed."}]}]},
            {"key": "2026-11-09", "label": "Nov 9 - Nov 13", "accounts": [], "twin": [
                {"id": "atlas25", "name": "ATLAS 25K", "rows": [
                    {"day": "2026-11-10", "hm": "03:55", "side": "long", "bot": "EMA", "twin_r": -1.02, "twin_usd": -256.18, "status": "missed", "live_usd": 0,
                     "text": "Missed: the twin took this long; bot not running: PC bot OFF."}]}]}]},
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
    now = int(time.time())
    FX, LITE = fixtures(now), lite_post(now)
    FEED = {"ntfy": "https://ntfy.sh", "topic": "omega-vault2-test"}
    NTFY = json.dumps({"event": "message", "time": LITE["t"], "message": json.dumps(LITE)}) + "\n"
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw) if BK else pw.chromium.launch()
            for data in ("fixture", "none"):
                for (w, hh) in ((393, 852), (375, 667)):
                    for pg in PAGES:
                        for mode in ("immersive", "terminal"):
                            if data == "none" and (w != 393 or mode != "immersive"):
                                continue
                            ctx = br.new_context(viewport={"width": w, "height": hh}, device_scale_factor=1, is_mobile=True, has_touch=True)
                            page = ctx.new_page()
                            errs: list[str] = []
                            page.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:160]))

                            def route(r, _req=None, data=data):     # Playwright passes (route, request): data stays the default
                                u = r.request.url.split("?")[0]
                                if u.startswith("https://ntfy.sh/omega-vault2-test/"):
                                    return r.fulfill(status=200, content_type="application/x-ndjson", body=NTFY) if data == "fixture" else r.abort()
                                rel = u.split(f":{port}/", 1)[-1]
                                if data == "fixture" and rel == "status_feed.json":
                                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(FEED))
                                if data == "fixture" and rel in FX:
                                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(FX[rel]))
                                if rel.endswith(".json"):
                                    return r.fulfill(status=404, body="")
                                if not u.startswith(f"http://127.0.0.1:{port}/"):
                                    return r.abort()
                                return r.continue_()
                            page.route("**/*", route)
                            page.goto(f"http://127.0.0.1:{port}/omega/{pg}.html?mode={mode}", wait_until="load", timeout=30000)
                            page.wait_for_timeout(2200)
                            tag = f"{pg} {data} {w} {mode}"
                            check(not errs, f"{tag}: 0 page errors {errs}")
                            sw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
                            check(sw[0] <= sw[1], f"{tag}: no sideways scroll {sw}")
                            body = page.inner_text("body") + " " + " ".join(page.locator(".o-label").all_inner_texts())
                            check(re.search(HB, body, re.I) is None, f"{tag}: no hidden-bot name on screen")
                            check(re.search(r"Rapid EOD 50K|#\s*3\b", body) is None, f"{tag}: the unbought 50K #3 slot is never shown")
                            check(not any(x in body for x in ("1234", "2345", "3456", "4567", "5678", "6789")), f"{tag}: no account last-4 digits")
                            if data == "none":
                                check("waiting for data" in body, f"{tag}: says waiting for data")
                            elif pg == "aegis":
                                aegis(page, tag, w, mode)
                            elif pg == "autopsy":
                                autopsy(page, tag, w, mode)
                            else:
                                mirror(page, tag, w, mode)
                            ctx.close()
    finally:
        srv.shutdown()


def aegis(page, tag: str, w: int, mode: str) -> None:
    check(page.locator("#accts .ag-acct").count() == 5, f"{tag}: 5 real accounts ({page.locator('#accts .ag-acct').count()})")
    if w != 393:
        return
    now = page.inner_text("#now")
    check("1 position open" in now, f"{tag}: NinjaTrader's L2 makes 1 open position ({now[:80]!r})")
    z = page.inner_text('#accts .ag-acct[data-id="mffu50k_eval"]')
    check("$1,847" in z and "of $2,000 max loss" in z, f"{tag}: Zlarior 50K room from the PC's card")
    check(page.locator("#accts .o-badge.est").count() == 3, f"{tag}: three rooms marked ESTIMATE")
    check("$815" in page.inner_text('#accts .ag-acct[data-id="b25k_2"]'), f"{tag}: 25K #2 room from the ledger's best close")
    r2 = page.inner_text('#accts .ag-acct[data-id="rapid2"]')
    check("$960" in r2 and "open loss counted" in r2, f"{tag}: the open loss comes off the room")
    cor = page.inner_text("#corT")
    check("−$200" in cor, f"{tag}: the open L2 costs -$200 at 50 pts")
    check("$739" in cor and "$600" in cor, f"{tag}: caps: LIT 40% of the room, ATLAS the $600 day")
    check(cor.count("not published") == 3, f"{tag}: three accounts publish no cap ({cor.count('not published')})")
    page.click('#seg button[data-x="100"]'); page.wait_for_timeout(200)
    check("−$400" in page.inner_text("#corT"), f"{tag}: 100 pts doubles the open cost")
    tog = page.inner_text("#tog")
    check(page.locator("#tog .ag-tog").count() == 3 and "4 accounts" in tog, f"{tag}: same-minute proof groups ({page.locator('#tog .ag-tog').count()})")
    check(page.locator("#k7 .ag-k7").count() == 5, f"{tag}: five 7-day clocks")
    if mode == "terminal":
        page.click('#accts .ag-acct[data-id="b25k_2"]'); page.wait_for_timeout(400)
        sh = page.inner_text(".o-sheet")
        check("ESTIMATE" in sh and "best close" in sh, f"{tag}: the estimate says how it is made")


def autopsy(page, tag: str, w: int, mode: str) -> None:
    n = page.locator("#list .au-tr").count()
    check(n == 13, f"{tag}: 13 finished real trades ({n})")
    if w != 393:
        return
    bots = page.inner_text("#bots")
    check(re.search(r"LIT\s*7 trades", bots) is not None and re.search(r"ATLAS\s*4 trades", bots) is not None and re.search(r"Not named\s*2 trades", bots) is not None,
          f"{tag}: by bot 7 / 4 / 2 ({bots[:120]!r})")
    check(re.search(r"All real\s*13 trades", bots) is not None, f"{tag}: all real 13")
    page.click('#fBot button[data-k="LIT"]'); page.wait_for_timeout(150)
    check(page.locator("#list .au-tr").count() == 7, f"{tag}: the LIT filter")
    page.click('#fBot button[data-k="all"]'); page.click('#fRes button[data-k="loss"]'); page.wait_for_timeout(150)
    check(page.locator("#list .au-tr").count() == 6, f"{tag}: the losses filter ({page.locator('#list .au-tr').count()})")
    page.click('#fRes button[data-k="planned"]'); page.wait_for_timeout(150)
    check(page.locator("#list .au-tr").count() == 2, f"{tag}: 2 planned losses, the review's words ({page.locator('#list .au-tr').count()})")
    page.click('#fRes button[data-k="all"]'); page.wait_for_timeout(150)
    check("6 losses: 2 planned" in page.inner_text("#ruleN"), f"{tag}: the loss split line")
    check("STOP (moved by hand)" in page.inner_text("#list"), f"{tag}: the whole exit word wins over the cut one")
    check("≈ +$543 unlisted" in page.inner_text("#cov"), f"{tag}: coverage: the 25K #2 ledger vs its listed trades")
    if mode == "terminal":
        page.locator("#list .au-tr").last.click(); page.wait_for_timeout(400)
        sh = page.inner_text(".o-sheet")
        check("+$405" in sh and "not classified" in sh and "paper, not money" in sh, f"{tag}: the dossier: MFE from odeon, loss not classified, the paper twin")


def mirror(page, tag: str, w: int, mode: str) -> None:
    check(page.locator("#acc .mi-acc").count() == 3, f"{tag}: 3 accounts (rapid3 never) ({page.locator('#acc .mi-acc').count()})")
    if w != 393:
        return
    sm = page.inner_text("#sum")
    check(re.search(r"2\s*of\s*4", sm) is not None, f"{tag}: 2 of 4 twin trades taken ({sm[:60]!r})")
    check("\u2212$513.68" in sm and "Not money" in sm, f"{tag}: the twin's missed $ is a labelled simulation")
    check("1 twin row dated before an account existed" in sm, f"{tag}: the Rapid #2 row before its start is left out")
    check(page.locator("#weeks .v-chip").count() == 2 and page.locator("#days .mi-r").count() == 4, f"{tag}: 2 weeks, 4 rows in the newest")
    page.click('#weeks .v-chip[data-k="2026-11-09"]'); page.wait_for_timeout(150)
    check(page.locator("#days .mi-r").count() == 1, f"{tag}: 1 row in the Nov 9 week")
    if mode == "terminal":
        page.click("#days .mi-r"); page.wait_for_timeout(400)
        sh = page.inner_text(".o-sheet")
        check("not money" in sh and "bot not running" in sh, f"{tag}: the row sheet: simulation, the review's words")


def main() -> int:
    static()
    browser()
    print(f"test_omega_vault2: {PASSES[0]} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
