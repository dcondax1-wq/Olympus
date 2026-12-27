"""Window frost, grown as ferns from one corner: python agency/demos_home/frost.py OUT.webp"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
random.seed(12); Z = 1800; im = Image.new("L", (Z, Z), 0); d = ImageDraw.Draw(im)
def fern(x, y, a, L, w, lv, br):
    n = max(3, int(L / 7)); cur = random.uniform(-.011, .011)
    for i in range(n):
        k = 1 - i / n; x2, y2 = x + math.cos(a) * L / n, y + math.sin(a) * L / n
        d.line((x, y, x2, y2), fill=int(br * (.55 + .45 * k)), width=max(1, round(w * (k * .8 + .2))))
        if lv and i > 1 and i % (2 if lv > 1 else 2) == 0:
            for s in (-1, 1): fern(x2, y2, a + s * (1.02 + random.uniform(-.09, .09)), L * (.36 if lv > 1 else .30) * (k ** .8) * random.uniform(.6, 1.1), w * .55, lv - 1, br * .86)
        x, y, a = x2, y2, a + cur + random.uniform(-.02, .02)
for i in range(46):
    t = random.random() ** 1.5; q = t * Z * .95; L = (Z * .62) * (1 - t) ** 1.3 * random.uniform(.5, 1.05) + 70; a = random.uniform(.12, .85)
    if i % 2: fern(q, 0, math.pi / 2 - a * (1 - t * .5) + random.uniform(-.2, .2), L, 5, 2, 235)
    else: fern(0, q, a * (1 - t * .5) + random.uniform(-.2, .2), L, 5, 2, 235)
im = im.resize((900, 900), Image.LANCZOS); im = ImageChops.lighter(im, im.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .75)))
im.save(sys.argv[1], quality=62, method=6)
