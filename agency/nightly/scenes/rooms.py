"""Rooms that flood, one per plumber, so that no two shops show the same picture. Camera and depth are those of the sample "Ebb"
(agency/demos_home/pipes.py), so its water works in every room.
    PAL=blue python agency/nightly/scenes/rooms.py room|depth|valve|cut|wheel wide|tall|old|new|N OUT [scale] [spp]     the kitchen, in the colours of PAL
    PAL=clay python agency/nightly/scenes/rooms.py bath|bathdepth wide|tall OUT [scale] [spp]                            the bathroom
Needs `pip install bpy` and the free Poly Haven files (CC0) in $PH."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

MODE, VIEW, OUT = sys.argv[1:4]
PALS = {"blue": dict(cab="#2f62b4", cabd="#1c3763", wall="#f1efe9", tile="#ffffff", cups=("#f4f2ec", "#f2571b", "#2f62b4"), rug="#e8562a", wheel="#f05a1a", table="#3f6fc0", top="#ffffff"),
        "sage": dict(cab="#7f9b83", cabd="#4a5f4e", wall="#f0e6d6", tile="#f7f3ea", cups=("#f4f2ec", "#c9653f", "#7f9b83"), rug="#b8432f", wheel="#c4200f", table="#8aa58d", top="#ffffff"),
        "clay": dict(cab="#c96f4a", cabd="#7d3f27", wall="#cb9480", tile="#17604c", cups=("#f4f2ec",) * 3, rug="#e6dcc8", wheel="#f3ead8", table="#1c5a48", top="#ffffff")}
PL = PALS[os.environ.get("PAL", "blue")]
SC = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 64
random.seed(4)
CAM = {"wide": dict(res=(2400, 1500), loc=(0, -3.6, 1.5), lens=27, shift=(0, .035)), "tall": dict(res=(1200, 2160), loc=(.62, -3.6, 1.5), lens=62, shift=(0, .17)), "floor": dict(res=(1440, 1080))}

chrome = lambda: mat("chrome", "#e8ecee", .2, 1); brass = lambda: mat("brass", "#d9a35c", .36, 1)

def depth_look():
    s = bpy.context.scene; o = D.materials.new("pos"); o.use_nodes = True; t = o.node_tree; t.nodes.clear()
    g = t.nodes.new("ShaderNodeNewGeometry"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); mr = t.nodes.new("ShaderNodeMath"); mr.operation = "DIVIDE"; mr.inputs[1].default_value = 3.0; e = t.nodes.new("ShaderNodeEmission"); ou = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(g.outputs["Position"], sx.inputs[0]); t.links.new(sx.outputs[1], mr.inputs[0]); t.links.new(mr.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], ou.inputs[0])
    s.view_layers[0].material_override = o; s.cycles.use_denoising = False; s.cycles.samples = 4; s.view_settings.view_transform = "Raw"; s.view_settings.look = "None"; s.view_settings.exposure = 0


if MODE in ("bath", "bathdepth"):
    c = CAM[VIEW]; W, H = c["res"]
    reset(int(W * SC), int(H * SC), SPP, look="AgX - Medium High Contrast", exposure=.75)
    X0, X1, YB, ZT = -3.3, 3.3, 2.7, 3.9 if VIEW == "wide" else 5.4
    wall = mat("wall", PL["wall"], .85, bump=.12, bscale=5); tile = tex("long_white_tiles", 1.1, PL["tile"], bump=.9, val=1.25, rough=.14, coat=.7)
    floor = tex("terrazzo_tiles", 1.6, "#f3e7d8", bump=.1, val=1.35, rough=.2); white = mat("white", "#f6f1e8", .16, coat=.6); ch = chrome(); br = brass(); cop = mat("copper", "#cf7b52", .2, 1)
    dark = mat("dark", "#123f33", .35, coat=.4); oak = tex("oak_veneer_01", 1.4, bump=.15, coat=.2); cream = mat("cream", "#f3ead8", .5); linen = tex("denim_fabric", .6, "#f4ead8", bump=.8, sat=.1, val=3.0); coral = tex("denim_fabric", .6, "#e8604a", bump=.8, sat=.3, val=2.2)
    box(X0 - .2, X1 + .2, -9, YB + .2, -.1, 0, floor)
    WX0, WX1, WZ0, WZ1, TZ = -1.02, -.06, 1.62, 2.72, 1.5                                # window over the tub, tiles up to TZ
    for a, b, z0, z1 in ((X0 - .2, WX0, 0, ZT), (WX1, X1 + .2, 0, ZT), (WX0, WX1, 0, WZ0), (WX0, WX1, WZ1, ZT)): box(a, b, YB, YB + .28, z0, z1, wall)
    box(X0 - .2, X0, -9, YB, 0, ZT, wall); box(X1, X1 + .2, -9, YB, 0, ZT, wall); box(X0 - .2, X1 + .2, -9, YB + .2, ZT, ZT + .1, wall)
    box(X0, X1, YB - .016, YB, 0, TZ, tile); box(X0, X0 + .016, -9, YB, 0, TZ, tile); box(X1 - .016, X1, -9, YB, 0, TZ, tile); box(X0, X1, YB - .035, YB, TZ, TZ + .04, dark, .008); box(X0, X1, YB - .03, YB, 0, .11, dark, .006)
    for q in ((WX0 - .06, WX1 + .06, WZ0 - .06, WZ0), (WX0 - .06, WX1 + .06, WZ1, WZ1 + .06), (WX0 - .06, WX0, WZ0, WZ1), (WX1, WX1 + .06, WZ0, WZ1)): box(q[0], q[1], YB - .03, YB + .12, q[2], q[3], cream, .006)
    m = (WX0 + WX1) / 2; box(m - .02, m + .02, YB + .05, YB + .1, WZ0, WZ1, cream, .004); box(WX0, WX1, YB + .055, YB + .095, 2.2, 2.23, cream, .004); box(WX0 - .1, WX1 + .1, YB - .11, YB + .05, WZ0 - .085, WZ0 - .05, cream, .008)
    def loft(rings, m, n=96, k=2.6):                                                    # rings of (cx, cy, z, rx, ry), rounded shapes
        v = []
        for cx, cy, z, rx, ry in rings:
            for i in range(n):
                a = math.tau * i / n; q, s = math.cos(a), math.sin(a); v.append((cx + rx * math.copysign(abs(q) ** (2 / k), q), cy + ry * math.copysign(abs(s) ** (2 / k), s), z))
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
        return mesh("loft", v, f, m, True)
    # the tub: outside in the dark green, inside white
    tx, ty = -.56, 2.05
    loft([(tx, ty, .13, .52, .22), (tx, ty, .16, .62, .28), (tx, ty, .30, .74, .345), (tx, ty, .52, .80, .375), (tx, ty, .60, .82, .385)], dark)
    loft([(tx, ty, .595, .82, .385), (tx, ty, .612, .85, .41), (tx, ty, .632, .855, .415), (tx, ty, .648, .84, .40), (tx, ty, .645, .80, .365), (tx, ty, .60, .775, .345), (tx, ty, .35, .70, .30), (tx, ty, .24, .58, .22)], white)
    for sx in (-1, 1):
        for sy in (-1, 1): ball((tx + sx * .55, ty + sy * .2, .075), .06, br, (1, 1, 1.25))
    pipe([(tx - .12, 2.62, .72), (tx - .12, 2.62, 1.0), (tx - .12, 2.36, 1.0), (tx - .12, 2.36, .86)], .017, br, .09, 12); pipe([(tx + .12, 2.62, .72), (tx + .12, 2.62, .97)], .013, br)
    for x in (tx - .2, tx + .2): cyl((x, 2.6, .8), (x, 2.55, .8), .028, br); cyl((x - .04, 2.54, .8), (x + .04, 2.54, .8), .009, br); cyl((x, 2.54, .76), (x, 2.54, .84), .009, br)
    cyl((tx - .2, 2.62, .8), (tx + .2, 2.62, .8), .016, br)
    # a towel over the edge
    for y0, y1, z0, z1 in ((1.61, 1.628, .30, .655), (1.628, 1.70, .65, .665)): box(tx + .36, tx + .66, y0, y1, z0, z1, coral, .006)
    # the basin on brass legs, open below: here the pipe has split
    for q in ((.36, 1.24, 2.06, 2.13), (.36, 1.24, 2.56, YB - .02), (.36, .44, 2.13, 2.56), (1.16, 1.24, 2.13, 2.56)): box(*q, .74, .88, white, .02)
    box(.40, 1.20, 2.1, 2.6, .70, .745, white, .01); cyl((.80, 2.34, .744), (.80, 2.34, .752), .035, ch); box(.36, 1.24, YB - .06, YB - .016, .88, 1.0, white, .01)
    for x in (.42, 1.18): cyl((x, 2.12, 0), (x, 2.12, .74), .018, br); ball((x, 2.12, .03), .032, br)
    cyl((.42, 2.12, .3), (1.18, 2.12, .3), .010, br)
    pipe([(.8, 2.63, .88), (.8, 2.63, 1.08), (.8, 2.40, 1.08), (.8, 2.40, 1.02)], .014, br, .08, 12)
    for x in (.62, .98): cyl((x, 2.62, .88), (x, 2.62, .95), .02, br); cyl((x - .04, 2.62, .955), (x + .04, 2.62, .955), .009, br); cyl((x, 2.58, .955), (x, 2.66, .955), .009, br)
    pipe([(.8, 2.34, .70), (.8, 2.34, .42), (.8, 2.46, .42), (.8, 2.46, .54), (.8, 2.68, .54)], .022, br, .045, 8)
    for x in (.6, .95): pipe([(x, 2.62, .11), (x, 2.62, .74)], .012, cop, .02); cyl((x, 2.60, .3), (x, 2.54, .3), .018, ch); cyl((x - .03, 2.54, .3), (x + .03, 2.54, .3), .012, cream)
    # mirror with two lamps
    bpy.ops.mesh.primitive_torus_add(major_radius=.40, minor_radius=.022, major_segments=96, minor_segments=16, rotation=(math.pi / 2, 0, 0), location=(.8, YB - .03, 1.98)); o = bpy.context.object; o.data.materials.append(br)
    for p in o.data.polygons: p.use_smooth = True
    cyl((.8, YB - .02, 1.98), (.8, YB - .03, 1.98), .40, mat("mir", "#dfe6e6", .03, 1), 96)
    for x in (.20, 1.40):
        cyl((x, YB, 1.9), (x, YB - .1, 1.9), .012, br); cyl((x, YB, 1.9), (x, YB - .02, 1.9), .045, br); cyl((x, YB - .1, 1.9), (x, YB - .1, 1.94), .03, br); ball((x, YB - .1, 2.02), .088, mat("glow%d" % (x * 10), "#fff2da", .4, emit="#ffd9a0", power=5.5)); light("POINT", (x, YB - .24, 2.02), 10, "#ffcf95", .09)
    # the toilet
    qx = 1.92
    loft([(qx, 2.30, 0, .13, .20), (qx, 2.29, .05, .12, .19), (qx, 2.26, .2, .13, .20), (qx, 2.20, .33, .175, .255), (qx, 2.19, .385, .19, .275)], white, k=2.1); loft([(qx, 2.19, .385, .195, .28), (qx, 2.19, .41, .20, .285), (qx, 2.19, .43, .195, .28), (qx, 2.19, .435, .17, .25)], oak, k=2.1)
    box(qx - .22, qx + .22, 2.46, YB - .03, .40, .80, white, .035); box(qx - .235, qx + .235, 2.445, YB - .02, .80, .835, white, .015); cyl((qx, 2.57, .835), (qx, 2.57, .848), .028, br)
    cyl((qx - .42, YB - .06, .72), (qx - .30, YB - .06, .72), .05, white); cyl((qx - .44, YB - .06, .72), (qx - .28, YB - .06, .72), .010, br)
    # shelf, plants, stool, and what a careful plumber brings: a cloth on the floor first
    box(1.62, 2.72, YB - .2, YB, 1.72, 1.755, oak, .004)
    for x in (1.76, 2.58): box(x - .012, x + .012, YB - .17, YB, 1.70, 1.72, br, .002)
    model("potted_plant_02", (2.45, YB - .11, 1.755), 0, .42); model("ceramic_vase_01", (1.78, YB - .11, 1.755), 0, .7); model("ceramic_vase_03", (2.02, YB - .11, 1.755), 0, .7)
    for i, k in enumerate((linen, coral, linen)): box(2.12, 2.30, YB - .18, YB - .03, 1.756 + i * .045, 1.798 + i * .045, k, .014)
    model("potted_plant_01", (-1.85, 2.05, 0), 30, 1.15); model("wooden_stool_01", (-2.55, 1.6, 0), 15, 1.1)
    for i, k in enumerate((linen, linen, coral)): box(-2.72, -2.4, 1.48, 1.72, .53 + i * .06, .585 + i * .06, k, .02)
    cloth(.05, 2.25, .55, 1.85, .006, linen, lambda u, v: .007 * abs(fbm(u * 6, v * 5)), 60, 40, .006)
    model("metal_toolbox", (1.55, 1.25, .02), 24, 1.0); model("pipe_wrench", (.72, 1.12, .045), 0, 1.25, rot=(math.radians(90), 0, math.radians(62))); model("wooden_bucket_01", (.33, 1.75, .012), 20, .8)
    model("rubber_boots", (2.72, 1.75, 0), -10, 1.0)
    hdri("kloofendal_48d_partly_cloudy_puresky", .5, 3.4, tint=(1, .86, .72), see=((1.0, .74, .50), (.50, .56, .72)))
    for x, y, r in ((-1.6, 6.2, 1.3), (-.2, 6.6, 1.6), (.8, 6.0, 1.1)): ball((x, y, 1.05), r, tex("leafy_grass", 1.2, "#8fae78", bump=2, val=1.1), (1, 1, .8))
    light("SUN", (0, 0, 0), 5, "#ffc68a", .9, to=(.62, -1.0, -.62)); light("AREA", (m, YB + .4, 2.2), 60, "#ffe2c0", 1.0, to=(m, 0, .8))
    light("AREA", (-.5, -2.4, 3.8), 150, "#ffeeda", 4, to=(0, 2.4, .6)); light("AREA", (2.6, -1.5, 3.4), 45, "#ffe4c4", 2, to=(0, 2.4, .8))
    if VIEW == "floor": camera((2.5, -1.5, 1.05), (1.02, 1.62, .27), 42, (0, 0), 4.5, 3.2)      # the cloth and the tools, close
    else: camera(c["loc"], (c["loc"][0], 0, c["loc"][2]), c["lens"], c["shift"])
    if MODE == "bathdepth": depth_look()
    render(OUT)
elif MODE in ("room", "depth"):
    c = CAM[VIEW]; W, H = c["res"]
    reset(int(W * SC), int(H * SC), SPP, look="AgX - Medium High Contrast", exposure=.95)
    X0, X1, YB, ZT = -3.3, 3.3, 2.7, 3.9 if VIEW == "wide" else 5.4
    plaster = mat("plaster", PL["wall"], .85, bump=.12, bscale=5); tile = tex("long_white_tiles", 1.5, PL["tile"], bump=.6, val=1.25, coat=.5)
    floor = tex("checkered_pavement_tiles", 2.4, bump=.3, coat=.3, rough=.25, sat=.3, val=1.2); terr = tex("terrazzo_tiles", 1.8, "#f3efe8", bump=.1, val=1.4, rough=.22)
    cab = mat("cab", PL["cab"], .42, coat=.25); cabd = mat("cabd", PL["cabd"], .7); top = tex("marble_01", 2.2, "#ffffff", bump=0, rough=.16, val=1.35); oak = tex("oak_veneer_01", 1.4, bump=.15, coat=.2)
    white = mat("white", "#f4f2ec", .35, coat=.2); black = mat("black", "#1b1c1e", .4); cop = mat("copper", "#cf7b52", .2, 1); ch = chrome(); br = brass()
    box(X0 - .2, X1 + .2, -9, YB + .2, -.1, 0, terr)
    WX0, WX1, WZ0, WZ1 = .02, 1.42, 1.32, 2.42                      # window over the sink
    for a, b, z0, z1 in ((X0 - .2, WX0, 0, ZT), (WX1, X1 + .2, 0, ZT), (WX0, WX1, 0, WZ0), (WX0, WX1, WZ1, ZT)): box(a, b, YB, YB + .28, z0, z1, plaster)
    box(X0 - .2, X0, -9, YB, 0, ZT, plaster); box(X1, X1 + .2, -9, YB, 0, ZT, plaster); box(X0 - .2, X1 + .2, -9, YB + .2, ZT, ZT + .1, plaster)
    for a, b, z0, z1 in ((X0, WX0 - .001, .92, 1.62), (WX1, X1, .92, 1.62), (WX0, WX1, .92, WZ0)): box(a, b, YB - .014, YB, z0, z1, tile)
    
    for q in ((WX0 - .06, WX1 + .06, WZ0 - .06, WZ0), (WX0 - .06, WX1 + .06, WZ1, WZ1 + .06), (WX0 - .06, WX0, WZ0, WZ1), (WX1, WX1 + .06, WZ0, WZ1)): box(q[0], q[1], YB - .03, YB + .12, q[2], q[3], white, .006)
    m = (WX0 + WX1) / 2; box(m - .025, m + .025, YB + .05, YB + .1, WZ0, WZ1, white, .004); box(WX0, WX1, YB + .055, YB + .095, 1.98, 2.01, white, .004); box(WX0 - .1, WX1 + .1, YB - .13, YB + .05, WZ0 - .09, WZ0 - .055, white, .008)
    # base cabinets
    def cabs(x0, x1, n, skip=()):
        yf = 2.02; w = (x1 - x0) / n
        box(x0, x1, yf + .07, YB, 0, .1, black)
        for i in range(n):
            a, b = x0 + i * w, x0 + (i + 1) * w
            if i in skip:
                box(a, a + .02, yf + .02, YB, .1, .88, cabd); box(b - .02, b, yf + .02, YB, .1, .88, cabd); box(a, b, yf + .02, YB, .1, .12, cabd); box(a, b, YB - .03, YB, .1, .88, cabd)
                for s, hx in ((-1, a), (1, b)):                       # doors standing open
                    d = box(0, .02, -(w / 2 - .01), 0, .13, .86, cab, .004); d.location = (hx - (.02 if s > 0 else 0), yf + .02, 0); d.rotation_euler = (0, 0, math.radians(-24 if s < 0 else 24))
                continue
            box(a, b, yf + .02, YB, .1, .88, cab)
            for z0, z1 in ((.13, .66), (.68, .86)):
                box(a + .008, b - .008, yf - .002, yf + .02, z0, z1, cab, .004); box(a + .06, b - .06, yf - .006, yf, z0 + .05, z1 - .05, cab, .003)
            for z in (.61, .77): cyl((a + w / 2, yf - .03, z), (a + w / 2, yf, z), .014, br); 
    cabs(X0 + .02, -1.02, 3); cabs(.22, 1.22, 1, (0,)); cabs(1.22, X1 - .02, 3); cabs(-.36, .22, 1)
    # counter with a sink hole
    for a, b, y0, y1 in ((X0, -1.03, 1.98, YB), (-.37, .36, 1.98, YB), (1.08, X1, 1.98, YB), (.36, 1.08, 1.98, 2.1), (.36, 1.08, 2.52, YB)): box(a, b, y0, y1, .88, .925, top)
    for q in ((.36, .375, 2.1, 2.52), (1.065, 1.08, 2.1, 2.52), (.36, 1.08, 2.1, 2.115), (.36, 1.08, 2.505, 2.52)): box(*q, .66, .9, white)
    box(.36, 1.08, 2.1, 2.52, .65, .67, white); cyl((.72, 2.31, .668), (.72, 2.31, .676), .045, ch)
    pipe([(.72, 2.6, .92), (.72, 2.6, 1.32), (.72, 2.32, 1.32), (.72, 2.32, 1.18)], .015, br, .1, 12); cyl((.72, 2.6, .92), (.72, 2.6, .97), .026, br)
    for x in (.56, .88): cyl((x, 2.6, .92), (x, 2.6, .985), .02, br); cyl((x - .045, 2.6, .99), (x + .045, 2.6, .99), .009, br); cyl((x, 2.555, .99), (x, 2.645, .99), .009, br)
    # under the sink: trap, two feeds, one of them split
    pipe([(.72, 2.31, .66), (.72, 2.31, .4), (.72, 2.42, .4), (.72, 2.42, .52), (.72, 2.66, .52)], .022, white, .045, 8)
    for x in (.5, .95): pipe([(x, 2.62, .12), (x, 2.62, .86)], .012, cop, .02); cyl((x, 2.60, .3), (x, 2.54, .3), .018, ch); cyl((x - .03, 2.54, .3), (x + .03, 2.54, .3), .012, mat("rk", "#c8321f", .35, coat=.5))
    model("wooden_bucket_01", (1.02, 2.22, .12), 20, .55); model("all_purpose_cleaner", (.36, 2.3, .12), 10, .9)
    # stove, things on the counter and the wall
    model("electric_stove", (-.695, 2.37, 0), 0, 1.13, sz=1.06); model("vintage_electric_kettle", (-.57, 2.3, .925), 210, .75); model("pot_enamel_01", (-.82, 2.48, .925), 20, 1.05)
    model("wooden_bowl_01", (1.6, 2.35, .925), 0, .95)
    for x, y, r in ((1.55, 2.33, 0), (1.63, 2.38, 60), (1.62, 2.29, 130)): model("lemon", (x, y, .955), r)
    model("ceramic_vase_01", (2.35, 2.45, .925), 0, .8); model("wooden_cutting_board", (-1.45, 2.63, .925), 0, 1.1, rot=(math.radians(82), 0, math.radians(90 * 0))); model("potted_plant_04", (1.2, 2.62, 1.27), 0, .8); model("brass_pot_01", (-1.95, 2.4, .925), 30, .85); model("jug_01", (-.12, 2.5, .925), 30, .9)
    for x0, x1, z in ((1.75, 2.95, 1.86), (1.75, 2.95, 2.24)):
        box(x0, x1, YB - .24, YB, z, z + .035, oak, .004)
        for x in (x0 + .15, x1 - .15): box(x - .012, x + .012, YB - .2, YB, z - .02, z, br, .002)
    for i in range(6): cyl((1.88 + i * .13, YB - .12, 1.9), (1.88 + i * .13, YB - .12, 1.99), .038, mat("cup%d" % i, PL["cups"][i % 3], .3, coat=.4), 32, .046)
    model("potted_plant_02", (2.72, YB - .13, 1.895), 0, .42); model("ceramic_vase_03", (1.9, YB - .13, 2.275), 0, .8); model("jug_01", (2.2, YB - .13, 2.275), 60, .9); model("wooden_bowl_01", (2.6, YB - .13, 2.275), 0, .75); model("pot_enamel_01", (2.62, YB - .13, 2.35), 0, .8)
    model("wall_clock", (-.7, YB - .03, 2.05), 0, 1.15)
    # table and chairs
    model("painted_wooden_chair_01", (-2.35, 1.35, 0), 25, 1.0); model("wooden_stool_01", (2.35, 1.25, 0), 15, 1.1); model("rubber_boots", (2.75, 1.75, 0), -10, 1.0)
    model("potted_plant_01", (-2.95, 1.9, 0), 30, 1.15)
    cloth(-.75, 1.75, .55, 1.55, .008, tex("poly_wool_herringbone", .5, PL["rug"], bump=1, val=2.1), lambda u, v: .003 * fbm(u * 9, v * 9), 20, 20, .01)
    # daylight
    hdri("kloofendal_48d_partly_cloudy_puresky", .9, 3.4, see=((.80, .90, .93), (.30, .60, .88)))
    for x, y, r, s in ((-.3, 5.2, .9, 1), (1.0, 5.6, 1.2, 1), (1.9, 5.0, .8, 1), (.4, 6.2, 1.3, 1)): ball((x, y, 1.05), r, tex("leafy_grass", 1.2, "#b8d08a", bump=2, val=1.6), (1, 1, .8))
    light("SUN", (0, 0, 0), 9, "#ffe9c8", .7, to=(-.55, -1.0, -1.05)); light("AREA", (.72, YB + .4, 1.9), 60, "#eaf4ff", 1.3, to=(.72, 0, .8))
    light("AREA", (-.5, -2.4, 3.8), 130, "#fff4e6", 4, to=(0, 2.4, .6)); light("AREA", (2.6, -1.5, 3.4), 40, "#fff0de", 2, to=(0, 2.4, .8))
    cam = camera(c["loc"], (c["loc"][0], 0, c["loc"][2]), c["lens"], c["shift"])
    if MODE == "depth": depth_look()
    render(OUT)
elif MODE == "heater":
    # the water heater with its small second tank, warm light, one copper line in and one out
    W, H = {"wide": (1600, 1100), "tall": (1200, 1500)}[VIEW]; reset(int(W * SC), int(H * SC), SPP, exposure=.55)
    wall = tex("painted_brick", 2.0, "#dfe6ea", bump=1.0, sat=.1, val=1.5); floor = tex("concrete_floor_02", 2.4, "#e6ddd0", bump=.4, val=1.3); wh = mat("wh", "#eef1f2", .22, coat=.6); st = mat("st", "#b9c0c5", .28, .95); cop = mat("cop", "#cf7b52", .16, 1, bump=.02, bscale=6); br = brass(); blk = mat("blk", "#16181a", .45); red = mat("red", "#d8432a", .3, coat=.5); blue = mat("tank", "#2f6f9e", .3, coat=.5); lin = tex("denim_fabric", .5, "#f3e3cc", bump=.8, sat=.1, val=2.8); amb = tex("denim_fabric", .5, "#f29a4a", bump=.8, sat=.3, val=2.4); oak = tex("oak_veneer_01", 1.4, bump=.15, coat=.2)
    box(-6, 6, 1.0, 1.2, -.1, 5, wall); box(-6, 6, -8, 1.2, -.12, 0, floor)
    def drum(x, y, z0, z1, r, m, dome=.0):
        c = cyl((x, y, z0), (x, y, z1), r, m, 96); b = c.modifiers.new("b", "BEVEL"); b.width = .025 if not dome else dome; b.segments = 10; b.limit_method = "ANGLE"
    drum(0, .38, .1, 1.78, .36, wh); drum(0, .38, .02, .11, .34, blk); drum(0, .38, 1.775, 1.81, .365, st)
    box(-.13, .13, .005, .03, .30, .56, blk, .012); cyl((0, .0, .43), (0, -.03, .43), .05, red, 32); box(-.10, .10, .012, .024, .72, .98, mat("lab", "#ffd36a", .6), .003); box(-.08, .08, .008, .014, .88, .95, mat("lab2", "#26323a", .6))
    pipe([(-.17, .38, 1.8), (-.17, .38, 2.62), (-3.8, .38, 2.62)], .026, cop, .09, 12); pipe([(.17, .38, 1.8), (.17, .38, 2.38), (3.8, .38, 2.38)], .026, cop, .09, 12)
    for x, z in ((-.17, 2.05), (.17, 2.05)): cyl((x, .38, z - .06), (x, .38, z + .06), .042, br, 6)
    cyl((-.17, .33, 2.05), (-.17, .24, 2.05), .012, st); box(-.19, -.15, .215, .235, 1.93, 2.10, red, .006)
    # the expansion tank hangs on the cold line
    tx = 1.12; cyl((tx, .38, 2.36), (tx, .38, 2.42), .044, br, 6); cyl((tx, .38, 2.36), (tx, .38, 2.12), .02, br); drum(tx, .38, 1.52, 2.13, .19, blue, .12); cyl((tx, .38, 1.80), (tx, .38, 1.84), .197, st, 96); cyl((tx, .38, 1.49), (tx, .38, 1.53), .02, br)
    # flue
    pipe([(0, .5, 1.8), (0, .5, 2.95), (0, .5, 5)], .075, st, .02, 2)
    # a shelf with towels, because that is what it is for
    box(-2.15, -.85, .62, 1.0, 1.18, 1.215, oak, .004)
    for i, k in enumerate((lin, amb, lin, lin)): box(-1.95, -1.42, .66, .95, 1.217 + i * .075, 1.287 + i * .075, k, .026)
    model("ceramic_vase_01", (-1.1, .82, 1.217), 0, .8); model("wooden_bucket_01", (-1.55, .45, 0), 20, 1.1); model("potted_plant_01", (2.15, .4, 0), 30, 1.0)
    hdri("studio_small_03", .22, 1.2); light("AREA", (-2.8, -2.4, 3.6), 210, "#ffd09a", 1.6, to=(0, .4, 1.1)); light("AREA", (3.2, -1.8, 2.8), 60, "#a9d2ff", 1.6, to=(.4, .4, 1.2)); light("AREA", (.4, .6, 4.2), 60, "#ffdfb8", 1.2, to=(.3, .8, 1.5))
    if VIEW == "wide": camera((.35, -4.3, 1.55), (.12, .4, 1.42), 44, (0, 0), 4, 4.4)
    else: camera((.45, -4.3, 1.55), (.42, .4, 1.42), 47, (0, 0), 4, 4.4)
    render(OUT)
elif MODE == "cut":
    # the inside of a pipe: sixty years of rust, or new copper
    old = VIEW == "old"; reset(int(1600 * SC), int(1100 * SC), SPP, exposure=-.15); hdri("studio_small_03", .5, 1.0); tb = mat("table", PL["table"], .6, bump=.03, bscale=3)
    box(-40, 40, -30, 14, -1.3, -1.2, tb); box(-40, 40, 14, 14.2, -1.3, 30, tb); light("AREA", (-3, -4, 5), 420, "#fff0e0", 2.5, to=(0, 0, 0)); light("AREA", (4, -5, 1.5), 90, "#dcefff", 2, to=(0, 0, 0))
    out = tex("rusty_metal_02", 2.0, "#a08a7a", bump=1.2, val=.8) if old else mat("cop", "#d4805a", .2, 1, bump=.02, bscale=4); inn = tex("rust_coarse_01", 1.1, bump=2.0, val=.95) if old else mat("copi", "#e08a60", .24, 1)
    R0, R1, L, n, m = 1.2, 1.06 if old else 1.12, 6.5, 180, 90
    v, f = [], []
    def rin(a, y):
        if not old: return R1
        p = Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, y * .8)); k = .42 + .30 * noise.fractal(p * 1.1, 1, 2, 3) + .13 * noise.fractal(p * 4, 1, 2, 4) + .10 * -math.sin(a); e = min(1, .35 + y / .5)
        return R1 - max(.03, k) * e * .95
    for j in range(m + 1):
        y = L * (j / m) ** 1.6
        for i in range(n): a = math.tau * i / n; q = rin(a, y); v.append((q * math.cos(a), y, q * math.sin(a)))
    for j in range(m):
        for i in range(n): f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    mesh("in", v, f, inn, True)
    ring = [(R0 * math.cos(math.tau * i / n), 0, R0 * math.sin(math.tau * i / n)) for i in range(n)] + [(rin(math.tau * i / n, 0) * math.cos(math.tau * i / n), 0, rin(math.tau * i / n, 0) * math.sin(math.tau * i / n)) for i in range(n)]
    mesh("lip", ring, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat("lip", "#8c8279" if old else "#f0a47c", .35, 1, bump=.1, bscale=30))
    for a0 in [0]:
        vv = [(R0 * math.cos(math.tau * i / n), y, R0 * math.sin(math.tau * i / n)) for y in (0, L) for i in range(n)]; mesh("out", vv, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], out, True)
    camera((-2.6, -6.2, 1.7), (.35, .6, -.12), 58, (0, 0), 5.6, 6.6); render(OUT)
else:
    # loose things and the valve, on nothing
    W = int(512 * SC); s = reset(W, W, SPP, exposure=.5); s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"
    hdri("studio_small_03", .75, 2.2); light("AREA", (-3, -3, 5), 90, "#fff2e2", 2, to=(0, 0, 0)); light("AREA", (4, -1, 2), 30, "#dff0ff", 1.5, to=(0, 0, 0)); light("AREA", (1.6, -7, 2.2), 70, "#fff6ea", 2.4, to=(0, 0, 0))
    if MODE == "float":
        c = camera((0, -6, .9), (0, 0, 0), 100)
        paper = mat("paper", "#fbf7ee", .8, bump=.05, bscale=9); green = mat("soap", "#bfe0c4", .35, coat=.5, sss=.3); red = mat("tb", "#e4583a", .3, coat=.5); wht = mat("wht", "#ffffff", .7)
        if VIEW in ("boat", "soap", "sponge", "brush"): c.data.lens = {"boat": 53, "soap": 42, "sponge": 48, "brush": 50}[VIEW]
        if VIEW == "boat":                                               # a folded paper boat
            L, W2, h = 1.75, .52, .78
            hull = [(-L, 0, .34), (L, 0, .34), (-.95, 0, -.5), (.95, 0, -.5), (0, -W2, .10), (0, W2, .10), (0, -W2 * .75, -.5), (0, W2 * .75, -.5)]
            o = mesh("hull", hull, [(0, 2, 6, 4), (4, 6, 3, 1), (1, 3, 7, 5), (5, 7, 2, 0), (2, 7, 3, 6)], paper); o.modifiers.new("s", "SOLIDIFY").thickness = .02
            t = mesh("sail", [(-.86, 0, .0), (.86, 0, .0), (0, -.07, 1.28), (0, -.22, .0), (0, .22, .0)], [(0, 3, 2), (3, 1, 2), (1, 4, 2), (4, 0, 2)], paper); o.rotation_euler = t.rotation_euler = (0, math.radians(3), math.radians(-24))
        elif VIEW == "soap":
            o = box(-1.35, 1.35, -.8, .8, -.36, .30, green, .28); o.modifiers["b"].segments = 8; o.rotation_euler = (math.radians(10), math.radians(-6), .5)
        elif VIEW == "sponge":
            o = box(-1.5, 1.5, -.9, .9, -.45, .30, mat("sp", "#f0a63a", .95, bump=1.0, bscale=9), .12); o.rotation_euler = (math.radians(12), math.radians(5), -.45); o = box(-1.5, 1.5, -.9, .9, .30, .48, mat("sp2", "#1f7a5a", .95, bump=1.0, bscale=30), .05); o.rotation_euler = (math.radians(12), math.radians(5), -.45)
        elif VIEW == "brush":
            pipe([(-2.0, 0, -.1), (-.4, 0, .04), (.7, 0, 0), (1.95, 0, .05)], .13, red, .5); box(1.05, 1.95, -.14, .14, .1, .52, wht, .03)
        else:
            k, a = {"duck": ("rubber_duck_toy", 4.6), "lemon": ("lemon", 13), "bowl": ("wooden_bowl_01", 4.6), "spoon": ("wooden_spoon", 5.6)}[VIEW]
            model(k, (0, 0, -.68 if VIEW == "duck" else -.45), {"duck": -38, "lemon": 0, "bowl": 20, "spoon": 70}[VIEW], a, rot=(math.radians(80), 0, .5) if VIEW == "lemon" else None)
        render(OUT)
    else:
        camera((0, -9, 0), (0, 0, 0), 100); br = brass(); red = mat("red", PL["wheel"], .22, coat=1, bump=.05, bscale=14)
        if MODE == "valve":
            s.render.resolution_x = int(1024 * SC); bpy.context.scene.camera.data.lens = 50; bpy.context.scene.camera.data.sensor_fit = "HORIZONTAL"
            cop = mat("cop", "#cf7b52", .16, 1, bump=.03, bscale=5)
            cyl((-4, 1.1, 0), (4, 1.1, 0), .36, cop, 64)
            for a in (-1, 1):
                cyl((a * .62, 1.1, 0), (a * 1.12, 1.1, 0), .5, br, 6); cyl((a * 1.12, 1.1, 0), (a * 1.2, 1.1, 0), .42, br, 48)
            ball((0, 1.1, 0), .72, br, (1, .9, .82), 5); cyl((0, 1.1, 0), (0, .35, 0), .4, br, 6); cyl((0, .4, 0), (0, .2, 0), .3, br, 48); cyl((0, .3, 0), (0, -.4, 0), .1, chrome(), 32)
            render(OUT)
        else:
            e = D.objects.new("w", None); s.collection.objects.link(e); old = set(D.objects)
            bpy.ops.mesh.primitive_torus_add(major_radius=1.42, minor_radius=.165, major_segments=120, minor_segments=32, rotation=(math.pi / 2, 0, 0)); t = bpy.context.object; t.data.materials.append(red)
            for p in t.data.polygons: p.use_smooth = True
            for i in range(20):                                       # grip scallops
                a = i * math.tau / 20; ball((1.5 * math.cos(a), 0, 1.5 * math.sin(a)), .135, red, (1, 1, 1), 3)
            for i in range(5):
                a = i * math.tau / 5 + .3; u = Vector((math.cos(a), 0, math.sin(a))); pipe([u * .2 + Vector((0, .12, 0)), u * .75 + Vector((0, .16, 0)), u * 1.4], .1, red, .3)
            cyl((0, .3, 0), (0, -.08, 0), .34, red, 64); cyl((0, -.06, 0), (0, -.14, 0), .2, br, 6); cyl((0, -.13, 0), (0, -.22, 0), .1, chrome(), 32)
            for o in [o for o in D.objects if o not in old]: o.parent = e
            n = int(VIEW)
            for i in range(n):
                e.rotation_euler = (0, math.tau / 5 * i / n, 0); render(OUT % i)
