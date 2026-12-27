"""python3 sheet.py <out.jpg> <columns> <width> <picture> ... : pictures side by side for one look"""
import sys
from PIL import Image
out, cols, wid = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for f in sys.argv[4:]:
    im = Image.open(f).convert('RGB')
    ims.append(im.resize((wid, round(im.size[1] * wid / im.size[0]))))
rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
hs = [max(i.size[1] for i in r) for r in rows]
s = Image.new('RGB', (cols * wid + (cols - 1) * 12, sum(hs) + 12 * (len(rows) - 1)), (70, 70, 70))
y = 0
for r, h in zip(rows, hs):
    for i, im in enumerate(r):
        s.paste(im, (i * (wid + 12), y))
    y += h + 12
s.save(out, quality=86)
print(out, s.size)
