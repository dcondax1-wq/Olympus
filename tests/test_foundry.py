"""Strategy Foundry (day-1221-f-foundry): the harness additions keep every old result identical, the merge + wave-wide correction
re-check the gauntlet on fixture lanes, and the phone page loads its json.

    python -X utf8 -m tests.test_foundry          (~1-2 min: real 5m / 1m data in data/, no browser unless --browser)

1. load_bars(*, "5m") and simulate() unchanged: the 5m frame and a 400-signal simulate() hash the same as the frozen code
   (a copy of the pre-foundry harness in tests/fixtures/foundry/harness_pre.py); _simulate_on(arrays(..), 300) == simulate().
2. load_bars("NQ", "1m") without the NT history = the TradingView 1m file, flagged "2026-only"; simulate_1m runs, drops 2021-25 signals.
3. The 1m full-span path stitches a fake history file in front of the TradingView 1m file (QUANT_DATA sandbox).
4. Order-flow loaders: nothing on disk = empty + here False; fixture m1 / fp1 / bk1 files load with an ET index.
5. run.py on fixture lanes: wave variant total, Holm, exact + approx DSR, every rule, closest misses, the page copy scrubbed, rerun.
6. The page: theme.js in <head>, reads leaderboard.json, no gold / Greek / account words; --browser renders it from a fixture json.
"""
from __future__ import annotations

import gzip
import hashlib
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIX = os.path.join(ROOT, "tests", "fixtures", "foundry")
PAGE = os.path.join(ROOT, "tools", "web_public", "research", "foundry", "index.html")
FAILS = []
OKS = []


def ok(cond, what):
    print(("  ok   " if cond else "  FAIL ") + what)
    (OKS if cond else FAILS).append(what)


def _h(df):
    return hashlib.sha256(pd.util.hash_pandas_object(df.reset_index(), index=False).values.tobytes()).hexdigest()


def _signals(H, sym="NQ", n=400, seed=3):
    b = H.load_bars(sym, "5m")
    r = b[b.rth & (b["mod"] == 600)]
    rng = np.random.default_rng(seed)
    pick = r.iloc[np.sort(rng.choice(len(r), min(n, len(r)), replace=False))]
    side = rng.choice([-1, 1], len(pick))
    sig = pd.DataFrame({"time": pick["t"].to_numpy() + 300, "side": side, "stop_pts": 20.0, "target_pts": 40.0})
    lim = sig.iloc[::5].copy()
    lim["limit"] = pick["close"].to_numpy()[::5] - lim["side"] * 2.0
    lim = lim.drop(columns="target_pts").assign(target_pts=30.0)
    return pd.concat([sig, lim], ignore_index=True)


def _load_pre():
    spec = importlib.util.spec_from_file_location("harness_pre", os.path.join(FIX, "harness_pre.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules["harness_pre"] = m
    spec.loader.exec_module(m)
    return m


def test_identity():
    from tools.quant import harness as H
    pre = _load_pre()
    for sym in ("NQ", "ES"):
        ok(_h(H.load_bars(sym, "5m")) == _h(pre.load_bars(sym, "5m")), f"{sym} 5m bars identical to the pre-foundry harness")
        sig = _signals(H, sym)
        a, b = H.simulate(sig, sym), pre.simulate(sig, sym)
        ok(len(a) > 50 and _h(a) == _h(b), f"{sym} simulate() identical ({len(a)} trades)")
        c = H._simulate_on(H.arrays(sym), 300, sig, sym)
        ok(_h(a) == _h(c), f"{sym} _simulate_on(5m arrays) == simulate() (the 1m simulator is the same machine)")
        sa, sb = H.stats(a, sym=sym), pre.stats(b, sym=sym)
        ok(sa.equals(sb), f"{sym} stats() identical")
    ok(H.PERIODS == pre.PERIODS and H.COMM == pre.COMM and H.SLIP_TICKS == pre.SLIP_TICKS, "periods / costs unchanged")


def test_1m_today():
    from tools.quant import harness as H
    sp = H.span_1m("NQ")
    b = H.load_bars("NQ", "1m")
    raw = pd.read_csv(os.path.join(H.DATA, "NQ_1m.csv"))
    if H.full_1m_path("NQ"):
        ok(sp["span"] == "2021-10..now" and b.index.min().year == 2021, "NQ 1m full span (history built)")
    else:
        ok(sp["span"] == "2026-only" and b.attrs.get("span") == "2026-only" and "why" in b.attrs, f"NQ 1m flagged 2026-only: {sp['why'][:70]}")
        ok(len(b) == len(raw.drop_duplicates("time")), "NQ 1m = the TradingView 1m file, row for row")
    b1 = b[b.rth & (b["mod"] == 600)]
    sig = pd.DataFrame({"time": np.r_[1640000000, b1["t"].to_numpy()[:60] + 60], "side": np.r_[1, np.resize([1, -1], 60)],
                        "stop_pts": 15.0, "target_pts": 30.0})
    tr = H.simulate_1m(sig, "NQ")
    ok(len(tr) > 30 and set(tr["reason"]) <= {"STOP", "TARGET", "EOD", "ROLL", "TIME"}, f"simulate_1m runs ({len(tr)} trades)")
    if not H.full_1m_path("NQ"):
        ok(int(tr["entry_t"].min()) >= int(b["t"].min()), "2021 signal dropped when only 2026 1m exists (no fake 2021-25)")
    # costs: a +40 pt target on 1 micro = 40*2 - 2 ticks*0.25*2*... -> pts already net of slippage, usd = pts*2 - 1.90
    x = tr.iloc[0]
    ok(abs(x["usd"] - (x["pts"] * 2.0 - 1.90)) < 1e-9, "1m costs = 5m costs ($2/pt, $1.90, slippage in pts)")
    if not H.full_1m_path("NQ"):
        ok(pd.Timestamp(tr["day"].min()) >= pd.Timestamp("2025-12-29"), "no 2021-25 trades before the 1m file starts (2025-12-28)")


def test_1m_full_sandbox():
    """A fake NQNT_1m.csv in a QUANT_DATA sandbox: load_bars('NQ','1m') = history + TradingView, seams from NQ_rolls.json."""
    tmp = tempfile.mkdtemp(prefix="foundry_")
    try:
        src = os.path.join(ROOT, "data")
        for f in ("NQ_rolls.json", "NQ_5m.csv"):
            shutil.copy(os.path.join(src, f), tmp)
        tv = pd.read_csv(os.path.join(src, "NQ_1m.csv")).head(3000)
        tv.to_csv(os.path.join(tmp, "NQ_1m.csv"), index=False)
        os.makedirs(os.path.join(tmp, "ltf"))
        t = np.arange(1639400000 // 60 * 60, 1639400000 // 60 * 60 + 60 * 5000, 60)   # around the NQZ21 -> NQH22 seam (Dec 13 2021)
        px = 16000 + np.cumsum(np.random.default_rng(1).normal(0, 1, len(t)))
        pd.DataFrame({"time": t, "open": px, "high": px + 1, "low": px - 1, "close": px, "volume": 10}).to_csv(
            os.path.join(tmp, "ltf", "NQNT_1m.csv"), index=False)
        code = ("import sys,json;sys.path.insert(0,%r);from tools.quant import harness as H;b=H.load_bars('NQ','1m');"
                "tr=H.simulate_1m(__import__('pandas').DataFrame({'time':[int(b.t.iloc[10]),int(b.t.iloc[-500])],'side':[1,-1],'stop_pts':[3.0,3.0]}),'NQ');"
                "print(json.dumps({'n':len(b),'span':b.attrs.get('span'),'segs':int(b.seg.nunique()),'y0':int(b.index[0].year),'tr':len(tr)}))") % ROOT
        r = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, QUANT_DATA=tmp), capture_output=True, text=True, timeout=300)
        out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
        ok(out.get("n") == 5000 + 3000 and out.get("span") == "2021-10..now" and out.get("y0") == 2021,
           f"full span: history + TradingView stitched ({out or r.stderr[-200:]})")
        ok(out.get("segs", 0) >= 2 and out.get("tr") == 2, "roll seam segments present, simulate_1m trades both ends")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_of_loaders():
    from tools.quant import harness as H
    tmp = tempfile.mkdtemp(prefix="foundry_of_")
    try:
        e = H.load_of("m1", base=tmp)
        ok(e.empty and e.attrs.get("here") is False and "not here yet" in e.attrs.get("why", ""), "order flow absent = empty, here False, 'not here yet'")
        ok(H.of_status(base=tmp)["here"] is False, "of_status says not here")
        d = os.path.join(tmp, "ofx", "NQ", "2026-11")
        os.makedirs(d)
        t0 = 1763650800
        m1 = pd.DataFrame({"t": [t0, t0 + 60], "o": [1, 2], "h": [2, 3], "l": [0, 1], "c": [2, 2], "vol": [10, 12], "d": [2, -4],
                           "buy": [6, 4], "sell": [4, 8], "unk": [0, 0], "n": [5, 6], "nb": [3, 2], "ns": [2, 4], "vwap": [1.5, 2.1],
                           "mx": [3, 4], "b1b": [0, 0], "b1s": [0, 1], "v1b": [0, 0], "v1s": [0, 10], "b2b": 0, "b2s": 0, "v2b": 0, "v2s": 0})
        fp = pd.DataFrame({"t": [t0, t0], "k": [80000, 80001], "a": [3, 1], "b": [2, 4], "u": [0, 0], "n": [2, 3]})
        bk = pd.DataFrame({"t": [t0], "n": [40], "bid5": [50.0], "ask5": [40.0], "imb": [0.1], "bmax": [30], "amax": [20], "pull_b": [1],
                           "pull_a": [0], "stack_b": [0], "stack_a": [2], "spread": [1.0], "imb1": [0.2], "ofi": [5.0], "dep1": [9.0]})
        for k, f in (("m1", m1), ("fp1", fp), ("bk1", bk)):
            with gzip.open(os.path.join(d, f"NQ_2026-11-20_{k}.csv.gz"), "wt") as fh:
                f.to_csv(fh, index=False)
        a = H.load_of("m1", base=tmp)
        ok(len(a) == 2 and a.attrs["here"] and str(a.index.tz) == "America/New_York" and "d" in a, "m1 loads (ET index, delta)")
        f = H.load_of("fp1", base=tmp)
        ok(list(f["price"]) == [20000.0, 20000.25], "fp1 price = k x 0.25")
        ok(len(H.load_of("bk1", base=tmp, start="2026-11-20", end="2026-11-20")) == 1, "bk1 loads in a date range")
        ok(H.load_of("m1", base=tmp, start="2026-12-01").empty, "out of range = empty with why")
        ok(H.of_status(base=tmp)["days"] == {"m1": 1, "fp1": 1, "bk1": 1}, "of_status counts days per kind")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_merge():
    sys.path.insert(0, os.path.join(ROOT, "tools", "foundry"))
    import run as R
    importlib.reload(R)
    tmp = tempfile.mkdtemp(prefix="foundry_lb_")
    try:
        root, web = os.path.join(tmp, "foundry"), os.path.join(tmp, "web")
        shutil.copytree(FIX, root, ignore=shutil.ignore_patterns("harness_pre.py", "__pycache__"))
        os.makedirs(os.path.join(root, "broken"))
        open(os.path.join(root, "broken", "results.json"), "w").write("{nope")
        lb = R.merge(root)
        ok(lb["tested"] == 3 and lb["n_variants_total"] == 9, f"3 strategies, 9 variants wave-wide ({lb['tested']}, {lb['n_variants_total']})")
        ok(any("broken" in n for n in lb["notes"]), "a broken results.json is a note, not a crash")
        ok(lb["survived"] == 1 and lb["survivors"][0]["id"] == "orb-1", "the clean fixture survives")
        s = lb["survivors"][0]
        ok(s["dsr_how"] == "exact" and s["dsr_wave"] is not None and s["dsr_wave"] >= 0.95, f"exact DSR at the wave total ({s['dsr_wave']})")
        # Holm by hand: side p [0.002, 0.002, 0.03] -> sorted 0.002*3, 0.002*2 (max with prev), 0.03*1
        ok(abs(s["holm_p_side"] - 0.006) < 1e-12, f"Holm side p 0.002 -> 0.006 ({s['holm_p_side']})")
        m = {r["id"]: r for r in lb["misses"]}
        ok(m["orb-2"]["failed"] == ["neighbours"] and lb["misses"][0]["id"] == "orb-2", "knife edge fails ONLY the neighbour rule, listed first")
        rv = m["rev-1"]
        ok({"periods", "placebo_time", "dsr"} <= set(rv["failed"]) and rv["first_fail"] == "periods" and rv["dsr_how"] == "approx",
           f"RSI fixture fails periods / placebo / DSR (approx) ({rv['failed']})")
        ok(R.holm([0.01, None, 0.04, 0.03]) == [0.03, None, 0.06, 0.06], "holm() step-down with a missing p")
        # DSR: more variants never raises it
        d1, _ = R.dsr_wave({"dsr_detail": {"sr_daily": 0.05, "T": 1290}}, 3)
        d2, _ = R.dsr_wave({"dsr_detail": {"sr_daily": 0.05, "T": 1290}}, 300)
        ok(d2 < d1, f"wave DSR falls with more variants ({d1} -> {d2})")
        from tools.quant import harness as H
        x = np.random.default_rng(5).normal(3, 40, 1290)
        hd = H.deflated_sharpe(pd.Series(x), 50)
        rd, _ = R.dsr_wave({"dsr_detail": hd}, 50)
        ok(abs(rd - hd["dsr"]) < 2e-3, f"run.py DSR == harness.deflated_sharpe ({rd} vs {hd['dsr']})")
        lane_n = R.dsr_wave({"dsr": 0.97, "variants": 3}, 3)[0]
        ok(abs(lane_n - 0.97) < 1e-3, "approx DSR at the lane's own n gives the lane's number back")
        paths = R.write(lb, root, web)
        md = open(paths[0]).read()
        ok("3 tested, 1 survived" in md and "Closest misses" in md, "LEADERBOARD.md written with the honest count")
        pub = open(paths[2]).read()
        ok("Zlarior" not in pub and "account" not in pub.lower(), "page copy scrubbed (no account words / hidden bot names)")
        ok(json.load(open(paths[1]))["tested"] == 3, "leaderboard.json written")
        fin = R.finite({"pf": float("inf"), "x": [float("-inf"), float("nan"), 1.5]})
        ok(fin == {"pf": "inf", "x": ["-inf", None, 1.5]} and json.dumps(fin, allow_nan=False),
           "inf / nan written as strict JSON (a bare Infinity broke the phone page 12-22)")
        ok(all("Infinity" not in open(p).read() and "NaN" not in open(p).read() for p in paths[1:]), "no bare Infinity / NaN in either copy")
        cmds = R.rerun_commands(root)
        ok(list(cmds) == ["orb"], f"rerun command found from RERUN.txt ({cmds})")
        log = R.rerun(root)
        ok(log["orb"]["rc"] == 0 and "orb rerun ok" in log["orb"]["tail"], "rerun runs the lane's command")
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "foundry", "run.py"), "--root", root, "--web", web],
                           capture_output=True, text=True, timeout=120)
        ok(r.returncode == 0 and "3 tested, 1 survived" in r.stdout, "the CLI prints the honest count")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_page(browser=False):
    html = open(PAGE, encoding="utf-8").read()
    head = html.split("</head>")[0]
    ok("renaissance/theme.js" in head and head.index("theme.js") < head.index("<style"), "theme.js in <head> before the CSS")
    ok("leaderboard.json" in html and "data-theme-slot" in html, "reads leaderboard.json, has the switch slot")
    low = html.lower()
    ok(not any(w in low for w in ("gold", "serif;", "laurel", "marble", "account", "zlarior", "blitz")), "no gold / Greek / account words")
    ok(os.path.exists(os.path.join(os.path.dirname(PAGE), "leaderboard.json")), "the page's leaderboard.json is published next to it")
    if not browser:
        return
    sys.path.insert(0, os.path.join(ROOT, "tools", "foundry"))
    import run as R
    tmp = tempfile.mkdtemp(prefix="foundry_pg_")
    try:
        root = os.path.join(tmp, "foundry")
        shutil.copytree(FIX, root, ignore=shutil.ignore_patterns("harness_pre.py", "__pycache__"))
        fx = os.path.join(tmp, "lb.json")
        json.dump(R.scrub(R.merge(root)), open(fx, "w"))
        js = r"""
const {chromium} = require('playwright'); const http = require('http'); const fs = require('fs'); const path = require('path');
const [web, fx] = process.argv.slice(2);
const srv = http.createServer((q, r) => { const f = path.join(web, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, {'Content-Type': f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/json'}); r.end(b); }); });
srv.listen(0, async () => {
  const b = await chromium.launch({args: ['--no-sandbox']}); const out = {};
  for (const theme of ['dark', 'light']) {
    const pg = await b.newPage({viewport: {width: 402, height: 874}});
    await pg.route('**/leaderboard.json', rt => rt.fulfill({status: 200, contentType: 'application/json', body: fs.readFileSync(fx)}));
    await pg.goto('http://127.0.0.1:' + srv.address().port + '/research/foundry/index.html?theme=' + theme);
    await pg.waitForFunction(() => document.getElementById('tested').textContent !== '-', null, {timeout: 20000});
    out[theme] = await pg.evaluate(() => ({tested: document.getElementById('tested').textContent, survived: document.getElementById('survived').textContent,
      cards: document.querySelectorAll('details.card').length, wide: document.documentElement.scrollWidth > window.innerWidth,
      btn: !!document.getElementById('thm-btn'), bg: getComputedStyle(document.body).backgroundColor, scheme: document.documentElement.getAttribute('data-theme')}));
    await pg.close();
  }
  console.log(JSON.stringify(out)); await b.close(); srv.close();
});
"""
        jp = os.path.join(tmp, "pg.js")
        open(jp, "w").write(js)
        r = subprocess.run(["node", jp, os.path.join(ROOT, "tools", "web_public"), fx], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            ok(False, "browser run: " + (r.stderr or r.stdout)[-300:])
            return
        o = json.loads(r.stdout.strip().splitlines()[-1])
        d, l = o["dark"], o["light"]
        ok(d["tested"] == "3" and d["survived"] == "1", "page shows 3 tested, 1 survived")
        ok(d["cards"] == 3, "one card per strategy")
        ok(not d["wide"] and not l["wide"], "no sideways scroll at phone width (dark + light)")
        ok(d["btn"], "light / dark button present")
        ok(d["scheme"] == "dark" and l["scheme"] == "light" and d["bg"] != l["bg"], f"light mode switches the page ({d['bg']} / {l['bg']})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for name, fn in (("identity", test_identity), ("1m today", test_1m_today), ("1m full (sandbox)", test_1m_full_sandbox),
                     ("order flow", test_of_loaders), ("merge", test_merge)):
        print(name)
        fn()
    print("page")
    test_page("--browser" in argv)
    print(f"\ntest_foundry: {len(OKS)}/{len(OKS) + len(FAILS)} passed" + (f", {len(FAILS)} failed" if FAILS else ""))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
