"""The detailer demo's picture: the front corner of a parked coupe's bonnet under studio strip lights, close enough to read the paint.
`<paint>_after` = corrected and ceramic coated (mirror gloss, round water beads); `<paint>_before` = the same panel with wash swirls, haze and dried spots."""
import sys

import kit as K
import numpy as np

W, H = 960, 1200
PAINT = {"black": (.006, .007, .009), "white": (.52, .54, .56), "red": (.26, .003, .005), "blue": (.006, .026, .105)}


def panel(u, v):
    """bonnet + wings as one skin: x across, y from the nose back to the screen. A raised centre between two creases, the shut lines, the wings swelling outside"""
    x, y = u * 2.6, v * 4.4
    au = np.abs(u)
    z = 1.0 + .30 * v - .10 * v ** 2 - .16 * u ** 2
    crease = .36 - .13 * v
    z = z - .11 / (1 + np.exp(-(au - crease) * 26)) * (.45 + .55 * v)                 # the power bulge
    gap = .70 - .07 * v
    z = z + .17 * np.exp(-((au - .90) / .17) ** 2) - .9 * np.maximum(0, au - .97) ** 1.3   # the wing's crown, then the flank
    z = z - .055 * np.exp(-((au - gap) / .0042) ** 2)                                  # the shut line
    return x, y, z


def build(kind):
    paint, state = kind.split("_")
    old = state == "before"
    rng = np.random.default_rng(5)
    s = K.reset(W, H, 48, exposure=.34 if paint != "white" else -.35)
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.010, .013, .017, 1)
    s.cycles.max_bounces = 9
    m = K.mat("paint", PAINT[paint], .42 if not old else .5, .0 if paint in ("white", "black") else .25, coat=1.0, coat_rough=.012 if not old else .17, spec=.5)
    nt = m.node_tree; b = nt.nodes[m["b"]]
    if old:      # swirls: thousands of fine circular scratches that catch the light around every reflection, plus haze and dried water spots
        tc = nt.nodes.new("ShaderNodeTexCoord")
        import bpy
        size = 2048
        from PIL import Image, ImageDraw, ImageFilter
        im = Image.new("L", (size, size), 128); dr = ImageDraw.Draw(im)
        for _ in range(17000):
            cx, cy = rng.uniform(-200, size + 200, 2); r = rng.uniform(40, 260); a = rng.uniform(0, 360)
            dr.arc((cx - r, cy - r, cx + r, cy + r), a, a + rng.uniform(8, 55), fill=int(rng.uniform(60, 215)), width=1)
        px = np.asarray(im.filter(ImageFilter.GaussianBlur(.5)), np.float32) / 255
        sp = Image.new("L", (size, size), 0); dr = ImageDraw.Draw(sp)
        for _ in range(420):
            cx, cy = rng.uniform(0, size, 2); r = rng.uniform(5, 26)
            dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=int(rng.uniform(90, 230)), width=int(rng.uniform(2, 5)), fill=int(rng.uniform(0, 60)))
        sx = np.asarray(sp.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255

        def tex(arr, name):
            i = bpy.data.images.new(name, size, size, float_buffer=True); i.colorspace_settings.name = "Non-Color"
            i.pixels.foreach_set(np.dstack([arr] * 3 + [np.ones_like(arr)]).ravel().astype(np.float32)); i.pack()
            n = nt.nodes.new("ShaderNodeTexImage"); n.image = i
            nt.links.new(tc.outputs["UV"], n.inputs[0]); return n
        sw, st = tex(px, "sw"), tex(sx, "sp")
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .34; bp.inputs["Distance"].default_value = .004
        nt.links.new(sw.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Coat Normal"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        c = np.array(PAINT[paint]); dull = c * .72 + np.array([.045, .042, .038]) if paint != "white" else c * np.array([.80, .77, .70])
        mx.inputs["A"].default_value = (*dull, 1); mx.inputs["B"].default_value = (.42, .40, .37, 1)
        ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY"; ma.inputs[1].default_value = .55
        nt.links.new(st.outputs[0], ma.inputs[0]); nt.links.new(ma.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        ra = nt.nodes.new("ShaderNodeMath"); ra.operation = "ADD"; ra.inputs[1].default_value = .13
        nt.links.new(ma.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], b.inputs["Coat Roughness"])
    elif paint in ("red", "blue", "black"):   # metal flake under the clear coat
        v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 260
        tc = nt.nodes.new("ShaderNodeTexCoord"); nm = nt.nodes.new("ShaderNodeBump"); nm.inputs["Strength"].default_value = .22; nm.inputs["Distance"].default_value = .002
        nt.links.new(tc.outputs["Object"], v.inputs["Vector"]); nt.links.new(v.outputs["Color"], nm.inputs["Height"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])

    n = 1500
    uu, vv = np.meshgrid(np.linspace(-1.12, 1.12, n), np.linspace(-.42, 1.0, n // 5))
    x, y, z = panel(uu, vv)
    r_ = n // 5
    f = (np.arange((r_ - 1) * n).reshape(r_ - 1, n)[:, :-1, None] + np.array([0, 1, n + 1, n])).reshape(-1, 4)
    o = K.mesh("hood", np.dstack([x, y, z]).reshape(-1, 3), f, m, True)
    uvl = o.data.uv_layers.new(name="UVMap")
    li = np.zeros(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", li)
    uv = np.c_[(uu.ravel() + 1.12) / 2.24, (vv.ravel() + .42) / 1.42][li]
    uvl.data.foreach_set("uv", uv.ravel().astype(np.float32))

    # the windscreen: a curved dark sheet rising behind the bonnet, the cowl's shadow gap and two wipers parked on it
    gl = K.mat("screen", (.004, .006, .008), .03, spec=.6, coat=1)
    a, c = np.meshgrid(np.linspace(-1, 1, 60), np.linspace(0, 1, 30))
    gx = a * (2.42 - .42 * c); gy = 4.62 - .42 * a ** 2 + 2.6 * c; gz = 1.10 + 1.75 * c ** .92 - .10 * a ** 2
    K.mesh("ws", np.dstack([gx, gy, gz]).reshape(-1, 3), (np.arange(29 * 60).reshape(29, 60)[:, :-1, None] + np.array([0, 1, 61, 60])).reshape(-1, 4), gl, True)
    import bpy

    def tube(pts, r, m_):
        cu = bpy.data.curves.new("t", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 8; sp_ = cu.splines.new("NURBS"); sp_.points.add(len(pts) - 1); sp_.use_endpoint_u = True
        for i, q in enumerate(pts): sp_.points[i].co = (*q, 1)
        ob = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(ob); cu.materials.append(m_)
    clean = K.mat("clean", PAINT[paint], .35, .0 if paint in ("white", "black") else .55, coat=1.0, coat_rough=.03 if not old else .2)
    for sx in (-1, 1):                                                          # the screen pillars, then the roof's front edge
        tube([(sx * (2.47 - .42 * c), 4.20 + 2.6 * c, 1.02 + 1.75 * c ** .92) for c in np.linspace(-.0, 1.05, 14)], .17, clean)
    tube([(q * 2.1, 7.30 - .42 * q ** 2, 2.86 - .10 * q ** 2) for q in np.linspace(-1, 1, 14)], .19, clean)
    blk = K.mat("blk", (.010, .011, .012), .5)
    K.box("cowl", (-2.6, 4.30, .7), (2.6, 4.75, 1.09), blk)
    import bpy
    for x0, x1 in ((-1.7, .15), (-.1, 1.75)):
        cu = bpy.data.curves.new("wp", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .022; sp_ = cu.splines.new("POLY"); sp_.points.add(11)
        for i in range(12):
            t = i / 11; xx = x0 + (x1 - x0) * t; aa = xx / 2.3; cc = .05 + .035 * np.sin(t * 3.1)
            sp_.points[i].co = (xx, 4.60 - .42 * aa ** 2 + 2.6 * cc - .02, 1.15 + 1.75 * cc ** .92 - .10 * aa ** 2, 1)
        ob = bpy.data.objects.new("wp", cu); bpy.context.collection.objects.link(ob); cu.materials.append(blk)

    # water: beads that sit up on the coated paint
    if not old:
        import bpy
        w = K.mat("water", (1, 1, 1), 0.0, trans=1.0, ior=1.33)
        pts = []
        tries = 0
        while len(pts) < 1900 and tries < 60000:
            tries += 1
            u, v = rng.uniform(-1.0, 1.0), rng.uniform(-.30, .97)
            dens = .5 + .5 * np.sin(u * 5.3 + 1.2) * np.cos(v * 9 + u * 3)
            if rng.random() > .25 + .75 * dens:
                continue
            r = min(.010 + rng.exponential(.016), .050)
            if abs(abs(u) - (.70 - .07 * v)) < .02:
                continue
            if all((u * 2.6 - q[0]) ** 2 + (v * 4.4 - q[1]) ** 2 > ((r + q[2]) * 1.12) ** 2 for q in pts[-1500:]):
                pts.append((u * 2.6, v * 4.4, r, u, v))
        P = np.array(pts)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1, location=(0, 0, 0))
        sph = bpy.context.object; me = sph.data
        co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        me.calc_loop_triangles(); tr = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tr); tr = tr.reshape(-1, 3)
        bpy.data.objects.remove(sph)
        e = 1e-3; V, F = [], []
        for i, (px_, py_, r, u, v) in enumerate(P):
            p0 = np.array(panel(u, v)); a = np.array(panel(u + e, v)) - p0; c = np.array(panel(u, v + e)) - p0
            nn = np.cross(a, c); nn /= np.linalg.norm(nn); a /= np.linalg.norm(a); c = np.cross(nn, a)
            q = co * r * [rng.uniform(.95, 1.1), rng.uniform(.95, 1.1), .62 if r < .04 else .46]
            V.append(p0 + nn * r * .20 + q[:, :1] * a + q[:, 1:2] * c + q[:, 2:] * nn); F.append(tr + i * len(co))
        bd = K.mesh("beads", np.concatenate(V), np.concatenate(F), w, True); bd.visible_shadow = False   # the light goes through

    # studio: long strip lights over the bonnet, hidden from the camera; they draw the car's lines on the paint
    for xx, pw, col in ((-1.35, 110, (.86, .94, 1)), (.35, 170, (1, 1, 1)), (1.95, 110, (.86, .94, 1))):
        l = K.area((xx, 2.6, 5.8), (xx * .85, 2.4, 1), .20, pw, col, 17); l.visible_camera = False
    l = K.area((-7, 1.0, 2.6), (0, 2, 1.2), 1.0, 200, (.40, .72, 1), 6); l.visible_camera = False
    l = K.area((7, 3.0, 2.8), (0, 2, 1.2), .8, 150, (1, .70, .5), 5); l.visible_camera = False
    l = K.area((-1.0, 12.0, 5.2), (0, 2.5, 1), 9, 90, (.62, .80, 1), 2.2); l.visible_camera = False
    l = K.area((-1.5, 1.0, 9), (0, 1.8, 1), 1.1, 55, (1, 1, 1)); l.visible_camera = False      # one sparkle on every bead
    K.camera((-1.5, -2.15, 3.5), (.12, 2.45, 1.32), lens=40, fstop=1.6, focus=(-.3, 1.2, 1.2))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        build(k)
        K.render("car_" + k)
