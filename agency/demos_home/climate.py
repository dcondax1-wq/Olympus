"""The cut-open house: python agency/demos_home/climate.py cold|warm|july wide|tall OUT.png [scale] [spp]"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

STATE, VIEW, OUT = sys.argv[1:4]          # close-ups: VIEW furnace (STATE warm|old), VIEW kid (STATE cold|warm)
OLD = STATE == "old"; STATE = "warm" if OLD else STATE
SC = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96
cold, warm, july = STATE == "cold", STATE == "warm", STATE == "july"
W, H = {"wide": (2400, 1500), "tall": (1200, 2160)}.get(VIEW, (1600, 1100))
reset(int(W * SC), int(H * SC), SPP, exposure={"cold": .85, "warm": .4, "july": .8}[STATE] + (.7 if VIEW == "kid" and cold else 0))
random.seed(7)

# ---------- materials
siding = tex("weathered_plank_siding", 2.2, "#d9dfe2", bump=.4, sat=.2, val=1.5)
wall = {k: mat("wall" + k, c, .85, bump=.05, bscale=60) for k, c in dict(living="#b9a48c", kitchen="#d5d6cc", bed="#7f8f96", kid="#c5cdb4", attic="#c9ab82").items()}
oak = tex("oak_wood_planks", 2.4, bump=.3, coat=.15); floorb = tex("wood_floor", 2.0, bump=.3, coat=.15); kitf = tex("floor_tiles_06", 1.6, bump=.4)
conc = tex("concrete_floor_02", 3, bump=.4); block = tex("concrete_brick_wall_001", 2.4, bump=1.0, val=1.1)
wood = tex("wood_plank_wall", 2.4, "#ffe2b8", bump=.5, val=2.6, sat=.7); stud = mat("stud", "#d8b98a", .75, bump=.25, bscale=20)
insul = mat("insul", "#d98a94", .95, bump=1.0, bscale=26); gyp = mat("gyp", "#e9e6df", .9); ply = mat("ply", "#c39a66", .8, bump=.2)
soil = tex("excavated_soil_wall", 5, "#b9a99c" if not july else "#b8a596", bump=1.0, val=2.0 if not july else .85)
snow = mat("snow", "#eef3fa", .75, bump=.35, bscale=6, sss=.15); shing = tex("roof_07", 2.0, "#6d7478", bump=1.0, sat=.2)
galv = mat("galv", "#c4cace", .34, .95, bump=.06, bscale=40); white = mat("white", "#f1efe9", .4); black = mat("blk", "#17191b", .4)
steel = mat("steel", "#aab1b6", .28, .9); copper = mat("copper", "#c8774a", .25, 1)
cab = mat("cab", "#35524a", .45, coat=.2); stone = tex("marble_01", 1.8, bump=0, coat=.4, rough=.2); tile = tex("square_tiled_wall", 1.3, bump=.5, val=1.3)
linen = tex("denim_fabric", .8, "#d6dde0", bump=.8, sat=.15, val=2.3); quilt = tex("poly_wool_herringbone", .5, "#c9604a", bump=1, sat=.5, val=2.0); pillow = mat("pil", "#eeeae2", .9, bump=.2, bscale=9)
knit = tex("poly_wool_herringbone", .16, "#d9452f", bump=1.0, val=2.0); wool = mat("wool", "#f4efe6", 1, bump=1, bscale=70)
rug = tex("poly_wool_herringbone", .7, "#b7584a", bump=1, val=1.6)

# ---------- shell. x -4.6..4.6, open front at y=0, back at y=4.3
XL, XR, YB = -4.6, 4.6, 4.3
B0, G0, F1, C1, F2, C2, A0, RZ = -2.75, -.35, 0.0, 2.55, 2.87, 5.32, 5.62, 9.0


def extwall(x, s, z0, z1):
    """Outside wall in section: siding, sheathing, studs + insulation, board. s = +1: outside is +x."""
    for a, b, m, y in ((.0, .035, siding, 0), (.035, .055, ply, .004), (.055, .2, insul, .02), (.2, .225, gyp, .0)):
        box(*sorted((x - s * a, x - s * b)), y, YB, z0, z1, m)
    for z in (z0, z1 - .05): box(*sorted((x - s * .055, x - s * .2)), -.002, YB, z, z + .05, stud)


def floorsec(z0, z1, top, ceil):
    """Floor between two storeys: boards, joist ends, ceiling board."""
    box(XL + .02, XR - .02, 0, YB, z1 - .035, z1, top); box(XL + .2, XR - .2, 0, YB, z0, z0 + .025, ceil)
    x = XL + .06
    while x < XR - .05: box(x, x + .05, .0, YB, z0 + .025, z1 - .035, stud); x += .43
    box(XL + .03, XR - .03, .16, YB, z0 + .03, z1 - .04, insul)


for x, s in ((XL, -1), (XR, 1)):
    extwall(x, s, F1, C1 + .02); extwall(x, s, F2 - .02, C2 + .02)
    box(*sorted((x + s * .06, x - s * .26)), 0, YB, B0, G0 + .33, block); box(*sorted((x + s * .22, x - s * .42)), 0, YB, B0 - .3, B0, conc)
    box(*sorted((x - s * .03, x - s * .22)), 0, YB, C1, F2, stud)
box(XL - .22, XR + .22, 0, YB + .3, B0 - .16, B0, conc)
floorsec(F1 - .3, F1, oak, gyp); floorsec(C1, F2, floorb, gyp); floorsec(C2, A0, oak, gyp)


def backwall(x0, x1, z0, z1, m, wins=()):
    """Back wall with real window holes."""
    xs = [x0]
    for (a, b, c, d) in wins:
        box(xs[-1], a, YB, YB + .2, z0, z1, m); box(a, b, YB, YB + .2, z0, c, m); box(a, b, YB, YB + .2, d, z1, m); xs.append(b)
        fr = white
        for q in ((a - .07, b + .07, c - .07, c), (a - .07, b + .07, d, d + .07), (a - .07, a, c, d), (b, b + .07, c, d)): box(q[0], q[1], YB - .03, YB + .1, q[2], q[3], fr, .006)
        box((a + b) / 2 - .018, (a + b) / 2 + .018, YB + .03, YB + .07, c, d, fr); box(a, b, YB + .03, YB + .07, (c + d) / 2 - .018, (c + d) / 2 + .018, fr)
        box(a - .12, b + .12, YB - .13, YB, c - .1, c - .07, fr, .008)
        g = D.materials.new("glass"); g.use_nodes = True; bb = bsdf(g); t = g.node_tree
        if july:
            box(a, b, YB + .045, YB + .055, c, d, mat("g", "#ffffff", .02, alpha=.12))
        else:
            # frost creeping in from the frame: thick when cold, a rim when warm
            tcn = t.nodes.new("ShaderNodeTexCoord"); sp = t.nodes.new("ShaderNodeVectorMath"); sp.operation = "SUBTRACT"; sp.inputs[1].default_value = (.5, .5, .5)
            ln = t.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; ns = t.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 7; ns.inputs["Detail"].default_value = 12; ns.inputs["Roughness"].default_value = .75
            ad = t.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; rp = t.nodes.new("ShaderNodeValToRGB")
            t.links.new(tcn.outputs["Generated"], sp.inputs[0]); t.links.new(sp.outputs[0], ln.inputs[0]); t.links.new(tcn.outputs["Generated"], ns.inputs["Vector"])
            t.links.new(ln.outputs["Value"], ad.inputs[0]); t.links.new(ns.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], rp.inputs[0]); t.links.new(rp.outputs[0], bb.inputs["Alpha"])
            rp.color_ramp.elements[0].position = .72 if cold else 1.0; rp.color_ramp.elements[0].color = (.05,) * 3 + (1,)
            rp.color_ramp.elements[1].position = 1.0 if cold else 1.25; rp.color_ramp.elements[1].color = (.95,) * 3 + (1,)
            bb.inputs["Base Color"].default_value = (.75, .87, 1, 1); bb.inputs["Roughness"].default_value = .5
            bb.inputs["Emission Color"].default_value = (.4, .62, 1, 1); bb.inputs["Emission Strength"].default_value = .10 if cold else .03
            box(a, b, YB + .045, YB + .055, c, d, g)
    box(xs[-1], x1, YB, YB + .2, z0, z1, m)


def inner(x, z0, z1, ml, mr):
    """Wall between two rooms, cut: board, stud, duct space, board."""
    box(x - .1, x - .08, 0, YB, z0, z1, ml); box(x + .08, x + .1, 0, YB, z0, z1, mr)
    box(x - .08, x + .08, .22, YB, z0, z1, insul)
    for z in (z0, z1 - .05): box(x - .08, x + .08, 0, .3, z, z + .05, stud)


IW = xl_in = XL + .225; XI = XR - .225
backwall(IW, 0, F1, C1, wall["living"], [(-3.2, -2.0, .95, 2.1)]); backwall(0, XI, F1, C1, wall["kitchen"], [(1.6, 2.8, 1.25, 2.15)])
backwall(IW, 0, F2, C2, wall["bed"], [(-2.9, -1.5, 3.75, 4.85)]); backwall(0, XI, F2, C2, wall["kid"], [(1.5, 2.8, 3.75, 4.85)])
for x, z0, z1, k in ((IW, F1, C1, "living"), (XI, F1, C1, "kitchen"), (IW, F2, C2, "bed"), (XI, F2, C2, "kid")):
    s = 1 if x < 0 else -1; box(*sorted((x, x + s * .006)), 0, YB, z0, z1, wall[k])
inner(0, F1, C1, wall["living"], wall["kitchen"]); inner(0, F2, C2, wall["bed"], wall["kid"])
for x0, x1, z in ((IW, -.1, F1), (.1, XI, F1), (IW, -.1, F2), (.1, XI, F2)):
    box(x0, x1, YB - .02, YB, z, z + .13, white, .004)
backwall(XL, XR, B0, G0 + .05, block)

# roof: rafters, boards, shingles, and the snow
dx, dz = 5.15, 3.75; L_ = math.hypot(dx, dz); nx, nz = dz / L_, dx / L_
EZ = RZ - dz
for s in (-1, 1):
    def off(d, e=0.0): return [(0, RZ + d / nz), (s * (dx + e) + s * nx * d, EZ - e * dz / dx + nz * d)]
    a, b = off(-.02), off(.03); prism([a[0], a[1], b[1], b[0]], -.0, YB + .5, ply)
    a, b = off(.03), off(.07, .06); prism([a[0], a[1], b[1], b[0]], -.05, YB + .55, shing)
    a, b = off(-.24), off(-.02); prism([a[0], a[1], b[1], b[0]], .0, .06, stud); prism([a[0], a[1], b[1], b[0]], .07, YB + .2, insul)
    a, b = off(-.27), off(-.24); prism([(0, a[0][1]), (s * (dx - .75), a[0][1] - (dx - .75) * dz / dx), (s * (dx - .75), b[0][1] - (dx - .75) * dz / dx), (0, b[0][1])], .0, YB, wood)
    box(*sorted((s * (dx - .02), s * (dx + .04))), -.03, YB + .5, EZ - .2, EZ + .03, white)      # fascia
    cyl((s * (dx + .11), -.04, EZ - .03), (s * (dx + .11), YB + .5, EZ - .03), .065, white)          # gutter
prism([(-4.2, A0), (4.2, A0), (0, RZ - .25)], YB, YB + .1, wood)
if not july:
    n = 90; top, bot = [], []
    for i in range(n + 1):
        u = -1 + 2 * i / n; x = u * (dx + .22); base = RZ - abs(x) * dz / dx + .08
        t = .36 * (1 - .22 * abs(u)) + .06 * fbm(x * .8, 3) + .02 * fbm(x * 3, 9); e = max(0, abs(u) - .93) / .07; t *= math.sqrt(max(0, 1 - e * e)); t = max(t, .012)
        base2 = base if abs(x) > .18 else base - .05 * (1 - abs(x) / .18); top.append((x, base2 + t * 1.18)); bot.append((x, base))
    v, f = [], []; ny = 26
    for j in range(ny + 1):
        y = -.13 + (YB + .75) * j / ny; k = .06 if j else 0
        ez = 1 if j else .82
        for (x, z), (_, b) in zip(top, bot): v.append((x, y + (.05 if j == 0 else 0), b + (z - b) * ez + (k * fbm(x * .9, y * .9, 5))))
    m_ = n + 1
    for j in range(ny):
        for i in range(n): f.append((j * m_ + i, j * m_ + i + 1, (j + 1) * m_ + i + 1, (j + 1) * m_ + i))
    o0 = len(v); v += [(x, -.08, z) for x, z in bot]; f += [(o0 + i, o0 + i + 1, i + 1, i) for i in range(n)]
    mesh("roofsnow", v, f, snow, True)
    for s in (-1, 1):                                   # icicles
        for i in range(34):
            y = -.03 + i * .06 + random.random() * .05; l = random.random() ** 2 * .42 + .05
            cyl((s * (dx + .15), y, EZ - .06), (s * (dx + .15), y, EZ - .06 - l), .02, mat("ice", "#dcecf8", .08, trans=.7), 8, 0)
# chimney
br = tex("brick_wall_001", 1.6, bump=1); box(1.75, 2.45, 1.7, 2.4, 7.0, 9.55, br); box(1.68, 2.52, 1.63, 2.47, 9.5, 9.62, conc, .02)
if not july: ball((2.1, 2.05, 9.6), .42, snow, (1.05, 1.05, .45))

# ---------- the ground, cut
N = 160
def gz(x, y): return -.12 + .13 * fbm(x * .22, y * .22 + 2) + .015 * max(0, y - 6) + .03 * max(0, abs(x) - 9) * .5
def drift(x): return .3 * math.exp(-max(0, abs(x) - 4.75) / .9)
gm = snow if not july else tex("leafy_grass", 2.5, "#c6d28a", bump=1, val=1.15)
for x0, x1 in ((-40, XL - .02), (XR + .02, 40)):
    pts = [(x0 + (x1 - x0) * i / N, 0) for i in range(N + 1)]
    ed = [(x, gz(x, 0) + (drift(x) + .12 if not july else 0)) for x, _ in pts]; lo = [(x, gz(x, 0) - .16 - (.04 * fbm(x * 2, 1))) for x, _ in pts]
    prism(ed + lo[::-1], .0, .3, snow if not july else tex("excavated_soil_wall", 2, "#6b7a3a", bump=1, val=.8))
    prism(lo + [(x1, -16), (x0, -16)], .012, .5, soil)
prism([(XL - .02, B0 - .16), (XR + .02, B0 - .16), (XR + .02, -16), (XL - .02, -16)], .012, .5, soil)
v, f = [], []; nxg, nyg = 200, 80
for j in range(nyg + 1):
    y = 90 * (j / nyg) ** 2
    for i in range(nxg + 1):
        u = i / nxg * 2 - 1; x = 70 * u * abs(u) ** .5; k = 1 if (abs(x) > 4.6 or y > 4.6) else 0
        v.append((x, y, (gz(x, y) + ((drift(x) if y < 4.4 else .18) + .12 if not july else 0)) if k else -.6))
for j in range(nyg):
    for i in range(nxg): f.append((j * (nxg + 1) + i, j * (nxg + 1) + i + 1, (j + 1) * (nxg + 1) + i + 1, (j + 1) * (nxg + 1) + i))
mesh("ground", v, f, gm, True)
for i in range(26):                                    # stones in the soil
    x = random.uniform(-14, 14); z = random.uniform(-7.5, -1.2)
    if abs(x) < 5.4 and z > -3.6: continue
    ball((x, .1, z), random.uniform(.08, .3), tex("concrete_floor_02", 1, "#8d8378", bump=1, val=.8 if not july else 1.1), (1.3, .5, .85), 3)

# trees: Poly Haven fir, dusted with snow by facing up
def dust(m):
    t = m.node_tree; b = bsdf(m); ln = b.inputs["Base Color"].links
    if not ln: return
    g = t.nodes.new("ShaderNodeNewGeometry"); s = t.nodes.new("ShaderNodeSeparateXYZ"); r = t.nodes.new("ShaderNodeValToRGB"); mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    r.color_ramp.elements[0].position = .25; r.color_ramp.elements[1].position = .7
    src = ln[0].from_socket; t.links.new(g.outputs["Normal"], s.inputs[0]); t.links.new(s.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], mx.inputs[0])
    t.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.8, .87, .95, 1); t.links.new(mx.outputs[2], b.inputs["Base Color"])
spots = [(-7.3, 6, 3.6), (-9.6, 9, 4.6), (-12.4, 8, 4.0), (-15.5, 12, 5.6), (-6.6, 13, 6.4), (-19, 11, 6.5), (-21, 17, 7.5), (7.6, 8.5, 8.2), (9.8, 6.5, 6.8), (11.5, 11, 10.5), (6.3, 13, 10), (14.5, 9, 9), (17, 14, 12), (-3, 18, 10), (2.5, 17, 12.5), (22, 18, 13), (-26, 20, 8), (0, 24, 14), (-10.5, 22, 7), (9, 22, 14), (27, 22, 14), (-31, 24, 10), (5.4, 20, 12), (-15, 25, 8), (15, 25, 15)]
fir = os.listdir(f"{PH}/m/fir_sapling_medium")
old = set(D.objects); bpy.ops.import_scene.gltf(filepath=f"{PH}/m/fir_sapling_medium/fir_sapling_medium.gltf"); bpy.context.view_layer.update()
src = [o for o in D.objects if o not in old and o.type == "MESH"]; base = []
for o in src:
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]; base.append((o.data, o.matrix_world.to_3x3().to_4x4(), min(p.z for p in P), max(p.z for p in P)))
    print("FIR", o.name, len(o.data.vertices), round(base[-1][3] - base[-1][2], 2))
for o in [o for o in D.objects if o not in old]: D.objects.remove(o)
mx_ = max(b[3] - b[2] for b in base); base = [b for b in base if b[3] - b[2] > .55 * mx_]
if not july:
    for m in {m for b in base for m in b[0].materials if m}: dust(m)
from mathutils import Matrix
for i, (x, y, h) in enumerate(spots):
    d, mw, lo, hi = base[i % len(base)]; o = add(D.objects.new("fir", d)); s = h / (hi - lo)
    o.matrix_world = Matrix.Translation((x, y, gz(x, y) - .1)) @ Matrix.Rotation(i * 2.1, 4, "Z") @ Matrix.Diagonal((s * 1.15, s * 1.15, s, 1)) @ mw

# ---------- ducts: trunk in the basement, one riser in the middle wall, a boot to every room
def duct(x0, x1, y0, y1, z0, z1):
    o = box(x0, x1, y0, y1, z0, z1, galv, .012)
    L = [(x0, x1), (z0, z1)]; k = 0 if x1 - x0 > z1 - z0 else 1; a, b = L[k]; n = max(1, int((b - a) / .75))
    for i in range(1, n + 1):
        c = a + (b - a) * i / n - .02
        if k == 0: box(c, c + .035, y0 - .018, y1 + .018, z0 - .018, z1 + .018, galv, .005)
        else: box(x0 - .018, x1 + .018, y0 - .018, y1 + .018, c, c + .035, galv, .005)
duct(-3.35, 3.5, .1, .5, -.72, -.4)                            # trunk
duct(-.075, .075, .03, .21, -.42, 5.5)                           # riser
for x in (-2.0, 2.4): duct(x - .13, x + .13, .12, .4, -.42, -.03)
for x0, x1 in ((-2.3, 0), (0, 3.3)): duct(x0, x1, .02, .2, C1 + .06, F2 - .07)
duct(0, 1.5, .02, .2, C2 + .06, A0 - .06)
reg = mat("reg", "#e8e4da", .4, .2)
for x, z in ((-2.0, F1), (2.4, F1), (-2.15, F2), (3.1, F2), (1.4, A0)):
    box(x - .17, x + .17, .06, .34, z, z + .012, reg)
    for i in range(7): box(x - .15 + i * .045, x - .13 + i * .045, .08, .32, z + .012, z + .016, black)
# furnace
if OLD:   # the one we take out: rust, a duct that leaks at the seam, water on the floor
    rusty = tex("rusty_metal_02", 1.1, bump=1, val=1.1); fx = -3.1
    for x, y, a in ((-2.55, .3, 6), (-2.5, .28, 0)): pass
    cloth(-3.6, -2.2, .1, 1.3, B0 + .006, mat("wet", "#1c1712", .03, alpha=.75), lambda u, v: 0, 4, 4, 0)
fx = -3.1; box(fx - .36, fx + .36, .25, .98, B0 + .06, B0 + 1.55, rusty if OLD else mat("furn", "#c9ced1", .35, .35), .02); box(fx - .4, fx + .4, .2, 1.03, B0, B0 + .07, conc)
box(fx - .3, fx + .3, .235, .25, B0 + .95, B0 + 1.45, rusty if OLD else mat("furn2", "#aeb6ba", .3, .5), .008); box(fx - .3, fx + .3, .235, .25, B0 + .16, B0 + .88, tex("rust_coarse_01", 1.4, bump=1, val=1.0) if OLD else mat("furn3", "#d6dadc", .3, .4), .008)
for i in range(8): box(fx - .2, fx + .2, .228, .24, B0 + .24 + i * .035, B0 + .255 + i * .035, black)
box(fx - .11, fx + .11, .225, .24, B0 + 1.13, B0 + 1.27, mat("flame", "#101010", .1, emit=(1, .33, .06) if warm else (.05, .1, .2), power=(1.2 if OLD else 14) if warm else .1), .01)
galv_new = galv; galv = rusty if OLD else galv
duct(fx - .3, fx + .3, .3, .9, B0 + 1.55, -.7); galv = galv_new; box(fx + .13, fx + .22, .226, .24, B0 + .6, B0 + .64, mat("led", "#111111", .3, emit=(1, .05, .02) if OLD else (.1, 1, .3), power=6))
pipe([(fx + .36, .6, B0 + .5), (fx + .75, .6, B0 + .5), (fx + .75, .6, -.95), (fx + .75, 3.9, -.95)], .05, white, .1); pipe([(fx - .36, .5, B0 + .4), (fx - .62, .5, B0 + .4), (fx - .62, .5, -.5)], .022, copper, .07)
# water heater, shelves, washer, boxes
hx = -1.35; cyl((hx, .75, B0 + .08), (hx, .75, B0 + 1.6), .27, mat("wh", "#e4e6e3", .3, coat=.3), 48); cyl((hx, .75, B0 + 1.6), (hx, .75, B0 + 1.63), .28, steel, 48); cyl((hx, .75, B0), (hx, .75, B0 + .08), .24, black)
for q, c in ((-.12, copper), (.12, copper)): pipe([(hx + q, .75, B0 + 1.6), (hx + q, .75, -.85), (hx + q, 3.6, -.85)], .017, c, .06)
box(hx - .1, hx + .1, .47, .49, B0 + .3, B0 + .5, black, .01)
def washer(x):
    box(x - .31, x + .31, .3, .92, B0 + .02, B0 + .88, white, .025); cyl((x, .29, B0 + .42), (x, .3, B0 + .42), .21, steel, 48); cyl((x, .275, B0 + .42), (x, .292, B0 + .42), .165, mat("wd", "#20303a", .05, coat=1), 48)
    box(x - .28, x + .28, .285, .3, B0 + .74, B0 + .85, mat("wp", "#cfd4d6", .3), .006); cyl((x + .18, .26, B0 + .795), (x + .18, .29, B0 + .795), .03, steel)
washer(1.0); washer(1.68)
model("wicker_basket_02", (1.05, .6, B0 + .88), 10); model("all_purpose_cleaner", (1.62, .6, B0 + .88), 20); model("plastic_bottle_gallon", (1.85, .62, B0 + .88), -20)
for z in (.25, .75, 1.25): box(2.4, 4.2, .9, 1.4, B0 + z, B0 + z + .03, stud)
for x in (2.4, 4.16): box(x, x + .04, .9, 1.4, B0, B0 + 1.75, stud)
for x, z, r in ((2.7, .28, 8), (3.3, .28, -9), (3.85, .28, 80), (2.75, .78, 3), (3.9, .78, 95)): model("cardboard_box_01", (x, 1.15, B0 + z), r, .95)
model("metal_toolbox", (3.35, 1.1, B0 + .78), 5); model("wooden_bucket_01", (2.75, 1.1, B0 + 1.28), 0, .7); model("vintage_suitcase", (3.5, 1.15, B0 + 1.28), 0, .8)
model("rubber_boots", (.35, .5, B0), 15, 1); model("wooden_ladder", (4.0, 2.6, B0), 20)

# ---------- living room
model("sofa_02", (-2.6, 2.9, F1), 0, 1.12); model("throw_pillows_01", (-2.55, 2.72, F1 + .43), 0, .75)
model("mid_century_lounge_chair", (-.95, 2.1, F1), -42, .92); model("modern_coffee_table_01", (-2.45, 1.7, F1 + .02), 90, .95)
model("wooden_bookshelf_worn", (-.85, 4.0, F1), 0, .98); model("book_encyclopedia_set_01", (-.85, 3.95, F1 + 1.6), 0, .9); model("potted_plant_02", (-4.0, 3.5, F1), 20, 1.0)
cloth(-3.75, -1.2, .75, 2.6, F1 + .012, rug, lambda u, v: .004 * fbm(u * 9, v * 9), 20, 20, .012)
model("hanging_picture_frame_03", (-3.75, YB - .02, 1.35), 0, 1.1); model("tea_set_01", (-2.4, 1.7, F1 + .4), 20, .6)
fl = mat("shade", "#f2e3c8", .9, emit=(1, .62, .28), power=5.5 if warm else 0)
def lamp(x, y, z, h, r, m=fl, foot=.13):
    cyl((x, y, z), (x, y, z + .025), foot, black); cyl((x, y, z), (x, y, z + h), .011, black); o = cyl((x, y, z + h - .02), (x, y, z + h + r * 1.25), r, m, 40, r * .68); o.data.polygons
lamp(-3.95, 2.55, F1, 1.42, .2)
model("ceramic_vase_01", (-3.2, 4.23, 1.0), 0, .5)
# ---------- kitchen
def base_cab(x0, x1, yf, z, n):
    box(x0, x1, yf + .04, YB, z + .1, z + .86, cab); box(x0, x1, yf + .1, YB, z, z + .1, black); w = (x1 - x0) / n
    for i in range(n):
        box(x0 + i * w + .012, x0 + (i + 1) * w - .012, yf + .018, yf + .04, z + .13, z + .66, cab, .004); box(x0 + i * w + .012, x0 + (i + 1) * w - .012, yf + .018, yf + .04, z + .68, z + .845, cab, .004)
        cyl((x0 + (i + .5) * w - .06, yf - .005, z + .765), (x0 + (i + .5) * w + .06, yf - .005, z + .765), .006, copper)
        cyl((x0 + (i + .5) * w - .06, yf - .005, z + .6), (x0 + (i + .5) * w + .06, yf - .005, z + .6), .006, copper)
base_cab(.12, 2.95, 3.65, F1, 5); box(.11, 2.95, 3.62, YB, F1 + .86, F1 + .9, stone, .004); box(.11, XI, YB - .012, YB, F1 + .9, F1 + 1.17, tile)
model("electric_stove", (3.27, 3.95, F1), 0, 1.08); base_cab(3.6, XI, 3.65, F1, 1); box(3.58, XI, 3.62, YB, F1 + .86, F1 + .9, stone, .004)
model("vintage_electric_kettle", (3.35, 3.9, F1 + .94), 30, .75); model("brass_pot_01", (3.98, 3.95, F1 + .9), 0, .8); model("wooden_bowl_01", (.65, 3.95, F1 + .9), 0, .9); model("food_pears_asian_01", (.65, 3.95, F1 + .94), 0)
pipe([(2.2, 4.12, F1 + .9), (2.2, 4.12, F1 + 1.17), (2.2, 3.9, F1 + 1.17), (2.2, 3.9, F1 + 1.08)], .014, copper, .06)
for z in (1.62, 1.98):
    box(.25, 1.35, YB - .24, YB, z, z + .035, stud, .004)
for i, x in enumerate((.38, .55, .74, .95, 1.15)): model(("ceramic_vase_03", "jug_01", "ceramic_vase_01", "jug_01", "pot_enamel_01")[i], (x, YB - .13, 1.655), i * 40, .55)
for i in range(6): cyl((.4 + i * .15, YB - .13, 2.015), (.4 + i * .15, YB - .13, 2.09), .035, white, 24, .045)
box(3.05, 4.3, YB - .3, YB, 1.62, 1.66, stud, .004); model("potted_plant_04", (3.3, YB - .15, 1.66), 0, .8); model("tea_set_01", (3.85, YB - .15, 1.66), 0, .6)
cyl((2.35, 1.75, F1 + .73), (2.35, 1.75, F1 + .765), .68, tex("oak_veneer_01", 1.2, bump=.1, coat=.2), 64); cyl((2.35, 1.75, F1), (2.35, 1.75, F1 + .73), .05, black); cyl((2.35, 1.75, F1), (2.35, 1.75, F1 + .03), .3, black)
for x, y, r in ((1.45, 1.75, 90), (3.25, 1.7, -90), (2.35, 2.6, 0)): model("painted_wooden_chair_01", (x, y, F1), r, .98)
model("ceramic_vase_01", (2.5, 1.85, F1 + .765), 0, .75); model("wooden_bowl_01", (2.15, 1.6, F1 + .765), 0, .9); model("lemon", (2.12, 1.6, F1 + .79), 0); model("lemon", (2.2, 1.66, F1 + .79), 70)
cyl((2.35, 1.75, 1.9), (2.35, 1.75, C1), .005, black); cyl((2.35, 1.75, 1.72), (2.35, 1.75, 1.92), .25, mat("pend", "#c9452f", .3, coat=.5), 48, .05); ball((2.35, 1.75, 1.74), .06, mat("bulb", "#ffffff", .5, emit=(1, .72, .4), power=40 if warm else 0))
model("wall_clock", (3.98, YB - .03, 2.05), 0, .9)
# ---------- bedroom
def bed(x, y, z, w, l, top, hump, head="oak"):
    fr = tex("oak_veneer_01", 1.4, bump=.1); box(x - w / 2 - .04, x + w / 2 + .04, y, y + l, z + .16, z + .3, fr, .01); box(x - w / 2 - .06, x + w / 2 + .06, y + l, y + l + .05, z, z + 1.0, fr, .015)
    for a in (-1, 1): box(x + a * (w / 2 - .04) - .03, x + a * (w / 2 - .04) + .03, y + .04, y + .1, z, z + .16, fr)
    box(x - w / 2, x + w / 2, y + .02, y + l, z + .3, z + .5, pillow, .05)
    def fn(u, v):
        ed = min(1, min(u, 1 - u) / .10); fe = min(1, v / .07); d = -.3 * (1 - math.sqrt(max(0, 1 - (1 - ed) ** 2))) - .3 * (1 - math.sqrt(max(0, 1 - (1 - fe) ** 2)))
        return d + hump(u, v) + .022 * fbm(u * 5, v * 6, 2) + .008 * fbm(u * 15, v * 15, 1)
    cloth(x - w / 2 - .09, x + w / 2 + .09, y - .06, y + l * .74, z + .555, top, fn, 90, 90, .03)
def pil(x, y, z, s=1): o = ball((x, y, z), .3 * s, pillow, (1.05, .62, .34)); o.rotation_euler = (math.radians(28), 0, 0)
def hum(c, wd, hh, l0=.12, l1=.98): return lambda u, v: hh * math.exp(-((u - c) / wd) ** 2) * min(1, max(0, (v - l0) / .2)) * (1 if v < l1 else 1) * (.75 + .25 * v)
bed(-2.2, 2.0, F2, 1.75, 2.1, linen, lambda u, v: hum(.28, .13, .2)(u, v) + hum(.72, .12, .17)(u, v))
pil(-2.65, 3.8, F2 + .66); pil(-1.75, 3.8, F2 + .66)
ball((-2.65, 3.62, F2 + .74), .115, mat("hair", "#3b2a20", .9, bump=1, bscale=60), (1, 1.1, .95)); ball((-1.77, 3.62, F2 + .72), .11, mat("hair2", "#8a5a34", .9, bump=1, bscale=60), (1.05, 1.1, .95))
cloth(-3.05, -1.35, 1.94, 2.75, F2 + .60, quilt, lambda u, v: (-.32 * (1 - math.sqrt(max(0, 1 - (1 - min(1, min(u, 1 - u) / .1)) ** 2))) - .3 * (1 - math.sqrt(max(0, 1 - (1 - min(1, v / .2)) ** 2)))) + .08 * (math.exp(-((u - .28) / .13) ** 2) + math.exp(-((u - .72) / .13) ** 2)) + .012 * fbm(u * 8, v * 8), 80, 50, .03)
for x in (-3.55, -.8): model("side_table_01", (x, 3.85, F2), 0, .9); lamp(x, 3.85, F2 + .5, .3, .13, fl, .07)
model("fancy_picture_frame_01", (-.7, YB - .02, F2 + 1.35), 0, 1.0)
model("Ottoman_01", (-3.7, 1.5, F2), 15, .85); model("potted_plant_01", (-.55, 1.6, F2), 0, .75)
# ---------- the kid's room
bed(2.05, 2.15, F2, 1.05, 1.95, quilt, hum(.5, .2, .2)); pil(2.05, 3.8, F2 + .66, 1.05)
hat = (2.05, 3.55, F2 + .74); ball(hat, .13, knit, (1, 1.05, .95)); ball((2.05, 3.62, F2 + .9), .05, wool); o = cyl((2.05, 3.46, F2 + .69), (2.05, 3.5, F2 + .72), .137, wool, 40)
for x, y, s, r in ((3.55, 2.0, 1.0, 20),): model("rubber_duck_toy", (x, y, F2), r, s)
model("painted_wooden_shelves", (4.02, 4.05, F2), 0, 1.15); model("drawer_cabinet", (.75, 4.02, F2), 0, .8); model("potted_plant_04", (.6, 4.0, F2 + 1.5), 0, .8)
model("painted_wooden_nightstand", (3.05, 3.95, F2), 0, .9); lamp(3.05, 3.95, F2 + .56, .22, .11, fl, .06)
cloth(1.0, 3.9, .7, 2.0, F2 + .012, tex("poly_wool_herringbone", .6, "#5d7f9c", bump=1, val=2), lambda u, v: .004 * fbm(u * 9, v * 9), 20, 20, .012)
cols = ["#d9452f", "#3f7fb5", "#e8b23a", "#5d9a62", "#e6e1d6"]; r2 = random.Random(3)
for i in range(11):
    x, y, r = r2.uniform(1.2, 3.0), r2.uniform(.9, 1.7), r2.uniform(0, 90); o = box(-.055, .055, -.055, .055, 0, .11, mat("blk%d" % i, cols[i % 5], .5), .008); o.location = (x, y, F2 + .02 + (.11 if i > 8 else 0)); o.rotation_euler = (0, 0, r)
model("wicker_basket_01", (3.75, 3.2, F2), 90, 1.3)
for i, c in enumerate(cols * 2): prism([(.35 + i * .4, C2 - .16 - .05 * math.sin(i / 9 * 3.14)), (.6 + i * .4, C2 - .16 - .05 * math.sin((i + .6) / 9 * 3.14)), (.475 + i * .4, C2 - .42 - .05 * math.sin(i / 9 * 3.14))], YB - .03, YB - .025, mat("flag%d" % i, c, .9))
# ---------- attic
for x, y, r, s in ((-2.7, 2.9, 10, 1.1), (-2.2, 3.3, -12, 1.2), (-2.55, 3.0, 40, .9), (-1.7, 2.7, 5, 1.0)): model("cardboard_box_01", (x, y, A0 + (.37 if r == 40 else 0)), r, s)
model("Rockingchair_01", (.35, 2.6, A0), 28, 1.0); model("vintage_suitcase", (1.9, 2.8, A0), 10, 1.0); model("wooden_stool_01", (-.75, 2.9, A0), 0); model("television_02", (-.75, 2.9, A0 + .44), 12, .95); model("hanging_picture_frame_03", (2.6, 3.4, A0 + .25), -10, 1)
cyl((0, 1.9, 7.7), (0, 1.9, 8.6), .006, black); ball((0, 1.9, 7.62), .07, mat("bulb2", "#ffffff", .5, emit=(1, .7, .38), power=30 if warm else 0))
# outside unit on its pad
box(5.35, 6.65, .5, 1.4, gz(6, 1) - .1, gz(6, 1) + .1, conc, .02)
ax = 6.0; az = gz(6, 1) + .1; box(ax - .42, ax + .42, .5, 1.3, az + .04, az + .88, mat("ac", "#cfd3d1", .45, .3), .04)
for i in range(17): box(ax - .36, ax + .36, .485, .5, az + .12 + i * .04, az + .135 + i * .04, mat("acl", "#4c5356", .5, .4))
cyl((ax, .9, az + .88), (ax, .9, az + .9), .34, black, 48)
if not july: ball((ax, .9, az + .9), .5, snow, (.98, .95, .34)); ball((ax - .1, .55, az - .02), .5, snow, (1.5, .4, .4))
pipe([(XR - .3, .7, .35), (5.2, .7, .35), (5.2, .7, az + .3), (5.6, .7, az + .3)], .03, copper, .1)

# ---------- light
if july:
    hdri("kloofendal_43d_clear_puresky", .6, 2.2, see=((.98, .88, .66), (.30, .55, .86))); light("SUN", (0, 0, 0), 6.2, "#fff0d2", 1.0, to=(.55, 1.0, -1.15))
    for x, z in ((-2.2, C1), (2.3, C1), (-2.2, C2), (2.3, C2)): light("AREA", (x, 1.9, z - .06), 26, "#fff6e8", 2.4, to=(x, 1.9, 0), sy=2.4)
    light("AREA", (-1, 1.0, -.8), 22, "#ffe9cc", 3.5, to=(-1, 1.6, B0), sy=.7); light("POINT", (0, 1.0, 7.4), 130, "#ffe2b8", .3)
else:
    hdri("rogland_moonlit_night", .10, 1.0, (.42, .62, 1.0), see=((.022, .052, .115), (.004, .010, .030)), sat=.4)
    light("SUN", (0, 0, 0), .62 if cold else .42, "#8db6ff", 1.2, to=(.75, .62, -.95))
    if cold:   # moonlight that reaches in through the open side
        for x, z in ((-2.2, C1), (2.3, C1), (-2.2, C2), (2.3, C2)): light("AREA", (x, 1.7, z - .06), 4.6, "#7fb0ff", 2.6, to=(x, 1.9, 0), sy=2.2)
        light("AREA", (0, 1.0, -.78), 5, "#7aa4e8", 6, to=(0, 1.6, B0), sy=.7); light("POINT", (0, 1.0, 7.3), 26, "#86b0ff", .4)
        for x, z in ((-2.6, 1.5), (2.2, 1.7), (-2.2, 4.3), (2.15, 4.3)): light("AREA", (x, YB - .16, z), 6, "#8fc0ff", 1.1, to=(x, 0, z - 1.6))
    else:
        A = "#ffb469"; Bc = "#ffc88c"
        light("POINT", (-3.95, 2.55, 1.6), 86, A, .1); light("AREA", (-2.2, 1.8, C1 - .06), 76, Bc, 2.4, to=(-2.2, 1.9, 0), sy=2.2)
        light("SPOT", (2.35, 1.75, 1.72), 234, A, .06, to=(2.35, 1.75, 0), spot=125); light("AREA", (2.3, 2.2, C1 - .06), 83, Bc, 2.6, to=(2.3, 2.6, 0), sy=2.0)
        for x in (-3.55, -.8): light("POINT", (x, 3.85, F2 + .9), 40, A, .08)
        light("AREA", (-2.2, 1.8, C2 - .06), 54, Bc, 2.4, to=(-2.2, 1.9, 0), sy=2.2)
        light("POINT", (3.05, 3.95, F2 + .86), 36, A, .08); light("AREA", (2.3, 1.8, C2 - .06), 68, Bc, 2.4, to=(2.3, 1.9, 0), sy=2.2)
        light("POINT", (0, 1.9, 7.6), 306, A, .07); light("AREA", (.5, 1.0, -.78), 61, "#ffc792", 6, to=(.5, 1.6, B0), sy=.7); light("POINT", (fx, -.0, B0 + 1.2), 9, "#ff7a2a", .05)
        light("AREA", (0, .9, 8.0), 60, Bc, 1.4, to=(0, 1.8, 5))
        for x, z in ((-2.2, 1.3), (2.3, 1.3), (-2.2, 4.1), (2.3, 4.1)): light("AREA", (x, 6.0, z), 72, Bc, 1.2, to=(x, 12, -1))   # window light on the snow behind

# ---------- camera: looking straight at the cut
if VIEW == "wide":
    camera((-1.0, -30, 4.2), (-1.0, 0, 4.2), 47.5, (-.082, -.043))
elif VIEW == "furnace":
    camera((-1.35, -3.6, -1.35), (-2.45, .6, -1.72), 44); light("AREA", (-4.2, -2.2, -.3), 50 if not OLD else 26, "#ffdcb4", 1.2, to=(-2.8, .5, -1.8))
elif VIEW == "kid":
    camera((3.75, -1.7, 4.25), (1.95, 3.0, 3.62), 38, (0, .02), 2.8, 5.0)
else:
    camera((.0, -30, 3.6), (.0, 0, 3.6), 90, (.0135, -.0455))
cam = bpy.context.scene.camera; bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view as w2c
s_ = bpy.context.scene; print("MAP", VIEW, *[round(v, 5) for p in ((0, 0, 0), (1, 0, 1)) for v in w2c(s_, cam, Vector(p))[:2]])
render(OUT)
