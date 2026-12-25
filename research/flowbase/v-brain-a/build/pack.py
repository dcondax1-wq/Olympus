"""head.npz + brain.npz -> ../shape.js: the points of light, and two light meshes that only say what is in front of what.
Scene units: the head is 2 high, eyes at y = 0, crown at y = 1, x right, z to the viewer.   python pack.py head.npz brain.npz ../shape.js"""
import sys, json, base64, gzip, numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
r = np.random.default_rng(12); D = np.load(sys.argv[1]); B = np.load(sys.argv[2]); H = float(D['H']); eye = {s: D['e' + s].mean(0) for s in 'lr'}
C = np.array([0, eye['l'][1], eye['l'][2] - .40 * H]); K = 2 / H; T = lambda p: (p - C) * K
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def nrm(v, f):
    t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) if f.shape[1] == 4 else f; N = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); o = np.zeros_like(v)
    for j in range(3): np.add.at(o, t[:, j], N)
    return o / (np.linalg.norm(o, axis=1)[:, None] + 1e-12), t, np.linalg.norm(N, axis=1) / 2
def lap(n, t):
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); W = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); W = ((W + W.T) > 0).astype(float); return sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W
def scatter(t, area, w, want, V):
    """points with an even spacing that follows the weight w (per vertex): many candidates, each keeps its place only if no stronger one is nearer than its own spacing"""
    A = area * w[t].mean(1); n = int(want * 5.5); i = r.choice(len(t), n, p=A / A.sum()); u = r.random((n, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; bc = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); P = (V[t[i]] * bc[:, :, None]).sum(1)
    d = np.sqrt(A.sum() / want / np.maximum((w[t[i]] * bc).sum(1), 1e-6)) * .80; alive = np.ones(n, bool); keep = np.zeros(n, bool); pr = r.random(n)
    for _ in range(9):
        ix = np.where(alive)[0]
        if len(ix) < 50: break
        tr = cKDTree(P[ix]); q = min(14, len(ix)); dd, nn = tr.query(P[ix], k=q); near = dd < d[ix][:, None]; best = np.where(near, pr[ix][nn], -1).max(1); win = pr[ix] >= best; keep[ix[win]] = True
        k2 = cKDTree(P[ix[win]]); dw, _ = k2.query(P[ix]); alive[ix] = dw >= d[ix]
    k = np.where(keep)[0]; print('  points', len(k)); return i[k], bc[k]
def at(a, t, i, bc): return (a[t[i]] * (bc[:, :, None] if a.ndim == 2 else bc)).sum(1)
rows = []                                                                                # x y z, closed dx dy dz, n, light, veil, kind, cavity
# ---- skin
v, c, f = T(D['v']), T(D['c']), D['f']; n, t, ar = nrm(v, f); A = lap(len(v), t); q = v
for _ in range(14): q = A @ q
cav = ((q - v) * n).sum(1); cav = np.clip(cav / np.percentile(np.abs(cav), 97), -1, 1)      # + in a hollow, - on a ridge
x, y, z = v.T; ax = np.abs(x)
face = ss(-1.02, -.80, y) * (1 - ss(.30, .62, y)) * ss(-.02, .30, z) * (1 - ss(.55, .78, ax)); fine = np.exp(-((ax - .26) / .17) ** 2 - ((y - .01) / .10) ** 2) + np.exp(-(ax / .24) ** 2 - ((y + .585) / .12) ** 2) * .8 + np.exp(-(ax / .13) ** 2 - ((y + .33) / .10) ** 2) * .5
ear = np.exp(-((ax - .74) / .10) ** 2 - ((y + .16) / .26) ** 2) * (ax > .6); skull = ss(.30, .62, y); body = 1 - ss(-1.35, -1.0, y)
def sky(P, N, occ, bias=.028, G=300, dirs=150):                                                # how much open sky each point sees (0 closed .. 1 open): soft shadow, and what is inside is thrown away
    k = np.arange(dirs) + .5; yy = 1 - 2 * k / dirs; a = k * 2.399963; q = np.sqrt(1 - yy * yy); L = np.stack([np.cos(a) * q, yy, np.sin(a) * q], 1); s = np.zeros(len(P)); tot = np.zeros(len(P))
    for d in L:
        u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); vv = np.cross(d, u); g = lambda p: (np.clip((p @ u / 6.4 + .5) * G, 0, G - 1).astype(int), np.clip((p @ vv / 6.4 + .5) * G, 0, G - 1).astype(int))
        z = np.full(G * G, -9.); i, j = g(occ); np.maximum.at(z, i * G + j, occ @ d); i, j = g(P); c = N @ d; ok = c > 0; vis = (P @ d) > z[i * G + j] - bias - .05 * (1 - np.clip(c, 0, 1)); s[ok] += (c * vis)[ok]; tot[ok] += c[ok]
    return s / np.maximum(tot, 1e-6)
occ = v[::2]; AO = np.zeros(len(v)); sub8 = r.choice(len(v), 60000, replace=False); AO[:] = sky(v[sub8], n[sub8], occ)[cKDTree(np.c_[v[sub8], n[sub8] * .12]).query(np.c_[v, n * .12])[1]]
for _ in range(6): AO = A @ AO
print('  sky', np.percentile(AO, [1, 10, 50, 90]).round(2)); fade = ss(-2.75, -1.35, y) * (1 - ss(1.25, 2.1, ax)); w = (.55 + 1.9 * face * (z > 0) + 3.4 * fine * (z > .2) + 1.2 * ear + .75 * np.clip(np.abs(cav) - .35, 0, 1)) * (1 - .30 * skull) * (1 - .10 * body) * (.06 + .94 * fade)
w[AO < .06] = 0
i, bc = scatter(t, ar, w, 172000, v); P, Q, N, cv, ao = at(v, t, i, bc), at(c, t, i, bc), at(n, t, i, bc), at(cav, t, i, bc), at(AO, t, i, bc); X, Y, Z = P.T; aX = np.abs(X)
browy = .150 + .030 * np.sin(np.clip((aX - .10) / .34, 0, 1) * 2.5) - .05 * ss(.34, .47, aX); th = .026 * (1 - .75 * ss(.26, .47, aX)); brow = np.exp(-((Y - browy) / th) ** 2) * ss(.085, .13, aX) * (1 - ss(.43, .49, aX)) * (Z > .3)
lip = np.clip(1.25 - ((X / .235) ** 2 + ((Y + .585) / (.115 * (1 - .35 * (aX / .235) ** 2))) ** 2), 0, 1) * (Z > .3); lip = np.minimum(1, lip * 3)
veil = ss(.13, .42, Y - .10 * np.clip(-Z + .5, 0, 1.2) * -1 * 1.0) ; veil = np.maximum(veil, ss(.02, .20, Y) * ss(.35, -.05, Z)) if 0 else ss(.02, .50, Y + .26 * np.clip(.62 - Z, 0, 1.0)) ** .8
light = ss(-2.35, -1.05, Y + .10 * np.sin(X * 3 + 1)) ** 1.3 * (1 - ss(1.15, 2.2, aX)); kind = np.where(lip > .5, 1, 0); kind = np.where(brow > r.random(len(X)) * .9 + .15, 2, kind)
cv = np.clip(ao ** 1.25, 0, 1) * (1 - .45 * np.clip(cv, 0, 1)) * (1 + .20 * np.clip(-cv, 0, 1)) * 2 - 1; cv = np.clip(cv, -1, 1); rows.append((P, Q - P, N, light, veil, kind, cv))
# ---- eyes: 3 white, 4 iris, 5 pupil rim; lashes 6
EC = {}
for s in 'lr':
    ev, ef = T(D['e' + s]), D['ef' + s]; en, et, ea = nrm(ev, ef); ce = ev.mean(0); R = np.linalg.norm(ev - ce, axis=1); EC[s] = ce; ew = np.where(en[:, 2] > .1, 1., 0) * (1 + 7 * np.exp(-((np.hypot(ev[:, 0] - ce[0], ev[:, 1] - ce[1])) / .062) ** 2)); i, bc = scatter(et, ea, ew, 2600, ev); p, m = at(ev, et, i, bc), at(en, et, i, bc)
    if s == 'l': ER = float(R.max()); print('  eye radius', ER, ce)
    d = np.hypot(p[:, 0] - ce[0], p[:, 1] - ce[1]); ir = .061; k = np.where(d < ir * .46, 5, np.where(d < ir, 4, 3)); lum = np.where(k == 4, np.clip(1.25 - 1.1 * np.abs(d / ir - .62) / .38, .16, 1.25) * (.8 + .35 * np.cos(np.arctan2(p[:, 1] - ce[1], p[:, 0] - ce[0]) * 23)), 1.); rows.append((p, p * 0, m, lum / 2, p[:, 0] * 0, k, p[:, 0] * 0))
for j in range(4):
    lv = D[f'lash{j}']; a, b = T(lv[:, :3]), T(lv[:, 3:]); q = D[f'lashf{j}']; ln, lt, la = nrm(a, q); up = a[:, 1].mean() > 0
    n1 = 420 if la.sum() > 0 else 0; ii = r.choice(len(lt), n1, p=la / la.sum()); u = r.random((n1, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; bc = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); p, p2 = at(a, lt, ii, bc), at(b, lt, ii, bc); rows.append((p, p2 - p, np.tile([0, .2, .98], (n1, 1)), np.full(n1, .5), np.zeros(n1), np.full(n1, 6), np.zeros(n1)))
P, dQ, N, L, VE, KI, CV = [np.concatenate([a[k] for a in rows]) for k in range(7)]; o = r.permutation(len(P)); P, dQ, N, L, VE, KI, CV = [a[o] for a in (P, dQ, N, L, VE, KI, CV)]
# ---- brain: into the skull
bs, bc0 = np.array([.68, .69, .69]), np.array([0, .36, .115]); bv = B['v'] * bs + bc0; hd = D['v']; hv = T(hd); up = (hv[:, 1] > -.1); dirs = hv[up] - bc0; hr = np.linalg.norm(dirs, axis=1); tr = cKDTree(dirs / hr[:, None]); bd = bv[B['part'] == 0] - bc0; br = np.linalg.norm(bd, axis=1); dd, nn = tr.query(bd / br[:, None]); gap = hr[nn] - br; print('  brain to skin, least', gap.min(), 'at', bv[B['part'] == 0][gap.argmin()], 'median', np.median(gap))
bn, bt, ba = nrm(bv, B['f']); hgt = B['h']; part = B['part']; i, bc = scatter(bt, ba, (.10 + 1.0 * hgt ** 1.5) * np.where(part == 1, 1.5, np.where(part == 2, .8, 1)) * (1 - .6 * ss(.05, .02, np.abs(B['v'][:, 0])) * (part == 0)), 118000, bv)
G = at(B['flat'], bt, i, bc); BP, BN, BH = at(bv, bt, i, bc), at(bn, bt, i, bc), at(hgt, bt, i, bc); PT = part[bt[i][:, 0]]
IDS = ['tape', 'book', 'levels', 'options', 'clock', 'cross', 'fills', 'risk', 'mind', 'news', 'data', 'memory']
gx, gy, gz = np.abs(G[:, 0]), G[:, 1], G[:, 2]; cen = gz - (.02 + .30 * (.55 - gy)) + .040 * np.sin(gy * 15 + 1) + .02 * np.sin(gy * 31); tl = gy + .125 + .30 * (gz - .10)
reg = np.where(cen > 0, np.where(cen < .17, 'fills', np.where(gy - .25 * (gz - .7) < .06, 'risk', np.where(cen < .42, 'cross', 'mind'))), np.where(cen > -.17, 'tape', np.where(gy > .43 - .20 * (gz + .4), 'book', 'levels')))
temporal = (tl < 0) & ~((gz > .52) & (gx < .30)) & (gz < .66); reg = np.where(temporal, np.where(tl > -.21 - .10 * (gz < -.2), 'news', 'memory'), reg); reg = np.where((gz < -.74 - .12 * gy) | ((gz < -.6) & (gy < -.14)), 'data', reg); reg = np.where(PT == 1, 'clock', np.where(PT == 2, 'options', reg))
RG = np.array([IDS.index(a) for a in reg]); print('  regions', {a: int((reg == a).sum()) for a in IDS}); o = r.permutation(len(BP)); BP, BN, BH, RG = BP[o], BN[o], BH[o], RG[o]
# ---- light meshes for depth
hm, hq, hf = T(D['lv'][:, :3]), T(D['lv'][:, 3:]), D['lf']; ht = np.concatenate([hf[:, [0, 1, 2]], hf[:, [0, 2, 3]]])
for s in 'lr':
    ev = T(D['e' + s]); ev = EC[s] + (ev - EC[s]) * .985; ef = D['ef' + s]; ht = np.concatenate([ht, np.concatenate([ef[:, [0, 1, 2]], ef[:, [0, 2, 3]]]) + len(hm)]); hm = np.concatenate([hm, ev]); hq = np.concatenate([hq, ev])
import trimesh
try: low = trimesh.Trimesh(bv, B['f'], process=False).simplify_quadric_decimation(face_count=46000); lv, lf = np.asarray(low.vertices), np.asarray(low.faces)
except Exception as e: print('  no decimation:', e); lv, lf = bv, B['f']
print('  mesh', len(hm), len(ht), len(lv), len(lf))
out, blob = {}, b''
def put(k, a, ty):
    global blob
    blob += b'\0' * (-len(blob) % 4); a = np.asarray(a); out[k] = [ty, len(blob), int(a.size)]; blob += a.astype({'i16': '<i2', 'u16': '<u2', 'i8': 'i1', 'u8': 'u1'}[ty]).tobytes()
Q = 2.75; i16 = lambda p: np.clip(np.round(p / Q * 32767), -32767, 32767); i8 = lambda p: np.clip(np.round(p * 127), -127, 127); u8 = lambda p: np.clip(np.round(p * 255), 0, 255); DQ = .14
put('hp', i16(P), 'i16'); put('hd', i8(dQ / DQ), 'i8'); put('hn', i8(N), 'i8'); put('ha', np.stack([u8(L), u8(VE), KI, np.round(CV * 127) + 128], 1), 'u8')
put('bp', i16(BP), 'i16'); put('bn', i8(BN), 'i8'); put('ba', np.stack([u8(BH), RG], 1), 'u8')
put('mp', i16(hm), 'i16'); put('md', i8((hq - hm) / DQ), 'i8'); put('mi', ht, 'u16' if len(hm) < 65536 else 1 / 0); put('np', i16(lv), 'i16'); put('ni', lf, 'u16' if len(lv) < 65536 else 1 / 0)
print('  closed delta max', np.abs(dQ).max()); meta = {'q': Q, 'dq': DQ, 'ids': IDS, 'eye': [EC['l'].round(4).tolist(), EC['r'].round(4).tolist()], 'eyeR': ER, 'brain': [*bs.tolist(), *bc0.tolist()], 'b': out}
open(sys.argv[3], 'w').write('/* made by build/pack.py, do not edit */window.SHAPE=' + json.dumps(meta) + ';SHAPE.data="' + base64.b64encode(gzip.compress(blob, 9)).decode() + '";'); print('  bytes', len(blob), 'gzip', len(gzip.compress(blob, 9)))
