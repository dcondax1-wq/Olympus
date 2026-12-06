"""The OLYMPUS Home Screen icon, 3D (2026-12-06, night-globe; owner: "a better Home Screen APP LOGO that's 3D").

A real 3D render (three.js, the vendored tools/web_public/jarvis/three.module.min.js) in headless Chromium: a polished gold temple
(stepped base, eight fluted columns, a bevelled pediment) lit by a warm key and a violet rim, standing in a violet glow on near-black,
with a soft reflection on a glass floor. Owner's colours: black #050308, violet #9d59ee, gold #f1c14b.

    python tools/make_icon3d.py                       # write the icon set (the 'temple' look)
    python tools/make_icon3d.py --variant orb         # the other look (a violet planet with a gold ring)
    python tools/make_icon3d.py --preview <dir>       # both looks at 1024 + 60 px previews into <dir>, nothing in the repo changes

Writes (RGB, full-bleed squares: iOS rounds the corners itself):
    web/icons/        icon-1024, icon-512, icon-192, apple-touch-icon (180), icon-152, icon-120, icon-maskable-512
                      (the root site + the PC site: tools/build_web_dashboard.py copies them)
    tools/web_public/jarvis/   icon-512, icon-192, apple-touch-icon (180), icon-maskable-512 (Olympus and the apps that use its icon)
The maskable one is a second render with the art at 0.78 (inside the safe circle). web/icons/icon.svg (the browser-tab icon) is the
flat temple and stays: tools/icon_temple.py still renders from it.
After a change: bump ?v= on the icon links, and on the iPhone delete the Home Screen icon and "Add to Home Screen" again.
Needs Playwright's Chromium (software WebGL flags below) and Pillow.
"""
from __future__ import annotations

import argparse
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JV = os.path.join(ROOT, "tools", "web_public", "jarvis")
WEBI = os.path.join(ROOT, "web", "icons")
ORIGIN = "http://icon.local"
WEB_SIZES = [("icon-1024.png", 1024), ("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180),
             ("icon-152.png", 152), ("icon-120.png", 120)]
JV_SIZES = [("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180)]

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; background: #000; }
#i { position: relative; width: 1024px; height: 1024px; overflow: hidden;
  background: radial-gradient(62% 58% at 50% 44%, #3a1a66 0%, #1d0d36 34%, #0b0614 64%, #050308 100%); }
#i::after { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(70% 40% at 50% 104%, rgba(241, 193, 75, .10), transparent 70%), radial-gradient(120% 120% at 50% 50%, transparent 62%, rgba(0, 0, 0, .55) 100%); }
canvas { position: absolute; inset: 0; width: 1024px; height: 1024px; }
</style></head><body><div id="i"><canvas id="c" width="2048" height="2048"></canvas></div>
<script type="module">
import * as T from './three.module.min.js';
const P = new URLSearchParams(location.search); const variant = P.get('v') || 'temple'; const art = +(P.get('s') || 1);
const canvas = document.getElementById('c');
const r = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
r.setPixelRatio(1); r.setSize(2048, 2048, false); r.setClearColor(0x000000, 0);
r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.05; r.outputColorSpace = T.SRGBColorSpace;
const scene = new T.Scene();
const cam = new T.PerspectiveCamera(26, 1, 0.1, 100);

// the studio the metal reflects: a dark room, a warm softbox above-left, a violet wall right, a violet floor bounce, a gold strip low
const env = new T.Scene();
env.add(new T.Mesh(new T.SphereGeometry(20, 32, 16), new T.MeshBasicMaterial({ color: 0x140a24, side: T.BackSide })));
const panel = (w, h, col, x, y, z, k) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(col).multiplyScalar(k), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
panel(9, 5, 0xfff1d6, -5, 9, 6, 3.2);
panel(10, 14, 0x8a4ae8, 11, 1, 2, 1.1);
panel(6, 10, 0x7a3fd0, -11, 0, -4, 0.8);
panel(16, 4, 0xf1c14b, 0, -9, 4, 0.7);       // the floor bounce: warm, so the capitals' undersides stay gold
panel(10, 12, 0x6a3ae8, 12, 1, -9, 0.75);     // the right faces: a violet sheen instead of brown
panel(16, 8, 0xffd9a0, 4, 9, -14, 1.1);      // the roof's right slope
panel(10, 1.2, 0xf1c14b, 0, -2, 12, 1.6);
panel(4, 3, 0xffffff, 3, 6, 10, 2.2);
panel(16, 7, 0xffcf7a, -2, 3, 15, 1.6);     // behind the camera: the front faces read gold, not brown
panel(14, 14, 0xffe2a8, 0, 15, 0, 1.0);      // above: the steps' tops
panel(2.5, 9, 0xffffff, -9, 3, 9, 2.0);      // a tall strip: a crisp highlight down the columns
const pm = new T.PMREMGenerator(r); scene.environment = pm.fromScene(env, 0.02).texture;

const gold = new T.MeshPhysicalMaterial({ color: 0xf3c35a, metalness: 1, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.1, envMapIntensity: 1.25 });
const goldDark = new T.MeshPhysicalMaterial({ color: 0xd9a443, metalness: 1, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.15, envMapIntensity: 1.0 });
const key = new T.DirectionalLight(0xfff0d0, 2.2); key.position.set(-3, 5, 6); scene.add(key);
const rim = new T.DirectionalLight(0xa86bff, 2.2); rim.position.set(4, 2, -5); scene.add(rim);
const rim2 = new T.DirectionalLight(0x9d59ee, 1.6); rim2.position.set(-5, 1, -3); scene.add(rim2);
scene.add(new T.AmbientLight(0x2a1640, 0.6));
const grp = new T.Group(); scene.add(grp);
// the backdrop: near-black with a violet glow behind the art and a faint gold warmth at the floor (a camera-facing quad)
const bg = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ depthWrite: false, depthTest: false, toneMapped: false,
  vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0.9999, 1.0); }',
  fragmentShader: `varying vec2 vU; void main(){ vec2 p = vU - vec2(0.5, 0.56); float d = length(p * vec2(1.0, 1.08));
    vec3 c = mix(vec3(0.30, 0.13, 0.55), vec3(0.075, 0.035, 0.13), smoothstep(0.0, 0.42, d));
    c = mix(c, vec3(0.020, 0.012, 0.031), smoothstep(0.30, 0.78, d));
    c += vec3(0.95, 0.75, 0.30) * 0.10 * exp(-pow(length((vU - vec2(0.5, 0.06)) * vec2(1.0, 2.6)) / 0.35, 2.0));
    gl_FragColor = vec4(c, 1.0); }` }));
bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);

function slab(w, h, d, bev, mat) {      // a bevelled box (rounded highlight edges)
  const s = new T.Shape(); s.moveTo(-w / 2 + bev, -d / 2 + bev); s.lineTo(w / 2 - bev, -d / 2 + bev); s.lineTo(w / 2 - bev, d / 2 - bev); s.lineTo(-w / 2 + bev, d / 2 - bev); s.closePath();
  const g = new T.ExtrudeGeometry(s, { depth: h - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 4, curveSegments: 4 });
  g.rotateX(-Math.PI / 2); g.translate(0, bev, 0); g.computeVertexNormals();
  return new T.Mesh(g, mat);
}

if (variant === 'temple') {
  let y = 0;
  [[3.3, 0.2, 1.9], [3.0, 0.2, 1.7], [2.7, 0.2, 1.5]].forEach(([w, h, d]) => { const m = slab(w, h, d, 0.035, gold); m.position.y = y; grp.add(m); y += h; });
  // a fluted column: a lathe profile (torus foot, tapered shaft, flared capital) with 20 flutes cut into the shaft's normals
  const prof = [];
  const H = 1.62, R = 0.15;
  prof.push(new T.Vector2(0.0, 0), new T.Vector2(R * 1.42, 0), new T.Vector2(R * 1.42, 0.05));
  for (let i = 0; i <= 8; i++) { const a = Math.PI * i / 8; prof.push(new T.Vector2(R * 1.18 + Math.sin(a) * 0.05, 0.05 + (1 - Math.cos(a)) * 0.045)); }
  for (let i = 0; i <= 24; i++) { const t = i / 24; prof.push(new T.Vector2(R * (1.02 - 0.1 * t), 0.15 + t * (H - 0.36))); }
  for (let i = 0; i <= 8; i++) { const a = Math.PI / 2 * i / 8; prof.push(new T.Vector2(R * 0.92 + Math.sin(a) * 0.1, H - 0.21 + (1 - Math.cos(a)) * 0.1 + i * 0.006)); }
  prof.push(new T.Vector2(R * 1.5, H - 0.06), new T.Vector2(R * 1.5, H), new T.Vector2(0, H));
  const colG = new T.LatheGeometry(prof, 80);
  { // flutes: push the shaft's vertices in along 20 grooves
    const p = colG.attributes.position; const v = new T.Vector3();
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); if (v.y > 0.16 && v.y < H - 0.22) { const a = Math.atan2(v.z, v.x); const f = Math.pow(Math.abs(Math.cos(a * 10)), 3); const k = 1 - 0.07 * f; p.setXYZ(i, v.x * k, v.y, v.z * k); } }
    colG.computeVertexNormals();
  }
  const xs = [-1.02, -0.34, 0.34, 1.02];
  [[0.42, gold], [-0.42, goldDark]].forEach(([z, mat]) => xs.forEach((x) => { const c = new T.Mesh(colG, mat); c.position.set(x, y, z); grp.add(c); }));
  y += H;
  const arch = slab(2.95, 0.2, 1.42, 0.03, gold); arch.position.y = y; grp.add(arch); y += 0.2;
  const fr = slab(2.95, 0.12, 1.42, 0.025, goldDark); fr.position.y = y; grp.add(fr); y += 0.12;
  // the pediment: a bevelled triangle, extruded front to back
  const tri = new T.Shape(); tri.moveTo(-1.58, 0); tri.lineTo(1.58, 0); tri.lineTo(0, 0.72); tri.closePath();
  const pg = new T.ExtrudeGeometry(tri, { depth: 1.3, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.04, bevelSegments: 4 });
  pg.translate(0, 0, -0.65); const ped = new T.Mesh(pg, gold); ped.position.y = y + 0.04; grp.add(ped);
  const inner = new T.Shape(); inner.moveTo(-1.18, 0.1); inner.lineTo(1.18, 0.1); inner.lineTo(0, 0.52); inner.closePath();
  const ig = new T.ExtrudeGeometry(inner, { depth: 0.06, bevelEnabled: true, bevelThickness: 0.015, bevelSize: 0.015, bevelSegments: 2 });
  const tym = new T.Mesh(ig, new T.ShaderMaterial({ toneMapped: false,     // the tympanum: a violet light glowing from below
    vertexShader: 'varying float vY; void main(){ vY = position.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying float vY; void main(){ float t = clamp((vY - 0.1) / 0.42, 0.0, 1.0); vec3 c = mix(vec3(0.62, 0.36, 0.98), vec3(0.16, 0.06, 0.32), pow(t, 0.7)); gl_FragColor = vec4(c, 1.0); }' }));
  tym.position.set(0, y + 0.04, 0.66); grp.add(tym);
  y += 0.8;
  grp.position.y = -y / 2 + 0.02;
  grp.rotation.y = -0.38;
  cam.position.set(0.0, 1.15, 10.7 / art); cam.lookAt(0, -0.12, 0);
} else {
  // the orb: a deep violet glass planet with a gold ring and a gold equator glint
  const orb = new T.Mesh(new T.SphereGeometry(1.25, 128, 96), new T.MeshPhysicalMaterial({ color: 0x3a1a72, metalness: 0.1, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.22, sheen: 1, sheenColor: new T.Color(0x9d59ee), emissive: 0x1d0a3a, emissiveIntensity: 0.9 }));
  grp.add(orb);
  const ring = new T.Mesh(new T.TorusGeometry(1.95, 0.085, 48, 220), gold);
  ring.rotation.x = Math.PI / 2 + 0.36; ring.rotation.y = -0.3; grp.add(ring);
  const ring2 = new T.Mesh(new T.TorusGeometry(1.7, 0.03, 24, 220), goldDark); ring2.rotation.copy(ring.rotation); grp.add(ring2);
  cam.position.set(0, 0.25, 10.0 / art); cam.lookAt(0, 0, 0);
}

// the glass floor: the art's reflection, faded (a mirrored copy under a dark translucent plane)
const refl = grp.clone(); refl.scale.y = -1; refl.position.y = grp.position.y * -1 - 0.0;
const floorY = variant === 'temple' ? grp.position.y : -1.6;
refl.position.y = 2 * floorY - grp.position.y; scene.add(refl);
const fl = new T.Mesh(new T.CircleGeometry(30, 96), new T.ShaderMaterial({ transparent: true, depthWrite: true, toneMapped: false,
  vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'varying vec2 vP; void main(){ float r = length(vP * vec2(0.62, 1.0)); gl_FragColor = vec4(0.012, 0.006, 0.022, mix(0.72, 0.97, smoothstep(0.6, 2.4, r)) * (1.0 - smoothstep(3.0, 9.0, r))); }' }));
fl.rotation.x = -Math.PI / 2; fl.position.y = floorY - 0.002; scene.add(fl);
if (variant === 'orb') { refl.visible = false; fl.visible = false; }
r.render(scene, cam);
window.__done = true;
</script></body></html>"""


def render(variant, scale, size_px):
    """one PNG (bytes) of the icon at size_px (rendered at 2048 and downscaled by the screenshot)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": 1024, "height": 1024}, device_scale_factor=1)

        def route(rt):
            path = rt.request.url.split("?")[0][len(ORIGIN):]
            if path in ("/", "/icon.html"):
                return rt.fulfill(status=200, content_type="text/html", body=PAGE)
            if path == "/three.module.min.js":
                with open(os.path.join(JV, "three.module.min.js"), "rb") as fh:
                    return rt.fulfill(status=200, content_type="text/javascript", body=fh.read())
            return rt.abort()
        pg.route(ORIGIN + "/**", route)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{ORIGIN}/icon.html?v={variant}&s={scale}")
        pg.wait_for_function("() => window.__done === true", timeout=120000)
        pg.wait_for_timeout(200)
        png = pg.locator("#i").screenshot()
        b.close()
    if errs:
        raise RuntimeError("; ".join(errs))
    return png


def sized(png, size):
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB")
    return im if im.size[0] == size else im.resize((size, size), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="temple", choices=["temple", "orb"])
    ap.add_argument("--preview", help="write previews of both looks to this folder; the repo is untouched")
    a = ap.parse_args()
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for v in ("temple", "orb"):
            png = render(v, 1.0, 1024)
            big = sized(png, 1024)
            big.save(os.path.join(a.preview, f"icon_{v}_1024.png"))
            sized(png, 60).save(os.path.join(a.preview, f"icon_{v}_60.png"))
            print("preview", v)
        return 0
    full = render(a.variant, 1.0, 1024)
    mask = render(a.variant, 0.78, 1024)
    os.makedirs(WEBI, exist_ok=True)
    for name, size in WEB_SIZES:
        sized(full, size).save(os.path.join(WEBI, name), optimize=True)
        print("wrote", os.path.join("web", "icons", name))
    sized(mask, 512).save(os.path.join(WEBI, "icon-maskable-512.png"), optimize=True)
    for name, size in JV_SIZES:
        sized(full, size).save(os.path.join(JV, name), optimize=True)
        print("wrote", os.path.join("tools", "web_public", "jarvis", name))
    sized(mask, 512).save(os.path.join(JV, "icon-maskable-512.png"), optimize=True)
    print("wrote the maskable 512s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
