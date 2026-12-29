"""One command, about 30 seconds: python -X utf8 research/night1228/meanrev/run_all.py  -> results.json, trades_*.csv, tables for REPORT.md"""
import subprocess
from core import *
py = [sys.executable, '-X', 'utf8']; go = lambda *a: subprocess.Popen(py + [os.path.join(HERE, a[0]), *a[1:]], cwd=HERE, stdout=subprocess.DEVNULL)
if '--tables' not in sys.argv:
    for grp in ([('run_a.py',), ('run_b.py',)], [('run_d.py',), ('verify.py', 'd'), ('flip.py',)]):
        P = [go(*a) for a in grp]; assert all(p.wait() == 0 for p in P)
A, B, D, E = (json.load(open(os.path.join(HERE, f))) for f in ('results_a.json', 'results_b.json', 'results_d.json', 'results_fade_evals.json'))
n = A['versions'] + B['versions'] + D['versions']
json.dump(dict(versions=n, primary='ANY10-M', verdict='0 picks', A=A['A'], B=B['B'], map=B['C'], ibs_stress=D, fade_evals=E), open(os.path.join(HERE, 'results.json'), 'w'), indent=0)
T = bars('NQ')['T']; et = lambda t: pd.to_datetime(t, unit='s', utc=True).tz_convert('America/New_York').strftime('%Y-%m-%d %H:%M')
for k in ('IBS_M', 'ANY10_M'):
    f = pd.read_csv(os.path.join(HERE, f'raw_{k}.csv')); off = bars('NQ')['off'][f.i]
    pd.DataFrame(dict(time_in_et=et(T[f.i]), time_out_et=et(T[f.j]), side='long', price_in=f.entry, price_out=f.exit, price_in_traded=f.entry - off, price_out_traded=f.exit - off,
                      usd_1mnq_after_costs=f.usd.round(2), worst_open_usd=f.low.round(2))).to_csv(os.path.join(HERE, f'trades_{k}.csv'), index=False)
def row(nm, m, worst=None, extra=''):
    a, p, q, h1, h2 = m['all'], m['2021-25'], m['2026'], m['2026H1'], m['2026H2']; v = lambda x: f"{x.get('net', 0):+,}"
    print(f"| {nm} | {a['wk']} | {a['win']} | {p['pf']} / {q['pf']} | {v(p)} ({p['mo']:+}) | {v(h1)} | {v(h2)} | {a['dd']:,} | {a['losing']} of {a['months']} | {worst if worst is None else format(worst, '+,')} | {extra} |")
I = D['i']; ev = lambda k: f"{I[k + '|all|50K|real']['pas']} ({I[k + '|all|50K|no edge']['pas']}), {I[k + '|all|50K|real']['days']} d"
print('versions', n); g = A['A']
row('ANY10-M', g['ANY10-M']['mid'], g['ANY10-M']['worst']['all']['net'], ev('ANY10')); row('IBS-M', g['IBS-M']['mid'], g['IBS-M']['worst']['all']['net'], ev('IBS'))
for k in ('RSI2', 'D7'): row(k + '-M', g[k + '-M']['mid'], g[k + '-M']['worst']['all']['net'])
row('always', g['ALWAYS LONG-M']['mid'], g['ALWAYS LONG-M']['worst']['all']['net'])
for k in ('RSI2-H', 'IBS-H', 'D7-H', 'TPS-H', 'ANY10-H'): row(k, g[k]['mid'])
row('noise27', D['noise27'], None, ev('noise27')); row('both', D['book'], None, ev('IBS+noise27'))
for k in ('GAP', 'GAPH', 'VWAP', 'VWAPR', 'D80', 'ONHL', 'PDHL'): b = B['B'][k]; row(k, b['mid'], b['worst']['all']['net'], f"{E[k][0]['pas']} ({E[k][1]['pas']}) gross {b['gross']['2021-25']} / {b['gross']['2026']} p {b['twins']['p_all']}")
print({k: [g[k + '-M']['mid'][s]['net'] for s in ('2021-25', '2026H1', '2026H2')] for k in ('IBS<0.1', 'IBS<0.15', 'IBS', 'IBS<0.25', 'IBS<0.3')}, 'yearly', {y: [D['years'][y]['net'], g['ANY10-M']['mid'][y]['net']] for y in ('2021', '2022', '2023', '2024', '2025', '2026')})
