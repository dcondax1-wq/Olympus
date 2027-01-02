"""Builds the files the Windows part downloads (branch looks-files) from the design folder.
    python pack.py <design folder> <fonts folder> <out folder>
Out: icons-<look>.zip (logos 256 and 48 px + _tile.png, the empty tile for apps we have no mark for), fonts.zip, <look>.jpg, <look>-1920.mp4 (and -2880 where there is one), peak.png,
files.json (name, size, sha256: a second install only fetches what changed). Needs cv2, numpy, scipy, Pillow (the design folder's own)."""
import sys, os, json, glob, hashlib, zipfile, shutil
D, F, O = sys.argv[1:4]; sys.dont_write_bytecode = True; sys.path.insert(0, D + '/icons')
import numpy as np, cv2, make as M
from PIL import Image
os.makedirs(O, exist_ok=True); KEYS = json.loads(open(D + '/page/keys.js').read().split('window.KEYS=')[1].split(';window.MKEYS')[0]) + ['coinbase', 'venmo', 'minecraft', 'lock']
def zipit(name, items):                 # same input = same bytes, so files.json stays the same
    with zipfile.ZipFile(f'{O}/{name}', 'w', zipfile.ZIP_STORED) as z:
        for n, b in sorted(items): i = zipfile.ZipInfo(n, (2027, 1, 2, 0, 0, 0)); z.writestr(i, b)
def best(*c): return next((p for p in c if os.path.exists(p)), None)
for s in M.LOOKS:
    it = [(f'{k}{e}.png', open(p, 'rb').read()) for k in KEYS for e in ('', '@48') for p in [f'{D}/icons/out/{s}/{k}{e}.png'] if os.path.exists(p)]
    I = M.icon(s, np.zeros((256, 256), np.float32)); ok, b = cv2.imencode('.png', M.png(I, 256)); it.append(('_tile.png', b.tobytes())); zipit(f'icons-{s}.zip', it); print(s, len(it))
    p = best(f'{D}/page/v/{s}.jpg', f'{D}/page/v/{s}.webp'); im = Image.open(p).convert('RGB')
    v = best(f'{D}/full/{s}-1920.mp4', f'{D}/full/{s}.mp4', *{'blackout': [f'{D}/bloom/bloom.mp4'], 'summit': [f'{D}/summit/summit.mp4']}.get(s, []), f'{D}/page/v/{s}.mp4'); w = best(f'{D}/full/{s}-2880.mp4')
    for a, e in ((v, 1920), (w, 2880)):
        if os.path.exists(f'{O}/{s}-{e}.mp4'): os.remove(f'{O}/{s}-{e}.mp4')
        if a: shutil.copyfile(a, f'{O}/{s}-{e}.mp4')
    if v:                               # the still picture is the film's own first picture, so nothing jumps when the film starts
        ok, f0 = cv2.VideoCapture(v).read()
        if ok and f0.shape[1] >= im.width: im = Image.fromarray(f0[..., ::-1].copy())
    im.save(f'{O}/{s}.jpg', quality=93, subsampling=0); print(s, im.size, v or 'no film yet', w or '')
Image.open(f'{D}/page/v/peak.webp').convert('RGBA').save(f'{O}/peak.png', optimize=True)
zipit('fonts.zip', [(os.path.basename(f), open(f, 'rb').read()) for f in glob.glob(F + '/*')])
L = [dict(name=os.path.basename(f), size=os.path.getsize(f), sha256=hashlib.sha256(open(f, 'rb').read()).hexdigest()) for f in sorted(glob.glob(O + '/*')) if not f.endswith('files.json')]
json.dump(dict(files=L), open(O + '/files.json', 'w'), indent=1); print(sum(f['size'] for f in L) // 1024, 'KB')
