"""The sites that fly to the shops: our own sample pictures (agency/demos), laid out as web pages, without a word. python pages.py OUT"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)) + '/../../web_public/agency/demos/'; K = 2; W, H = 1280 * K, 960 * K
def cover(f, w, h, cy=.5):
    i = Image.open(D + f).convert('RGBA'); b = Image.new('RGBA', i.size, BG); b.alpha_composite(i); i = b.convert('RGB'); s = max(w / i.width, h / i.height); i = i.resize((round(i.width * s) + 1, round(i.height * s) + 1), Image.LANCZOS); x = (i.width - w) // 2; y = int((i.height - h) * cy); return i.crop((x, y, x + w, y + h))
def page(out, f, bg, ink, acc, lay, cy=.5, more=()):
    global BG; BG = (*bg, 255); p = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(p); q = lambda *a: [v * K for v in a]; soft = tuple((a * 2 + b * 3) // 5 for a, b in zip(ink, bg)); card = tuple(min(255, int(a * .9 + b * .1)) for a, b in zip(bg, ink))
    if lay == 0: p.paste(cover(f, W, 640 * K, cy), (0, 0)); g = Image.new('L', (W, 1)); [g.putpixel((x, 0), int(225 * max(0, 1 - x / (W * .62)))) for x in range(W)]; p.paste(Image.new('RGB', (W, 640 * K), bg), (0, 0), g.resize((W, 640 * K))); y = 235
    if lay == 1: p.paste(cover(f, 660 * K, 640 * K, cy), (620 * K, 0)); y = 210
    if lay == 2: p.paste(cover(f, W - 128 * K, 470 * K, cy), (64 * K, 104 * K)); y = 610
    d.ellipse(q(64, 34, 92, 62), fill=acc); d.rounded_rectangle(q(104, 42, 190, 54), 6 * K, fill=ink); [d.rounded_rectangle(q(880 + 96 * i, 44, 946 + 96 * i, 52), 4 * K, fill=ink) for i in range(2)]; d.rounded_rectangle(q(1088, 30, 1216, 66), 18 * K, fill=acc)
    if lay < 2:
        for i, w in enumerate((430, 360)): d.rounded_rectangle(q(64, y + i * 66, 64 + w, y + 46 + i * 66), 10 * K, fill=ink)
        for i, w in enumerate((330, 270)): d.rounded_rectangle(q(64, y + 156 + i * 26, 64 + w, y + 166 + i * 26), 5 * K, fill=soft)
        d.rounded_rectangle(q(64, y + 232, 262, y + 284), 26 * K, fill=acc); d.rounded_rectangle(q(280, y + 232, 440, y + 284), 26 * K, outline=ink, width=2 * K)
        for i in range(3):
            x = 64 + i * 392; d.rounded_rectangle(q(x, 684, x + 368, 916), 16 * K, fill=card)
            if i < len(more): p.paste(cover(more[i], 368 * K, 150 * K), (x * K, 684 * K))
            d.rounded_rectangle(q(x + 20, 852, x + 190, 866), 6 * K, fill=ink); d.rounded_rectangle(q(x + 20, 882, x + 280, 890), 4 * K, fill=soft)
    else:
        d.rounded_rectangle(q(64, y, 620, y + 50), 10 * K, fill=ink); d.rounded_rectangle(q(64, y + 70, 500, y + 120), 10 * K, fill=ink); [d.rounded_rectangle(q(64, y + 160 + i * 26, 420 - 50 * i, y + 170 + i * 26), 5 * K, fill=soft) for i in range(3)]; d.rounded_rectangle(q(980, y, 1216, y + 60), 30 * K, fill=acc)
        for i in range(4): d.rounded_rectangle(q(700 + i * 132, y + 120, 816 + i * 132, y + 270), 14 * K, fill=card)
    p.resize((W // 2 * 1, H // 2), Image.LANCZOS).save(out)
if __name__ == '__main__':
    o = sys.argv[1]; os.makedirs(o, exist_ok=True); C, I = (240, 78, 74), (120, 190, 255)
    page(o + '/0.png', 'detailer/blue_after.webp', (6, 9, 16), (244, 247, 252), I, 0, .4, ('detailer/black_after.webp', 'detailer/red_after.webp', 'detailer/green_after.webp'))
    page(o + '/1.png', 'cafe/cup.webp', (246, 240, 243), (22, 24, 52), C, 1, .5, ('cafe/cup.webp',))
    page(o + '/2.png', 'roofer/slate.webp', (238, 243, 248), (14, 26, 44), C, 2, .6)
    page(o + '/3.png', 'gym/rig.webp', (10, 10, 12), (250, 250, 250), (60, 92, 255), 0, .5, ('gym/rig.webp',))
    page(o + '/4.png', 'landscaping/spring.webp', (12, 26, 24), (232, 244, 238), (255, 150, 190), 1, .5, ('landscaping/summer.webp', 'landscaping/winter.webp', 'landscaping/spring.webp'))
    page(o + '/5.png', 'hvac/house-cold.webp', (8, 14, 28), (236, 244, 255), I, 1, .5, ('hvac/house-hot.webp', 'hvac/house-mild.webp', 'hvac/house-cold.webp'))
    # a call comes in: a face without a face, two round buttons, no word
    w, h = 1000, 2060; a = Image.new('RGB', (w, h), (3, 4, 8)); g = Image.new('RGB', (w, h), (3, 4, 8)); d = ImageDraw.Draw(g); d.ellipse((-300, 200, 700, 1100), fill=(30, 66, 130)); d.ellipse((400, 700, 1300, 1700), fill=(120, 30, 44)); a = g.filter(ImageFilter.GaussianBlur(220)); d = ImageDraw.Draw(a)
    for r, v in ((330, 16), (275, 26)): d.ellipse((500 - r, 620 - r, 500 + r, 620 + r), fill=tuple(min(255, c + v) for c in a.getpixel((500, 620))))
    m = Image.new('L', (w, h), 0); e = ImageDraw.Draw(m); e.ellipse((285, 405, 715, 835), fill=255); f = Image.new('RGB', (w, h), (206, 220, 240)); e = ImageDraw.Draw(f); e.ellipse((420, 480, 580, 650), fill=(70, 88, 120)); e.ellipse((330, 680, 670, 1060), fill=(70, 88, 120)); a.paste(f, (0, 0), m)
    d.rounded_rectangle((290, 960, 710, 1010), 25, fill=(240, 245, 252)); d.rounded_rectangle((380, 1050, 620, 1078), 14, fill=(130, 145, 170)); d.rounded_rectangle((370, 40, 630, 112), 36, fill=(0, 0, 0))
    for x, c, rot in ((250, (236, 60, 62), 135), (750, (44, 196, 118), 0)):
        d.ellipse((x - 125, 1580, x + 125, 1830), fill=c); t = Image.new('L', (400, 400), 0); e = ImageDraw.Draw(t); e.arc((90, -60, 380, 230), 88, 182, fill=255, width=42); e.rounded_rectangle((72, 60, 128, 130), 16, fill=255); e.rounded_rectangle((210, 192, 285, 248), 16, fill=255); t = t.rotate(-rot, center=(170, 150)).resize((250, 250), Image.LANCZOS); a.paste((255, 255, 255), (x - 106, 1611), t)
    a.save(o + '/call.png')
