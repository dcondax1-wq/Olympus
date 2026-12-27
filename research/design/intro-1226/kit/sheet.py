"""python sheet.py OUT.jpg WIDTH_EACH COLUMNS picture...   pictures side by side (jpg, small): look at one sheet, not at ten files"""
import sys
from PIL import Image
out, w, c, fs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
im = [Image.open(f).convert('RGB') for f in fs]; im = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in im]; h = max(i.height for i in im); r = -(-len(im) // c)
o = Image.new('RGB', (c * w + (c - 1) * 6, r * h + (r - 1) * 6), (60, 60, 60)); [o.paste(i, ((k % c) * (w + 6), (k // c) * (h + 6))) for k, i in enumerate(im)]; o.save(out, quality=90); print(o.size)
