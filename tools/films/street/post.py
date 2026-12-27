"""From Cycles' light (exr with depth) to the picture: mist round every lamp (exact line integral, so no noise), fine rain, bloom, film curve."""
import numpy as np, math, OpenEXR
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, median_filter
def read(f):
    ch = {k: v for p in OpenEXR.File(f, separate_channels=True).parts for k, v in p.channels.items()}; g = lambda e: ch[[k for k in ch if k.endswith(e)][0]].pixels.astype(np.float32); return np.stack([g('Combined.R'), g('Combined.G'), g('Combined.B')], 2), np.minimum(g('Depth.V' if any(k.endswith('Depth.V') for k in ch) else 'Depth.Z'), 400.)
def rays(M, tanx, tany, W, H): x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); d = np.stack([x * tanx, y * tany, -np.ones_like(x)], 2); n = np.linalg.norm(d, axis=2); return d @ np.asarray(M)[:3, :3].T / n[..., None], n
def mist(M, tanx, tany, W, H, z, lights, haze=(.0002, .0006, .0018), dens=.012):
    z = median_filter(z, max(3, round(H / 130) | 1)); s = 2; d, n = rays(M, tanx, tany, W // s, H // s); zz = z[::s, ::s][:H // s, :W // s]; o = np.asarray(M)[:3, 3]; t = zz; k = np.exp(-t * dens); A = np.asarray(haze) * (1 - k)[..., None]
    for p, c, soft, nrm in lights:
        L = np.asarray(p) - o; b = d @ L; h = np.sqrt(np.maximum(L @ L - b * b, soft)); g = (np.arctan((t - b) / h) + np.arctan(b / h)) / h
        if nrm is not None: q = d * np.minimum(np.maximum(b, 0), t)[..., None] - L; g = g * np.clip((q @ np.asarray(nrm)) * .7 + .25, 0, 1)
        A = A + g[..., None] * np.asarray(c)
    A = np.stack([gaussian_filter(A[..., i], H * .0008) for i in range(3)], 2); up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BICUBIC)); return np.stack([up(A[..., i]) for i in range(3)], 2), gaussian_filter(np.exp(-z * dens), H * .0012)
# falls a whole number of times in 8 s, so a loop of the page can go on where a film ends (with a still camera)
def rain(img, z, M, tanx, tany, lamps, t, n=9000, sh=1 / 48, amp=1.0, seed=6, ground=None):
    H, W = z.shape; g = np.random.default_rng(seed); M = np.asarray(M); o = M[:3, 3]; v = 14 * g.integers(4, 6, n) / 8.0; c = o + -M[:3, 2] * 9; box = np.array([18., 26., 14.]); P = g.uniform(0, 1, (n, 3)) * box; P[:, 2] -= v * t; lo = c - box / 2; P = lo + (P - lo) % box
    e = np.zeros(n)
    for L in lamps: e += 1 / (.5 + ((P - np.asarray(L))**2).sum(1))**1.1
    k = e > .03; P, e, v = P[k], np.minimum(e[k], 1.2), v[k]; S = 48
    for j in range(S):
        Q = P + np.stack([.0 * v, 0 * v, -v], 1) * (sh * (j / S - .5)); q = (Q - o) @ M[:3, :3]; d = -q[:, 2]; ok = d > .6; x = (q[:, 0] / np.maximum(d, .1) / tanx * .5 + .5) * W - .5; y = (.5 - q[:, 1] / np.maximum(d, .1) / tany * .5) * H - .5; X, Y = np.floor(x).astype(int), np.floor(y).astype(int); ok &= (X >= 0) & (Y >= 0) & (X < W - 1) & (Y < H - 1); X, Y, fx, fy, a, D = X[ok], Y[ok], (x - np.floor(x))[ok], (y - np.floor(y))[ok], e[ok], d[ok]; vis = D < z[Y, X]; a = a * vis * amp * np.minimum(1, (H / 874) * 1.6 / D * 4) / S * 6
        for u, w_, f in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)): np.add.at(img, (Y + w_, X + u), (a * f)[:, None] * np.array([.55, .78, 1.0]))
    return img
def bloom(a, k=.10):
    H, W = a.shape[:2]; o = np.zeros_like(a); b = np.minimum(a, 30)
    for sg, w in ((.0022, .5), (.007, .28), (.022, .15), (.07, .07)):
        s = max(1, int(sg * H / 3)); q = b[:H // s * s, :W // s * s].reshape(H // s, s, W // s, s, 3).mean((1, 3)) if s > 1 else b; q = np.stack([gaussian_filter(q[..., i], sg * H / s) for i in range(3)], 2)
        o += w * (np.stack([np.asarray(Image.fromarray(q[..., i].astype(np.float32)).resize((W, H), Image.BICUBIC)) for i in range(3)], 2) if s > 1 else q)
    return a * (1 - k) + o * k
def curve(x):                                               # filmic, colours whiten only when very bright, black stays black
    m = x.max(2, keepdims=True); x = x + np.maximum(m - 1.6, 0) * .10; l = x.mean(2, keepdims=True); k = np.exp(-l / .10); x = x * (1 - k * np.array([.34, .20, -.10])); x = np.maximum(x - np.array([.0042, .0034, .0018]), 0); y = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); return np.clip(y, 0, 1) ** (1 / 2.2)
def finish(a, t, fade=1.0, expo=1.0, grain=.006, vig=.22):
    H, W = a.shape[:2]; a = bloom(a * expo); y, x = np.mgrid[0:H, 0:W]; r = ((x / W - .5)**2 + (y / H - .5)**2) * 2; a = a * (1 - vig * r)[..., None] * fade; c = curve(a); g = np.random.default_rng(int(t * 1000) + 5); c = c + g.normal(0, grain, (H, W, 1)) * np.clip(c.mean(2, keepdims=True) * 6, .0, 1); return Image.fromarray(np.uint8(np.clip(c, 0, 1) * 255 + g.uniform(0, 1, c.shape)).clip(0, 255) if False else np.uint8(np.clip(c * 255 + .5, 0, 255)))
