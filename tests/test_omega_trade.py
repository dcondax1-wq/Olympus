"""OMEGA trade screens (night-omega-trade 2026-12-08): Titan (the NQ cockpit), Capital (the account towers), Wall (the wall of screens).
tools/web_public/omega/titan.* capital.* wall.* + the shared tradedata.js (data) and candles.js (chart).

  a. static   each page: data-ag-nonav, kit.css + kit.js, theme-color, robots noindex; no hidden bot's name, no 6+ digit number
              (account ids), no rapid #3, no absolute URL in our files (the PC feed's host stays in pc_feed.js / nqbars.js).
  b. model    (in the browser, SAMPLE data, no network) the ET session (DST, weekend, the 17-18 halt), the 5 real accounts only,
              a funded account in MFFU terms, the room ESTIMATE from the day-end curve, NinjaTrader's last digits never kept,
              the cloud's board card never passed off as the PC's, the chart's right labels never overlap.
  c. pages    393 x 852 and 375 x 667, every JSON missing and the PC feed silent: 0 page errors, no sideways scroll, every number
              says "waiting"; then SAMPLE balances: 5 towers, never the unbought #3, ATLAS funded in MFFU terms, the ES panel empty.

    python -X utf8 -m tests.test_omega_trade            (--static: only a.)
"""
from __future__ import annotations

import datetime
import functools
import http.server
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
OM = os.path.join(WEB, "omega")
PAGES = ["titan", "capital", "wall"]
CODE = ["tradedata.js", "candles.js"] + [f"{p}.{x}" for p in PAGES for x in ("html", "css", "js")]
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(name):
    with open(os.path.join(OM, name), encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------------------------------------ a. static
def test_static():
    for p in PAGES:
        h = read(p + ".html")
        check(f"a. {p}.html: data-ag-nonav, kit.css + kit.js (module), theme-color #07060B, robots noindex, perf.js early",
              "data-ag-nonav" in h and 'href="kit.css' in h and re.search(r'<script type="module" src="' + p + r'\.js', h)
              and re.search(r'name="theme-color" content="#07060B"', h, re.I) and 'name="robots" content="noindex"' in h
              and h.find("perf.js") < h.find("kit.css"), p)
        js = read(p + ".js")
        check(f"a. {p}.js imports ./kit.js and the shared ./tradedata.js", "from './kit.js'" in js and "from './tradedata.js'" in js)
    bad = {}
    for f in CODE:
        s = read(f)
        hits = [w for w, rx in (("hidden bot", r"blitz"), ("6+ digit number", r"\d{6,}"), ("rapid #3", r"rapid ?eod ?50k ?#?3|rapid3"),
                                ("absolute URL", r"https?://"), ("an order call", r"\b(?:place_?order|submitOrder|/order\b|method:\s*'(?:POST|PUT|DELETE)')"))
                if re.search(rx, s, re.I)]
        if hits:
            bad[f] = hits
    check(f"a. {len(CODE)} files: no hidden bot's name, no 6+ digit id, no rapid #3, no absolute URL, nothing that posts or orders", not bad, bad)
    check("a. the kit is used, not forked (no page CSS redefines the kit's :root tokens)",
          not any(re.search(r":root\s*\{[^}]*--o-", read(p + ".css")) for p in PAGES))


# ------------------------------------------------------------------------------------------------ the browser part
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=-5))).isoformat(timespec="seconds")


def sample():
    """SAMPLE data, made up for the test (no real account, no id): money/truth.json with the 5 real accounts + the unbought #3,
    the cloud brief's VIX / VXN, one econ event tomorrow"""
    now = int(time.time())
    names = [("Zlarior", "eval", 50000, 51000), ("ATLAS", "funded", 25000, 25500), ("Rapid EOD 25K", "eval", 25000, 25200),
             ("Zlarior 25K #2", "eval", 25000, 25300), ("Rapid EOD 25K (#2)", "eval", 25000, 25010), ("Rapid EOD 50K (#3)", "eval", 50000, 50000)]
    truth = {"v": 1, "kind": "olympus-money-truth", "asof": iso(now - 600), "stale_after_h": 36,
             "open": {"state": "ok", "sim": True, "items": [{"name": n, "stage": s, "start": st, "balance": b, "profit": b - st, "asof": iso(now - 600)} for n, s, st, b in names]}}
    day = datetime.date.today()
    brief = {"built_at": iso(now - 900), "headline": "SAMPLE: inside yesterday's range.",
             "market": {"vix": {"value": 18.5, "date": day.isoformat(), "band": "normal"}, "vxn": {"value": 22.1, "date": day.isoformat(), "band": "normal"}}}
    econ = {"built": (day.isoformat() + " 08:00 ET"), "from": day.isoformat(), "to": (day + datetime.timedelta(days=9)).isoformat(),
            "events": [{"date": (day + datetime.timedelta(days=2)).isoformat(), "time": "08:30", "title": "SAMPLE CPI", "impact": "high"}]}
    return {"money/truth.json": truth, "nq/brief.json": brief, "nq/econ_calendar.json": econ}


MODEL = r"""async () => {
  window.PC_FEED = window.PC_FEED || null;
  const D = await import('./tradedata.js'), C = await import('./candles.js');
  const T = (s) => Date.parse(s) / 1000, out = {};
  out.sess = [T('2026-12-08T14:45:00Z'), T('2026-07-08T13:45:00Z'), T('2026-12-08T07:30:00Z'), T('2026-12-09T00:00:00Z'),
              T('2026-12-08T22:30:00Z'), T('2026-12-12T15:00:00Z'), T('2026-12-13T23:30:00Z')].map((t) => D.session(t).k);
  const now = T('2026-12-08T15:00:00Z');
  const lite = { t: now - 300, nt: { t: now - 300, a: [['1234', 'rapid', 'F', 0, 25386, 0, 10], ['5678', 'b25k_2', 'L1', -42.5, 25697, 12, 10], ['9012', 'rapid3', 'F', 0, 50000, 0, 10]] },
                 mf: { a: [{ id: 'rapid', eq: [0, 200, 386] }] } };
  const money = { open: { items: [{ name: 'ATLAS', stage: 'funded', start: 25000, balance: 25867.08, asof: '2026-12-08T09:00:00-05:00' }] } };
  const A = D.accounts({}, lite, money, now);
  out.names = A.map((a) => a.name);
  const r1 = A.find((a) => a.key === 'r1'), z25 = A.find((a) => a.key === 'z25'), at = A.find((a) => a.key === 'atlas');
  out.r1 = [r1.balance, r1.src, r1.room, r1.roomSrc, r1.floor];
  out.z25 = [z25.nt && z25.nt.side, z25.nt && z25.nt.qty, z25.nt && z25.nt.open];
  out.atlas = [at.stage, at.balance, at.goal && at.goal.kind];
  out.l4 = JSON.stringify(A.map((a) => a.nt)).match(/1234|5678|9012/g);
  out.hidden = ['BL' + 'ITZ lab', 'Rapid EOD 50K #3', 'rapid3', 'Rapid EOD 25K', 'ATLAS 25K'].map(D.hidden);
  const cloud = { board: { atlas: { has: true, badge: null, source: 'cloud board', waiting: 'CLOUD GUESS' } } };
  out.cloud = JSON.stringify(D.bots(cloud, null, null, now)).includes('CLOUD GUESS');
  const L = C.declutter([{ y: 100, h: 16 }, { y: 104, h: 16 }, { y: 101, h: 16 }, { y: 300, h: 16 }, { y: 398, h: 16 }], 0, 400, 2);
  out.gaps = L.slice(1).map((c, i) => Math.round(c.ly - L[i].ly));
  out.inside = L.every((c) => c.ly - c.h / 2 >= 0 && c.ly + c.h / 2 <= 400);
  out.agg = D.aggregate([0, 1, 2, 3, 4, 5].map((i) => [1765199700 + i * 300, 10 + i, 12 + i, 9 + i, 11 + i]), 300, 900).map((b) => b.slice(1));
  return out;
}"""


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    fx = sample()
    with sync_playwright() as pw:
        br = BK.launch(pw) if BK else pw.chromium.launch()

        def page(path, data, w, h):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE, service_workers="block")
            ctx.add_init_script("try { localStorage.setItem('olympus.installhint.v1', '1'); } catch (e) {}")
            # nothing leaves the machine: the PC feed (ntfy) answers nothing, every data file is missing unless SAMPLE gives it
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))

            def js(r):
                rel = r.request.url.split("?")[0].split(base + "/", 1)[-1]
                if rel in data:
                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(data[rel]))
                if rel == "status_feed.json":
                    return r.continue_()
                return r.fulfill(status=404, body="not here")
            ctx.route(re.compile(r"^http://127\.0\.0\.1:\d+/.*\.json(\?.*)?$"), js)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/omega/{path}", wait_until="networkidle", timeout=45000)
            pg.wait_for_timeout(700)
            return ctx, pg, errs

        # b. the model
        ctx, pg, errs = page("titan.html", {}, 393, 852)
        m = pg.evaluate(MODEL)
        ctx.close()
        check("b. session (ET): Tue 09:45 NY, July 09:45 NY (DST), 02:30 London, 19:00 Asia, 17:30 halt, Sat closed, Sun 18:30 Asia",
              m["sess"] == ["ny", "ny", "london", "asia", "closed", "closed", "asia"], m["sess"])
        check("b. exactly the 5 real accounts, by name (never the unbought #3)",
              m["names"] == ["Zlarior 50K", "ATLAS 25K", "Zlarior 25K #2", "Rapid EOD 25K", "Rapid EOD 25K #2"], m["names"])
        check("b. Rapid: NinjaTrader's cash 25,386, room ≈ $1,000 = ESTIMATE from the day-end curve (floor 24,386)",
              m["r1"] == [25386, "nt", 1000, "estimate", 24386], m["r1"])
        check("b. Zlarior 25K #2: NinjaTrader's open position read as LONG 1, open -$42.50", m["z25"] == ["LONG", 1, -42.5], m["z25"])
        check("b. ATLAS funded: the balance in MFFU terms ($867.08 profit), the goal is payout", m["atlas"] == ["funded", 867.08, "payout"], m["atlas"])
        check("b. NinjaTrader's account digits are never kept", not m["l4"], m["l4"])
        check("b. hidden(): the hidden bot and the unbought #3 hidden, the real accounts shown", m["hidden"] == [True, True, True, False, False], m["hidden"])
        check("b. a cloud board card (no PC report) is never shown as the bot's state", m["cloud"] is False)
        check("b. chart labels: 16 px tall labels never overlap (>= 18 px apart) and stay inside the axis", all(g >= 18 for g in m["gaps"]) and m["inside"], m)
        check("b. 5m -> 15m candles: open of the first, high/low of all, close of the last", m["agg"][:1] == [[10, 14, 9, 13]], m["agg"])

        # c. the pages, no data at all, two phone sizes
        words = {"titan": ["waiting for data"], "capital": ["waiting"], "wall": ["no feed for this yet"]}
        for w, h in ((393, 852), (375, 667)):
            for p in PAGES:
                ctx, pg, errs = page(p + ".html", {}, w, h)
                r = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, t: document.body.innerText })")
                nums = re.findall(r"\$\s?\d[\d,]*", r["t"])
                check(f"c. {p} {w}x{h}, no data: 0 page errors, no sideways scroll, says waiting, no $ number invented",
                      not errs and r["sw"] <= r["iw"] and all(x in r["t"].lower() for x in words[p]) and (p != "capital" or not [n for n in nums if n not in ("$2,000", "$1,000", "$3,000", "$1,500")]),
                      (errs[:2], r["sw"], r["iw"], nums[:6]))
                ctx.close()

        # c. SAMPLE balances
        ctx, pg, errs = page("capital.html", fx, 393, 852)
        r = pg.evaluate("""() => ({ towers: [...document.querySelectorAll('#city .c-tower')].map((g) => g.dataset.key),
            plates: Object.fromEntries([...document.querySelectorAll('.c-plate')].map((b) => [b.dataset.key, b.innerText])),
            t: document.body.innerText, sw: document.documentElement.scrollWidth, iw: innerWidth })""")
        check("c. capital SAMPLE: 5 towers, never #3 / 50K #3, ATLAS funded at $500 (MFFU terms), 0 page errors",
              sorted(set(r["towers"])) == sorted(["r1", "atlas", "z50", "z25", "r2"]) and not re.search(r"#3|50K #3", r["t"])
              and "$500" in r["plates"].get("atlas", "") and re.search(r"funded", r["plates"].get("atlas", ""), re.I) and not errs and r["sw"] <= r["iw"],
              (r["towers"], r["plates"].get("atlas", "")[:200], errs[:2]))
        ctx.close()
        ctx, pg, errs = page("wall.html", fx, 393, 852)
        r = pg.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.w-panel[data-id]')].map((p) => [p.dataset.id, p.innerText]))""")
        ind, ev = r.get("indices", ""), r.get("econ", "")
        check("c. wall SAMPLE: ES says no feed, VIX 18.5 / VXN 22.1 from the brief, the econ event listed, 0 page errors",
              "no feed" in ind.lower() and "18.5" in ind and "22.1" in ind and "SAMPLE CPI" in ev and not errs, (ind[:200], ev[:160], errs[:2]))
        ctx.close()
        br.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        try:
            from tests import pw_skip
        except Exception:  # noqa: BLE001
            pw_skip = None
        if not (pw_skip and pw_skip.missing("the browser part (b. model, c. pages)")):
            test_browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
