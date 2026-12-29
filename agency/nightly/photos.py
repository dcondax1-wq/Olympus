"""The photo set the nightly drafts share (one time, about 4 MB): crops cut from Poly Haven's 360-degree scenes and our own Blender
renders of Poly Haven models. Everything there is CC0 (free for any use, no credit needed; we write the source down anyway) and its
public API is open to tools and commercial use (polyhaven.com/our-api, read 2026-12-27). Run by hand only when a trade needs a new
picture; the nightly run never downloads photos.

    python -m agency.nightly.photos <folder for the big 360 files> [<folder with the renders>]
    python -m agency.nightly.photos <folder for the big 360 files> --only room-day,mirror-room      (adds these, leaves the others alone)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "agency", "f", "kit", "img")
UA = {"User-Agent": "agency-draft/1.0 (website draft builder)"}
# name: (scene, yaw, pitch, field of view wide, yaw for the tall phone cut, brightness, colour)
SHOTS = {
    "hvac-hearth": ("lythwood_lounge", -150, -4, 84, -172, .96, .58), "snow-night": ("blaubeuren_church_square", -22, 6, 88, -8, .92, .75),
    "boiler": ("boiler_room", 172, 0, 84, 178, 1.0, 1.0), "bath": ("modern_bathroom", -160, -6, 92, -170, 1.08, .9),
    "kitchen": ("brown_photostudio_02", -172, -3, 88, -178, 1.08, 1.05), "loft-window": ("brown_photostudio_02", 40, -4, 88, 60, 1.05, 1.05),
    "house-night": ("ladybrand_heritage_house", -14, 3, 82, -24, 1.0, .95), "old-board": ("distribution_board", 108, 0, 80, 118, .95, .9),
    "shell": ("interior_construction", 42, -4, 88, 30, 1.05, .8), "wood-kitchen": ("kiara_interior", 172, -4, 82, 178, 1.08, .95),
 "garden-house": ("studio_garden", 118, -2, 88, 150, 1.05, 1.05),
    "garden-wall": ("studio_garden", -48, -3, 88, -20, 1.05, 1.05), "lawn-beds": ("symmetrical_garden_02", -4, -7, 86, -5, 1.0, .95),
    "maple": ("killesberg_park", -72, -3, 84, -62, 1.12, 1.1), "trees": ("garden_nook", 62, 4, 88, 40, 1.0, 1.0),
    "bay": ("autoshop_01", 28, -3, 80, 20, 1.02, 1.1), "lift": ("autoshop_01", -148, -2, 84, -152, 1.02, 1.1),
    "shop-door": ("machine_shop_02", -48, 0, 88, -40, 1.0, 1.0),
 "tile-edge": ("balcony", 96, 12, 80, 100, 1.05, 1.0),
 "green-wall": ("photo_studio_loft_hall", -62, -2, 84, -50, 1.08, 1.0),

    "sun-room": ("lebombo", 66, -6, 90, 60, 1.05, .9),
    # one dining room at noon and at night, turned so table and fireplace sit in the same place; and a bright room with a mirror
    "room-day": ("warm_restaurant", -146, -7, 84, -152, 1.0, .9), "room-night": ("warm_restaurant_night", -154.5, -7, 84, -160.5, .8, .62), "room-window": ("warm_restaurant", -8, -6, 84, -2, 1.0, .95),
    "mirror-room": ("brown_photostudio_01", -52, -4, 84, -62, 1.08, .9),
}
# a sign with a name on it is painted over with the stone beside it: (left, top, right, bottom, how far to the left the stone is taken)
PATCH = {("hvac-hearth", "w"): (292, 416, 365, 452, 76), ("hvac-hearth", "p"): (279, 566, 338, 597, 60)}
RENDERS = {"roof-clear": "roof_clear", "roof-storm": "roof_storm", "wrench": "wrench"}


def _get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read()


def scene(name, folder):
    p = os.path.join(folder, name + ".jpg")
    if not os.path.exists(p):
        data = _get(json.loads(_get("https://api.polyhaven.com/files/" + name))["tonemapped"]["url"])
        os.makedirs(folder, exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(data)
    return p


def persp(a, yaw, pitch, fov, w, h):
    """one flat camera view out of the 360 picture"""
    import numpy as np
    from PIL import Image
    H, W = a.shape[:2]
    f = .5 * w / np.tan(np.radians(fov) / 2)
    x, y = np.meshgrid(np.arange(w) - w / 2 + .5, -(np.arange(h) - h / 2 + .5))
    p = np.radians(pitch)
    y2, z2 = y * np.cos(p) + f * np.sin(p), -y * np.sin(p) + f * np.cos(p)
    lon, lat = np.arctan2(x, z2) + np.radians(yaw), np.arctan2(y2, np.hypot(x, z2))
    u, v = (lon / (2 * np.pi) + .5) * W % W, np.clip((.5 - lat / np.pi) * H, 0, H - 1.001)
    u0, v0 = np.floor(u).astype(int) % W, np.floor(v).astype(int)
    du, dv, u1, v1 = (u - np.floor(u))[..., None], (v - v0)[..., None], (u0 + 1) % W, v0 + 1
    o = (a[v0, u0] * (1 - du) + a[v0, u1] * du) * (1 - dv) + (a[v1, u0] * (1 - du) + a[v1, u1] * du) * dv
    return Image.fromarray(np.clip(o, 0, 255).astype("uint8"))


def main(argv):
    import numpy as np
    from PIL import Image, ImageEnhance, ImageOps, ImageFilter
    Image.MAX_IMAGE_PIXELS = None
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else []
    big, ren = argv[0], argv[1] if len(argv) > 1 and not only else ""
    os.makedirs(OUT, exist_ok=True)
    for f in [] if only else os.listdir(OUT):
        if f.endswith((".webp", ".json")):
            os.remove(os.path.join(OUT, f))
    credits = json.load(open(os.path.join(OUT, "credits.json"), encoding="utf-8"))["photos"] if only else {}

    def save(im, name, cut):
        im = im.filter(ImageFilter.UnsharpMask(1.0, 35, 3))
        p = os.path.join(OUT, f"{name}-{cut}.webp")
        for q in (66, 58, 50, 42, 36, 30):          # leaves and grass are heavy: the same look for about the same weight
            im.save(p, quality=q, method=6)
            if os.path.getsize(p) <= (150_000 if cut == "w" else 110_000):
                break

    cache = {}
    for name, (sc, yaw, pitch, fov, yawp, br, sat) in SHOTS.items():
        if only and name not in only:
            continue
        if sc not in cache:
            cache.clear()
            cache[sc] = np.asarray(Image.open(scene(sc, big)).convert("RGB"))
        a = cache[sc]
        for cut, im in (("w", persp(a, yaw, pitch, fov, 1440, 900)), ("p", persp(a, yawp, pitch, 52, 720, 1200))):
            if (name, cut) in PATCH:
                x0, y0, x1, y1, dx = PATCH[(name, cut)]
                m = Image.new("L", (x1 - x0, y1 - y0), 0)
                m.paste(255, (3, 3, x1 - x0 - 3, y1 - y0 - 3))
                im.paste(im.crop((x0 - dx, y0, x1 - dx, y1)), (x0, y0), m.filter(ImageFilter.GaussianBlur(2)))
            im = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(br)).enhance(1.06)).enhance(sat)
            save(im, name, cut)
        credits[name] = {"source": "https://polyhaven.com/a/" + sc, "license": "CC0", "made": "a crop of the 360 scene"}
    for name, f in RENDERS.items():
        p = os.path.join(ren, f + ".png") if ren else ""
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        save(im, name, "w")
        cx = {"wrench": .4}.get(name, .5)
        w = 600
        x = int(min(max(0, 1600 * cx - w / 2), 1600 - w))
        save(im.crop((x, 0, x + w, 1000)).resize((720, 1200), Image.LANCZOS), name, "p")
        credits[name] = {"source": "our own Blender render with Poly Haven models and textures", "license": "CC0"}
    # the pencil version of a finished room (the "drawing becomes the kitchen" look)
    for name in () if only else ("kitchen", "wood-kitchen"):
        for cut in ("w", "p"):
            g = ImageOps.grayscale(Image.open(os.path.join(OUT, f"{name}-{cut}.webp")))
            g = g.filter(ImageFilter.MedianFilter(3))
            inv = ImageOps.invert(g).filter(ImageFilter.GaussianBlur(7))
            d = np.asarray(g, float) * 255 / np.maximum(1, 256 - np.asarray(inv, float))
            d = np.clip((np.clip(d, 0, 255) / 255) ** 3.2 * 255, 0, 255).astype("uint8")
            Image.fromarray(d).save(os.path.join(OUT, f"{name}-line-{cut}.webp"), quality=50, method=6)
        credits[name + "-line"] = {"source": credits[name]["source"], "license": "CC0", "made": "a pencil drawing made from our crop"}
    with open(os.path.join(OUT, "credits.json"), "w", encoding="utf-8") as fh:
        json.dump({"note": "every picture here is CC0 or our own render; none shows a client's own work", "photos": credits}, fh, indent=1)
        fh.write("\n")
    print(len(os.listdir(OUT)), "files", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1:])
