"""Renders -> the shared kit pictures: python agency/nightly/scenes/pack.py KIND in.png NAME   (KIND: float room-tall room-wide depth-tall depth-wide close wheel)
NAME is the file in tools/web_public/agency/f/kit/ without .webp, for example flood/blue-tall. For wheel, in.png holds %02d for its 12 frames; for float, %d for its 4 things."""
import os
import sys

from PIL import Image

KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../tools/web_public/agency/f/kit")
SIZE = {"room-tall": (1104, 1987), "room-wide": (2208, 1380), "depth-tall": (552, 994), "depth-wide": (1104, 690), "close": (1440, 1080), "cut": (1280, 880)}
if __name__ == "__main__":
    kind, src, name = sys.argv[1:4]
    if kind == "wheel":
        im = Image.new("RGBA", (1760, 1320))
        for i in range(12):
            im.paste(Image.open(src % i).convert("RGBA").resize((440, 440), Image.LANCZOS), (i % 4 * 440, i // 4 * 440))
        q = 80
    elif kind == "float":
        im = Image.new("RGBA", (1024, 1024))
        for i in range(4):
            im.paste(Image.open(src % i).convert("RGBA").resize((512, 512), Image.LANCZOS), (i % 2 * 512, i // 2 * 512))
        q = 86
    else:
        im = Image.open(src).convert("L" if kind.startswith("depth") else "RGB").resize(SIZE[kind], Image.LANCZOS)
        q = 88 if kind.startswith("depth") else 80
    out = os.path.join(KIT, name + ".webp")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=q, method=6)
    print(name, os.path.getsize(out) // 1024, "KB")
