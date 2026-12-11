"""Contact sheet of every design (labels = what the owner replies with)."""
import json, sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
L = json.load(open(src + "/list.json"))
S = 0.42; w, h = int(390 * S), int(844 * S); cols = 10; lab = 34
rows = (len(L) + cols - 1) // cols
im = Image.new("RGB", (cols * (w + 12) + 12, rows * (h + lab + 12) + 12), (11, 12, 14))
d = ImageDraw.Draw(im)
try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
except Exception: f = ImageFont.load_default()
for i, it in enumerate(L):
    x = 12 + (i % cols) * (w + 12); y = 12 + (i // cols) * (h + lab + 12)
    t = Image.open(f"{src}/{it['name']}.png").convert("RGB").resize((w, h), Image.LANCZOS)
    im.paste(t, (x, y + lab))
    parts = it["lab"].split(" ", 2)
    d.text((x, y + 6), {"mffu":"MFFU","jarvis":"JARVIS"}.get(parts[0], parts[0].title()) + " " + parts[1], fill=(241, 193, 75), font=f)
im.quantize(256).save(out, optimize=True)
print(out, im.size)
