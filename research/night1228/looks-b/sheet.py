"""contact sheet: python sheet.py DIR SUFFIX OUT [cols] [cell width] [ids]"""
import sys, glob, os
from PIL import Image, ImageDraw
d, suf, out = sys.argv[1:4]; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8; cw = int(sys.argv[5]) if len(sys.argv) > 5 else 230
fs = sorted(glob.glob(os.path.join(d, "*-%s.jpg" % suf)))
if len(sys.argv) > 6: ids = sys.argv[6].split(","); fs = [f for f in fs if os.path.basename(f).split("-")[0] in ids]
ims = [Image.open(f).convert("RGB") for f in fs]; ch = round(cw * ims[0].height / ims[0].width); rows = -(-len(ims) // cols)
S = Image.new("RGB", (cols * (cw + 6), rows * (ch + 20)), (40, 40, 44)); D = ImageDraw.Draw(S)
for i, (f, m) in enumerate(zip(fs, ims)):
    x, y = i % cols * (cw + 6), i // cols * (ch + 20); S.paste(m.resize((cw, ch), Image.LANCZOS), (x, y + 16)); D.text((x + 4, y + 2), os.path.basename(f).split("-")[0], fill=(255, 255, 255))
S.save(out, quality=78, optimize=True); print(out, S.size, os.path.getsize(out))
