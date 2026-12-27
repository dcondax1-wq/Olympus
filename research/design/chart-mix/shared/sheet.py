"""side by side: python3 shared/sheet.py OUT.jpg HEIGHT a.jpg b.jpg ..."""
import sys
from PIL import Image
o, h = sys.argv[1], int(sys.argv[2]); ims = [Image.open(x) for x in sys.argv[3:]]; ims = [i.resize((int(i.width*h/i.height), h), Image.LANCZOS) for i in ims]
W = sum(i.width for i in ims) + 16*(len(ims)-1); s = Image.new('RGB', (W, h), (60, 60, 60)); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width+16
s.save(o, quality=90); print(s.size)
