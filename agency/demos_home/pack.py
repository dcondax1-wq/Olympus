"""Renders -> web pictures: python agency/demos_home/pack.py RENDER_DIR (a small draft stands in until the full render is there)."""
import os, sys
import numpy as np
from PIL import Image
S = sys.argv[1]; W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/web_public/agency/demos")
def im(*names):
    for i, n in enumerate(names):
        p = f"{S}/{n}.png"
        if os.path.exists(p):
            if i: print("DRAFT", n)
            try: x = Image.open(p); x.load(); return x
            except OSError: continue
def put(x, path, q=80, size=None):
    if x is None: return print("missing", path)
    if size: x = x.resize(size, Image.LANCZOS)
    x.save(f"{W}/{path}", quality=q, method=6) if path.endswith("webp") else x.convert("RGB").save(f"{W}/{path}", quality=q, optimize=True, progressive=True)
    print(path, os.path.getsize(f"{W}/{path}") // 1024, "KB", x.size)
for s in ("cold", "warm", "july"):
    for v, z in (("wide", (2208, 1380)), ("tall", (1104, 1987))): put(im(f"f_{s}_{v}", f"d_{s}_{v}").convert("RGB"), f"climate/{s}-{v}.webp", 78, z)
for a, b, z in (("kc", "kid-cold", (1440, 990)), ("kw", "kid-warm", (1440, 990)), ("old", "furnace-old", (1280, 880)), ("new", "furnace-new", (1280, 880))): put(im("x_" + a, "e_" + a).convert("RGB"), f"climate/{b}.webp", 78, z)
for v, z in (("wide", (2208, 1380)), ("tall", (1104, 1987))):
    put(im(f"k_{v}_f", f"k_{v}").convert("RGB"), f"pipes/room-{v}.webp", 80, z); put(im(f"z_{v}").convert("L"), f"pipes/depth-{v}.webp", 88, (z[0] // 2, z[1] // 2))
for a in ("old", "new"): put(im("x_cut" + a, "c_" + a).convert("RGB"), f"pipes/pipe-{a}.webp", 80, (1280, 880))
at = Image.new("RGBA", (1024, 1024))
for i, n in enumerate(("duck", "lemon", "bowl", "spoon")): at.paste(im("fl_" + n).convert("RGBA").resize((512, 512), Image.LANCZOS), (i % 2 * 512, i // 2 * 512))
a = np.asarray(at).astype(float); d = a[:512, :512]; m = (d[..., 0] > d[..., 2] * 1.25) & (d[..., 1] > d[..., 2]); d[..., 1][m] = np.clip(d[..., 1][m] * 1.10, 0, 255); d[..., 2][m] *= .42   # a yellower duck
put(Image.fromarray(a.astype("uint8")), "pipes/float.webp", 86)
fr = [im(f"wh{i:02d}", "wh0") for i in range(12)]; wh = Image.new("RGBA", (440 * 4, 440 * 3))
for i, f in enumerate(fr): wh.paste(f.convert("RGBA").resize((440, 440), Image.LANCZOS), (i % 4 * 440, i // 4 * 440))
put(wh, "pipes/wheel.webp", 84); put(im("valve"), "pipes/valve.webp", 86, (1024, 512))
