"""A pickup's dash at sunset, for the car repair kit: python agency/nightly/scenes/dash.py p|w OUT_DIR [scale] [spp] [layer,layer]
One picture per lamp, light adds up in the page (same file format as the sample "Plain Answer Auto"). ART = folder with dial.png and the six lamp icons."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from bpy_extras.object_utils import world_to_camera_view as proj

VIEW, OUT = sys.argv[1:3]; SC = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 48; ONLY = sys.argv[5].split(",") if len(sys.argv) > 5 else None
ART = os.environ.get("ART", "/tmp/art"); LAMPS = ["engine", "oil", "temp", "battery", "brake", "tyre"]
RES, WID, CEN, KEY = {"p": ((1400, 1950), 4.5, (0, .40), (0, -1.86)), "w": ((1920, 1200), 9.2, (-1.10, -.36), (2.30, -1.75))}[VIEW]
s = reset(int(RES[0] * SC), int(RES[1] * SC), SPP); s.view_settings.view_transform = "Raw"; s.view_settings.look = "None"; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"
os.makedirs(OUT, exist_ok=True)
paint = mat("paint", "#4c5a2a", .24, coat=.9); cream = mat("cream", "#e8d9b4", .28, coat=.7); ch = mat("chrome", "#eceef0", .07, 1); dull = mat("dull", "#aeb2b4", .3, 1); vinyl = mat("vinyl", "#17120e", .62, bump=.25, bscale=24); black = mat("black", "#0b0b0c", .35, coat=.3); bake = mat("bake", "#1c0f0a", .18, coat=.8); red = mat("tag", "#d9531e", .5, bump=.2, bscale=30)


def art(name, file, em, color, base=None, x0=-1, z0=-1, w=2, rough=.45):
    """a flat picture that can also glow; returns the strength socket"""
    m = D.materials.new(name); m.use_nodes = True; b = bsdf(m); t = m.node_tree; N, L = t.nodes.new, t.links.new
    g = N("ShaderNodeNewGeometry"); sx = N("ShaderNodeSeparateXYZ"); cx = N("ShaderNodeCombineXYZ"); L(g.outputs["Position"], sx.inputs[0])
    for o, a, i in ((0, x0, 0), (2, z0, 1)):
        q = N("ShaderNodeMapRange"); q.inputs[1].default_value = a; q.inputs[2].default_value = a + w; L(sx.outputs[o], q.inputs[0]); L(q.outputs[0], cx.inputs[i])
    im = N("ShaderNodeTexImage"); im.image = D.images.load(f"{ART}/{file}.png", check_existing=True); im.image.colorspace_settings.name = "sRGB"; im.extension = "EXTEND"; L(cx.outputs[0], im.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*hexc(color), 1); L(im.outputs[0], mx.inputs[6]); L(mx.outputs[2], b.inputs["Emission Color"])
    if base:
        m2 = N("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs[6].default_value = (*hexc(base[0]), 1); m2.inputs[7].default_value = (*hexc(base[1]), 1); L(im.outputs[0], m2.inputs[0]); L(m2.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = .4; b.inputs["Emission Strength"].default_value = 0
    return m, b.inputs["Emission Strength"], em


def sheet(x0, x1, prof, m, nx=2):
    """a pressed metal panel: prof = (y, z) points, pulled along x"""
    v = [(x0 + (x1 - x0) * i / nx, y, z) for y, z in prof for i in range(nx + 1)]; w = nx + 1
    return mesh("sheet", v, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(len(prof) - 1) for i in range(nx)], m, True)


def curve(p, n=10):
    o = []
    for (y0, z0), (y1, z1) in zip(p, p[1:]): o += [(y0 + (y1 - y0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n)]
    return o + [p[-1]]


# the metal: an upper panel that leans back, a crease with a chrome strip, a lower panel tucked under
bulge = [(.05 + .16 * ((z - .2) / 2.0) ** 2, z) for z in [1.95 - i * .1 for i in range(33)]]
sheet(-9, 9, bulge, paint); sheet(-9, 9, [(.05 + .16 * ((-1.25 - .2) / 2) ** 2 - .0, -1.25), (.0, -1.28), (-.03, -1.33), (-.035, -1.42), (-.02, -1.55), (.04, -2.0), (.12, -2.6), (.22, -3.3), (.4, -4.2)], cream)
cyl((-9, -.045, -1.29), (9, -.045, -1.29), .045, ch, 32)
o = cyl((-9, .42, 2.06), (9, .42, 2.06), .36, vinyl, 64); cyl((-9, .10, 1.87), (9, .10, 1.87), .028, ch, 24)
# the big dial
face, F_EM, F_K = art("face", "dial", .85, "#ffd9a0", ("#1a1512", "#f1e6cc"))
def disc(r, y, m, n=128): return mesh("disc", [(0, y, 0)] + [(r * math.cos(math.tau * i / n), y, r * math.sin(math.tau * i / n)) for i in range(n)], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], m)
disc(1.0, -.16, face)
def ring(R, r, y, m, sy=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=160, minor_segments=32, rotation=(math.pi / 2, 0, 0), location=(0, y, 0)); q = bpy.context.object; q.data.materials.append(m)
    for p in q.data.polygons: p.use_smooth = True
    return q
ring(1.05, .062, -.19, ch); ring(1.005, .02, -.165, black); cyl((0, .12, 0), (0, -.14, 0), 1.09, cream, 128); ring(1.145, .05, -.02, ch)
# six lamp windows in one strip over the dial
STR = {}
box(-1.36, 1.36, -.06, .16, 1.255, 1.675, ch, .05); box(-1.32, 1.32, -.075, .1, 1.29, 1.64, black, .03)
for i, n in enumerate(LAMPS):
    cx = -1.075 + i * .43; m, em, k = art("l_" + n, n, 1, "#ffa21f" if n in ("engine", "tyre") else "#ff3a22", ("#0d0c0c", "#2a2522"), cx - .155, 1.465 - .155, .31, .25)
    box(cx - .19, cx + .19, -.085, -.02, 1.305, 1.625, dull, .02); mesh("win", [(cx - .165, -.088, 1.325), (cx + .165, -.088, 1.325), (cx + .165, -.088, 1.605), (cx - .165, -.088, 1.605)], [(0, 1, 2, 3)], m); STR["l_" + n] = em
# radio, speaker slots, knobs, a pull handle: only the wide picture sees most of it
def knob(x, z, r, m=cream):
    cyl((x, .1, z), (x, -.12, z), r * 1.25, ch, 48); c = cyl((x, -.1, z), (x, -.34, z), r, m, 48, r * .86); bevel(c, .03, 4); cyl((x, -.34, z), (x, -.352, z), r * .5, ch, 48)
box(-4.7, -1.95, -.02, .14, .30, 1.02, ch, .06); box(-4.62, -2.03, -.035, .1, .37, .95, black, .04)
for i in range(5): box(-4.35 + i * .44, -4.35 + i * .44 + .38, -.10, 0, .43, .62, cream, .02)
mesh("tune", [(-4.4, -.04, .70), (-2.25, -.04, .70), (-2.25, -.04, .90), (-4.4, -.04, .90)], [(0, 1, 2, 3)], mat("tune", "#e9dcb8", .4)); box(-3.05, -3.035, -.05, -.03, .68, .92, red)
knob(-4.95, .66, .12); knob(-1.72, .66, .12)
for i in range(9): box(-4.7, -1.95, -.03, .1, -.06 - i * .115, -.02 - i * .115, black, .012)
for x in (1.62, 2.06, -1.62, -2.06) if VIEW == "p" else (1.75, 2.35, 2.95): knob(x, -.62 if VIEW == "p" else -.35, .13, bake)
# the lock and the key, a real metal one with a leather tag
kx, kz = KEY; cyl((kx, .3, kz), (kx, -.10, kz), .33, ch, 96); cyl((kx, -.09, kz), (kx, -.14, kz), .25, dull, 96); cyl((kx, -.13, kz), (kx, -.20, kz), .17, ch, 96)
e = D.objects.new("key", None); s.collection.objects.link(e); old = set(D.objects)
box(-.05, .05, -.55, -.1, -.13, .13, dull, .012)
hd = cyl((0, -.76, .0), (0, -.76, .001), .01, dull, 8); D.objects.remove(hd)
def bow():
    import mathutils
    n = 64; v = []; f = []; prof = [(.30 * math.cos(math.tau * i / n) * (1.0 + .12 * abs(math.sin(math.tau * i / n))), -.80 + .27 * math.sin(math.tau * i / n)) for i in range(n)]; hole = [(.10 * math.cos(math.tau * i / n), -.90 + .075 * math.sin(math.tau * i / n)) for i in range(n)]
    for x in (-.10, .10):
        v += [(x, q[1], q[0]) for q in prof] + [(x, q[1], q[0]) for q in hole]
    for i in range(n):
        j = (i + 1) % n; f += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (i, 2 * n + i, 2 * n + j, j), (n + i, n + j, 3 * n + j, 3 * n + i)]
    b = mesh("bow", v, f, bake); bevel(b, .05, 5)
bow()
for q in [q for q in D.objects if q not in old]: q.parent = e
e.location = (kx, 0, kz)
# a leather tag hangs straight down from it, whatever the key does
tag = D.objects.new("tagp", None); s.collection.objects.link(tag); old = set(D.objects)
bpy.ops.mesh.primitive_torus_add(major_radius=.13, minor_radius=.014, major_segments=48, minor_segments=12, rotation=(0, 0, .5), location=(0, 0, -.12)); bpy.context.object.data.materials.append(ch)
box(-.13, .13, -.025, .025, -.70, -.24, red, .024); box(-.095, .095, -.03, -.02, -.65, -.29, mat("stitch", "#8c3110", .6), .01)
for q in [q for q in D.objects if q not in old]: q.parent = tag
# the hood and the road behind the glass
ball((-1.0, 20, -3.4), 1, paint, (9, 12, 6.2), 5)
hdri("evening_road_01", 1.0, math.radians(float(os.environ.get("ROT", "180"))), sat=1.1)
LI = [light("AREA", (-7, -5, 6.5), 900, "#ffb066", 3.5, to=(0, 0, 0)), light("AREA", (6, -9, 2), 260, "#9fc3ff", 5, to=(0, 0, -.5)), light("AREA", (0, -11, 7), 300, "#fff0dc", 6, to=(0, 0, 0), sy=1.2)]
DIST = 15.0; cu = CEN[0]; cz = CEN[1]; up = 4.6
cam = camera((cu, -DIST, cz + up), (cu, 0, cz + up), 36 * DIST / WID, (0, -up / WID), 5.6, DIST)
s.camera.data.dof.aperture_fstop = .42
bpy.context.view_layer.update()
wbg = s.world.node_tree.nodes["Background"]; W0 = wbg.inputs[1].default_value
uv = lambda x, y, z: (lambda q: [round(q.x, 5), round(1 - q.y, 5)])(proj(s, cam, Vector((x, y, z))))


def turn(a):
    e.rotation_euler = (0, math.radians(a - 90), 0); r = math.radians(a); tag.location = (kx, -.93, kz + .10)


def mode(name):
    amb = name == "amb" or name[0] == "k"; wbg.inputs[1].default_value = W0 if amb else 0
    for l in LI: l.hide_render = not amb
    F_EM.default_value = .9 if name == "dial" else 0
    for n, q in STR.items(): q.default_value = 9 if n == name else 0


bx = (max(0, uv(kx - .75, -.5, kz)[0]), max(0, uv(kx, -.9, kz + .62)[1]), min(1, uv(kx + .75, -.5, kz)[0]), min(1, uv(kx, -.9, kz - 1.0)[1]))
geo = {"c": uv(0, -.16, 0), "r": uv(1, -.16, 0), "t": uv(0, -.16, 1), "key": uv(kx, -.5, kz), "keyr": uv(kx + .4, -.5, kz), "icons": {n: uv(-1.075 + i * .43, -.09, 1.465) for i, n in enumerate(LAMPS)}}
json.dump({"w": RES[0], "h": RES[1], "box": bx, "geo": geo}, open(f"{OUT}/{VIEW}-geo.json", "w"))
KP = [0, 7, 14, 21, 28, 35, 42, 49, 56, 62]
for name in ["amb", "dial"] + ["l_" + n for n in LAMPS] + ["k%d" % i for i in range(10)]:
    if ONLY and name not in ONLY: continue
    mode(name); turn(KP[int(name[1:])] if name[0] == "k" else 0); s.render.use_border = s.render.use_crop_to_border = name[0] == "k"
    s.render.resolution_percentage = 50 if name[0] == "l" else 100
    if name[0] == "k": s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = bx[0], bx[2], 1 - bx[3], 1 - bx[1]
    render(f"{OUT}/{VIEW}-{name}.exr"); print("made", name, flush=True)
