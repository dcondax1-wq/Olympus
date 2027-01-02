"""One picture per made thing, to look at: his screen, the page's top at 390 px, the whole page cut in columns, the page at 1440 px.
python3 tests/night0102/sheet.py OUTDIR OUT.png M001 M005 ...    (--plain: only his screens, side by side)"""
import os, sys
from PIL import Image, ImageDraw
a = [x for x in sys.argv[1:] if not x.startswith('--')]; d, out, ids = a[0], a[1], a[2:]; plain = '--plain' in sys.argv; H = 620
def fit(im, h): return im.resize((max(1, round(im.width * h / im.height)), h))
def row(i):
    parts = []; p = lambda s: os.path.join(d, i + s)
    if os.path.exists(p('.png')): parts.append(fit(Image.open(p('.png')).convert('RGB'), H))
    if not plain and os.path.exists(p('-all.png')):
        im = Image.open(p('-all.png')).convert('RGB'); w = 200; im = im.resize((w, max(1, round(im.height * w / im.width))))
        for y in range(0, min(im.height, H * 6), H): parts.append(im.crop((0, y, w, min(y + H, im.height))))
        if os.path.exists(p('-wide.png')): parts.append(Image.open(p('-wide.png')).convert('RGB').resize((640, 400)))
    return parts
def paste(parts, label):
    w = sum(x.width + 8 for x in parts) or 10; im = Image.new('RGB', (w, H + 16), (90, 90, 90)); x = 0
    for q in parts: im.paste(q, (x, 16)); x += q.width + 8
    ImageDraw.Draw(im).text((4, 2), label, fill=(255, 255, 255)); return im
rows = [paste(row(i), i) for i in ids]
if plain: w = sum(r.width + 6 for r in rows); s = Image.new('RGB', (w, H + 16)); x = 0
else: s = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 6 for r in rows))); x = 0
for r in rows: s.paste(r, (x, 0) if plain else (0, x)); x += (r.width if plain else r.height) + 6
s.save(out); print(out, s.size)
