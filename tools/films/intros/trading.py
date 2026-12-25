"""TRADING, "The path". A field of black glass pins; a light runs one real NQ session through it (78 pins = its 78 five-minute bars),
the pins rise along the way, and when the camera climbs the path is the chart. No price, no date, no account."""
from kit import *
import csv
DUR = 4.4; NX, NZ, NB = 116, 190, 78; X0 = (NX - NB) // 2
def _path():                                      # one real cash session, shape only (scaled, no price kept)
    import datetime as D, zoneinfo
    z = zoneinfo.ZoneInfo('America/New_York'); days = {}
    for r in csv.reader(open(os.path.join(HERE, '../../../data/NQ_5m.csv')).read().splitlines()[-60000:]):
        q = D.datetime.fromtimestamp(int(r[0]), z); m = q.hour * 60 + q.minute
        if 570 <= m < 960: days.setdefault(q.date(), []).append(float(r[4]))
    best = None
    for d, c in days.items():                     # a session that travels: up on the day, with real pullbacks, close near the high
        if len(c) != NB: continue
        c = np.array(c); rg = np.ptp(c); up = (c[-1] - c[0]) / rg; dd = (np.maximum.accumulate(c) - c).max() / rg; ex = np.argmin(c) / NB; s = -abs(up - .74) - abs(dd - .40) - .5 * abs(ex - .16)
        if best is None or s > best[0]: best = (s, (c - (c.max() + c.min()) / 2) / rg)
    return best[1]
PATH = cached('path', _path) * 50.0
_px = np.arange(NB) + X0 + .5 - NX / 2; _fx = np.linspace(_px[0], _px[-1], 1200); _fz = np.interp(_fx, _px, PATH)
gx, gz = np.meshgrid(np.arange(NX) + .5 - NX / 2, np.arange(NZ) + .5 - NZ / 2)
def _dist():
    d = np.full(gx.shape, 1e9); a = np.zeros(gx.shape)
    for i in range(NB - 1):
        A = np.array([_px[i], PATH[i]]); B = np.array([_px[i + 1], PATH[i + 1]]); v = B - A; k = np.clip(((gx - A[0]) * v[0] + (gz - A[1]) * v[1]) / (v @ v), 0, 1); e = np.hypot(gx - A[0] - k * v[0], gz - A[1] - k * v[1]); m = e < d; d[m] = e[m]; a[m] = (i + k)[m]
    return d, a / (NB - 1)
DIST, ALONG = _dist()
_g = np.random.default_rng(5); JIT = _g.random(gx.shape); N1 = blur(_g.normal(size=gx.shape), 3.2); N1 /= N1.std()
T0, T1 = .10, 3.05
def head_s(t): k = np.clip((t - T0) / (T1 - T0), 0, 1); return .30 * k + .70 * k * k * (3 - 2 * k)       # 0..1 along the session
def _hy(x): return 2.55
_hz = np.convolve(np.pad(_fz, 30, 'edge'), np.ones(61) / 61, 'valid')                                 # the light rounds the corners a little
def head(t): s = head_s(t); x = lerp(_px[0], _px[-1], s); return np.array([x, _hy(x) + .55, np.interp(x, _fx, _hz)])
_cz = np.convolve(np.pad(_fz, 110, 'edge'), np.hanning(221) / np.hanning(221).sum(), 'valid')
def cam(t):
    h = head(t); x = h[0]; k = float(ss5(1.35, 3.55, t)); zc = float(np.interp(x - 9, _fx, _cz)); drift = max(0, t - 3.0)
    p0 = np.array([x - 22.0, 12.5 + .6 * t, lerp(zc, h[2], .25)]); t0 = np.array([x + 3.0, 1.2, lerp(float(np.interp(x, _fx, _cz)), h[2], .55)])
    p1 = np.array([12.0 - 2.4 * drift, 138.0 - 3.0 * drift, -112.0]); t1 = np.array([0.0, 0, -3.0])
    # travel on an arc round the target, so the climb never cuts a corner
    tg = lerp(t0, t1, k); a, b = p0 - t0, p1 - t1; ra, rb = np.linalg.norm(a), np.linalg.norm(b); a0 = math.atan2(a[2], a[0]) % (2 * math.pi); az = lerp(a0, math.atan2(b[2], b[0]) % (2 * math.pi), k); el = lerp(math.asin(a[1] / ra), math.asin(b[1] / rb), k); R = math.exp(lerp(math.log(ra), math.log(rb), k))
    return look(tg + R * np.array([math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az)]), tg, 0)
def render(t, W, H, spp, sh):
    s = head_s(t); hp = head(t); k = float(ss5(1.35, 3.55, t)); c = cam(t); dist = float(np.linalg.norm(hp - c[0]))
    F = Frame(t, W, H, spp, sh, cam, lerp(62, 57, k), lerp(dist, float(np.linalg.norm(c[0])), k), lerp(.042, .0, ss(.2, .8, k)))
    since = (s - ALONG) * (NB - 1); on = ss(-1.2, .8, since); rise = ss(-7, 5, since); rise = rise + .10 * np.sin(np.clip((since - 5) / 9, 0, 1) * math.pi)
    dh = np.hypot(gx - hp[0], gz - hp[2]); wave = np.exp(-((dh - 5.5) / 2.6)**2) * .55 * (1 - ss(2.9, 3.4, t))
    height = .55 + .16 * N1 + .22 * JIT + rise * (1.95 * np.exp(-(DIST / 2.1)**2) + .55 * np.exp(-(DIST / 7.5)**2)) + wave
    lit = np.exp(-(DIST / .62)**2) * on; pulse = float(np.exp(-((t - 3.35) / .34)**2)); fresh = np.exp(-np.clip(since, 0, 99) / 7)
    sweep = np.exp(-((ALONG - lerp(-.15, 1.2, ss(3.05, 4.05, t))) / .055)**2) * (t > 3.0)                # one glint along the finished line
    under = (gz < np.interp(gx, _fx, _fz)) & (np.abs(gx) < NB / 2); fill = blur(under * np.exp(-DIST / 26.0) * on, 1.0) * float(ss5(1.6, 3.0, t)) * 1.0
    B = lit * (.20 + .75 * fresh + 1.1 * sweep) * lerp(1, 3.0, k); D = blur(B, 2.4) * lerp(7.0, 3.4, k) + fill * (1 + 1.2 * sweep) + 1.1 * np.exp(-(dh / 3.2)**2) * ss(.05, .5, t) * (1 - ss(2.95, 3.4, t))
    F.p.nx, F.p.nz = NX, NZ; F.arr(A=height, B=B, D=D)
    F.set('pins', cell=float(height.max()) + .02, haze=np.array([.00012, .00030, .0011]) * (1 - .5 * k), dens=lerp(.017, .0030, k), ice=(.05, .40, 1.0), vio=(.26, .16, 1.0), head=hp, headp=5.0 * ss(.05, .5, t) * (1 - ss(2.95, 3.3, t)), env=.50 * (1 - float(ss(1.2, 2.0, t))) + .10, floorl=lerp(.012, .03, k), swp=lerp(-.35, .55, t / DUR))
    F.trace('pins')
    # the light itself and the thread behind it
    a = float(ss(.05, .45, t) * (1 - ss(3.0, 3.35, t))); h0, h1 = head(t - sh / 2), head(t + sh / 2); big = lerp(1, 5.0, k)
    if a > 0:
        F.dots(h0[None], [.10 * big**.5], np.array([[7., 13., 24.]]) * a, h1[None]); n = 420; q = np.linspace(0, 1, n)**1.3; T = np.maximum(t - q * .50, T0); P = np.array([head(x) for x in T]); fd = (1 - q)**2
        F.dots(P, .055 * big**.5, np.outer(fd, [.5, 2.6, 7.0]) * a * .22)
    if k < .98:                                   # fine dust, seen only near the light
        g = np.random.default_rng(3); n = 5200; Q = np.stack([g.uniform(-60, 60, n), g.uniform(.8, 13, n), g.uniform(-34, 34, n)], 1) + .25 * np.sin(t * .6 + g.random((n, 1)) * 40); e = .06 + 1.6 / (1 + ((Q - hp)**2).sum(1) * .06)
        F.dots(Q, g.uniform(.010, .026, n), np.outer(e, [.35, .9, 1.9]) * float((1 - k)**2 * ss(0, .5, t)), Q)
    return F.finish(float(ss(-.06, .26, t) * (1 - ss(DUR - .42, DUR - .03, t))), 1.6, .46)
