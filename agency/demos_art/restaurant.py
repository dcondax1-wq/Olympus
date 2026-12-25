"""The restaurant demo's table: one lantern, three dishes. Each dish is rendered with the lantern in five places along an arc behind the plate
(<dish>_0 .. _4), so the page can let a finger carry the light across the table. Everything is modelled here: crust, cheese, basil, noodles, cocoa."""
import math
import sys

import bpy
import kit as K
import numpy as np

W, H = 960, 1200


def fbm(x, y, rng, octs=5, base=1.0):
    z = np.zeros_like(x)
    for o in range(octs):
        f = base * 2 ** o
        for _ in range(4):
            a, p = rng.uniform(0, 6.28, 2)
            z += np.sin((x * np.cos(a) + y * np.sin(a)) * f * 2.2 + p + 1.7 * np.sin((x * np.sin(a) - y * np.cos(a)) * f * 1.3 + p * 2)) / (4 * 1.9 ** o)
    return z


def grid(name, x, y, z, m, col=None):
    a, b = x.shape
    f = (np.arange((a - 1) * b).reshape(a - 1, b)[:, :-1, None] + np.array([0, 1, b + 1, b])).reshape(-1, 4)
    o = K.mesh(name, np.dstack([x, y, z]).reshape(-1, 3), f, m, True)
    if col is not None:
        at = o.data.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.c_[col.reshape(-1, 3), np.ones(col.size // 3)].astype(np.float32).ravel())
    return o


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def table(rng):
    wood = K.mat("wood", rough=.42, vcol="col")
    K.bump(wood, 9, .25, .02, 8, (1, 14, 1))
    for i in range(13):
        y0 = -4.4 + i * 1.02
        x, y = np.meshgrid(np.linspace(-6, 6, 700), np.linspace(y0, y0 + 1.0, 60))
        g = fbm(x * .22 + i * 7, (y - y0) * 5.5 + i * 3, np.random.default_rng(i), 5, 1.0)
        ring = np.sin((y - y0) * 34 + g * 7 + i)
        e = np.minimum(y - y0, y0 + 1.0 - y)
        z = -.03 * np.exp(-(e / .02) ** 2) * 1.6 + .004 * ring
        c = mix((.050, .024, .012), (.115, .058, .028), .5 + .35 * g + .22 * ring) * (.8 + .35 * np.random.default_rng(i + 40).random())
        grid("pl", x, y, z, wood, c)
    # flour dust + crumbs, the cook's own mess
    cr = K.mat("crumb", (.62, .46, .28), .8)
    p = np.c_[rng.normal(0, 2.2, 90), rng.normal(-1.7, .8, 90)]
    for q in p:
        if 1.78 < np.hypot(*q):
            r = rng.uniform(.006, .022); K.box("cr", (q[0], q[1], 0), (q[0] + r * 1.4, q[1] + r, r), cr, r * .3)


def lathe(name, prof, m, n=128, at=(0, 0, 0)):
    pr = np.array(prof); a = np.linspace(0, 2 * np.pi, n + 1)
    x = pr[:, :1] * np.cos(a) + at[0]; y = pr[:, :1] * np.sin(a) + at[1]; z = np.repeat(pr[:, 1:], n + 1, 1) + at[2]
    return grid(name, x[::-1], y[::-1], z[::-1], m)


def plate(r=1.75):
    c = K.mat("plate", (.60, .585, .55), .16, coat=.8, coat_rough=.05)
    n, rr = K.noise_color(c, (.585, .565, .525), (.64, .62, .58), 3, 6)
    lathe("plate", [(0, .05), (r * .62, .05), (r * .70, .065), (r * .78, .12), (r * .97, .20), (r, .205), (r * 1.005, .19), (r * .98, .165), (r * .78, .07), (r * .62, .0), (0, .0)], c, 160)


def basil(at, size, rot, rng, tilt=.25):
    m = bpy.data.materials.get("basil") or K.mat("basil", (.028, .115, .018), .32, coat=.35, coat_rough=.25, sss=.0)
    u, v = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, 21))
    w = np.sin(np.pi * u ** .8) ** .8 * .36
    x, y = u - .5, v * w
    z = .16 * np.abs(v) ** 1.4 * w * 2 - .28 * (u - .45) ** 2 + .018 * np.sin(u * 26 + np.abs(v) * 5) * np.abs(v)
    ca, sa = math.cos(rot), math.sin(rot)
    X, Y = (x * ca - y * sa) * size + at[0], (x * sa + y * ca) * size + at[1]
    o = grid("bl", X, Y, (z + x * tilt * rng.uniform(-1, 1)) * size + at[2] + .03, m)
    s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .008


def lantern(i):
    t = i / 4
    a = math.radians(158 - 136 * t)
    x, y = 2.5 * math.cos(a), .75 + 1.75 * math.sin(a)
    if abs(x) > 1.9: y = min(y, 1.75)
    iron = K.mat("iron", (.012, .012, .012), .4, .6)
    gl = K.mat("lg", (1, 1, 1), .02, trans=1, ior=1.12)
    K.box("lb", (x - .34, y - .34, 0), (x + .34, y + .34, .10), iron, .02); K.box("lt", (x - .34, y - .34, 1.28), (x + .34, y + .34, 1.36), iron, .02)
    for sx in (-1, 1):
        for sy in (-1, 1): K.box("lp", (x + sx * .30 - .02, y + sy * .30 - .02, .1), (x + sx * .30 + .02, y + sy * .30 + .02, 1.28), iron)
    lathe("lr", [(.34, 0), (.12, .2), (.12, .3), (0, .3)], iron, 48, (x, y, 1.36))
    wax = K.mat("wax", (.75, .62, .45), .5, sss=.6, sss_r=(.4, .15, .05), sss_scale=.2, emit=.05, emit_c=(1, .42, .12))
    lathe("cd", [(.17, .1), (.17, .56), (.15, .58), (.05, .55), (0, .55)], wax, 48, (x, y, 0))
    fl = K.mat("flame", (1, .5, .1), 1, emit=26, emit_c=(1, .42, .10))
    lathe("fl", [(0.001, .58), (.028, .63), (.04, .69), (.03, .77), (.014, .86), (.001, .95)], fl, 24, (x, y, 0))
    p = K.point((x, y - .02, .80), 250, (1, .62, .32), .12)
    return p


def pizza(rng):
    n = 620
    r, a = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 2 * np.pi, 1100), indexing="ij")
    wob = 1 + .018 * np.sin(a * 3 + 1) + .014 * np.sin(a * 5 + 2) + .008 * np.sin(a * 9)
    R = r * 1.46 * wob; x, y = R * np.cos(a), R * np.sin(a)
    g, g2 = fbm(x, y, rng, 5, 1.6), fbm(x + 9, y - 4, rng, 5, 4.5)
    ed = r + .012 * g
    rim = np.exp(-(np.abs(ed - .875) / .095) ** 2.6)
    bub = np.zeros_like(x)
    for _ in range(95):                                                         # blisters on the cornicione
        t, q, s = rng.uniform(0, 6.283), rng.uniform(.81, .955), rng.uniform(.03, .105)
        cx, cy = 1.46 * q * math.cos(t), 1.46 * q * math.sin(t)
        d = ((x - cx) ** 2 + (y - cy) ** 2) / s ** 2
        bub = np.maximum(bub, np.sqrt(np.clip(1 - d, 0, 1)) * s * .42)
    z = .045 + .125 * rim * (1 + .30 * g) + bub * sm(.80, .88, ed) + .006 * g2
    z = np.where(r > .85, z * np.clip(1 - ((r - .85) / .15) ** 2, 0, 1) ** .62, z)
    dough = mix((.50, .245, .075), (.70, .42, .17), .5 + .6 * g2)
    char = sm(.30, .95, bub * 17 + .55 * g + .50 * g2 - .08) * sm(.80, .87, ed)
    col = mix(dough, (.33, .13, .04), sm(-.35, .8, g + .5 * g2 + .15 * rim))
    col = mix(col, (.022, .012, .008), char * .95)
    sauce = 1 - sm(.765, .82, ed + .015 * g2)
    sc = mix((.36, .030, .008), (.60, .085, .014), .5 + .5 * g2 + .3 * g)
    col = mix(col, sc, sauce)
    z = z + sauce * (.012 * g2 + .010 * g)
    ro = mix((.62,), (.24,), sauce)[..., 0]
    # molten mozzarella: pools with a raised, browned skin
    ch = np.zeros_like(x)
    for _ in range(15):
        t, q = rng.uniform(0, 6.283), 1.06 * math.sqrt(rng.uniform(.02, 1)); s = rng.uniform(.17, .33)
        cx, cy = q * math.cos(t), q * math.sin(t); th = np.arctan2(y - cy, x - cx)
        rr = s * (1 + .20 * np.sin(th * 3 + t * 5) + .12 * np.sin(th * 5 + t * 9) + .10 * g)
        ch = np.maximum(ch, np.clip(1 - np.hypot(x - cx, y - cy) / rr, 0, 1))
    cm = sm(.0, .13, ch) * sauce
    z = z + cm * (.032 + .022 * np.sqrt(np.clip(ch, 0, 1)) + .006 * g2)
    cc = mix((.80, .62, .36), (.90, .78, .55), .5 + .5 * g2)
    brown = sm(.30, .95, .6 * g + .75 * g2 + .25) * sm(.2, .6, ch)
    cc = mix(cc, (.40, .16, .035), brown * .85)
    edge = cm * (1 - sm(.13, .42, ch)); cc = mix(cc, (.78, .36, .12), edge * .75)
    col = mix(col, cc, cm)
    m = K.mat("pz", rough=.36, vcol="col", coat=.18, coat_rough=.22, sss=.10, sss_r=(.5, .2, .08), sss_scale=.05)
    K.bump(m, 30, .10, .010, 3)
    grid("pizza", x, y, z + .15, m, col)
    # olive oil: little lenses catching the lantern
    oil = K.mat("oil", (.75, .42, .06), .02, trans=.85, ior=1.46)
    for _ in range(46):
        t, q, s = rng.uniform(0, 6.283), 1.05 * math.sqrt(rng.random()), rng.uniform(.015, .05)
        lathe("oil", [(s, 0), (s * .8, s * .16), (s * .4, s * .26), (0, s * .30)], oil, 20, (q * math.cos(t), q * math.sin(t), .232))
    for (bx, by, s, rr) in ((-.15, .1, .52, .5), (.18, -.08, .46, 2.3), (.02, .30, .40, 4.1), (-.72, -.35, .36, 1.2), (.72, .30, .38, 3.4), (.40, -.78, .34, .2), (-.55, .66, .34, 5.2)):
        basil((bx, by, .27), s, rr, rng)


def pasta(rng):
    plate(1.75)
    nd = K.mat("noodle", (.72, .45, .13), .33, coat=.4, coat_rough=.15, sss=.25, sss_r=(.5, .25, .06), sss_scale=.06)
    # tagliatelle: ribbons wound into a nest
    for k in range(120):
        f = k / 120
        cu = bpy.data.curves.new("nd", "CURVE"); cu.dimensions = "3D"; cu.extrude = .043; cu.bevel_depth = .007; cu.bevel_resolution = 1; cu.twist_mode = "MINIMUM"
        sp = cu.splines.new("NURBS"); n = 44; sp.points.add(n - 1); sp.order_u = 4; sp.use_endpoint_u = True
        a0, turns = rng.uniform(0, 6.283), rng.uniform(.8, 1.7); r0 = rng.uniform(.16, .92) * (1.06 - .46 * f)
        ox, oy = rng.normal(0, .10, 2); ph = rng.uniform(0, 6.283, 3); tl = rng.normal(0, .10, 2)
        for i in range(n):
            t = i / (n - 1); a = a0 + turns * 6.283 * t; rr = r0 * (1 + .16 * math.sin(a * 1.7 + ph[0]) + .10 * math.sin(a * 3.1 + ph[1]))
            xx, yy = ox + rr * math.cos(a), oy + rr * math.sin(a)
            dome = max(0, 1 - (rr / 1.22) ** 2)
            zz = .13 + f * .66 * dome ** .65 + .055 * math.sin(a * 2.3 + ph[2]) + tl[0] * xx + tl[1] * yy
            sp.points[i].co = (xx, yy, max(.10, zz), 1); sp.points[i].tilt = 1.1 + .7 * math.sin(a * 1.4 + ph[1])
        cu.materials.append(nd); bpy.context.collection.objects.link(bpy.data.objects.new("nd", cu))
    # ragu: a glossy heap with minced meat in it
    n = 260
    r, a = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 6.2832, 500), indexing="ij")
    ed = 1 + .16 * np.sin(a * 3 + 1) + .12 * np.sin(a * 5 + 4) + .07 * np.sin(a * 8)
    x, y = r * .74 * ed * np.cos(a), r * .74 * ed * np.sin(a)
    g, g2 = fbm(x, y, rng, 5, 3.5), fbm(x, y, rng, 4, 10)
    z = .80 - .33 * r ** 2 + .13 * np.sqrt(np.clip(1 - r ** 2.4, 0, 1)) + .055 * g + .03 * g2 - .05
    c = mix((.15, .022, .008), (.36, .060, .014), .5 + .6 * g2); c = mix(c, (.12, .045, .02), sm(.1, .8, g))
    m = K.mat("ragu", rough=.3, vcol="col", coat=.6, coat_rough=.12); K.bump(m, 30, .35, .015, 6)
    grid("ragu", x, y, z, m, c)
    meat = K.mat("meat", (.13, .045, .022), .45, coat=.5, coat_rough=.2); K.bump(meat, 22, .8, .03, 6)
    for _ in range(120):
        t, q = rng.uniform(0, 6.283), .74 * math.sqrt(rng.random()) * (1.1 if rng.random() < .85 else 1.5); s = rng.uniform(.03, .085)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=(q * math.cos(t), q * math.sin(t), .84 - .36 * (q / .74) ** 2 + rng.uniform(-.02, .03)))
        o = bpy.context.object; o.scale = rng.uniform(.7, 1.3, 3); o.rotation_euler = rng.uniform(0, 6, 3); o.data.materials.append(meat); K.smooth(o, 0)
    par = K.mat("parm", (.86, .72, .44), .5, sss=.2, sss_r=(.4, .3, .1), sss_scale=.05)
    for _ in range(150):
        t, q = rng.uniform(0, 6.283), .95 * math.sqrt(rng.random()); L = rng.uniform(.05, .17)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(q * math.cos(t), q * math.sin(t), .93 - .40 * (q / .74) ** 2 * (1 if q < .74 else .95) + rng.uniform(-.01, .03)))
        o = bpy.context.object; o.scale = (L, .018, .010); o.rotation_euler = (*rng.normal(0, .35, 2), rng.uniform(0, 6)); o.data.materials.append(par)
    basil((.05, .02, .98), .46, .7, rng); basil((.20, .14, .97), .36, 2.6, rng); basil((-.12, .16, .95), .32, 4.4, rng)


def tiramisu(rng):
    plate(1.75)
    # a cut square: sponge / cream / sponge / cream under a drift of cocoa
    cream = K.mat("cream", (.86, .76, .60), .42, sss=.4, sss_r=(.5, .35, .2), sss_scale=.08); K.bump(cream, 14, .25, .02, 5)
    sponge = K.mat("sponge", (.36, .19, .085), .85); K.noise_color(sponge, (.14, .060, .022), (.52, .31, .15), 5, 8); K.bump(sponge, 34, .9, .03, 8)
    a0 = math.radians(24); ca, sa = math.cos(a0), math.sin(a0)
    hx, hy = .86, .66

    def slab(z0, z1, m, wob, bul):
        n = 300; t = np.linspace(0, 2 * np.pi, n + 1); e = 7
        cx = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e) * hx; cy = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e) * hy
        zz = np.linspace(0, 1, 22)[:, None]
        k = 1 + bul * np.sin(np.pi * zz) + wob * fbm(cx[None] * 3 + zz * .6, cy[None] * 3 + zz * 2, np.random.default_rng(int(z0 * 100)), 4, 1.6)
        x, y = cx[None] * k, cy[None] * k; z = z0 + (z1 - z0) * zz + .012 * fbm(cx[None] * 2, cy[None] * 2, np.random.default_rng(3), 3, 2) * np.ones_like(zz)
        grid("sl", x * ca - y * sa, x * sa + y * ca, z, m)
    slab(.055, .23, sponge, .030, .0); slab(.21, .45, cream, .022, .035); slab(.43, .60, sponge, .030, .0); slab(.58, .84, cream, .020, .035)
    n = 420
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    X, Y = u * np.sqrt(1 - v ** 2 / 2 * .16) * hx * .995, v * np.sqrt(1 - u ** 2 / 2 * .16) * hy * .995
    g, g2 = fbm(X, Y, rng, 5, 2.0), fbm(X, Y, rng, 5, 9)
    e = np.maximum(np.abs(u), np.abs(v))
    z = .84 + .035 * g + .012 * g2 - .06 * sm(.86, 1, e) ** 2 + .03 * np.sin(u * 9 + .6 * np.sin(v * 3)) * (1 - sm(.8, 1, e))
    c = mix((.060, .022, .008), (.13, .055, .022), .5 + .6 * g2); c = mix(c, (.72, .60, .44), sm(.62, 1.1, g2 * .8 + g * .3 + .55 * sm(.8, 1, e)))
    m = K.mat("cocoa", rough=.95, vcol="col"); K.bump(m, 90, .6, .01, 6)
    grid("top", X * ca - Y * sa, X * sa + Y * ca, z, m, c)
    dust = K.mat("dust", (.085, .034, .013), .95)
    N = 5200; t = rng.uniform(0, 6.283, N); q = 1.62 * np.sqrt(rng.random(N)); keep = rng.random(N) < np.exp(-((q - .9) / .55) ** 2)
    px = np.c_[q * np.cos(t), q * np.sin(t)][keep]; s = rng.uniform(.004, .013, len(px))[:, None]; o = np.zeros_like(s)
    h = np.interp(np.hypot(*px.T), [0, 1.085, 1.22, 1.36, 1.7], [.052, .052, .067, .122, .20])[:, None]
    K.boxes("du", np.c_[px, h], np.hstack([s, o, o]), np.hstack([o, s, o]), np.hstack([o, o, s * .5]), dust)
    bean = K.mat("bean", (.055, .020, .009), .28, coat=.5)
    for (bx, by, r) in ((-1.05, -.62, .4), (-.86, -.78, 1.7), (.98, -.70, 2.5)):
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=.085, location=(bx + sx * .030 * math.cos(r + 1.57), by + sx * .030 * math.sin(r + 1.57), .13))
            o = bpy.context.object; o.scale = (1.25, .52, .75); o.rotation_euler = (0, 0, r); o.data.materials.append(bean); K.smooth(o, 0)
    basil((.10, .06, .90), .34, .9, rng); basil((.20, .15, .90), .28, 2.7, rng)


def build(dish):
    rng = np.random.default_rng(8)
    s = K.reset(W, H, 40, exposure=1.0)
    s.cycles.sample_clamp_indirect = 3
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.010, .020, .022, 1)
    table(rng)
    if dish == "pizza":
        bd = K.mat("board", rough=.5, vcol="col"); a = np.linspace(0, 1, 60)[:, None]; t = np.linspace(0, 6.2832, 300)[None]
        x, y = a * 1.72 * np.cos(t), a * 1.72 * np.sin(t); g = fbm(x * .4, y * 5, np.random.default_rng(2), 5, 1.2)
        grid("bd", x, y, .14 - .03 * sm(.97, 1, a) * np.ones_like(t), bd, mix((.17, .085, .036), (.32, .17, .075), .5 + .5 * g))
        lathe("bs", [(1.72, .0), (1.72, .11)], K.mat("bdm", (.17, .085, .036), .6), 200)
    {"pizza": pizza, "pasta": pasta, "tiramisu": tiramisu}[dish](rng)
    # a linen napkin's edge and a cool window far behind keep the shadows readable
    K.area((-4.5, -4.5, 5.0), (0, 0, 0), 3.5, 95, (.88, .86, .84))
    K.area((3.0, -5.0, 4.0), (0, 0, 0), 2.5, 70, (1, .86, .70))
    far = K.mat("bokeh", (1, .5, .2), 1, emit=3.5, emit_c=(1, .42, .14))
    for x, z in ((-3.6, 2.2), (-1.9, 2.9), (.3, 2.4), (1.7, 3.1), (3.4, 2.5)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.10, location=(x, 9.5, z)); bpy.context.object.data.materials.append(far)
    K.mesh("bw", [[-20, 14, -3], [20, 14, -3], [20, 14, 14], [-20, 14, 14]], [[0, 1, 2, 3]], K.mat("bw", (.012, .022, .022), .9))
    K.camera((0, -4.55, 3.35), (0, .58, .36), lens=43, fstop=2.0 if dish != "tiramisu" else 2.4, focus=(0, -.55, .35))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        dish, _, ks = arg.partition(":")
        build(dish)
        base = set(bpy.data.objects)
        for i in (ks or "0,1,2,3,4").split(","):
            for o in set(bpy.data.objects) - base:
                bpy.data.objects.remove(o)
            lantern(int(i))
            K.render(f"dish_{dish}_{i}")
