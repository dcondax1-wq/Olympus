"""The figure: MakeHuman base mesh (CC0) -> neutral adult, calm standing pose, smoothed like a statue.
Usage: python body.py <mpfb2 data dir> <work dir>.  Writes body.npz (metres, y up, z to the front, 1.80 m tall)."""
import sys, json, gzip, os, numpy as np
from scipy import sparse
D, W = sys.argv[1], sys.argv[2]
V, F, g = [], [], ''; groups = {}
for l in open(f'{D}/3dobjs/base.obj'):
    if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('g '): g = l.split()[1]
    elif l.startswith('f '):
        f = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]; groups.setdefault(g, []).append(f)
        if g == 'body': F.append(f)
V = np.array(V); base = V.copy()
def target(p, w):
    for l in gzip.open(f'{D}/targets/{p}.target.gz', 'rt'):
        if l[0] in '#\n': continue
        a = l.split(); V[int(a[0])] += w * np.array([float(x) for x in a[1:4]])
P0 = dict(lid=.95)
M = .72  # share of the male shape; the rest is the female one, so the figure reads as a person, not as anybody
for eth in ('african', 'asian', 'caucasian'):
    target(f'macrodetails/{eth}-male-young', M / 3); target(f'macrodetails/{eth}-female-young', (1 - M) / 3)
for s, w in (('male', M), ('female', 1 - M)):
    target(f'macrodetails/universal-{s}-young-averagemuscle-averageweight', w * .45)
    target(f'macrodetails/universal-{s}-young-maxmuscle-averageweight', w * .55)
    target(f'macrodetails/proportions/{s}-young-averagemuscle-averageweight-idealproportions', w * .45)
    target(f'macrodetails/proportions/{s}-young-maxmuscle-averageweight-idealproportions', w * .55)
for s in ('left', 'right'): target(f'expression/units/caucasian/eye-{s}-closure', P0['lid'])
target('expression/units/caucasian/mouth-corner-puller', .30)
# ---- rig: joint heads from the joint cubes, rotations down the tree, linear blend skinning
rig = json.load(open(f'{D}/rigs/standard/rig.default.json')); wt = json.load(open(f'{D}/rigs/standard/weights.default.json'))['weights']
def joint(h):
    if h['strategy'] == 'CUBE': return V[sorted({i for f in groups[h['cube_name']] for i in f})].mean(0)
    if h['strategy'] == 'MEAN': return V[h['vertex_indices']].mean(0)
    return V[h['vertex_index']]
H = {k: joint(v['head']) for k, v in rig.items()}; T = {k: joint(v['tail']) for k, v in rig.items()}
def rot(ax, deg):
    ax = np.array(ax, float); ax /= np.linalg.norm(ax); a = np.radians(deg); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
X, Y, Z = np.eye(3); R = {}
def both(b, fn):
    for s, k in (('.L', 1), ('.R', -1)): R[b + s] = fn(k, b + s)
aim = lambda b: (T[b] - H[b]) / np.linalg.norm(T[b] - H[b])
POSE = json.loads(os.environ.get('POSE', '{}')); P = dict(arm=31, clav=3, fwd=-3, elbow=10, twist=-78, palm=-10, curl=6, leg=-2.6, foot=5, chest=-3, head=9, turn=0); P.update(POSE)
both('clavicle', lambda k, b: rot(Z, -k * P['clav']))
both('upperarm01', lambda k, b: rot(Z, -k * P['arm']) @ rot(Y, -k * P['fwd']))
both('lowerarm01', lambda k, b: rot(aim(b), k * P['twist'] * .4) @ rot(X, -P['elbow']))
both('lowerarm02', lambda k, b: rot(aim(b), k * P['twist'] * .4))
both('wrist', lambda k, b: rot(aim(b), k * P['twist'] * .2) @ rot(X, -P['palm'] * .3))
for f in range(1, 6):
    for j in (1, 2, 3):
        # curl every finger about the line across the palm, a little more toward the little finger
        def fn(k, b, f=f, j=j):
            across = H['finger5-1' + b[-2:]] - H['finger2-1' + b[-2:]]
            return rot(across, k * 0 + (P['curl'] * (.6 + .16 * f) * (1 if j > 1 else .5) if f > 1 else 3) * (1 if b.endswith('.L') else -1))
        both(f'finger{f}-{j}', fn)
both('upperleg01', lambda k, b: rot(Z, k * P['leg'])); both('foot', lambda k, b: rot(Z, -k * P['leg']) @ rot(Y, k * P['foot']))
R['spine02'] = rot(X, P['chest']); R['spine01'] = rot(X, P['chest'] * .5); R['neck01'] = rot(X, -P['chest'] * .6); R['neck03'] = rot(X, P['head'] * .35); R['head'] = rot(X, P['head'] * .65)
G = {}
def glob(b):
    if b in G: return G[b]
    r = R.get(b, np.eye(3)); m = np.eye(4); m[:3, :3] = r; m[:3, 3] = H[b] - r @ H[b]
    p = rig[b]['parent']; G[b] = (glob(p) @ m) if p else m; return G[b]
n = len(V); acc = np.zeros((n, 4, 4)); tot = np.zeros(n)
for b, l in wt.items():
    if b not in rig or not l: continue
    i = np.array([x[0] for x in l]); w = np.array([x[1] for x in l]); ok = i < n; i, w = i[ok], w[ok]
    np.add.at(acc, i, w[:, None, None] * glob(b)); np.add.at(tot, i, w)
ok = tot > 1e-6; acc[ok] /= tot[ok][:, None, None]; acc[~ok] = np.eye(4)
V = np.einsum('nij,nj->ni', acc, np.c_[V, np.ones(n)])[:, :3]
JH = {k: (glob(k) @ np.r_[H[k], 1])[:3] for k in rig}; JT = {k: (glob(k) @ np.r_[T[k], 1])[:3] for k in rig}
eye = {s: V[sorted({i for f in groups[f'helper-{s}-eye'] for i in f})] for s in 'lr'}
eyeF = {s: groups[f'helper-{s}-eye'] for s in 'lr'}
# ---- keep the body, smooth it like stone: everywhere a little, chest and groin a lot
F = np.array(F); used = np.unique(F); mp = -np.ones(n, int); mp[used] = np.arange(len(used)); F = mp[F]; V0 = V; V = V[used]
def adj(F, n):
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.vstack([e, e[:, ::-1]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1
    return sparse.diags(1 / np.maximum(A.sum(1).A1 if hasattr(A.sum(1), 'A1') else np.asarray(A.sum(1)).ravel(), 1)) @ A
A = adj(F, len(V)); lo = V[:, 1].min(); hgt = V[:, 1].max() - lo
bump = lambda c, r: np.exp(-(((V - c) / r) ** 2).sum(1))
ch = JH['spine01']; pe = JH['root']; top = V[:, 1].max()
yn = (V[:, 1] - lo) / hgt; front = V[:, 2] > ch[2]
mask = np.full(len(V), .10)
bx = np.abs(V[:, 0])
mask += 1.0 * np.exp(-((yn - .725) / .035) ** 2) * np.exp(-((bx - 1.0) / .75) ** 2) * front
mask += 1.0 * np.exp(-((yn - .485) / .035) ** 2) * (bx < .9)
mask += .8 * np.exp(-((yn - .60) / .02) ** 2) * (bx < .35) * front
hand = np.minimum.reduce([np.linalg.norm(V - JH[f'wrist.{s}'], axis=1) for s in 'LR']) < 2.4; mask[hand] = .04
mask = np.clip(mask, 0, 1)[:, None]
for _ in range(14):
    V = V + mask * .5 * (A @ V - V); V = V - mask * .47 * (A @ V - V) * (mask < .5)
# ---- one Catmull-Clark step
def cc(V, F):
    n = len(V); fp = V[F].mean(1); e = np.vstack([F[:, [i, (i + 1) % 4]] for i in range(4)]); fi = np.tile(np.arange(len(F)), 4)
    es = np.sort(e, 1); u, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    s = np.zeros((len(u), 3)); np.add.at(s, inv, fp[fi]); mid = V[u].mean(1); bd = cnt < 2; ep = np.where(bd[:, None], mid, (V[u].sum(1) + s) / (2 + cnt)[:, None])
    val = np.zeros(n); np.add.at(val, F.ravel(), 1); q = np.zeros((n, 3)); np.add.at(q, F.ravel(), np.repeat(fp, 4, 0)); r = np.zeros((n, 3)); ne = np.zeros(n)
    for k in (0, 1): np.add.at(r, u[:, k], mid); np.add.at(ne, u[:, k], 1)
    val1 = np.maximum(val, 1)[:, None]; nv = (q / val1 + 2 * r / np.maximum(ne, 1)[:, None] + (val1 - 3) * V) / val1
    b = np.zeros(n, bool); b[u[bd].ravel()] = True; bs = np.zeros((n, 3)); bc = np.zeros(n)
    for k in (0, 1): np.add.at(bs, u[bd][:, k], mid[bd]); np.add.at(bc, u[bd][:, k], 1)
    nv[b] = (bs[b] / bc[b][:, None] + V[b]) / 2
    m = len(F); E = inv.reshape(4, m) + n + m; f0 = np.arange(m) + n
    Q = np.vstack([np.c_[F[:, i], E[i], f0, E[(i - 1) % 4]] for i in range(4)])
    return np.vstack([nv, fp, ep]), Q
V, F = cc(V, F)
sc = 1.80 / (V[:, 1].max() - V[:, 1].min()); off = np.array([0, V[:, 1].min(), JH['root'][2]]); tr = lambda p: (p - off) * sc
V = tr(V); JH = {k: tr(v) for k, v in JH.items()}; JT = {k: tr(v) for k, v in JT.items()}
for sd in (1, -1):  # no anatomical detail: the chest follows the smooth surface around it
    q = np.hypot(V[:, 0] - .098 * sd, V[:, 1] - 1.300); fr = V[:, 2] > JH['spine01'][2] + .03; fit = lambda m: np.c_[np.ones(m.sum()), V[m, 0], V[m, 1], V[m, 0] ** 2, V[m, 1] ** 2, V[m, 0] * V[m, 1]]
    ring = fr & (q > .032) & (q < .062); c = np.linalg.lstsq(fit(ring), V[ring, 2], rcond=None)[0]; m = fr & (q < .052); k = np.clip((.052 - q[m]) / .024, 0, 1); k = k * k * (3 - 2 * k)
    V[m, 2] = V[m, 2] * (1 - k) + (fit(m) @ c) * k
tri = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
nr = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); N = np.zeros_like(V)
for k in range(3): np.add.at(N, tri[:, k], nr)
N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
# ---- light that reaches each point (baked), and away with the inside of the mouth and nose, which nobody can see
import trimesh
rng = np.random.default_rng(5); K = 72; ray = trimesh.Trimesh(V, tri, process=False).ray; d = rng.normal(size=(K, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; ao = np.zeros(len(V)); wsum = np.zeros(len(V))
for k in range(K):
    c = N @ d[k]; m = np.where(c > .05)[0]; o = V[m] + N[m] * .0008; hit = ray.intersects_any(o, np.repeat(d[k][None], len(m), 0)); ao[m] += np.where(hit, 0, c[m]); wsum[m] += c[m]
ao = ao / np.maximum(wsum, 1e-6)
hid = (ao < .02) & (V[:, 1] > 1.5); tri = tri[~hid[tri].all(1)]; us, iv = np.unique(tri, return_inverse=True); tri = iv.reshape(-1, 3); V, N, ao = V[us], N[us], ao[us]
np.savez(f'{W}/body.npz', V=V, T=tri, N=N, ao=ao, jn=list(JH), jh=np.array(list(JH.values())), jt=np.array([JT[k] for k in JH]), eyeL=tr(eye['l']), eyeR=tr(eye['r']))
print('verts', len(V), 'tris', len(tri), 'head/height', 1.80 / (1.80 - JH['head'][1]), 'width', np.ptp(V[:, 0]), {k: JH[k].round(3).tolist() for k in ('head', 'spine01', 'root', 'wrist.L', 'upperarm01.L', 'foot.L')})
