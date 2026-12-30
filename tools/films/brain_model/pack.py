"""The brain surface (cortex.py) + one sculpted vertebra -> tools/web_public/renaissance/brain/anatomy.bin (gzip; read by brain/anatomy.js).

    python3 -I pack.py cortex.npz ../../web_public/renaissance/brain/anatomy.bin [site-packages]
    python3 -I pack.py fine.npz ../../web_public/renaissance/brain/anatomy-fine.bin [site-packages] fine      (cortex.py with 250000: the finer folds for looking close, in pieces of under 65536 points;
                                                                                                               'SB2' + how many pieces + 4 empty, then points and triangles of each, then the pieces)

Inside: 'SB1' + 5 numbers (brain points, brain triangles, vertebra points, vertebra triangles, 0), then for each of the two: places (int16 x3, steps from the point before),
normals (int8 x3), light (uint8: open to the outside, how high on a ridge, little brain), triangles (uint16, how far below the next new point). Brain scan: Colin 27, (C) 1993-2009 Louis Collins,
McConnell Brain Imaging Centre, Montreal Neurological Institute, McGill University (free to use, copy, change and share with this notice).
"""
import gzip, struct, sys
import numpy as np
if len(sys.argv) > 3: sys.path.insert(0, sys.argv[3])
from scipy import ndimage as nd
from skimage import measure
import fast_simplification as fs
S, R = .0115, 1.25                                       # millimetres -> the page's size (brain 2 wide); the box the numbers live in
sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))

def order(F):                                            # triangles next to each other stay next to each other, points in the order they are first used
    c = F.astype(np.int64); k = np.argsort(c.min(1), kind='stable'); F = F[k]; seen, first = np.unique(F.ravel(), return_index=True); old = seen[np.argsort(first)]; new = np.empty(F.max() + 1, np.int64); new[old] = np.arange(len(old)); return old, new[F]
def spatial(P, F):                                       # points along a winding path through the box, so the steps are small
    q = ((P - P.min(0)) / np.ptp(P, axis=0).max() * 1023).astype(np.int64); m = np.zeros(len(P), np.int64)
    for b in range(10): m |= sum(((q[:, a] >> b) & 1) << (3 * b + a) for a in range(3))
    o = np.argsort(m); r = np.empty(len(P), np.int64); r[o] = np.arange(len(P)); return o, r[F]
def lump(P, N, L, F):
    o, F = spatial(P, F); P, N, L = P[o], N[o], L[o]; o, F = order(F); P, N, L = P[o], N[o], L[o]; assert len(P) < 65536
    q = np.round(P / R * 32767).astype(np.int32); d = np.diff(q, axis=0, prepend=0).astype(np.int16).T; i = F.ravel().astype(np.int64); hi = np.maximum.accumulate(np.r_[-1, i[:-1]]) + 1; z = hi - i; assert z.min() >= 0 and z.max() < 65536     # how far below the next new point; 0 = that new point
    return d.tobytes() + np.round(np.clip(N, -1, 1) * 127).astype(np.int8).T.tobytes() + np.round(np.clip(L, 0, 1) * 255).astype(np.uint8).T.tobytes(), z.astype(np.uint16).tobytes(), len(P), len(F)

d = np.load(sys.argv[1]); mm, n = d['mm'], d['n']; P = np.stack([-(mm[:, 1] + 17) * S, (mm[:, 2] - 19.5) * S, mm[:, 0] * S], 1); N = np.stack([-n[:, 1], n[:, 2], n[:, 0]], 1); F = d['f'].astype(np.int64)
t = P[F]; g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); flip = (g * N[F].mean(1)).sum(1) < 0; F[flip] = F[flip][:, ::-1]
little = sm(-.50, -.58, P[:, 1]) * sm(.22, .34, P[:, 0]); L = np.stack([d['open'] ** .8, sm(np.percentile(d['fine'], 4), np.percentile(d['fine'], 96), d['fine']), little], 1)
if len(sys.argv) > 4 and sys.argv[4] == 'fine':          # cut from front to back into pieces; points on a cut are in both, with the same normal, so no seam shows
    c = P[F].mean(1)[:, 0]; cuts = np.quantile(c, np.linspace(0, 1, 4)); out = []
    for i in range(3):
        f = F[(c >= cuts[i]) & ((c < cuts[i + 1]) | (i == 2))]; u, f = np.unique(f, return_inverse=True); out.append(lump(P[u], N[u], L[u], f.reshape(-1, 3)))
    raw = b'SB2\0' + struct.pack('<5I', len(out), 0, 0, 0, 0) + b''.join(struct.pack('<2I', o[2], o[3]) for o in out) + b''.join(o[0] + o[1] for o in out)
    z = gzip.compress(raw, 9, mtime=0); open(sys.argv[2], 'wb').write(z); print('fine', [o[2:] for o in out], 'raw', len(raw), 'packed', len(z)); sys.exit()
A = lump(P, N, L, F)

# one vertebra: body with a waist, the ring behind it, the thorn that points back and down, two arms, four small joints. b = back, u = up, z = side
H = .022; b, u, z = np.meshgrid(np.arange(-.8, 2.2, H), np.arange(-1.15, .8, H), np.arange(-1.55, 1.55, H), indexing='ij'); p = np.stack([b, u, z], -1)
def cap(a, c, ra, rc, k=(1, 1, 1)):                       # a rounded rod, thicker at one end, flat if k says so
    a, c, k = np.array(a, float), np.array(c, float), np.array(k, float); q = (p - a) / k; e = (c - a) / k; t = np.clip((q @ e) / (e @ e), 0, 1); return np.linalg.norm(q - t[..., None] * e, axis=-1) - (ra + (rc - ra) * t)
def join(x, y, k): h = np.clip(.5 + .5 * (y - x) / k, 0, 1); return y * (1 - h) + x * h - k * h * (1 - h)
w = .56 * (1 - .13 * (1 - np.clip(u / .36, -1, 1) ** 2)); rad = np.sqrt(((b + .05) / 1.) ** 2 + (z / 1.22) ** 2) - w; fl = np.abs(u) - .36; bone = np.minimum(np.maximum(rad, fl), 0) + np.sqrt(np.maximum(rad, 0) ** 2 + np.maximum(fl, 0) ** 2) - .05
ring = np.sqrt((np.sqrt(((b - .74) / 1.) ** 2 + (z / 1.15) ** 2) - .40) ** 2 + ((u - .03) / 1.5) ** 2) - .105
bone = join(bone, ring, .12); bone = join(bone, cap([1.08, -.02, 0], [1.95, -.78, 0], .13, .12, (1, 1.35, .75)), .16); bone = join(bone, np.linalg.norm(p - np.array([1.98, -.8, 0]), axis=-1) - .13, .10)
for s in (-1, 1):
    bone = join(bone, cap([.66, .04, .36 * s], [.98, .10, 1.28 * s], .14, .085, (1, 1, 1)), .14); bone = join(bone, np.linalg.norm(p - np.array([1.0, .11, 1.3 * s]), axis=-1) - .125, .08)
    for v in (-1, 1): bone = join(bone, cap([.80 + .06 * v, .05, .36 * s], [.86 - .05 * v, .47 * v, .37 * s], .12, .10), .10)
bone = nd.gaussian_filter(bone, 1.); V, T, _, _ = measure.marching_cubes(bone, 0.); V, T = fs.simplify(V.astype(np.float32), T.astype(np.int32), target_reduction=1 - 2300 / len(T), agg=5)
G = np.stack(np.gradient(nd.gaussian_filter(bone, 1.6)), -1); M = np.stack([nd.map_coordinates(G[..., c], V.T, order=1) for c in range(3)], 1); M /= np.linalg.norm(M, axis=1, keepdims=True)
far = nd.map_coordinates(nd.gaussian_filter((bone < 0).astype(np.float32), 7), V.T, order=1); V = V * H + np.array([-.8, -1.15, -1.55]); T = T.astype(np.int64); t = V[T]; g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); flip = (g * M[T].mean(1)).sum(1) < 0; T[flip] = T[flip][:, ::-1]
B = lump(V * .5, M, np.stack([1 - sm(.2, .9, far) * .8, 1 - sm(.15, .75, far), 0 * far], 1), T)
raw = b'SB1\0' + struct.pack('<5I', A[2], A[3], B[2], B[3], 0) + A[0] + A[1] + B[0] + B[1]
out = gzip.compress(raw, 9, mtime=0); open(sys.argv[2], 'wb').write(out); print('brain', A[2:], 'vertebra', B[2:], 'raw', len(raw), 'packed', len(out))
np.concatenate([V * .5, M, np.stack([1 - sm(.2, .9, far) * .8, far, far], 1)], 1).astype(np.float32).tofile('v0.v'); T.astype(np.uint32).tofile('v0.f')
