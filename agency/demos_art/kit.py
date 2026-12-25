"""Demo-site art kit: small helpers over Blender's bpy (free, offline) for the hand-modelled pictures of agency/demos/.
No photos, no downloaded models: every surface is built here. Run a scene with a Python that has `bpy` (pip install bpy)."""
import math
import os
import random

import bpy
import numpy as np

OUT = os.environ.get("ART_OUT", "/tmp/art")


def reset(w, h, spp, exposure=0.0, look="AgX - Medium High Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    k = float(os.environ.get("ART_SCALE", "1"))
    s.render.engine = "CYCLES"
    s.cycles.samples = int(os.environ.get("ART_SPP", spp))
    s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.max_bounces = 7
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y = int(w * k), int(h * k)
    s.render.image_settings.file_format = "PNG"
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    return s


def render(name):
    s = bpy.context.scene
    s.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


def camera(loc, look, lens=50, fstop=None, focus=None, shift=(0, 0)):
    from mathutils import Vector
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.lens = lens
    c.shift_x, c.shift_y = shift
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(focus or look) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def mat(name, color=(.8, .8, .8), rough=.5, metal=0, vcol=None, **k):
    """Principled material; vcol = a colour attribute multiplied in. k: coat, coat_rough, trans, ior, sss, sss_r, emit, emit_c, spec, sheen"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    I = b.inputs
    I["Base Color"].default_value = (*color[:3], 1)
    I["Roughness"].default_value = rough
    I["Metallic"].default_value = metal
    for key, sock in (("coat", "Coat Weight"), ("coat_rough", "Coat Roughness"), ("trans", "Transmission Weight"), ("ior", "IOR"), ("sss", "Subsurface Weight"),
                      ("sss_scale", "Subsurface Scale"), ("emit", "Emission Strength"), ("spec", "Specular IOR Level"), ("sheen", "Sheen Weight"), ("alpha", "Alpha")):
        if key in k:
            I[sock].default_value = k[key]
    if "emit_c" in k:
        I["Emission Color"].default_value = (*k["emit_c"], 1)
    if "sss_r" in k:
        I["Subsurface Radius"].default_value = k["sss_r"]
    if vcol:
        a = nt.nodes.new("ShaderNodeVertexColor")
        a.layer_name = vcol
        nt.links.new(a.outputs["Color"], I["Base Color"])
    m["b"] = b.name
    return m


def noise_color(m, c1, c2, scale=5, detail=6, coord="Object", stretch=(1, 1, 1), p0=.35, p1=.65):
    nt = m.node_tree
    b = nt.nodes[m["b"]]
    tc, mp, n, r = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = stretch
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c1, 1), (*c2, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = p0, p1
    nt.links.new(tc.outputs[coord], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    return n, r


def bump(m, scale=40, strength=.2, dist=.02, detail=4, stretch=(1, 1, 1), coat=False):
    nt = m.node_tree
    b = nt.nodes[m["b"]]
    tc, mp, n, bp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = stretch
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if coat:
        nt.links.new(bp.outputs[0], b.inputs["Coat Normal"])
    return bp


def mesh(name, verts, faces, m=None, smooth=False, colors=None):
    """verts (n,3), faces (k, 3 or 4) arrays; colors = one rgb per face"""
    verts, faces = np.asarray(verts, np.float32), np.asarray(faces, np.int32)
    me = bpy.data.meshes.new(name)
    k = faces.shape[1]
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
    me.update(calc_edges=True)
    me.validate()
    if colors is not None:
        a = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        c = np.repeat(np.c_[np.asarray(colors, np.float32), np.ones(len(faces), np.float32)], k, axis=0)
        a.data.foreach_set("color", c.ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        me.materials.append(m)
    return o


BOX_F = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])


def boxes(name, origins, ex, ey, ez, m, colors=None):
    """many boxes as one mesh: origin corner + three edge vectors, all (n,3)"""
    o, ex, ey, ez = (np.asarray(a, np.float32).reshape(-1, 3) for a in (origins, ex, ey, ez))
    v = np.stack([o, o + ex, o + ex + ey, o + ey, o + ez, o + ex + ez, o + ex + ey + ez, o + ey + ez], 1).reshape(-1, 3)
    f = (BOX_F[None] + 8 * np.arange(len(o))[:, None, None]).reshape(-1, 4)
    return mesh(name, v, f, m, colors=None if colors is None else np.repeat(colors, 6, 0))


def box(name, lo, hi, m, bevel=0.0):
    lo, hi = np.array(lo, float), np.array(hi, float)
    d = hi - lo
    o = boxes(name, [lo], [[d[0], 0, 0]], [[0, d[1], 0]], [[0, 0, d[2]]], m)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    return o


def smooth(o, levels=2):
    for p in o.data.polygons:
        p.use_smooth = True
    if levels:
        s = o.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = levels
    return o


def leaves(name, centers, radii, n, size, m, rng, squash=.8, base=(.10, .20, .05), var=.5):
    """a leafy mass: n little quads scattered in the outer shell of ellipsoids, each its own green"""
    c, r = np.asarray(centers, float), np.asarray(radii, float)
    i = rng.choice(len(c), n, p=r ** 2 / (r ** 2).sum())
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = c[i] + d * (r[i] * rng.uniform(.72, 1.06, n))[:, None] * [1, 1, squash]
    a = rng.normal(size=(n, 3)) + d * .9
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    t = np.cross(a, rng.normal(size=(n, 3)))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(a, t)
    s = size * rng.uniform(.6, 1.3, n)[:, None]
    v = np.stack([p - t * s, p - b * s * .45, p + t * s, p + b * s * .45], 1).reshape(-1, 3)
    f = np.arange(4 * n).reshape(-1, 4)
    k = rng.uniform(1 - var, 1 + var, (n, 1)) * (0.75 + .5 * np.clip(d[:, 2:3], -.4, 1))
    col = np.clip(np.array(base) * k * rng.uniform(.85, 1.15, (n, 3)), 0, 1)
    return mesh(name, v, f, m, colors=col)


def area(loc, look, size, power, color=(1, 1, 1), size_y=None, spread=None):
    from mathutils import Vector
    l = bpy.data.lights.new("a", "AREA")
    l.energy, l.color, l.size = power, color, size
    if size_y:
        l.shape, l.size_y = "RECTANGLE", size_y
    if spread:
        l.spread = spread
    o = bpy.data.objects.new("a", l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(loc, power, color=(1, .6, .3), r=.05):
    l = bpy.data.lights.new("p", "POINT")
    l.energy, l.color, l.shadow_soft_size = power, color, r
    o = bpy.data.objects.new("p", l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


def sun(elev, azim, power, color=(1, .95, .88), angle=.6):
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.color, l.angle = power, color, math.radians(angle)
    o = bpy.data.objects.new("s", l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
    return o
