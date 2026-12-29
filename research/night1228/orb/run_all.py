"""The whole lane again, under a minute: python research/night1228/orb/run_all.py   -> results.json, trades_*.csv, logs in ./logs (not committed)"""
import os, sys, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(H, 'logs'), exist_ok=True); part = lambda n: (n, subprocess.Popen([sys.executable, os.path.join(H, n + '.py')], stdout=open(os.path.join(H, 'logs', n + '.log'), 'w'), stderr=subprocess.STDOUT, env=os.environ | {'OPENBLAS_NUM_THREADS': '1'}))
bad = 0
for batch in (('run', 'checks', 'settle'), ('book', 'solid', 'family'), ('luck',)):
    for n, p in [part(n) for n in batch]: c = p.wait(); bad += c != 0; print(n, 'ok' if c == 0 else f'FAILED ({c})')
bad += 'FAIL' in open(os.path.join(H, 'logs', 'checks.log')).read(); R = json.load(open(os.path.join(H, 'results.json')))
for n in ('settle', 'book', 'solid', 'family', 'luck'): f = os.path.join(H, n + '.json'); R[n] = json.load(open(f)); os.remove(f)
json.dump(R, open(os.path.join(H, 'results.json'), 'w'), indent=1); print('results.json written' if not bad else 'SOMETHING FAILED, see logs'); sys.exit(bool(bad))
