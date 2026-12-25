"""Shared by the five intros: camera paths, the soft-dot layer, the finish (bloom, tone, grain) and the command line."""
import ctypes as C, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ASC = os.path.join(HERE, '..', 'ascent'); sys.path.insert(0, HERE)
import gen
FP = np.float32; f = C.c_float
LP = C.CDLL(os.path.join(ASC, 'libpost.so')); _L = {}
VIO, ICE = np.array([.36, .07, 1.0]), np.array([.13, .52, 1.0])
def ptr(a): return a.ctypes.data_as(C.c_void_p)
def ss(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def ss5(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * k * (k * (k * 6 - 15) + 10)
def lerp(a, b, k): return a + (b - a) * k
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def look(p, t, roll=0.0):
    p, t = np.asarray(p, float), np.asarray(t, float); fw = unit(t - p); r = unit(np.cross([0, 1.0, 0], fw)); u = np.cross(fw, r); c, s = math.cos(roll), math.sin(roll); return p, r * c + u * s, u * c - r * s, fw
class Spline:                                     # C2 natural cubic through keys: no jerk anywhere in the move
    def __init__(s, t, y):
        s.t = np.asarray(t, float); s.y = np.asarray(y, float); s.y = s.y.reshape(len(s.t), -1); n = len(s.t); h = np.diff(s.t); A = np.eye(n); r = np.zeros_like(s.y)
        for i in range(1, n - 1): A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((s.y[i + 1] - s.y[i]) / h[i] - (s.y[i] - s.y[i - 1]) / h[i - 1])
        s.m = np.linalg.solve(A, r); s.h = h
    def __call__(s, x):
        x = float(np.clip(x, s.t[0], s.t[-1])); i = int(np.clip(np.searchsorted(s.t, x) - 1, 0, len(s.h) - 1)); h = s.h[i]; a, b = (s.t[i + 1] - x) / h, (x - s.t[i]) / h
        y = a * s.y[i] + b * s.y[i + 1] + ((a**3 - a) * s.m[i] + (b**3 - b) * s.m[i + 1]) * h * h / 6; return y if len(y) > 1 else float(y[0])
def blur(a, s):                                   # gaussian, both axes (no scipy here)
    n = int(3 * s + 1); k = np.exp(-np.arange(-n, n + 1)**2 / (2 * s * s)); k /= k.sum(); a = np.pad(a, n, 'edge')
    a = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, a); return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, a)
def cached(name, make):
    p = os.path.join(HERE, name + '.npy')
    if not os.path.exists(p): np.save(p + f'.{os.getpid()}.npy', make()); os.replace(p + f'.{os.getpid()}.npy', p)
    return np.ascontiguousarray(np.load(p)).astype(FP)
class Frame:
    """one frame: the traced world, then dots of light on it, then the finish"""
    def __init__(s, t, W, H, spp, sh, cam, fov, focus, apert=0.0, seed=1):
        s.t, s.W, s.H, s.spp, s.sh = t, W, H, spp, sh; s.p = gen.Par(); s.keep = []; s.c0, s.c1, s.cm = cam(t - sh / 2), cam(t + sh / 2), cam(t); p = s.p
        for n, v in zip(('p0', 'r0', 'u0', 'f0'), s.c0): getattr(p, n)[:] = [float(x) for x in v]
        for n, v in zip(('p1', 'r1', 'u1', 'f1'), s.c1): getattr(p, n)[:] = [float(x) for x in v]
        p.tany = math.tan(math.radians(fov) / 2); p.tanx = p.tany * W / H; p.focus, p.apert, p.time = focus, apert, t; s.seed = int(round(t * 60)) + seed
        s.rgb, s.dep, s.fm = np.zeros((H, W, 3), FP), np.full((H, W), 1e6, FP), np.zeros((H, W), FP)
    def set(s, world, **kv):
        L = gen.layout(world)
        for k, v in kv.items():
            o, n = L[k]; v = np.asarray(v, float).ravel(); assert len(v) == n, (k, len(v), n)
            for i in range(n): s.p.k[o + i] = float(v[i])
    def arr(s, **kv):
        for k, v in kv.items(): v = np.ascontiguousarray(v, FP); s.keep.append(v); setattr(s.p, k, v.ctypes.data)
    def trace(s, world):
        if world not in _L: _L[world] = C.CDLL(os.path.join(HERE, f'lib{world}.so'))
        _L[world].render(C.byref(s.p), s.W, s.H, s.spp, C.c_uint32(s.seed), ptr(s.rgb), ptr(s.dep))
    def project(s, P, c): p, r, u, fw = c; d = P - p; z = d @ fw; zz = np.maximum(z, 1e-3); return (d @ r / zz / s.p.tanx * .5 + .5) * s.W, (.5 - d @ u / zz / s.p.tany * .5) * s.H, z
    def dots(s, P, size, col, P1=None, disc=0, steps=48):
        """soft dots in the world: P..P1 is the way each one goes while the shutter is open"""
        W, H, w = s.W, s.H, s.p; P1 = P if P1 is None else P1; size = np.broadcast_to(np.asarray(size, float), len(P)); x0, y0, z0 = s.project(P, s.c0); x1, y1, z1 = s.project(P1, s.c1); px = H / (2 * w.tany); Z = np.maximum(z0, .05)
        r = np.sqrt((size * px / Z)**2 + (w.apert * np.abs(1 / Z - 1 / w.focus) * px * .62)**2 + .62**2); L = np.hypot(x1 - x0, y1 - y0); ok = (z0 > .05) & (z1 > .05) & (r < H * .16) & (np.maximum(x0, x1) > -r) & (np.minimum(x0, x1) < W + r) & (np.maximum(y0, y1) > -r) & (np.minimum(y0, y1) < H + r)
        m = np.clip(np.ceil(L / np.maximum(r * .8, .8)), 1, steps).astype(int); i = np.repeat(np.nonzero(ok)[0], m[ok])
        if not len(i): return
        st = np.r_[0, np.cumsum(m[ok])[:-1]]; k = (np.arange(len(i)) - np.repeat(st, m[ok]) + .5) / m[i]; E = ((size * px / Z)**2 * math.pi / m)[i, None] * col[i]
        q = np.zeros((len(i), 8), FP); q[:, 0], q[:, 1], q[:, 2], q[:, 3], q[:, 4:7], q[:, 7] = lerp(x0[i], x1[i], k), lerp(y0[i], y1[i], k), r[i], z0[i], E, disc; LP.splat(ptr(s.rgb), ptr(s.dep), ptr(s.fm), W, H, len(q), ptr(q), 0)
    def finish(s, fade, expo=1.55, bloom=.45, shaft=0.0, at=(0, 0), vig=.32, grain=.008, flash=(0, 0, 0)):
        out = np.zeros((s.H, s.W, 3), np.uint16); fl = np.array(flash, FP); LP.finish(ptr(s.rgb), s.W, s.H, f(expo), f(bloom), f(shaft), f(at[0]), f(at[1]), f(vig), f(grain), f(fade), ptr(fl), C.c_uint32(s.seed), None, f(0), ptr(out)); return out
def sheet(render, W, H, spp, out, times, cols=10):
    import time
    ims = []
    for t in times: q = time.time(); a = render(t, W, H, spp, .5 / 60); ims.append(Image.fromarray((a >> 8).astype(np.uint8))); print(round(t, 3), round(time.time() - q, 2), 's', flush=True)
    c = min(len(ims), cols); S = Image.new('RGB', (c * W, (len(ims) + c - 1) // c * H))
    for i, m in enumerate(ims): S.paste(m, (i % c * W, i // c * H))
    S.save(out)
