"""Renders (PNG in $ART_OUT) -> the small webp pictures the demo pages use. python export.py roofer|detailer|restaurant ..."""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

SRC = os.environ.get("ART_OUT", "/tmp/art")
DST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "web_public", "agency", "demos")
SETS = {
    "roofer": {f"roof_{k}": k for k in ("before", "charcoal", "weathered", "slate", "terracotta")},
    "detailer": {f"car_{p}_{s}": f"{p}_{s}" for p in ("red", "black", "blue", "white") for s in ("before", "after")},
    "restaurant": {f"dish_{d}_{i}": f"{d}_{i}" for d in ("pizza", "pasta", "tiramisu") for i in range(5)},
}


def grade(name, im):
    a = np.asarray(im, np.float32) / 255
    h = np.linspace(0, 1, a.shape[0])[:, None, None]
    if name == "before":       # a heavier sky: darker towards the top, only where it is sky-bright
        lum = a.mean(2, keepdims=True)
        sky = np.clip((lum - .42) / .18, 0, 1) * (h < .32)
        a = a * (1 - sky * (.50 - 1.05 * h))
    a = np.clip(a, 0, 1)
    a = a + .10 * (a - a * a) * (a - .5) * 4          # a touch of contrast
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1, 55, 2))


for d in sys.argv[1:]:
    for src, name in SETS[d].items():
        p = os.path.join(SRC, src + ".png")
        im = Image.open(p).convert("RGB") if os.path.exists(p) else None
        if im is None or im.width < 900:
            print("skip", src)
            continue
        out = os.path.join(DST, d, name + ".webp")
        grade(name, im).save(out, quality=66 if d == "roofer" else 74, method=6)
        print(name, os.path.getsize(out) // 1024, "kB")
