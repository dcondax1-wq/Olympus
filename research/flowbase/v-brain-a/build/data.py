"""python data.py KNOWLEDGE.json   run after brain.json was replaced by the captain's: adds to it the claims the thinking walk quotes (word for
word and with their grade of today, from his KNOWLEDGE.json) and writes known.js, the same data for when the page is opened as a file."""
import json, os, sys
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); d = json.load(open(f'{H}/brain.json')); assert len(d['regions']) == 12
WALK = {'data': 'b-stops-27', 'tape': 'd-nqflow-09', 'book': 'library-030', 'levels': 'b-stops-02', 'cross': 'library-078', 'options': 'k-options-25', 'clock': 'k-pros-02', 'news': 'k-papers-32', 'memory': 'library-120', 'mind': 'k-papers-42', 'risk': 'b-stops-19', 'fills': 'library-091'}
K = {c['id']: c for c in json.load(open(sys.argv[1]))['findings']}; miss = [i for i in WALK.values() if i not in K]
walk = {r: {k: K[i][k] for k in ('id', 'claim', 'grade', 'so_what')} for r, i in WALK.items() if i in K}; d['walk'] = walk
if miss: print('not there any more (that part quotes its best claim):', miss)
for r, w in walk.items(): print(f"  {r:8}{w['grade']} {w['id']:13}{w['claim']}")
if walk.get('levels', {}).get('grade') != 'A': print('LOOK: the claim behind "Pass" is not proven any more')
J = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False)
open(f'{H}/brain.json', 'w').write(J(d)); open(f'{H}/known.js', 'w').write(f'window.KNOWN={J(d)};\n'); print(d['stats']['claims'], 'claims,', len(walk), 'in the walk', d['stats']['grades'])
