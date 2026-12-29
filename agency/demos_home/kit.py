"""Blender helpers for the two home-trade samples (climate, pipes). Free: `pip install bpy`, runs without a screen.
Models and textures: polyhaven.com, CC0 (fetch.py brings them into $PH)."""
import bpy, math, os, random
from mathutils import Vector, noise

PH = os.environ.get("PH", "/tmp/ph")
D = bpy.data


def reset(w, h, spp, look="AgX - Medium High Contrast", exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"; c.samples = spp; c.use_denoising = True
    c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 5; c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 4; c.caustics_reflective = False; c.caustics_refractive = False
    c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.image_settings.file_format = "PNG"
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.world = D.worlds.new("w"); s.world.use_nodes = True
    return s


def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def hdri(name, strength=1.0, rot=0.0, tint=(1, 1, 1), see=None, sat=1.0):
    """World light; `see` = colour the camera sees instead of the picture (or None)."""
    t = bpy.context.scene.world.node_tree; t.nodes.clear()
    N, L = t.nodes.new, t.links.new
    out = N("ShaderNodeOutputWorld"); bg = N("ShaderNodeBackground"); env = N("ShaderNodeTexEnvironment")
    env.image = D.images.load(f"{PH}/h/{name}.hdr"); mp = N("ShaderNodeMapping"); tc = N("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    hs = N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    mx.inputs[7].default_value = (*tint, 1)
    L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0]); L(env.outputs[0], hs.inputs["Color"]); L(hs.outputs[0], mx.inputs[6])
    L(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = strength
    if see:
        # simple vertical gradient for the camera: see = (low, high)
        cam = N("ShaderNodeBackground"); g = N("ShaderNodeSeparateXYZ"); r = N("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = .0; r.color_ramp.elements[0].color = (*see[0], 1)
        r.color_ramp.elements[1].position = .55; r.color_ramp.elements[1].color = (*see[1], 1)
        L(tc.outputs["Generated"], g.inputs[0]); L(g.outputs[2], r.inputs[0]); L(r.outputs[0], cam.inputs[0])
        lp = N("ShaderNodeLightPath"); m = N("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], m.inputs[0]); L(bg.outputs[0], m.inputs[1]); L(cam.outputs[0], m.inputs[2]); L(m.outputs[0], out.inputs[0])
    else:
        L(bg.outputs[0], out.inputs[0])


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, color, rough=.5, metal=0, coat=0, emit=None, power=0, trans=0, alpha=1, bump=0, bscale=30, sss=0):
    m = D.materials.new(name); m.use_nodes = True; b = bsdf(m)
    c = hexc(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Transmission Weight"].default_value = trans; b.inputs["Alpha"].default_value = alpha
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.1, .1, .12)
    if emit: b.inputs["Emission Color"].default_value = (*(hexc(emit) if isinstance(emit, str) else emit), 1); b.inputs["Emission Strength"].default_value = power
    if bump:
        t = m.node_tree; n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bscale; n.inputs["Detail"].default_value = 8
        g = t.nodes.new("ShaderNodeNewGeometry"); t.links.new(g.outputs["Position"], n.inputs["Vector"])
        bp = t.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .03
        t.links.new(n.outputs[0], bp.inputs["Height"]); t.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def tex(name, size=2.0, tint=None, rough=None, rot=(0, 0, 0), bump=.6, sat=1.0, val=1.0, metal=0, coat=0):
    """Poly Haven texture laid on by world position, `size` metres a repeat."""
    m = D.materials.new(name); m.use_nodes = True; b = bsdf(m); t = m.node_tree; N, L = t.nodes.new, t.links.new
    g = N("ShaderNodeNewGeometry"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; mp.inputs["Rotation"].default_value = rot
    L(g.outputs["Position"], mp.inputs[0])
    def im(k, cs):
        p = f"{PH}/t/{name}/{k}.jpg"
        if not os.path.exists(p): return None
        i = N("ShaderNodeTexImage"); i.image = D.images.load(p, check_existing=True); i.image.colorspace_settings.name = cs
        i.projection = "BOX"; i.projection_blend = .15; L(mp.outputs[0], i.inputs[0]); return i
    d = im("diff", "sRGB"); hs = N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    L(d.outputs[0], hs.inputs["Color"]); o = hs.outputs[0]
    if tint:
        mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        mx.inputs[7].default_value = (*(hexc(tint) if isinstance(tint, str) else tint), 1); L(o, mx.inputs[6]); o = mx.outputs[2]
    L(o, b.inputs["Base Color"])
    r = im("rough", "Non-Color")
    if rough is not None: b.inputs["Roughness"].default_value = rough
    elif r: L(r.outputs[0], b.inputs["Roughness"])
    if bump:
        bw = N("ShaderNodeRGBToBW"); L(d.outputs[0], bw.inputs[0])
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .012
        L(bw.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m


def add(o, m=None):
    bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.append(m)
    return o


def mesh(name, v, f, m=None, smooth=False):
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = add(D.objects.new(name, me), m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


def bevel(o, w, seg=2):
    b = o.modifiers.new("b", "BEVEL"); b.width = w; b.segments = seg; b.limit_method = "ANGLE"
    for p in o.data.polygons: p.use_smooth = True
    return o


def box(x0, x1, y0, y1, z0, z1, m, bev=0.0, name="box"):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, v, f, m)
    return bevel(o, bev) if bev else o


def prism(poly, y0, y1, m, bev=0.0, name="prism"):
    """poly = (x, z) points; pulled from y0 (camera side) to y1."""
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    if a < 0: poly = poly[::-1]
    n = len(poly); v = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    o = mesh(name, v, f, m)
    return bevel(o, bev) if bev else o


def cyl(p0, p1, r, m, seg=32, r2=None, smooth=True, name="cyl"):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, location=(p0 + p1) / 2)
    o = bpy.context.object; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o


def ball(c, r, m, scale=(1, 1, 1), sub=4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=c)
    o = bpy.context.object; o.scale = scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def pipe(pts, r, m, bend=.12, res=8):
    """Round pipe through the points with real bends."""
    c = D.curves.new("pipe", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True
    P = [Vector(p) for p in pts]; Q = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, d = P[i - 1], P[i], P[i + 1]; u = (a - b).normalized() * bend; w = (d - b).normalized() * bend
        for k in range(res + 1):
            t = k / res; Q.append((b + u) * (1 - t) ** 2 + 2 * b * t * (1 - t) + (b + w) * t * t)
    Q.append(P[-1])
    s = c.splines.new("POLY"); s.points.add(len(Q) - 1)
    for i, q in enumerate(Q): s.points[i].co = (*q, 1)
    s.use_smooth = True
    return add(D.objects.new("pipe", c), m)


_cache = {}


def model(name, loc, rz=0, s=1.0, pick=None, rot=None, sz=None):
    """Poly Haven model with its foot on `loc`; pick = substring of object names to keep."""
    k = (name, pick)
    if k not in _cache or not _cache[k]:
        old = set(D.objects); bpy.ops.import_scene.gltf(filepath=f"{PH}/m/{name}/{name}.gltf")
        new = [o for o in D.objects if o not in old]; bpy.context.view_layer.update()
        keep = [o for o in new if o.type == "MESH" and (pick is None or pick in o.name)]
        base = [(o.data, o.matrix_world.copy()) for o in keep]
        for o in new: D.objects.remove(o)
        P = [mw @ v.co for d, mw in base for v in list(d.vertices)[::7]]
        c = Vector(((min(p.x for p in P) + max(p.x for p in P)) / 2, (min(p.y for p in P) + max(p.y for p in P)) / 2, min(p.z for p in P)))
        _cache[k] = (base, c)
    base, c = _cache[k]
    e = D.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for d, mw in base:
        o = D.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.parent = e
        m2 = mw.copy(); m2.translation -= c; o.matrix_basis = m2
    e.location = loc; e.rotation_euler = rot or (0, 0, math.radians(rz)); e.scale = (s, s, sz or s)
    return e


def light(kind, loc, power, color="#ffffff", size=.3, to=None, sy=None, spot=None):
    l = D.lights.new("l", kind); l.energy = power; l.color = hexc(color) if isinstance(color, str) else color
    if kind == "AREA":
        l.size = size
        if sy: l.shape = "RECTANGLE"; l.size_y = sy
    elif kind == "SUN": l.angle = math.radians(size)
    else: l.shadow_soft_size = size
    if spot: l.spot_size = math.radians(spot); l.spot_blend = .6
    o = D.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if to is not None: o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def camera(loc, to, lens, shift=(0, 0), fstop=None, focus=None):
    c = D.cameras.new("c"); c.lens = lens; c.sensor_width = 36; c.sensor_fit = "HORIZONTAL"; c.shift_x, c.shift_y = shift; c.clip_end = 500
    o = D.objects.new("c", c); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus
    bpy.context.scene.camera = o
    return o


def cloth(x0, x1, y0, y1, z, m, fn, nx=60, ny=60, thick=.03):
    """A grid whose height is fn(u, v) + noise: covers, rugs, snow."""
    v = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z + fn(i / nx, j / ny)) for j in range(ny + 1) for i in range(nx + 1)]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    o = mesh("cloth", v, f, m, True)
    if thick: s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = thick
    return o


def fbm(x, y, z=0, o=4):
    return noise.fractal(Vector((x, y, z)), 1.0, 2.0, o)


def render(path):
    s = bpy.context.scene; s.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
