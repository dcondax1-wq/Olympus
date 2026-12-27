"""The kitchen that floods: python agency/demos_home/pipes.py room|depth|float|valve|wheel wide|tall OUT [scale] [spp]
The water itself is not in the picture: the page draws it live from the picture and the depth."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

MODE, VIEW, OUT = sys.argv[1:4]
SC = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 64
random.seed(4)
CAM = {"wide": dict(res=(2400, 1500), loc=(0, -3.6, 1.5), lens=27, shift=(0, .035)), "tall": dict(res=(1200, 2160), loc=(.62, -3.6, 1.5), lens=62, shift=(0, .17))}

chrome = lambda: mat("chrome", "#e8ecee", .2, 1); brass = lambda: mat("brass", "#d9a35c", .36, 1)

if MODE in ("room", "depth"):
    c = CAM[VIEW]; W, H = c["res"]
    reset(int(W * SC), int(H * SC), SPP, look="AgX - Medium High Contrast", exposure=.95)
    X0, X1, YB, ZT = -3.3, 3.3, 2.7, 3.9 if VIEW == "wide" else 5.4
    plaster = mat("plaster", "#e9e4da", .85, bump=.12, bscale=5); tile = tex("long_white_tiles", 1.5, "#f4f6f4", bump=.6, val=1.25, coat=.5)
    floor = tex("checkered_pavement_tiles", 2.4, bump=.3, coat=.3, rough=.25, sat=.3, val=1.2); terr = tex("terrazzo_tiles", 1.8, "#f3efe8", bump=.1, val=1.4, rough=.22)
    cab = mat("cab", "#e8b9ae", .42, coat=.25); cabd = mat("cabd", "#8d5f56", .7); top = tex("marble_01", 2.2, "#ffffff", bump=0, rough=.16, val=1.35); oak = tex("oak_veneer_01", 1.4, bump=.15, coat=.2)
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
    for i in range(6): cyl((1.88 + i * .13, YB - .12, 1.9), (1.88 + i * .13, YB - .12, 1.99), .038, mat("cup%d" % i, ["#f4f2ec", "#7fb7b5", "#e8b9ae"][i % 3], .3, coat=.4), 32, .046)
    model("potted_plant_02", (2.72, YB - .13, 1.895), 0, .42); model("ceramic_vase_03", (1.9, YB - .13, 2.275), 0, .8); model("jug_01", (2.2, YB - .13, 2.275), 60, .9); model("wooden_bowl_01", (2.6, YB - .13, 2.275), 0, .75); model("pot_enamel_01", (2.62, YB - .13, 2.35), 0, .8)
    model("wall_clock", (-.7, YB - .03, 2.05), 0, 1.15)
    # table and chairs
    model("painted_wooden_chair_01", (-2.35, 1.35, 0), 25, 1.0); model("wooden_stool_01", (2.35, 1.25, 0), 15, 1.1); model("rubber_boots", (2.75, 1.75, 0), -10, 1.0)
    model("potted_plant_01", (-2.95, 1.9, 0), 30, 1.15)
    cloth(-.75, 1.75, .55, 1.55, .008, tex("poly_wool_herringbone", .5, "#4f8f97", bump=1, val=2.1), lambda u, v: .003 * fbm(u * 9, v * 9), 20, 20, .01)
    # daylight
    hdri("kloofendal_48d_partly_cloudy_puresky", .9, 3.4, see=((.80, .90, .93), (.30, .60, .88)))
    for x, y, r, s in ((-.3, 5.2, .9, 1), (1.0, 5.6, 1.2, 1), (1.9, 5.0, .8, 1), (.4, 6.2, 1.3, 1)): ball((x, y, 1.05), r, tex("leafy_grass", 1.2, "#b8d08a", bump=2, val=1.6), (1, 1, .8))
    light("SUN", (0, 0, 0), 9, "#ffe9c8", .7, to=(-.55, -1.0, -1.05)); light("AREA", (.72, YB + .4, 1.9), 60, "#eaf4ff", 1.3, to=(.72, 0, .8))
    light("AREA", (-.5, -2.4, 3.8), 130, "#fff4e6", 4, to=(0, 2.4, .6)); light("AREA", (2.6, -1.5, 3.4), 40, "#fff0de", 2, to=(0, 2.4, .8))
    cam = camera(c["loc"], (c["loc"][0], 0, c["loc"][2]), c["lens"], c["shift"])
    if MODE == "depth":
        s = bpy.context.scene; o = D.materials.new("pos"); o.use_nodes = True; t = o.node_tree; t.nodes.clear()
        g = t.nodes.new("ShaderNodeNewGeometry"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); mr = t.nodes.new("ShaderNodeMath"); mr.operation = "DIVIDE"; mr.inputs[1].default_value = 3.0; e = t.nodes.new("ShaderNodeEmission"); ou = t.nodes.new("ShaderNodeOutputMaterial")
        t.links.new(g.outputs["Position"], sx.inputs[0]); t.links.new(sx.outputs[1], mr.inputs[0]); t.links.new(mr.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], ou.inputs[0])
        s.view_layers[0].material_override = o; s.cycles.use_denoising = False; s.cycles.samples = 4; s.view_settings.view_transform = "Raw"; s.view_settings.look = "None"; s.view_settings.exposure = 0
    render(OUT)
elif MODE == "cut":
    # the inside of a pipe: sixty years of rust, or new copper
    old = VIEW == "old"; reset(int(1600 * SC), int(1100 * SC), SPP, exposure=-.15); hdri("studio_small_03", .5, 1.0); tb = mat("table", "#dd9a8c", .6, bump=.03, bscale=3)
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
        k, a = {"duck": ("rubber_duck_toy", 4.6), "lemon": ("lemon", 13), "bowl": ("wooden_bowl_01", 4.6), "spoon": ("wooden_spoon", 5.6)}[VIEW]
        model(k, (0, 0, -.68 if VIEW == "duck" else -.45), {"duck": -38, "lemon": 0, "bowl": 20, "spoon": 70}[VIEW], a, rot=(math.radians(80), 0, .5) if VIEW == "lemon" else None)

        render(OUT)
    else:
        camera((0, -9, 0), (0, 0, 0), 100); br = brass(); red = mat("red", "#c4200f", .22, coat=1, bump=.05, bscale=14)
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
