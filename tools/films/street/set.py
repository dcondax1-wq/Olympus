"""The street: a real 3D set (Blender, Cycles on the CPU) with the ground plan of the Agency page's picture (plan.json from tools/films/intros/street.py),
so a film can end on the page's own view. x right, y up the hill, z up, metres. Nothing here is a real shop.
  sc = build(w, h, spp)      SH = shops (frame, light, colour); LAMPS = street lamps
  light(i, a)  a 0..1        lamps, window, sign and room of shop i
  up(i, k, a)                window k upstairs"""
import json, math, os, bpy, numpy as np
import cy, goods as G
HERE = os.path.dirname(os.path.abspath(__file__))
HILL, B1, B2, HALF = .0019, -.0068, .000062, 2.5
mid = lambda z: B1 * z * z + B2 * z**3
slope = lambda z: 2 * B1 * z + 3 * B2 * z * z
PLAN = json.load(open(HERE + '/plan.json'))['shops']
WARM = (1, .84, .77)                                    # shop light: a touch warmer than the street, never yellow
WHITE, COOL, CORAL, ICE, ROSE = (1, .94, .93), (.78, .89, 1), (1, .27, .27), (.36, .66, 1), (1, .44, .44)
LAMPS = []
for i, z in enumerate(np.arange(9, 105, 13.0)):
    s = 1 if i % 2 else -1; th = math.atan(slope(z)); b = HALF + .55; LAMPS.append((mid(z) + s * math.cos(th) * b, z - s * math.sin(th) * b, HILL * z * z + 4.3))
LAMPS = np.array(LAMPS)
QB = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
class Batch:                                           # many boxes / tubes in one mesh, each with its colour and with uv in metres
    def __init__(s, name, mat, bevel=0): s.name, s.mat, s.bevel, s.v, s.f, s.c, s.uv, s.n, s.sm = name, mat, bevel, [], [], [], [], 0, []
    def quads(s, P, F, col, UV, smooth=False): s.v.append(P); s.f.append(F + s.n); s.c.append(np.tile((*col, 1), (len(P), 1))); s.uv.append(UV); s.n += len(P); s.sm.append(np.full(len(F), smooth))
    def box(s, fr, x0, x1, y0, y1, z0, z1, col=(1, 1, 1), shear=0.0):   # x across, y out to the street, z up; shear: the outer edge hangs lower
        L = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float); L[:, 2] -= shear * (L[:, 1] - y0)
        uv = [np.stack([L[q][:, 1 if a == 0 else 0], L[q][:, 1 if a == 2 else 2]], 1) for q, a in zip(QB, (0, 0, 1, 1, 2, 2))]; s.quads(fr(L), QB, col, np.concatenate(uv))
    def tube(s, fr, a, b, r0, r1=None, col=(1, 1, 1), n=10):
        a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; d = (b - a) / np.linalg.norm(b - a); p = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); p /= np.linalg.norm(p); q = np.cross(d, p)
        k = np.arange(n) * 2 * math.pi / n; e = np.cos(k)[:, None] * p + np.sin(k)[:, None] * q; L = np.concatenate([a + e * r0, b + e * r1, a + e * 0, b + e * 0]); j = (np.arange(n) + 1) % n; i = np.arange(n)
        F = np.concatenate([np.stack([i, j, j + n, i + n], 1), np.stack([j + n, i + n, i + 3 * n, j + 3 * n], 1)]); s.quads(fr(L), F, col, np.zeros((F.size, 2)), True)
    def ball(s, fr, c, r, col=(1, 1, 1), n=14, m=8):
        u, w = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(0, math.pi, m + 1)); L = np.stack([np.sin(w) * np.cos(u), np.sin(w) * np.sin(u), np.cos(w)], -1).reshape(-1, 3) * r + np.array(c)
        i, j = np.meshgrid(np.arange(n), np.arange(m)); a = (j * n + i).ravel(); b = (j * n + (i + 1) % n).ravel(); F = np.stack([a, b, b + n, a + n], 1); s.quads(fr(L), F, col, np.zeros((F.size, 2)), True)
    def done(s):
        if not s.v: return None
        o = cy.mesh(s.name, np.concatenate(s.v), np.concatenate(s.f), s.mat); me = o.data; me.polygons.foreach_set('use_smooth', np.concatenate(s.sm))
        me.uv_layers.new(name='uv').data.foreach_set('uv', np.concatenate(s.uv).astype(np.float32).ravel()); me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate(s.c).astype(np.float32).ravel())
        if s.bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = s.bevel; b.segments = 1; b.limit_method = 'ANGLE'
        return o
class N:                                               # a short way to write materials
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.o = s.t.nodes['Material Output']
    def n(s, kind, **k):
        x = s.t.nodes.new('ShaderNode' + kind)
        for a, v in k.items():
            if a in x.inputs or a.isdigit(): s.set(x.inputs[int(a) if a.isdigit() else a], v)
            else: setattr(x, a, v)
        return x
    def set(s, i, v):
        if hasattr(v, 'is_output') or hasattr(v, 'links'): s.t.links.new(v, i)
        else: i.default_value = v
    def math(s, op, a, b=0.0, c=None):
        x = s.t.nodes.new('ShaderNodeMath'); x.operation = op; s.set(x.inputs[0], a); s.set(x.inputs[1], b)
        if c is not None: s.set(x.inputs[2], c)
        return x.outputs[0]
    def ramp(s, v, a, b, lo=0.0, hi=1.0): x = s.t.nodes.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'; [s.set(x.inputs[i], q) for i, q in enumerate((v, a, b, lo, hi))]; return x.outputs[0]
    def col(s): return s.n('Attribute', attribute_name='col').outputs[0]
    def bump(s, h, dist, strength=1.0, normal=None):
        x = s.n('Bump'); s.set(x.inputs['Height'], h); x.inputs['Distance'].default_value = dist; x.inputs['Strength'].default_value = strength
        if normal is not None: s.set(x.inputs['Normal'], normal)
        return x.outputs[0]
def _mats():
    M = {}
    m = N('brick'); uv = m.n('UVMap').outputs[0]; br = m.n('TexBrick', Vector=uv, Scale=1.0); br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (.55, .55, .55, 1); br.inputs['Mortar'].default_value = (.5, .5, .55, 1)
    for k, v in {'Mortar Size': .006, 'Mortar Smooth': .3, 'Brick Width': .215, 'Row Height': .075}.items(): br.inputs[k].default_value = v
    ns = m.n('TexNoise', Scale=2.2, Detail=6.0); mul = m.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs[0].default_value = 1; m.set(mul.inputs[6], m.col()); m.set(mul.inputs[7], br.outputs[0]); m.set(m.b.inputs['Base Color'], mul.outputs[2])
    m.set(m.b.inputs['Roughness'], m.ramp(ns.outputs[0], .35, .65, .32, .7)); m.set(m.b.inputs['Normal'], m.bump(m.math('MULTIPLY_ADD', br.outputs[1], -1.0, m.math('MULTIPLY', m.n('TexNoise', Scale=60.0, Detail=3.0).outputs[0], .35)), .008)); M['brick'] = m.m
    for name, ro, bs in (('paint', .28, .0008), ('stone', .55, .003), ('goods', .3, 0), ('cloth', .8, .001), ('iron', .32, .0006)):
        m = N(name); m.set(m.b.inputs['Base Color'], m.col()); m.b.inputs['Roughness'].default_value = ro
        if bs: m.set(m.b.inputs['Normal'], m.bump(m.n('TexNoise', Scale=38.0, Detail=5.0).outputs[0], bs))
        if name == 'iron': m.b.inputs['Metallic'].default_value = .7
        M[name] = m.m
    m = N('glass'); tr = m.n('BsdfTransparent'); tr.inputs[0].default_value = (.93, .96, .97, 1); gl = m.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .015; ge = m.n('NewGeometry'); dt = m.n('VectorMath', operation='DOT_PRODUCT'); m.set(dt.inputs[0], ge.outputs['Normal']); m.set(dt.inputs[1], ge.outputs['Incoming']); F = m.math('MULTIPLY_ADD', m.math('POWER', m.math('SUBTRACT', 1.0, m.math('ABSOLUTE', dt.outputs['Value'])), 5.0), .9, .075)   # not the Fresnel node: from behind it turns into a mirror
    mx = m.n('MixShader'); m.set(mx.inputs[0], F); m.set(mx.inputs[1], tr.outputs[0]); m.set(mx.inputs[2], gl.outputs[0]); m.set(m.o.inputs[0], mx.outputs[0]); M['glass'] = m.m
    for name, lo, k in (('tint', .05, .9),):              # bottle glass: thin, darker where one looks along the wall
        m = N(name); ge = m.n('NewGeometry'); dt = m.n('VectorMath', operation='DOT_PRODUCT'); m.set(dt.inputs[0], ge.outputs['Normal']); m.set(dt.inputs[1], ge.outputs['Incoming']); c = m.math('MAXIMUM', m.math('ABSOLUTE', dt.outputs['Value']), .08); ga = m.n('Gamma'); m.set(ga.inputs[0], m.col()); m.set(ga.inputs[1], m.math('MINIMUM', m.math('DIVIDE', .55, c), 5.0))
        tr = m.n('BsdfTransparent'); m.set(tr.inputs[0], ga.outputs[0]); gl = m.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .03; mx = m.n('MixShader'); m.set(mx.inputs[0], m.math('MULTIPLY_ADD', m.math('POWER', m.math('SUBTRACT', 1.0, c), 5.0), k, lo)); m.set(mx.inputs[1], tr.outputs[0]); m.set(mx.inputs[2], gl.outputs[0]); m.set(m.o.inputs[0], mx.outputs[0]); M[name] = m.m
    m = N('liq'); m.set(m.b.inputs['Base Color'], m.col()); m.b.inputs['Transmission Weight'].default_value = 1; m.b.inputs['Roughness'].default_value = .02; m.b.inputs['IOR'].default_value = 1.25; M['liq'] = m.m; M['water'] = cy.glass('water_', ior=1.33)
    for name, ro, me, bs, sc_ in (('paper', .75, 0, .0002, 300.0), ('cap', .3, 0, 0, 1), ('dry', .8, 0, .003, 120.0), ('steel', .22, 1, 0, 1), ('hide', .42, 0, .0008, 90.0), ('plaster', .7, 0, .0012, 26.0)):
        m = N(name); m.b.inputs['Roughness'].default_value = ro; m.b.inputs['Metallic'].default_value = me; m.set(m.b.inputs['Base Color'], m.col())
        if bs: m.set(m.b.inputs['Normal'], m.bump(m.n('TexNoise', Vector=m.n('NewGeometry').outputs['Position'], Scale=sc_, Detail=4.0).outputs[0], bs))
        if name == 'plaster': mu = m.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; m.set(mu.inputs[6], m.col()); m.set(mu.inputs[7], m.ramp(m.n('TexNoise', Vector=m.n('NewGeometry').outputs['Position'], Scale=1.1, Detail=5.0).outputs[0], .3, .7, .72, 1.0)); m.set(m.b.inputs['Base Color'], mu.outputs[2])
        M[name] = m.m
    for name in ('wood', 'top', 'floor'):                 # grain along the plank; dark stone with veins; worn boards
        m = N(name); mp = m.n('Mapping', Vector=m.n('UVMap').outputs[0]) if name != 'top' else None
        if mp: mp.inputs['Scale'].default_value = (1.6, 34, 1) if name == 'wood' else (1.2, 26, 1)
        ns = m.n('TexNoise', Vector=mp.outputs[0] if mp else m.n('NewGeometry').outputs['Position'], Scale=1.6 if mp else 5.0, Detail=7.0, Distortion=.6 if mp else 2.0).outputs[0]; mu = m.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; m.set(mu.inputs[6], m.col()); m.set(mu.inputs[7], m.ramp(ns, .32, .68, .45, 1.35) if mp else m.ramp(ns, .5, .56, .8, 1.5)); m.set(m.b.inputs['Base Color'], mu.outputs[2])
        if name == 'floor': br = m.n('TexBrick', Vector=m.n('UVMap').outputs[0], Scale=1.0); [setattr(br.inputs[k], 'default_value', v) for k, v in {'Mortar Size': .003, 'Brick Width': 1.7, 'Row Height': .14, 'Color1': (1, 1, 1, 1), 'Color2': (.6, .6, .6, 1), 'Mortar': (.1, .1, .1, 1)}.items()]; m2 = m.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); m2.inputs[0].default_value = 1; m.set(m2.inputs[6], mu.outputs[2]); m.set(m2.inputs[7], br.outputs[0]); m.set(m.b.inputs['Base Color'], m2.outputs[2])
        m.set(m.b.inputs['Roughness'], m.ramp(ns, .3, .7, .22, .48) if mp else .12); m.set(m.b.inputs['Normal'], m.bump(ns, .0006)) if mp else None; M[name] = m.m
    for k, f in enumerate(G.PHOTOS):                      # our own sample pictures as quiet black and white prints
        m = N(f'photo{k}'); im = m.n('TexImage'); im.image = bpy.data.images.load(os.path.abspath(G.DEMO + f)); uv = m.n('UVMap'); mp = m.n('Mapping', Vector=uv.outputs[0]); w_, h_ = im.image.size; q = .78 * h_ / w_; mp.inputs['Scale'].default_value = (min(q, 1), min(1 / q, 1), 1); mp.inputs['Location'].default_value = ((1 - min(q, 1)) / 2, (1 - min(1 / q, 1)) / 2, 0); m.set(im.inputs[0], mp.outputs[0]); hs = m.n('HueSaturation', Saturation=.22, Value=.62); m.set(hs.inputs['Color'], im.outputs[0]); m.set(m.b.inputs['Base Color'], hs.outputs[0]); m.b.inputs['Roughness'].default_value = .5; M[f'photo{k}'] = m.m
    m = N('lit'); e = m.n('Emission'); oi = m.n('ObjectInfo'); m.set(e.inputs[0], oi.outputs['Color']); m.set(e.inputs[1], m.math('MULTIPLY', oi.outputs['Alpha'], 1.0)); m.set(m.o.inputs[0], e.outputs[0]); m.m.cycles.emission_sampling = 'NONE'; M['lit'] = m.m
    # a window upstairs: a curtain's folds and a lamp somewhere behind it
    m = N('home'); e = m.n('Emission'); oi = m.n('ObjectInfo'); u = m.n('UVMap'); sp = m.n('SeparateXYZ', Vector=u.outputs[0]); f = m.math('SINE', m.math('MULTIPLY', sp.outputs[0], 52.0)); g = m.math('MULTIPLY_ADD', f, .16, .84)
    fall = m.ramp(sp.outputs[1], 0.0, 1.9, .55, 1.15); m.set(e.inputs[0], oi.outputs['Color']); m.set(e.inputs[1], m.math('MULTIPLY', oi.outputs['Alpha'], m.math('MULTIPLY', g, fall))); m.set(m.o.inputs[0], e.outputs[0]); m.m.cycles.emission_sampling = 'NONE'; M['home'] = m.m
    # the road: old asphalt, fine stones, water in the hollows
    m = N('road'); geo = m.n('NewGeometry').outputs['Position']; big = m.n('TexNoise', Vector=geo, Scale=.55, Detail=4.0, Roughness=.55).outputs[0]; fine = m.n('TexVoronoi', Vector=geo, Scale=95.0).outputs['Distance']; mid_ = m.n('TexNoise', Vector=geo, Scale=9.0, Detail=6.0).outputs[0]
    lv = m.math('ADD', big, m.math('MULTIPLY', m.math('SUBTRACT', mid_, .5), .16)); hero = m.n('Value'); hero.name = 'hero'; hero.outputs[0].default_value = 0
    ctr = m.n('CombineXYZ'); ctr.name = 'drop'; d = m.n('VectorMath', operation='DISTANCE'); m.set(d.inputs[0], geo); m.set(d.inputs[1], ctr.outputs[0]); r = d.outputs['Value']
    lv = m.math('ADD', lv, m.ramp(r, .9, 2.6, .5, 0.0)); dry = m.ramp(lv, .66, .46)                       # 0 = standing water, 1 = wet stone
    tm = m.n('Value'); tm.name = 'time'; tm.outputs[0].default_value = -1                                  # the ring of one drop: a wave packet running outwards
    ph = m.math('SUBTRACT', r, m.math('MULTIPLY', tm.outputs[0], .52)); env = m.math('EXPONENT', m.math('MULTIPLY', m.math('POWER', m.math('DIVIDE', ph, m.math('ADD', .035, m.math('MULTIPLY', tm.outputs[0], .11))), 2.0), -1.0)); wave = m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', ph, 105.0)), env)
    amp = m.math('MULTIPLY', m.ramp(tm.outputs[0], 0.0, .05), m.math('EXPONENT', m.math('MULTIPLY', tm.outputs[0], -1.15))); wave = m.math('MULTIPLY', wave, m.math('DIVIDE', amp, m.math('ADD', 1.0, m.math('MULTIPLY', r, 2.2))))
    calm = m.n('TexNoise', Vector=geo, Scale=2.6, Detail=1.0).outputs[0]
    b0 = m.bump(m.math('ADD', wave, m.math('MULTIPLY', calm, .35)), .0035); b1 = m.bump(m.math('MULTIPLY', fine, dry), .0011, 1.0, b0); chop = m.n('TexNoise', Vector=geo, Scale=5.5, Detail=2.0).outputs[0]; b1 = m.bump(m.math('MULTIPLY', chop, dry), .012, 1.0, b1); m.set(m.b.inputs['Normal'], b1)
    m.set(m.b.inputs['Roughness'], m.math('MULTIPLY_ADD', dry, m.ramp(mid_, .3, .7, .05, .12), .012)); m.b.inputs['Base Color'].default_value = (.0045, .005, .006, 1); m.b.inputs['Specular IOR Level'].default_value = .5; M['road'] = m.m
    m = N('walk'); uv = m.n('UVMap').outputs[0]; br = m.n('TexBrick', Vector=uv, Scale=1.0); br.offset = 0.0
    for k, v in {'Mortar Size': .007, 'Mortar Smooth': .2, 'Brick Width': 1.25, 'Row Height': 1.25}.items(): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (.034, .036, .042, 1); br.inputs['Color2'].default_value = (.022, .024, .029, 1); br.inputs['Mortar'].default_value = (.01, .01, .012, 1); geo = m.n('NewGeometry').outputs['Position']; ns = m.n('TexNoise', Vector=geo, Scale=1.3, Detail=6.0).outputs[0]
    m.set(m.b.inputs['Base Color'], br.outputs[0]); m.set(m.b.inputs['Roughness'], m.ramp(ns, .36, .62, .05, .28)); m.set(m.b.inputs['Normal'], m.bump(m.math('MULTIPLY_ADD', br.outputs[1], -1.0, m.math('MULTIPLY', m.n('TexNoise', Vector=geo, Scale=70.0, Detail=4.0).outputs[0], .22)), .006)); M['walk'] = m.m
    return M
SH, UP, B, M, CLEAR = [], {}, {}, {}, set()
HI = {0, 1, 2, 3, 4, 5, 7, 30, 31, 32, 33}               # shops that are ever seen from near
def lamp_obj(name, bat, colr): o = bat.done(); o.color = (*colr, 0); return o
def _ground():
    def sheet(name, mat, us, dz, z0=-24.0, z1=130.0, n=620):
        z = np.linspace(z0, z1, n); th = np.arctan(slope(np.maximum(z, 0))); P = np.stack([np.stack([mid(np.maximum(z, 0)) + u * np.cos(th), z - u * np.sin(th), HILL * np.maximum(z, 0)**2 + h], 1) for u, h in zip(us, dz)], 1); m = len(us)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); a = (i * m + j).ravel(); F = np.stack([a, a + 1, a + m + 1, a + m], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))]); w = np.concatenate([[0], np.cumsum(np.hypot(np.diff(us), np.diff(dz)))])
        UV = np.stack([np.tile(w[None], (n, 1)), np.tile(L[:, None], (1, m))], 2).reshape(-1, 2); o = cy.mesh(name, P.reshape(-1, 3), F, mat, True); o.data.uv_layers.new(name='uv').data.foreach_set('uv', UV[F.ravel()].astype(np.float32).ravel()); return o
    sheet('road', M['road'], np.linspace(-HALF, HALF, 9), .035 * (1 - (np.linspace(-1, 1, 9))**2) - .035)
    for s in (-1, 1): sheet('walk', M['walk'], s * np.array([HALF + .19, HALF + 1.2, HALF + 12]), np.array([.13, .14, .16]))
    k = B['stone']                                       # the kerb: single stones with joints
    for s in (-1, 1):
        for z in np.arange(-20, 110, .92):
            th = math.atan(slope(max(z, 0))); c = np.array([mid(max(z, 0)) + s * math.cos(th) * (HALF + .09), z - s * math.sin(th) * (HALF + .09), HILL * max(z, 0)**2]); d = np.array([math.sin(th), math.cos(th), 2 * HILL * max(z, 0)]); r = np.array([math.cos(th), -math.sin(th), 0])
            g = .085 + .02 * ((z * 7.3) % 1); k.box(lambda L, c=c, d=d, r=r: c + L[:, :1] * r + L[:, 1:2] * d + L[:, 2:] * [0, 0, 1], -.09, .10, -.452, .452, -.2, .135, (g, g, g * 1.08))
def _lamps():
    I = lambda L: L
    for x, y, z in LAMPS:
        g = z - 4.3; k = B['iron']; c = (.03, .032, .036); k.tube(I, (x, y, g), (x, y, g + .55), .115, .085, c, 12); k.tube(I, (x, y, g + .55), (x, y, g + .60), .11, .11, c, 12); k.tube(I, (x, y, g + .6), (x, y, z - .22), .052, .038, c, 12); k.tube(I, (x, y, z - .24), (x, y, z - .15), .05, .12, c, 14); k.tube(I, (x, y, z + .13), (x, y, z + .20), .11, .02, c, 14)
        for q in (1.0, 3.1): k.tube(I, (x, y, g + q), (x, y, g + q + .05), .062, .062, c, 12)
        b = Batch('globe', M['lit']); b.ball(I, (x, y, z), .15, n=20, m=12); o = lamp_obj('globe', b, (.86, .94, 1)); o.color[3] = 26; o.visible_shadow = False
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = 170; l.color = (.50, .74, 1); l.shadow_soft_size = .15; q = bpy.data.objects.new('lamp', l); q.location = (x, y, z); cy._link(q)
def _shop(i, p, kind, tone):
    cx, h0, cyy, cs, sn, w, H, hd, _, rnd, gb, awn = p; R, NN, C = np.array([cs, sn, 0]), np.array([-sn, cs, 0]), np.array([cx, cyy, h0 + .15]); g = np.random.default_rng(100 + i)
    fr = lambda L: C + L[:, :1] * R + (L[:, 1:2] + hd) * NN + L[:, 2:] * [0, 0, 1]         # y = 0 is the front
    wall = [(.085, .040, .036), (.050, .052, .060), (.095, .085, .080), (.040, .036, .040), (.110, .060, .052)][int(rnd * 97) % 5]; trim = [(.17, .18, .20), (.10, .11, .13), (.24, .24, .25)][int(rnd * 31) % 3]; pt = [(.010, .014, .022), (.020, .030, .034), (.035, .010, .013), (.012, .012, .014), (.050, .055, .062)][int(rnd * 53) % 5]
    b, s, t, k = B['brick'], B['stone'], B['paint'], B['iron']; fl = 2 if H > 9.6 else 1; dz = 2.75; D = 2 * hd; sd = 1 if rnd > .5 else -1; T = .30
    b.box(fr, -w, -w + T, -D, 0, -1.5, H, wall); b.box(fr, w - T, w, -D, 0, -1.5, H, wall); b.box(fr, -w, w, -D, -D + T, -1.5, H, wall); b.box(fr, -w, w, -D, -T, H - .5, H - .35, (.02, .02, .02))
    xs = [-w * .60, 0, w * .60] if w > 2.4 else [-w * .52, w * .52]; hw = .46
    zs = [4.75 + dz * f for f in range(fl)]; edges = [3.62] + [v for z in zs for v in (z, z + 1.75)] + [H]
    for a, c in zip(edges[::2], edges[1::2]): b.box(fr, -w, w, -T, 0, a, c, wall)
    for f, z in enumerate(zs):
        c = [-w] + [v for x in xs for v in (x - hw, x + hw)] + [w]
        for a, e in zip(c[::2], c[1::2]): b.box(fr, a, e, -T, 0, z, z + 1.75, wall)
        for q, x in enumerate(xs):
            s.box(fr, x - hw - .09, x + hw + .09, -.10, .085, z - .11, z, trim); s.box(fr, x - hw - .07, x + hw + .07, -.10, .05, z + 1.75, z + 1.95, trim); s.box(fr, x - .09, x + .09, -.1, .075, z + 1.73, z + 1.98, trim)
            for a, e in ((-hw, -hw + .055), (hw - .055, hw)): t.box(fr, x + a, x + e, -.19, -.12, z, z + 1.75, trim)
            for a, e in ((0, .06), (.86, .91), (1.69, 1.75)): t.box(fr, x - hw, x + hw, -.19, -.125, z + a, z + e, trim)
            t.box(fr, x - .014, x + .014, -.18, -.135, z, z + 1.75, trim); B['glass'].box(fr, x - hw, x + hw, -.162, -.158, z, z + 1.75)
            v = Batch('home', M['home']); L = np.array([[x - hw, -.29, z], [x + hw, -.29, z], [x + hw, -.29, z + 1.75], [x - hw, -.29, z + 1.75]]); v.quads(fr(L), np.array([[0, 1, 2, 3]]), (1, 1, 1), np.array([[0, 0], [2 * hw, 0], [2 * hw, 1.75], [0, 1.75]]) + [x + i, 0]); UP[(i, f * len(xs) + q)] = lamp_obj('home', v, [WHITE, COOL, ROSE][g.integers(3)])
    s.box(fr, -w - .05, w + .05, -.05, .16, 3.50, 3.62, trim)                              # ledge, cornice with its brackets
    s.box(fr, -w - .10, w + .10, -.05, .30, H - .16, H, trim); s.box(fr, -w - .05, w + .05, -.05, .16, H - .34, H - .16, trim); s.box(fr, -w - .03, w + .03, -.05, .07, H - .72, H - .64, trim)
    for x in np.arange(-w + .12, w, .46): s.box(fr, x - .06, x + .06, 0, .22, H - .52, H - .30, trim)
    k.tube(fr, (w - .13, .07, .1), (w - .13, .07, H - .7), .045, None, (.03, .03, .035)); [k.box(fr, w - .20, w - .06, 0, .13, q, q + .04, (.03, .03, .035)) for q in (1.2, 3.0, 5.2, 7.0)]
    # the shop front, painted wood: posts, a panelled base, glass, the door
    for x in (-w + .2, w - .2): t.box(fr, x - .2, x + .2, -.12, .07, 0, 3.02, pt); t.box(fr, x - .11, x + .11, .06, .09, .55, 2.75, pt); t.box(fr, x - .23, x + .23, -.12, .10, 0, .28, pt); t.box(fr, x - .23, x + .23, -.12, .11, 2.86, 3.02, pt)
    t.box(fr, -w, w, -.14, .05, 3.02, 3.50, pt); t.box(fr, -w + .25, w - .25, .05, .07, 3.09, 3.43, tuple(np.array(pt) * .6 + .002)); dx = sd * (w - .98); a0, a1 = (-w + .4, dx - .56) if sd > 0 else (dx + .56, w - .4)
    t.box(fr, a0, a1, -.12, .03, 0, .55, pt); n = max(2, round((a1 - a0) / 1.15)); [t.box(fr, a0 + (a1 - a0) * (q + .08) / n, a0 + (a1 - a0) * (q + .92) / n, .03, .05, .12, .45, pt) for q in range(n)]; s.box(fr, a0, a1, -.12, .09, .55, .60, trim)
    for q in range(n + 1): x = a0 + (a1 - a0) * q / n; t.box(fr, x - .025, x + .025, -.09, 0, .6, 3.02, pt)
    t.box(fr, a0, a1, -.09, 0, 2.38, 2.43, pt); B['glass'].box(fr, a0, a1, -.052, -.046, .6, 3.02)
    for x in (dx - .56, dx + .56): t.box(fr, x - .05, x + .05, -.12, .03, 0, 3.02, pt)
    t.box(fr, dx - .56, dx + .56, -.12, .02, 2.38, 2.45, pt); B['glass'].box(fr, dx - .5, dx + .5, -.052, -.046, 2.45, 3.02)
    for a, e in ((-.5, -.38), (.38, .5)): t.box(fr, dx + a, dx + e, -.085, -.035, .03, 2.38, pt)
    t.box(fr, dx - .5, dx + .5, -.085, -.035, .03, .42, pt); t.box(fr, dx - .5, dx + .5, -.085, -.035, 2.24, 2.38, pt); B['glass'].box(fr, dx - .38, dx + .38, -.062, -.056, .42, 2.24); k.tube(fr, (dx - sd * .43, .0, .95), (dx - sd * .43, .0, 1.35), .014, None, (.5, .52, .55)); s.box(fr, dx - .6, dx + .6, -.1, .32, -.03, .03, trim)
    if awn:                                             # the awning, stripe by stripe, with its valance
        n = int(2 * w / .30); st = [(.36, .37, .39), (.012, .016, .026)] if rnd > .45 else [(.36, .37, .39), (.10, .012, .016)]
        for q in range(n): x0 = -w + .06 + (2 * w - .12) * q / n; x1 = -w + .06 + (2 * w - .12) * (q + 1) / n; B['cloth'].box(fr, x0, x1, .05, 1.15, 3.40, 3.415, st[q % 2], .52); B['cloth'].box(fr, x0, x1 - .01, 1.145, 1.157, 2.62 + .03 * (q % 2), 2.845, st[q % 2])
        for x in (-w + .1, w - .1): k.tube(fr, (x, .05, 2.75), (x, 1.14, 2.83), .012, None, (.3, .32, .35))
    # inside
    q = B['plaster']; dep = 4.2; hi = i in HI; n = 28 if hi else 9; wc = [(.17, .175, .185), (.075, .095, .115), (.17, .115, .11), (.12, .13, .14)][int(rnd * 41) % 4]; pn = tuple(np.array(pt) * 1.3 + .018); W_ = B['wood']
    B['floor'].box(fr, -w + T, w - T, -dep, -.1, -.02, .02, (.075, .055, .050)); q.box(fr, -w + T, w - T, -dep - .1, -dep, 0, 3.4, wc); q.box(fr, -w + T, w - T, -dep, -.12, 3.40, 3.46, (.16, .16, .17)); [W_.box(fr, -w + T, w - T, y - .07, y + .07, 3.27, 3.40, (.045, .032, .030)) for y in (-.7, -1.75, -2.8, -3.85)]
    for x in (-w + T, w - T - .02): q.box(fr, x, x + .02, -dep, -.12, 0, 3.4, wc)
    G.shelves(B, fr, g, -w + .5, w - .5, -dep + .02, -dep + .36, (.95, 1.42, 1.89, 2.36), n)
    for e in (-1, 1):                                   # the side walls: panelling with a rail, framed photographs above it
        X = e * (w - T - .02); at = lambda a_, b_: (min(X - e * a_, X - e * b_), max(X - e * a_, X - e * b_)); t.box(fr, *at(0, .012), -dep, -.15, 0, .98, pn); t.box(fr, *at(0, .045), -dep, -.15, .98, 1.02, pn); t.box(fr, *at(0, .03), -dep, -.15, 0, .14, pn)
        for y in np.arange(-dep + .3, -.2, .52): t.box(fr, *at(0, .026), y - .035, y + .035, .14, .98, pn)
        for u, (y, z, a_, b_) in enumerate(((-.78, 1.42, .50, .64), (-1.50, 1.36, .56, .74), (-2.22, 1.42, .46, .60), (-2.90, 1.50, .40, .50))): G.frame(B, fr, e, X, y, z, a_, b_, i + u + (e > 0) * 3)
    if kind == 'counter':
        clear = i in CLEAR; G.counter(B, fr, a0 + .2, a1 - .2, n, clear)
        if not clear: G.glassware(B, fr, g, a0 + .2, a1 - .2, -2.2, 1.07, n)
        for x in np.arange(a0 + .5, a1 - .3, .72): G.stool(B, fr, x + g.uniform(-.03, .03), -1.42 + g.uniform(-.03, .03), n + 4)
    elif kind == 'tables':
        for x in np.arange(a0 + .65, a1 - .2, 1.65):
            for y in (-1.15, -2.6): G.table(B, fr, g, x, y, n)
    else:                                               # a long table in the middle with a few things on it
        W_.box(fr, a0 + .3, a1 - .3, -2.6, -1.8, .80, .85, (.075, .048, .042)); [W_.box(fr, x - .03, x + .03, y - .03, y + .03, 0, .80, (.06, .04, .036)) for x in (a0 + .4, a1 - .4) for y in (-2.5, -1.9)]; G.row(B, fr, g, a0 + .4, a1 - .4, -2.5, -2.0, .85, n, .8, close=2.5)
    W_.box(fr, a0, a1, -.54, -.13, .575, .60, (.07, .046, .040)); G.row(B, fr, g, a0 + .10, a1 - .10, -.48, -.20, .60, n, .5 if kind != 'tables' else .25, close=3.0)
    if hi and i not in CLEAR: G.wet(B, fr, g, a0, a1, .62, 3.0, 1300)
    pend = Batch('pend', M['lit']); bulbs = np.linspace(a0 + .45, a1 - .35, 3 if w > 2.5 else 2)
    for x in bulbs: k.tube(fr, (x, -1.15, 3.4), (x, -1.15, 2.66), .005, None, (.02, .02, .02), 6); G.lathe(B['paint'], fr, (x, -1.15, 0), [(.018, 2.70), (.022, 2.64), (.022, 2.64), (.05, 2.62), (.10, 2.575), (.135, 2.50), (.14, 2.47), (.14, 2.47), (.134, 2.47), (.095, 2.565), (.045, 2.61), (0, 2.615)], (.016, .017, .02), n); pend.ball(fr, (x, -1.15, 2.515), .042, n=14)
    pend.box(fr, -w + .6, w - .6, -dep + .42, -dep + .435, 2.845, 2.853); W_.box(fr, -w + .5, w - .5, -dep + .40, -dep + .455, 2.853, 2.88, (.03, .022, .02)); pend = lamp_obj('pend', pend, WHITE)
    sign = Batch('sign', M['lit']); sign.box(fr, -w * .62, w * .62, .115, .135, 3.245, 3.275); sign = lamp_obj('sign', sign, tone); k.box(fr, -w * .62, w * .62, .07, .115, 3.235, 3.285, (.02, .02, .02))
    ls = []
    def lamp(kind_, size, y_, at_, z_, e_, x=(a0 + a1) / 2, sy=.05):   # the room: a soft fill, a strip that grazes the shelves, the bulbs
        l = bpy.data.lights.new('room', kind_); l.color = WHITE; l.energy = 0; l['e'] = float(e_); o = cy._link(bpy.data.objects.new('room', l)); A = fr(np.array([[x, y_, z_]]))[0]; o.visible_camera = o.visible_glossy = False; ls.append(l)
        if kind_ == 'AREA': l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy; cy._aim(o, A, fr(np.array([[x, at_[0], at_[1]]]))[0], math.atan2(sn, cs) if at_[0] == y_ - .001 else 0)
        else: l.shadow_soft_size = size; o.location = A
    lamp('AREA', (a1 - a0) * .85, -1.7, (-1.5, 0), 3.25, 120, sy=1.4); lamp('AREA', 2 * w - 1.2, -dep + .47, (-dep + .2, 1.5), 2.84, 60, 0)
    if hi: [lamp('AREA', 2 * w - 1.2, -dep + .07, (-dep + .03, z - .35), z + .43, 5.5, 0, sy=.02) for z in (.95, 1.42, 1.89, 2.36)]
    for x in bulbs: lamp('POINT', .045, -1.15, None, 2.44, 190 / len(bulbs), x)
    SH.append(dict(i=i, fr=fr, C=C, N=NN, R=R, w=w, H=H, tone=tone, rooms=ls, pend=pend, sign=sign, door=dx, win=(a0, a1)))
def light(i, a, sign=None, col=None):
    s = SH[i]; c = col or s['col']; s['pend'].color = (*c, 22 * a); s['sign'].color = (*s['tone'], 9 * (a if sign is None else sign))
    for l in s['rooms']: l.energy = l['e'] * a; l.color = c; l.id_data.update_tag()
def up(i, k, a): o = UP[(i, k)]; o.color = (*o.color[:3], .85 * a)
def build(w, h, spp=48, extra=(), limit=30, look=0):
    sc = cy.scene(w, h, spp, bounces=5); SH.clear(); UP.clear(); M.clear(); M.update(_mats()); B.clear(); sc.cycles.transparent_max_bounces = 28; sc.cycles.use_light_tree = True; sc.cycles.sample_clamp_indirect = 3; sc.cycles.sample_clamp_direct = 30
    for n, bv in (('brick', 0), ('stone', .010), ('paint', .006), ('iron', 0), ('goods', 0), ('cloth', 0), ('glass', 0), ('tint', 0), ('liq', 0), ('water', 0), ('paper', 0), ('cap', 0), ('dry', 0), ('steel', 0), ('hide', 0), ('plaster', 0), ('wood', .003), ('top', .006), ('floor', 0), *((f'photo{k}', 0) for k in range(len(G.PHOTOS)))): B[n] = Batch(n, M[n], bv)
    _ground(); _lamps(); tones = [CORAL, ICE, COOL, CORAL, COOL, CORAL, ICE]
    for i, p in enumerate(PLAN[:limit] + list(extra)): _shop(i, p, ('counter', 'tables', 'shelves')[(i * 7 + 1) % 3] if i != 1 else 'counter', tones[(i * 5 + 5) % 7]); SH[i]['col'] = [ROSE, WARM, COOL, ROSE, WARM][i % 5]
    for b in B.values(): b.done()
    wn = sc.world.node_tree.nodes['Background']; wn.inputs[0].default_value = (.20, .42, 1, 1); wn.inputs[1].default_value = .0045
    r = sc.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'; sc.view_layers[0].use_pass_z = True
    return sc
def near():                                             # four more buildings close to the camera (as in tools/films/intros/street_wide.py)
    out = []
    for s, z, w, fl, r in ((-1, 9.7, 3.0, 2, .31), (-1, 3.4, 3.2, 1, .77), (1, 15.6, 3.1, 1, .55), (1, 8.9, 3.3, 2, .13)):
        th = math.atan(slope(z)); ex, ez = mid(z) + s * math.cos(th) * (HALF + 2.6), z - s * math.sin(th) * (HALF + 2.6); q = th - s * .21; nx, nz = -s * math.cos(q), s * math.sin(q); out.append([ex - nx * 4, HILL * z * z, ez - nz * 4, nz, -nx, w, 4.6 + 2.75 * fl + .5, 4.0, 0, r, 0, 0.0])
    return out
def drop(p, t): n = M['road'].node_tree.nodes; [setattr(n['drop'].inputs[k], 'default_value', float(p[k])) for k in range(3)]; n['time'].outputs[0].default_value = max(0.0, t)
