"""What the measured order costs mean in $ a month for the two bots (trade lists read only). python money.py -> money.json"""
import json, numpy as np, os
H = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(H + '/results.json'))['mnq']
B = [('Asia 18:00-02:00', 18, 26), ('London 02:00-08:00', 26, 32), ('08:00-09:30', 32, 33.5), ('09:30-10:00', 33.5, 34), ('10:00-12:00', 34, 36), ('12:00-16:00', 36, 40), ('16:00-17:00', 40, 41)]
def band(mod): h = mod / 60; h += 24 if h < 18 else 0; return next((n for n, a, b in B if a <= h < b), B[0][0])
X = [1, 2, 5, 10, 20, 40]
def mk(n, b): return float(np.interp(n, X, [R['market_vs_mid_ticks'][b][str(i)] for i in X]))
def st(n, b, lt='0ms'): return float(np.interp(n, X, [R['stops'][lt]['by band'][b][str(i)]['mean'] for i in X]))
def swing(n, k): return float(np.interp(n, X, [R['stops']['0ms']['headline swing stop'][str(i)][k]['mean'] for i in X]))
L = R['limit_then_market']['0']['1']['60']['diff']; LD = R['limit_then_market_direction']['60']['diff_with_1m_bar']; out = {}
TICK = 0.5
for bot in ('lit', 'atlas'):
    t = json.load(open(H + f'/../../anatomy/trades_{bot}.json')); C = t['cols'].index; rows = [r for r in t['rows'] if r[C('day')] >= '2026']; mon = 9.5
    o = dict(trades=len(rows), trades_a_month=round(len(rows) / mon, 1), stop_pts_median=float(np.median([r[C('risk_pts')] for r in rows])), exits={k: sum(r[C('exit')] == k for r in rows) for k in ('STOP', 'BE', 'TARGET', 'EOD', 'CUT', 'HEDGE', 'T15')})
    o['pct_in_london_02_08'] = round(100 * np.mean([band(r[C('mod')]) == B[1][0] for r in rows])); sizes = dict(own=None, m1=1, m5=5, m10=10, m20=20); o['size'] = {}
    for sn, sz in sizes.items():
        a = dict(entry_vs_test=0, stop_vs_test=0, other_exit_vs_test=0, stop_vs_test_5ms=0, stop_entry_extra=0, micros=0, limit_60s=0, limit_60s_with_bar=0)
        for r in rows:
            n = sz or min(20 if bot == 'atlas' else 40, max(1, r[C('qty')] if bot == 'lit' else int(250 / (2 * r[C('risk_pts')])))); b = band(r[C('mod')]); be = band((r[C('mod')] + r[C('mins')]) % 1440); d = n * TICK; e = r[C('exit')]
            a['micros'] += n; a['entry_vs_test'] += d * (mk(n, b) - 1); a['stop_entry_extra'] += d * (st(n, b) - mk(n, b)); a['limit_60s'] += d * L['mean']; a['limit_60s_with_bar'] += d * LD['mean']
            if e in ('STOP', 'BE'): a['stop_vs_test'] += d * (st(n, be) - 1); a['stop_vs_test_5ms'] += d * (st(n, be, '5ms') - 1)
            elif e != 'TARGET': a['other_exit_vs_test'] += d * (mk(n, be) - 1)
        x = {k: round(v / mon, 2) for k, v in a.items()}; x['micros_a_trade'] = round(a['micros'] / len(rows), 1); x['total_vs_test'] = round((a['entry_vs_test'] + a['stop_vs_test'] + a['other_exit_vs_test']) / mon, 2)
        x['total_vs_test_5ms'] = round((a['entry_vs_test'] + a['stop_vs_test_5ms'] + a['other_exit_vs_test']) / mon, 2); x['commission'] = round(1.9 * a['micros'] / mon, 2); x['slippage_the_tests_charge'] = round(TICK * a['micros'] * 2 / mon, 2); o['size'][sn] = x
    out[bot] = o
out['note'] = '$ a month, + = costs more than the tests assume; own = the size in the trade list (LIT qty; ATLAS $250 risk); mechanics of one MNQ day (Mon 2026-11-09)'
json.dump(out, open(H + '/money.json', 'w'), indent=1)
