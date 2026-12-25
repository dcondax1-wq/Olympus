"""python data.py [KNOWLEDGE.json]   run after brain.json was replaced: writes known.js = the copy the page uses when it is opened as a file, and the
claims the thinking walk quotes (word for word from the captain's KNOWLEDGE.json; without it the ones already in known.js stay)."""
import json, os, re, sys
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); d = json.load(open(f'{H}/brain.json')); assert len(d['regions']) == 12
WALK = {'data': 'b-stops-27', 'tape': 'd-nqflow-09', 'book': 'library-030', 'levels': 'b-stops-02', 'cross': 'library-078', 'options': 'k-options-01', 'clock': 'b-stops-16', 'news': 'k-papers-32', 'memory': 'library-120', 'mind': 'k-papers-42', 'risk': 'b-stops-19', 'fills': 'library-091'}
if len(sys.argv) > 1:
    K = {c['id']: c for c in json.load(open(sys.argv[1]))['findings']}; miss = [i for i in WALK.values() if i not in K]
    walk = {r: {k: K[i][k] for k in ('id', 'claim', 'grade', 'so_what')} for r, i in WALK.items() if i in K}
    if miss: print('not there any more (that part quotes its best claim):', miss)
else: walk = json.loads(re.search(r'window\.WALK=(\{.*\});', open(f'{H}/known.js').read()).group(1))
J = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False)
open(f'{H}/known.js', 'w').write(f'window.KNOWN={J(d)};\nwindow.WALK={J(walk)};\n'); print(d['stats']['claims'], 'claims,', len(walk), 'in the walk')
