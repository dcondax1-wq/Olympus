"""The brain: two halves from smooth-joined ovals, folds grown on the surface (a pattern that finds its own even width, like real gyri), with the
grooves everybody has (central, lateral, the long temporal ones) drawn in first; then cerebellum and stem.  python brain.py head.npz out.npz
Units: 1 = half the length of the brain, x right, y up, z to the face, centre = middle of the cerebrum. Parts: 0 cerebrum, 1 cerebellum, 2 stem."""
import sys, numpy as np, scipy.sparse as sp
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
rng = np.random.default_rng(5)
def ell(p, c, r):
    k = (p - np.array(c)) / np.array(r); d = np.linalg.norm(k, axis=-1); g = np.linalg.norm(k / np.array(r), axis=-1) + 1e-9; return d * (d - 1) / g
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def rot(p, c, a):                                                                         # turn about x: + lifts the front
    q = p - np.array(c); s, k = np.sin(a), np.cos(a); return np.stack([q[..., 0], q[..., 1] * k - q[..., 2] * s, q[..., 1] * s + q[..., 2] * k], -1)
def half(p):                                                                              # the right half (x > 0)
    d = ell(p, (.29, .10, .36), (.40, .50, .62)); d = smin(d, ell(p, (.33, .16, -.10), (.44, .53, .62)), .14); d = smin(d, ell(p, (.27, .02, -.58), (.37, .43, .42)), .12)
    d = smin(d, ell(p, (.22, -.13, .60), (.25, .22, .34)), .10)
    t = ell(rot(p, (.46, -.335, .08), -.24), (0, 0, 0), (.265, .235, .56)); d = smin(d, t, .02)                                    # the temporal lobe, the lateral groove above it
    d = np.maximum(d, -(p[..., 1] + .33 + .10 * np.cos(p[..., 2] * 2.2)) * .8 - 9 * (p[..., 0] > .2)) if 0 else d
    m = .022 - p[..., 0]; h = np.clip(.5 - .5 * (d - m) / .05, 0, 1); return m * (1 - h) + d * h + .05 * h * (1 - h) if 0 else -smin(-d, -m, .05)
def mc(fn, lo, hi, s):
    ax = [np.arange(a, b, s) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); v, f, _, _ = marching_cubes(fn(G), 0); return v * s + np.array(lo), f
def lap(v, f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); n = len(v); W = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); W = ((W + W.T) > 0).astype(float); return sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W
def nrm(v, f):
    N = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); o = np.zeros_like(v)
    for j in range(3): np.add.at(o, f[:, j], N)
    return o / (np.linalg.norm(o, axis=1)[:, None] + 1e-12)
S = .0135
v, f = mc(half, (-.05, -.75, -1.1), (.85, .75, 1.1), S); A = lap(v, f)
for _ in range(6): v = A @ v
x, y, z = v.T; n0 = nrm(v, f)
def smooth(u, n):
    for _ in range(n): u = A @ u
    return u
# the pattern: keep only folds of one width, sharpen, again and again
u = rng.normal(size=len(v)); lat = np.clip((x - .25) / .25, 0, 1)
cen = z - (.02 + .30 * (.55 - y)) + .040 * np.sin(y * 15 + 1) + .02 * np.sin(y * 31)                                  # signed distance to the central groove (leans forward as it goes down)
tl = y + .125 + .30 * (z - .10); tw = np.exp(-((tl + .18) / .2) ** 2) * (tl < 0) * (x > .28) * (z > -.6)                       # height above the lateral groove, which climbs to the back
lg = np.exp(-(tl / .030) ** 2) * np.clip((z + .42) * 8, 0, 1) * np.clip((.62 - z) * 8, 0, 1) * np.clip((x - .2) * 8, 0, 1)
cw = np.exp(-(cen / .13) ** 2) * (tl > .02) * np.clip(tl * 6, 0, 1)
guide = -np.cos(np.clip(np.abs(cen), 0, .13) / .13 * 2 * np.pi) * cw * 2.2 - np.cos((tl + .035 * np.sin(z * 11) + .02 * np.sin(z * 23 + 1)) / .14 * 2 * np.pi) * tw * 1.2
fr = np.clip((z - .35) * 3, 0, 1) * (y > .0); guide += .22 * fr * np.cos((y + x * .5 + .05 * np.sin(z * 17 + x * 6)) / .14 * 2 * np.pi)                      # frontal folds run front to back
a, b = 9, 24
for i in range(70):
    q = smooth(u, a); w = q - smooth(q, b); w /= w.std(); u = np.tanh(1.6 * w + .17 + guide * (.75 if i < 26 else .05) + (rng.normal(size=len(v)) * .25 if i < 20 else 0))
u = smooth(u, 3); u = np.clip(u / np.percentile(np.abs(u), 92), -1, 1)
r = np.clip((u + .85) / 1.35, 0, 1); hgt = r ** .6 * (1 - lg)                                             # broad round crowns, narrow deep grooves
med = np.clip((x - .03) / .05, 0, 1)
v1 = v + n0 * ((hgt - 1) * .058 * (.35 + .65 * med))[:, None]
for _ in range(2): v1 = v1 * .5 + (A @ v1) * .5
def mir(v, f): w = v * [-1, 1, 1]; return w, f[:, ::-1]
# the left half gets its own folds: same shape, pattern from another seed would double the work; shift the noise by reading the pattern of a turned copy
u2 = rng.normal(size=len(v))
for i in range(70):
    q = smooth(u2, a); w = q - smooth(q, b); w /= w.std(); u2 = np.tanh(1.6 * w + .17 + guide * (.75 if i < 26 else .05) + (rng.normal(size=len(v)) * .25 if i < 20 else 0))
u2 = smooth(u2, 3); u2 = np.clip(u2 / np.percentile(np.abs(u2), 92), -1, 1); h2 = np.clip((u2 + .85) / 1.35, 0, 1) ** .6 * (1 - lg)
v2 = v + n0 * ((h2 - 1) * .058 * (.35 + .65 * med))[:, None]
for _ in range(2): v2 = v2 * .5 + (A @ v2) * .5
v2, f2 = mir(v2, f)
# cerebellum: fine level leaves; stem: a leaning column that swells once (pons)
def cb(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return smin(ell(q, (.23, -.55, -.56), (.32, .225, .31)), ell(q, (0, -.54, -.55), (.13, .19, .25)), .06)
vc, fc = mc(cb, (-.65, -.85, -1), (.65, -.25, -.15), .0088); Ac = lap(vc, fc)
for _ in range(6): vc = Ac @ vc
nc = nrm(vc, fc); ph = (vc[:, 1] + .22 * np.abs(vc[:, 0]) + .10 * (vc[:, 2] + .56)) / .047 + .35 * np.sin(vc[:, 0] * 9 + vc[:, 2] * 4)      # leaves run level round the back, dipping at the sides
lf = .5 + .5 * np.cos(ph * 2 * np.pi); hc = np.clip(lf * 1.5, 0, 1) ** .7 * np.clip(np.abs(vc[:, 0]) / .05, .3, 1); vc = vc + nc * ((hc - 1) * .024)[:, None]
def st(p):
    y = p[..., 1]; zc = -.17 - .20 * np.clip(-(y + .30), 0, 2) ; k = np.clip((-(y) - .22) / .85, 0, 1); R = .135 - .055 * k + .055 * np.exp(-((y + .50) / .11) ** 2)
    return np.maximum(np.hypot(p[..., 0], (p[..., 2] - zc - .03 * np.exp(-((y + .5) / .12) ** 2)) * 1.05) - R, np.maximum(-1.28 - y, y + .20))
vs, fs = mc(st, (-.4, -1.35, -.8), (.4, -.1, .3), .016); As = lap(vs, fs)
for _ in range(6): vs = As @ vs
hs = .75 + .25 * np.cos(vs[:, 0] * 60)
V = np.concatenate([v1, v2, vc, vs]); F = np.concatenate([f, f2 + len(v), fc + 2 * len(v), fs + 2 * len(v) + len(vc)])
hh = np.concatenate([hgt, h2, hc, hs]); part = np.concatenate([np.zeros(2 * len(v)), np.ones(len(vc)), np.full(len(vs), 2)]).astype(int)
flat = np.concatenate([v, v * [-1, 1, 1], vc, vs]); np.savez_compressed(sys.argv[1], v=V, f=F, h=hh, part=part, flat=flat, n=nrm(V, F)); print(len(V), len(F))
