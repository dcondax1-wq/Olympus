"""The garden picture of the Cedar & Co. concept, made here: every leaf is modelled by this file and rendered with Blender (pip install bpy).
Nothing in it is a photograph or somebody else's model, so no rights are needed.   python garden.py out.png [width height samples [path|close]]"""
import math, random, sys
import bpy, bmesh
from mathutils import Euler, Matrix, Vector, noise

out = sys.argv[1]; W, H, S = (int(x) for x in (sys.argv[2:5] or (1600, 1900, 160))); R = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection


def rgb(h): return tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (0, 2, 4)) + (1,)


def leafy(name, a, b, thin=.45, rough=.45):
    """a leaf lets light through; every plant and every leaf is a slightly different green"""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); g = lambda t: n.new(t)
    o, mix, tr, pr, ramp, info, geo, add = g("ShaderNodeOutputMaterial"), g("ShaderNodeMixShader"), g("ShaderNodeBsdfTranslucent"), g("ShaderNodeBsdfPrincipled"), g("ShaderNodeValToRGB"), g("ShaderNodeObjectInfo"), g("ShaderNodeNewGeometry"), g("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = .55; l.new(geo.outputs["Random Per Island"], add.inputs[0]); half = g("ShaderNodeMath"); half.operation = "MULTIPLY"; half.inputs[1].default_value = .45; l.new(info.outputs["Random"], half.inputs[0]); l.new(half.outputs[0], add.inputs[2])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(a), rgb(b); l.new(add.outputs[0], ramp.inputs[0]); pr.inputs["Roughness"].default_value = rough; mix.inputs[0].default_value = thin
    for x in (tr.inputs["Color"], pr.inputs["Base Color"]): l.new(ramp.outputs[0], x)
    l.new(pr.outputs[0], mix.inputs[1]); l.new(tr.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], o.inputs[0]); return m


def solid(name, a, b, scale=6, rough=.8, stretch=(1, 1, 1), bump=.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; pr = n["Principled BSDF"]; tc, mp, ns, ra, bu, inf = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump", "ShaderNodeObjectInfo"))
    mp.inputs["Scale"].default_value = stretch; ns.inputs["Scale"].default_value = scale; ns.inputs["Detail"].default_value = 9; ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = rgb(a), rgb(b); ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .32, .7
    l.new(tc.outputs["Object"], mp.inputs[0]); l.new(inf.outputs["Random"], mp.inputs["Location"]); l.new(mp.outputs[0], ns.inputs["Vector"]); l.new(ns.outputs[0], ra.inputs[0]); l.new(ra.outputs[0], pr.inputs["Base Color"]); l.new(ns.outputs[0], bu.inputs["Height"]); bu.inputs["Strength"].default_value = bump; l.new(bu.outputs[0], pr.inputs["Normal"]); pr.inputs["Roughness"].default_value = rough; return m


class Mesh:
    def __init__(s, *mats): s.v, s.f, s.m, s.mats, s.k = [], [], [], mats, 0
    def quad_strip(s, pts):                                                   # pairs of left / right points
        i = len(s.v)
        for a, b in pts: s.v += [a, b]
        for j in range(len(pts) - 1): s.f.append((i + 2 * j, i + 2 * j + 1, i + 2 * j + 3, i + 2 * j + 2)); s.m.append(s.k)
    def leaf(s, at, way, up, long, wide, fold=.18, droop=.25):
        way = way.normalized(); side = way.cross(up); side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0)); n = side.cross(way); pts = []
        for t in (0, .22, .5, .78, 1): w = wide * math.sin(math.pi * (t * .86 + .06)) ** .8 * .5 if t < 1 else .0008; c = at + way * long * t - n * droop * long * t * t; pts.append((c - side * w + n * fold * w, c + side * w + n * fold * w))
        s.quad_strip(pts)
    def stem(s, a, b, r, r2=None, bend=Vector()):
        r2 = r if r2 is None else r2; d = (b - a).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); i = len(s.v); K = 5; N = 4
        for j in range(N + 1):
            t = j / N; c = a.lerp(b, t) + bend * math.sin(math.pi * t); q = r + (r2 - r) * t
            s.v += [c + x * q * math.cos(6.283 * k / K) + y * q * math.sin(6.283 * k / K) for k in range(K)]
        for j in range(N):
            for k in range(K): s.f.append((i + j * K + k, i + j * K + (k + 1) % K, i + (j + 1) * K + (k + 1) % K, i + (j + 1) * K + k)); s.m.append(s.k)
    def done(s, name, smooth=True):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", s.m); me.polygons.foreach_set("use_smooth", [smooth] * len(s.f)); me.update(); return me


def put(me, at, scale=1.0, turn=None, tilt=.06):
    o = bpy.data.objects.new(me.name, me); o.location = at; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.rotation_euler = Euler((R.uniform(-tilt, tilt), R.uniform(-tilt, tilt), R.uniform(0, 6.283) if turn is None else turn)); col.objects.link(o); return o


def ball(r=1.0):
    z = R.uniform(-1, 1); a = R.uniform(0, 6.283); q = math.sqrt(1 - z * z); return Vector((q * math.cos(a), q * math.sin(a), z)) * r


UP = Vector((0, 0, 1))
G = dict(box=leafy("box", "24401d", "5d7c33"), grass=leafy("grass", "5f7a35", "a9b765", .5), sage=leafy("sage", "55693f", "8ca06a"), hyd=leafy("hyd", "2f5226", "6d8f3d"), fern=leafy("fern", "35602a", "86a848", .55), tree=leafy("tree", "3f6428", "9bb552", .55),
         dark=leafy("dark", "18301c", "3d5a30", .3), white=leafy("white", "efeede", "fdfcf4", .35, .6), lime=leafy("lime", "c9d6a0", "eef0d4", .35, .6), violet=leafy("violet", "5b4c80", "a597c4", .3, .7), rose=leafy("rose", "c98d92", "f0cdc6", .4, .6), seed=leafy("seed", "a89a72", "d8cba4", .5, .7), bark=solid("bark", "3b3129", "7a6a58", 9, stretch=(3, 3, .6)))


def grass(n=150, h=.75, plume=False):
    m = Mesh(G["grass"], G["seed"])
    for _ in range(n):
        a = R.uniform(0, 6.283); out_ = Vector((math.cos(a), math.sin(a), 0)); L = h * R.uniform(.6, 1.1); lean = R.uniform(.1, .75); b = out_ * R.uniform(0, .07); s = Vector((-out_.y, out_.x, 0)); pts = []
        for t in (0, .25, .5, .75, .92, 1): c = b + out_ * lean * L * t ** 2.1 + UP * L * (t - .38 * lean * t ** 3); w = .0042 * (1 - t ** 3) + .0004; pts.append((c - s * w, c + s * w))
        m.quad_strip(pts)
    for _ in range(14 if plume else 0):
        a = R.uniform(0, 6.283); o = Vector((math.cos(a), math.sin(a), 0)); top = o * R.uniform(.12, .42) * h + UP * h * R.uniform(1.25, 1.6); m.k = 1; m.stem(Vector(), top, .0022, .0012, o * .05)
        for _ in range(70): t = R.random(); c = top + (top.normalized() * .26 * h * (t - .3)); m.leaf(c, (ball() * .5 + UP + o * .4), o, .035 * (1.1 - t), .005)
        m.k = 0
    return m.done("grass")


def spikes(n=46, h=.62, flower="violet"):
    m = Mesh(G["sage"], G[flower])
    for _ in range(n):
        a = R.uniform(0, 6.283); o = Vector((math.cos(a), math.sin(a), 0)); L = h * R.uniform(.75, 1.12); b = o * R.uniform(0, .14); top = b + o * L * R.uniform(.08, .42) + UP * L; m.k = 0; m.stem(b, top, .0026, .0016, o * .03); d = (top - b).normalized()
        for _ in range(7): m.leaf(b.lerp(top, R.uniform(.05, .5)), ball() * .8 + UP * .5, UP, .07, .016)
        m.k = 1
        for j in range(52): t = j / 52; c = top - d * .17 * (1 - t); m.leaf(c, ball() + d * .5, d, .02 * (1.15 - t * .7), .013, droop=0)
    return m.done("spikes")


def bush(r=.4, n=1700, size=.045, mat="box", shape=.82):
    m = Mesh(G[mat], G["bark"])
    for _ in range(n): p = ball(); q = p * r * R.uniform(.72, 1.0) * (1 + .12 * noise.noise(p * 2.4)); q.z = q.z * shape + r * shape * .92; m.leaf(q, p * .7 + ball() * .75 + UP * .25, UP, size * R.uniform(.7, 1.2), size * .52)
    m.k = 1
    for _ in range(9 if r > .3 else 0): p = ball(r * .8); p.z = abs(p.z) + r * .5; m.stem(Vector((0, 0, 0)), p, .009, .003)
    return m.done("bush")


def hydrangea(heads=13, petal="white"):
    m = Mesh(G["hyd"], G[petal])
    for i in range(heads):
        a = i * 2.4 + R.uniform(-.3, .3); q = .1 + .36 * math.sqrt(i / heads); top = Vector((math.cos(a) * q, math.sin(a) * q, .66 - q * .5 + R.uniform(-.05, .07))); m.k = 0; m.stem(Vector((math.cos(a), math.sin(a), 0)) * .05, top, .006, .004)
        for _ in range(9): t = R.uniform(.3, .93); c = (top * t); m.leaf(c, ball() * Vector((1, 1, .3)) + UP * .2, UP, R.uniform(.11, .17), .085)
        r = R.uniform(.075, .105); m.k = 1
        for _ in range(430):
            p = ball(); c = top + Vector((p.x, p.y, p.z * .82)) * r * R.uniform(.84, 1.03); x = p.orthogonal().normalized(); y = p.cross(x)
            for k in range(4): g = k * 1.571 + .4; m.leaf(c, x * math.cos(g) + y * math.sin(g) + p * .3, p, .0105, .0115, fold=.3, droop=.15)
    return m.done("hydrangea")


def fern(n=15, h=.55):
    m = Mesh(G["fern"])
    for i in range(n):
        a = i * 6.283 / n + R.uniform(-.2, .2); o = Vector((math.cos(a), math.sin(a), 0)); L = h * R.uniform(.8, 1.15); s = Vector((-o.y, o.x, 0)); f = lambda t: o * L * (.12 + .95 * t) * t + UP * L * (1.25 * t - .85 * t * t)
        for j in range(3, 34): t = j / 34; c = f(t); w = .2 * L * math.sin(math.pi * (t * .9 + .08)) ** .9; d = (f(t + .02) - c).normalized(); [m.leaf(c, k * s + d * .45, UP, w, .022 * L / .5, droop=.3) for k in (-1, 1)]
    return m.done("fern")


def tree(h=3.6, mat="tree", leaves=26, size=.075, fork=5):
    m = Mesh(G["bark"], G[mat])
    def grow(a, d, L, r, deep):
        b = a + d * L; m.k = 0; m.stem(a, b, r, r * .72, ball(L * .05))
        if deep <= 2:
            m.k = 1
            for _ in range(leaves): m.leaf(a.lerp(b, R.uniform(.1, 1)) + ball(.09), ball() + d * .4 - UP * .1, UP, size * R.uniform(.7, 1.2), size * .5)
        if deep:
            for _ in range(3 if deep > 2 else 2): grow(b, (d + ball() * .62 + UP * .1).normalized(), L * R.uniform(.68, .85), r * .64, deep - 1)
    for i in range(3): a = i * 2.1 + .4; grow(Vector((math.cos(a) * .07, math.sin(a) * .07, 0)), Vector((math.cos(a) * .2, math.sin(a) * .2, 1)).normalized(), h * .27, .034 * h / 3.6, fork)
    return m.done("tree")


def slab(rx, ry, th, mat, bumps=.08, n=26):
    bm = bmesh.new(); sd = R.uniform(0, 99); ring = [bm.verts.new((rx * math.cos(6.283 * i / n) * (1 + bumps * noise.noise(Vector((math.cos(6.283 * i / n) * 1.5 + sd, math.sin(6.283 * i / n) * 1.5, 0))) * 2), ry * math.sin(6.283 * i / n) * (1 + bumps * noise.noise(Vector((math.cos(6.283 * i / n) * 1.5, sd + math.sin(6.283 * i / n) * 1.5, 3))) * 2), 0)) for i in range(n)]
    f = bm.faces.new(ring); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, th), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("slab"); bm.to_mesh(me); bm.free(); me.materials.append(mat); return me


def box(at, size, mat, bevel=.004, turn=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); me = bpy.data.meshes.new("box"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("box", me); o.location = at; o.rotation_euler[2] = turn; col.objects.link(o)
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 2
    return o


# ---- the place: a stepping stone path from the camera to a cedar garden room, planting on both sides, trees behind
def path_x(y): return .55 * math.sin((y + .5) * .62) - .1 * y * .3
soil, stone, gravel, cedar = solid("soil", "2c2219", "57452f", 14, .95), solid("stone", "7d776a", "aea592", 5, .75, bump=.18), solid("gravel", "857d6d", "cfc6b0", 60, .9, bump=.9), solid("cedar", "6f4c33", "ab8260", 3.4, .6, (9, 9, .7), .12)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=30, location=(0, 9, 0)); ground = bpy.context.object; ground.data.materials.append(soil)
for v in ground.data.vertices: p = ground.matrix_world @ v.co; d = abs(p.x - path_x(p.y)); v.co.z = .05 * noise.noise(p * .9) + (.1 * min(1, max(0, d - .55)))
strip = Mesh(gravel); strip.quad_strip([(Vector((path_x(y) - .62, y, .055)), Vector((path_x(y) + .62, y, .055))) for y in [i * .2 - 2 for i in range(56)]]); put(strip.done("path"), (0, 0, 0), turn=0, tilt=0)
peb = [slab(.018, .014, .012, m, .2, 8) for m in (stone, gravel, soil)]
for _ in range(3600): y = 9 * R.random() ** 1.6 - 1; put(R.choice(peb), (path_x(y) + R.gauss(0, .3), y, .053), R.uniform(.5, 1.5), tilt=.4)
y = -1.0
while y < 7.6: put(slab(R.uniform(.36, .44), R.uniform(.25, .3), .05, stone), (path_x(y) + R.uniform(-.07, .07), y, .045), turn=R.uniform(-.25, .25), tilt=.015); y += R.uniform(.66, .74)

wall_y = 8.3
for i in range(34): x = -1.35 + i * .142; box((x, wall_y, 1.35), (.134, .04, 2.7), cedar, .006) if not (.05 < x < 1.35) else None
for x in (.02, 1.38): box((x, wall_y - .03, 1.2), (.07, .12, 2.4), cedar)
box((.7, wall_y - .03, 2.42), (1.46, .12, .08), cedar); box((1.0, wall_y - .1, 2.78), (5.3, 1.1, .1), cedar)
for i in range(9): x = .05 + i * .165; box((x, wall_y, 2.58), (.134, .04, .26), cedar)
box((.7, wall_y + .8, .06), (1.5, 1.8, .1), cedar)                              # an open gate: the garden goes on behind it
for z in (.44, .47): box((-1.05, wall_y - .55, z), (1.25, .42 if z > .45 else .3, .035), cedar)
for x in (-1.55, -.55): box((x, wall_y - .55, .24), (.06, .34, .42), cedar)

K = dict(g=[grass() for _ in range(4)], p=[grass(130, .85, True) for _ in range(3)], v=[spikes() for _ in range(4)], r=[spikes(30, .7, "rose") for _ in range(2)], b=[bush() for _ in range(3)], h=[hydrangea() for _ in range(4)], l=[hydrangea(11, "lime") for _ in range(2)], f=[fern() for _ in range(3)], s=[bush(.34, 700, .075, "sage", .7) for _ in range(2)], low=[bush(.16, 420, .026, "fern", .45) for _ in range(3)])
taken = []
def plant(kind, x, y, s=1.0, gap=.2):
    if abs(x - path_x(y)) < .62 + gap * .7 or any((x - a) ** 2 + (y - b) ** 2 < (gap + g) ** 2 * .55 for a, b, g in taken) or y > wall_y - .35 and -1.6 < x < 3.6: return
    taken.append((x, y, gap)); put(R.choice(K[kind]), (x, y, .08), s * R.uniform(.88, 1.14))
for kind, side, y, off, s, gap in [("b", -1, 1.75, .5, 1.0, .36), ("b", 1, 3.0, .45, 1.15, .4), ("b", -1, 4.6, .42, 1.2, .4), ("b", 1, 5.7, .4, .95, .35), ("h", 1, 1.55, .62, 1.05, .4), ("h", 1, 2.15, 1.05, 1.15, .4), ("h", -1, 3.15, .72, 1.1, .4), ("h", -1, 3.6, 1.35, 1.2, .4), ("h", 1, 4.4, .75, 1.15, .4), ("l", 1, 4.9, 1.3, 1.2, .4), ("h", -1, 6.2, .7, 1.1, .4), ("p", -1, 2.5, 1.05, 1.2, .3), ("p", 1, 3.6, 1.35, 1.25, .3), ("p", -1, 5.3, 1.1, 1.2, .3), ("p", 1, 6.4, .8, 1.1, .3)]: plant(kind, path_x(y) + side * (.62 + off), y, s, gap)
for y, side in [(.7, -1), (1.0, -1), (1.25, -1), (.95, 1), (2.5, 1), (2.75, 1), (2.2, -1), (3.9, -1), (4.1, -1), (3.7, 1), (5.2, 1), (5.4, -1), (6.7, 1)]:
    for k in range(5): plant("v", path_x(y) + side * (.92 + .19 * k + R.uniform(-.06, .06)), y + R.uniform(-.18, .18), 1.0, .13)
for _ in range(900): y = R.uniform(.4, 8); side = R.choice((-1, 1)); plant("low", path_x(y) + side * R.uniform(.7, .85), y, 1.0, .1)
for _ in range(2600): y = R.uniform(.5, 11); off = R.uniform(.9, 5.5); plant(R.choices("gvfshrpl", (22, 16, 14, 12, 10, 7, 9, 4))[0], path_x(y) + R.choice((-1, 1)) * off, y, 1.0 + .06 * off, .19)
T = [tree(), tree(3.9)]; far = [tree(5.2, "dark", 30, .12), tree(4.8, "tree", 30, .12)]; put(T[0], (-2.0, 5.9, 0), 1.0); put(T[1], (2.75, 6.6, 0), 1.05)
hedge = [bush(1.1, 5200, .12, "hyd", 1.3) for _ in range(2)]; box((0, 16.5, 5), (44, .1, 13), solid("wood", "1f3320", "55703f", 1.6, .95), 0)   # behind the hedge: woods, never bare sky
for i in range(5): put(R.choice(K["p"] + K["h"]), (.1 + i * .33, wall_y + 1.5 + R.uniform(0, .7), .05), 1.2)
for i in range(22): put(hedge[i % 2], (-11 + i * 1.05, 11.2 + R.uniform(-.3, .3), 0), 1.15)
for i in range(20): put(far[R.random() < .4], (-11 + i * 1.2 + R.uniform(-.4, .4), 13.6 + R.uniform(-1, 1.6), 0), R.uniform(1.0, 1.5))

# ---- light and lens: morning sun from the right, behind the camera
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]; bg.inputs[0].default_value = rgb("e6ecec"); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 6.5; sun.color = (1, .86, .68); sun.angle = math.radians(1.6); so = bpy.data.objects.new("sun", sun); so.rotation_euler = Vector((-.74, .42, -.62)).to_track_quat("-Z", "Y").to_euler(); col.objects.link(so)
fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 90; fill.size = 5; fo = bpy.data.objects.new("fill", fill); fo.location = (-1, -3, 4); fo.rotation_euler = (math.radians(40), 0, 0); col.objects.link(fo)
cam = bpy.data.cameras.new("cam"); cam.lens = 38; cam.sensor_width = 36; cam.sensor_fit = "HORIZONTAL" if W > H else "VERTICAL"; cam.dof.use_dof = True; cam.dof.focus_distance = 3.6; cam.dof.aperture_fstop = 2.4; co = bpy.data.objects.new("cam", cam); co.location = (path_x(-.9) + .02, -1.15, 1.32); co.rotation_euler = (math.radians(82.5), 0, math.radians(-1)); col.objects.link(co); sc.camera = co
if sys.argv[5:] == ["close"]: cam.lens = 62; cam.dof.focus_distance = 1.9; cam.dof.aperture_fstop = 2.8; co.location = (.1, .1, .98); co.rotation_euler = (math.radians(80), 0, math.radians(-36))   # the flowers beside the path
sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = S; c.use_denoising = True; c.max_bounces = 7; c.transmission_bounces = 4; c.transparent_max_bounces = 4; c.sample_clamp_indirect = 6; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .35
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = out; sc.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); print("done", len(bpy.data.objects))
