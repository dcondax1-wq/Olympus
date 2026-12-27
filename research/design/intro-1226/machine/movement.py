"""The movement: a flight through a watch as large as a cathedral; the bridge that swings home is the summit.
  python movement.py still OUT W H SPP t [t ...]          pictures at the times t (wide when W > H)
  python movement.py film FOLDER W H SPP FPS [part n]     the whole film, stops and goes on"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit')]
import bpy, cy
from mathutils import Vector, Matrix
from relief import relief
TAU = 2 * math.pi; rng = np.random.default_rng(5); A = sys.argv[1:]; W, H, SPP = int(A[2]), int(A[3]), int(A[4]); WIDE = W > H
sc = cy.scene(W, H, spp=SPP, bounces=5, exposure=.25); sc.cycles.adaptive_threshold = .015 if A[0] == 'still' else .03

sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('TH', 4))
# ---------- materials: black, graphite, steel, white, ice blue, one deep blue ----------
def nd(m): return m.node_tree.nodes, m.node_tree.links
def math_(n, l, op, a, b=None, c=None):
    x = n.new('ShaderNodeMath'); x.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): x.inputs[i].default_value = v
        else: l.new(v, x.inputs[i])
    return x.outputs[0]
def noise(n, l, vec, scale, detail=3, rough=.6):
    x = n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; l.new(vec, x.inputs['Vector']); return x.outputs[0]
def comb(n, l, *v):
    x = n.new('ShaderNodeCombineXYZ')
    for i, a in enumerate(v): l.new(a, x.inputs[i]) if not isinstance(a, (int, float)) else setattr(x.inputs[i], 'default_value', a)
    return x.outputs[0]
def bump(n, l, m, h, dist, strength=1.0):
    b = n.new('ShaderNodeBump'); b.inputs['Distance'].default_value = dist; b.inputs['Strength'].default_value = strength; l.new(h, b.inputs['Height']); l.new(b.outputs[0], n['Principled BSDF'].inputs['Normal'])
def worn(n, l, vec, m, lo, hi):                          # roughness never even: handling, oil, dust
    r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .32; r.inputs['From Max'].default_value = .68; r.inputs['To Min'].default_value = lo; r.inputs['To Max'].default_value = hi
    l.new(noise(n, l, vec, 2.3, 6, .7), r.inputs[0]); l.new(r.outputs[0], n['Principled BSDF'].inputs['Roughness'])
def polished(name, rgb, lo=.05, hi=.14):
    m = cy.metal(name, rgb, lo); n, l = nd(m); o = n.new('ShaderNodeTexCoord').outputs['Object']; worn(n, l, o, m, lo, hi); bump(n, l, m, noise(n, l, o, 60, 4, .75), .0012); return m
def snailed(name, rgb, lo, hi, depth=.004, rays=False):  # turned on a lathe: fine rings (or rays) around the object's own axis
    m = cy.metal(name, rgb, lo, aniso=.65); n, l = nd(m); o = n.new('ShaderNodeTexCoord').outputs['Object']; s = n.new('ShaderNodeSeparateXYZ'); l.new(o, s.inputs[0]); x, y = s.outputs[0], s.outputs[1]
    r = math_(n, l, 'SQRT', math_(n, l, 'ADD', math_(n, l, 'MULTIPLY', x, x), math_(n, l, 'MULTIPLY', y, y))); a = math_(n, l, 'ARCTAN2', y, x)
    v = comb(n, l, math_(n, l, 'MULTIPLY', a, 90.) if rays else math_(n, l, 'MULTIPLY', a, .8), math_(n, l, 'MULTIPLY', r, .6 if rays else 70.), 0.); worn(n, l, o, m, lo, hi); bump(n, l, m, noise(n, l, v, 1.0, 4, .7), depth)
    t = n.new('ShaderNodeTangent'); t.direction_type = 'RADIAL'; t.axis = 'Z'; l.new(t.outputs[0], n['Principled BSDF'].inputs['Tangent']); return m
def striped(name, rgb, lo, hi, period=.62, ang=.6):      # Geneva stripes: shallow waves, each with its own fine grain
    m = cy.metal(name, rgb, lo, aniso=.5); n, l = nd(m); o = n.new('ShaderNodeTexCoord').outputs['Object']; mp = n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, ang); l.new(o, mp.inputs[0]); s = n.new('ShaderNodeSeparateXYZ'); l.new(mp.outputs[0], s.inputs[0])
    f = math_(n, l, 'FRACT', math_(n, l, 'DIVIDE', s.outputs[0], period)); w = math_(n, l, 'MULTIPLY', math_(n, l, 'POWER', f, 1.6), .035)
    g = noise(n, l, comb(n, l, math_(n, l, 'MULTIPLY', s.outputs[0], 95.), math_(n, l, 'MULTIPLY', s.outputs[1], 1.6), math_(n, l, 'FLOOR', math_(n, l, 'DIVIDE', s.outputs[0], period))), 1.0, 4, .7)
    worn(n, l, o, m, lo, hi); bump(n, l, m, math_(n, l, 'ADD', w, math_(n, l, 'MULTIPLY', g, .0045)), 1.0); return m
def pearl_image(N=2048, k=6):                             # perlage: overlapping turned spots, a tile that repeats without a seam
    p = '/tmp/m/pearl.npy'
    if os.path.exists(p): Z = np.load(p)
    else:
        r = np.random.default_rng(3); Z = np.zeros((N, N), np.float32); c = N / k; R = c * .72; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
        for j in range(k):
            for i in range(k):
                dx = (xx - (i + .5 * (j % 2)) * c + N / 2) % N - N / 2; dy = (yy - j * c + N / 2) % N - N / 2; d = np.hypot(dx, dy); g = np.interp(d, np.arange(0, R + 3, 1.6), np.convolve(r.random(int((R + 3) / 1.6) + 3), [.25, .5, .25], 'same')[:len(np.arange(0, R + 3, 1.6))])
                Z = np.where(d < R, .55 * g + .25 * (d / R) ** 2, Z)
        np.save(p, Z.astype(np.float32))
    im = bpy.data.images.new('pearl', N, N, float_buffer=True, is_data=True); b = np.ones((N, N, 4), np.float32); b[..., :3] = Z[..., None]; im.pixels.foreach_set(b.ravel()); im.pack(); return im
def pearled(name, rgb, lo, hi, tile=3.0):
    m = cy.metal(name, rgb, lo); n, l = nd(m); o = n.new('ShaderNodeTexCoord').outputs['Object']; mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; l.new(o, mp.inputs[0]); t = n.new('ShaderNodeTexImage'); t.image = pearl_image(); l.new(mp.outputs[0], t.inputs[0]); worn(n, l, o, m, lo, hi); bump(n, l, m, t.outputs[0], .012); return m
STEEL, GRAPH, BLACK, BLUE = (.62, .66, .71), (.20, .215, .235), (.055, .06, .068), (.035, .13, .42)
bright = polished('bright', STEEL); flank = polished('flank', (.42, .45, .49), .12, .24); blued = polished('blued', BLUE, .08, .18)
snail = snailed('snail', GRAPH, .20, .34); snail2 = snailed('snail2', (.36, .385, .41), .18, .30); sunray = snailed('sunray', BLACK, .22, .34, .003, True); stripes = striped('stripes', BLACK, .20, .32); pearl = pearled('pearl', (.13, .14, .155), .22, .34)
sapph = cy.glass('sapphire', (.93, .97, 1.), .0, 1.77); dark = cy.metal('dark', (.03, .032, .036), .4)

# ---------- shapes ----------
def ring(r, n=128, x=0, y=0, a0=0.): a = a0 + np.arange(n) * TAU / n; return np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)
def plate(name, loops, z0, z1, bev, mats, res=1):         # outline with holes -> solid with bevels; mats = top, bevel, side
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = (z1 - z0) / 2 - bev; c.bevel_depth = bev; c.bevel_resolution = res; c.offset = -bev
    for P in loops: s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.points.foreach_set('co', np.concatenate([P, np.zeros((len(P), 1)), np.ones((len(P), 1))], 1).astype(np.float32).ravel()); s.use_cyclic_u = True
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); co[:, 2] += (z0 + z1) / 2; me.vertices.foreach_set('co', co.ravel())
    nr = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', nr); nz = np.abs(nr.reshape(-1, 3)[:, 2]); me.materials.clear(); [me.materials.append(m) for m in mats]
    me.polygons.foreach_set('material_index', np.where(nz > .97, 0, np.where(nz > .12, 1, 2)).astype(np.int32)); me.polygons.foreach_set('use_smooth', nz < .97); me.set_sharp_from_angle(angle=math.radians(38)); me.update()
    return cy._link(bpy.data.objects.new(name, me))
def lathe(name, prof, mat, n=96):                          # prof: (r, z) from the outside in
    p = np.array(prof, float); a = np.arange(n) * TAU / n; k = len(p); v = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:], n, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); j2 = (j + 1) % n
    f = np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4); o = cy.mesh(name, v, f, mat, True); o.data.set_sharp_from_angle(angle=math.radians(35)); return o
def copy(o, loc, rz=0., s=1.): c = o.copy(); sc.collection.objects.link(c); c.location = loc; c.rotation_euler = (0, 0, rz); c.scale = (s, s, s); return c
def teeth(N, m):
    R = m * N / 2; h = [(.30, -1.18), (.262, -1.0), (.245, -.55), (.236, -.1), (.222, .22), (.192, .5), (.150, .73), (.095, .88), (.03, .95)]; q = [(-a, r) for a, r in h] + [(a, r) for a, r in h[::-1]]
    a = np.concatenate([[(k + u) * TAU / N for u, _ in q] for k in range(N)]); r = np.tile([R + m * e for _, e in q], N); return np.stack([r * np.cos(a), r * np.sin(a)], 1)
def windows(k, ri, ro, w, bend=0.):                        # the openings between k spokes, sharp inner corners as cut by hand
    out = []
    for i in range(k):
        a0, a1 = i * TAU / k, (i + 1) * TAU / k; wo, wi = math.asin(min(w * .8 / ro, .9)), math.asin(min(w * 1.25 / ri, .9)); t = np.linspace(0, 1, 9)[1:-1]
        o = np.linspace(a0 + wo, a1 - wo, 40) + bend; n_ = np.linspace(a1 - wi, a0 + wi, 14); P = [(ro * math.cos(a), ro * math.sin(a)) for a in o]
        def side(aa, ab, ra, rb): return [((ra + (rb - ra) * u) * math.cos(aa + (ab - aa) * u ** 1.0), (ra + (rb - ra) * u) * math.sin(aa + (ab - aa) * u)) for u in t]
        P += side(o[-1], n_[0], ro, ri) + [(ri * math.cos(a), ri * math.sin(a)) for a in n_] + side(n_[-1], o[0], ri, ro); out.append(np.array(P))
    return out
turn = []                                                  # (object, angle at 0, speed)
def gear(N, m, th, x, y, z, a0, sp, face):
    R = m * N / 2; loops = [teeth(N, m)]; rim = max(m * 2.1, R * .13)
    if R > .75: loops += windows(int(rng.integers(4, 7)), R * .30, R - m * 1.2 - rim, max(.05, R * .055), rng.choice([0, 0, .28, -.28]))
    o = plate('gear', loops, -th / 2, th / 2, min(.022, m * .16), (face, bright, flank)); o.location = (x, y, z); turn.append((o, a0, sp)); cy.moving.append(o); return o
C_ring = lathe('chaton', [(.30, 0), (.30, .045), (.285, .06), (.20, .06), (.175, .035), (.175, -.02)], bright)
C_jewel = lathe('jewel', [(.175, -.03), (.175, .03), (.16, .055), (.125, .07), (.085, .055), (.055, .02), (.05, -.03), (.175, -.03)], sapph)
C_pivot = lathe('pivot', [(.048, -.4), (.048, .05), (.036, .075), (.012, .085), (0, .085)], bright, 48)
def half(s): a = np.linspace(math.asin(.13), math.pi - math.asin(.13), 40); return np.stack([np.cos(a), s * np.sin(a)], 1) * .25
D_ = [plate('scr', [half(s)[::s]], .02, .11, .016, (snail2, bright, bright)) for s in (1, -1)]; D_.append(lathe('scrb', [(.25, -.02), (.25, .02), (.246, .045), (0, .045)], dark, 64)); D_.append(lathe('sink', [(.36, .004), (.345, .012), (.275, -.02), (.25, -.02)], bright))
DB = [o.copy() for o in D_]
for o in DB: o.data = o.data.copy(); sc.collection.objects.link(o); [o.data.materials.__setitem__(i, blued) for i in range(len(o.data.materials)) if o is not DB[3] and o is not DB[2]]
def jewel(x, y, z, s=1., ring_=True): return [copy(o, (x, y, z), 0, s) for o in ((C_ring, C_jewel, C_pivot) if ring_ else (C_jewel, C_pivot))]
def screw(x, y, z, s=1., blue=False): a = rng.uniform(0, TAU); return [copy(o, (x, y, z), a, s) for o in (DB if blue else D_)]

# ---------- the trains: every level is one tree of wheels that truly mesh ----------
BAL = (0., 4.05); CLEAR = 3.1
def train(z, m, th, faces, first, w0, bounds, sizes, keep, want, tries=1500):
    G = [(*first[:2], first[2], first[3], w0)]                # x, y, N, angle, speed
    for _ in range(tries):
        if len(G) >= want: break
        p = G[rng.integers(len(G))]; N = int(rng.choice(sizes)); d = rng.uniform(0, TAU); D = m * (p[2] + N) / 2; x, y = p[0] + D * math.cos(d), p[1] + D * math.sin(d); R = m * N / 2
        if not (bounds[0] < x < bounds[1] and bounds[2] < y < bounds[3]) or not keep(x, y, R + m): continue
        if any(q is not p and math.hypot(x - q[0], y - q[1]) < R + m * q[2] / 2 + 2.6 * m for q in G): continue
        G.append((x, y, N, d + math.pi - math.pi / N + (d - p[3]) * p[2] / N, -p[4] * p[2] / N))
    for i, (x, y, N, a, sp) in enumerate(G): gear(N, m, th, x, y, z, a, sp, faces[i % len(faces)])
    return G
def nobal(x, y, r): return True
F1 = train(.55, .115, .20, (snail, snail2, snail), (-1.25, -13.2, 34, .1), .55, (-17, 17, -19, 13), (16, 22, 28, 40, 52, 64, 76), nobal, 58)
F2 = train(1.12, .085, .13, (snail2, snail), (1.9, -12.0, 40, .3), -.8, (-15, 15, -18, 12), (14, 18, 26, 44, 60, 72), lambda x, y, r: math.hypot(x - BAL[0], y - BAL[1]) > r + .9 and (abs(x + .15) - r > .55 or y < -30), 40)
F3 = train(3.05, .13, .24, (snail, sunray, snail), (-3.2, -11.0, 44, .2), .42, (-17, 17, -21, 13), (18, 26, 36, 48, 62, 80), lambda x, y, r: math.hypot(x - BAL[0], y - BAL[1]) > r + 4.9 and not (y + r > -4.9 and abs(x) - r < 1.9), 60, 5000)
def axle(G, z, top, r=.075):
    for x, y, N, *_ in G:
        o = lathe('arbor', [(r, -z), (r, -.32), (r * 1.7, -.28), (r * 1.7, -.16), (.17, -.13), (.17, .13), (r * 1.4, .16), (r * 1.4, .28), (r, .31), (r, top - .05), (r * .7, top), (0, top)], bright, 40); o.location = (x, y, z); jewel(x, y, .02)
for G, z, top in ((F1, .55, .42), (F2, 1.12, .40)): axle(G, z, top)
def hits(x, y, G, m, r): return any(math.hypot(x - g[0], y - g[1]) < m * (g[2] / 2 + 1) + r for g in G)
for g in F3:                                              # the ceiling's wheels stand on tall pillars where the floor leaves room, else they hang
    free = not (hits(g[0], g[1], F1, .115, .12) or hits(g[0], g[1], F2, .085, .12)); o = lathe('pillar', [(.10, -3.0 if free else -.55), (.10, -.42), (.16, -.38), (.16, -.24), (.24, -.2), (.24, .2), (.16, .24), (.10, .3), (.10, .62), (.06, .66), (0, .66)], bright, 48); o.location = (g[0], g[1], 3.05)
    if free: jewel(g[0], g[1], .02, 1.25)

MESH = []                                                  # where two floor wheels meet: the first picture stands in front of one
for i, a in enumerate(F1):
    for b_ in F1[i + 1:]:
        d = math.hypot(b_[0] - a[0], b_[1] - a[1])
        if abs(d - .115 * (a[2] + b_[2]) / 2) < 1e-6: k = .115 * a[2] / 2 / d; MESH.append((a[0] + (b_[0] - a[0]) * k, a[1] + (b_[1] - a[1]) * k))
M0 = min(MESH, key=lambda c: math.hypot(c[0], c[1] + 11.8)); print('first contact', M0)

# ---------- plates and bridges ----------
o = cy.mesh('plate', [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], pearl)
taken = [(g[0], g[1]) for g in F1 + F2 + F3]
for _ in range(900):
    x, y = rng.uniform(-14, 14), rng.uniform(-18, 11)
    if len(taken) > 210: break
    if min(math.hypot(x - a, y - b) for a, b in taken) > .85 : taken.append((x, y)); screw(x, y, .025, rng.uniform(.6, 1.0), rng.random() < .3)
def cock(P, z0, z1, mat=stripes, holes=()):
    P = np.array(P, float); Q = []                          # corners rounded by hand
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]; u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); r = min(.45, np.linalg.norm(a - b) * .4, np.linalg.norm(c - b) * .4); t = np.linspace(0, 1, 12)[:, None]; Q.append((1 - t) ** 2 * (b + u * r) + 2 * t * (1 - t) * b + t * t * (b + v * r))
    return plate('cock', [np.concatenate(Q), *[ring(r, 96, x, y) for x, y, r in holes]], z0, z1, .06, (mat, bright, flank), 2)
B = [([(-17, -9.5), (-6.4, -8.3), (-3.6, -9.6), (-2.9, -11.4), (-4.4, -13.4), (-17, -13.0)], (-3.9, -10.9)), ([(17, -6.2), (5.4, -5.6), (2.7, -7.0), (2.5, -8.8), (4.2, -10.2), (17, -9.8)], (3.6, -8.0)), ([(17, 6.4), (8.2, 6.9), (5.6, 8.3), (5.3, 9.9), (7.4, 11.4), (17, 11.6)], (6.5, 9.1)), ([(-17, 3.2), (-9.0, 3.6), (-6.2, 5.0), (-5.9, 6.7), (-7.6, 8.3), (-17, 8.6)], (-7.1, 5.9)), ([(-17, 11), (-6, 10.6), (-1.5, 11.6), (4, 11.2), (6, 12.6), (17, 13), (17, 19), (-17, 19)], (-1.4, 12.6)), ([(-17, -15.2), (-1.4, -14.6), (.3, -15.6), (17, -14.9), (17, -24), (-17, -24)], (-2.4, -16.2))]
for P, (jx, jy) in B:
    cock(P, 3.72, 4.3); P = np.array(P); c = P.mean(0); jewel(jx, jy, 4.3, 1.5); f = c + (np.array([jx, jy]) - c) * .35; screw(*f, 4.3, 1.5, True); screw(*(c + (np.array([jx, jy]) - c) * -.25 + [0, .8]), 4.3, 1.2)

# ---------- the heart: balance and hairspring, right behind the summit ----------
rim = [ring(4.0, 360), ring(3.62, 360)]; bz = 2.35
balance = plate('balance', rim, -.17, .17, .035, (snail2, bright, bright), 2); arms = plate('arms', [np.concatenate([[(3.66 * math.cos(a + s), 3.66 * math.sin(a + s)) for s in (-.035, .035)] + [(.42 * math.cos(a + TAU / 6 + 0), .42 * math.sin(a + TAU / 6 + 0))] for a in np.arange(3) * TAU / 3]), ring(.12, 40)], -.07, .07, .018, (snail2, bright, bright))
hub = lathe('hub', [(.12, -2.3), (.12, -.3), (.34, -.26), (.34, .22), (.2, .26), (.2, .5), (.09, .55), (.09, 1.0), (0, 1.02)], bright, 64); parts = [arms, hub]
for k in range(18):
    a = k * TAU / 18 + .1; s = lathe('timing', [(.0, 0), (.055, 0), (.055, .12), (.12, .13), (.12, .27), (.105, .285), (0, .285)][::-1], bright if k % 3 else blued, 40); s.matrix_world = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((3.98, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'); parts.append(s)
for p in parts: w = p.matrix_world.copy(); p.parent = balance; p.matrix_parent_inverse = Matrix(); p.matrix_basis = w
balance.location = (*BAL, bz); cy.moving.append(balance)
SP, TURNS = 2600, 12.; sg = np.linspace(0, 1, SP); hw, ht = .10, .013
def spring_co(phi):
    r = .40 + sg * 2.75; th = sg * TAU * TURNS + phi * (1 - sg) ** 1.2; r = r * (1 + .012 * phi * np.sin(math.pi * sg)); c, s = np.cos(th), np.sin(th)
    return np.stack([np.stack([(r + a) * c, (r + a) * s, np.full(SP, b)], 1) for a, b in ((-ht, -hw), (ht, -hw), (ht, hw), (-ht, hw))], 1).reshape(-1, 3).astype(np.float32)
i = np.arange(SP - 1)[:, None] * 4; f = np.concatenate([np.stack([i[:, 0] + a, i[:, 0] + b, i[:, 0] + 4 + b, i[:, 0] + 4 + a], 1) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]); spring = cy.mesh('hairspring', spring_co(0), f, polished('spring', (.10, .30, .72), .10, .2), False); spring.location = (*BAL, bz + .42)

# ---------- the summit bridge ----------
x, top, inn, V, Z, U = relief(); ny, nx = Z.shape; T1, T0 = .62, 0.; rows = [np.stack([x, top, np.full(nx, T0)], 1), np.stack([x, top, np.full(nx, T1 - .13)], 1), np.stack([x, inn, np.full(nx, T1)], 1)]
body = np.stack([np.broadcast_to(x, V.shape), V, T1 + Z], -1)[::-1]; v = np.concatenate([np.stack(rows), body]).reshape(-1, 3); R_ = 3 + ny; i, j = np.meshgrid(np.arange(R_ - 1), np.arange(nx - 1), indexing='ij'); f = np.stack([i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1], -1).reshape(-1, 4)
rock = cy.metal('rock', (.105, .115, .13), .2, aniso=.7); n, l = nd(rock); at = n.new('ShaderNodeAttribute'); at.attribute_name = 'grain'; o3 = n.new('ShaderNodeTexCoord').outputs['Object']; worn(n, l, o3, rock, .11, .24)
sy = n.new('ShaderNodeSeparateXYZ'); l.new(o3, sy.inputs[0]); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -4.2; mr.inputs['From Max'].default_value = 3.6; mr.inputs['To Min'].default_value = .012; mr.inputs['To Max'].default_value = .27; mr.interpolation_type = 'SMOOTHSTEP'; l.new(sy.outputs[1], mr.inputs[0]); hs = n.new('ShaderNodeCombineColor'); l.new(math_(n, l, 'MULTIPLY', mr.outputs[0], .92), hs.inputs[0]); l.new(mr.outputs[0], hs.inputs[1]); l.new(math_(n, l, 'MULTIPLY', mr.outputs[0], 1.10), hs.inputs[2]); l.new(hs.outputs[0], n['Principled BSDF'].inputs['Base Color'])
g1 = noise(n, l, comb(n, l, math_(n, l, 'MULTIPLY', at.outputs['Fac'], 85.), math_(n, l, 'MULTIPLY', noise(n, l, o3, .6, 1), 3.), 0.), 1., 4, .7); bump(n, l, rock, g1, .0035)
edge = polished('edge', (.74, .80, .87), .06, .13); n, l = nd(edge); s = n.new('ShaderNodeSeparateXYZ'); l.new(n.new('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); glow_ = n.new('ShaderNodeValue'); run = n.new('ShaderNodeValue'); lit = n.new('ShaderNodeValue')
q = math_(n, l, 'SUBTRACT', math_(n, l, 'ABSOLUTE', s.outputs[0]), run.outputs[0]); head = math_(n, l, 'EXPONENT', math_(n, l, 'MULTIPLY', math_(n, l, 'MULTIPLY', q, q), -9.)); tail = math_(n, l, 'MULTIPLY', math_(n, l, 'LESS_THAN', q, 0.), math_(n, l, 'EXPONENT', math_(n, l, 'MULTIPLY', q, .22)))
em = math_(n, l, 'MULTIPLY', math_(n, l, 'ADD', math_(n, l, 'MULTIPLY', head, 5.), math_(n, l, 'MULTIPLY', tail, .9)), lit.outputs[0]); em = math_(n, l, 'ADD', em, glow_.outputs[0]); nz = n.new('ShaderNodeMapRange'); nz.inputs['From Min'].default_value = .35; nz.inputs['From Max'].default_value = .65; nz.inputs['To Min'].default_value = .25; nz.inputs['To Max'].default_value = 1.5; l.new(noise(n, l, s.outputs[0].node.inputs[0].links[0].from_socket, 1.7, 3, .6), nz.inputs[0]); em = math_(n, l, 'MULTIPLY', em, nz.outputs[0]); b = n['Principled BSDF']; b.inputs['Emission Color'].default_value = (.62, .84, 1., 1); l.new(em, b.inputs['Emission Strength'])
bridge = cy.mesh('summit', v, f, None, False); me = bridge.data; [me.materials.append(m) for m in (rock, edge, flank)]; mi = np.zeros(len(f), np.int32); mi[:nx - 1] = 2; mi[nx - 1:2 * (nx - 1)] = 1; me.polygons.foreach_set('material_index', mi); sm = np.zeros(len(f), bool); sm[:2 * (nx - 1)] = True; me.polygons.foreach_set('use_smooth', sm)
a = me.attributes.new('grain', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate([np.zeros(3 * nx), U[::-1].ravel()]).astype(np.float32)); PIV = Vector((7.2, -11.5, 0)); BZ = 4.42; cy.moving.append(bridge)

# ---------- light ----------
ICE = (.72, .87, 1.); L = {}
L['back'] = cy.strip((-3., 17, 9.5), (0, -2, 1.5), 9, 1.2, 900, ICE)
L['left'] = cy.strip((-13, -2, 8.5), (0, -2, 2), 22, .8, 800, (.86, .94, 1), roll=math.pi / 2)
L['right'] = cy.strip((13, -4, 6.0), (0, -4, 2), 18, .35, 260, (.55, .78, 1), roll=math.pi / 2)
L['key'] = cy.strip((-9.5, 10, 13), (0, 1.5, 5), 10, 1.6, 900, (.9, .96, 1))
L['rimL'] = cy.strip((-13, 11, 5.6), (0, 2, 5), 9, 1.6, 1100, (.86, .94, 1)); L['rimR'] = cy.strip((14, 10, 5.4), (0, 2, 5), 7, 1.0, 750, (.50, .76, 1))
L['top'] = cy.strip((-5, 6, 26), (0, 1, 0), 10, 2.0, 700, (.9, .96, 1), roll=.5)
L['low'] = cy.strip((M0[0] - 1.6, M0[1] + 1.9, 2.3), (*M0, .6), 1.6, .10, 45, ICE)
L['front'] = cy.strip((4.5, .2, 5.6), (-.3, -4.5, .5), 4, .5, 300, ICE)
base = {k: o.data.energy for k, o in L.items()}

# ---------- the clock ----------
cam = cy.camera(lens=26); S = cy.smooth
CP = cy.Path([0, 1.3, 2.6, 3.6, 4.2, 5.2, 6.4, 7.8, 9.0, 10.4], [(M0[0] + .10, M0[1] - .62, .98), (M0[0] * .8, M0[1] - .8, 1.42), (-.05, -9.0, 1.95), (.10, -4.7, 2.35), (.12, -3.4, 7.2), (.05, -2.2, 17.5), (0, -.9, 20.6), (0, -.45, 21.8), (0, -.3, 22.2), (0, -.3, 22.35)])
CT = cy.Path([0, 1.3, 2.6, 3.6, 4.2, 5.2, 6.4, 7.8, 9.0, 10.4], [(M0[0], M0[1], .64), (M0[0] * .5, M0[1] + 1.6, .85), (0, -5.0, 1.25), (0, 1.0, 1.3), (0, 2.2, 1.8), (0, 1.0, 3.0), (0, .8, 4.2), (0, .80, 4.6), (0, .80, 4.6), (0, .80, 4.6)])
FO = cy.Path([0, 1.3, 2.6, 3.6, 4.2, 5.2, 6.4, 10.4], [.72, 2.0, 4.6, 7.0, 7.8, 12.8, 16.1, 17.5]); AP = cy.Path([0, 1.3, 2.6, 3.6, 4.6, 6.4, 10.4], [.011, .022, .035, .04, .05, .05, .05]); RO = cy.Path([0, 2.0, 3.6, 5.2, 10.4], [.20, -.10, .05, 0, 0])
def pose(t):
    for o, a0, sp in turn: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix.Rotation((a0 + sp * t + math.pi) % TAU - math.pi, 3, 'Z').to_quaternion()
    ph = 1.15 * math.sin(TAU * t / 2.6 + .4); balance.rotation_mode = 'QUATERNION'; balance.rotation_quaternion = Matrix.Rotation(ph, 3, 'Z').to_quaternion(); spring.data.vertices.foreach_set('co', spring_co(ph).ravel()); spring.data.update()
    k = S(3.65, 5.62, t); ang = -1.3 * (1 - k); lift = 1.3 * (1 - S(5.6, 6.8, t)) + .35 * (1 - S(7.45, 7.82, t)); bridge.rotation_mode = 'QUATERNION'; M = Matrix.Translation(PIV) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-PIV); bridge.rotation_quaternion = M.to_quaternion(); bridge.location = M.to_translation() + Vector((0, 0, BZ + lift)); bridge.hide_render = t < 3.7
    lit.outputs[0].default_value = 0; run.outputs[0].default_value = -.6 + 9.5 * S(7.5, 9.4, t) ** .8; lit.outputs[0].default_value = S(7.70, 7.9, t) * (1 - .25 * S(8.8, 10.2, t))
    glow_.outputs[0].default_value = .0 + .32 * S(4.2, 5.0, t) * (1 - S(5.7, 6.8, t))
    p, a = Vector(CP(t)), Vector(CT(t)); cam.data.lens = 26; cy.aim(cam, p, a, RO(t), focus=FO(t)); up = S(3.8, 5.1, t)
    cam.data.dof.aperture_fstop = cam.data.lens * 1e-3 / (2 * AP(t))
    if WIDE: cam.data.shift_x = -.16 * up * W / H; cam.data.shift_y = -.03 * up
    fade = S(-.1, .9, t); E = dict(back=.75 - .35 * up, front=S(1.9, 3.2, t) * (1 - S(4.0, 4.8, t)), left=.8 - .2 * up, right=1 - .4 * up, key=.1 + .9 * up, top=.1 + .35 * up, rimL=S(4.0, 5.0, t), rimR=S(4.0, 5.0, t), low=1 - S(1.2, 3., t))
    for key, e in E.items(): L[key].data.energy = base[key] * max(e * (fade if key != 'low' else S(0, .5, t) * .8 + .2), 0)
if os.environ.get('CROP'): sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = map(float, os.environ['CROP'].split(','))
if __name__ == '__main__':
    if A[0] == 'still':
        for t in map(float, A[5:]): print(t, round(cy.shoot(pose, t, f'{A[1]}{t:05.2f}.png', .35, 24), 1), 's', flush=True)
    else: cy.film(pose, 0, 10.2, int(A[5]), A[1], (int(A[6]), int(A[7])) if len(A) > 6 else (0, 1), .35)
