"""Kalshi Lab page (tools/web_public/kalshilab/): the numbers, the honesty rules and the screens. No network.

    python -m tests.test_k_dash             everything (about 25 s; the browser part is skipped without python playwright)
    python -m tests.test_k_dash --static    files + numbers only (seconds)
"""
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
LAB = os.path.join(WEB, "kalshilab")
sys.path.insert(0, os.path.join(ROOT, "tests"))
import kalshilab_fixtures as fx  # noqa: E402

BAD = []


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "\n    - " + str(detail)[:900]))
    if not ok:
        BAD.append(name)


def static():
    src = {f: open(os.path.join(LAB, f), encoding="utf-8").read() for f in ("index.html", "kalshilab.css", "js/app.js", "js/model.js", "js/charts.js")}
    js = src["js/app.js"] + src["js/model.js"] + src["js/charts.js"]
    check("values from files are text, never markup", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js))
    check("the page can only read: no POST, no order call", not re.search(r"method\s*:|sendBeacon|XMLHttpRequest|WebSocket|/portfolio/orders", js))
    check("only one storage key: his balance", set(re.findall(r"'(kalshilab\.[\w.]+)'", js)) == {"kalshilab.equity"} and "localStorage.setItem(KEY" in js)
    urls = set(re.findall(r"https?://[\w./-]+", js)) - {"http://www.w3.org/2000/svg"}
    check("no outside host but the repo's own files", all(u.startswith("https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/") for u in urls), urls)
    head = src["index.html"].split("</head>")[0]
    check("theme switch before the first stylesheet", 0 < head.find("theme.js?v=10") < head.find('rel="stylesheet"'))


NODE = r"""
import * as M from %s;
const out = {}, F = %s, now = %d, near = (a, b, e = 1e-6) => Math.abs(a - b) < e;
const o = F.scan.opportunities.map(x => M.opp(x, now));
out.time = M.T(1700000000) === 17e11 && M.T('2026-12-25T00:00:00Z') === Date.UTC(2026, 11, 25) && M.T('x') === null && M.T(null) === null;
out.missing_is_not_zero = M.pct(null) === '–' && M.usd(undefined) === '–' && M.num('') === null && M.num(null) === null;
out.no_negative_zero = M.pct(-0.001, 1, true) === '0.0%%' && M.cents(-0.00001, 1, true) === '0.0¢';
out.newer = M.newer({ at: 1700000000, a: 1 }, { at: 1700000900, a: 2 }).a === 2 && M.newer({ at: 1700000900, a: 1 }, { at: 1700000000, a: 2 }).a === 1 && M.newer(null, null) === null;
out.clears = M.clears(o[0]) === 'all' && M.clears(o[2]) === 'some' && M.clears(o[4]) === 'none';
out.sort = M.sortOpps(o, 'best')[0].id === o[0].id && M.sortOpps(o, 'best').at(-1).decision === 'PASS';
out.one_contract_over_budget_is_zero = M.contracts({ price: .5, fee: .02, slip: 0, riskPct: 1 }, 50) === 0 && M.contracts({ price: .5, fee: .02, slip: 0, riskPct: 2 }, 100) === 3 && M.contracts(o[0], null) === null;
const p = M.perf(F.paper.trades.map(M.trade)), net = F.paper.trades.reduce((a, t) => a + t.pnl, 0);
out.perf = p.n === 64 && near(p.net, net, 1e-6) && p.events === 32 && near(p.real.at(-1)[1], net, 1e-6);
out.perf_empty = M.perf([]) === null;
out.drawdown = near(M.drawdown([[1, 100], [2, 120], [3, 90]])[2][1], -25);
const h = M.hist([-1, -1, .2, .5, 3]); out.hist = h.reduce((a, b) => a + b.n, 0) === 5 && h.every(b => b.a >= -1e-9 || b.b <= 1e-9);
out.used = near(M.used([{ cost: 2, opened: 1, settled: 5 }, { cost: 3, opened: 2, settled: null }]).at(-1)[1], 3);
out.calib = near(M.bins({ bins: [{ p: .5, n: 10, won: 4 }] })[0].a, .4) && near(M.bins({ bins: [{ p: .5, n: 10, won: .4 }] })[0].a, .4);
const w = M.whatif({ p: .6, c: .52, keep: .5, kelly: .25, cap: .25, bets: 200, together: 1 }), w2 = M.whatif({ p: .6, c: .52, keep: .5, kelly: .25, cap: .25, bets: 200, together: 1 });
out.sim_same_seed = JSON.stringify(w) === JSON.stringify(w2) && w.end.x === 200 && w.fan.every(q => q.p5 <= q.p50 && q.p50 <= q.p95);
out.sim_no_edge_no_bet = M.whatif({ p: .5, c: .52, keep: 1, kelly: 1, cap: .25, bets: 50, together: 1 }).f === 0;
const e = M.whatif({ p: .6, c: .52, keep: 0, kelly: 1, cap: .25, bets: 200, together: 1 }); out.sim_full_kelly_without_edge_loses = e.end.p50 < 1 && e.dd[50] > 40;
out.sim_together_is_rougher = M.whatif({ p: .6, c: .52, keep: .5, kelly: .25, cap: .25, bets: 200, together: 5 }).dd[25] > w.dd[25];
const m = M.md('# T\n\n## Where?\nIn **weather** [x](http://a).\n\n- one\n- two\n\n|a|b|\n|---|---|\n|1|2|\n'); out.md = m.map(x => x.k).join() === 'h,h,p,li,li,table' && m[2].t === 'In weather x.' && m[5].rows.length === 2;
const a = M.policy({ max_trade: .02, maxTrade: .02, min_cash: .5, min_net_edge: .005, level_scale: { 0: 0 }, provisional: true }), b = M.policy({ maxPerTradePct: 2, minCashPct: 50, minEdgeCents: .5, status: 'provisional' });
out.limits_same_in_both_units = near(a.get('trade'), 2) && near(b.get('trade'), 2) && near(a.get('cash'), b.get('cash')) && JSON.stringify(a.rules) === JSON.stringify(b.rules) && a.provisional && b.provisional && !a.inPct && b.inPct;
out.sim_chances_in_both_units = M.simScale({ policies: [{ dd: { 10: 1 }, ruin: .2 }] }) === 100 && M.simScale({ policies: [{ dd: { 10: 98 }, ruin: .2 }] }) === 1 && M.simScale({ units: 'chances in percent', policies: [{ dd: { 10: 98 } }] }) === 1;
const st = M.opp({ side: 'SET', contract: 'every-NO: NO a, NO b', price: .9975, fair: .995, breakeven: 1, net: -.005, roi: -.005, payout: 4, riskPct: 2, fee: .0025, slip: 0 }, now); out.set_costs_its_payout = st.contract === 'NO a, NO b' && near(st.roi, -.5) && M.contracts(st, 1000) === 5 && M.contracts(st, 100) === 0;
const qa = M.md('1. **Where is it?** The clock.\n2. **Why?** Because.'); out.md_questions = qa.map(x => x.k + ':' + x.t).join('|') === 'h:Where is it?|p:The clock.|h:Why?|p:Because.';
out.facts = JSON.stringify(M.facts({ bets: 69, 'netPer$1': .24, ciLow: .04, ciHigh: .44 })) === JSON.stringify([['Bets', '69'], ['Profit per $1', '+24.0%%'], ['95%% range', '+4%% to +44%%']]);
const ck = M.clock({ windows: 4, stake: 5, cap: .58, settled: 1, winRate: 1, net: 4.16, no_buy: 1, skipped: 1, missed: 1, rows: [{ day: '2026-12-29', leg: 'gold_up_pm', state: 'buy', ask: .52, avg: .52, qty: 9, pnl: 4.1627 },
  { day: '2026-12-29', leg: 'silver_up_pm', state: 'no_buy', why: '62c is over the highest price of 58c', ask: .62, won: 1, pnl: 0 }, { day: '2026-12-28', leg: 'gold_down_am', state: 'skipped', why: 'no London gold auction that day' }, null, {}] });
out.clock_none_before_the_first_window = M.clock(null) === null && M.clock({}) === null && M.clock({ windows: 0 }) === null;
out.clock_rows_in_plain_words = ck.rate === 100 && ck.rows[0].title === 'Gold up, 4:45 PM, Tue, Dec 29' && ck.rows[0].note === 'Bought 9 at 52¢' && ck.rows[0].pnl === 4.1627 && ck.rows[1].pnl === null && ck.rows[1].state === 'Not bought'
  && ck.rows[1].note.endsWith('It would have won.') && ck.rows[2].note === 'no London gold auction that day' && ck.rows.length === 4 && !/undefined|NaN/.test(JSON.stringify(ck));
out.words = M.words('maxPerTradePct') === 'Max per trade' && M.words('no_edge_after_costs') === 'No edge after costs';
console.log(JSON.stringify(out));
"""


def numbers():
    now = time.time()
    code = NODE % (json.dumps("file://" + os.path.join(LAB, "js", "model.js")), json.dumps(fx.files(now)), int(now * 1000))
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=40)
    if r.returncode:
        return check("model.js runs in node", False, r.stderr[-800:])
    for k, v in json.loads(r.stdout).items():
        check("numbers: " + k.replace("_", " "), v)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return print("SKIP the browser part: python playwright is not installed")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/kalshilab/index.html#/" % srv.server_port
    exe = "/opt/pw-browsers/chromium"
    files, bad = fx.files(time.time()), json.loads(json.dumps(fx.files(time.time())))
    bad["scan"]["opportunities"][0]["title"] = "<img src=x onerror=window.pwned=1>"
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))

        def page(w, h, data, theme):
            c = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce")
            c.add_init_script("try{localStorage.setItem('ren.theme','%s')}catch(e){}" % theme)
            pg = c.new_page()
            pg.errs = []
            pg.on("pageerror", lambda e: pg.errs.append(str(e)))
            pg.route("https://**", lambda r: r.abort())

            def serve(r):
                k = r.request.url.split("/data/")[1].split("?")[0][:-5]
                return r.fulfill(json=data[k]) if k in data else r.fulfill(status=404)
            pg.route("**/kalshilab/data/*", serve)
            return pg
        for w, h, theme in ((402, 874, "dark"), (1440, 900, "light")):
            for kind, data in (("full", files), ("empty", {}), ("broken", {"state": {"account": None, "sources": "x"}, "scan": {"opportunities": [{}, {"price": "a"}]}, "paper": {"trades": [{}], "equity": [[None, 1]]}, "calib": {"bins": 3}, "sims": {"policies": [{}]}, "strategies": {"strategies": [{}]}})):
                pg = page(w, h, data, theme)
                pg.goto(url + "overview")
                pg.wait_for_selector("main .card")
                for v in ("overview", "scan", "results", "risk", "simulate", "evidence"):
                    pg.evaluate("v => { location.hash = '#/' + v }", v)
                    pg.wait_for_selector("main.v-%s" % v)
                    pg.wait_for_timeout(60)
                    over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                    junk = re.findall(r"NaN|undefined|Infinity|\[object", pg.inner_text("main"))
                    small = pg.evaluate("[...document.querySelectorAll('main button, main select, main input, #nav a')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent.slice(0, 30))")
                    check("%d %s %s %s: no error, no sideways scroll, no junk, 44 px taps" % (w, theme, kind, v), not pg.errs and over <= 0 and not junk and not small, (pg.errs, over, junk, small))
                pg.context.close()
        pg = page(402, 874, bad, "dark")
        pg.goto(url + "scan")
        pg.click(".opp >> nth=0")
        pg.wait_for_selector("#sheet[open]")
        t = pg.inner_text("#sheet")
        need = ["Price to buy now", "Break-even chance", "Edge after costs", "Contracts for your balance", "Most you can lose", "What would make it fail", "Never pay more than", "Who decides the result", "Cancel if"]
        check("the report holds the brief's fields", all(n in t for n in need), [n for n in need if n not in t])
        check("a hostile title stays text", "<img src=x" in t and pg.evaluate("window.pwned === undefined"))
        pg.keyboard.press("Escape")
        pg.wait_for_function("!document.querySelector('#sheet').open")
        check("Escape closes the report and the address follows", pg.evaluate("location.hash") == "#/scan")
        pg.evaluate("location.hash = '#/overview'")
        pg.wait_for_selector("#bal")
        pg.fill("#bal", "$1,000")
        pg.click(".bal button")
        check("his balance: dollars appear, kept on the phone only", "$" in pg.inner_text(".strip") and pg.evaluate("localStorage.getItem('kalshilab.equity')") == "1000")
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    static()
    numbers()
    if "--static" not in sys.argv:
        browser()
    print("FAILED: %d" % len(BAD) if BAD else "all passed")
    sys.exit(1 if BAD else 0)
