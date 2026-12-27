"""Twenty seconds that sell the agency, without a word: a dark street of shops; one site after another flies to its shop and the light goes on;
then a phone on a counter rings.   python film20.py still T,T out%.png W H SPP | film FOLDER W H SPP FPS part of     (PAGES = folder made by pages.py)"""
import sys, os, math, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cy, set as S, post
from mathutils import Matrix, Quaternion, Vector
DUR, CUT = 20.0, 15.0; ss = cy.smooth; PG = os.environ.get('PAGES', 'pages')
def near():                                             # four more buildings close to the camera (as in tools/films/intros/street_wide.py)
    out = []
    for s, z, w, fl, r in ((-1, 9.7, 3.0, 2, .31), (-1, 3.4, 3.2, 1, .77), (1, 15.6, 3.1, 1, .55), (1, 8.9, 3.3, 2, .13)):
        th = math.atan(S.slope(z)); ex, ez = S.mid(z) + s * math.cos(th) * (S.HALF + 2.6), z - s * math.sin(th) * (S.HALF + 2.6); q = th - s * S.TWIST * .5 if hasattr(S, 'TWIST') else th - s * .21; nx, nz = -s * math.cos(q), s * math.sin(q); out.append([ex - nx * 4, S.HILL * z * z, ez - nz * 4, nz, -nx, w, 4.6 + 2.75 * fl + .5, 4.0, 0, r, 0, 0.0])
    return out
FLY = [(33, 0, 1.0, 3.4), (30, 5, 4.0, 6.4), (32, 2, 6.3, 8.2), (0, 1, 7.1, 8.9), (1, 4, 7.8, 9.4), (3, 3, 8.4, 10.0)]            # shop, page, leaves, arrives
WIDE = FLY
FLYT = [(1, 0, 1.0, 3.4), (0, 5, 4.0, 6.4), (3, 2, 6.3, 8.2), (5, 1, 7.1, 8.9), (2, 4, 7.8, 9.4), (7, 3, 8.4, 10.0)]     # on a phone: other shops, the camera turns to each
CPT = cy.Path([0, 4.2, 6.8, 10.0, 15.0], [(-1.5, 5.5, 1.25), (-.9, 9.6, 1.45), (-1.0, 7.6, 1.9), (-.8, 3.0, 3.6), (.1, -5.0, 6.8)]); CTT = cy.Path([0, 2.2, 4.3, 6.7, 7.3, 9.6, 12.0, 15.0], [(1.0, 23, 2.6), (1.35, 23, 2.6), (1.5, 23, 2.6), (-5.0, 16.4, 2.4), (-4.7, 17.2, 2.4), (-.7, 30, 3.0), (-2.6, 32, 2.4), (-3.6, 32, 1.2)])
CP = cy.Path([0, 4.5, 9.5, 15.0], [(.75, -8.5, 1.15), (.35, -4.6, 1.45), (.15, -2.2, 2.9), (.5, -5.0, 6.6)]); CT = cy.Path([0, 4.5, 9.5, 15.0], [(-.3, 14, 2.2), (-.5, 15, 2.35), (-1.5, 20, 2.6), (-4.2, 30, 2.6)])
def img(name, f, k=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); A = t.nodes.new; i = A('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.abspath(f)); u = A('ShaderNodeUVMap'); u.uv_map = 'uv'; t.links.new(u.outputs[0], i.inputs[0]); e = A('ShaderNodeEmission'); t.links.new(i.outputs[0], e.inputs[0]); oi = A('ShaderNodeObjectInfo'); mu = A('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = k
    sp = A('ShaderNodeSeparateColor'); t.links.new(oi.outputs['Color'], sp.inputs[0]); t.links.new(sp.outputs[0], mu.inputs[0]); t.links.new(mu.outputs[0], e.inputs[1]); tr = A('ShaderNodeBsdfTransparent'); mx = A('ShaderNodeMixShader'); t.links.new(oi.outputs['Alpha'], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); o = A('ShaderNodeOutputMaterial'); t.links.new(mx.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m
def plane(name, w, h, mat):                             # in its own frame: x right, z up, seen from -y
    o = cy.mesh(name, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [[0, 1, 2, 3]], mat); o.data.uv_layers.new(name='uv').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); return o
def quat(n):                                            # turns the page so that it is seen from the side n
    n = Vector(n).normalized(); x = Vector((0, 0, 1)).cross(n).normalized(); z = n.cross(x); return Matrix((x, -n, z)).transposed().to_quaternion()
def rounded(w, h, r, n=10):
    P = [(sx * (w / 2 - r) + r * math.cos(a), sz * (h / 2 - r) + r * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in np.linspace(a0, a0 + 1, n) * math.pi / 2]; return np.array(P)
def slab(name, w, h, r, y0, y1, mat, bev=0):
    P = rounded(w, h, r); n = len(P); V = np.concatenate([np.stack([P[:, 0], np.full(n, y), P[:, 1]], 1) for y in (y0, y1)]); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]); me.materials.append(mat); o = cy._link(bpy.data.objects.new(name, me))
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4; b.limit_method = 'ANGLE'; b.angle_limit = 1.0
    return o
def setup(w, h, spp):
    global cam, PAGES, PH, SCR, ON, TALL, SHOP, BASE, PL; TALL = h > w; globals().update(FLY=FLYT, CP=CPT, CT=CTT) if TALL else None; S.CLEAR.add(1); sc = S.build(w, h, spp, near()); cam = cy.camera(35, 2.0); f = lambda s, x, y, z: S.SH[s]['fr'](np.array([[x, y, z]], float))[0]; PAGES = []
    for s, p, a, b in FLY:
        W0 = S.SH[s]; x0, x1 = W0['win']; W = x1 - x0 + .1; o = plane('page', 1.28, .96, img(f'page{p}', f'{PG}/{p}.png', .75 if p in (1, 2) else 1.35)); o.visible_shadow = False; o.rotation_mode = 'QUATERNION'; cy.moving.append(o); l = bpy.data.lights.new('pl', 'AREA'); l.shape = 'RECTANGLE'; l.energy = 0; lo = cy._link(bpy.data.objects.new('pl', l)); lo.visible_camera = lo.visible_glossy = False; lo.rotation_mode = 'QUATERNION'
        l.color = [(.5, .7, 1), (.95, .85, 1), (.9, .95, 1), (.5, .6, 1), (.8, 1, .92), (.5, .72, 1)][p]; PAGES.append(dict(o=o, l=lo, a=a, b=b, s=s, end=f(s, (x0 + x1) / 2, .10, 1.80), n=W0['N'], k=min(W / 1.28, 2.42 / .96), side=1 if s in (33, 32, 1, 3, 5, 7) else -1))
    g = np.random.default_rng(4); far = sorted((s['C'][1], s['i']) for s in S.SH if s['i'] not in [q[0] for q in FLY]); ON.clear(); ON.update({q[0]: q[3] + .35 for q in FLY}); ON.update({i: 9.7 + 2.6 * k / len(far) + g.uniform(-.1, .1) for k, (_, i) in enumerate(far)})
    # the phone, on the counter of shop 1
    SHOP = S.SH[1]; a0, a1 = SHOP['win']; BASE = f(1, (a0 + a1) / 2 + .1, -2.28, 1.072); body = cy.metal('body', (.10, .11, .13), .28); gl, b = cy._mat('front'); b.inputs['Base Color'].default_value = (.002, .002, .003, 1); b.inputs['Roughness'].default_value = .03
    q = quat(-SHOP['N']) ; PH = []; SCR = []
    for o in (slab('body', .0725, .1500, .0125, .0004, .0082, body, .0016), slab('front', .0712, .1487, .0119, -.0002, .0006, gl)): PH.append(o)
    m = img('call', f'{PG}/call.png', 1.5); P = rounded(.0680, .1455, .0105); me = bpy.data.meshes.new('scr'); me.from_pydata([(x, -.0005, z) for x, z in P], [], [list(range(len(P)))]); me.materials.append(m); o = cy._link(bpy.data.objects.new('scr', me)); me.uv_layers.new(name='uv').data.foreach_set('uv', np.array([(x / .0680 + .5, z / .1455 + .5) for x, z in P])[[l.vertex_index for l in me.loops]].astype(np.float32).ravel()); PH.append(o); SCR.append(o)
    for o in PH: o.rotation_mode = 'QUATERNION'; cy.moving.append(o)
    PH.append(None); st = slab('stand', .085, .05, .008, .012, .034, cy.metal('stand', (.05, .055, .06), .22), .003); st.rotation_mode = 'QUATERNION'; st.location = BASE + np.array([0, 0, .026]); st.rotation_quaternion = q; fo = slab('foot', .085, .085, .01, -.003, .003, cy.metal('foot', (.05, .055, .06), .22), .002); fo.rotation_mode = 'QUATERNION'; fo.location = BASE + np.array([0, 0, .004]); fo.rotation_quaternion = q @ Quaternion((1, 0, 0), math.pi / 2)
    l = bpy.data.lights.new('scrl', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .066, .14; l.energy = 0; l.color = (.62, .62, 1); PL = cy._link(bpy.data.objects.new('scrl', l)); PL.visible_camera = PL.visible_glossy = False
    # rain on the inside view's window: small lenses of water
    wat = cy.glass('drops', ior=1.33); bt = S.Batch('drops', wat); g = np.random.default_rng(9)
    for _ in range(520): r = .0016 + .0075 * g.random()**4; x, z = g.uniform(a0, a1), g.uniform(.8, 2.9); bt.ball(lambda L, x=x, z=z: SHOP['fr'](L * [1, .45, 1.15] + [x, -.045, z]), (0, 0, 0), r, n=10, m=6)
    global DR; DR = bt.done(); return sc
ON = {}
def place(o, p, q, s=1.0): o.location = p; o.rotation_quaternion = q; o.scale = (s, s, s)
def pagepose(p, t):
    u = min(max((t - p['a']) / (p['b'] - p['a']), 0), 1); e = u * u * (3 - 2 * u); c = np.array(CP(p['a'])); s = p['side']; A = c + np.array([s * (.9 if TALL else 2.6), .6, .35]); B = c + np.array([-s * (.2 if TALL else 1.1), 8.0, 1.25])
    if TALL: d = p['end'] - c; m = np.linalg.norm(d); d = d / m; q = np.array([d[1], -d[0], 0]); A = c - d * .4 - q * s * .8 + np.array([0, 0, .25]); B = c + d * m * .42 - q * s * .5 + np.array([0, 0, .55])
    D = p['end'] + p['n'] * 2.4 + np.array([0, 0, .25]); E = p['end']
    x = (1 - e)**3 * A + 3 * (1 - e)**2 * e * B + 3 * (1 - e) * e * e * D + e**3 * E; r = ss(.35, .97, u); n = np.array([0, -1, 0]) * (1 - r) + p['n'] * r + np.array([s * -.35, 0, .10]) * math.sin(math.pi * u); return x, quat(n), .62 + (p['k'] - .62) * ss(.30, 1, u)
def ring(t):                                            # two rings: 16.0 to 17.2 and 18.2 to 19.4
    return max((ss(a, a + .06, t) * (1 - ss(a + 1.15, a + 1.25, t)) for a in (16.0, 18.2)))
def pose(t):
    for p in PAGES: place(p['o'], *pagepose(p, t))
    v = ring(t); j = .0011 * v * math.sin(2 * math.pi * 27 * t); q = quat(-SHOP['N'] * math.cos(.2) + np.array([0, 0, math.sin(.2)])) @ Quaternion((0, 1, 0), .010 * v * math.sin(2 * math.pi * 27 * t + 1)); c = BASE + np.array([0, 0, .0885]) + SHOP['N'] * .004 + SHOP['R'] * j
    for o in PH[:3]: place(o, c, q)
    if t < CUT: p, a = CP(t), CT(t); cy.aim(cam, p, a, 0, 13.0); cam.data.lens = 12 / math.tan(math.radians(52 - 5 * (1 - ss(7, 11, t)) if TALL else 38) / 2); cam.data.dof.aperture_fstop = 1.2
    else:
        k = ss(CUT - 1.5, 20.6, t); d = (.62 if TALL else .60) - .13 * k; p = c - SHOP['N'] * d + SHOP['R'] * ((.02 if TALL else -.10) + .05 * k) + np.array([0, 0, .055 - .02 * k]); a = c + SHOP['R'] * (0 if TALL else -.055) + np.array([0, 0, .004]); cy.aim(cam, p, a, 0, float(np.linalg.norm(c - p))); cam.data.lens = 12 / math.tan(math.radians(33 if TALL else 25) / 2); cam.data.dof.aperture_fstop = 2.0
def lights(t):
    out = []
    for s in S.SH: i = s['i']; a = ss(ON[i], ON[i] + .8, t); S.light(i, a * (.28 if i == 1 and t >= CUT else 1)); out.append(a)
    g = np.random.default_rng(12)
    for (i, k) in S.UP: r = g.random(); q = g.uniform(.2, 1.4); S.up(i, k, (ss(ON[i] + q, ON[i] + q + .4, t) * g.uniform(.45, 1)) if r < .42 else 0)
    for p in PAGES:
        a = ss(p['a'], p['a'] + .12, t) * (1 - ss(p['b'] + .55, p['b'] + 1.5, t)); p['o'].color = (1, 1, 1, a); p['o'].hide_render = a <= 0; x, q, k = pagepose(p, t); l = p['l'].data; l.size, l.size_y = 1.28 * k, .96 * k; l.energy = 34 * a * k; p['l'].location = x + np.array(q @ Vector((0, -.03, 0))); p['l'].rotation_quaternion = q @ Quaternion((1, 0, 0), math.pi / 2)
    on = ss(15.95, 16.15, t); SCR[0].color = (on * 1.0, 1, 1, 1); PL.data.energy = .10 * on; c = PH[0].location; q = quat(-SHOP['N']); PL.rotation_mode = 'QUATERNION'; PL.location = BASE + np.array([0, 0, .0885]) - SHOP['N'] * .006; PL.rotation_quaternion = q @ Quaternion((1, 0, 0), math.pi / 2); DR.hide_render = t < CUT; return out
def picture(t, out, fps=24):
    a = lights(t); sc = bpy.context.scene; r = sc.render; W, H = r.resolution_x, r.resolution_y; tmp = out + '.exr'; k = cy.shoot(pose, t, tmp, .5, fps); pose(t); bpy.context.view_layer.update(); M = np.array(cam.matrix_world); ty = 12 / cam.data.lens; tx = ty * W / H; q, z = post.read(tmp)
    L = [(p, np.array([.42, .68, 1.0]) * .013, .02, None) for p in S.LAMPS] + [(s['fr'](np.array([[0, .3, 1.9]]))[0], np.array(s['col']) * .005 * v, .5, s['N']) for s, v in zip(S.SH, a) if v > .01]
    if t < CUT: fog, tr = post.mist(M, tx, ty, W, H, z, L); q = q * tr[..., None] + fog * .55; q = post.rain(q, z, M, tx, ty, S.LAMPS, t, sh=.5 / fps, amp=.5)
    fd = ss(-.1, 1.0, t) * (1 - ss(19.45, 19.95, t)); post.finish(q, t, fd, 1.6).save(out + '.png'); os.replace(out + '.png', out); os.remove(tmp); return k
if __name__ == '__main__':
    A = sys.argv
    if A[1] == 'still': setup(int(A[4]), int(A[5]), int(A[6])); [print(t, round(picture(float(t), A[3].replace('%', t))), 's', flush=True) for t in A[2].split(',')]
    else:
        D, w, h, spp, fps, i0, of = A[2], *map(int, A[3:9]); os.makedirs(D, exist_ok=True); setup(w, h, spp)
        for i in range(i0, round(DUR * fps), of):
            f = f'{D}/{i:04d}.png'
            if not os.path.exists(f): print(i, round(picture(i / fps, f), 1), flush=True)
