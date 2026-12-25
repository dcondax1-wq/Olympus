"""AGENCY, "Open late". A hill street of thirty small shops after rain. One shop's lamps come on, the camera draws back, the whole
street lights up, and then it settles to the picture the Agency page keeps: every shop dark but the one that is next. Fixed camera and
weather that repeats every LOOP seconds from there on, so the page's loop starts on the film's last picture. Nothing here is real data."""
from kit import *
DUR = 4.5; LOOP = 8.0; N = 30
HILL, B1, B2, HALF, TWIST = .0019, -.0068, .000062, 2.5, .42
def mid(z): return B1 * z * z + B2 * z**3
def slope(z): return 2 * B1 * z + 3 * B2 * z * z
FL = []
def _shops():
    g = np.random.default_rng(21); out = []; FL.clear(); zz = {1: 19.0, -1: 13.0}
    for i in range(N):
        s = 1 if zz[1] <= zz[-1] else -1; w = g.uniform(2.25, 3.35); z = zz[s] + w; zz[s] += 2 * w + g.choice([.0, .0, .12, .9]) ; hd = 4.0
        th = math.atan(slope(z)); ex, ez = mid(z) + s * math.cos(th) * (HALF + 2.6), z - s * math.sin(th) * (HALF + 2.6)      # the middle of its front
        q = th - s * TWIST; nx, nz = -s * math.cos(q), s * math.sin(q); cx, cz = ex - nx * hd, ez - nz * hd                   # it looks at the street, turned a little down the hill
        fl = g.choice([1, 1, 2]); H = 4.6 + 2.75 * fl + g.uniform(.2, .8); gb = g.choice([0, 0, .75]); cs, sn = nz, -nx
        out.append([cx, HILL * z * z, cz, cs, sn, w, H, hd, 0, g.random(), gb, float(g.random() > .35), *[0] * 6]); FL.append((w, H, gb, fl))
    return np.array(out)
SHOPS = _shops()
CAMP, CAMT, FOV0 = np.array([.2, 8.6, -16.0]), np.array([-2.6, -6.7, 40.0]), 49.0
_s = SHOPS[1]; _n = np.array([-_s[4], 0, _s[3]]); _r = np.array([_s[3], 0, _s[4]]); DOOR = np.array([_s[0], _s[1] + 1.75, _s[2]]) + _n * _s[7]
P0, T0 = DOOR + _n * 3.0 - _r * 1.1 + np.array([0, .1, 0]), DOOR - _n * 1.0 + _r * .25
def cam(t):                                                                             # from the glass of one shop, back and up, to the page's picture
    k = float(ss5(.35, 3.95, t)); j = float(ss5(.35, 3.3, t)); e = .10 * (1 - float(ss(0, 1.2, t)))
    p = lerp(P0 + _n * e * -4, CAMP, k) + np.array([-1.6, .6, 0]) * math.sin(math.pi * k)**2; return look(p, lerp(T0, CAMT, j))
def FOV(t): return lerp(52.0, FOV0, float(ss5(.35, 3.9, t)))
def lamps():
    L = []
    for i, z in enumerate(np.arange(9, 105, 13.0)):
        s = 1 if i % 2 else -1; th = math.atan(slope(z)); b = HALF + .55; L.append([mid(z) + s * math.cos(th) * b, HILL * z * z + 4.3, z - s * math.sin(th) * b, 1])
    return np.array(L)
LAMPS = lamps()
WARM = np.array([1.0, .235, .27]); ICE = np.array([.42, .66, 1.0])
# the thirty windows, in the order the leads light them: first every shop you can see (shop, -1), then homes upstairs (shop, window 0..5)
WINS = [(i, -1) for i in (1, 0, 5, 3, 9, 7, 22, 24, 26, 11, 20, 15, 13)] + [(1, 3), (0, 2), (5, 2), (24, 1), (3, 1), (1, 4), (22, 0), (9, 2), (2, 4), (20, 0), (26, 1), (1, 2), (0, 0), (11, 5), (7, 1), (22, 1), (24, 0)]
def _on():                                                                              # film: when each one comes on, and goes out again
    g = np.random.default_rng(8); n = len(WINS); up = np.linspace(1.05, 2.75, n) + g.uniform(-.06, .06, n); dn = np.linspace(4.02, 3.42, n) + g.uniform(-.04, .04, n); return up, dn
def lit(t):
    if t >= 4.4: return np.zeros(len(WINS))
    up, dn = _on(); a = ss(up, up + .20, t) * (1 - ss(dn, dn + .22, t)); a[0] = float(ss(.10, .50, t) * (1 - ss(4.08, 4.36, t))); return a
def drizzle(F, t, sh):                                                                  # rain so fine it only shows round the lamps; falls a whole number of times per loop
    g = np.random.default_rng(6); n = 5200; HT = 13.0; z = g.uniform(-9, 62, n); x = np.array([mid(v) for v in np.maximum(z, 0)]) + g.uniform(-7, 7, n); y0 = g.uniform(0, HT, n); v = HT * g.integers(3, 5, n) / LOOP
    def at(tt): y = (y0 - v * (tt - DUR)) % HT; return np.stack([x + .10 * y, y + HILL * np.maximum(z, 0)**2, z], 1)
    P = at(t - .016); Q = P.copy(); Q[:, 1] -= v * .032; Q[:, 0] -= .10 * v * .032; e = np.zeros(n)
    for L in LAMPS: e += 1.0 / (.35 + ((P - L[:3])**2).sum(1)) ** 1.15
    k = e > .05; F.dots(P[k], .0042, np.outer(np.minimum(e[k], 1.6), [.42, .66, 1.0]) * 11.0, Q[k], steps=40)
def render(t, W, H, spp, sh, on=None, rain=True):
    a = lit(t) if on is None else np.asarray(on, float); S = SHOPS.copy()
    for (i, k), v in zip(WINS, a): S[i, 8 if k < 0 else 12 + k] = v
    c = cam(t); F = Frame(t, W, H, spp, sh, cam, FOV(t), max(1.5, float(np.linalg.norm(c[0] - DOOR))), lerp(.020, .050, float(ss(.6, 1.9, t))))
    D = [[*p[:3], 0, 0, 7.5, *ICE, .012] for p in LAMPS]
    for s in S:
        if s[8] > .002: nx, nz = -s[4], s[3]; D.append([s[0] + nx * (s[7] + .1), s[1] + 1.9, s[2] + nz * (s[7] + .1), nx, nz, 7.5 * s[8] * s[5] / 2.8, *WARM, .0007])
    F.p.nx, F.p.nz = N, len(LAMPS); F.arr(A=S, B=LAMPS, D=np.array(D)); ph = ((t - DUR) / LOOP) % 1.0
    F.set('street', ice=(.30, .55, 1.0), warm=WARM, haze=np.array([.0007, .0020, .0070]), dens=.0155, amb=.016, moon=.035, hill=HILL, bend=B1, bend2=B2, half=HALF, nl=len(D), glass=1.35, lamp=4.0, mist=.060, up=2.0, cone=5.0, streak=7.0, wet=.15, cap=5.0, phase=ph)
    F.trace('street')
    if rain: drizzle(F, t, sh)
    return F.finish(float(ss(-.06, .26, t)), 1.6, .42)       # no fade at the end: the page takes the last picture over
