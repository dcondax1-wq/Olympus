"""The eleven trading hubs of the Data page (lane d-trade): files, privacy, honest arithmetic, and every hub drawn once. No network. python tests/test_d_trade.py"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "renaissance", "intel", "hubs")
DATA = os.path.join(WEB, "renaissance", "intel", "data")
IDS = "trading-hq nq-market trading-performance trading-behavior strategies quant-research market-regime risk trade-journal economy market-discoveries".split()
MINE = [os.path.join(HUBS, i + ".js") for i in IDS] + [os.path.join(HUBS, "_trade.js"), os.path.join(HUBS, "_trade.css")]


def test_files_and_privacy():
    hidden = re.compile("bl" + "itz", re.I)
    for f in MINE + glob.glob(os.path.join(DATA, "trade-*.json")):
        s = open(f, encoding="utf-8").read()
        assert not hidden.search(s), f
        assert not re.search(r"[\w.]+@[\w.]+\.(com|net|org)|MFFU[A-Z]*\d{4,}|sk-[A-Za-z0-9]{12}", s), f
        assert "innerHTML" not in s and "insertAdjacentHTML" not in s, f
        assert f.endswith(".json") or not re.search(r"https?://(?!www\.w3\.org)", s), f


def test_builder_and_shapes():
    import intel_trade_build as B
    out = B.build()
    for name, o in out.items():
        disk = json.load(open(os.path.join(DATA, name + ".json"), encoding="utf-8"))
        assert disk["kind"] in ("tested", "recorded") and disk["source"] and disk["asof"], name
        assert set(disk) == set(o), name
    t = out["trade-trades"]
    assert all(len(r) == len(t["cols"]) for r in t["rows"]) and t["enums"]["bot"] == ["LIT", "ATLAS"]
    src = sum(len(json.load(open(os.path.join(ROOT, "research", "anatomy", f"trades_{b}.json"), encoding="utf-8"))["rows"]) for b in ("lit", "atlas"))
    assert len(t["rows"]) == src
    e = out["trade-events"]
    for k, v in e["kinds"].items():
        g = [r for r in e["rows"] if r[0] == k]
        assert v["n"] == len(g) and v["up60"] == sum(r[4] > 0 for r in g) and v["kept"] <= v["kept_n"] <= v["n"]
    assert 0.5 < e["quiet"]["08:30"]["kept"] / e["quiet"]["08:30"]["kept_n"] < 0.8
    f = out["trade-research"]["foundry"]
    assert f["tested"] == len(f["ideas"]) and all(x["ok"] + len(x["failed"]) == len(f["rules"]) for x in f["ideas"])


NODE = r"""
import * as K from '%s';
const eq = (a, b, t) => { if (JSON.stringify(a) !== JSON.stringify(b)) { console.error(t, a, b); process.exit(1); } };
const W = { weeks: [{ key: 'w', accounts: [{ id: 'a', name: 'A', trades: [
  { mode: 'live', day: '2026-12-01', bot: 'LIT', in_hm: '04:00', out_hm: '04:30', entry: 100, stop: 90, qty: 2, usd: -40, in_t: 2 },
  { mode: 'live', day: '2026-12-01', bot: 'LIT', in_hm: '04:00', out_hm: '04:30', entry: 100, stop: 90, qty: null, usd: 80, in_t: 1 },
  { mode: 'paper', day: '2026-12-01', bot: 'LIT', in_hm: '05:00', entry: 1, stop: 2, qty: 1, usd: 999, in_t: 3 }] }] }] };
const L = K.liveTrades(W); eq(L.length, 2, 'paper never counts as live'); eq(L[0].R, -1, 'R from size and first stop'); eq(L[1].R, null, 'unknown size = unknown R'); eq(K.signals(L), 1, 'copies are one signal');
const A = K.accounts({ accounts: [{ stage: 'funded', plan: 'MFFU 25K', balance: 25429, floor: 24883 }, { stage: 'eval', plan: 'MFFU Builder 50K', balance: 51000, floor: 50000, target_balance: 53000 }] });
eq([A[0].bal, A[0].floor, A[0].goal], [429, -117, 1350], 'funded starts at $0'); eq([A[1].bal, A[1].togo], [51000, 2000], 'eval keeps its balance');
const S = K.stats([1, -1, 2, -1]); eq([S.n, S.sum, S.win, S.pf, S.dd], [4, 1, 50, 1.5, 1], 'stats');
eq(K.within([{ day: '2026-01-02' }], { key: '7d', from: '2026-12-01', to: '2026-12-07' }).rows.length, 1, 'outside the record = all, with a note');
"""


def test_arithmetic():
    with tempfile.TemporaryDirectory() as d:
        m = os.path.join(d, "t.mjs")
        kit = os.path.join(d, "kit.mjs")
        shutil.copy(os.path.join(HUBS, "_trade.js"), kit)
        open(m, "w", encoding="utf-8").write(NODE % "./kit.mjs")
        r = subprocess.run(["node", m], capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr


DRAW = r"""
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright'); const [,, web, ids] = process.argv;
const T = { '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.html': 'text/html' };
const sv = http.createServer((q, r) => { const f = path.join(web, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(e ? '' : b); }); });
sv.listen(0, '127.0.0.1', async () => { const at = `http://127.0.0.1:${sv.address().port}`, b = await chromium.launch(), bad = [];
  const one = async (id) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, serviceWorkers: 'block' }), p = await c.newPage(), er = []; p.on('pageerror', (e) => er.push(String(e)));
    await p.goto(`${at}/renaissance/hub.html?id=${id}`); await p.waitForFunction(() => window.HUBPAGE && HUBPAGE.ready, { timeout: 20000 }); await p.waitForTimeout(300);
    const o = await p.evaluate(async (id) => { const x = document.querySelector('.tx'); if (!x) return ['not my module']; const o = [], t = x.innerText; if (t.length < 400) o.push('almost empty'); if (/could not be drawn|\bNaN\b|undefined|Infinity/.test(t)) o.push('bad words'); if (document.documentElement.scrollWidth > innerWidth) o.push('sideways scroll');
      if ([...x.querySelectorAll('button,a')].some((q) => q.offsetParent && q.getBoundingClientRect().height < 43.5)) o.push('small tap');
      const m = (await import(`/renaissance/intel/hubs/${id}.js?v=1`)).default, core = (await import('/renaissance/intel/core.js?v=1')); const box = document.createElement('div'); box.style.width = '200px'; document.body.append(box); await m.preview(box, core.default || core.core || core); if (!/\w{3}/.test(box.innerText) || /Waiting|NaN|undefined/.test(box.innerText)) o.push('preview: ' + box.innerText);
      const pin = x.querySelector('.pin'); if (pin) { const n = pin.closest('section').querySelector('h2').textContent.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), y = document.createElement('div'); y.style.width = '360px'; document.body.append(y); await m.chart(n, y, { core: core.default || core.core || core, range: { key: 'all' } }); if (!y.querySelector('.ch')) o.push('pinned chart missing: ' + n); } return o; }, id);
    if (o.length || er.length) bad.push(`${id}: ${o.concat(er).join(', ')}`); await c.close(); };
  try { await Promise.all(ids.split(',').map((i) => one(i).catch((e) => bad.push(`${i}: ${e}`)))); } finally { await b.close(); sv.close(); } console.log(bad.join('\n')); process.exit(bad.length ? 1 : 0); });
"""


def test_every_hub_draws():
    if subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode:
        print("   (no Playwright here: the drawing part is skipped)")
        return
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "draw.js")
        open(f, "w", encoding="utf-8").write(DRAW)
        r = subprocess.run(["node", f, WEB, ",".join(IDS)], capture_output=True, text=True, timeout=90)
        assert r.returncode == 0, r.stdout + r.stderr


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
