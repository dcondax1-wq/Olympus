"""The gallery stills (thumb.jpg, 560 x 476) from the exported webp pictures: each shows the one thing a finger does on that site."""
import os

from PIL import Image, ImageDraw, ImageFilter

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "web_public", "agency", "demos")
W, H = 560, 476


def pic(d, n, top):
    im = Image.open(os.path.join(D, d, n + ".webp")).convert("RGB")
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    y = round((im.height - H) * top)
    return im.crop((0, y, W, y + H))


a, b = pic("roofer", "before", .62), pic("roofer", "charcoal", .62)
b.paste(a.crop((0, 0, W * 46 // 100, H)), (0, 0))
ImageDraw.Draw(b).line([(W * 46 // 100, 0), (W * 46 // 100, H)], fill="#d8322a", width=5)
b.save(os.path.join(D, "roofer", "thumb.jpg"), quality=70, optimize=True)

a, b = pic("detailer", "red_before", .9), pic("detailer", "red_after", .9)
m = Image.new("L", (W, H))
ImageDraw.Draw(m).line([(20, 400), (150, 300), (290, 420), (420, 250), (540, 330)], fill=255, width=150, joint="curve")
Image.composite(b, a, m.filter(ImageFilter.GaussianBlur(14))).save(os.path.join(D, "detailer", "thumb.jpg"), quality=80, optimize=True)

pic("restaurant", "pizza_1", .72).save(os.path.join(D, "restaurant", "thumb.jpg"), quality=82, optimize=True)
for d in ("roofer", "detailer", "restaurant"):
    print(d, os.path.getsize(os.path.join(D, d, "thumb.jpg")) // 1024, "kB")
