"""Shared Blender helpers for the sample-site art (free: `pip install bpy`, runs without a screen).

    python agency/demos_six/art/<scene>.py OUTDIR
"""
import math, os, sys
import bpy
from mathutils import Vector


def reset(w, h, spp=96, transparent=True, exposure=0.0, look="AgX - Base Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.exposure = exposure
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    w_ = bpy.data.worlds.new("w")
    s.world = w_
    return s


def world(color, strength):
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = w.node_tree.nodes.new("ShaderNodeBackground")
        out = w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def mat(name, color, rough=.5, metal=0.0, sss=0.0, coat=0.0, emit=None, power=0.0, noise=0.0, scale=8.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = hexc(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (.35, .22, .15)
        b.inputs["Subsurface Scale"].default_value = .3
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = .08
    if emit:
        b.inputs["Emission Color"].default_value = (*hexc(emit), 1)
        b.inputs["Emission Strength"].default_value = power
    if noise:
        t = m.node_tree
        n = t.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 6
        mix = t.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*[x * (1 - noise) for x in c], 1)
        mix.inputs[7].default_value = (*[min(1, x * (1 + noise)) for x in c], 1)
        t.links.new(n.outputs[0], mix.inputs[0])
        t.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def mesh(name, verts, faces, material=None, smooth=True, bevel=0.0, seg=3, sub=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if material:
        me.materials.append(material)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, seg, "ANGLE", math.radians(35)
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    if sub:
        s = o.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = sub
    return o


def box(name, size, at, material, bevel=.02, rot=(0, 0, 0)):
    x, y, z = (a / 2 for a in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh(name, v, f, material, bevel=bevel)
    o.location, o.rotation_euler = at, rot
    return o


def lathe(name, prof, material, n=96, axis="z", at=(0, 0, 0), bevel=0.0, closed=False, caps=True):
    """prof: [(radius, height)...] turned round the axis; closed = the profile is a loop (a ring)."""
    v, f, m = [], [], len(prof)
    for i in range(n):
        a = 2 * math.pi * i / n
        for r, h in prof:
            p = (r * math.cos(a), r * math.sin(a), h)
            v.append(p if axis == "z" else (p[2], p[0], p[1]))
    for i in range(n):
        j = (i + 1) % n
        for k in range(m if closed else m - 1):
            l = (k + 1) % m
            f.append((i * m + k, j * m + k, j * m + l, i * m + l))
    if not closed and caps:
        f += [tuple(i * m for i in range(n))[::-1], tuple(i * m + m - 1 for i in range(n))]
    o = mesh(name, v, f, material, bevel=bevel)
    if not bevel:
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
        e = o.modifiers.new("e", "EDGE_SPLIT")
        e.split_angle = math.radians(32)
    o.location = at
    return o


def extrude(name, outline, depth, material, axis="x", at=(0, 0, 0), bevel=.01):
    n = len(outline)
    v = [(-depth / 2, a, b) for a, b in outline] + [(depth / 2, a, b) for a, b in outline]
    if axis == "z":
        v = [(a, b, x) for x, a, b in v]
    if axis == "y":
        v = [(a, x, b) for x, a, b in v]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh(name, v, f, material, bevel=bevel)
    o.location = at
    bpy.context.view_layer.update()
    return o


def recalc():
    import bmesh
    for o in bpy.data.objects:
        if o.type == "MESH":
            b = bmesh.new()
            b.from_mesh(o.data)
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            b.to_mesh(o.data)
            b.free()


def cut(o, cutter):
    m = o.modifiers.new("cut", "BOOLEAN")
    m.object, m.operation, m.solver = cutter, "DIFFERENCE", "EXACT"
    cutter.hide_render = True
    if "b" in o.modifiers or "wn" in o.modifiers:                      # cut first, then bevel
        i = o.modifiers.find("cut")
        o.modifiers.move(i, 0)


def area(at, look, size, power, color=(1, 1, 1), shape="DISK"):
    l = bpy.data.lights.new("l", "AREA")
    l.size, l.energy, l.color, l.shape = size, power, color, shape
    o = bpy.data.objects.new("l", l)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(at, power, color, r=.15):
    l = bpy.data.lights.new("p", "POINT")
    l.energy, l.color, l.shadow_soft_size = power, color, r
    o = bpy.data.objects.new("p", l)
    bpy.context.collection.objects.link(o)
    o.location = at
    return o


def camera(at, look, ortho=None, lens=50):
    c = bpy.data.cameras.new("c")
    if ortho:
        c.type, c.ortho_scale = "ORTHO", ortho
    c.lens = lens
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    bpy.context.view_layer.update()
    return o


def project(p):
    """A world point as (x, y) fractions of the picture, y down."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    s = bpy.context.scene
    v = world_to_camera_view(s, s.camera, Vector(p))
    return round(v.x, 4), round(1 - v.y, 4)


def render(path):
    bpy.context.scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)


def outdir():
    d = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(d, exist_ok=True)
    return d


def fast():
    return "--fast" in sys.argv
