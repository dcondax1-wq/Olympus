"""THE OLYMPUS EMBLEM (owner 12-16: "further develop the Home Screen logo", from intro 3): renders emblem.html and writes
   - the Home Screen icons (jarvis/apple-touch-icon.png 180, icon-192.png, icon-512.png, icon-maskable-512.png: art at 80 % for the mask)
   - the 4 web layers of the moving header emblem (renaissance/assets/emblem-{base,core,r0,r1}.webp, the bold small cut)
   python tools/films/make_emblem.py        (needs node + playwright + Pillow; ~1 min; never run by tests)
   After it: bump the ?v of the icons (python tools/bump_versions.py --apply --base origin/pc) and emblem.js's V for the layers."""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "..", "web_public")


def render(out, size, scale=1.0, **opts):
    env = dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", "/opt/node22/lib/node_modules"))
    subprocess.run(["node", os.path.join(HERE, "emblem_render.js"), out, str(size), str(scale), json.dumps(opts)], check=True, env=env)
    return Image.open(out)


def main():
    with tempfile.TemporaryDirectory() as td:
        full = render(os.path.join(td, "full.png"), 2048).convert("RGB")
        mask = render(os.path.join(td, "mask.png"), 2048, 0.8).convert("RGB")
        J = os.path.join(WEB, "jarvis")
        full.resize((180, 180), Image.LANCZOS).save(os.path.join(J, "apple-touch-icon.png"), optimize=True)
        full.resize((192, 192), Image.LANCZOS).save(os.path.join(J, "icon-192.png"), optimize=True)
        full.resize((512, 512), Image.LANCZOS).save(os.path.join(J, "icon-512.png"), optimize=True)
        mask.resize((512, 512), Image.LANCZOS).save(os.path.join(J, "icon-maskable-512.png"), optimize=True)
        A = os.path.join(WEB, "renaissance", "assets")
        for name, opts in (("base", {"only": ["base"]}), ("core", {"only": ["core"]}),
                           ("r0", {"only": ["ring"], "flat": 0}), ("r1", {"only": ["ring"], "flat": 1})):
            im = render(os.path.join(td, name + ".png"), 1024, 1, bg=False, small=2.1, **opts).convert("RGBA")
            im.resize((240, 240), Image.LANCZOS).save(os.path.join(A, "emblem-%s.webp" % name), "WEBP", quality=90, alpha_quality=90, method=6)
    print("emblem: 4 icons (jarvis/) + 4 layers (renaissance/assets/) written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
