"""Rendered PNGs -> the small webp files, fonts and picture facts each site ships.   python agency/demos_six/pictures.py RENDERS FONTS"""
import json, pathlib, shutil, sys
from PIL import Image

R, F = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OUT = pathlib.Path(__file__).resolve().parents[2] / "tools/web_public/agency/demos"
FONTS = {"dentist": ["onest"], "hvac": ["anybody", "hanken-grotesk"], "barber": ["bowlby-one", "hanken-grotesk"], "autorepair": ["chivo", "chivo-mono"], "landscaping": ["familjen-grotesk"], "cafe": ["bagel-fat-one", "gabarito"]}


def save(im, slug, name, w, q=78, h=None):
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    im = im.resize((w, h or round(im.height * w / im.width)), Image.LANCZOS)
    im.save(d / name, "WEBP", quality=q, alpha_quality=80, method=6)
    print(slug, name, im.size, (d / name).stat().st_size // 1024, "KB")


def have(n):
    return (R / n).exists()


if have("teeth.png"):
    im = Image.open(R / "teeth.png")
    s = im.width
    a = json.load(open(R / "teeth.json"))
    top, bot = .15, .87
    import numpy as np                                      # the shadow fades out before the picture ends, the teeth stay solid
    c = np.asarray(im.crop((0, int(top * s), s, int(bot * s)))).astype(float)
    h, w = c.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    ed = np.minimum(np.minimum(x, w - 1 - x) / (w * .10), np.minimum(y, h - 1 - y) / (h * .13)).clip(0, 1)
    ed = ed * ed * (3 - 2 * ed)
    solid = ((c[..., 3] / 255 - .8) / .15).clip(0, 1)
    c[..., 3] *= solid + (1 - solid) * ed
    im = Image.fromarray(c.astype("uint8"))
    save(im, "dentist", "arch.webp", 1000, 76)
    print("teeth", json.dumps([[t["tooth"], round(t["x"], 3), round((t["y"] - top) / (bot - top), 3)] for t in a if t["side"] == "right"]))
if have("cup.png"):
    im = Image.open(R / "cup.png").convert("RGB")
    save(im, "cafe", "cup.webp", 1600, 72)
    save(im, "cafe", "cup-s.webp", 1000, 70)
if have("house_cold.png"):
    for k in ("cold", "mild", "hot"):
        im = Image.open(R / f"house_{k}.png")
        save(im, "hvac", f"house-{k}.webp", 1000, 72)
if have("brake_wheel.png"):
    box = {}
    for k in ("hub", "pad1", "rotor", "pad2", "caliper", "wheel"):
        im = Image.open(R / f"brake_{k}.png")
        b = im.getbbox()
        box[k] = [round(b[0] / im.width, 4), round(b[1] / im.height, 4), round((b[2] - b[0]) / im.width, 4), round((b[3] - b[1]) / im.height, 4)]
        c = im.crop(b)
        save(c, "autorepair", f"{k}.webp", round(c.width * .95), 74)
    print("boxes", json.dumps(box), open(R / "brake.json").read())
if have("garden_spring.png"):
    ims = {k: Image.open(R / f"garden_{k}.png") for k in ("spring", "summer", "autumn", "winter")}
    b = [f(i.getbbox()[n] for i in ims.values()) for n, f in enumerate((min, min, max, max))]
    W, H = ims["spring"].size
    print("garden box", [b[0] / W, b[1] / H, (b[2] - b[0]) / W, (b[3] - b[1]) / H], (b[2] - b[0]) / (b[3] - b[1]))
    for k, im in ims.items():
        save(im.crop(b), "landscaping", f"{k}.webp", 960, 48)
if have("clippers.png"):
    im = Image.open(R / "clippers.png")
    save(im.crop(im.getbbox()), "barber", "clippers.webp", 230, 80)
for slug, fs in FONTS.items():
    for f in fs:
        p = F / f / "package/files"
        q = next(p.glob("*-latin-wdth-normal.woff2"), None) or next(p.glob("*-latin-wght-normal.woff2"), None) or next(p.glob("*-latin-400-normal.woff2"))
        t = OUT / slug / f"{f}.woff2"
        t.parent.mkdir(parents=True, exist_ok=True)
        if f == "bowlby-one":                                # a reserved font name: shipped exactly as published
            shutil.copy(q, t)
        else:
            from fontTools import subset
            o = subset.Options()
            o.flavor, o.layout_features = "woff2", ["kern", "liga", "tnum", "case", "ccmp", "locl", "mark", "zero"]
            font = subset.load_font(q, o)
            s = subset.Subsetter(o)
            s.populate(unicodes=[*range(32, 127), 0xA0, 0xB0, 0xB7, 0xD7, 0xE9, 0x2013, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2032, 0x2033, 0x2192, 0x2212, 0xBD, 0xBC, 0xBE])
            s.subset(font)
            subset.save_font(font, t, o)
        shutil.copy(F / f / "package/LICENSE", OUT / slug / f"{f}-OFL.txt")
        print(slug, f, t.stat().st_size // 1024, "KB")
