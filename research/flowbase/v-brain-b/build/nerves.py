"""The nervous system: main trunks where they really run, fine branches grown inside the posed body (space colonization, biased to run
along the limb like real nerves). Writes nerves.npz: polylines (chains) with radius and the path length from the brain."""
import sys, numpy as np
from scipy.spatial import cKDTree
W = sys.argv[1]; rng = np.random.default_rng(12); b = np.load(f'{W}/body.npz'); V, N, T = b['V'], b['N'], b['T']; br = np.load(f'{W}/brain.npz')
J = dict(zip(b['jn'], b['jh'])); E = dict(zip(b['jn'], b['jt'])); skin = cKDTree(V)
import trimesh
mesh = trimesh.Trimesh(V, T, process=False)
def inside(p, d):   # push points to at least d under the skin
    p = np.array(p, float)
    for _ in range(4):
        _, i = skin.query(p); g = ((V[i] - p) * N[i]).sum(1); m = g < d
        if not m.any(): break
        p[m] -= N[i][m] * (d - g[m])[:, None]
    return p
def spline(P, step=.008):
    P = np.array(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        a, c, d, e = P[i - 1:i + 3]; n = max(2, int(np.linalg.norm(d - c) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t ** 2 + (3 * c - a - 3 * d + e) * t ** 3))
    return np.vstack(out + [P[-2:-1]])
nodes, par, limb, mr = [], [], [], []
def add(P, parent, L, r, dep=.006):   # P: polyline; parent: node index it leaves from
    P = np.array(P); 
    if dep: P = inside(P, dep)
    ids = []
    for k, p in enumerate(P):
        nodes.append(p); par.append(parent); limb.append(L); mr.append(r[0] + (r[1] - r[0]) * k / max(len(P) - 1, 1)); parent = len(nodes) - 1; ids.append(parent)
    return np.array(ids)
near = lambda ids, p: ids[np.argmin(np.linalg.norm(np.array([nodes[i] for i in ids]) - p, axis=1))]
v = lambda *a: np.array(a, float)
TORSO, HEAD, ARM, LEG = 0, 1, {1: 2, -1: 3}, {1: 4, -1: 5}
# ---- spinal cord, from the brain stem to the lower back, then the tail of roots
st = br['stem']; back = lambda y: V[(np.abs(V[:, 0]) < .02) & (np.abs(V[:, 1] - y) < .012)][:, 2].min()
ys = [1.60, 1.54, 1.48, 1.42, 1.34, 1.26, 1.18, 1.10, 1.04, .98, .93]; cord = spline([st + v(0, .02, 0), st] + [v(0, y, back(y) + (.040 if y > 1.5 else .046)) for y in ys], .005)
C = add(cord, -1, TORSO, (.0052, .0030), 0)
at = lambda y: near(C, v(0, y, nodes[near(C, v(0, y, 0))][2]))
def cid(y): return C[np.argmin(np.abs(np.array([nodes[i][1] for i in C]) - y))]
def around(y, th, dep, cz):   # a point under the skin of the trunk, at height y, angle th from the back
    o = v(0, y, cz); d = v(np.sin(th), 0, -np.cos(th)); m = trunk & (np.abs(V[:, 1] - y) < .02); q = V[m] - o; q[:, 1] = 0; l = np.linalg.norm(q, axis=1); i = np.argsort(-(q @ d) / l)[:6]; return o + d * (l[i].mean() - dep)
armx = np.abs(V[:, 0]); trunk = (V[:, 1] > .9) & (V[:, 1] < 1.5); hx = {s: b['jh'][list(b['jn']).index('upperarm01.' + s)] for s in 'LR'}
sh = hx['L']; trunk &= ~((armx > .165) & (V[:, 1] < 1.45))
for sd, S in ((1, 'L'), (-1, 'R')):
    # ribs: twelve pairs wrap the chest, sloping down to the front
    for k in range(12):
        y = 1.43 - k * .031; span = 2.85 if k < 9 else 2.85 - (k - 8) * .42; pts = [nodes[cid(y)]]
        for u in np.linspace(.16, 1, 11):
            th = u * span; yy = y - .075 * np.sin(u * 1.75) + .02 * u * (k < 5); pts.append(around(yy, sd * th, .013 + .012 * (1 - u), .02))
        add(spline(pts), cid(y), TORSO, (.0011, .0005), .008)
    # neck and shoulder roots -> the arm plexus -> three great nerves of the arm
    sh, el, wr = J[f'upperarm01.{S}'], J[f'lowerarm01.{S}'], J[f'wrist.{S}']; ax = (el - sh) / np.linalg.norm(el - sh); fx = (wr - el) / np.linalg.norm(wr - el)
    k3, k1 = J[f'finger3-1.{S}'], J[f'finger1-1.{S}']; across = J[f'finger2-1.{S}'] - J[f'finger5-1.{S}']; across /= np.linalg.norm(across)   # little finger -> index
    pn = np.cross(across, k3 - wr) * sd; pn /= np.linalg.norm(pn); pn = pn if pn @ v(0, 1, 1) > 0 else -pn    # out of the palm
    hub = v(sd * .085, 1.455, .035); out = sh + v(-sd * .010, -.024, .0)
    trunkids = add(spline([nodes[cid(1.50)], v(sd * .035, 1.487, .022), hub, v(sd * .135, 1.428, .045), out]), cid(1.50), ARM[sd], (.0030, .0030))
    for y in (1.53, 1.475, 1.455, 1.44): 
        t = near(trunkids, hub + v(sd * (1.5 - y) * .3, 0, 0)); add(spline([nodes[cid(y)], (nodes[cid(y)] + nodes[t]) / 2 + v(0, (y - 1.48) * .35, .004), nodes[t]])[:-1], cid(y), ARM[sd], (.0018, .0016))
    end = trunkids[-1]; mid = (sh + el) / 2; fwd = v(0, 0, 1)
    med = add(spline([out, mid + v(-sd * .010, 0, .012), el + pn * .012 - across * .004, (el + wr) / 2 + pn * .010, wr + pn * .010, (wr + k3) / 2 + pn * .010]), end, ARM[sd], (.0024, .0015))
    uln = add(spline([out, mid + v(-sd * .016, 0, -.012), el - across * .026 - pn * .012, (el + wr) / 2 - across * .020, wr - across * .018 + pn * .006, (wr + J[f'finger5-1.{S}']) / 2 + pn * .008]), end, ARM[sd], (.0018, .0011))
    rad = add(spline([out, sh * .6 + el * .4 + v(sd * .006, 0, -.026), el + across * .022 + pn * .004, (el + wr) / 2 + across * .022, wr + across * .018, (wr + J[f'finger2-1.{S}']) / 2 + across * .008 - pn * .004]), end, ARM[sd], (.0018, .0011))
    hb = near(trunkids, sh + v(-sd * .035, 0, 0)); add(spline([nodes[hb], sh + v(sd * .000, .020, -.016), sh + v(sd * .030, .006, -.004), sh + v(sd * .044, -.030, .012), sh + v(sd * .052, -.075, .014)]), hb, ARM[sd], (.0014, .0006))   # round the shoulder
    for f, src, side in ((1, med, 1), (1, rad, -1), (2, med, 1), (2, med, -1), (3, med, 1), (3, med, -1), (4, med, 1), (4, uln, -1), (5, uln, 1), (5, uln, -1)):
        a, c, d, e = [J[f'finger{f}-{j}.{S}'] for j in (1, 2, 3)] + [E[f'finger{f}-3.{S}']]; o = across * .0042 * side + pn * .002
        if f == 1: o = np.cross(pn, (e - a) / np.linalg.norm(e - a)) * .0045 * side + pn * .002
        s0 = src[-1] if f > 1 else near(src, wr + pn * .01); add(spline([nodes[s0], a * .75 + nodes[s0] * .25 + o, a + (c - a) * .4 + o, c + o, d + o, e + (d - e) * .12 + o * .6], .004), s0, ARM[sd], (.0011, .0006), .003)
    # the leg: femoral in front, sciatic behind, splitting at the knee, then the foot
    hip, kn, an = J[f'upperleg01.{S}'], J[f'lowerleg01.{S}'], J[f'foot.{S}']; toe = [J[f'toe{f}-1.{S}'] for f in range(1, 6)]; te = [E[f'toe{f}-{2 if f == 1 else 3}.{S}'] for f in range(1, 6)]; inn = v(-sd, 0, 0)
    fem = add(spline([nodes[cid(1.05)], v(sd * .045, 1.00, .01), v(sd * .080, .93, .055), hip * .72 + kn * .28 + v(0, 0, .045) + inn * .012, hip * .35 + kn * .65 + inn * .030 + v(0, 0, .022), kn + inn * .036, (kn + an) / 2 + inn * .026, an + inn * .022 + v(0, .01, .01), an * .5 + toe[0] * .5 + inn * .006]), cid(1.05), LEG[sd], (.0026, .0009))
    sci = add(spline([nodes[cid(.955)], v(sd * .045, .92, -.045), v(sd * .085, .86, -.062), hip * .60 + kn * .40 + v(0, 0, -.036), kn + v(0, .07, -.034)]), cid(.955), LEG[sd], (.0040, .0030))
    for y in (1.02, .99): add(spline([nodes[cid(y)], v(sd * .032, .95 + (y - .99), -.03), nodes[near(sci, v(sd * .06, .895, -.05))]])[:-1], cid(y), LEG[sd], (.0020, .0018))
    tib = add(spline([nodes[sci[-1]], kn + v(0, 0, -.036), (kn + an) / 2 + v(0, .03, -.026), an + inn * .020 + v(0, .012, -.022), an + inn * .014 + v(0, -.034, .022), an * .45 + np.mean(toe, 0) * .55 + v(0, -.012, 0)]), sci[-1], LEG[sd], (.0025, .0013))
    per = add(spline([nodes[sci[-1]], kn - inn * .032 + v(0, .0, -.018), kn - inn * .034 + v(0, -.05, .006), (kn + an) / 2 - inn * .020 + v(0, 0, .022), an - inn * .006 + v(0, .01, .024), an * .5 + np.mean(toe, 0) * .5 + v(0, .008, 0)]), sci[-1], LEG[sd], (.0020, .0010))
    for f in range(5):
        for src, dy in ((tib, -.004), (per, .004)): add(spline([nodes[src[-1]], toe[f] * .6 + nodes[src[-1]] * .4 + v(0, dy, 0), toe[f] + v(0, dy, 0), te[f]], .005), src[-1], LEG[sd], (.0008, .0005), .003)
    # head: optic nerve to the eye, three branches over the face, one up the scalp; the vagus down to the heart
    ey = J[f'eye.{S}']; top = v(sd * .012, 1.690, .115); root = C[0]
    add(spline([nodes[root], v(sd * .006, 1.672, .092), top, ey * .6 + top * .4, ey + v(0, 0, -.010)], .004), root, HEAD, (.0012, .0016), 0)
    ear = v(sd * .062, 1.652, .098)
    for q in ([v(sd * .066, 1.70, .125), v(sd * .055, 1.735, .165), v(sd * .030, 1.752, .180)], [v(sd * .062, 1.668, .140), v(sd * .045, 1.664, .170), v(sd * .018, 1.655, .190)], [v(sd * .056, 1.628, .130), v(sd * .040, 1.612, .160), v(sd * .014, 1.604, .178)], [v(sd * .078, 1.70, .085), v(sd * .070, 1.755, .080), v(sd * .040, 1.790, .085)]):
        add(spline([nodes[root + 2], v(sd * .035, 1.655, .085), ear] + q, .005), root + 2, HEAD, (.0010, .0004), .004)
    H = v(.018, 1.315, .075)
    add(spline([nodes[C[4]], v(sd * .028, 1.60, .070), v(sd * .034, 1.52, .066), v(sd * .030, 1.44, .060), H + v(sd * .018, .035, 0), H + v(sd * .008, 0, .012)]), C[4], TORSO, (.0016, .0012), .008)
    add(spline([nodes[C[4]], v(sd * .024, 1.60, .062), v(sd * .022, 1.50, .050), v(sd * .018, 1.38, .040), v(sd * .016, 1.24, .050), v(sd * .030, 1.12, .075), v(sd * .020, 1.02, .085)]), C[4], TORSO, (.0013, .0006), .010)
nm = len(nodes); print('main nodes', nm)
# ---- where the fine branches must reach
bone = {TORSO: ['spine01', 'spine02', 'spine03', 'spine04', 'spine05', 'root'], HEAD: ['head', 'neck03', 'neck02', 'eye.L', 'eye.R', 'jaw']}
def seg(p, a, c): t = np.clip(((p - a) @ (c - a)) / ((c - a) @ (c - a)), 0, 1); return np.linalg.norm(p - a - t[:, None] * (c - a), axis=1)
def limbof(p):
    d = np.zeros((6, len(p))); d[TORSO] = np.minimum(seg(p, v(0, 1.42, .03), v(0, .98, .03)) - .11, seg(p, v(-.12, 1.42, .03), v(.12, 1.42, .03)) - .05); d[HEAD] = seg(p, v(0, 1.54, .06), v(0, 1.72, .10)) - .06
    for sd, S in ((1, 'L'), (-1, 'R')):
        sh, el, wr, ti = J[f'upperarm01.{S}'], J[f'lowerarm01.{S}'], J[f'wrist.{S}'], E[f'finger3-3.{S}']; d[ARM[sd]] = np.minimum.reduce([seg(p, sh, el) - .045, seg(p, el, wr) - .035, seg(p, wr, ti) - .045])
        hp, kn, an = J[f'upperleg01.{S}'], J[f'lowerleg01.{S}'], J[f'foot.{S}']; d[LEG[sd]] = np.minimum.reduce([seg(p, hp + v(0, -.04, 0), kn) - .07, seg(p, kn, an) - .045, seg(p, an, J[f'toe3-1.{S}']) - .04])
    return d.argmin(0)
A, B, Cc = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = np.linalg.norm(np.cross(B - A, Cc - A), axis=1); cen = (A + B + Cc) / 3; lb = limbof(cen)
hand = np.minimum(np.linalg.norm(cen - J['finger3-1.L'], axis=1), np.linalg.norm(cen - J['finger3-1.R'], axis=1)) < .13; face = (cen[:, 1] > 1.58); foot = cen[:, 1] < .10; w = ar * np.where(hand, 5, np.where(face, 2.2, np.where(foot, 2.5, 1)))
M = int(sys.argv[2]) if len(sys.argv) > 2 else 15000; i = rng.choice(len(T), M, p=w / w.sum()); r1, r2 = rng.random((2, M)); q = np.sqrt(r1); P = (1 - q)[:, None] * A[i] + (q * (1 - r2))[:, None] * B[i] + (q * r2)[:, None] * Cc[i]; Nn = N[T[i, 0]]
thick = np.where(hand[i], .0045, np.where(face[i] | foot[i], .007, .026)); P = P - Nn * (.003 + thick * rng.random(M) ** 1.6)[:, None]; La = lb[i]
hx = rng.normal(size=(500, 3)); hx = hx / np.linalg.norm(hx, axis=1)[:, None] * rng.random((500, 1)) ** .4 * v(.036, .046, .030) + v(.018, 1.312, .078); P = np.vstack([P, hx]); La = np.r_[La, np.zeros(500, int)]
# which way a nerve runs at each point: away from the brain along the limb, so branches leave at a narrow angle
def flowof(p, L):
    F = np.zeros_like(p); u = lambda a, c: (c - a) / np.linalg.norm(c - a); m = L == TORSO; F[m] = v(0, -.30, 0); m = L == HEAD; q = p[m] - v(0, 1.64, .08); F[m] = .75 * q / np.linalg.norm(q, axis=1)[:, None]
    for sd, S in ((1, 'L'), (-1, 'R')):
        for lab, pts in ((ARM[sd], [J[f'upperarm01.{S}'], J[f'lowerarm01.{S}'], J[f'wrist.{S}'], E[f'finger3-3.{S}']]), (LEG[sd], [J[f'upperleg01.{S}'], J[f'lowerleg01.{S}'], J[f'foot.{S}'], J[f'toe3-1.{S}']])):
            m = np.where(L == lab)[0]; d = np.array([seg(p[m], a, c) for a, c in zip(pts[:-1], pts[1:])]); w = np.exp(-(d / .02)); w /= w.sum(0) + 1e-12; F[m] = w.T @ np.array([u(a, c) for a, c in zip(pts[:-1], pts[1:])])
    return F
Fl = flowof(P, La)
STEP, KILL, INF = .0065, .0088, .10; nodes = list(map(np.asarray, nodes)); limb = list(limb); alive = np.ones(len(P), bool); G = np.array(nodes); GL = np.array(limb); pdir = np.zeros_like(G); k = np.array(par); pdir[1:] = G[1:] - G[np.maximum(k[1:], 0)]; pdir /= np.maximum(np.linalg.norm(pdir, axis=1), 1e-9)[:, None]; depth = np.zeros(len(G)); kids = np.zeros(len(G), int)
ok = {L: ([L, TORSO] if L in (HEAD,) else [L]) for L in range(6)}
for it in range(90):
    add_p, add_par, add_l, add_d = [], [], [], []
    for L in range(6):
        ai = np.where(alive & (La == L))[0]; gi = np.where(np.isin(GL, ok[L]) & (kids < 3))[0]
        if not len(ai): continue
        t = cKDTree(G[gi]); d0, _ = t.query(P[ai]); q = P[ai] - Fl[ai] * (np.clip(d0 - KILL, 0, .06) * 1.7)[:, None]; dq, j = t.query(q); d = np.where(d0 < KILL, d0, np.linalg.norm(P[ai] - G[gi][j], axis=1)); m = d < INF * (1.2 + it / 45); done = m & (d < KILL); alive[ai[done]] = False; m &= ~done; src = gi[j[m]]; di = P[ai[m]] - G[src]; di /= np.linalg.norm(di, axis=1)[:, None]
        s, inv = np.unique(src, return_inverse=True); D = np.zeros((len(s), 3)); np.add.at(D, inv, di); D /= np.maximum(np.linalg.norm(D, axis=1), 1e-9)[:, None]
        fl = np.zeros((len(s), 3)); np.add.at(fl, inv, Fl[ai[m]]); fl /= np.bincount(inv)[:, None]; D = D + .95 * pdir[s] + .35 * fl + .30 * rng.normal(size=D.shape); D /= np.linalg.norm(D, axis=1)[:, None]; p = G[s] + D * STEP * (.6 if L > 3 and False else 1); p = inside(p, .0025)
        dd, _ = cKDTree(G).query(p); g = dd > STEP * .42; add_p.append(p[g]); add_par.append(s[g]); add_l.append(np.full(g.sum(), L)); add_d.append(D[g])
    if not add_p: break
    p = np.vstack(add_p); 
    if not len(p): break
    pp = np.concatenate(add_par); np.add.at(kids, pp, 1); G = np.vstack([G, p]); k = np.r_[k, pp]; GL = np.r_[GL, np.concatenate(add_l)]; pdir = np.vstack([pdir, np.vstack(add_d)]); kids = np.r_[kids, np.zeros(len(p), int)]
n = len(G); print('nodes', n, 'left', alive.sum())
# ---- thickness from what a branch carries, path length from the brain, chains
tips = np.zeros(n); ch = [[] for _ in range(n)]
for i in range(n): 
    if k[i] >= 0: ch[k[i]].append(i)
order = np.argsort(-np.arange(n))
# parents always come first, so one backward pass is enough
for i in order:
    if not ch[i]: tips[i] = 1
    if k[i] >= 0: tips[k[i]] += tips[i]
rad = np.minimum(.00034 * tips ** .36, .0030); rad[:nm] = np.maximum(np.array(mr), rad[:nm] * .7); S = np.zeros(n)
for i in range(n):
    if k[i] >= 0: S[i] = S[k[i]] + np.linalg.norm(G[i] - G[k[i]])
G2 = G.copy(); isC = np.zeros(n, bool); isC[C] = True
for _ in range(9):
    m = np.zeros((n, 3)); c = np.zeros(n); has = k >= 0; ii = np.where(has)[0]; jj = ii[(k[ii] >= nm) | (ii < nm)]; np.add.at(m, k[jj], G2[jj]); np.add.at(c, k[jj], 1);  # a trunk is not pulled aside by its twigs
    m[ii] += G2[k[ii]]; c[ii] += 1; f = ~isC & (c > 1); G2[f] = .5 * G2[f] + .5 * m[f] / c[f][:, None]
chains, stack = [], [0]
while stack:
    s = stack.pop(); 
    line = [k[s], s] if k[s] >= 0 else [s]
    while ch[line[-1]]:
        c = sorted(ch[line[-1]], key=lambda i: -rad[i] - 1e-5 * tips[i]); line.append(c[0]); stack += c[1:]
    chains.append(line)
chains = [c for c in chains if len(c) > 2]
idx = np.concatenate(chains); ln = np.array([len(c) for c in chains]); r = rad[idx].copy(); o = np.r_[0, np.cumsum(ln)]
for a, c in zip(o[:-1], ln):   # a branch starts as thin as itself and ends in a point
    if c > 3: r[a] = r[a + 1] = min(r[a + 1], r[a + 2]); r[a + c - 1] *= .35; r[a + c - 2] *= .7
np.savez(f'{W}/nerves.npz', P=G2[idx], r=r, s=S[idx], limb=GL[idx], ln=ln, main=np.array([c[1] < nm for c in chains]), heart=v(.018, 1.312, .078))
print('chains', len(chains), 'points', len(idx), 'max path', S.max().round(2))
