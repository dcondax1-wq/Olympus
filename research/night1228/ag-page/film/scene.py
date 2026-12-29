"""The Agency roof, rendered: the same house as agency-roof.js (geo.json), in Blender Cycles.
python scene.py <phone|mac> <eve|day> <layers,comma> <scale> <samples> <outdir>
layers: back (town, sky, lawn; the house only throws its shadow), bare (boards), felt, full (every shingle), lit (every shingle, lights on)"""
import bpy, json, math, os, random, sys, time
import numpy as np
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(H + '/geo.json')); K = G['k']; R = random.Random(7)
POSE, LIGHT, LAYERS, SCALE, SPP, OUT = sys.argv[1], sys.argv[2], sys.argv[3].split(','), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
EVE = LIGHT == 'eve'; A = K['A']; SA, CA = math.sin(A), math.cos(A); W, L, EX, LEN, T, RY, RZ, BASE = (K[k] for k in ('W', 'L', 'EX', 'LEN', 'T', 'RY', 'RZ', 'BASE'))
CAM = {'phone': dict(yaw=.34, el=.16, dist=24), 'mac': dict(yaw=.44, el=-.055, dist=23)}[POSE]
WIN = {'phone': dict(house=(-.325, .325, -.525, .125), back=(-.50, .50, -.36, .72)), 'mac': dict(house=(-.32, .345, -.275, .345), back=(-1.10, .56, -.27, .42))}[POSE]
B = lambda p: (p[0], -p[2], p[1])
on = lambda u, v, h: (u, v * SA + h * CA, -v * CA + h * SA)
aim = (0, RY * .46, RZ * .5); D0 = CAM['dist']; yaw = CAM['yaw']; eye = (aim[0] + D0 * math.sin(yaw), aim[1] + D0 * math.sin(CAM['el']), aim[2] + D0 * math.cos(yaw))
fwd, right = Vector((-math.sin(yaw), math.cos(yaw), 0)), Vector((math.cos(yaw), math.sin(yaw), 0))
def spot(tx, d, z=BASE): p = Vector(B(eye)) + fwd * d + right * (tx * d); return Vector((p.x, p.y, z))        # a place on the ground: tx sideways as the camera sees it, d away

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection
# ---------------------------------------------------------------- materials
def mat(name, f, fog=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); N = Nodes(t); s = f(N)
    if fog:
        cd = N('ShaderNodeCameraData'); k = N.math('SUBTRACT', 1, N.math('POWER', 2.718, N.math('MULTIPLY', cd.outputs['View Distance'], -FOGK))); e = N('ShaderNodeEmission', Color=(*FOGC, 1), Strength=FOGS); mx = N('ShaderNodeMixShader', Fac=k); t.links.new(s, mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); s = mx.outputs[0]
    t.links.new(s, o.inputs['Surface']); return m
class Nodes:
    def __init__(s, t): s.t = t
    def __call__(s, kind, _set=None, **k):
        n = s.t.nodes.new(kind)
        for a, b in (_set or {}).items(): setattr(n, a, b)
        for a, b in k.items(): s.put(n.inputs[a.replace('_', ' ')], b)
        return n
    def put(s, i, b):
        if isinstance(b, bpy.types.NodeSocket): s.t.links.new(b, i)
        elif isinstance(b, bpy.types.Node): s.t.links.new(b.outputs[0], i)
        else: i.default_value = b
    def math(s, op, a, b=0, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def noise(s, scale, detail=3, vec=None, rough=.5):
        n = s('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
        if vec is not None: s.put(n.inputs['Vector'], vec)
        return n.outputs[0]
    def obj(s): return s('ShaderNodeTexCoord').outputs['Object']
    def uv(s): return s('ShaderNodeUVMap').outputs[0]
    def scaled(s, v, x): n = s('ShaderNodeMapping'); s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = x if isinstance(x, tuple) else (x, x, x); return n.outputs[0]
    def mix(s, f, a, b, how='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = how; s.put(n.inputs[0], f); c = lambda x: (*x, 1) if isinstance(x, tuple) and len(x) == 3 else x; s.put(n.inputs[6], c(a)); s.put(n.inputs[7], c(b)); return n.outputs[2]
    def ramp(s, f, a, b): n = s('ShaderNodeMapRange'); s.put(n.inputs['Value'], f); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; n.interpolation_type = 'SMOOTHSTEP'; return n.outputs[0]
    def bump(s, h, k, d=.02, n=None): b = s('ShaderNodeBump', Strength=k, Distance=d, Height=h); (n is not None) and s.put(b.inputs['Normal'], n); return b.outputs[0]
    def bevel(s, r=.012): b = s('ShaderNodeBevel', {'samples': 4}, Radius=r); return b.outputs[0]
    def img(s, f, vec, data=False):
        n = s('ShaderNodeTexImage'); n.image = bpy.data.images.load(H + '/tex/' + f, check_existing=True); s.put(n.inputs['Vector'], vec)
        if data: n.image.colorspace_settings.name = 'Non-Color'
        return n.outputs[0]
    def attr(s, n): return s('ShaderNodeAttribute', {'attribute_name': n}).outputs['Fac']
    def pbr(s, **k): return s('ShaderNodeBsdfPrincipled', **k).outputs[0]
    def dirt(s, c, k=.5, d=.5): a = s('ShaderNodeAmbientOcclusion', {'samples': 4}, Distance=d); return s.mix(s.math('MULTIPLY', s.math('SUBTRACT', 1, a.outputs['AO']), k), c, (.05, .045, .04))
FOGC, FOGS, FOGK = ((.52, .20, .22), .20, .0036) if EVE else ((.60, .78, 1.0), .95, .0015)
WARM = (1.0, .30, .17)                                                                                            # coral light, never yellow
trim = mat('trim', lambda N: N.pbr(Base_Color=N.dirt(N.mix(N.noise(9, 4, N.obj()), (.78, .78, .77), (.66, .66, .65)), .55, .35), Roughness=.45, Normal=N.bump(N.noise(60, 2, N.obj()), .12, .004, N.bevel(.014))))
siding = mat('siding', lambda N: N.pbr(Base_Color=N.dirt(N.mix(N.noise(3, 5, N.scaled(N.obj(), (1, 1, 7))), (.070, .125, .180), (.115, .185, .245)), .6, .4), Roughness=.55, Normal=N.bump(N.noise(26, 4, N.scaled(N.obj(), (.35, .35, 5))), .25, .01, N.bevel(.008))))
def wood(N):
    u = N.uv(); r = N.attr('r'); c = N.img('fgw_diff.jpg', u); c = N('ShaderNodeHueSaturation', Saturation=.92, Value=N.math('ADD', 1.5, N.math('MULTIPLY', r, 1.9)), Color=c).outputs[0]; c = N.mix(.40, c, N.mix(r, (.27, .145, .080), (.50, .315, .195)))
    c = N.mix(N.math('MULTIPLY', N.ramp(N.noise(2.1, 5, N.obj()), .52, .74), .42), c, (.13, .076, .052)); g = N.noise(30, 5, N.scaled(u, (1, 16, 1)))
    c = N.mix(N.math('MULTIPLY', N.ramp(g, .48, .66), .5), c, (.11, .060, .036)); return N.pbr(Base_Color=N.dirt(c, .55, .10), Roughness=.72, Normal=N.bump(N.math('ADD', g, N.img('fgw_nor_gl.jpg', u, True)), .35, .012, N.bevel(.010)))
deck = mat('deck', wood)
felt = mat('felt', lambda N: N.pbr(Base_Color=N.mix(N.noise(70, 3, N.obj()), (.030, .032, .038), (.060, .062, .070)), Roughness=.62, Normal=N.bump(N.math('ADD', N.math('MULTIPLY', N.noise(1.3, 3, N.scaled(N.obj(), (1, 2.6, 2.6))), 7), N.math('MULTIPLY', N.noise(90, 2, N.obj()), .4)), .32, .02)))
def shingle(N, fog=False):
    o = N.obj(); r, r2 = N.attr('r'), N.attr('q'); g = N('ShaderNodeTexVoronoi', Scale=58); N.put(g.inputs['Vector'], o); gr = N('ShaderNodeSeparateColor', Color=g.outputs['Color']).outputs
    c = N.mix(N.ramp(r, .12, .92), (.055, .060, .072), (.190, .188, .192)); c = N.mix(N.math('MULTIPLY', N.ramp(r2, .62, .98), .6), c, (.215, .165, .145)); c = N.mix(N.math('MULTIPLY', N.ramp(r2, .32, .02), .55), c, (.075, .105, .155))
    c = N.mix(N.ramp(gr[0], .78, 1.04), c, (.34, .33, .33)); c = N.mix(N.ramp(gr[1], .72, .96), c, (.018, .019, .024)); c = N.mix(N.math('MULTIPLY', N.ramp(N.noise(1.1, 4, o), .5, .8), .25), c, (.05, .048, .05))
    return N.pbr(Base_Color=c, Roughness=.86, Normal=N.bump(N.math('MULTIPLY', g.outputs['Distance'], 1), .75, .03, N.bump(N.noise(5, 3, o), .25, .04, N.bevel(.012))))
shing = mat('shingle', shingle)
brick = mat('brick', lambda N: N.pbr(Base_Color=N.dirt(N('ShaderNodeHueSaturation', Saturation=1.0, Value=.50, Color=N.mix(.35, N.img('brick_wall_006_diff.jpg', N.scaled(N.uv(), .40)), (.42, .10, .065))).outputs[0], .5, .3), Roughness=.85, Normal=N.bump(N.img('brick_wall_006_diff.jpg', N.scaled(N.uv(), .40), True), .5, .03, N.bevel(.02))))
stone = mat('stone', lambda N: N.pbr(Base_Color=N.dirt(N.mix(N.noise(12, 5, N.obj()), (.30, .29, .29), (.44, .43, .42)), .6, .3), Roughness=.9, Normal=N.bump(N.noise(40, 4, N.obj()), .3, .02, N.bevel(.02))))
dark = mat('dark', lambda N: N.pbr(Base_Color=(.012, .012, .014, 1), Roughness=.9))
def paint(a, b, louver=0): return lambda N: N.pbr(Base_Color=N.mix(N.noise(8, 3, N.obj()), a, b), Roughness=.38, Normal=N.bump(N('ShaderNodeTexWave', {'bands_direction': 'Z', 'wave_profile': 'SAW'}, Scale=louver).outputs[1], .9, .03, N.bevel(.01)) if louver else N.bump(N.noise(40, 2, N.obj()), .1, .004, N.bevel(.014)))
door = mat('door', paint((.36, .035, .022), (.44, .050, .032))); shut = mat('shutter', paint((.016, .020, .030), (.026, .031, .045), 3.4)); steel = mat('steel', lambda N: N.pbr(Base_Color=(.62, .63, .65, 1), Metallic=.9, Roughness=.36))
LITV = None
def pane(N):
    global LITV
    s = N('ShaderNodeSeparateXYZ'); N.put(s.inputs[0], N.uv()); x = N.math('FRACT', N.math('DIVIDE', s.outputs[0], 1)); y = s.outputs[1]; e = N.math('ABSOLUTE', N.math('SUBTRACT', x, .5)); fold = N.math('MULTIPLY', N.math('SINE', N.math('MULTIPLY', x, 74)), .5)
    cur = N.ramp(e, .24, .27); lampd = N.math('SQRT', N.math('ADD', N.math('POWER', N.math('SUBTRACT', x, .5), 2), N.math('MULTIPLY', N.math('POWER', N.math('SUBTRACT', y, .30), 2), 1.6)))
    room = N.mix(N.ramp(lampd, .62, .05), (.14, .020, .012), (1.0, .32, .19)); room = N.mix(cur, room, N.mix(N.math('ADD', .5, fold), (.46, .095, .055), (.92, .27, .165))); room = N.mix(N.ramp(y, .10, .03), room, (.09, .02, .015)); off = N.mix(cur, (.010, .012, .018), N.mix(N.math('ADD', .5, fold), (.13, .135, .15), (.26, .27, .29)))
    LITV = N('ShaderNodeValue'); LITV.outputs[0].default_value = 0; p = N('ShaderNodeBsdfPrincipled', Base_Color=off, Roughness=.045, Specular_IOR_Level=.9, Emission_Color=room, Emission_Strength=LITV.outputs[0], Normal=N.bump(N.noise(1.7, 1, N.obj()), .05, .05)); p.inputs['Coat Weight'].default_value = .6; p.inputs['Coat Roughness'].default_value = .02; return p.outputs[0]
glass = mat('glass', pane)
lawn = mat('lawn', lambda N: N.pbr(Base_Color=N.mix(.55, N('ShaderNodeHueSaturation', Hue=.53, Saturation=1.1, Value=.70, Color=N.img('leafy_grass_diff.jpg', N.scaled(N.obj(), .28))).outputs[0], N.mix(N.noise(.35, 6, N.obj()), (.022, .062, .020), (.060, .125, .036))), Roughness=.95, Normal=N.bump(N.noise(9, 6, N.obj()), .8, .12)), True)
path = mat('path', lambda N: N.pbr(Base_Color=N.mix(N.noise(5, 6, N.obj()), (.22, .215, .21), (.33, .32, .31)), Roughness=.9), True)
hill = [mat(f'hill{i}', lambda N, c=c: N.pbr(Base_Color=N.mix(N.noise(.03, 8, N.obj()), c, tuple(x * 1.5 for x in c)), Roughness=1), True) for i, c in enumerate([(.030, .036, .030), (.036, .036, .040)])]
slate = mat('slate', lambda N: N.pbr(Base_Color=N.mix(N.noise(1.4, 5, N.obj()), (.035, .040, .050), (.075, .080, .092)), Roughness=.6), True)
slate2 = mat('slate2', lambda N: N.pbr(Base_Color=N.mix(N.noise(1.4, 5, N.obj()), (.060, .050, .050), (.11, .095, .092)), Roughness=.8), True)
walls = [mat(f'wall{i}', lambda N, c=c: N.pbr(Base_Color=N.mix(N.noise(.8, 5, N.obj()), c, tuple(x * .78 for x in c)), Roughness=.8), True) for i, c in enumerate([(.62, .61, .60), (.26, .10, .075), (.33, .31, .30), (.20, .27, .32), (.36, .15, .11)])]
glow = mat('glow', lambda N: N('ShaderNodeEmission', Color=(*WARM, 1), Strength=1.9).outputs[0] if EVE else N.pbr(Base_Color=(.05, .06, .08, 1), Roughness=.2), True); black = mat('hole', lambda N: N.pbr(Base_Color=(.03, .035, .045, 1), Roughness=.25), True)

# ---------------------------------------------------------------- shapes
def mesh(name, V, F, m, uv=None, attrs=None, grp='house'):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(m)
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.array(uv, 'f').ravel())
    for k, v in (attrs or {}).items(): a = me.attributes.new(k, 'FLOAT', 'FACE'); a.data.foreach_set('value', np.array(v, 'f'))
    o = bpy.data.objects.new(name, me); col.objects.link(o); GR.setdefault(grp, []).append(o); return o
GR = {}; BOX = [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6), (2, 3, 1, 0)]
class Heap:                                                                                                      # many boxes in one mesh
    def __init__(s): s.V, s.F, s.U, s.a, s.b = [], [], [], [], []
    def box(s, o, x, y, z, uv=None, r=0, q=0):
        n = len(s.V); o, x, y, z = map(Vector, (o, x, y, z)); s.V += [tuple(o + x * (i & 1) + y * (i >> 1 & 1) + z * (i >> 2 & 1)) for i in range(8)]
        for f in BOX:
            s.F.append([n + i for i in f]); s.a.append(r); s.b.append(q)
            for i in f: s.U.append(uv(i & 1, i >> 1 & 1, i >> 2 & 1) if uv else (0, 0))
    def done(s, name, m, grp='house'): return mesh(name, s.V, s.F, m, s.U, {'r': s.a, 'q': s.b}, grp)
O3 = lambda u, v, h: Vector(B(on(u, v, h))); EU, EV, EH = O3(1, 0, 0), O3(0, 1, 0), O3(0, 0, 1)

by = {}
for q in G['quads']: by.setdefault((int(q['m']), q['cap']), []).append(q)
def quads(k, name, m, grp='house'):
    V, F, U = [], [], []
    for q in by.get(k, []): n = len(V); V += [B(p) for p in q['p']]; F.append([n, n + 1, n + 2, n + 3]); U += q['uv']
    return mesh(name, V, F, m, U, grp=grp)
quads((2, 0), 'trim', trim); quads((4, 0), 'panes', glass); quads((5, 0), 'brick', brick); quads((10, 0), 'stone', stone); quads((6, 0), 'ladder', steel, 'ladder')
dq = [q for q in by[(8, 0)]]; V = lambda q: [B(p) for p in q['p']]
for nm, m, test in (('door', door, lambda q: all(.80 < p[0] < 2.0 for p in q['p'])), ('shutters', shut, lambda q: not all(.80 < p[0] < 2.0 for p in q['p']))):
    v, f = [], []
    for q in dq:
        if test(q): n = len(v); v += V(q); f.append([n, n + 1, n + 2, n + 3])
    mesh(nm, v, f, m)
wz = -.60; wx = W / 2 + .10 - .42; bz = 2 * RZ + .60
# window bars, door panels, a knob, a lamp, a step
h = Heap(); jb = lambda hp, x, y, z, a, b, c, **k: hp.box(B((x, y, z)), B((a, 0, 0)), B((0, 0, c)), B((0, b, 0)), **k)
for cx in (-3.55, -1.05, 3.75): jb(h, cx - .024, -2.12, wz + .072, .048, 1.46, .028); jb(h, cx - .55, -2.12 + .70, wz + .072, 1.10, .055, .036); jb(h, cx - .72, -2.29, wz, 1.44, .07, .16); jb(h, cx - .70, -.60 + .05, wz, 1.40, .09, .12)
h.done('bars', trim); h = Heap()
for px in (.96, 1.44): jb(h, px, BASE + .22, wz + .106, .40, .72, .022); jb(h, px, BASE + 1.10, wz + .106, .40, .86, .022)
h.done('panels', door); h = Heap(); jb(h, 1.84, BASE + 1.00, wz + .10, .05, .05, .09); jb(h, .60, BASE - .02, wz + .08, 1.6, .16, .9); h.done('step', stone)
for s in (1, -1):
    h = Heap(); gx = s * (wx + .075); jb(h, gx - .02, 2.55, RZ - .024, .04, 1.70, .048); jb(h, gx - .02, 3.38, RZ - .575, .04, .055, 1.15); jb(h, gx - .02, -2.0, RZ - .024, .04, 1.5, .048); jb(h, gx - .02, -1.28, RZ - .575, .04, .055, 1.15); h.done('gbars', trim)
# clapboards: every board leans out a little at the bottom
def boards(y0, y1, a, b, out, nm):
    V, F = [], []; step = .165; y = y0
    while y < y1 - .01:
        t = min(y + step, y1); (za0, za1), (zb0, zb1) = a(y), a(t)
        n = len(V); V += [out(za0, y, .045), out(za1, y, .045), out(zb1, t, .006), out(zb0, t, .006), out(za0, y, 0), out(za1, y, 0)]; F += [[n, n + 1, n + 2, n + 3], [n + 4, n + 5, n + 1, n]]; y = t
    mesh(nm, V, F, siding)
boards(BASE, -.44, lambda y: (-wx, wx), None, lambda u, y, d: B((u, y, wz + d - .012)), 'front')
top = RY - .42; y1 = -.30
for s in (1, -1): boards(BASE, top, lambda y: (wz, bz) if y <= y1 else (wz + (RZ - wz) * (y - y1) / (top - y1), bz + (RZ - bz) * (y - y1) / (top - y1)), None, lambda u, y, d, s=s: B((s * (wx + d - .012), y, u)), 'gable')
q = by[(3, 0)]; mesh('core', [B((p[0] * (.998 if abs(p[0]) > wx - .01 else 1), p[1], p[2] - (.02 if abs(p[2] - wz) < .001 else 0))) for x in q for p in x['p']], [[i * 4 + j for j in range(4)] for i in range(len(q))], siding)
# downspout at the right corner
h = Heap(); jb(h, wx + .05, BASE, wz + .10, .16, -BASE - .55, .13); h.done('spout', trim)
# the boards of the deck
E = W / 2 + .10; h = Heap(); nails = Heap(); v = -.02; row = 0
while v < L - .01:
    bw = min(.44, L - v); u = -E - R.random() * 2.6
    while u < E:
        ln = 2.6 + R.random() * 2.2; a, b = max(u, -E), min(u + ln, E)
        if b - a > .05:
            r, ou, ov, dz = R.random(), R.random() * 5, R.random() * 5, R.random() * .010; w0 = bw - .016
            h.box(O3(a + .006, v + .008, -.09), EU * (b - a - .012), EV * w0, EH * (.09 - dz), lambda i, j, k, a=a, b=b, ou=ou, ov=ov: (ov + (j * w0 + (1 - k) * .1) * .22, ou + (a + i * (b - a)) * .22), r)
            for nu in (a + .09, b - .09): [nails.box(O3(nu - .016, v + bw * j - .016, -.02), EU * .032, EV * .032, EH * .024) for j in (.24, .76)]
        u += ln
    v += bw; row += 1
h.done('deck', deck, 'deck'); nails.done('nails', dark, 'deck')
mesh('sheet', [B(on(-E, -.02, -.10)), B(on(E, -.02, -.10)), B(on(E, L, -.10)), B(on(-E, L, -.10))], [[0, 1, 2, 3]], dark)
V, F = [], []; nu, nv = 90, 70
for j in range(nv + 1):
    for i in range(nu + 1): V.append(B(on(-E + 2 * E * i / nu, -.02 + (L + .02) * j / nv, .012)))
F = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]; o = mesh('felt', V, F, felt, grp='felt'); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
h = Heap(); [h.box(O3(-E, k * 1.32 + .02, .012), EU * 2 * E, EV * .9, EH * .016) for k in range(7)]; h.done('laps', felt, 'felt')
# every shingle, exactly where agency-roof.js puts it
h = Heap(); fr = lambda x: x - math.floor(x); I = G['I']
for i in range(0, len(I), 6):
    a, b, r_, k, x, kind = I[i:i + 6]; t = T * (1 + .65 * (1 if fr(x * 7.3) >= .52 else 0)); lip = .05 * fr(x * 3.1) - .01; P = []
    n = len(h.V); tw = (R.random() - .5) * .010; ln = min(LEN, L - r_ * EX + lip - .02)
    for c in range(8):
        px, py, pz = c & 1, c >> 1 & 1, c >> 2 & 1; h.V.append(tuple(O3(a + .012 + (b - a - .024) * px, r_ * EX - lip + py * ln, T * 1.85 * (1 - py) + pz * (t * (1 - py) + T * .8 * py) + tw * (px - .5))))
    for f in BOX: h.F.append([n + j for j in f]); h.a.append(x); h.b.append(fr(x * 13.7 + .31)); h.U += [(0, 0)] * 4
h.done('shingles', shing, 'full')
h = Heap(); u = -E - .10
while u < E + .05:                                                                                               # the ridge caps
    w = .62
    for s in (1, -1): h.box(Vector(B((u, RY + .10 + .03 * R.random(), RZ))), EU * w, Vector(B((0, -.36 * SA, s * .36 * CA))), Vector(B((0, .05, s * .03))), r=R.random(), q=R.random())
    u += .50
h.done('caps', shing, 'full')
quads((9, 0), 'far', shing)
# ---------------------------------------------------------------- the town
def fan(*a, **k): return mesh(*a, grp='town', **k)
fan('ground', [tuple(spot(x, d, BASE - .004 * 0)) for x, d in ((-3, -10), (3, -10), (3, 1400), (-3, 1400))], [[0, 1, 2, 3]], lawn)
p0 = Vector(B((1.4, BASE + .012, wz + 1.0))); fan('walk', [tuple(p0 + Vector((-.6, 0, 0))), tuple(p0 + Vector((.6, 0, 0))), tuple(p0 + Vector((.6, -14, 0))), tuple(p0 + Vector((-.6, -14, 0)))], [[0, 1, 2, 3]], path)
def ridge(d, h0, amp, m, seed):
    V, F, n = [], [], 220; rr = random.Random(seed); ph = [(rr.random() * 6.28, rr.uniform(.7, 1.3)) for _ in range(6)]
    for i in range(n + 1): tx = -1.6 + 3.2 * i / n; hh = h0 + amp * sum(math.sin(tx * f * 2.2 ** j * 1.7 + p) * .52 ** j for j, (p, f) in enumerate(ph)); V += [tuple(spot(tx, d, BASE)), tuple(spot(tx, d + 300, eye[1] + d * hh))]
    fan('hill', V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(n)], m)
ridge(1500, .030, .0085, hill[1], 3); ridge(700, .006, .0055, hill[0], 5)
def gable(c, ang, w, l, hh, rh, m, rm, lit=.35):
    rot = Matrix.Rotation(ang, 3, 'Z'); P = lambda x, y, z: tuple(c + rot @ Vector((x, y, z))); a, b = w / 2, l / 2
    fan('h', [P(-a, -b, 0), P(a, -b, 0), P(a, b, 0), P(-a, b, 0), P(-a, -b, hh), P(a, -b, hh), P(a, b, hh), P(-a, b, hh), P(0, -b, hh + rh), P(0, b, hh + rh)], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 8], [6, 7, 9]], m)
    e = .4; fan('r', [P(-a - e, -b - e, hh - e * rh / a), P(0, -b - e, hh + rh), P(0, b + e, hh + rh), P(-a - e, b + e, hh - e * rh / a), P(a + e, -b - e, hh - e * rh / a), P(a + e, b + e, hh - e * rh / a)], [[0, 1, 2, 3], [1, 4, 5, 2]], rm)
    for side in (0, 1, 2, 3):
        L_ = l if side % 2 else w; n = max(2, int(L_ / 2.4))
        for fl in range(max(1, int(hh / 3))):
            for i in range(n):
                x = -L_ / 2 + L_ * (i + .5) / n; z = 1.0 + fl * 3; g = lambda dx, dz: (P(x + dx, -b - .03, z + dz) if side == 0 else P(a + .03, x + dx, z + dz) if side == 1 else P(-x - dx, b + .03, z + dz) if side == 2 else P(-a - .03, -x - dx, z + dz))
                fan('w', [g(-.45, 0), g(.45, 0), g(.45, 1.5), g(-.45, 1.5)], [[0, 1, 2, 3]], glow if R.random() < lit else black)
def church(tx, d, H_, m, rm, body=1):
    base = spot(tx, d); g = eye[1] - BASE; tot = g + H_ * d; w = tot * .135; th = tot * .56; ang = yaw + R.uniform(-.35, .35); rot = Matrix.Rotation(ang, 3, 'Z'); P = lambda x, y, z: base + rot @ Vector((x, y, z))
    def blk(w_, z0, z1, mm): hp = Heap(); hp.box(P(-w_ / 2, -w_ / 2, z0), rot @ Vector((w_, 0, 0)), rot @ Vector((0, w_, 0)), Vector((0, 0, z1 - z0))); hp.done('t', mm, 'town')
    blk(w, 0, th * .76, m); blk(w * 1.16, th * .745, th * .775, walls[0]); blk(w * .84, th * .77, th * .97, m); blk(w * 1.04, th * .96, th * .99, walls[0])
    for k in range(4):
        r2 = Matrix.Rotation(ang + k * math.pi / 2, 3, 'Z'); f = lambda x, z, o: tuple(base + r2 @ Vector((x, -o, z)))
        for x0 in (-.17, .17): fan('b', [f((x0 - .10) * w, th * .80, w * .425), f((x0 + .10) * w, th * .80, w * .425), f((x0 + .10) * w, th * .92, w * .425), f((x0 - .10) * w, th * .92, w * .425)], [[0, 1, 2, 3]], glow)
        fan('b', [f(-.10 * w, th * .46, w * .505), f(.10 * w, th * .46, w * .505), f(.10 * w, th * .62, w * .505), f(-.10 * w, th * .62, w * .505)], [[0, 1, 2, 3]], black)
    n = 8; rr = w * .47; V = [tuple(P(rr * math.cos(i * math.pi / 4 + .39), rr * math.sin(i * math.pi / 4 + .39), th * .985)) for i in range(n)] + [tuple(P(0, 0, tot))]; fan('s', V, [[i, (i + 1) % n, n] for i in range(n)], rm); hp = Heap(); hp.box(P(-.10, -.10, tot - .4), (.2, 0, 0), (0, .2, 0), (0, 0, tot * .05)); hp.done('f', steel, 'town')
    if body: gable(base + rot @ Vector((0, w * 1.9, 0)), ang, w * 1.7, w * 3.0, tot * .20, tot * .13, m, rm, .2)
cx, sp = (-.075, 1.0) if POSE == 'phone' else (-.274, .62)
for dx, d, hh, m, rm in ((-.108, 150, .088, 1, slate), (-.052, 172, .132, 0, slate), (.004, 160, .083, 2, slate2), (.050, 185, .142, 0, slate), (.106, 165, .076, 4, slate)): church(cx + dx * sp, d, hh * (1 if POSE == 'phone' else 1.12), walls[m], rm)
for i in range(74 if POSE == 'phone' else 120):
    d = R.uniform(46, 170) if POSE == 'phone' else R.uniform(100, 260); tx = R.uniform(-1.25, .75)
    if POSE == 'phone' and abs(tx) < .26 and d < 60: continue
    gable(spot(tx, d), yaw + R.choice((0, math.pi / 2)) + R.uniform(-.2, .2), R.uniform(7, 9.5), R.uniform(9, 14), R.choice((3.2, 5.6, 5.8)), R.uniform(2.6, 3.6), R.choice(walls), R.choice((slate, slate2)), .42)
# trees: three free models (Poly Haven, CC0), many copies
protos = []
def fogged(m):
    t = m.node_tree; o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not o or not o.inputs[0].links: return
    s = o.inputs[0].links[0].from_socket; N = Nodes(t); cd = N('ShaderNodeCameraData'); k = N.math('SUBTRACT', 1, N.math('POWER', 2.718, N.math('MULTIPLY', cd.outputs['View Distance'], -FOGK))); e = N('ShaderNodeEmission', Color=(*FOGC, 1), Strength=FOGS); mx = N('ShaderNodeMixShader', Fac=k); t.links.new(s, mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
for a in ('island_tree_02', 'shrub_02'):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{H}/models/{a}/{a}.gltf'); new = [o for o in bpy.data.objects if o not in old]; ms = [o for o in new if o.type == 'MESH']; bpy.context.view_layer.update()
    lo = min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in ms); hi = max(max((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in ms); wd = max(max((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in ms) - min(min((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in ms)
    biggest = max(ms, key=lambda o: len(o.data.polygons)); print(a, len(ms), 'height', round(hi - lo, 2), 'wide', round(wd, 2), 'faces', [len(o.data.polygons) for o in ms]); c = bpy.data.collections.new(a)
    use = ms if a == 'island_tree_02' else [biggest]
    if len(use) == 1: b = use[0]; mw = b.matrix_world; lo = min((mw @ Vector(p)).z for p in b.bound_box); hi = max((mw @ Vector(p)).z for p in b.bound_box); cen = mw @ (sum((Vector(p) for p in b.bound_box), Vector()) / 8); off = Vector((cen.x, cen.y, lo))
    else: off = Vector((0, 0, lo))
    for o in new:
        for cc in list(o.users_collection): cc.objects.unlink(o)
    for o in use:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix.Translation(-off) @ mw; c.objects.link(o)
        for s in o.material_slots: fogged(s.material) if s.material and not s.material.get('f') else None; s.material['f'] = 1
    protos.append((c, hi - lo))
def tree(p, hgt, which=None):
    c, h0 = protos[which if which is not None else (0 if R.random() < .7 else 1)]; o = bpy.data.objects.new('tree', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; k = hgt / h0; o.scale = (k * R.uniform(.9, 1.25), k * R.uniform(.9, 1.25), k); o.rotation_euler = (0, 0, R.random() * 6.28); o.location = p; col.objects.link(o); GR.setdefault('town', []).append(o)
for i in range(620):
    d = (34 if POSE == 'phone' else 82) + 340 * R.random() ** 1.5; tx = R.uniform(-1.35, .85)
    if d < 52 and -.42 < tx < .40: continue
    if POSE == 'mac' and d < 150 and R.random() < .25: continue
    tree(spot(tx, d), R.uniform(6.5, 11.5) * (1 if d < 150 else 1.15))
for x, z, s, w_ in ((8.6, -9.0, 2.4, 1), (-8.4, -9.0, 2.4, 1)): tree(Vector(B((x, BASE, z))), s, w_)
# ---------------------------------------------------------------- light
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); N = Nodes(t); f = 'belfast_sunset_puresky.hdr' if EVE else 'kloofendal_48d_partly_cloudy_puresky.hdr'
im = bpy.data.images.load(H + '/tex/' + f); wpx, hpx = im.size; a = np.empty(wpx * hpx * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(hpx, wpx, 4)[..., :3].sum(2); a = a[hpx // 2:]; u = (np.convolve(a.sum(0), np.ones(41), 'same').argmax() + .5) / wpx; phi = -(u - .5) * 2 * math.pi
mid = {('phone', 1): .605, ('mac', 1): .585, ('phone', 0): .425, ('mac', 0): .420}[(POSE, int(EVE))]; phi = -(mid - .5) * 2 * math.pi; want = math.pi / 2 + yaw + math.atan(.02 if POSE == 'phone' else .22)
m = N('ShaderNodeMapping'); m.inputs['Rotation'].default_value = (0, 0, -(want - phi)); N.put(m.inputs['Vector'], N('ShaderNodeTexCoord').outputs['Generated']); e = N('ShaderNodeTexEnvironment'); e.image = im; N.put(e.inputs['Vector'], m)
gen = N('ShaderNodeSeparateXYZ'); N.put(gen.inputs[0], N('ShaderNodeTexCoord').outputs['Generated']); cr = N('ShaderNodeValToRGB'); N.put(cr.inputs[0], gen.outputs[2]); el = cr.color_ramp.elements
ST = [(0, (1.0, .30, .19)), (.055, (.86, .27, .24)), (.13, (.42, .17, .24)), (.23, (.140, .105, .20)), (.37, (.050, .058, .125)), (.62, (.012, .018, .045))] if EVE else [(0, (.95, .95, .97)), (.09, (.66, .82, 1.0)), (.28, (.36, .60, 1.0)), (.62, (.21, .45, .98))]
while len(el) < len(ST): el.new(.5)
for q, (at, c_) in zip(el, ST): q.position = at; q.color = (*c_, 1)
lum = N('ShaderNodeRGBToBW', Color=e.outputs[0]).outputs[0]; k = N.math('POWER', N.math('MULTIPLY', lum, .85 if EVE else .60), .62 if EVE else .34); see = N('ShaderNodeVectorMath', {'operation': 'SCALE'}); N.put(see.inputs[0], cr.outputs[0]); N.put(see.inputs['Scale'], N.math('MULTIPLY', k, 1.0 if EVE else 1.12))
sky = N.mix(.18 if EVE else .20, see.outputs[0], N.mix(1, e.outputs[0], (.5, .42, .5) if EVE else (.9, .9, .9), 'MULTIPLY')); b1 = N('ShaderNodeBackground', Strength=.34 if EVE else .55, Color=e.outputs[0]); b2 = N('ShaderNodeBackground', Strength=1.05 if EVE else 1.75, Color=sky); mx = N('ShaderNodeMixShader', Fac=N('ShaderNodeLightPath').outputs['Is Camera Ray']); t.links.new(b1.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2])
o = N('ShaderNodeOutputWorld'); t.links.new(mx.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
def sun(d, c, e_, ang): l = bpy.data.lights.new('sun', 'SUN'); l.color = c; l.energy = e_; l.angle = ang; o = bpy.data.objects.new('sun', l); o.rotation_euler = Vector(B(d)).to_track_quat('Z', 'Y').to_euler(); col.objects.link(o)
if EVE: sun((-1, .40, .34), (1.0, .40, .28), 5.6, .035); sun((.55, .9, .8), (.36, .50, 1.0), .16, .6)
else: sun((-1, .95, .62), (1.0, .95, .90), 5.2, .012)
porch = bpy.data.lights.new('in', 'AREA'); porch.color = WARM; porch.energy = 0; porch.size = 3
P_ = []
for cx_ in (-3.55, -1.05, 1.4, 3.75): l = bpy.data.lights.new('win', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 1.1, 1.4; l.color = WARM; l.energy = 0; o = bpy.data.objects.new('win', l); o.location = B((cx_, -1.40, wz + .16)); o.rotation_euler = (math.radians(90), 0, 0); o.visible_camera = False; o.visible_glossy = False; col.objects.link(o); P_.append(l)
# ---------------------------------------------------------------- the camera and the pictures
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); col.objects.link(co); sc.camera = co; co.location = B(eye); co.rotation_euler = (math.pi / 2, 0, yaw); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.clip_end = 5000; c.clip_start = .1
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transparent_max_bounces = 12; cy.sample_clamp_indirect = 6; sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if EVE else 'AgX - High Contrast'; sc.view_settings.exposure = -.28 if EVE else .55
def show(g, on_, cam=True):
    for o in GR.get(g, []): o.hide_render = not on_; o.visible_camera = cam
for ly in LAYERS:
    back = ly == 'back'; x0, x1, y0, y1 = WIN['back' if back else 'house']; ww = x1 - x0; c.lens = 36 / ww; c.shift_x = (x0 + x1) / 2 / ww; c.shift_y = (y0 + y1) / 2 / ww; px = SCALE * (.62 if back else 1)
    sc.render.resolution_x = round(ww * px); sc.render.resolution_y = round((y1 - y0) * px); sc.render.film_transparent = not back
    show('house', True, not back); show('ladder', True, False); show('town', True, back); show('deck', ly in ('bare', 'back'), not back); show('felt', ly == 'felt', True); show('full', ly in ('full', 'lit'), True)
    LITV.outputs[0].default_value = (1.05 if EVE else 1.2) if ly == 'lit' else 0
    for l in P_: l.energy = (4.5 if EVE else 2) if ly == 'lit' else 0
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = f'{OUT}/{POSE}-{LIGHT}-{ly}.png'; s = time.time(); bpy.ops.render.render(write_still=True); print('DONE', POSE, LIGHT, ly, sc.render.resolution_x, sc.render.resolution_y, round(time.time() - s), 's', flush=True)
