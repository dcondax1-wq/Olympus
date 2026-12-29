"""One command, about 30 seconds: python -X utf8 research/night1228/check/all.py   (needs branch night-1228-book fetched)"""
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); go = lambda *f: [p.wait() for p in [subprocess.Popen([sys.executable, '-X', 'utf8', os.path.join(H, x + '.py')], stdout=open(os.path.join(H, 'out_' + x + '.txt'), 'w')) for x in f]]
print(go('compare', 'attack_a', 'attack_b'), go('attack_c'), go('corrected', 'verdict'), '(all 0 = fine); output in out_*.txt and *.json')
