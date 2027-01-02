#!/usr/bin/env python3
"""Make the human body for the hologram: renaissance/holo3d/body.bin, heart.bin, brain.bin and body-data.js.

Source   BodyParts3D 4.0, (c) The Database Center for Life Science, licensed under CC Attribution 4.0 International
         https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html  (downloaded 2027-01-02)
         needed in the folder: isa_BP3D_4.0_obj_99.zip, partof_element_parts.txt
Changes  pieces merged into organs, rebuilt as closed smooth surfaces, simplified, turned (y up, front = +z) and scaled.
         The skin keeps only its outer side and has a plain, mannequin-like groin (--as-is keeps the source shape).
         The source has no lung surface, only the airway and vessel trees of every lobe. The five lobes are built here:
         the room inside the ribs, above the diaphragm, around the heart, shared out to the nearest lobe tree.
         The source also stops short in the neck: plain tubes join the carotid arteries and carry the jugular veins up.
Use      python tools/make_holo_body.py <downloads folder> [cache folder] [--only=id,id] [--as-is]   or   --check
         needs numpy, scipy, scikit-image, fast-simplification
Format   gzip of "H3B1", uint32 length, JSON (padded to 4), then per part planar int16 delta positions and
         high-watermark uint16 indices. See pack() and unpack().
"""
import gzip, io, json, os, re, struct, sys, time, zipfile
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web_public', 'renaissance', 'holo3d')
MID, HALF = 781.5, 859.5           # mm: middle and half of the standing height in the source
M = {}                             # element id -> (name, V mm in our axes, F)
LOBES = {}                         # lobe id -> element ids
ASIS = False

# ------------------------------------------------------------------ reading

def parse(job):
    path, names = job; out = []
    with zipfile.ZipFile(path) as z:
        for nm in names:
            v, f, name = [], [], ''
            for l in io.TextIOWrapper(z.open(nm), 'utf-8', 'replace'):
                if l[:2] == 'v ': v.append([float(a) for a in l.split()[1:4]])
                elif l[:2] == 'f ':
                    i = [int(a.split('/')[0]) for a in l.split()[1:]]
                    for k in range(1, len(i) - 1): f.append((i[0], i[k], i[k + 1]))
                elif l.startswith('# English name'): name = l.split(':', 1)[1].strip()
            v = np.array(v, np.float64)
            out.append((os.path.basename(nm)[:-4], name, np.c_[v[:, 0], v[:, 2], -v[:, 1]], np.array(f, np.int64) - 1))
    return out


def load(folder):
    path = os.path.join(folder, 'isa_BP3D_4.0_obj_99.zip')
    with zipfile.ZipFile(path) as z: names = sorted(n for n in z.namelist() if n.endswith('.obj'))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(parse, [(path, names[i::16]) for i in range(16)]):
            for c, n, v, f in r: M[c] = (n, v, f)
    for l in open(os.path.join(folder, 'partof_element_parts.txt'), encoding='utf-8').read().splitlines()[1:]:
        _, b, c = l.split('\t')
        k = {'upper lobe of right lung': 'lung_ru', 'middle lobe of lung': 'lung_rm', 'lower lobe of right lung': 'lung_rl',
             'upper lobe of left lung': 'lung_lu', 'lower lobe of left lung': 'lung_ll'}.get(b)
        if k and c in M: LOBES.setdefault(k, []).append(c)


def pick(pat, no=None):
    """element ids whose whole name fits; the same piece filed twice counts once"""
    seen, out = set(), []
    for c in sorted(M):
        n, v, f = M[c]
        if re.fullmatch(pat, n, re.I) and not (no and re.search(no, n, re.I)):
            k = (n, len(f), tuple(np.round(v.min(0))))
            if k not in seen: seen.add(k); out.append(c)
    return out

# ------------------------------------------------------------------ geometry

def vol(V, F): return float(np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6)


def compact(V, F):
    u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(-1, 3)


def weld(V, F, tol=1e-3):
    q = np.round(V / tol).astype(np.int64); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    F = inv.ravel()[F]; V = V[i]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    _, u, c = np.unique(np.sort(F, 1), axis=0, return_index=True, return_counts=True)
    return compact(V, F[np.sort(u[c % 2 == 1])])          # two faces back to back cancel out


def comps(V, F):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]
    k, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))), directed=False)
    l = l[F[:, 0]]; c = V.mean(0); q = np.einsum('ij,ij->i', V[F[:, 0]] - c, np.cross(V[F[:, 1]] - c, V[F[:, 2]] - c)) / 6
    return k, l, np.bincount(l, q, minlength=k)


def drop(V, F, minvol=1., keep=None):
    """loose bits and inner shells (negative volume) out"""
    k, l, v = comps(V, F); ok = v > minvol
    if keep: ok &= v >= np.sort(v)[::-1][min(keep, k) - 1]
    return compact(V, F[ok[l]])


def taubin(V, F, n):
    from scipy.sparse import coo_matrix
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))).tocsr(); A.data[:] = 1
    D = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(n):
        for l in (.5, -.53): V = V + l * (A @ V / D - V)
    return V


def coarse(V, F, t):
    """quick quadric edge collapse (fast-simplification), good as long as plenty of triangles stay"""
    import fast_simplification as fs
    c = V.mean(0); v, f = (V - c).astype(np.float32), F.astype(np.int32)
    for a in (3, 4, 5, 6, 7, 8):
        if len(f) <= t * 1.02: break
        v, f = fs.simplify(v, f, target_count=int(t), agg=a)
    return weld(v.astype(np.float64) + c, f.astype(np.int64), 1e-3)


def simplify(V, F, t, weight=None):
    """down to t triangles, always the cheapest edge of the whole mesh first; weight(V) > 1 keeps more triangles there"""
    import heapq
    if len(F) <= t: return V, F
    m = max((7 if weight is None else 13) * t, 40000)
    if len(F) > m: V, F = coarse(V, F, m)
    c0 = V.mean(0); V = V - c0; W = np.ones(len(V)) if weight is None else weight(V + c0)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(B - A, C - A); ar = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(2 * ar, 1e-12)[:, None]
    d = -(n * A).sum(1); N4 = np.c_[n, d]; ij = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2), (0, 3), (1, 3), (2, 3), (3, 3)]
    K = np.stack([N4[:, i] * N4[:, j] for i, j in ij], 1) * ar[:, None]; Q = np.zeros((len(V), 10)); S = np.zeros(len(V))
    for i in range(3): np.add.at(Q, F[:, i], K); np.add.at(S, F[:, i], ar)
    a = 2e-3 * S                                                  # a light pull to the old place: even triangles on flat ground
    Q[:, [0, 3, 5]] += a[:, None]; Q[:, 6:9] -= a[:, None] * V; Q[:, 9] += a * (V ** 2).sum(1); Q *= W[:, None]
    P, Q, T = V.tolist(), Q.tolist(), F.tolist(); near = [set() for _ in P]; alive = bytearray(b'\1') * len(T); gone = bytearray(len(P)); age = [0] * len(P)
    for i, f in enumerate(T):
        for v in f: near[v].add(i)

    def best(u, v):
        q = [x + y for x, y in zip(Q[u], Q[v])]; a00, a01, a02, a11, a12, a22, b0, b1, b2, c = q
        c00 = a11 * a22 - a12 * a12; c01 = a02 * a12 - a01 * a22; c02 = a01 * a12 - a02 * a11; det = a00 * c00 + a01 * c01 + a02 * c02
        pu, pv = P[u], P[v]; L = (pu[0] - pv[0]) ** 2 + (pu[1] - pv[1]) ** 2 + (pu[2] - pv[2]) ** 2; m = ((pu[0] + pv[0]) / 2, (pu[1] + pv[1]) / 2, (pu[2] + pv[2]) / 2); cand = (m, pu, pv)
        if abs(det) > 1e-9 * (a00 + a11 + a22) ** 3:
            x = -(c00 * b0 + c01 * b1 + c02 * b2) / det; y = -(c01 * b0 + (a00 * a22 - a02 * a02) * b1 + (a01 * a02 - a00 * a12) * b2) / det
            z = -(c02 * b0 + (a01 * a02 - a00 * a12) * b1 + (a00 * a11 - a01 * a01) * b2) / det
            if (x - m[0]) ** 2 + (y - m[1]) ** 2 + (z - m[2]) ** 2 < L: cand = ((x, y, z),)
        e, p = min(((x * (a00 * x + 2 * (a01 * y + a02 * z + b0)) + y * (a11 * y + 2 * (a12 * z + b1)) + z * (a22 * z + 2 * b2) + c, (x, y, z)) for x, y, z in cand), key=lambda k: k[0])
        return max(e, 0.) + 1e-12 * L, p

    def flips(u, v, p):
        for i in near[u]:
            f = T[i]
            if v in f: continue
            k = f.index(u); b, c = P[f[(k + 1) % 3]], P[f[(k + 2) % 3]]; o = P[u]
            e0, e1, e2 = c[0] - b[0], c[1] - b[1], c[2] - b[2]
            r0, r1, r2 = o[0] - b[0], o[1] - b[1], o[2] - b[2]; s0, s1, s2 = p[0] - b[0], p[1] - b[1], p[2] - b[2]
            m0, m1, m2 = e1 * r2 - e2 * r1, e2 * r0 - e0 * r2, e0 * r1 - e1 * r0; n0, n1, n2 = e1 * s2 - e2 * s1, e2 * s0 - e0 * s2, e0 * s1 - e1 * s0
            dt = m0 * n0 + m1 * n1 + m2 * n2; nn = n0 * n0 + n1 * n1 + n2 * n2
            if dt <= 0 or dt * dt < .12 * (m0 * m0 + m1 * m1 + m2 * m2) * nn or nn < 2.5e-3 * (e0 * e0 + e1 * e1 + e2 * e2) ** 2: return True
        return False

    def ring(u): r = {w for i in near[u] for w in T[i]}; r.discard(u); return r
    E = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0).tolist(); heap = []
    for u, v in E: e, p = best(u, v); heap.append((e, u, v, 0, 0, p))
    heapq.heapify(heap); left = len(T)
    while left > t and heap:
        e, u, v, au, av, p = heapq.heappop(heap)
        if gone[u] or gone[v] or age[u] != au or age[v] != av: continue
        ru, rv = ring(u), ring(v)
        if len(ru & rv) != 2 or len(ru) + len(rv) > 16 or flips(u, v, p) or flips(v, u, p): continue      # stays a clean surface
        for i in near[u] & near[v]:
            alive[i] = 0; left -= 1
            for w in T[i]:
                if w != v and w != u: near[w].discard(i)
        near[u] -= near[v] & near[u]; near[v] = {i for i in near[v] if alive[i]}; near[u] = {i for i in near[u] if alive[i]}
        for i in near[v]: T[i][T[i].index(v)] = u
        near[u] |= near[v]; near[v] = set(); gone[v] = 1; P[u] = list(p); Q[u] = [x + y for x, y in zip(Q[u], Q[v])]; age[u] += 1
        for w in ring(u):
            e, p = best(u, w); heapq.heappush(heap, (e, u, w, age[u], age[w], p))
    return compact(np.array(P) + c0, np.array([f for f, k in zip(T, alive) if k], np.int64))


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for i in range(3): np.add.at(N, F[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)


def even(V, F, ref, n=4, lam=.5):
    """slide the points along the surface until the triangles are even, then back onto the fine surface"""
    from scipy.sparse import coo_matrix
    from scipy.spatial import cKDTree
    T, N = cKDTree(ref[0]), normals(*ref); e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))).tocsr(); A.data[:] = 1; D = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(n):
        m = normals(V, F); d = A @ V / D - V; d -= (d * m).sum(1, keepdims=True) * m; W = V + lam * d
        dd, q = T.query(W, workers=1); k = N[q]; ok = ((k * m).sum(1) > .5)[:, None]
        W = np.where(ok, W - ((W - ref[0][q]) * k).sum(1, keepdims=True) * k, V); V = W
    return V


def solid(V, F, lo, h, dim):
    """which voxels lie inside (winding number not 0), from the crossings of lines along z"""
    nx, ny, nz = dim
    X = (V[F, 0] - lo[0]) / h - .5 + 1.3e-5; Y = (V[F, 1] - lo[1]) / h - .5 + 2.1e-5; Z = (V[F, 2] - lo[2]) / h - .5
    x0 = np.clip(np.ceil(X.min(1)), 0, nx).astype(np.int64); x1 = np.clip(np.floor(X.max(1)) + 1, 0, nx).astype(np.int64)
    y0 = np.clip(np.ceil(Y.min(1)), 0, ny).astype(np.int64); y1 = np.clip(np.floor(Y.max(1)) + 1, 0, ny).astype(np.int64)
    w = np.maximum(x1 - x0, 0); n = w * np.maximum(y1 - y0, 0); k = np.nonzero(n)[0]; n = n[k]
    T = np.repeat(k, n); off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    px = x0[T] + off % w[T]; py = y0[T] + off // w[T]
    ax, bx, cx = (X[T, i] - px for i in range(3)); ay, by, cy = (Y[T, i] - py for i in range(3))
    a, b, c = bx * cy - cx * by, cx * ay - ax * cy, ax * by - bx * ay; s = a + b + c
    ok = ((a >= 0) & (b >= 0) & (c >= 0) | (a <= 0) & (b <= 0) & (c <= 0)) & (s != 0)
    z = (a * Z[T, 0] + b * Z[T, 1] + c * Z[T, 2])[ok] / s[ok]
    d = np.zeros(nx * ny * (nz + 1), np.int16)
    np.add.at(d, (px[ok] * ny + py[ok]) * (nz + 1) + np.clip(np.ceil(z), 0, nz).astype(np.int64), np.sign(s[ok]).astype(np.int16))
    w = np.cumsum(d.reshape(nx, ny, nz + 1), 2, dtype=np.int16); bad = w[:, :, -1] != 0; w = w[:, :, :-1] != 0
    w[bad] = False                 # a line that goes in and never comes out hit a hole in the mesh
    return w


def grid(vs, h, pad):
    a = np.array([v.min(0) for v in vs]).min(0); b = np.array([v.max(0) for v in vs]).max(0)
    lo = a - pad; return lo, np.ceil((b + pad - lo) / h).astype(int)


def dist(o, h):
    from scipy import ndimage as ndi
    return ndi.distance_transform_edt(~o).astype(np.float32) * h


def close(o, h, r):
    from scipy import ndimage as ndi
    return ndi.distance_transform_edt(dist(o, h) <= r).astype(np.float32) * h > r


def mc(field, lo, h, level=.5):
    from skimage import measure
    v, t, _, _ = measure.marching_cubes(np.pad(field, 1), level, allow_degenerate=False)
    v = (v - .5) * h + lo; t = t.astype(np.int64)
    return (v, t) if vol(v, t) > 0 else (v, t[:, ::-1])


def union(ids, h, sig=.8, cl=0, fill=False, box=None, extra=None, minvol=30., keep=None):
    """many closed pieces -> one clean outer surface"""
    from scipy import ndimage as ndi
    lo, dim = grid([M[i][1] for i in ids], h, 4 * h + cl); o = np.zeros(dim, bool)
    for i in ids: o |= solid(M[i][1], M[i][2], lo, h, dim)
    if extra is not None: o |= extra(lo, h, dim)
    if cl: o = close(o, h, cl)
    if fill: o = ndi.binary_fill_holes(o)
    if box is not None:
        g = [lo[k] + (np.arange(dim[k]) + .5) * h for k in range(3)]
        o &= box(g[0][:, None, None], g[1][None, :, None], g[2][None, None, :])
    V, F = mc(ndi.gaussian_filter(o.astype(np.float32), sig), lo, h); return drop(V, F, minvol, keep)


def each(ids, div=220, lim=(.35, .9), **k):
    """every piece rebuilt alone, then put together (bones keep their joints)"""
    P = []
    for i in ids:
        e = np.ptp(M[i][1], axis=0).max(); V, F = union([i], float(np.clip(e / div, *lim)), **k)
        P.append(coarse(V, F, max(4000, len(F) // 8)))
    return join(P)


def direct(ids, n=4, minvol=3.):
    P = []
    for i in ids:
        V, F = weld(M[i][1], M[i][2])
        if vol(V - V.mean(0), F) < 0: F = F[:, ::-1]
        V, F = drop(V, F, minvol)
        if len(F): P.append((taubin(V, F, n), F))
    return join(P)


def bridge(a, b, r=None):
    """the source stops short in the neck: a plain tube from the upper end of a to the lower end of b (or to a point)"""
    V = M[a][1]; u = V[V[:, 1] > V[:, 1].max() - 3]; p = u.mean(0); ra = np.sqrt(((u - p)[:, [0, 2]] ** 2).sum(1).mean())
    w = V[(V[:, 1] > V[:, 1].max() - 22) & (V[:, 1] < V[:, 1].max() - 14)].mean(0); t0 = p - w
    if isinstance(b, str): W = M[b][1]; l = W[W[:, 1] < W[:, 1].min() + 3]; q = l.mean(0); rb = np.sqrt(((l - q)[:, [0, 2]] ** 2).sum(1).mean()); t1 = W[(W[:, 1] > W[:, 1].min() + 10) & (W[:, 1] < W[:, 1].min() + 16)].mean(0) - q
    else: q = np.array(b, float); rb = r; t1 = q - p
    L = np.linalg.norm(q - p); t0 = t0 / np.linalg.norm(t0) * L; t1 = t1 / np.linalg.norm(t1) * L; n, m = 14, 10
    s = np.linspace(-.04, 1.04, n)[:, None]; C = (2 * s ** 3 - 3 * s ** 2 + 1) * p + (s ** 3 - 2 * s ** 2 + s) * t0 + (3 * s ** 2 - 2 * s ** 3) * q + (s ** 3 - s ** 2) * t1
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, [0, 0, 1.]); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(T, X)
    g = np.linspace(0, 2 * np.pi, m, endpoint=False); R = (ra + (rb - ra) * np.clip(s, 0, 1))[:, :, None]
    V = np.r_[(C[:, None] + R * (np.cos(g)[None, :, None] * X[:, None] + np.sin(g)[None, :, None] * Y[:, None])).reshape(-1, 3), C[:1], C[-1:]]
    i = np.arange(n - 1)[:, None] * m + np.arange(m); j = np.arange(n - 1)[:, None] * m + (np.arange(m) + 1) % m
    F = np.r_[np.c_[i.ravel(), j.ravel(), (i + m).ravel()], np.c_[j.ravel(), (j + m).ravel(), (i + m).ravel()],
              np.c_[np.full(m, n * m), (np.arange(m) + 1) % m, np.arange(m)], np.c_[np.full(m, n * m + 1), (n - 1) * m + np.arange(m), (n - 1) * m + (np.arange(m) + 1) % m]]
    return (V, F) if vol(V - V.mean(0), F) > 0 else (V, F[:, ::-1])


def arteries():
    P = [direct(pick(ARTERY), minvol=120)]
    for s in ('Left', 'Right'): P.append(bridge(pick(s + ' common carotid artery')[0], pick(s + ' internal carotid artery')[0]))
    return join(P)


def veins():
    P = [direct(pick(VEIN), minvol=600)]
    for s, x in (('Left', 31), ('Right', -31)): P.append(bridge(pick(s + ' internal jugular vein')[0], (x, 1478, 84), 3.2))
    return join(P)


def join(P):
    o = np.cumsum([0] + [len(p[0]) for p in P]); return np.concatenate([p[0] for p in P]), np.concatenate([p[1] + k for p, k in zip(P, o)])

# ------------------------------------------------------------------ the skin

def skin(t):
    from scipy import ndimage as ndi
    h = 1.1; sk = pick('Skin')[0]; lo, dim = grid([M[sk][1]], h, 9.); S = solid(M[sk][1], M[sk][2], lo, h, dim)
    g = lambda k, mm: int(round((mm - lo[k]) / h))
    for i in pick('(Left|Right) cornea'):                                # the eyeballs, a little forward, fill the gap between the lids
        v = M[i][1]; v = v[np.abs(v[:, 0] - np.median(v[:, 0])) < 12]; c = np.array([np.median(v[:, 0]), np.median(v[:, 1]), v[:, 2].max() - 12.6])
        G = np.meshgrid(*[(lo[k] + (np.arange(dim[k]) + .5) * h - c[k]) ** 2 for k in range(3)], indexing='ij', sparse=True); S |= G[0] + G[1] + G[2] < 13.6 ** 2
    head = np.s_[g(0, -90):g(0, 90), g(1, 1485):g(1, 1545), g(2, 100):]; S[head] = close(S[head], h, 1.8)     # the slits around the eyes
    l, n = ndi.label(~S); B = l != l[0, 0, 0]; del l, S, n
    inside = B.sum() * h ** 3 / 1e6
    assert inside > 40, 'the skin leaks: %.1f litres' % inside
    f = None
    if not ASIS:
        bx = np.s_[g(0, -75):g(0, 75), g(1, 640):g(1, 850), :]; b = B[bx].copy(); nx, ny, nz = b.shape
        x = lo[0] + (np.arange(bx[0].start, bx[0].stop) + .5) * h; y = lo[1] + (np.arange(bx[1].start, bx[1].stop) + .5) * h
        zi = np.arange(nz); top = np.where(b.any(2), nz - 1 - b[:, :, ::-1].argmax(2), 0)
        front = (top[g(0, -50) - bx[0].start] + top[g(0, 50) - bx[0].start]) / 2
        deep = -8 + 40 * np.clip((818 - y) / 95, 0, 1) ** 1.7
        u = np.clip(1 - np.abs(x) / 48, 0, 1)[:, None]
        lim = front[None] - np.where(deep > 0, deep[None] * u ** 1.3, deep[None] * np.sin(u * np.pi / 2) ** 2) / h
        cut = (np.abs(x)[:, None] < 48) & (y[None] < 818) & (y[None] > 676)
        b &= ~(cut[:, :, None] & (zi[None, None] > lim[:, :, None]))
        B[bx] = b; l, n = ndi.label(b); b = l == np.bincount(l.ravel())[1:].argmax() + 1
        f = ndi.gaussian_filter(B.astype(np.float32), .8); wz = np.clip((lo[2] + np.arange(nz) * h - 15) / 30, 0, 1)
        s = ndi.gaussian_filter(close(b, h, 20.).astype(np.float32), 6.) * wz + ndi.gaussian_filter(b.astype(np.float32), 5.) * (1 - wz)
        r = lambda v, a, c, e: np.clip(np.minimum(v - a, c - v) / e, 0, 1)
        w = (r(x, -62, 62, 16)[:, None] * r(y, 664, 836, 20)[None])[:, :, None]; f[bx] = f[bx] * (1 - w) + s * w
    else: f = ndi.gaussian_filter(B.astype(np.float32), .8)
    del B
    V, F = mc(f, lo, h); V, F = drop(V, F, 1e5, 1); V = taubin(V, F, 12)
    # the grid leaves faint steps: lay the points back onto the smooth source surface (not in the groin)
    from scipy.spatial import cKDTree
    q, qf = weld(M[sk][1], M[sk][2]); qn = normals(q, qf); k = (np.abs(q[:, 0]) > 56) | (q[:, 1] < 655) | (q[:, 1] > 845) | ASIS; q, qn = q[k], qn[k]
    m = normals(V, F); d, i = cKDTree(q).query(V, k=12, workers=2); w = ((qn[i] * m[:, None]).sum(2) > .35) * np.exp(-(d / np.maximum(d[:, 3:4], 1.)) ** 2)
    sh = (((V[:, None] - q[i]) * qn[i]).sum(2) * w)[:, :, None] * qn[i]; sh = sh.sum(1) / np.maximum(w.sum(1), 1e-9)[:, None]
    l = np.linalg.norm(sh, axis=1); far = np.clip((9 - d[:, 0]) / 4, 0, 1) * np.clip((3.2 - l) / 1.2, 0, 1) * (w.sum(1) > .2)
    for _ in range(6):            # no hard border between moved and unmoved points
        t2 = np.zeros(len(V)); n2 = np.zeros(len(V))
        for e0, e1 in ((0, 1), (1, 2), (2, 0)): np.add.at(t2, F[:, e0], far[F[:, e1]]); np.add.at(n2, F[:, e0], 1)
        far = t2 / np.maximum(n2, 1)
    V = taubin(V - sh * far[:, None], F, 2); ref = V, F
    def weight(P):                # more triangles for the face, the hands and the feet
        face = np.exp(-(((P - (0, 1490, 165)) / (48, 56, 60)) ** 2).sum(1)); head = np.clip((P[:, 1] - 1400) / 60, 0, 1)
        return 1 + 6 * head + 220 * face + 6 * np.clip((np.abs(P[:, 0]) - 225) / 25, 0, 1) + 3 * np.clip((0 - P[:, 1]) / 30, 0, 1)
    V, F = simplify(V, F, t, weight); V, F = drop(V, F, 1e5, 1)
    return even(V, F, ref, 2), F

# ------------------------------------------------------------------ the lungs (built, see the header)

def lungs():
    from scipy import ndimage as ndi
    from scipy.spatial import ConvexHull
    from skimage.draw import polygon
    h = 1.5; cage = pick('.* rib|Body of sternum|Manubrium|.* costal cartilage|.* thoracic vertebra')
    lo = np.array([-165., 1040., -30.]); dim = np.ceil(np.array([330., 340., 260.]) / h).astype(int)
    S = lambda ids: np.logical_or.reduce([solid(M[i][1], M[i][2], lo, h, dim) for i in ids])
    bones = S(cage); room = np.zeros(dim, bool)
    for j in range(dim[1]):
        p = np.argwhere(bones[:, max(0, j - 4):j + 5].any(1))
        if len(p) < 20: continue
        q = p[ConvexHull(p).vertices]; a, b = polygon(q[:, 0], q[:, 1], (dim[0], dim[2])); room[a, j, b] = True
    room = ndi.distance_transform_edt(room) * h > 9.5
    dia = S(pick('Diaphragm')); top = np.where(dia.any(1), dim[1] - 1 - dia[:, ::-1].argmax(1), -1)
    i = ndi.distance_transform_edt(top < 0, return_distances=False, return_indices=True); top = top[i[0], i[1]]
    top = ndi.gaussian_filter(top.astype(float), 2); room &= np.arange(dim[1])[None, :, None] > top[:, None, :] + 2
    room &= dist(close(bones, h, 18.), h) > 1.6              # the chest wall: ribs with the gaps between them filled
    mid = S(pick('Wall of (ventricle|left atrium|right atrium)|Cavity of .*') + pick('(Ascending|Descending thoracic|Arch of) aorta|aorta|Arch of aorta|Pulmonary trunk|Trachea|Esophagus|Superior vena cava|Inferior vena cava|.* brachiocephalic vein|Brachiocephalic artery|.*common carotid artery|.*subclavian artery'))
    room &= dist(mid, h) > 3.2
    x = lo[0] + (np.arange(dim[0]) + .5) * h; y = lo[1] + (np.arange(dim[1]) + .5) * h
    room &= (np.abs(x[:, None] - 2) > np.where(y > 1235, 21, 13))[:, :, None]
    hs = S(pick('Wall of (ventricle|left atrium|right atrium)|Cavity of .*')); k = np.where(hs.any(2), dim[2] - 1 - hs[:, :, ::-1].argmax(2), np.where((y < 1215)[None], (100 - lo[2]) / h, 999))
    room &= ~((np.arange(dim[2]) > k[:, :, None]) & ((x > -14) & (x < 50))[:, None, None])      # the notch: the heart touches the chest wall
    D = []; ids = list(LOBES)
    for k in ids: D.append(dist(S(LOBES[k]) & (np.abs(x) > 24)[:, None, None], h))
    D = np.array(D); room &= ndi.gaussian_filter(np.minimum(D.min(0), 60), 3.) < 42
    side = np.array([-1 if k.startswith('lung_r') else 1 for k in ids]); out = {}
    for n in range(len(ids)):      # a lobe never crosses to the other side
        D[n][(x * side[n] < 3)] = 1e3
    big = lambda o: (lambda l: l == np.bincount(l.ravel())[1:].argmax() + 1)(ndi.label(o)[0])
    opened = lambda o, r: ndi.distance_transform_edt(~(ndi.distance_transform_edt(o) * h > r)) * h < r
    both = np.zeros(dim, bool)
    for g in (x < 2, x > 2): both |= big(opened(room & g[:, None, None], 8.))
    f = np.array([ndi.gaussian_filter(np.minimum(d, 60), 4.5) for d in D]); lab = f.argmin(0)
    f = np.array([ndi.gaussian_filter(np.minimum(dist(big(opened(both & (lab == n), 6.)), h), 60), 2.5) for n in range(len(ids))])
    for n in range(len(ids)): f[n][x * side[n] < 3] = 1e3        # bits cut off from their own lobe go to the neighbour
    lab = f.argmin(0); srt = np.sort(f, 0); gap = srt[1] - srt[0] > 1.6                       # the fissures stay open
    for n, k in enumerate(ids):
        o = big(both & (lab == n) & gap)
        V, F = mc(ndi.gaussian_filter(o.astype(np.float32), 2.8), lo, h); V, F = drop(V, F, 1000, 1); out[k] = taubin(V, F, 20), F
    return out

# ------------------------------------------------------------------ what belongs together

SKULL = ('(Ethmoid|Frontal bone|Occipital bone|Sphenoid bone|Vomer|Mandible|(Left|Right) (inferior nasal concha|lacrimal bone|maxilla|nasal bone|'
         'palatine bone|parietal bone|temporal bone|zygomatic bone)|.* tooth)')
BRAIN = ('.* gyrus|.* (occipital lobe|parietal lobule|insula|hippocampus|colliculus|internal capsule|ventricle)|White matter of .*|Cerebellum|Pons|Midbrain|'
         'Medulla oblongata|Hypothalamus|Corpus callosum|Pineal body|Tuber cinereum|Cerebral aqueduct|Third ventricle|Fourth ventricle')
ARM = '{0} (scapula|clavicle|humerus|radius|ulna|scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate|.* metacarpal bone)|.* phalanx of {0} (.* finger|thumb)'
LEG = '{0} (femur|patella|tibia|fibula|talus|calcaneus|cuboid bone|.* cuneiform bone|.* metatarsal bone)|Navicular bone of {0} foot|.* phalanx of {0} .* toe'
LR = '(Left|Right) '
ARTERY = ('Ascending aorta|Arch of aorta|Descending thoracic aorta|Abdominal aorta|Brachiocephalic artery|Celiac trunk|Common hepatic artery|Splenic artery|'
          'Trunk of superior mesenteric artery|Superior mesenteric artery|Inferior mesenteric artery|Basilar artery|' + LR +
          '(common carotid|internal carotid|external carotid|subclavian|axillary|brachial|radial|ulnar|renal|common iliac|external iliac|internal iliac|femoral|'
          'popliteal|anterior tibial|posterior tibial|fibular|dorsalis pedis|vertebral|plantar arch|deep femoral) ?(artery)?|Trunk of (left|right) renal artery')
VEIN = ('Superior vena cava|Inferior vena cava|Azygos vein|' + LR + '(brachiocephalic|internal jugular|external jugular|subclavian|axillary|brachial|medial brachial|basilic|cephalic|radial|ulnar|'
        'renal|common iliac|external iliac|internal iliac|femoral|popliteal|anterior tibial|posterior tibial|great saphenous) vein')
HEARTS = 'Wall of (ventricle|left atrium|right atrium)|Cavity of (left|right) (ventricle|atrium)'
CORONARY = 'Trunk of (right coronary artery|left coronary artery|anterior interventricular branch of left coronary artery)|Circumflex branch of left coronary artery|Posterior interventricular branch of right coronary artery|Marginal branch of right coronary artery|Diagonal branch of .*'


def brainfill(lo, h, dim):
    from scipy import ndimage as ndi
    o = np.zeros(dim, bool)
    for i in pick(BRAIN): o |= solid(M[i][1], M[i][2], lo, h, dim)
    y = lo[1] + (np.arange(dim[1]) + .5) * h
    return (dist(ndi.binary_fill_holes(close(o, h, 6)), h) < 4.5) & (y > 1490)[None, :, None]


PARTS = {   # id: (triangles, how)
    'skin': (20000, lambda t: skin(t)),
    'skull': (16000, lambda t: union(pick(SKULL), .6, .9, 1.5, True, extra=brainfill, keep=3, minvol=500)),
    'spine': (14000, lambda t: each(pick('.* vertebra|Atlas|Axis|Sacrum|Intervertebral disk.*', 'muscle'), 130, (.45, .8), minvol=100)),
    'ribs': (13000, lambda t: each(pick('(Left|Right) .* rib|.* costal cartilage|Body of sternum|Manubrium|Xiphoid process'), 200, (.4, .8), minvol=100)),
    'pelvis': (4400, lambda t: each(pick('(Left|Right) hip bone'), 230, minvol=1000)),
    'arm_l': (7000, lambda t: each(pick(ARM.format('left')), 260, (.35, .8), minvol=20)),
    'arm_r': (7000, lambda t: each(pick(ARM.format('right')), 260, (.35, .8), minvol=20)),
    'leg_l': (7000, lambda t: each(pick(LEG.format('left')), 260, (.4, 1.2), minvol=20)),
    'leg_r': (7000, lambda t: each(pick(LEG.format('right')), 260, (.4, 1.2), minvol=20)),
    'brain': (17000, lambda t: union(pick(BRAIN), .6, 1.1, .9, True, keep=1)),
    'eyes': (1200, lambda t: union(pick('(Left|Right) (sclera|cornea|vitreous body)'), .35, 1, .5, True, keep=2)),
    'heart': (6500, lambda t: union(pick(HEARTS) + pick(CORONARY), .6, 1.3, 1.6, True, keep=1)),
    'aorta': (13000, lambda t: arteries()),
    'veins': (12500, lambda t: veins()),
    'lungvessels': (3400, lambda t: union(pick('Pulmonary trunk|(Left|Right) pulmonary artery|(Left|Right) (superior|inferior) pulmonary vein'), .5, 1, .5, True)),
    'lung_ru': (3600, None), 'lung_rm': (2400, None), 'lung_rl': (3600, None), 'lung_lu': (3800, None), 'lung_ll': (3600, None),
    'windpipe': (10000, lambda t: union(pick('Trachea|(Left|Right) main bronchus( proper)?|.* bronchial tree'), .55, .8, .6, True, minvol=40)),
    'voicebox': (2400, lambda t: union(pick('(Thyroid|Cricoid|.* arytenoid) cartilage|Epiglottis|Hyoid bone'), .35, .9, .4, minvol=40)),
    'diaphragm': (4000, lambda t: union(pick('Diaphragm'), .8, .8, .8, keep=1)),
    'gullet': (1300, lambda t: union(pick('Esophagus'), .6, 1.5, 0, True, keep=1)),
    'stomach': (2800, lambda t: union(pick('Stomach'), .7, 2., 0, True, keep=1)),
    'liver': (4200, lambda t: union(pick('Hepatovenous segment .*|Caudate lobe of liver'), .8, 1.3, 3, True, keep=1)),
    'gallbladder': (1300, lambda t: union(pick('Gallbladder|Cystic duct|Common hepatic duct|Common bile duct|Bile duct'), .4, 1.2, .4, True, keep=1)),
    'pancreas': (1900, lambda t: union(pick('Parenchyma of pancreas|Pancreas'), .5, 1.2, .5, True, keep=1)),
    'spleen': (1400, lambda t: union(pick('Spleen'), .6, 2, 0, True, keep=1)),
    'small_intestine': (13000, lambda t: union(pick('Duodenum|.* part of (jejunum|ileum)'), .7, 1.6, 0, True)),
    'large_intestine': (9000, lambda t: union(pick('(Ascending|Transverse|Descending|Sigmoid) colon|Rectum|Ileocecal junction|Cecum|Appendix|Taenia .*'), .7, 1.3, 1., True)),
    'kidney_l': (2000, lambda t: union(pick('Left kidney'), .5, 1.6, 0, True, keep=1)),
    'kidney_r': (2000, lambda t: union(pick('Right kidney'), .5, 1.6, 0, True, keep=1)),
    'ureters': (1100, lambda t: union(pick('(Left|Right) ureter'), .5, .8, 0, True)),
    'bladder': (1000, lambda t: union(pick('Urinary bladder'), .6, 4.5, 0, True, keep=1)),
    'adrenals': (1200, lambda t: union(pick('(Left|Right) adrenal gland'), .35, 1.2, .35, True, keep=2)),
}
WEIGHT = {'skull': lambda P: 1 + 12 * np.exp(-(((P - (0, 1459, 165)) / (36, 24, 34)) ** 2).sum(1))}      # the teeth
SMOOTH = {'stomach', 'liver', 'spleen', 'kidney_l', 'kidney_r', 'bladder', 'gullet', 'pancreas', 'heart', 'h_ventricles', 'h_lv', 'h_rv', 'h_la', 'h_ra', 'h_left_atrium', 'h_right_atrium', 'h_cava'}
HPARTS = {
    'h_ventricles': (13000, lambda t: union(pick('Wall of ventricle'), .4, .9, 0, keep=1)),
    'h_left_atrium': (4500, lambda t: union(pick('Wall of left atrium'), .4, .9, 0, keep=1)),
    'h_right_atrium': (5000, lambda t: union(pick('Wall of right atrium'), .4, .9, 0, keep=1)),
    'h_lv': (2600, lambda t: union(pick('Cavity of left ventricle'), .4, 1.4, 0, True, keep=1)),
    'h_rv': (2600, lambda t: union(pick('Cavity of right ventricle'), .4, 1.4, 0, True, keep=1)),
    'h_la': (2000, lambda t: union(pick('Cavity of left atrium'), .4, 1.4, 0, True, keep=1)),
    'h_ra': (2000, lambda t: union(pick('Cavity of right atrium'), .4, 1.4, 0, True, keep=1)),
    'h_aorta': (4500, lambda t: union(pick('Ascending aorta|Arch of aorta|Descending thoracic aorta|Descending aorta|Brachiocephalic artery|Left common carotid artery|Left subclavian artery'), .45, 1.1, .5, True, keep=1,
                                      box=lambda x, y, z: (y > 1176) & (y < 1336) & (x < 44) & (x > -26))),
    'h_pulmonary': (4000, lambda t: union(pick('Pulmonary trunk|(Left|Right) pulmonary artery'), .45, 1.1, .5, True, keep=1, box=lambda x, y, z: (x < 70) & (x > -56))),
    'h_cava': (2200, lambda t: union(pick('Superior vena cava|Inferior vena cava'), .45, 1.2, .4, True, box=lambda x, y, z: y > 1152)),
    'h_lungveins': (2600, lambda t: union(pick('(Left|Right) (superior|inferior) pulmonary vein'), .4, 1, .4, True)),
    'h_coronary': (9000, lambda t: union(pick('.* of (left|right) coronary artery|(Right|Left) conus artery|Septal branch of anterior interventricular artery'), .28, .8, .3, True, minvol=4)),
    'h_veins': (5000, lambda t: union(pick('Coronary sinus|(Great|Middle|Small) cardiac vein|Anterior interventricular vein|(Right|Left) marginal vein|Posterior vein of left ventricle|Anterior cardiac vein'), .28, .8, .3, True, minvol=4)),
    'h_valves': (7000, lambda t: union(pick('.* leaflet of (mitral|tricuspid) valve|.* cusp of (aortic|pulmonary) valve'), .25, .8, 0, minvol=4)),
    'h_papillary': (1800, lambda t: union(pick('.*papillary muscle.*'), .35, 1, 0, True, minvol=4)),
}

SIDE = {'l': 'Left', 'r': 'Right'}
def area(names, h=.5, sig=.8, cl=.5, **k): return lambda t: union(pick(names), h, sig, cl, True, **k)
BPARTS = {**{'b_%s_%s' % (n, a): (t, area(p.replace('@', SIDE[a]), minvol=60, keep=1)) for n, t, p in (
    ('front', 8000, '@ (superior|middle|inferior) frontal gyrus|@ orbital gyrus'), ('motor', 2600, '@ precentral gyrus'), ('touch', 2200, '@ postcentral gyrus'),
    ('side', 4200, '@ (superior parietal lobule|supramarginal gyrus|angular gyrus)'), ('hear', 5600, '@ (superior|middle|inferior) temporal gyrus|(Anterior|Posterior) part of %s superior temporal gyrus|@ (fusiform|parahippocampal) gyrus'),
    ('see', 3200, '@ occipital lobe')) for a in 'lr' for p in [p.replace('%s', SIDE[a].lower())]},
    'b_little': (9000, area('Cerebellum', .5, .7, .3, keep=1)),
    'b_stem': (4000, area('Pons|Midbrain|Medulla oblongata|(Left|Right) (superior|inferior) colliculus', keep=1)),
    'b_ring': (2600, area('(Left|Right) cingulate gyrus')), 'b_insula': (1600, area('(Left|Right) insula')),
    'b_bridge': (1600, area('Corpus callosum', keep=1)), 'b_relay': (1200, area('(Left|Right) thalamus')),
    'b_memory': (1600, area('(Left|Right) hippocampus', .4, .7)), 'b_alarm': (500, area('(Left|Right) amygdala', .4, .7)),
    'b_habit': (2600, area('(Left|Right) (caudate nucleus|putamen|globus pallidus)', .4, .7)),
    'b_rooms': (3000, area('(Left|Right) lateral ventricle|Third ventricle|Fourth ventricle|Cerebral aqueduct', .4, .7)),
    'b_pea': (300, area('Pituitary gland', .3, .8)),
    'b_cables': (8000, area('White matter of (left|right) cerebral hemisphere', .6, .9)),
}
def other(k):                      # the source files the left upper fold of the temporal lobe under "right" as well: the right lobe is the left one, mirrored
    def f(t): V, F = BPARTS[k][1](t); return V * (-1, 1, 1) - (1., 0, 0), F[:, ::-1]
    return f
BPARTS['b_hear_r'] = (5600, other('b_hear_l'))

# ------------------------------------------------------------------ packing

def strip_order(F):
    """walk from triangle to neighbour triangle: small numbers, small file"""
    n = len(F); E = {}
    for i, t in enumerate(F.tolist()):
        for k in range(3): E.setdefault((t[k], t[(k + 1) % 3]), []).append(i)
    used = bytearray(n); out = []; L = F.tolist(); stack = []; nxt = 0
    while len(out) < n:
        while stack and used[stack[-1][0]]: stack.pop()
        if stack: i, (a, b) = stack.pop()
        else:
            while used[nxt]: nxt += 1
            i = nxt; a, b = L[i][0], L[i][1]
        while True:
            used[i] = 1; t = L[i]; k = t.index(a); t = t[k:] + t[:k]
            out.append(t); c = t[2]; i = -1
            for e in ((c, b), (a, c)):                            # neighbours see the edge the other way round
                for j in E.get(e, ()):
                    if not used[j]:
                        if i < 0: i = j; a2, b2 = e
                        else: stack.append((j, e))
                        break
            if i < 0: break
            a, b = a2, b2
    return np.array(out, np.int64)


def pack(parts, path, grain=.05):
    head, blob = [], []
    for k, (V, F) in parts.items():
        F = strip_order(F); u, first = np.unique(F.ravel(), return_index=True); order = u[np.argsort(first)]
        new = np.zeros(len(V), np.int64); new[order] = np.arange(len(order)); F = new[F]; V = V[order]
        V = np.c_[V[:, 0], V[:, 1] - MID, V[:, 2] - 95.] / HALF    # 95 mm: the body's middle from front to back
        c = np.round((V.min(0) + V.max(0)) / 2, 5); s = float(np.abs(V - c).max() * 1.0001); s = float('%.6g' % s)
        g = max(1, int(grain / HALF / s * 32767)); q = np.round((V - c) / s * 32767 / g).astype(np.int64) * g; q = np.clip(q, -32767, 32767)
        d = np.diff(q, axis=0, prepend=0).T.ravel().astype(np.int64)
        d = ((d + 32768) % 65536 - 32768).astype('<i2')
        i = F.ravel(); hi = np.maximum.accumulate(np.r_[-1, i[:-1]]) + 1; z = hi - i
        assert len(V) < 65000 and z.min() >= 0
        head.append(dict(id=k, n=len(V), t=len(F), c=[float(a) for a in c], s=s)); blob += [d.tobytes(), z.astype('<u2').tobytes()]
    j = json.dumps({'parts': head}, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    raw = b'H3B1' + struct.pack('<I', len(j)) + j + b''.join(blob)
    with open(path, 'wb') as h: h.write(gzip.compress(raw, 9, mtime=0))
    return os.path.getsize(path), head


def unpack(path):
    """own reader, only from the format note"""
    raw = gzip.decompress(open(path, 'rb').read()); assert raw[:4] == b'H3B1'
    n = struct.unpack_from('<I', raw, 4)[0]; J = json.loads(raw[8:8 + n]); p = 8 + n; out = {}; assert p % 4 == 0
    for h in J['parts']:
        q = np.frombuffer(raw, '<i2', 3 * h['n'], p).reshape(3, -1); p += 6 * h['n']
        xyz = np.cumsum(q.astype(np.int16), axis=1, dtype=np.int16).T        # wraps around by itself
        z = np.frombuffer(raw, '<u2', 3 * h['t'], p); p += 6 * h['t']
        hi = np.r_[0, np.cumsum(z == 0)[:-1]]; out[h['id']] = (np.array(h['c']) + xyz / 32767 * h['s'], (hi - z.astype(np.int64)).reshape(-1, 3))
    assert p == len(raw); return J, out


def check(path, limit):
    J, P = unpack(path); size = os.path.getsize(path); ok = True
    print('%s  %d parts  %d triangles  %.1f KB' % (os.path.basename(path), len(P), sum(len(f) for _, f in P.values()), size / 1000))
    for h in J['parts']:
        V, F = P[h['id']]; k, l, v = comps(V, F)
        e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, c = np.unique(e, axis=0, return_counts=True)
        # the same edge twice in the same direction = two neighbours wound differently
        d = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; _, dc = np.unique(d, axis=0, return_counts=True)
        bad = []
        if F.min() != 0 or F.max() != h['n'] - 1: bad.append('index range')
        if len(np.unique(F)) != h['n']: bad.append('unused points')
        if vol(V, F) <= 0 or (v <= 0).any(): bad.append('inside out: %d of %d pieces' % ((v <= 0).sum(), k))
        if (c == 1).sum() > .004 * len(c): bad.append('%d open edges' % (c == 1).sum())
        if (dc > 1).sum() > .004 * len(c): bad.append('%d flipped edges' % (dc > 1).sum())
        if np.abs(V).max() > 1.01: bad.append('out of range')
        if (F[:, 0] == F[:, 1]).any() or (F[:, 1] == F[:, 2]).any(): bad.append('flat triangles')
        ok &= not bad
        print('  %-16s n %6d  t %6d  pieces %3d  vol %8.1f ml  open %3d  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f  %s' % (
            h['id'], h['n'], h['t'], k, vol(V, F) * HALF ** 3 / 1000, (c == 1).sum(), *np.c_[V.min(0), V.max(0)].ravel(), '; '.join(bad) or 'ok'))
    if size > limit: ok = False; print('  too big: %d > %d' % (size, limit))
    return ok

# ------------------------------------------------------------------ run

def job(k):
    t0 = time.time()
    try:
        if k == 'lungs':
            r = {}
            for a, ref in lungs().items(): V, F = simplify(*ref, PARTS[a][0]); r[a] = even(V, F, ref), F
        else:
            t, fn = {**PARTS, **HPARTS, **BPARTS}[k]; V, F = fn(t); ref = V, F; V, F = simplify(V, F, t, WEIGHT.get(k)); V, F = drop(V, F, .5)
            if k in SMOOTH: V = even(V, F, ref)
            r = {k: (V, F)}
    except Exception as e:
        import traceback; traceback.print_exc(); return k, {}, 0
    return k, r, time.time() - t0


def main():
    global ASIS
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; ASIS = '--as-is' in sys.argv
    only = next((x.split('=')[1].split(',') for x in sys.argv if x.startswith('--only=')), None)
    files = [(os.path.join(OUT, 'body.bin'), PARTS, 950000), (os.path.join(OUT, 'heart.bin'), HPARTS, 350000), (os.path.join(OUT, 'brain.bin'), BPARTS, 420000)]
    if '--check' in sys.argv: sys.exit(0 if all([check(p, lim) for p, _, lim in files if os.path.exists(p)]) else 1)
    folder = a[0]; cache = os.path.join(a[1] if len(a) > 1 else folder, 'holo_parts.npz')
    os.makedirs(OUT, exist_ok=True); load(folder); print(len(M), 'pieces read', flush=True)
    done = {}
    if only and os.path.exists(cache):
        z = np.load(cache); done = {k[:-2]: (z[k], z[k[:-2] + '.F']) for k in z.files if k.endswith('.V')}
    todo = [k for k in ['skin', 'lungs'] + [k for k in PARTS if k != 'skin' and not k.startswith('lung_')] + list(HPARTS) + list(BPARTS) if not only or k in only]
    with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex:
        for k, r, s in ex.map(job, todo):
            done.update(r); print('%-16s %6.1f s  %s' % (k, s, ' '.join('%s:%d' % (i, len(f)) for i, (v, f) in r.items())), flush=True)
    np.savez(cache, **{k + e: v[i] for k, v in done.items() for i, e in enumerate(('.V', '.F'))})
    for path, P, lim in files:
        got = {k: done[k] for k in P if k in done}
        if got and (not only or set(only) & set(P)): pack(got, path); check(path, lim)


if __name__ == '__main__': main()
