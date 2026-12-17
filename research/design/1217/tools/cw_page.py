"""Build + stage the colorway picker ("Home colorways") for ONE Artifact publish.
- the page body (no document skeleton: the Artifact host adds one) with _kit/cw.js and the visible rounds inlined;
- d5.html (the Deck, finalized: emblem inlined) for the live try, and the round screenshots as cw/<id>.webp.
Usage: python3 tools/cw_page.py <dst>   -> prints the files list (JSON) to pass with root=<dst>."""
import json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import finalize
from PIL import Image

SRC = pathlib.Path(__file__).resolve().parent.parent
DST = pathlib.Path(sys.argv[1])
if DST.exists():
    shutil.rmtree(DST)
(DST / 'cw').mkdir(parents=True)
R = json.loads((SRC / '_kit/cw_rounds.json').read_text(encoding='utf-8'))
KEEP = ('id', 'fam', 'name', 'note', 'canvas', 'surface', 'ink', 'accent', 'top', 'bg', 'faces', 'glows', 'sheen', 'flat', 'outline', 'halo')
rounds, size = [], None
for r in sorted(R['rounds'], key=lambda r: -r['n']):
    if r.get('show') is False:
        continue
    seeds = []
    for s in r['seeds']:
        shot = SRC / 'shots/cw' / (s['id'] + '.webp')
        if not shot.exists():
            sys.exit('missing shot ' + shot.name + ' (run tools/cw_round.js ' + str(r['n']) + ')')
        size = size or Image.open(shot).size
        shutil.copy2(shot, DST / 'cw' / shot.name)
        seeds.append({**{k: s[k] for k in KEEP if k in s}, 'shot': 'cw/' + shot.name})
    rounds.append({'n': r['n'], 'title': r['title'], 'lede': r.get('lede', ''), 'seeds': seeds})
data = {'rounds': rounds, 'w': size[0], 'h': size[1]}
js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
page = (SRC / '_src/colorways.src.html').read_text(encoding='utf-8')
assert '/*@CW_DATA*/' in page and '/*@CW_JS*/' in page
page = page.replace('/*@CW_DATA*/', js).replace('/*@CW_JS*/', (SRC / '_kit/cw.js').read_text(encoding='utf-8'))
(DST / 'index.html').write_text(page, encoding='utf-8')
shutil.copy2(SRC / 'd5.html', DST / 'd5.html')
out = finalize.process(DST / 'd5.html', verbose=False)
if out:
    sys.exit('d5.html still points outside: ' + str(out))
files = ['d5.html'] + ['cw/' + p.name for p in sorted((DST / 'cw').iterdir())]
print(json.dumps([{'path': f} for f in files]))
total = sum((DST / f).stat().st_size for f in files) + (DST / 'index.html').stat().st_size
print('rounds', [(r['n'], len(r['seeds'])) for r in rounds], 'files', len(files), 'MB', round(total / 1e6, 2), file=sys.stderr)
