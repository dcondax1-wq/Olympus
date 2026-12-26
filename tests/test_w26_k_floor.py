"""The agency floor of Kalshi Lab (tools/web_public/kalshilab/js/desks.js, floor.js, scene.js). No network, no browser, under 10 s.

    python -X utf8 -m tests.test_w26_k_floor
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
LAB = os.path.join(ROOT, "tools", "web_public", "kalshilab")
BAD = []


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "\n    - " + str(detail)[:700]))
    if not ok:
        BAD.append(name)


NODE = r"""
import * as K from %s;
const out = {}, S = %s, near = (a, b, e = 1e-6) => Math.abs(a - b) < e;
const mk = (n, k = 3, id = 'metals_clock') => Array.from({ length: n }, (_, i) => ({ strategy: id, event: 'E' + (i >> 1), pnl: i %% k ? 1 : -1, won: !!(i %% k), settled: i, opened: i }));
const bare = K.desks(S, null, [], [], null), c0 = bare.find(d => d.id === 'metals_clock');
out['every strategy has a desk without a ranking'] = bare.length === S.length && bare[0].id === 'metals_clock' && bare.every(d => d.perWeek === null && d.settled === 0);
out['missing fields stay empty, never 0'] = (() => { const d = K.desks([], { strategies: [{ id: 'x' }, {}, null, { name: 'Only a name', perWeek: {} }] }, [], [], null); return d.length === 2 && d[0].test === null && d[0].price === null && d[0].perWeek === null && d[1].perWeek === null; })();
const R = { strategies: [{ id: 'new', name: 'New', rank: 1, verdict: 'dead', cents: -2 }, { id: 'metals_clock', rank: 2, verdict: 'paper', cents: 16, lo: -4, hi: 37, price: .54, week: 15, perWeek: { 100: { mid: 1.5, low: -2, contracts: 3 } } }] };
const r = K.desks(S, R, mk(10), [], null), c = r.find(d => d.id === 'metals_clock');
out['ranking joins by id, adds desks, closed ones last'] = r.length === S.length + 1 && r[0].id === 'metals_clock' && r.at(-1).verdict === 'dead' && c.perWeek[100].mid === 1.5 && c.perWeek[1000] === null && c.test.unit === 'c' && c.running === true;
out['the record comes from the paper trades'] = c.settled === 10 && c.events === 5 && c.won === 6 && near(c.net, 2) && K.lead(r) === c;
out['nothing settled: no gate is open'] = K.gates(c0, {}).every(g => !g.ok) && K.gates(null, null).length === 5;
const good = K.desks(S, R, mk(100, 5), [], { metals_clock: { perEventLo: .1 } })[0], same = K.desks(S, R, mk(100).map(t => ({ ...t, won: t.settled %% 2 === 0 })), [], { metals_clock: { perEventLo: .1 } })[0], lucky = K.desks(S, R, mk(20), [], { metals_clock: { perEventLo: .1 } })[0];
out['proven needs 100 bets, 30 events, the low end and the market score'] = K.proven(good, { brier: .2, brierMarket: .24 }) && !K.proven(good, { brier: .25, brierMarket: .24 }) && !K.proven(good, {}) && !K.proven(lucky, { brier: .2, brierMarket: .24 }) && !K.proven(same, { brier: .2, brierMarket: .24 });
const z = K.size({ ...c, win: .643, n: 70 }, 100), end = i => z.worlds[i].end.p50;
out['three worlds: right beats half beats luck, and luck loses'] = end(0) > end(1) && end(1) > 1 && end(2) < 1 && z.worlds[2].need === null && z.worlds[0].need.bets < z.worlds[1].need.bets && z.worlds.every(q => q.fan.at(-1).x === 52);
out['one contract for every $100, none under $100'] = z.bet.count === 1 && K.size({ ...c, win: .643, n: 70 }, 1000).bet.count === 10 && K.size({ ...c, win: .643, n: 70 }, 40).bet.count === 0 && K.size({ ...c, win: .643, n: 70 }, 40).worlds === null;
out['no edge after fees: no size'] = K.size({ ...c, win: .55, n: 70 }, 100) === null && K.size(null, 100) === null && K.size({ ...c, price: null }, 100) === null;
const old = { numbers: { netPer$1: .236, ciLow: .04, ciHigh: .44 }, evidence: 'old', verdict: 'old' }, nw = K.rebuilt(old, { cents: 8.6, lo: -2.3, hi: 20.1, price: .54, n: 70, check: 'Rebuilt by the captain: +16%% per $1 (-4%% to +37%%), weaker.' }), nc = K.rebuilt(old, { cents: 8.6, lo: -2.3, hi: 20.1, price: .54 });
const by = { metals_clock: { n: 2, open: 0 }, 'metals_clock (before clock-2)': { n: 3, net: -1.5, open: 1 } }, five = mk(5).map((t, i) => ({ ...t, opened: i })), ds = K.desks(S, R, five, [{ strategy: 'metals_clock', opened: 0 }], by).find(d => d.id === 'metals_clock');
out['older versions of a rule are counted apart, never added in'] = ds.settled === 2 && ds.older.n === 3 && ds.older.open === 1 && ds.open.length === 0 && K.split(five, by).slice(0, 3).every(t => K.oldName(t.strategy) === 'metals_clock') && K.split(five, {}) === five && K.desks(S, R, five, [], {})[0].older === null;
const rel = (d, o) => ({ name: 'Jobs', release_ny: d, says: '44%% that it is above 4.0%%', unit: '%%', ...o }), RL = K.releases({ releases: [rel('2027-01-13 08:30', { nowcast: { value: .2, odds_same_strike: .7, who_was_closer: { price: .1, nowcast: .17, releases: 58 } } }), rel('2026-12-31 08:30', { says: '88%% Hike 25bps' }), rel('2026-12-26 08:30'), rel('soon'), null] }, Date.parse('2026-12-26T18:00:00-05:00'));
out['releases: soonest first in New York time, past ones drop off'] = RL.length === 2 && RL[0].at === Date.parse('2026-12-31T08:30:00-05:00') && RL[0].line === 'rates go up 0.25 points' && RL[0].now === null && RL[1].chance === 44 && RL[1].now.closer === 'price' && near(RL[1].now.chance, 70) && K.releases(null, 0).length === 0;
out['words of a strategy that already holds the rebuilt result stand'] = (o => K.rebuilt(o, { cents: 8.6, lo: -2.3, hi: 20.1, price: .54, check: 'Rebuilt: +16%% per $1 (-4%% to +37%%)' }) === o)({ numbers: { netPer$1: .1586 }, verdict: 'x' });
out['a rebuilt result replaces the older one everywhere'] = near(nw.numbers.netPer$1, .16) && near(nw.numbers.ciLow, -.04) && near(nw.numbers.ciHigh, .37) && nw.evidence.includes('Published before that: old') && near(nc.numbers.netPer$1, .154, .001) && K.rebuilt(old, null) === old && K.rebuilt(old, { cents: 1 }) === old;
out['today is the New York day'] = (() => { const now = Date.UTC(2026, 11, 27, 3), t = { settled: Date.UTC(2026, 11, 26, 6), opened: 1 }, y = { settled: Date.UTC(2026, 11, 26, 4), opened: 1 }; return K.dayKey(now) === '2026-12-26' && K.today([t, y], [], now).done.length === 1; })();
out['a market link is built from letters and digits only'] = K.series('KXGOLD15M-26DEC28-00') === 'kxgold15m' && K.series('../x') === null && K.series('javascript:alert(1)') === null && K.series(null) === null;
out.windows = K.windows(Date.UTC(2026, 11, 26, 22), 120).map(x => [x.at, x.t]);
console.log(JSON.stringify(out));
"""


def main():
    strats = json.load(open(os.path.join(LAB, "data", "strategies.json"), encoding="utf-8"))["strategies"]
    code = NODE % (json.dumps("file://" + os.path.join(LAB, "js", "desks.js")), json.dumps(strats))
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=40)
    if r.returncode:
        check("desks.js runs in node", False, r.stderr[-600:])
    else:
        o = json.loads(r.stdout)
        page = {tuple(x) for x in o.pop("windows")}
        for k, v in o.items():
            check(k, v)
        from kalshilab.strategies import metals_clock as mc
        word = {("KXGOLD15M", "NO"): "Gold down", ("KXGOLD15M", "YES"): "Gold up", ("KXSILVER15M", "YES"): "Silver up"}
        eng = {(int(w[0].timestamp() * 1000), word[w[1], w[2]]) for i in range(120) for w in mc.windows(dt.date(2026, 12, 26) + dt.timedelta(days=i))}
        check("the page's clock windows are the engine's, 120 days, both clock changes", page == eng and len(eng) > 200, (sorted(page ^ eng)[:6], len(eng)))
    src = {f: open(os.path.join(LAB, f), encoding="utf-8").read() for f in ("js/floor.js", "js/desks.js", "js/scene.js", "js/size.js", "js/app.js", "floor.css", "index.html")}
    js = src["js/floor.js"] + src["js/desks.js"] + src["js/scene.js"] + src["js/size.js"]
    check("the floor asks nobody for anything: no fetch, no storage, no markup from files", not re.search(r"fetch\(|XMLHttpRequest|WebSocket|sendBeacon|localStorage|innerHTML|insertAdjacentHTML", js))
    check("the only outside address is a link to a market page on kalshi.com", set(re.findall(r"https?://[\w./-]+", js)) == {"https://kalshi.com/markets/"}, re.findall(r"https?://[\w./-]+", js))
    check("the six older views are still there", all("V.%s = " % v in src["js/app.js"] for v in ("overview", "scan", "results", "risk", "simulate", "evidence")))
    check("the ranking file is optional", "'ranking'" in src["js/app.js"])
    print("FAILED: %d" % len(BAD) if BAD else "all passed")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
