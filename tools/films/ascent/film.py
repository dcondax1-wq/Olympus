"""ASCENT: the app-open film, one unbroken shot (owner 12-24 "Make the intro screen when I first open the app better. Higher quality, change
the effects, videos and all"). A spark falls into black liquid, runs an avenue of glass candles (real NQ 5-minute bars), lights a chrome core,
and through it the Olympus summit wakes on the song's drop. No account, no balance, no words but the name."""
import ctypes as C, json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen
FP = np.float32
BEAT, B0 = 0.64990, 0.025
def bar(k): return B0 + 2 * BEAT + 4 * BEAT * k
World, Tun, Mt = gen.ct('World', gen.WORLD), gen.ct('Tun', gen.TUN), gen.ct('Mt', gen.MT)
LW = C.CDLL(os.path.join(HERE, 'libworld.so')); LP = C.CDLL(os.path.join(HERE, 'libpost.so')); LT = C.CDLL(os.path.join(HERE, 'libtunnel.so')); LM = C.CDLL(os.path.join(HERE, 'libmount.so'))
def ptr(a): return a.ctypes.data_as(C.c_void_p)
def ss(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def ss5(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * k * (k * (k * 6 - 15) + 10)
def lerp(a, b, k): return a + (b - a) * k
VIO, ICE, TEAL = np.array([.36, .07, 1.0]), np.array([.13, .52, 1.0]), np.array([.06, .55, .95])

class Spline:                                     # C2 natural cubic through keys: no jerk anywhere in the move
    def __init__(s, t, y):
        s.t = np.asarray(t, float); s.y = np.asarray(y, float); s.y = s.y.reshape(len(s.t), -1); n = len(s.t); h = np.diff(s.t)
        A = np.eye(n); r = np.zeros_like(s.y)
        for i in range(1, n - 1): A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((s.y[i + 1] - s.y[i]) / h[i] - (s.y[i] - s.y[i - 1]) / h[i - 1])
        s.m = np.linalg.solve(A, r); s.h = h
    def __call__(s, x):
        x = float(np.clip(x, s.t[0], s.t[-1])); i = int(np.clip(np.searchsorted(s.t, x) - 1, 0, len(s.h) - 1)); h = s.h[i]; a = (s.t[i + 1] - x) / h; b = 1 - a
        return a * s.y[i] + b * s.y[i + 1] + ((a**3 - a) * s.m[i] + (b**3 - b) * s.m[i + 1]) * h * h / 6
def unit(v): return v / np.linalg.norm(v)
def look(pos, tgt, roll=0.0):
    f = unit(np.asarray(tgt, float) - pos); r = unit(np.cross([0, 1.0, 0], f)); u = np.cross(f, r); c, s = math.cos(roll), math.sin(roll)
    return np.array(pos, float), r * c + u * s, u * c - r * s, f

# ---------------------------------------------------------------------------------------------------- the avenue (real NQ bars)
NX, NZ, CX, CZ = 14, 58, 2.5, 2.4
GX0, GZ0 = -NX * CX / 2, 6.0
def load_city():
    import csv
    rows = open(os.path.join(HERE, 'nq_rows.csv')).read().split() if os.path.exists(os.path.join(HERE, 'nq_rows.csv')) else None
    if rows is None:
        raw = open('/home/user/olympus/data/NQ_5m.csv').read().split('\n')[1:]; raw = [r for r in raw if r]; pick = []
        k = len(raw) - 320                        # whole stretches of consecutive 5-minute bars, one per lane
        for lane in range(NX):
            pick += [f"{lane}," + ','.join(r.split(',')[1:5]) for r in raw[k - NZ:k]]; k -= 276
        open(os.path.join(HERE, 'nq_rows.csv'), 'w').write('\n'.join(pick)); rows = pick
    A = np.array([[float(x) for x in r.split(',')] for r in rows]).reshape(NX, NZ, 5)[:, :, 1:]
    rng = np.random.default_rng(7); ylo, yhi, wlo, whi, up = (np.full((NZ, NX), 99.0) for _ in range(5))
    order = [0, 7, 1, 8, 2, 9, 3, 10, 4, 11, 5, 12, 6, 13]
    for ix in range(NX):
        if ix in (NX // 2 - 1, NX // 2): continue  # the avenue itself stays open
        o, h, l, c = A[order.index(ix)].T; d = abs(ix - (NX - 1) / 2) - 1.5; body = np.median(np.abs(o - c)); sc = 1.5 / max(body, 1e-6); mid = (o + c) / 2
        base = 3.2 + d * .9; dev = (mid - mid.mean()) * sc; dev = np.tanh(dev / 7) * (2.0 + d * .9)
        hb = np.clip(np.abs(o - c) * sc * .5, .22, 3.2); hi = np.clip((h - np.maximum(o, c)) * sc, .15, 2.6); lo = np.clip((np.minimum(o, c) - l) * sc, .15, 2.0)
        m = np.maximum(base + dev, hb + lo + .35)
        ylo[:, ix], yhi[:, ix], wlo[:, ix], whi[:, ix], up[:, ix] = m - hb, m + hb, m - hb - lo, m + hb + hi, (c >= o)
    lum = np.where(rng.random((NZ, NX)) < .40, rng.uniform(.55, 1.0, (NZ, NX)), rng.uniform(.015, .12, (NZ, NX)))
    hw = rng.uniform(.52, .70, (NZ, NX)); return ylo, yhi, wlo, whi, up, lum, hw
CITY = load_city()

# ---------------------------------------------------------------------------------------------------- the spark's run
DROP = bar(0); ZORB = 168.0; ORB = np.array([0, 9.5, ZORB]); ORAD = 4.6
_T = np.linspace(0, 40, 8001)
_V = 15.4 * ss5(2.35, 5.3, _T) * (1 - .93 * ss5(12.0, 14.8, _T)); _Z = np.cumsum(_V) * (_T[1] - _T[0])
def sz(t): return float(np.interp(t, _T, _Z))
IGN = 15.4                                         # it reaches the core
def spark(t):
    if t < DROP: k = np.clip((t - .10) / (DROP - .10), 0, 1); return np.array([0, 4.6 * (1 - k**2.2) + .02, 0])
    z = sz(t); a = ss(2.3, 5.2, t); y = .02 + .55 * ss5(DROP + .25, 2.9, t) + a * (1.5 + 1.25 * math.sin(z * .083 + .5) + .45 * math.sin(z * .21)); x = a * (1.15 * math.sin(z * .061) + .42 * math.sin(z * .173 + 1.0))
    k = ss5(12.6, IGN, t); p = np.array([x, y, z]); a = (t - 12.6) * 1.9; spiral = np.array([math.sin(a) * 8 * (1 - k), 2.2 * math.sin(a * .7) * (1 - k), -math.cos(a) * 9 * (1 - k)])
    return p * (1 - k) + (ORB + spiral) * k
_zt = np.array([sz(t) for t in _T])
def tz(z): return np.interp(z, _zt + np.linspace(0, 1e-6, len(_zt)), _T)

CAM = [ # t, position, target, roll (deg)
 (-.2, (0, .62, -5.4), (0, 2.3, 0), 0), (.6, (0, .58, -5.0), (0, 1.9, 0), 0), (bar(0), (.10, .55, -4.3), (0, .95, 0), 0), (2.5, (.75, 1.25, -4.6), (0, .55, .6), -2), (bar(1), (.55, 1.55, -4.2), (.1, 1.5, 9), 0),
 (5.2, (-.35, 1.0, 10.6), (.4, 2.3, 28), 3), (bar(2), (-.55, 1.05, 30.4), (.9, 2.6, 48), 7), (7.9, (.85, 2.5, 51.5), (-.7, 3.0, 70), -8), (bar(3), (.4, 5.4, 69), (0, 5.4, 91), -3), (10.4, (-1.6, 11.8, 86), (0, 8.2, 118), 3),
 (bar(4), (-1.0, 12.4, 105), (0, 8.8, 145), 2), (13.0, (1.5, 5.8, 127.5), (0, 8.4, 162), -3), (bar(5), (3.6, 1.7, 143.5), (0, 8.8, ZORB), -4), (15.6, (9.6, 1.9, 150.5), (0, 8.6, ZORB), -2), (bar(6), (15.2, 5.2, 163), (0, 9.2, ZORB), 3),
 (18.2, (8.6, 9.6, 178.5), (0, 9.5, ZORB), 6), (bar(7) - .35, (1.4, 9.8, 176.6), (0, 9.5, ZORB), 3), (bar(7) + .05, (0, 9.5, 172.2), (0, 9.5, ZORB - 4), 0), (bar(7) + .6, (0, 9.5, 168.0), (0, 9.5, ZORB - 12), 0)]
CP, CT, CR = Spline([k[0] for k in CAM], [k[1] for k in CAM]), Spline([k[0] for k in CAM], [k[2] for k in CAM]), Spline([k[0] for k in CAM], [k[3] for k in CAM])
def cam_world(t): return look(CP(t), CT(t), math.radians(float(CR(t)[0])))
FOVY = Spline([0, 1.3, 3.9, 6.5, 9, 12, 14.3, 17, 19.2, 20], [52, 50, 56, 72, 70, 62, 58, 56, 60, 88])
def set3(f, v): f[:] = [float(x) for x in v]
def cached(name, make):
    p = os.path.join(HERE, name + '.npy')
    if not os.path.exists(p): np.save(p, make())
    return np.ascontiguousarray(np.load(p)).astype(FP)
def _cells(n):                                    # evenly spread but never a grid (random points, relaxed)
    g = np.random.default_rng(4); Q = g.normal(size=(n, 3)); Q /= np.linalg.norm(Q, axis=1, keepdims=True); X = g.normal(size=(40000, 3)); X /= np.linalg.norm(X, axis=1, keepdims=True)
    for _ in range(9):
        k = (X @ Q.T).argmax(1); Q = np.stack([np.bincount(k, X[:, c], n) for c in range(3)], 1); Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9
    return Q
def _spikes(N=1024, n=190):                       # the ferrofluid's spike field on an octahedral map
    Q = _cells(n); out = np.zeros((N, N), FP); g = np.linspace(-1, 1, N)
    for r in range(N):
        a, b = g, np.full(N, g[r]); y = 1 - np.abs(a) - np.abs(b); x, z = a.copy(), b.copy(); m = y < 0; x[m] = (1 - np.abs(b[m])) * np.where(a[m] >= 0, 1, -1); z[m] = (1 - np.abs(a[m])) * np.where(b[m] >= 0, 1, -1); P = np.stack([x, y, z], 1); P /= np.linalg.norm(P, axis=1, keepdims=True)
        d = np.arccos(np.clip((P @ Q.T).max(1), -1, 1)) / math.sqrt(4 * math.pi / n) / .60; k = np.clip(1 - d, 0, 1); out[r] = .30 * k * k * (3 - 2 * k) + .70 * k**2.6
    return out
def _seam(N=1024, n=190):                         # the thin borders between the spikes, where the light sits
    Q = _cells(n); out = np.zeros((N, N), FP); g = np.linspace(-1, 1, N); s0 = math.sqrt(4 * math.pi / n)
    for r in range(N):
        a, b = g, np.full(N, g[r]); y = 1 - np.abs(a) - np.abs(b); x, z = a.copy(), b.copy(); m = y < 0; x[m] = (1 - np.abs(b[m])) * np.where(a[m] >= 0, 1, -1); z[m] = (1 - np.abs(a[m])) * np.where(b[m] >= 0, 1, -1); P = np.stack([x, y, z], 1); P /= np.linalg.norm(P, axis=1, keepdims=True)
        d = np.arccos(np.clip(np.partition(P @ Q.T, n - 2, 1)[:, -2:], -1, 1)); out[r] = np.exp(-np.abs(d[:, 0] - d[:, 1]) / s0 / .085)
    return out
SPIKE, SEAM = cached('spikes2', _spikes), cached('seam2', _seam)
HN, HEXT, PEAK = 2048, 44.0, 6.4
def _mount(): L = C.CDLL(os.path.join(HERE, 'liberode.so')); h = np.zeros((HN, HN), FP); L.mountain(ptr(h), HN, C.c_float(HEXT), C.c_float(PEAK), 23, 2600000); return h
def _mount2():                                    # the last metres of the summit, smoothed so no needle floats over it
    h = cached('mount', _mount).copy(); m = HN // 2; q = 150; c = h[m - q:m + q, m - q:m + q]; b = c.copy(); k = np.exp(-np.linspace(-2, 2, 13)**2); k /= k.sum()
    for _ in range(3): b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 6, 'edge'), k, 'valid'), 0, b); b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 6, 'edge'), k, 'valid'), 1, b)
    j = np.unravel_index(b.argmax(), b.shape); y, x = np.mgrid[:2 * q, :2 * q]; d = np.hypot(x - j[1], y - j[0]) * HEXT / HN; w = np.exp(-(d / .30)**2); w2 = np.exp(-(d / .10)**2); h[m - q:m + q, m - q:m + q] = c * (1 - w) + b * w + .06 * w2; return h
def _noise(): L = C.CDLL(os.path.join(HERE, 'liberode.so')); h = np.zeros((1024, 1024), FP); L.noisetex(ptr(h), 1024, 77); return h

def world_params(t, W, H, sh):
    w = World(); keep = []
    a, b = cam_world(t - sh / 2), cam_world(t + sh / 2)
    for n, v in zip(('p0', 'r0', 'u0', 'f0'), a): set3(getattr(w, n), v)
    for n, v in zip(('p1', 'r1', 'u1', 'f1'), b): set3(getattr(w, n), v)
    w.tany = math.tan(math.radians(float(FOVY(t)[0])) / 2); w.tanx = w.tany * W / H; s = spark(t); d = np.linalg.norm(s - a[0])
    foc = lerp(max(1.5, d), np.linalg.norm(ORB - a[0]) - ORAD, ss(12.5, 14, t)); w.focus = foc; w.apert = lerp(.050, .026, ss(3.5, 5, t)) * (1 + .6 * ss(14, 15.2, t)) * (1 - .75 * ss(16, 17, t))
    w.nx, w.nz, w.cx, w.cz, w.x0, w.z0 = NX, NZ, CX, CZ, GX0, GZ0
    ylo, yhi, wlo, whi, up, lum, hw = CITY; zc = GZ0 + (np.arange(NZ) + .5) * CZ; ix = np.arange(NX)
    tr = tz(np.maximum(zc - 34, .4))[:, None] + .20 * np.abs(ix - (NX - 1) / 2)[None] * .55 + (np.sin(zc * 12.9)[:, None] * .5 + .5) * .35     # each block rises ahead of the spark
    k = np.clip((t - tr) / 1.5, 0, 1); e = 1 - (1 - k)**3 * (1 + 0 * k); e = e + .06 * np.sin(np.pi * k) * (k > .4) * (1 - k); drop = (1 - e) * (whi + 1.2)
    bob = .05 * np.sin(t * 1.1 + zc[:, None] * 1.7 + ix[None] * 2.3) * k
    on = (k > 0) & (ylo < 90); f = lambda a: np.where(on, a - drop + bob, 99.0).astype(FP).copy(order='C')
    A = [f(ylo), f(yhi), f(wlo), f(whi)]; near = zc[:, None] - s[2]; lit = ss(9, -3, near); flash = np.exp(-(near / 5.5)**2) * ss(3.2, 4.6, t)
    gone = ss(13.2, 16.5, t)
    L = np.where(on, lum * (.10 + .90 * lit) * (1 - .55 * gone) + flash * (.25 + .9 * (lum > .4)) * (1 - gone), 0).astype(FP)
    age = np.clip(t - tr - .35, 0, 9); ra = np.where(on & (wlo - drop < 2.5), .030 * ss(0, .2, age) * np.exp(-age * 1.1), 0).astype(FP)
    A += [L, (1 - up * (ylo < 90)).astype(FP), hw.astype(FP), ra, age.astype(FP)]; keep += A
    for n, v in zip(('ylo', 'yhi', 'wlo', 'whi', 'lum', 'hue', 'hw', 'ripa', 'ript'), A): setattr(w, n, v.ctypes.data)
    w.ymax = float(max(4.0, np.where(on, whi - drop, 0).max() + .4)); w.time = t; w.rt = t - DROP; w.ramp = .15 if t > DROP and t < 9 else 0; w.micro = lerp(.0045, .013, ss(1.4, 5, t)); w.rough = .012
    set3(w.s0, spark(t - sh / 2)); set3(w.s1, spark(t + sh / 2)); set3(w.scol, (.62, .30, 1.0))
    fl = 1 + 1.3 * math.exp(-max(0, t - DROP) * 3.2) * (t >= DROP); w.spow = 1.5 * ss(.05, .5, t) * fl * lerp(1, 2.6, ss(3, 5, t)) * (1 - ss(IGN - .2, IGN + .15, t)); w.sair = .0009
    ig = ss5(IGN - .1, IGN + 1.6, t); w.oon = 1 if t > 8 else 0; set3(w.oc, ORB + [0, .25 * math.sin(t * .9), 0]); w.orad = ORAD; w.odisp = .07 + .05 * ig; w.ospike = .03 + .30 * ig * (1 - .5 * ss(18.6, 19.5, t)); w.sp = SPIKE.ctypes.data; w.seam = SEAM.ctypes.data; w.spn = SPIKE.shape[0]; w.corona = .24 * ss(7, 10.5, t) - .06 * ig; w.fbox = .62 * (1 - ss(3.0, 5.0, t)) * ss(.2, 1.4, t); w.ofreq = 1.35; w.ovein = .03 + 1.15 * ig + 2.2 * ss(18.3, 19.5, t)
    set3(w.ocol, lerp(np.array([.34, .20, 1.0]), np.array([.55, .30, 1.0]), ig)); w.opow = 5 * ss(8, 12, t) + 22 * ig; w.hglow = .34 * ss(7, 11, t) * (1 - .6 * ss(13, 15, t)) + .10 * ig; w.oair = .002 * ss(8, 12, t) + .006 * ig
    R = []; sp = ss5(13.6, 16.2, t)
    for i, (r, wd, c, br, tilt, az, v) in enumerate([(7.2, .050, VIO, 9, 1.18, .3, 1.5), (8.5, .034, ICE, 8, 1.36, 2.2, -1.1), (10.4, .028, VIO, 6, .98, 4.0, .8)]):
        n = np.array([math.sin(tilt) * math.cos(az + t * .10 * v), math.cos(tilt), math.sin(tilt) * math.sin(az + t * .10 * v)]); n = np.array([n[0], abs(n[1]) + .1, n[2]]); n = unit(n); a1 = unit(np.cross(n, [0, 0, 1.0])); b1 = np.cross(n, a1)
        R += [*a1, *b1, r * (1.25 - .25 * sp), wd, *c, br * sp * (1 - ss(18.5, 19.25, t)), (t * v * 1.6 + i) % (2 * math.pi), 2.2, 0, 0]
    v = t - IGN
    if 0 < v < 2.6: n = unit(unit(a[0] - ORB) + np.array([.10, .34, 0])); a1 = unit(np.cross(n, [1.0, 0, 0])); R += [*a1, *np.cross(n, a1), 5.2 + 26 * (1 - math.exp(-v * 1.5)), .055, *(ICE * .6 + VIO * .5), 12 * math.exp(-v * 2.6) * float(ss(0, .10, v)), 0, 0, 0, 0]
    ring = np.array(R, FP); w.nring = len(R) // 16 if sp > .001 else 0; w.ring = ring.ctypes.data; keep.append(ring); w.rt2 = v; w.ramp2 = .20 if 0 < v < 4.5 else 0; w.rx2, w.rz2 = float(ORB[0]), float(ORB[2])
    sh_ = shards(t); w.nsh = len(sh_); w.shR = 21.0; w.sh = sh_.ctypes.data; keep.append(sh_)
    set3(w.haze, np.array([.0046, .0020, .0150]) * lerp(.12, 1.0, ss(1.5, 6, t))); w.dens = lerp(.010, .0135, ss(3, 6, t)) * (1 - .35 * ss(9, 11, t)); w.hedge = 7.0; set3(w.vio, VIO); set3(w.ice, ICE); w.studio = .8
    return w, keep
_rs = np.random.default_rng(11); NS = 54
_S = [( _rs.uniform(9.0, 15.5), _rs.uniform(0, 6.283), _rs.normal(0, .16), _rs.uniform(.10, .30), _rs.uniform(.35, 1.25), unit(_rs.normal(size=3)), _rs.uniform(-1.4, 1.4), _rs.random(), _rs.random(), _rs.uniform(0, 1.6)) for _ in range(NS)]
def shards(t):                                    # broken candles circling the core (none close to the lens)
    cp = cam_world(t)[0]
    k0 = t - 12.4
    if k0 <= 0: return np.zeros((1, 16), FP)[:0]
    out = []
    for r, a, inc, hw, hh, ax, sp, l, hu, dl in _S:
        k = ss5(0, 2.4, k0 - dl)
        if k <= 0: continue
        suck = 1 - .55 * ss5(18.0, 19.6, t); an = a + t * (3.4 / r**.9) * 1.7; R = r * suck; c = ORB + np.array([math.cos(an) * R, R * inc * math.sin(an * 1.0 + a * 3) + .5 * math.sin(t * .8 + a), math.sin(an) * R]); c[1] = lerp(-2.0, c[1], k)
        nk = ss(15.8, 16.8, t); near = float(ss(4 + 5.5 * nk, 7.5 + 5 * nk, np.linalg.norm(c - cp)))
        if near < .02: continue
        hw, hh = hw * near, hh * near; th = t * sp + a; X = unit(np.cross(ax, [.3, 1, .2])); Y = np.cross(ax, X); X = X * math.cos(th) + Y * math.sin(th); Y = np.cross(ax, X)
        out.append([*c, hw, hh, hw, *X, *Y, (.75 if l < .5 else .06), 1.0 if hu < .4 else 0.0, math.sqrt(2 * hw * hw + hh * hh), 0])
    return np.array(out, FP).reshape(-1, 16).copy()

# ---------------------------------------------------------------------------------------------------- dots and trails of light
def project(P, cam, tanx, tany, W, H):
    p, r, u, f = cam; d = P - p; z = d @ f; zz = np.maximum(z, 1e-3); return (d @ r / zz / tanx * .5 + .5) * W, (.5 - d @ u / zz / tany * .5) * H, z
def dots(rgb, dep, fm, P, size, col, t, sh, w, W, H, camf, P1=None, shape=0, mirror=0.0, coc=True):
    """world-space soft dots, blurred by the lens and along their motion; mirror > 0 also draws them in the liquid"""
    c0, c1 = camf(t - sh / 2), camf(t + sh / 2); P1 = P if P1 is None else P1
    for mir in ((0, 1) if mirror > 0 else (0,)):
        A, B = (P * [1, -1, 1], P1 * [1, -1, 1]) if mir else (P, P1)
        x0, y0, z0 = project(A, c0, w.tanx, w.tany, W, H); x1, y1, z1 = project(B, c1, w.tanx, w.tany, W, H); ok = (z0 > .15) & (z1 > .15); pxu = H / (2 * w.tany)
        r = np.maximum(size * pxu / np.maximum(z0, .15), 0); 
        if coc: r = np.sqrt(r**2 + (w.apert * np.abs(1 / np.maximum(z0, .15) - 1 / w.focus) * pxu * .62)**2)
        r = np.sqrt(r**2 + .7**2) * (1.25 if mir else 1); L = np.hypot(x1 - x0, y1 - y0); m = np.clip(np.ceil(L / np.maximum(r * (.16 if shape else .8), .8)), 1, 96).astype(int); ok &= (np.maximum(x0, x1) > -200) & (np.minimum(x0, x1) < W + 200) & (np.maximum(y0, y1) > -200) & (np.minimum(y0, y1) < H + 200) & (r < H * .2)
        i = np.repeat(np.nonzero(ok)[0], m[ok]); 
        if not len(i): continue
        k = (np.concatenate([np.arange(q) for q in m[ok]]) + .5) / m[i]
        e = (size * pxu / np.maximum(z0, .15))**2 * 3.14159 / m; E = np.maximum(e, 1e-6)[i, None] * col[i]
        q = np.zeros((len(i), 8), FP); q[:, 0], q[:, 1], q[:, 2], q[:, 3] = lerp(x0[i], x1[i], k), lerp(y0[i], y1[i], k), r[i], z0[i]; q[:, 4:7] = E * (mirror if mir else 1); q[:, 7] = shape if not mir else 0
        LP.splat(ptr(rgb), ptr(dep), ptr(fm), W, H, len(q), ptr(q), mir)
_rd = np.random.default_rng(3); DUST = np.stack([_rd.uniform(-9, 9, 9000), _rd.uniform(.05, 13, 9000), _rd.uniform(-6, 190, 9000)], 1); DUSTC = _rd.random(9000); DUSTS = _rd.uniform(.006, .020, 9000)
SPL = np.random.default_rng(5); _NF, _NB, _NM = 38, 26, 900; _n = _NF * _NB; _f = np.repeat(np.arange(_NF), _NB); _q = np.tile(np.arange(_NB) / (_NB - 1), _NF)       # fingers of fine beads, plus mist
SA = np.r_[_f * 2 * np.pi / _NF + SPL.normal(0, .012, _n) + np.repeat(SPL.normal(0, .05, _NF), _NB), SPL.uniform(0, 6.283, _NM)]
SU = np.r_[np.repeat(SPL.uniform(1.75, 2.75, _NF), _NB) * (.38 + .62 * _q), SPL.gamma(3, .50, _NM)]; SV = np.r_[np.repeat(SPL.uniform(.90, 1.30, _NF), _NB) * (.60 + .40 * _q), SPL.gamma(4, .26, _NM)]
SS = np.r_[.0024 + .0022 * _q + .0036 * _q**14, SPL.uniform(.0012, .0036, _NM)]; SL = np.r_[(.30 + .70 * _q) * SPL.uniform(.5, 1.3, _n), SPL.uniform(.3, 1.2, _NM)]
def world_dots(rgb, dep, fm, t, sh, w, W, H):
    s = spark(t); s1 = spark(t + sh / 2); s0 = spark(t - sh / 2); on = ss(.05, .5, t) * (1 - ss(IGN - .1, IGN + .1, t))
    if on > 0:
        dots(rgb, dep, fm, s0[None], np.array([.034]), np.array([[24., 14., 44.]]) * on, t, sh, w, W, H, cam_world, s1[None], mirror=1.6)
        n = 900; a = np.linspace(0, 1, n)**1.35; ln = lerp(.10, 1.05, ss(3, 5.2, t)) if t > DROP + .3 else .16   # its trail
        if t > DROP + .3 or t < DROP:
            T = np.maximum(t - a * ln, .1 if t < DROP else DROP + .02); P = np.array([spark(x) for x in T]); f = (1 - a)**1.7
            seg = np.linalg.norm(np.diff(P, axis=0, append=P[-1:]), axis=1); th = lerp(.030, .012, a); den = np.clip(seg / (th * .9), 0, 3)
            col = (np.outer(f, VIO * 5.5) + np.outer(f**4, np.array([9., 8., 11.]))) * den[:, None] * on * .55
            dots(rgb, dep, fm, P, th, col, t, sh, w, W, H, cam_world, mirror=1.4)
            if t > 3:                                                                        # threads of light woven round the trail
                for q in range(5):
                    ph = q * 1.2566; tw = a * 9 + t * 5 + ph; rad = (.05 + .55 * a) * (1 - .3 * math.sin(q)); fw = np.gradient(P, axis=0); fw /= np.linalg.norm(fw, axis=1, keepdims=True) + 1e-9; sd = np.cross(fw, [0, 1.0, 0]); sd /= np.linalg.norm(sd, axis=1, keepdims=True) + 1e-9; uu = np.cross(sd, fw)
                    dots(rgb, dep, fm, P + sd * (np.cos(tw) * rad)[:, None] + uu * (np.sin(tw) * rad)[:, None], th * .35, np.outer(f, (ICE if q % 2 else VIO) * 3.0) * den[:, None] * on, t, sh, w, W, H, cam_world, mirror=.8)
    if t > DROP and t < DROP + 2.0:                                                           # the splash: a crown of glowing beads
        def pos(tt): d = max(0, tt - DROP); r = .05 + SV * (1 - math.exp(-d * 1.5)) / 1.5; return np.stack([np.cos(SA) * r, SU * d - 2.9 * d * d, np.sin(SA) * r], 1)
        P0, P1 = pos(t - sh / 2), pos(t + sh / 2); al = (P0[:, 1] > 0) * SL * (1 - ss(1.0, 1.8, t - DROP)) * ss(0, .06, t - DROP); dots(rgb, dep, fm, P0, SS, np.outer(al, VIO * 6.5 + ICE * 3 + .8), t, sh, w, W, H, cam_world, P1, mirror=1.0)
    k = ss(.8, 3.0, t) * .8 + .2; dr = np.stack([np.sin(t * .3 + DUSTC * 40) * .3, np.sin(t * .23 + DUSTC * 70) * .25, np.cos(t * .27 + DUSTC * 50) * .3], 1)
    sel = np.abs(DUST[:, 2] - cam_world(t)[0][2]) < 46; D = DUST[sel] + dr[sel]; ds = np.linalg.norm(D - s, axis=1); g = (.10 + 2.2 / (1 + ds**2 * .5)) * k
    dots(rgb, dep, fm, D, DUSTS[sel], np.outer(g, VIO * .9 + ICE * .5 + .05) * 2.0, t, sh, w, W, H, cam_world, shape=1)

# ---------------------------------------------------------------------------------------------------- inside the light
T_IN, T_OUT, T_END = bar(7), bar(8), 27.9
_TV = lerp(20, 95, ss(T_IN - .4, T_OUT, _T)**1.4); _TZ = np.cumsum(_TV) * (_T[1] - _T[0])
def render_tunnel(t, W, H, spp, sh, rgb, dep):
    w = Tun(); z = float(np.interp(t, _T, _TZ)); u = t - T_IN; _, r, up, f = look(np.zeros(3), (.10 * math.sin(u * 1.3), .10 * math.cos(u * 1.1), 1), .35 * u + .10 * u * u)
    w.tany = math.tan(math.radians(lerp(78, 112, ss(T_IN, T_OUT, t))) / 2); w.tanx = w.tany * W / H; ka = float(ss(T_OUT - .9, T_OUT - .02, t))
    if ka > 0:
        tm = max(t, T_OUT); ty = math.tan(math.radians(lerp(64, 47, ss(0, 3, tm - T_OUT))) / 2); X, Y, _z = project((mount_data()['top'] + [0, .62, 0])[None], cam_mount(tm), ty * W / H, ty, 1, 1); A = np.array([0, 0, 1.0]); q0 = np.array([A @ r, A @ up, A @ f]); q0 /= q0[2]
        q = lerp(q0, np.array([(2 * X[0] - 1) * w.tanx, (1 - 2 * Y[0]) * w.tany, 1]), ka); D = unit(q[0] * r + q[1] * up + q[2] * f); v = np.cross(D, A); c = D @ A; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + K + K @ K / (1 + c); r, up, f = Rm @ r, Rm @ up, Rm @ f
    set3(w.p0, (0, 0, 0)); set3(w.r0, r); set3(w.u0, up); set3(w.f0, f); w.z, w.dz, w.time, w.twist = z, float(np.interp(t + sh / 2, _T, _TZ) - np.interp(t - sh / 2, _T, _TZ)) * 1.5, t, .5
    set3(w.bend, (3.6 * (1 - ss(T_OUT - 1.2, T_OUT - .1, t)), 3.0 * (1 - ss(T_OUT - 1.2, T_OUT - .1, t)), z * .040)); w.bright = lerp(1.1, 1.8, ss(T_IN, T_OUT, t)); w.core = lerp(.35, 1.2, ss(T_IN, T_OUT - .5, t)) + 5.5 * ss5(T_OUT - .6, T_OUT + .02, t); set3(w.vio, VIO); set3(w.ice, ICE)
    LT.render_tunnel(C.byref(w), W, H, spp, C.c_uint32(int(round(t * 60)) + 9), ptr(rgb), ptr(dep))
# ---------------------------------------------------------------------------------------------------- the summit
_M = {}
def mount_data():
    if not _M:
        _M['h'], _M['n'] = cached('mount2', _mount2), cached('noise', _noise); c = _M['h'][HN // 2 - 60:HN // 2 + 60, HN // 2 - 60:HN // 2 + 60]; q = np.unravel_index(c.argmax(), c.shape); _M['top'] = np.array([(q[1] - 60 + HN // 2) / (HN - 1) * HEXT - HEXT / 2, float(c.max()), (q[0] - 60 + HN // 2) / (HN - 1) * HEXT - HEXT / 2])
    return _M
_SD = {}
def spindrift(n=5200):                            # where the wind lifts snow: the sharp edges near the top
    if not _SD:
        h = mount_data()['h']; m = HN // 2; q = 330; c = h[m - q:m + q, m - q:m + q]; e = c - (np.roll(c, 14, 0) + np.roll(c, -14, 0) + np.roll(c, 14, 1) + np.roll(c, -14, 1)) / 4; p = np.clip(e, 0, None)**1.4 * (c > c.max() * .42) * (c / c.max())**2; p[:16] = p[-16:] = 0; p[:, :16] = p[:, -16:] = 0
        g = np.random.default_rng(21); i = g.choice(p.size, n, p=(p / p.sum()).ravel()); y, x = np.unravel_index(i, p.shape); k = HEXT / (HN - 1)
        _SD['v'] = np.stack([(x + m - q) * k - HEXT / 2, c[y, x] + .01, (y + m - q) * k - HEXT / 2], 1), g.random(n), g.uniform(.6, 1.4, n), g.random(n)
    return _SD['v']
def cam_mount(t):
    top = mount_data()['top']; u = t - T_OUT; k = 1 - (1 - min(1, max(0, u / 3.3)))**3; k = k + .030 * max(0, u - 1.2); an = math.radians(lerp(-38, -14, min(1.2, k)) + .8 * u); D = lerp(3.4, 17.6, k); y = lerp(top[1] + .9, top[1] - .9, k)
    pos = np.array([top[0] + math.sin(an) * D, y, top[2] - math.cos(an) * D]); tgt = np.array([top[0], lerp(top[1] + .55, top[1] - 1.05, k), top[2]]); return look(pos, tgt, math.radians(lerp(7, 0, min(1, k))))
def render_mount(t, W, H, spp, sh, rgb, dep):
    d = mount_data(); w = Mt(); keep = []; a, b = cam_mount(t - sh / 2), cam_mount(t + sh / 2); u = t - T_OUT
    for n, v in zip(('p0', 'r0', 'u0', 'f0'), a): set3(getattr(w, n), v)
    for n, v in zip(('p1', 'r1', 'u1', 'f1'), b): set3(getattr(w, n), v)
    w.tany = math.tan(math.radians(lerp(64, 47, ss(0, 3, u))) / 2); w.tanx = w.tany * W / H; w.hm, w.hn, w.hext, w.hmax = d['h'].ctypes.data, HN, HEXT, float(d['h'].max()) + .02; w.nt, w.ntn = d['n'].ctypes.data, 1024; w.time = t
    core = d['top'] + [0, .62, 0]; set3(w.core, core); set3(w.ccol, (.52, .30, 1.0)); w.cpow = 17 * (1 + 1.0 * math.exp(-max(u, 0) * 2.2)); w.scan = lerp(-.4, d['top'][1] + 1.0, ss(.35, 2.9, u)); w.scanw = .62; w.scanb = 2.2 * (1 - ss(2.6, 3.4, u)) * ss(.2, .6, u)
    w.aur = 1.25 * ss(.2, 2.4, u); w.fogy, w.fogd = 2.75, 1.7; set3(w.fogc, (.021, .018, .058)); set3(w.vio, VIO); set3(w.ice, ICE); set3(w.teal, TEAL); w.star = .8; w.air = .0006; set3(w.moon, (.42, .58, 1.0)); w.moonp = .62
    R = []; sp = ss5(-.1, 1.7, u)
    for i, (r, wd, c, br, tilt, az, v) in enumerate([(1.02, .0085, VIO, 13, .62, .5, 1.1), (1.46, .0060, ICE, 11, -.50, 2.2, -.85)]):
        n = unit(np.array([math.sin(tilt) * math.cos(az + t * .06), math.cos(tilt), math.sin(tilt) * math.sin(az + t * .06)])); a1 = unit(np.cross(n, [0, 0, 1.0])); R += [*a1, *np.cross(n, a1), r * lerp(2.4, 1, sp), wd, *c, br * sp, (t * v * 2.0 + i * 2) % (2 * math.pi), 2.0, 0, 0]
    if 0 <= u < 2.6: n = unit(unit(a[0] - core) + np.array([.12, .36, 0])); a1 = unit(np.cross(n, [1.0, 0, 0])); R += [*a1, *np.cross(n, a1), .4 + 13 * (1 - math.exp(-u * 1.1)), .016, *(ICE * .6 + VIO * .5), 6 * math.exp(-u * 2.0) * float(ss(.05, .3, u)), 0, 0, 0, 0]
    ring = np.array(R, FP); w.nring, w.ring = len(R) // 16, ring.ctypes.data; fm = np.zeros((1, 1), FP)
    LM.render_mount(C.byref(w), W, H, spp, C.c_uint32(int(round(t * 60)) + 5), ptr(rgb), ptr(dep)); w.apert, w.focus = 0.0, 10.0
    dots(rgb, dep, fm, core[None], np.array([.075]), np.array([[26., 17., 44.]]), t, sh, w, W, H, cam_mount, coc=False)
    g = np.random.default_rng(8); n = 240; A, Rr, Y, F = g.uniform(0, 6.283, n), g.gamma(2.0, .55, n) + .2, g.uniform(-2.5, 6.5, n), g.uniform(.3, 1, n)                    # embers rising round the peak
    def pos(tt): q = (Y + 2.5 + tt * .55 * F) % 9 - 2.5; return core + np.stack([np.cos(A + tt * .35 * F) * Rr, q - 1.0, np.sin(A + tt * .35 * F) * Rr], 1)
    P0 = pos(t - sh / 2); dots(rgb, dep, fm, P0, np.full(n, .0085), np.outer(F * ss(.1, 1.2, u) * (1 / (1 + np.linalg.norm(P0 - core, axis=1)**2 * .10)), VIO * 6 + ICE * 1.5), t, sh, w, W, H, cam_mount, pos(t + sh / 2), coc=False)
    q0, ph, sp_, sd = spindrift(); k0 = ss(.0, .8, u)                                     # snow blown off the ridges, lit by the light on the peak
    def drift(tt): a = (ph + tt * .26 * sp_) % 1; return q0 + np.stack([a * 1.9 * sp_ + .10 * np.sin(tt * 2.1 + sd * 40), .05 + a * .34 * (.4 + sd) + .06 * np.sin(tt * 1.7 + sd * 70), -a * .7 + .10 * np.cos(tt * 1.9 + sd * 55)], 1), a
    (S0, a0), (S1, a1_) = drift(t - sh / 2), drift(t + sh / 2); S1 = np.where((a1_ < a0)[:, None], S0, S1); al = np.sin(np.pi * a0)**1.3 * (.25 + .75 * sd) / (.22 + np.linalg.norm(S0 - core, axis=1)**1.6 * .30) * k0
    dots(rgb, dep, fm, S0, .0034 + .0050 * sd**3, np.outer(al, np.array([.62, .50, 1.35]) * 1.7), t, sh, w, W, H, cam_mount, S1, coc=False)
    x, y, z = project(core[None], cam_mount(t), w.tanx, w.tany, W, H); return float(x[0]), float(y[0])
def _title(W, H):                                  # OLYMPUS in polished metal: the letters' own bevel bends a studio sky
    from PIL import ImageDraw, ImageFont, ImageFilter
    ss_ = 3; tw = W * .735; font = '/usr/share/fonts/opentype/inter/InterDisplay-Light.otf'; f = ImageFont.truetype(font, 400); word = 'OLYMPUS'; adv = [f.getlength(c) for c in word]; gap = 400 * .40; full = sum(adv) + gap * 6; size = 400 * tw * ss_ / full; f = ImageFont.truetype(font, size); adv = [f.getlength(c) for c in word]; gap = size * .40
    hh = int(size * 1.7); M = Image.new('L', (W * ss_, hh), 0); I = Image.new('L', (W * ss_, hh), 0); d, e = ImageDraw.Draw(M), ImageDraw.Draw(I); x = (W * ss_ - (sum(adv) + gap * 6)) / 2
    for i, c in enumerate(word): d.text((x, hh * .5), c, font=f, fill=255, anchor='lm'); e.rectangle([x - gap / 2, 0, x + adv[i] + gap / 2, hh], fill=i * 30 + 30); x += adv[i] + gap
    st = size * .072; B = sum(np.asarray(M.filter(ImageFilter.GaussianBlur(st * q)), float) / 255 * k for q, k in ((.18, .5), (.40, .5))); gy, gx = np.gradient(B); g = st * 1.35; nx, ny = -gx * g, -gy * g; nz = 1 / np.sqrt(nx**2 + ny**2 + 1); nx, ny = nx * nz, ny * nz
    v = np.linspace(-1, 1, hh)[:, None] * 1.7; up = -ny * 1.15 - v * .28; env = .30 + .70 * ss(-.15, .75, up) + .30 * ss(-.35, -.85, up); hot = np.exp(-((up - .42) / .16)**2) * 1.5 + np.exp(-((nx - .45) / .20)**2) * .5
    top, bot = np.array([.86, .92, 1.0]), np.array([.46, .26, 1.0]); k = ss(-.6, .9, up)[..., None]; col = (bot * (1 - k) + top * k) * env[..., None] * 1.05 + hot[..., None] * np.array([.95, .93, 1.0]); m = np.asarray(M, float) / 255
    red = lambda a: a.reshape(hh // ss_, ss_, W, ss_, -1).mean((1, 3)); hh2 = hh // ss_ * ss_; m, col, idx = m[:hh2], col[:hh2], np.asarray(I, float)[:hh2] / 30 - 1; return red(m)[..., 0].astype(FP), (red(col * m[..., None])).astype(FP), red(np.clip(idx, 0, 6))[..., 0].astype(FP)
_TT = {}
def title(t, W, H):
    if (W, H) not in _TT: _TT[W, H] = _title(W, H)
    m, col, idx = _TT[W, H]; hh = m.shape[0]; out = np.zeros((H, W, 4), FP); u = t - T_OUT; k = ss5(0, 1, (u - 1.15 - idx * .10) / 1.0)[..., None]
    x = np.arange(W)[None, :] / W; y = np.arange(hh)[:, None] / W; sw = np.exp(-((x + y * .35 - lerp(-.15, 1.25, ss(2.7, 4.1, u))) / .055)**2)[..., None]; hot = 1 + 2.2 * np.exp(-((u - 1.75 - idx * .10) / .28)**2)[..., None]
    y0 = int(H * .742) - hh // 2; dy = 0; c = (col * hot + m[..., None] * sw * np.array([1.6, 1.5, 2.2])) * k; out[y0 + dy:y0 + dy + hh, :, :3] = c; out[y0 + dy:y0 + dy + hh, :, 3] = m * k[..., 0]; return out

def pchip(X, Y):                                  # smooth curve through the points that never runs backwards
    X, Y = np.array(X, float), np.array(Y, float); h = np.diff(X); d = np.diff(Y) / h; m = np.zeros(len(X)); w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    m[1:-1] = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]); m[0], m[-1] = d[0], d[-1]
    def f(x): i = int(np.clip(np.searchsorted(X, x) - 1, 0, len(h) - 1)); u = (x - X[i]) / h[i]; return Y[i] * (1 + 2 * u) * (1 - u)**2 + h[i] * m[i] * u * (1 - u)**2 + Y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)
    return f
SONG0, END = 2 * 2.5996, 21.9
_TAU = pchip([0, 1.325, 9.124, 11.723, 14.973, 16.9228, END], [0, 1.325, 11.723, IGN, T_IN, T_OUT, T_END])
def TAU(t): return float(_TAU(min(max(t, 0), END)))
def RATE(t): return (TAU(t + .01) - TAU(t - .01)) / (min(t + .01, END) - max(t - .01, 0))
def shot(t, W, H, spp, sh=.55 / 60, hdr=False, log=False): return render(TAU(t), W, H, spp, sh * RATE(t), hdr=hdr, log=log)
def buffers(W, H): return np.zeros((H, W, 3), FP), np.zeros((H, W), FP), np.zeros((H, W), FP)
def fade_(t): return float(ss(0, .5, t) * (1 - ss(T_END - .75, T_END - .05, t)))
def hk_(t): return float(3.4 * (1 - .55 * math.exp(-((t - T_OUT) / .45)**2)) * (1 - .35 * ss(T_IN - .3, T_IN + .2, t) * (t < T_OUT)))
def lens(t): return float(.26 * (1 - .8 * math.exp(-((t - DROP - .35) / .5)**2)) * (1 - .75 * ss(9, 12, t)) * (1 - ss(IGN, IGN + .6, t)) + .20 * ss(T_OUT + .3, T_OUT + 1.2, t))
def render(t, W, H, spp, sh=.55 / 60, raw=False, hdr=False, log=False):
    f = C.c_float; fr = int(round(t * 60)); fl = np.zeros(3, FP); shaft, sx, sy, bloom, expo = 0.0, 0.0, 0.0, .50, 1.0; tt, tk = None, 0.0; rgb, dep, fm = buffers(W, H); XF0, XF1 = T_IN - .28, T_IN + .14
    if t < XF1:
        w, keep = world_params(t, W, H, sh); LW.render_world(C.byref(w), W, H, 0, W, 0, H, spp, C.c_uint32(fr + 1), ptr(rgb), ptr(dep), ptr(fm)); world_dots(rgb, dep, fm, t, sh, w, W, H)
        x, y, z = project(ORB[None], cam_world(t), w.tanx, w.tany, W, H)
        if z[0] > 1 and t > 9: shaft, sx, sy = .16 * ss(9, 11, t) + .22 * ss(IGN, IGN + 1.5, t), float(x[0]), float(y[0])
        expo = 1 + .35 * ss5(T_IN - .9, XF1, t)
    if XF0 < t < T_OUT:
        r2, d2, _ = buffers(W, H); render_tunnel(t, W, H, spp, sh, r2, d2); k = float(ss(XF0, XF1, t)); rgb = r2 if t >= XF1 else np.minimum(rgb, 5 * (1 - k) + .5) * (1 - k)**1.6 + r2 * k**.8; bloom = lerp(.50, .30, k); shaft, sx, sy = lerp(shaft, .10, k), lerp(sx, W / 2, k), lerp(sy, H / 2, k); expo = lerp(expo, 1, k)
    if t >= T_OUT:
        sx, sy = render_mount(t, W, H, spp, sh, rgb, dep); shaft = .30 + .5 * math.exp(-(t - T_OUT) * 2.2); tt = title(t, W, H); tk = 1.0; bloom = .46
        if t < T_OUT + .42:                       # the last fibres of light fly past while the summit appears
            r2, d2, _ = buffers(W, H); render_tunnel(t, W, H, max(4, spp // 2), sh, r2, d2); q = 1 - (t - T_OUT) / .42; rgb = rgb * float(1 - .75 * q * q) + np.minimum(r2, 7) * float(q**1.7)
    a = ss5(T_OUT - .55, T_OUT, t) if t < T_OUT else math.exp(-(t - T_OUT) * 8.0); fl[:] = np.array([.30, .10, .85]) * a * .95
    b = math.exp(-((t - T_IN) / (.20 if t < T_IN else .42))**2); fl += (np.array([.10, .03, .30]) * b).astype(FP); fade = fade_(t)
    bad = ~np.isfinite(rgb)
    if bad.any(): print('BAD PIXELS', round(t, 3), int(bad.sum()), file=sys.stderr); rgb[bad] = 0
    if raw: return rgb
    lg = np.zeros((3, H, W), np.uint16) if log else None; out = np.zeros((H, W, 3), np.uint16); h2 = np.zeros((H, W, 3), np.uint16) if hdr else None; LP.finish(ptr(rgb), W, H, f(expo * 1.55), f(bloom), f(shaft), f(sx), f(sy), f(.32), f(.010), f(fade), ptr(fl), C.c_uint32(fr), ptr(tt) if tt is not None else None, f(tk), ptr(out), f(lens(t)), f(hk_(t)), ptr(h2) if hdr else None, ptr(lg) if log else None); return lg if log else (out, h2) if hdr else out
if __name__ == '__main__':
    import time
    W, H, spp = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); ims = []
    for s in sys.argv[5:]:
        t0 = time.time(); a = shot(float(s), W, H, spp); print(s, round(time.time() - t0, 2), 's', flush=True); ims.append(Image.fromarray((a >> 8).astype(np.uint8)))
    n = len(ims); c = min(n, 8); r = (n + c - 1) // c; S = Image.new('RGB', (c * W, r * H))
    for i, m in enumerate(ims): S.paste(m, ((i % c) * W, (i // c) * H))
    S.save(sys.argv[4])
