"""The wall. python film.py still T W H SPP OUT.png [wide]   |   film W H FPS SPP FOLDER [wide]   (run with the bpy venv: it lends its denoiser)"""
import ctypes as C, csv, datetime, glob, os, subprocess, sys, time, zoneinfo
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('PINS_TMP', '/tmp/w'); os.makedirs(W, exist_ok=True); sys.path.insert(0, HERE + '/../kit')
import mount, bpy

# ---------- the C++ part and the denoiser
D = C.c_double; D3 = D * 3
class Light(C.Structure): _fields_ = [('c', D3), ('u', D3), ('v', D3), ('rgb', D3), *[(k, D) for k in ('z0', 'z1', 'cx', 'cy', 'r0', 'r1')]]
class Cam(C.Structure): _fields_ = [('pos', D3), ('right', D3), ('up', D3), ('fwd', D3), ('tanv', D), ('focus', D), ('lens', D)]
class Needle(C.Structure): _fields_ = [(k, D) for k in ('p', 'r', 'tip', 'tana', 'depth')]
so = W + '/pins.so'
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(HERE + '/pins.cpp'): subprocess.run(['g++', '-O3', '-march=native', '-ffast-math', '-fno-finite-math-only', '-shared', '-fPIC', '-o', so, HERE + '/pins.cpp', '-lpthread'], check=True)
LIB = C.CDLL(so); ptr = lambda a: a.ctypes.data_as(C.c_void_p)
class Oidn:
    def __init__(s):
        s.L = L = C.CDLL(next(p + '/bpy/lib/libOpenImageDenoise.so.2' for p in sys.path if os.path.exists(p + '/bpy/lib/libOpenImageDenoise.so.2'))); P = C.c_void_p; z = C.c_size_t
        for f, a, r in (('NewDevice', [C.c_int], P), ('CommitDevice', [P], None), ('NewFilter', [P, C.c_char_p], P), ('NewBuffer', [P, z], P), ('GetBufferData', [P], P), ('SetFilterImage', [P, C.c_char_p, P, C.c_int, z, z, z, z, z], None),
                        ('SetFilterBool', [P, C.c_char_p, C.c_bool], None), ('CommitFilter', [P], None), ('ExecuteFilter', [P], None), ('GetDeviceError', [P, C.POINTER(C.c_char_p)], C.c_int), ('ReleaseBuffer', [P], None), ('ReleaseFilter', [P], None)): g = getattr(L, 'oidn' + f); g.argtypes, g.restype = a, r
        s.d = L.oidnNewDevice(1); L.oidnCommitDevice(s.d)
    def __call__(s, col, alb, nrm):
        L = s.L; h, w = col.shape[:2]; f = L.oidnNewFilter(s.d, b'RT'); B = []
        for n, a in ((b'color', col), (b'albedo', alb), (b'normal', nrm), (b'output', None)):
            b = L.oidnNewBuffer(s.d, w * h * 12); B.append(b); L.oidnSetFilterImage(f, n, b, 3, w, h, 0, 0, 0)
            if a is not None: a = np.ascontiguousarray(a, np.float32); C.memmove(L.oidnGetBufferData(b), a.ctypes.data, w * h * 12)
        L.oidnSetFilterBool(f, b'hdr', True); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); e = C.c_char_p()
        if L.oidnGetDeviceError(s.d, C.byref(e)): raise RuntimeError(e.value)
        o = np.empty((h, w, 3), np.float32); C.memmove(o.ctypes.data, L.oidnGetBufferData(B[3]), w * h * 12); [L.oidnReleaseBuffer(b) for b in B]; L.oidnReleaseFilter(f); return o
DEN = Oidn()

class Path:                                             # natural cubic (same as kit/cy.py)
    def __init__(s, t, y):
        s.t = np.asarray(t, float); y = np.asarray(y, float); s.y = y.reshape(len(s.t), -1); n = len(s.t); h = s.h = np.diff(s.t); A = np.eye(n); r = np.zeros_like(s.y)
        for i in range(1, n - 1): A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((s.y[i + 1] - s.y[i]) / h[i] - (s.y[i] - s.y[i - 1]) / h[i - 1])
        s.m = np.linalg.solve(A, r)
    def __call__(s, x):
        x = float(np.clip(x, s.t[0], s.t[-1])); i = int(np.clip(np.searchsorted(s.t, x) - 1, 0, len(s.h) - 1)); h = s.h[i]; a = (s.t[i + 1] - x) / h; b = 1 - a
        return a * s.y[i] + b * s.y[i + 1] + ((a**3 - a) * s.m[i] + (b**3 - b) * s.m[i + 1]) * h * h / 6
def ss(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * k * (k * (k * 6 - 15) + 10)

# ---------- the field
P = .04; NX, NY = 1100, 1220; DY = P * 3**.5 / 2; R = .37 * P
j, i = np.mgrid[0:NY, 0:NX].astype(np.float32); X = (-NX * P / 2 + (i + .5 + .5 * (j % 2)) * P).astype(np.float32); Y = (-NY * DY / 2 + (j + .5) * DY).astype(np.float32); del i, j
rng = np.random.default_rng(5); J1, J2 = rng.random((2, NY, NX), np.float32); RAD = np.hypot(X, Y)
hm, _ = mount.load(W + '/mount.npy'); WIDE, HIGH = 25.0, 7.6; pk = np.unravel_index(hm.argmax(), hm.shape); TURN = np.radians(float(os.environ.get('TURN', 120))); cx, sx = np.cos(TURN), np.sin(TURN)
MT = map_coordinates(hm, [pk[0] + (sx * X + cx * Y) / WIDE * 2048, pk[1] + (cx * X - sx * Y) / WIDE * 2048], order=1, mode='nearest').astype(np.float32); MT = np.maximum(MT - .25, 0) * HIGH / (hm.max() - .25) * (1 - ss(9, 14, RAD)).astype(np.float32)
cr = gaussian_filter(MT, 2) - gaussian_filter(MT, 9); CREST = (ss(.07, .24, cr) * ss(1.5, 5.5, MT)).astype(np.float32); del cr

# the price of 2026-12-23, laid into the field from the lower left to the upper right
def day():
    z = zoneinfo.ZoneInfo('America/New_York'); d = []
    for r in csv.DictReader(open(HERE + '/../../../../data/NQ_5m.csv')):
        t = datetime.datetime.fromtimestamp(int(r['time']), z)
        if t.date() == datetime.date(2026, 12, 23): d.append(float(r['close']))
    return np.array(d)
c = day(); k = np.arange(len(c)) / (len(c) - 1); qx = np.linspace(-1.75, 1.75, len(c)); qy = -3.1 + (c - c.min()) / np.ptp(c) * 4.3
s = np.linspace(0, 1, 9000); T = cKDTree(np.c_[np.interp(s, k, qx), np.interp(s, k, qy)]); DI, w = T.query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=3.0, workers=4); w = np.minimum(w, 8999); DI = np.minimum(DI, 9).reshape(X.shape).astype(np.float32); SI = s[w].reshape(X.shape).astype(np.float32); del w, T
HEAD = Path([0, .7, 1.6, 2.6, 3.8, 4.95, 5.3], [-.08, -.01, .10, .30, .68, 1.0, 1.02])
_ht = np.linspace(0, 5.3, 1000); _hs = np.maximum.accumulate([HEAD(t)[0] for t in _ht]) + np.arange(1000) * 1e-9; BORN = np.interp(SI, _hs, _ht).astype(np.float32)   # when the wave passes each needle

def breath(X, Y, t): return .030 * np.sin(1.7 * X + .9 * Y - 1.9 * t) + .024 * np.sin(-1.1 * X + 2.3 * Y - 1.5 * t + 1) + .014 * np.sin(5.1 * X + 3.7 * Y - 2.6 * t) + .010 * np.sin(9 * X - 7 * Y + 2.1 * t)
def at_head(t): q = np.clip(HEAD(t)[0], 0, 1); return np.array([np.interp(q, k, qx), np.interp(q, k, qy), 0])
def field(t):
    b = breath(X, Y, t); calm = 1 - .75 * float(ss(5.2, 6.6, t))
    h = b * calm + (J1 - .5) * P * (.85 + .15 * float(ss(5.2, 6, t))); e = np.zeros_like(h)
    age = t - BORN; on = 1 / (1 + np.exp(-np.clip(age / .035, -40, 40))); gone = 1 - float(ss(5.5, 7.9, t))
    line = np.exp(-(DI / (.95 * P))**2); h += on * line * (.040 + .045 * float(ss(1, 3.4, t)) + (.035 + .065 * float(ss(1, 3.4, t))) * np.exp(-np.maximum(age, 0) / .35)) * (1 - float(ss(5.3, 6.4, t)))
    ph = DI - .75 * age; h += on * .030 * np.exp(-(ph / .16)**2) * np.exp(-np.maximum(age, 0) / .8) * np.cos(ph * 24)
    soft = .20 + .80 * float(ss(1.3, 4.2, t)); e += soft * on * line * (1.7 + 11 * np.exp(-np.maximum(age, 0) / .28)) * gone + on * .9 * np.exp(-(ph / .06)**2) * np.exp(-np.maximum(age, 0) / .45) * (DI > P)
    if t > 4.6:
        dip = float(ss(4.65, 5.15, t)); h -= .16 * dip * np.exp(-(RAD / 3.5)**2) * (1 - float(ss(5.2, 5.6, t)))
        q = np.maximum(t - 5.17 - .055 * RAD - .07 * J2, 0); r = 1 - np.exp(-4.0 * q) * (np.cos(3.5 * q) + 4.0 / 3.5 * np.sin(3.5 * q)); h += MT * r
        fast = np.maximum(np.exp(-4.0 * q) * np.sin(3.5 * q) * (4.0**2 / 3.5 + 3.5), 0) * MT; e += .13 * np.minimum(fast, 14) * (J2 > .55)          # the fast ones shine
    if t > 7.3:
        g = (t - 7.8) * 5.2; dcy = np.exp(-max(t - 7.8, 0) / .6) * (1 - float(ss(8.25, 8.75, t))); ring = np.exp(-((RAD - g) / .16)**2) * (t > 7.7) * (RAD > .02)
        h += .15 * ring * dcy; e += 9 * ring * dcy; stay = np.where(RAD < g, 1, 0) * np.exp(-np.maximum(t - 7.8 - RAD / 5.2, 0) / 1.6); late = float(ss(8.5, 9.6, t)); e += CREST * (1 - late * (1 - ss(3.0, 6.2, MT))) * (1.1 + 3 * stay) * ss(-.1, .4, g - RAD)
        e += 7 * float(ss(7.45, 7.85, t)) * np.exp(-(RAD / .07)**2) * (.8 + .2 * np.cos(2.2 * (t - 7.85)))
    return h.astype(np.float32), e.astype(np.float32)
def halo(e, t): return (float(.03 + .97 * ss(1.8, 4.2, t)) * .16 * gaussian_filter(e, 1.6) + .16 * gaussian_filter(e, 6) + .10 * gaussian_filter(e, 22)).astype(np.float32)

# ---------- camera and light
def lead(t): return np.mean([at_head(max(t + q, 0)) for q in np.linspace(-1.0, .55, 33)], 0)   # where the wave is, without its zigzag
KN = [0, .9, 1.9, 2.8, 3.8, 5.2]; OFF = Path(KN, [(-.20, -.76), (-.25, -.95), (-.36, -1.35), (-.46, -2.0), (-.6, -3.4), (-.6, -5.5)]); ZL = Path(KN + [6.7, 8.8, 10.2], np.log([.165, .215, .34, .86, 3.3, 9.4, 9.6, 8.2, 8.1])); FL = Path(KN + [6.7, 8.8, 10.2], np.log([.78, .97, 1.40, 2.2, 4.9, 11.2, 15.5, 18.9, 19.0]))
KT = [0, 1.7, 3.6, 5.1, 5.9, 6.9, 8.8, 10.2]
POS = Path(KT, [(-2, -4, 0), (-1.8, -4.2, 0), (-.75, -5.0, 4.0), (.1, -6.9, 9.6), (.8, -11.8, 9.8), (1.7, -14.5, 9.6), (2.5, -18.8, 8.2), (2.6, -19.0, 8.1)])
AT = Path(KT, [(-1.7, -2.8, 0), (-1.2, -2.6, 0), (-.1, -1.5, 0), (0, -.8, .3), (0, 0, 3.3), (0, 0, 4.7), (0, 0, 5.15), (0, 0, 5.15)])
FOV = Path(KT, [.135, .19, .36, .39, .385, .335, .28, .278]); LENS = Path(KT, [.0055, .010, .022, .03, .03, .03, .035, .035])
def cam(t, wide=False):
    p, a = POS(t), AT(t); near = 1 - float(ss(1.7, 3.4, t)); m = 1 - float(ss(2.0, 4.6, t)); g = lead(t); p = m * (g + (*OFF(t), 0)) + (1 - m) * p; a = m * g + (1 - m) * a; br = near * breath(p[0], p[1], t); p[2] = np.exp(ZL(t)[0]) + br; a = a + (0, 0, br); f = a - p; di = np.linalg.norm(f); f /= di; r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); tv = FOV(t)[0]
    if wide: k = float(ss(4.2, 8, t)); tv *= 1 - .20 * k; f = f - r * (.32 * k * tv * 16 / 9) + u * (.15 * tv * k); f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f)
    return Cam(D3(*p), D3(*r), D3(*u), D3(*f), tv, np.exp(FL(t)[0]), LENS(t)[0])
def strip(c, at, w, h, power, rgb=(1, 1, 1), roll=0, z=(-99, -98), pool=(0, 0, 98, 99)):
    c, at = np.array(c, float), np.array(at, float); n = at - c; n /= np.linalg.norm(n); a = np.cross(n, (0, 0, 1)); a = np.array((1., 0, 0)) if np.linalg.norm(a) < 1e-3 else a / np.linalg.norm(a); b = np.cross(n, a)
    if roll: a, b = a * np.cos(roll) + b * np.sin(roll), b * np.cos(roll) - a * np.sin(roll)
    return Light(D3(*c), D3(*(a * w / 2)), D3(*(b * h / 2)), D3(*(np.array(rgb) * power)), *z, *pool)
ICE, COLD = (.62, .82, 1.0), (.36, .62, 1.0)
def lights(t):
    on = float(ss(0, 1.1, t)); up = float(ss(4.95, 6.0, t)); L = []
    o = float(ss(1.2, 4.2, t)); g = lead(t); pool = (g[0] * (1 - o), g[1] * (1 - o) - 1.2 * o, .05 + 1.8 * o, 1.0 + 4.6 * o)
    m = float(ss(1.9, 4.0, t))                          # close up: large soft boxes low around the needles, as for a photograph of a watch; from above: long strips
    if m < 1:
        q = on * (1 - m) * (1 - .62 * float(ss(1.2, 2.2, t))); c = np.array((-1.55, -2.6, 0)); z = c + (0, 0, 0)
        L += [strip(c + (-1.9, 2.6, 1.0), z, .7, 1.1, 6.0 * q, ICE, pool=pool), strip(c + (2.9, .9, 1.5), z, .25, 2.0, 12 * q, (.78, .90, 1), pool=pool), strip(c + (-2.8, -1.2, .9), z, 1.0, .5, 3.0 * q, COLD, pool=pool)]
    on *= m * (.42 + .30 * float(ss(3.4, 4.8, t)))
    if up < 1 and m > 0:
        L += [strip((-9, 13, 7), (0, -2, 0), 14, .7, 34 * on * (1 - up), ICE, pool=pool), strip((8, 6, 9), (0, -2, 0), .7, 9, 24 * on * (1 - up), (.80, .91, 1), pool=pool), strip((-14, -5, 4), (-1, -3, 0), 9, .5, 14 * on * (1 - up), COLD, pool=pool)]
    if up > 0:
        q = float(ss(8.5, 9.6, t)); z = (2.6 + .5 * q, 6.4 + .2 * q); L += [strip((-14, -7, 8.8), (0, 0, 5), 5.0, 7, 44 * up, (.90, .95, 1), z=z), strip((12, 9, 9.5), (0, 0, 5), 3.0, 9, 46 * up, ICE, z=z), strip((9, -14, 17), (0, 0, 5), 7, 1.0, 1.6 * up, COLD, z=(3.2, 7))]
    return L

# ---------- one picture
def curve(x):                                           # film: black stays black, light rolls off, strong light goes white
    m = x.max(2, keepdims=True); x = x + .06 * np.maximum(m - 1.5, 0); a = x * .92; return np.clip((a * (2.51 * a + .03)) / (a * (2.43 * a + .59) + .14), 0, 1)
def shoot(t, W_, H_, spp, out, fps=24, wide=False, shutter=.5, raw=False):
    k = time.time(); shutter *= .55 + .45 * float(ss(3.6, 5.0, t)); d = shutter / fps / 2; h0, e0 = field(t - d); h1, e1 = field(t + d); g = halo((e0 + e1) / 2, t); L = lights(t); La = (Light * len(L))(*L); nd = Needle(P, R, .13 * R, .33, .9)
    o, a, n = (np.zeros((H_, W_, 3), np.float32) for _ in range(3)); erg = D3(.46, .76, 1.0); c0, c1 = cam(t - d, wide), cam(t + d, wide); z = time.time()
    LIB.render(W_, H_, spp, int(round(t * 1000)), C.byref(c0), C.byref(c1), NX, NY, C.byref(nd), ptr(h0), ptr(h1), ptr(e0), ptr(e1), ptr(g), len(L), La, erg, ptr(o), ptr(a), ptr(n), os.cpu_count()); y = time.time()
    y_ = DEN(o, a, n); x = o if raw else .88 * y_ + .12 * np.minimum(o, y_ * 1.8 + .02); u = H_ / 2622; b = np.minimum(x, 14)
    bl = np.zeros_like(x)
    for q, sg, f in ((.045, 5, 1), (.028, 22, 4), (.016, 90, 12)):
        g = b if f == 1 else np.stack([np.asarray(Image.fromarray(b[..., i]).resize((W_ // f, H_ // f), Image.BOX)) for i in range(3)], 2); g = gaussian_filter(g, (sg * u / f, sg * u / f, 0), truncate=3)
        bl += q * (g if f == 1 else np.stack([np.asarray(Image.fromarray(g[..., i]).resize((W_, H_), Image.BICUBIC)) for i in range(3)], 2))
    x = x * .93 + bl
    yy, xx = np.linspace(-1, 1, H_, dtype=np.float32)[:, None], np.linspace(-1, 1, W_, dtype=np.float32)[None]; x = x * (1 - .20 * np.clip(xx**2 * .5 + yy**2 * .6, 0, 1))[..., None]; v = curve(x)
    v = v**(1 / 2.2); r = np.random.default_rng(int(t * 1000)); v = v + (r.standard_normal(v.shape[:2], np.float32) * .0065)[..., None] * np.clip(v * 6, .12, 1) * (1 - .6 * v); Image.fromarray((np.clip(v, 0, 1) * 255 + r.random(v.shape, np.float32)).clip(0, 255).astype(np.uint8)).save(out)
    print(time.strftime('%H:%M'), f'{os.path.basename(out)} t={t:.2f} field {z - k:.1f} rays {y - z:.1f} rest {time.time() - y:.1f} s', flush=True)
if __name__ == '__main__':
    A = sys.argv; wide = 'wide' in A
    if A[1] == 'still':
        for t in A[2].split(','): shoot(float(t), int(A[3]), int(A[4]), int(A[5]), A[6].replace('%', t), wide=wide)
    else:
        fps, F = int(A[4]), A[6]; os.makedirs(F, exist_ok=True)
        for n in range(int(round(10.2 * fps))):
            q = f'{F}/{n:04d}.png'
            if not os.path.exists(q): shoot(n / fps, int(A[2]), int(A[3]), int(A[5]), W + '/tmp.png', max(fps, 24), wide); os.replace(W + '/tmp.png', q)
