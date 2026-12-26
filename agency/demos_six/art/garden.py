"""Landscaping: one small front garden, the same camera, four times of year."""
import json, math, random
from bl import *

out = outdir()
W, H = (600, 480) if fast() else (1300, 1040)
SEASONS = ["spring", "summer", "autumn", "winter"]
LOOK = {
    "spring": dict(grass="#6f9a4a", grass2="#8db35a", leaf=("#e79ab4", "#f3bfd0", "#dd7f9f"), shrub=("#7fa457", "#94b568"), flower=("#d9477c", "#8a5bd0", "#f4f0ff"), soil="#4a372c", sun=(1, .95, .90), sky=(.72, .85, 1), key=1500, dens=1.0, fl=1.0),
    "summer": dict(grass="#3f7a35", grass2="#54923f", leaf=("#3a7434", "#4f8d3e", "#2f632f"), shrub=("#2f6a3a", "#447c42"), flower=("#e23d4c", "#f07a93", "#ffffff"), soil="#40301f", sun=(1, .97, .92), sky=(.62, .82, 1), key=1900, dens=1.15, fl=1.3),
    "autumn": dict(grass="#7d8443", grass2="#8f8f4c", leaf=("#c4401f", "#dd6428", "#a52c1c"), shrub=("#8a4a2c", "#6d7a3c"), flower=("#a8327a", "#c65a2e", "#8d2c4f"), soil="#3f2c20", sun=(1, .82, .68), sky=(.80, .84, .95), key=1500, dens=.8, fl=.55),
    "winter": dict(grass="#dfe8ef", grass2="#eef4f8", leaf=None, shrub=("#4d6b57", "#5c7a66"), flower=None, soil="#dbe4ec", sun=(.92, .95, 1), sky=(.70, .82, 1), key=1100, dens=0, fl=0),
}

def blob(name, r, material, seed, sub=3, rough=.12):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r)
    o = bpy.context.object
    rn = random.Random(seed)
    p = [Vector((rn.uniform(-1, 1), rn.uniform(-1, 1), rn.uniform(-1, 1))).normalized() for _ in range(18)]
    for v in o.data.vertices:
        n = v.co.normalized()
        v.co *= 1 + rough * sum(max(0, n.dot(q)) ** 10 for q in p)
    o.data.materials.append(material)
    for f in o.data.polygons:
        f.use_smooth = True
    return o

def leaves(name, centers, n, size, mats, seed):
    """Thousands of small leaves as one mesh: scattered on and inside a set of balls (x, y, z, r)."""
    rn = random.Random(seed)
    tot = sum(c[3] ** 2 for c in centers)
    v, f, mi = [], [], []
    for cx, cy, cz, r in centers:
        for _ in range(int(n * r * r / tot)):
            d = Vector((rn.gauss(0, 1), rn.gauss(0, 1), rn.gauss(0, 1))).normalized()
            p = Vector((cx, cy, cz)) + d * r * (rn.uniform(.55, 1.06)) 
            t = (d + Vector((rn.gauss(0, .7), rn.gauss(0, .7), rn.gauss(0, .7)))).normalized()
            a = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
            b = t.cross(a)
            s = size * rn.uniform(.7, 1.3)
            i = len(v)
            v += [p - a * s, p - b * s * .55, p + a * s, p + b * s * .55]
            f.append((i, i + 1, i + 2, i + 3))
            mi.append(rn.randrange(len(mats)))
    o = mesh(name, v, f, None, smooth=False)
    for m in mats:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", mi[:len(o.data.polygons)])
    return o

def branch(v, f, a, b, r0, r1, k=7):
    d = (b - a).normalized()
    x = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized()
    y = d.cross(x)
    i = len(v)
    for p, r in ((a, r0), (b, r1)):
        v += [p + (x * math.cos(2 * math.pi * j / k) + y * math.sin(2 * math.pi * j / k)) * r for j in range(k)]
    f += [(i + j, i + (j + 1) % k, i + k + (j + 1) % k, i + k + j) for j in range(k)]

def tree(at, h, seed, bark):
    rn = random.Random(seed)
    v, f, tips = [], [], []
    def grow(p, d, L, r, lvl):
        q = p + d * L
        branch(v, f, p, q, r, r * .72)
        if lvl == 0:
            tips.append(q)
            return
        for _ in range(3 if lvl > 1 else 2 + (rn.random() < .5)):
            e = (d + Vector((rn.gauss(0, .55), rn.gauss(0, .55), rn.uniform(-.05, .4)))).normalized()
            grow(q, e, L * rn.uniform(.62, .82), r * .66, lvl - 1)
    grow(Vector(at), Vector((rn.uniform(-.06, .06), rn.uniform(-.06, .06), 1)).normalized(), h * .36, h * .032, 5)
    mesh("tree", v, f, bark)
    return tips

def lawn_h(x, y):
    return .05 * math.sin(x * 1.1 + .6) * math.cos(y * .9)

def path_x(y):
    return .55 * math.sin(y * .62 + .3) + .1

def build(name):
    L = LOOK[name]
    snow = name == "winter"
    reset(W, H, 40 if fast() else 120, transparent=True)
    s = bpy.context.scene
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .55 if not snow else .25
    world(L["sky"], .62)
    soil = mat("soil", L["soil"], .95, noise=.35, scale=9)
    earth = mat("earth", "#6b4c39", .95, noise=.3, scale=5)
    grass = mat("grass", L["grass"], .9, noise=.22, scale=4)
    blade = [mat("bl", L["grass"], .7), mat("bl2", L["grass2"], .7)]
    stone = mat("stone", "#aab2b5" if not snow else "#c3ccd3", .8, noise=.16, scale=6)
    bark = mat("bark", "#54433b", .9, noise=.3, scale=12)
    wood = mat("wood", "#8c5f48", .6, noise=.2, scale=6)
    slat = mat("slat", "#2c3a3a", .7)
    white = mat("snow", "#f4f8fc", .7, sss=.2)
    # the plot: a cut block of ground, lawn on top
    n = 60
    v, f = [], []
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = -4 + 8 * i / n, -3 + 6 * j / n
            v.append((x, y, lawn_h(x, y)))
    for i in range(n):
        for j in range(n):
            f.append((i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1))
    mesh("lawn", v, f, grass)
    box("block", (8, 6, .62), (0, 0, -.375), earth, .03)
    rn = random.Random(5)
    # beds left-back and right
    beds = [(-2.35, 1.35, 1.55, 1.15), (2.55, .55, 1.15, 1.9), (-2.7, -1.9, .95, .72)]
    for i, (x, y, a, b) in enumerate(beds):
        o = blob("bed", 1, soil, i, 4, .05)
        o.scale, o.location = (a, b, .14), (x, y, .02)
    inbed = lambda x, y: any(((x - a) / c) ** 2 + ((y - b) / d) ** 2 < 1.02 for a, b, c, d in beds)
    onpath = lambda x, y: abs(x - path_x(y)) < .5
    # stepping stones
    for k in range(9):
        y = -2.75 + k * .62
        o = blob("stone", .5, stone, 40 + k, 4, .07)
        o.scale, o.location, o.rotation_euler = (.92, .5, .09), (path_x(y), y, .055 + lawn_h(path_x(y), y)), (0, 0, rn.uniform(-.2, .2))
        if snow:
            o = blob("cap", .47, white, 40 + k, 3, .06); o.scale, o.location = (.9, .48, .07), (path_x(y), y, .10)
    # grass blades
    v, f, mi = [], [], []
    N = (9000 if fast() else 46000) if not snow else 2500
    for _ in range(N):
        x, y = rn.uniform(-3.98, 3.98), rn.uniform(-2.98, 2.98)
        if inbed(x, y) or onpath(x, y):
            continue
        z, a, h = lawn_h(x, y), rn.uniform(0, 6.28), rn.uniform(.06, .13)
        w = .012
        dx, dy = math.cos(a) * w, math.sin(a) * w
        i = len(v)
        v += [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + rn.gauss(0, .03), y + rn.gauss(0, .03), z + h)]
        f.append((i, i + 1, i + 2)); mi.append(rn.randrange(2))
    o = mesh("blades", v, f, None, smooth=False)
    for m in blade:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", mi[:len(o.data.polygons)])
    # fence at the back, bench
    for i in range(27):
        box("sl", (.24, .05, 1.35), (-3.86 + i * .297, 2.88, .70), slat, .008)
    for z in (.4, 1.1):
        box("rl", (7.9, .05, .09), (0, 2.93, z), slat, .005)
    if snow:
        box("fs", (7.95, .12, .07), (0, 2.89, 1.41), white, .03)
    for i in range(3):
        box("bn", (1.5, .14, .05), (2.35, -1.95 + i * .17, .47), wood, .01)
    for i in range(2):
        box("bk", (1.5, .04, .13), (2.35, -1.50, .68 + i * .18), wood, .01)
    for x in (1.72, 2.98):
        box("bl", (.06, .46, .46), (x, -1.77, .23), slat, .01)
        box("bl", (.06, .05, .95), (x, -1.53, .47), slat, .01)
    if snow:
        box("bs", (1.5, .5, .08), (2.35, -1.78, .53), white, .035)
    # trees
    for at, h, sd in (((-2.3, 1.45, .05), 3.6, 11), ((2.75, 1.7, .05), 2.6, 23)):
        tips = tree(at, h, sd, bark)
        if L["leaf"]:
            cs = [(p.x, p.y, p.z, h * .13) for p in tips]
            leaves("lv", cs, int((7000 if fast() else 26000) * L["dens"]), .042, [mat("lf", c, .6, sss=.15) for c in L["leaf"]], sd)
            # what has already come down
            if name in ("spring", "autumn"):
                v, f = [], []
                for _ in range(900 if name == "autumn" else 420):
                    x, y = at[0] + rn.gauss(0, 1.15), at[1] - .3 + rn.gauss(0, 1.0)
                    if abs(x) > 3.95 or abs(y) > 2.95: continue
                    z = lawn_h(x, y) + (.17 if inbed(x, y) else .1); a = rn.uniform(0, 6.28); q = .045
                    i = len(v); c, t = math.cos(a) * q, math.sin(a) * q
                    v += [(x - c, y - t, z), (x + t * .6, y - c * .6, z + .012), (x + c, y + t, z + .02), (x - t * .6, y + c * .6, z)]
                    f.append((i, i + 1, i + 2, i + 3))
                mesh("fallen", v, f, mat("fl", L["leaf"][0], .7), smooth=False)
        elif snow:
            cs = [(p.x, p.y, p.z + .02, .06) for p in tips]
            leaves("sn", cs, 5200, .03, [white], sd)
    # shrubs (evergreen balls), grasses, flowers in the beds
    sh = [mat("sh", c, .75) for c in L["shrub"]]
    balls = [(-3.3, 1.0, .42), (-1.45, 2.05, .36), (-1.35, .95, .30), (2.1, 1.9, .36), (3.3, .9, .40), (2.2, -.55, .30), (-3.1, -1.75, .32)]
    for i, (x, y, r) in enumerate(balls):
        blob("core", r * .86, sh[0], i, 3).location = (x, y, r * .8 + .08)
        leaves("shl", [(x, y, r * .8 + .08, r)], 1600 if fast() else 5200, .026, sh, 70 + i)
        if snow:
            o = blob("cap", r * .86, white, i, 4, .1); o.scale, o.location = (1, 1, .45), (x, y, r * 1.35 + .08)
    gr = mat("gr", {"spring": "#9dbb6a", "summer": "#7fa050", "autumn": "#c07a52", "winter": "#b99e8c"}[name], .7)
    v, f = [], []
    for x, y in ((-2.7, .55), (-1.9, .5), (2.9, -.2), (3.15, -.85), (1.75, .95), (-2.3, -1.8), (-3.25, 1.95)):
        for _ in range(170):
            a, h, l = rn.uniform(0, 6.28), rn.uniform(.45, .85), rn.uniform(.1, .42)
            p0 = Vector((x + rn.gauss(0, .05), y + rn.gauss(0, .05), .08))
            pr = None
            for k in range(6):
                t = k / 5
                q = p0 + Vector((math.cos(a) * l * t * t, math.sin(a) * l * t * t, h * (t - .28 * t * t)))
                w = Vector((-math.sin(a), math.cos(a), 0)) * .008 * (1 - t * .9)
                i = len(v); v += [q - w, q + w]
                if pr is not None:
                    f.append((pr, pr + 1, i + 1, i))
                pr = i
    mesh("grasses", v, f, gr)
    if L["flower"]:
        for c_i, c in enumerate(L["flower"]):
            pet = mat("pt", c, .55, sss=.2)
            v, f = [], []
            sv, sf = [], []
            for _ in range(int(150 * L["fl"])):
                a, b, cc, d = beds[rn.randrange(3)]
                t, r = rn.uniform(0, 6.28), math.sqrt(rn.uniform(.05, .85))
                x, y = a + cc * r * math.cos(t), b + d * r * math.sin(t)
                h = rn.uniform(.24, .46)
                branch(sv, sf, Vector((x, y, .08)), Vector((x, y, h)), .007, .005, 4)
                q = rn.uniform(.045, .075); nn = 6
                i = len(v); v.append((x, y, h + .012))
                for k in range(nn * 2):
                    rr = q if k % 2 == 0 else q * .5; aa = math.pi * k / nn
                    v.append((x + rr * math.cos(aa), y + rr * math.sin(aa), h + (.035 if k % 2 == 0 else 0)))
                f += [(i, i + 1 + k, i + 1 + (k + 1) % (nn * 2)) for k in range(nn * 2)]
            mesh("petals", v, f, pet, smooth=False)
            mesh("stems", sv, sf, sh[1])
    camera((-9.5, -15.5, 11.2), (0, .1, .75), ortho=10.6)
    area((-9, -4, 12), (0, 0, 0), 2.4, L["key"], L["sun"])
    area((9, -8, 6), (0, 0, 0), 6, L["key"] * .16, L["sky"])
    render(f"{out}/garden_{name}.png")

pick = [a for a in sys.argv[2:] if a in SEASONS] or SEASONS
for q in pick:
    build(q)
json.dump({"path": [project((path_x(-2.75 + k * .62), -2.75 + k * .62, .1)) for k in range(9)], "bench": project((2.35, -1.7, .5)), "tree": project((-2.3, 1.45, 2.4)), "fence": project((0.6, 2.88, 1.2)), "bed": project((2.55, .3, .4)), "lawn": project((-.9, -.6, .1))}, open(f"{out}/garden.json", "w"))
