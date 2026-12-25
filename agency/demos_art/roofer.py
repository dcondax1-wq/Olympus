"""The roofer demo's house: one camera, one house, two skies. `before` = a storm-worn roof (lifted and missing shingles, a blue tarp, moss,
wet drive); the `after_*` pictures = the new roof in four shingle colours on a clear evening. Every shingle is its own piece of geometry."""
import sys

import kit as K
import numpy as np

W, H = 960, 1152
COLORS = {"charcoal": (.042, .045, .052), "weathered": (.16, .108, .070), "slate": (.060, .100, .150), "terracotta": (.150, .036, .020)}


def slope(name, o, u, v, width, length, m, base, rng, worn, tri=None):
    """rows of laminated shingles laid up a slope. o = the lower left corner at the eave, u along it, v up the slope. tri = rake cut (left, right) per unit"""
    u, v = np.array(u, float), np.array(v, float)
    u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
    n = np.cross(u, v)
    ex, O, EX, EY, EZ, C = .15, [], [], [], [], []
    for r in range(int(length / ex) + 1):
        y = r * ex
        x = -rng.uniform(0, .3)
        while x < width:
            w = rng.uniform(.14, .36)
            a, b = max(x, 0), min(x + w, width)
            x += w
            if b - a < .02:
                continue
            miss = worn and (rng.random() < .035 or any(((a - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < rng.uniform(.6, 1.1) for cx, cy, rx, ry in worn))
            if miss:
                continue
            th = rng.choice([.014, .026]) if not worn else rng.uniform(.012, .03)
            lift = rng.uniform(0, .015) + (rng.uniform(.03, .09) if rng.random() < .10 else 0) if worn else 0
            sk = rng.normal(0, .018) if worn else 0
            d = v * ex * 1.25 + u * sk - n * .012
            O.append(o + u * a + v * (y - .01) + n * (.012 + lift))
            EX.append(u * (b - a - .006))
            EY.append(d - n * lift)
            EZ.append(n * th)
            k = rng.uniform(.72, 1.35) if not worn else rng.uniform(.6, 1.45)
            c = np.array(base) * k
            if worn and rng.random() < .13:
                c = np.array([.06, .085, .028]) * rng.uniform(.6, 1.5)
            C.append(c)
    K.boxes(name, O, EX, EY, EZ, m, np.array(C))
    # the deck under it (bare weathered plywood where shingles are gone)
    K.boxes(name + "d", [o - n * .06], [u * width], [v * length], [n * .062], K.mat("deck", (.20, .13, .075) if worn else (.03, .03, .03), .9))


def build(kind):
    storm = kind == "before"
    rng = np.random.default_rng(11)
    s = K.reset(W, H, 64, exposure=1.05 if storm else .45)
    nt = s.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    L, N = nt.links.new, nt.nodes.new
    tc, mp, no, ramp = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
    sep, gr, mix = N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB"), N("ShaderNodeMix")
    mix.data_type = "RGBA"
    L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], no.inputs["Vector"]); L(no.outputs[0], ramp.inputs[0])
    L(tc.outputs["Generated"], sep.inputs[0]); L(sep.outputs["Z"], gr.inputs[0])
    L(ramp.outputs[0], mix.inputs["Factor"])
    cr, g = ramp.color_ramp, gr.color_ramp
    if storm:
        mp.inputs["Scale"].default_value = (1.3, 1.3, 4.2); no.inputs["Scale"].default_value = 2.1; no.inputs["Detail"].default_value = 9; no.inputs["Distortion"].default_value = .5
        cr.elements[0].position, cr.elements[1].position = .40, .64
        g.elements[0].color, g.elements[1].color = (.21, .26, .29, 1), (.012, .020, .030, 1); g.elements[1].position = .42
        mix.inputs["B"].default_value = (.20, .235, .27, 1)
        bg.inputs[1].default_value = 1.35
    else:
        mp.inputs["Scale"].default_value = (1, 1, 6); no.inputs["Scale"].default_value = 2.0; no.inputs["Detail"].default_value = 8
        cr.elements[0].position, cr.elements[1].position = .52, .86
        g.elements[0].color, g.elements[1].color = (.98, .62, .42, 1), (.075, .20, .47, 1); g.elements[1].position = .46
        e = g.elements.new(.12); e.color = (.60, .62, .70, 1)
        mix.inputs["B"].default_value = (1.0, .74, .60, 1)
        bg.inputs[1].default_value = .8
    L(gr.outputs[0], mix.inputs["A"]); L(mix.outputs["Result"], bg.inputs[0])

    if storm:
        K.area((-14, -16, 16), (0, 0, 3), 14, 1500, (.72, .84, 1))
    else:
        K.sun(36, -38, 4.6, (1, .84, .66), 1.0)

    trim = K.mat("trim", (.80, .80, .77), .45)
    wall = K.mat("wall", (.20, .27, .29) if storm else (.23, .32, .345), .6)
    K.bump(wall, 60, .12, .01, stretch=(1, 1, .15))
    stone = K.mat("stone", rough=.8, vcol="col")
    K.bump(stone, 24, .5, .02)
    dark = K.mat("dark", (.02, .022, .025), .4)
    glass = K.mat("glass", (.02, .03, .04), .04, spec=.9)
    lit = K.mat("lit", (.1, .06, .03), .2, emit=.62 if storm else .5, emit_c=(1, .50, .20), coat=1)
    door = K.mat("door", (.30, .035, .025), .3, coat=.6)
    cedar = K.mat("cedar", (.25, .11, .045), .55)
    K.noise_color(cedar, (.17, .065, .025), (.34, .16, .07), 3, 8, stretch=(14, 14, 1))
    shingle = K.mat("shingle", rough=.62 if storm else .85, vcol="col")
    K.bump(shingle, 160, .5, .006)

    # --- walls: lap siding, board by board (main body x -5..5, y 0..6, eaves at z 3)
    def siding(x0, x1, y, z0, z1, axis="x"):
        zs = np.arange(z0, z1, .17)
        for q in zs:
            h = min(.18, z1 - q)
            if axis == "x":
                K.boxes("b", [[x0, y, q]], [[x1 - x0, 0, 0]], [[0, .03, 0]], [[0, .022, h]], wall)
            else:
                K.boxes("b", [[y, x0, q]], [[-.03, 0, 0]], [[0, x1 - x0, 0]], [[-.022 if y > 0 else .022, 0, h]], wall)
    K.box("core", (-4.97, .03, 0), (4.97, 6, 3.0), wall)
    siding(-5, 5, 0, .55, 3.05)
    pitch = .72
    # main side gables
    for x in (-4.97, 4.97):
        K.mesh("sg", [[x, 0, 3], [x, 6, 3], [x, 3, 3 + 3 * pitch]], [[0, 1, 2]], wall)
    siding(0, 6, 5.0, .55, 3.0, "y")
    # the front gable wing: x -4.4..-.4, comes forward to y -1.9
    gx0, gx1, gy = -4.3, -.5, -1.9
    K.box("wing", (gx0 + .03, gy + .03, 0), (gx1 - .03, 1, 3.0), wall)
    siding(gx0, gx1, gy, .95, 3.0)
    siding(gy, 0, gx1 + .02, .55, 3.0, "y")
    gm, gp = (gx0 + gx1) / 2, .98
    top = 3.0 + (gx1 - gx0) / 2 * gp
    K.mesh("gw", [[gx0, gy + .02, 2.98], [gx1, gy + .02, 2.98], [gm, gy + .02, top]], [[0, 1, 2]], cedar)
    for i in np.arange(gx0 + .1, gx1, .2):                                     # board and batten in the gable
        hh = 3 + ((gx1 - gx0) / 2 - abs(i - gm)) * gp
        if hh > 3.1:
            K.box("bt", (i - .018, gy - .015, 3.0), (i + .018, gy + .03, hh), cedar)
    K.box("belt", (gx0 - .06, gy - .06, 2.92), (gx1 + .06, gy + .05, 3.08), trim, .01)
    # stone skirt
    O, EX, EY, EZ, C = [], [], [], [], []
    def stones(x0, x1, y, z1):
        z = 0
        while z < z1:
            h = rng.uniform(.12, .2); x = x0
            while x < x1:
                w = min(rng.uniform(.2, .5), x1 - x)
                O.append([x, y - rng.uniform(.05, .1), z]); EX.append([w - .012, 0, 0]); EY.append([0, .12, 0]); EZ.append([0, 0, min(h, z1 - z) - .012])
                C.append(np.array([.23, .215, .20]) * rng.uniform(.5, 1.25) * rng.uniform(.93, 1.07, 3)); x += w
            z += h
    stones(gx0 - .02, gx1 + .02, gy, .95); stones(-5, 5, 0, .55)
    for px in (.55, 2.55, 4.75):
        stones(px - .24, px + .24, -1.95, 1.0)
        K.box("pcore", (px - .22, -1.94, 0), (px + .22, -1.5, 1.0), dark)
    sb = K.boxes("st", O, EX, EY, EZ, stone, np.array(C))
    b = sb.modifiers.new("b", "BEVEL"); b.width, b.segments = .012, 2
    # corner boards
    for x in (-5, 4.9): K.box("cb", (x, -.03, 0), (x + .11, .1, 3), trim)
    for x in (gx0 - .01, gx1 - .1): K.box("cb", (x, gy - .035, .95), (x + .11, gy + .1, 3), trim)

    # --- windows
    def window(x0, x1, z0, z1, y, cols=2, rows=2, on=True):
        K.box("wf", (x0 - .1, y - .07, z0 - .1), (x1 + .1, y + .02, z1 + .1), trim, .008)
        K.box("sill", (x0 - .15, y - .13, z0 - .16), (x1 + .15, y, z0 - .09), trim, .008)
        K.box("gl", (x0, y - .075, z0), (x1, y - .06, z1), lit if on else glass)
        if on:                                                                  # curtains
            cur = K.mat("cur", (.75, .55, .38), .9, emit=.3, emit_c=(1, .45, .18))
            for a, c in ((x0, x0 + (x1 - x0) * .16), (x1 - (x1 - x0) * .16, x1)): K.box("cu", (a, y - .08, z0), (c, y - .072, z1), cur)
        for i in range(1, cols): K.box("m", (x0 + (x1 - x0) * i / cols - .02, y - .1, z0), (x0 + (x1 - x0) * i / cols + .02, y - .06, z1), trim)
        for i in range(1, rows): K.box("m", (x0, y - .1, z0 + (z1 - z0) * i / rows - .015), (x1, y - .06, z0 + (z1 - z0) * i / rows + .015), trim)
    window(gm - 1.05, gm + 1.05, 1.15, 2.55, gy - .01, 3, 2)
    window(gm - .32, gm + .32, 3.55, 4.25, gy - .01, 2, 2, on=not storm)
    window(2.95, 4.35, 1.05, 2.4, -.02, 2, 2)
    # door + sidelight
    K.box("df", (.85, -.1, .3), (2.15, .02, 2.62), trim, .01)
    K.box("dr", (.95, -.13, .32), (1.82, -.05, 2.5), door, .01)
    for z in (.5, 1.25): K.box("dp", (1.08, -.145, z), (1.69, -.12, z + .55), door, .02)
    K.box("dg", (1.08, -.142, 1.95), (1.69, -.13, 2.36), lit)
    K.box("sl", (1.9, -.12, .5), (2.07, -.1, 2.5), lit)
    K.box("knob", (1.70, -.19, 1.18), (1.76, -.13, 1.30), K.mat("kn", (.6, .6, .6), .2, 1))
    # porch: floor, steps, posts, beam
    deck = K.mat("deckw", (.24, .22, .20), .4 if storm else .7)
    K.box("pf", (-.5, -2.0, .15), (5.0, 0, .30), deck, .01)
    for i, d in enumerate((.35, .7)): K.box("stp", (.75, -2.0 - d, 0), (2.35, -1.95 - d + .4, .2 - i * .1), deck, .01)
    for px in (.55, 2.55, 4.75):
        K.box("cap", (px - .29, -2.02, 1.0), (px + .29, -1.44, 1.07), trim, .01)
        K.box("post", (px - .13, -1.86, 1.07), (px + .13, -1.6, 2.62), trim, .012)
    K.box("beam", (-.5, -1.9, 2.6), (5.1, -1.56, 2.88), trim, .012)
    K.box("ceil", (-.5, -2.0, 2.86), (5.1, 0, 2.9), cedar)
    K.point((1.6, -1.0, 2.6), 13 if storm else 8, (1, .62, .32), .08)
    lamp = K.mat("lamp", (1, .8, .6), .4, emit=14, emit_c=(1, .62, .3))
    K.box("lan", (2.32, -.2, 1.95), (2.44, -.08, 2.2), lamp, .01)

    # --- roofs
    base = (.125, .118, .108) if storm else COLORS[kind]
    ov = .45
    # main front slope: from the porch edge (y -2.35) up to the ridge at y 3 (a broken-back catslide over the porch keeps one clean plane)
    rz = 3 + 3 * pitch + .25
    ey, ez = -2.4, 2.95
    vx = np.array([0, 3 - ey, rz - ez]); ln = np.linalg.norm(vx)
    dmg = [(8.2, 3.3, .75, .5), (6.5, 4.6, .4, .3), (9.6, 1.5, .5, .28)] if storm else None
    # right of the wing the slope runs to the porch eave; left of it, only down to the wall
    slope("rf", np.array([-5 - ov, ey, ez]), (1, 0, 0), vx, 10 + 2 * ov, ln, shingle, base, rng, dmg)
    slope("rb", np.array([5 + ov, 6 + .4, 2.9]), (-1, 0, 0), (0, -3.4, rz - 2.9), 10 + 2 * ov, np.hypot(3.4, rz - 2.9), shingle, base, rng, None)
    # wing gable: two slopes meeting at the ridge gm
    wy0, wy1 = gy - .42, 2.4
    half = (gx1 - gx0) / 2 + .42
    wt = top + .10
    dn = np.array([half, 0, half * gp]); wl = np.linalg.norm(dn)
    d2 = [(1.2, 1.0, .5, .33)] if storm else None
    slope("wl", np.array([gm - half, wy1, wt - half * gp]), (0, -1, 0), dn, wy1 - wy0, wl, shingle, base, rng, d2)
    slope("wr", np.array([gm + half, wy0, wt - half * gp]), (0, 1, 0), dn * [-1, 1, 1], wy1 - wy0, wl, shingle, base, rng, [(.9, 1.3, .45, .4)] if storm else None)
    # ridge caps
    cap = K.mat("cap", tuple(np.array(base) * .8), .8)
    for i, x in enumerate(np.arange(-5 - ov, 5 + ov, .22)):
        if storm and rng.random() < .15: continue
        K.boxes("rc", [[x, 2.86, rz - .06]], [[.25, 0, 0]], [[0, .15, .10]], [[0, 0, .03]], cap); K.boxes("rc", [[x, 3.0, rz + .04]], [[.25, 0, 0]], [[0, .15, -.10]], [[0, 0, .03]], cap)
    for y in np.arange(wy0, wy1 - .2, .22):
        K.boxes("rc", [[gm - .13, y, wt - .10]], [[.13, 0, .13]], [[0, .25, 0]], [[0, 0, .03]], cap); K.boxes("rc", [[gm, y, wt + .03]], [[.13, 0, -.13]], [[0, .25, 0]], [[0, 0, .03]], cap)
    # fascia + barge boards + gutter
    for sx in (-1, 1):
        a = np.array([gm + sx * half, wy0 - .03, wt - half * gp - .22]); 
        K.boxes("bg", [a], [[-sx * half, 0, half * gp]], [[0, .05, 0]], [[0, 0, .22]], trim)
    K.box("gut", (gx1 + .3, ey - .1, ez - .14), (5 + ov, ey + .03, ez - .02), trim, .02)
    if storm:   # a gutter end hanging loose + the blue tarp
        g2 = K.box("gutl", (-5 - ov, -.55, 2.72), (-4.55, -.42, 2.84), trim, .02)
        tarp = K.mat("tarp", (.02, .13, .42), .28)
        nx, ny = 46, 40
        vv = []
        vu = vx / ln; nn = np.cross([1, 0, 0], vu)
        for j in range(ny):
            for i in range(nx):
                a, b2 = i / (nx - 1), j / (ny - 1)
                q = np.array([1.05 + a * 1.75 + .12 * np.sin(b2 * 3), 0, 0]) + np.array([0, ey, ez]) + vu * (3.0 + b2 * 2.0 + .1 * np.sin(a * 5))
                w = .10 + .035 * np.sin(a * 17 + b2 * 6) * np.sin(b2 * 11) + .025 * np.sin(a * 31 - b2 * 13) + (.12 * max(0, .15 - b2) / .15 * abs(np.sin(a * 9)))
                vv.append(q + nn * w)
        ff = [[j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i] for j in range(ny - 1) for i in range(nx - 1)]
        K.mesh("tarp", vv, ff, tarp, True)
        for c in ((1.0, 3.0), (2.85, 3.1), (1.2, 5.0), (2.9, 4.95)):              # the lumber holding it down
            q = np.array([c[0], ey, ez]) + vu * c[1] + nn * .16
            K.boxes("lb", [q], [[.55, .0, 0]], [vu * .09], [nn * .05], cedar)
    # chimney
    O, EX, EY, EZ, C = [], [], [], [], []
    for k in range(17):
        z = 4.0 + k * .125
        for j in range(4):
            x = 3.35 + j * .24 - (.12 if k % 2 else 0)
            O.append([x, 2.1, z]); EX.append([.228, 0, 0]); EY.append([0, .1, 0]); EZ.append([0, 0, .11]); C.append(np.array([.21, .075, .05]) * rng.uniform(.6, 1.35))
            O.append([4.18, 2.1 + j * .2, z]); EX.append([.1, 0, 0]); EY.append([0, .19, 0]); EZ.append([0, 0, .11]); C.append(np.array([.21, .075, .05]) * rng.uniform(.6, 1.35))
    K.boxes("ch", O, EX, EY, EZ, stone, np.array(C))
    K.box("chc", (3.3, 2.15, 3.8), (4.22, 2.9, 6.12), K.mat("mortar", (.25, .24, .22), .9))
    K.box("chcap", (3.12, 2.0, 6.1), (4.4, 3.0, 6.24), trim, .02)

    # --- ground: lawn, path, drive, planting, trees
    soil = K.mat("lawn", (.05, .085, .025), .95)
    K.noise_color(soil, (.035, .06, .018), (.075, .12, .035), 1.2)
    K.mesh("gnd", [[-60, -60, 0], [60, -60, 0], [60, 90, 0], [-60, 90, 0]], [[0, 1, 2, 3]], soil)
    n = 170000
    gxv = np.c_[rng.uniform(-8.5, 8.5, n), rng.uniform(-11, .5, n), np.zeros(n)]
    keep = ~((np.abs(gxv[:, 0] - (1.55 + .25 * np.sin(gxv[:, 1] * .55))) < .78) | ((gxv[:, 1] > -2.7) & (gxv[:, 0] > -5) & (gxv[:, 0] < 5.2)))
    gxv = gxv[keep]; n = len(gxv)
    ang = rng.uniform(0, 6.28, n); hh = rng.uniform(.05, .13, n)
    d = np.c_[np.cos(ang), np.sin(ang), np.zeros(n)] * .008
    tip = gxv + np.c_[rng.normal(0, .03, n), rng.normal(0, .03, n), hh]
    v = np.stack([gxv - d, gxv + d, tip], 1).reshape(-1, 3)
    gc = np.array([.075, .135, .032] if storm else [.115, .19, .04]) * rng.uniform(.6, 1.4, (n, 1)) * (1 + .25 * np.sin(gxv[:, :1] * 1.7) * np.sin(gxv[:, 1:2] * 1.3))
    K.mesh("grass", v, np.arange(3 * n).reshape(-1, 3), K.mat("gr", rough=.6, vcol="col"), colors=gc)
    pav = K.mat("pav", rough=.18 if storm else .75, vcol="col")
    O, EX, EY, EZ, C = [], [], [], [], []
    for y in np.arange(-12, -2.7, .5):
        cx = 1.55 + .25 * np.sin(y * .55); x = cx - .7
        while x < cx + .66:
            w = min(rng.uniform(.4, .75), cx + .7 - x)
            O.append([x, y, -.02]); EX.append([w - .03, 0, 0]); EY.append([0, .47, 0]); EZ.append([0, 0, .07]); C.append(np.array([.22, .215, .21]) * rng.uniform(.6, 1.2) * (.45 if storm else 1)); x += w
    pb = K.boxes("path", O, EX, EY, EZ, pav, np.array(C)); b = pb.modifiers.new("b", "BEVEL"); b.width, b.segments = .015, 2
    lf = K.mat("lf", rough=.55, vcol="col")
    g0 = (.055, .115, .03) if storm else (.085, .165, .035)
    K.leaves("bush", [[-4.6, -2.7, .42], [-3.7, -2.75, .5], [-2.75, -2.7, .4], [-1.7, -2.75, .5], [-.8, -2.6, .42], [3.1, -2.75, .4], [3.9, -2.8, .5], [4.8, -2.7, .45], [5.7, -2.2, .6]],
             [.5, .55, .48, .55, .46, .45, .52, .5, .7], 26000, .06, lf, rng, .85, g0)
    fl = [[x + rng.normal(0, .05), -3.25 + rng.normal(0, .06), .28] for x in (*np.arange(-4.7, -.6, .42), *np.arange(2.8, 5.4, .42))]
    K.leaves("fl", fl, [.17] * len(fl), 2600, .035, lf, rng, .7, (.42, .40, .44) if storm else (.75, .72, .80), .3)
    bark = K.mat("bark", (.05, .035, .025), .9)
    import bpy
    def tree(x, y, h, r, cnt, base_):
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r * .13, radius2=r * .05, depth=h, location=(x, y, h / 2)); bpy.context.object.data.materials.append(bark)
        cs = [[x + rng.normal(0, r * .45), y + rng.normal(0, r * .45), h + rng.uniform(-.25, .8) * r] for _ in range(16)]
        K.leaves("tr", cs, rng.uniform(.38, .62, 16) * r, cnt, .1 + r * .015, lf, rng, .85, base_)
    tc_ = (.035, .075, .025) if storm else (.07, .135, .03)
    tree(-7.6, 5.0, 4.8, 2.6, 60000, tc_); tree(8.4, 8.5, 5.4, 3.2, 60000, tc_)
    for x in np.arange(-26, 30, 4.4): tree(x + rng.normal(0, 1), 22 + rng.normal(0, 3), rng.uniform(3, 4.6), rng.uniform(2.6, 3.6), 11000, tuple(np.array(tc_) * .8))

    K.camera((5.6, -15.2, 6.9), (.12, 0, 2.75), lens=46)
    s.camera.data.sensor_fit = "HORIZONTAL"


if __name__ == "__main__":
    for k in sys.argv[1:]:
        build(k)
        K.render("roof_" + k)
