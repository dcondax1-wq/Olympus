"""The rendered layers of scenes/dash.py -> <name>-{p,w}.bin + the still pictures of the dash kit (needs bpy only to read EXR).

    python agency/nightly/scenes/pack_dash.py RENDER_DIR NAME [p|w ...]"""
import io
import json
import os
import struct
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw

KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "web_public", "agency", "f", "kit", "dash")
ORDER = ["amb", "dial"] + ["l_" + n for n in ("engine", "oil", "temp", "battery", "brake", "tyre")]
NEEDLE, SHADE, SPOT = [[.80, .09, .02], .34, .35], .35, .34


def rd(p):
    i = bpy.data.images.load(p, check_existing=False)
    i.colorspace_settings.name = "Non-Color"
    a = np.empty(len(i.pixels), np.float32)
    i.pixels.foreach_get(a)
    return np.maximum(a.reshape(i.size[1], i.size[0], -1)[::-1, :, :3], 0)


def film(x):
    return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)


def enc(x, m, q):
    f = io.BytesIO()
    Image.fromarray((np.clip(x / m, 0, 1) ** (1 / 2.2) * 255 + .5).astype("uint8")).save(f, "webp", quality=q, method=6)
    return f.getvalue()


def needle(im, g, deg):
    """the hand of the dial for the still pictures (the page draws its own)"""
    w, h = im.size
    k = 4
    big = Image.new("RGBA", (w * k // 2, h * k // 2), (0, 0, 0, 0))
    W, H = big.size
    at = lambda x, y: ((g["c"][0] + (g["r"][0] - g["c"][0]) * x + (g["t"][0] - g["c"][0]) * y) * W, (g["c"][1] + (g["r"][1] - g["c"][1]) * x + (g["t"][1] - g["c"][1]) * y) * H)  # noqa: E731
    a = np.radians(222 - deg * 2.2)
    n, s = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    d = ImageDraw.Draw(big)
    d.polygon([at(*(n * r + s * z)) for r, z in ((-.2, .024), (.83, .009), (.83, -.009), (-.2, -.024))], fill=(200, 60, 24, 255))
    d.polygon([at(.078 * np.cos(t), .078 * np.sin(t)) for t in np.linspace(0, 6.283, 60)], fill=(24, 27, 27, 255))
    big = big.resize((w, h), Image.LANCZOS)
    im.paste(big, (0, 0), big)
    return im


def main(src, name, views):
    for v in views:
        geo = json.load(open(f"{src}/{v}-geo.json"))
        L = {k: rd(f"{src}/{v}-{k}.exr") for k in ORDER}
        K = [rd(f"{src}/{v}-k{i}.exr") for i in range(10)]
        ma, md, ml = (float(np.percentile(np.concatenate([x.reshape(-1) for x in xs]), q)) for xs, q in (([L["amb"], *K], 99.93), ([L["dial"]], 99.95), ([L[k] for k in ORDER[2:]], 99.98)))
        ml = max(ml, 3.1)                                            # the lamps are small: never clip them
        out = [enc(L[k], {"a": ma, "d": md, "l": ml}[k[0]], 84 if k == "amb" else 76 if k == "dial" else 66) for k in ORDER] + [enc(x, ma, 82) for x in K]
        head = {"w": geo["w"], "h": geo["h"], "order": ORDER, "box": geo["box"], "geo": geo["geo"], "n": [len(x) for x in out], "gain": {"amb": round(ma, 4), "dial": round(md, 4), "lamp": round(ml, 4)}, "needle": NEEDLE, "shade": SHADE, "spot": SPOT, **({"fit": {"top": .006, "see": .9}} if v == "w" else {})}
        h = json.dumps(head, separators=(",", ":")).encode()
        open(f"{KIT}/{name}-{v}.bin", "wb").write(struct.pack("<I", len(h)) + h + b"".join(out))
        e = L["l_engine"]
        up = np.stack([np.asarray(Image.fromarray(e[..., i]).resize((geo["w"], geo["h"]), Image.BILINEAR)) for i in range(3)], -1)
        dial = L["dial"] if L["dial"].shape == L["amb"].shape else np.stack([np.asarray(Image.fromarray(L["dial"][..., i]).resize((geo["w"], geo["h"]))) for i in range(3)], -1)
        for tag, x in (("", L["amb"]), ("-on", L["amb"] + dial + up)):
            needle(Image.fromarray((film(x) * 255).astype("uint8")), geo["geo"], 0).save(f"{KIT}/{name}{tag}-{v}.webp", quality=80, method=6)
        print(v, head["gain"], sum(head["n"]) // 1024, "KB; still", os.path.getsize(f"{KIT}/{name}-{v}.webp") // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or ["p", "w"])
