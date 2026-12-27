"""The glass: his black screen cracks, breaks inwards, hangs in time, and runs together again as the summit.
  python glass.py still OUT.png T [W H SPP [wide]]      one picture at second T
  python glass.py film FOLDER W H FPS SPP [i n]         the whole film (part i of n), skips pictures that exist
Every splinter is a formula of time (outline, place, turn), so it runs both ways. WORK (default /tmp/g) holds mount.npy and the mirror pictures."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../kit')
import numpy as np, bpy, cy
from scipy.spatial import Voronoi
from scipy.ndimage import map_coordinates, gaussian_filter
from mount import load
WORK = os.environ.get('WORK', '/tmp/g'); K = 20; rng = np.random.default_rng(12); D = 12.5; IMP = np.array([.55, 1.35]); W2, H2 = 3.1, 5.6; TOP = np.array([0., 34., 0.]); HP = 17.0
sm = lambda a, b, x: (lambda k: k * k * k * (k * (k * 6 - 15) + 10))(np.clip((x - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ---------------------------------------------------------------- 1. how the screen cracks
def crack_time(kind, r, j):                               # it runs in jerks, as glass does: run, wait, run
    if kind == 0: return np.interp(r, [0, 1.3, 1.31, 3.6, 3.61, 8], [.42, .50, .86, .95, 1.26, 1.36])
    if kind == 1: return np.interp(r, [0, .7, .71, 2.4, 2.41, 8], [.86, .92, 1.27, 1.36, 1.58, 1.70]) + .05 * j
    return 1.38 + .062 * r + .30 * j
def split(poly, edge, p, d, tag):                          # convex polygon cut by a line; every edge remembers which crack made it
    n = np.array([-d[1], d[0]]); s = (poly - p) @ n; A, Ae, B, Be = [], [], [], []
    for i in range(len(poly)):
        q, sq, r, sr = poly[i], s[i], poly[(i + 1) % len(poly)], s[(i + 1) % len(poly)]
        if sq >= 0: A.append(q); Ae.append(edge[i])
        else: B.append(q); Be.append(edge[i])
        if (sq >= 0) != (sr >= 0):
            x = q + (r - q) * sq / (sq - sr)
            if sq >= 0: A.append(x); Ae.append(tag); B.append(x); Be.append(edge[i])
            else: B.append(x); Be.append(tag); A.append(x); Ae.append(edge[i])
    return (np.array(A), Ae), (np.array(B), Be)
area = lambda p: .5 * abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)))
def shatter():
    box = np.array([[-W2, -H2], [W2, -H2], [W2, H2], [-W2, H2]]); none = (3, 0.); todo = [(box, [none] * 4)]; out = []
    a0 = 1.02; angs = [(a0, 0), (a0 + math.pi + .16, 0)] + [(a0 + x + rng.normal(0, .06), 1) for x in (.33, .75, 1.2, 1.62, 2.0, 2.45, 2.85, 3.62, 4.0, 4.45, 4.85, 5.3, 5.75)]; angs = sorted((a % (2 * math.pi), k) for a, k in angs)
    for (a, ka), (b, kb) in zip(angs, angs[1:] + [(angs[0][0] + 2 * math.pi, angs[0][1])]):
        ja, jb = (math.sin(a * 91.7) + 1) / 2, (math.sin((b % (2 * math.pi)) * 91.7) + 1) / 2; R = 30; w = np.array([IMP, IMP + R * np.array([math.cos(a), math.sin(a)]), IMP + R * np.array([math.cos(b), math.sin(b)])]); P = (w, [(ka, ja), none, (kb, jb)])
        for p, d in (((-W2, 0), (0, -1)), ((W2, 0), (0, 1)), ((0, -H2), (1, 0)), ((0, H2), (-1, 0))): P = split(*P, np.array(p, float), np.array(d, float), none)[0]
        todo.append(P)
    todo.pop(0)
    while todo:
        p, e = todo.pop(); c = p.mean(0); v = c - IMP; r = np.linalg.norm(v); u = v / r; t = np.array([-u[1], u[0]]); big = (.10 + .27 * r**.85) * math.exp(rng.normal(0, .5))
        if area(p) < big * big * .8: out.append((p, e)); continue
        L, B = np.ptp(p @ u), np.ptp(p @ t); q = p.T @ rng.dirichlet(np.ones(len(p)) * 6); j = rng.random()
        if L > B * rng.uniform(1.5, 4.2): d = t + u * rng.choice([-1, 1]) * rng.uniform(.05, 1.3); tag = (2, j)
        else: d = nrm(q - IMP) + t * rng.normal(0, .30); tag = (2, j * .6)
        for x in split(p, e, q, nrm(d), tag):
            if len(x[0]) > 2 and area(x[0]) > 1e-5: todo.append(x)
    return out
def wave(p):                                               # one field bends all cracks, so neighbours still fit
    x, y = p[..., 0], p[..., 1]; f = lambda a, b, c: np.sin(x * a + y * b + c); r = np.minimum(np.linalg.norm(p - IMP, axis=-1), 1)[..., None]
    return p + r * np.stack([.030 * f(1.7, 1.1, 0) + .012 * f(-4.1, 5.2, 1) + .005 * f(11, 9, 2), .030 * f(-1.2, 1.9, 4) + .012 * f(5.3, 3.4, 5) + .005 * f(-8, 13, 3)], -1)
def ring(p, k=K):                                          # k points round an outline, corners kept; returns points and the edge each belongs to
    n = len(p); L = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    while n > k: i = int(L.argmin()); p = np.delete(p, i, 0); n -= 1; L = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    c = np.ones(n, int)
    for _ in range(k - n): c[(L / c).argmax()] += 1
    return np.concatenate([p[i] + (p[(i + 1) % n] - p[i]) * (np.arange(c[i]) / c[i])[:, None] for i in range(n)]), np.repeat(np.arange(n), c)
def ccw(p): return p if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) > 0 else p[::-1]
def long_axis_first(o): return np.roll(o, -int(((o - o.mean(0)) @ np.array([.15, 1.])).argmax()), 0)

# ---------------------------------------------------------------- 2. the summit, cut in splinters along its fall lines
def heights():
    h, e = load(WORK + '/mount.npy'); h = h / h.max(); fine = h - gaussian_filter(h, 60)
    def H(x, y, big=1):
        x, y = np.atleast_1d(x, y); r = np.hypot(x, y) + 1e-6; a = np.arctan2(y, x) + .20 * np.sin(r * .55 + 1) + .09 * np.sin(r * 1.7) - .19
        rid = np.zeros_like(r)
        for c, w, s in ((-1.95, .50, 1.), (-.42, .42, .95), (-2.95, .42, .92), (-1.18, .26, .62), (-2.45, .22, .55), (1.4, .6, .9)): d = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi); rid = np.maximum(rid, s * np.exp(-d / w))
        q = r * (1.42 - .62 * rid) * (1 + .10 * np.sin(a * 2 + .6)); z = HP * (1 - 1.18 * (q / 17)**.74) + (1.25 * np.exp(-((x - 3.3) / .8)**2 - ((y + 1.5) / 2.2)**2) + .9 * np.exp(-((x + 4.6) / .9)**2 - ((y + 2) / 2.5)**2) - .55 * np.exp(-((x - 1.9) / .5)**2)) * big
        r = np.maximum(r, 1e-6); s = map_coordinates(fine, [(y * 1.25 / e + .5) * 2048, (x * 1.25 / e + .5) * 2048], order=1, mode='wrap'); return z + big * 9 * s * np.minimum(r / 2.5, 1)
    return H
def summit(n=2500):
    H = heights(); r0, r1 = .10, 21.; hi = math.log(r1 / r0); ar = 1.35; m = int(n * 1.5); u = rng.uniform(-math.pi - .55, .55, m); v = hi * rng.random(m)**.72; q = np.c_[u * ar, v]
    keep = np.sin(q[:, 0] * 2.1 + 3 * np.sin(q[:, 1] * 2.3)) * np.sin(q[:, 1] * 4.7 + q[:, 0]) + rng.uniform(-1.1, 1.1, m) > -.45; q = q[keep][:n]; V = Voronoi(q); out = []
    for i in range(len(q)):
        g = V.regions[V.point_region[i]]
        if -1 in g or len(g) < 3: continue
        p = V.vertices[g]
        if np.abs(p[:, 0] / ar + math.pi / 2).max() > 2.2 or p[:, 1].min() < -.6 or p[:, 1].max() > hi: continue
        p = p[np.argsort(np.arctan2(*(p - p.mean(0)).T[::-1]))]; o, _ = ring(p); r = r0 * np.exp(o[:, 1]) - r0 * .55; a = o[:, 0] / ar; x, y = r * np.cos(a), r * np.sin(a); P = np.c_[x, y, H(x, y)]; c = P.mean(0); w = np.linalg.svd(P - c)[2]; N = w[2]
        if N[2] < 0: N = -N
        k = .12 + .10 * np.hypot(*c[:2]); G = nrm(np.array([H(c[0] - k, c[1], .4) - H(c[0] + k, c[1], .4), H(c[0], c[1] - k, .4) - H(c[0], c[1] + k, .4), [2 * k]])[:, 0]); N = nrm(.45 * N + .55 * G + rng.normal(0, .045, 3) * (1 if rng.random() < .85 else 3))
        size = math.sqrt(max(np.ptp((P - c) @ w[0]) * np.ptp((P - c) @ w[1]), 1e-6)); N = nrm(N + 0); ex = nrm(np.cross([0, 0, 1.], N)); ey = np.cross(N, ex); l = np.c_[(P - c) @ ex, (P - c) @ ey] * 1.05
        out.append((ccw(l), c + N * size * rng.uniform(-.02, .07), np.c_[ex, ey, N], size))
    return out

# ---------------------------------------------------------------- 3. turning
def m2q(m):
    from scipy.spatial.transform import Rotation as R; return R.from_matrix(m).as_quat()
def aa(ax, an): return np.c_[ax * np.sin(an / 2)[:, None], np.cos(an / 2)]
def mul(a, b): av, aw, bv, bw = a[:, :3], a[:, 3:], b[:, :3], b[:, 3:]; return np.c_[aw * bv + bw * av + np.cross(av, bv), aw * bw - np.sum(av * bv, 1, keepdims=True)]
def slerp(a, b, t):
    d = np.sum(a * b, 1); b = np.where(d[:, None] < 0, -b, b); d = np.clip(np.abs(d), 0, .99999); o = np.arccos(d); s = np.sin(o); return (np.sin((1 - t) * o) / s)[:, None] * a + (np.sin(t * o) / s)[:, None] * b
def rot(q, v): u, w = q[:, None, :3], q[:, None, 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)

class World:
    def __init__(s):
        big = shatter(); mt = summit(); mt.sort(key=lambda m: -m[3]); N = s.N = len(mt); nb = s.nb = len(big); assert N > nb + 500, (N, nb)
        pick = rng.choice(int(nb * 2.2), nb, replace=False); rest = np.setdiff1d(np.arange(N), pick); rng.shuffle(rest); mt = [mt[i] for i in np.r_[pick, rest]]
        s.A = np.zeros((N, K, 2)); s.p0 = np.zeros((N, 3)); s.born = np.full((N, K), 9.); s.her = np.zeros((N, K)); segs = []
        for i, (p, e) in enumerate(big):
            if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0: p = p[::-1]; e = (e[::-1][1:] + e[::-1][:1])
            o, k = ring(p)
            if len(p) <= K:
                r = np.linalg.norm(o - IMP, axis=1); b = np.array([crack_time(e[x][0], r[y], e[x][1]) if e[x][0] < 3 else 9 for y, x in enumerate(k)])
                s.her[i] = [e[x][0] == 0 for x in k]; first = np.r_[True, k[1:] != k[:-1]]; b = np.where(first, np.minimum(b, np.roll(b, 1)), b)
            else: b = np.full(K, 1.6)
            o = wave(o); c = o.mean(0); s.A[i], s.p0[i], s.born[i] = o - c, (c[0], 0, c[1]), b; segs.append((o, r))
        allp = np.concatenate([o for o, _ in segs]); allp = allp[np.linalg.norm(allp - IMP, axis=1) < rng.exponential(3.2, len(allp)) + .2]; m = N - nb
        for i in range(nb, N):                             # the small splinters come out of the cracks
            c = allp[rng.integers(len(allp))]; k = rng.integers(3, 6); a = np.sort(rng.uniform(0, 2 * math.pi, k)); a = a if np.ptp(a) > 3.4 else np.linspace(0, 2 * math.pi, k, endpoint=False) + rng.uniform(0, .8, k); z = .013 * math.exp(rng.normal(0, .75)); f = rng.uniform(1, 4.5); o = np.c_[np.cos(a) * z, np.sin(a) * z * f]; o = ring(o @ np.array([[math.cos(c[0] * 9), math.sin(c[0] * 9)], [-math.sin(c[0] * 9), math.cos(c[0] * 9)]]))[0]; s.A[i], s.p0[i] = o - o.mean(0), (c[0], .03, c[1])
        s.A = np.array([long_axis_first(o) if i >= nb else o for i, o in enumerate(s.A)]); s.B = np.zeros_like(s.A); s.p1 = np.zeros((N, 3)); M = np.zeros((N, 3, 3)); s.size = np.zeros(N)
        for i, (l, c, R, z) in enumerate(mt):
            o = long_axis_first(l)
            if i < nb: k = min(range(K), key=lambda k: np.sum((np.roll(o, k, 0) / z - s.A[i] / (np.abs(s.A[i]).max() + 1e-6))**2)); o = np.roll(o, k, 0)
            s.B[i], s.p1[i], M[i], s.size[i] = o, c + TOP - [0, 0, HP], R, z
        s.q0 = np.repeat(m2q(np.array([[[1., 0, 0], [0, 0, -1], [0, 1, 0]]])), N, 0); s.q1 = m2q(M); s.hgt = np.clip(1 + s.p1[:, 2] / HP, 0, 1)
        x, y = s.p0[:, None, 0] + s.A[..., 0], s.p0[:, None, 2] + s.A[..., 1]; s.wid = .30 + 1.25 * (.5 + .25 * np.sin(x * 3.1 + 2 * np.sin(y * 1.9)) + .25 * np.sin(y * 4.3 + 2 * np.sin(x * 2.7)))**2
        d = s.p0[:, [0, 2]] - IMP; r = np.linalg.norm(d, axis=1); small = np.arange(N) >= nb; u = d / (r[:, None] + .25); s.rel = 2.08 + .055 * r + .10 * rng.random(N) + .03 * small; s.r = r
        ar = np.array([area(o) for o in s.A]); rank = np.argsort(np.argsort(ar)) / N; rank = np.clip((rank - 1 + nb / N) * N / nb, 0, 1)
        dep = np.where(small, rng.uniform(1.5, 40, N), 3.5 + 30 * rng.random(N)**1.15 * (1 - .62 * rank)) * np.exp(-r * .05); wide = .10 + .19 * dep; s.vel = np.c_[u[:, 0] * wide * rng.uniform(.2, 1.1, N) + rng.normal(0, .5, N), dep, u[:, 1] * wide * rng.uniform(.2, 1.25, N) + rng.normal(0, .6, N) - .5]
        s.ax = nrm(rng.normal(size=(N, 3)) * [1, .45, 1]); s.om = np.where(small, rng.uniform(2, 13, N), rng.uniform(.12, .95, N) * rng.choice([-1, 1], N)); s.arc = nrm(np.cross([0, 0, 1.], s.p1 - TOP + 1e-3)) * rng.uniform(1, 4.5, N)[:, None]
        s.go = 5.20 + .28 * rng.random(N)**1.5; s.end = 6.05 + .95 * s.hgt**1.7 + .22 * rng.random(N); crown = np.argsort(-s.hgt)[:240]; s.end[crown] = 6.95 + .85 * np.linspace(1, 0, 240)**1.5; s.go[crown] = 5.9 + .8 * np.linspace(1, 0, 240)
        s.th0 = np.where(small, .008, .026); s.th1 = s.size * .30 + .02; s.bv0 = np.where(small, .10, .0075); s.small = small; s.rnd = rng.random(N)
        n = 7000; s.dn = n; s.dp = np.c_[rng.uniform(-9, 9, n), rng.uniform(-6, 34, n), rng.uniform(-10, 10, n)]; s.dv = rng.normal(0, .12, (n, 3)); s.dt = nrm(rng.normal(size=(n, 3, 3))) * (.0045 * np.exp(rng.normal(0, .55, n)))[:, None, None]; s.da = nrm(rng.normal(size=(n, 3))); s.dw = rng.uniform(.5, 3, n)
    def verts(s, t):
        x = np.maximum(t - s.rel, 0); x = x * x / (x + .16); tb = 5.2; drift = np.minimum(x, max(tb - .1, 0) - s.rel + .0) if t > tb - .1 else x; back = sm(5.1, 5.9, t) * .10; tau = .90 * (1 - np.exp(-x / .42)) + .040 * drift - back
        pf = s.p0 + s.vel * tau[:, None] - np.array([0, 0, .10]) * (x * .5)[:, None]; qf = mul(aa(s.ax, s.om * tau), s.q0); k = np.clip((t - s.go) / (s.end - s.go), 0, 1); e = k**3 * (k * (k * 6 - 15) + 10); e = e * .55 + .45 * (1 - (1 - k)**3) * sm(0, .35, k)
        P = pf + (s.p1 - pf) * e[:, None] + s.arc * (np.sin(math.pi * e) * (1 - e))[:, None]; q = slerp(mul(aa(s.ax, s.om * .9 * np.sin(math.pi * e)), qf), s.q1, e); q /= np.linalg.norm(q, axis=1, keepdims=True); f = sm(.0, .8, e)[:, None, None]
        cp = POS(t); dl = P[:, [0, 2]] - cp[[0, 2]]; ll = np.linalg.norm(dl, axis=1, keepdims=True) + .05; P[:, [0, 2]] += dl / ll * 1.5 * np.exp(-ll / 1.1) * np.exp(-((P[:, 1:2] - cp[1] - 1.5) / 3.2)**2) * float(sm(2.6, 4.0, t))   # nothing hits the lens
        o = s.A * (1 - f) + s.B * f; g = np.linalg.norm(o, axis=2); fly = sm(0, .25, t - s.rel); seen = np.where(s.small, sm(-.01, .05, t - s.rel), 1.)[:, None, None]; o = o * seen
        gap = (.0016 + .0060 * sm(1.35, 2.15, t) * np.exp(-s.r * .22)[:, None]) * s.wid * sm(-.02, .10, t - s.born) + .0032 * s.her * sm(0, .12, t - s.born) * np.exp(-s.r * .2)[:, None]; gap = np.where(s.small[:, None], 0, gap - .022 * (1 - sm(-.03, .01, t - s.born))) * (1 - fly)[:, None]; o = o * (1 - np.clip(gap / (g + 1e-6), -.1, .5))[..., None]
        ln = np.maximum(g * seen[..., 0], 1e-6); bv = np.minimum((s.bv0[:, None] * np.where(s.small, .06, 1)[:, None]) * (1 - f[..., 0]) + (.007 + .010 * s.size[:, None]) * f[..., 0], ln * .3); th = ((.25 + .75 * fly) * s.th0 * (1 - f[:, 0, 0]) + s.th1 * f[:, 0, 0])[:, None] * seen[..., 0]
        inn = o * (1 - bv / ln)[..., None]; z = np.zeros((s.N, K)); c = np.zeros((s.N, 1, 3)); cb = c.copy(); cb[:, 0, 2] = -th[:, 0]; tl = 1 - .16 * f
        V = np.concatenate([np.dstack([inn, z]), np.dstack([o, z - bv * .8]), np.dstack([o * tl, z - bv * .8 - th]), c, cb - np.array([0, 0, 1.]) * bv[:, :1, None] * .8], 1)
        up = math.sin(math.pi * np.clip((t - 1.55) / .5, 0, 1)) * 0; return (rot(q, V) + P[:, None]).reshape(-1, 3)
    def faces(s):
        a = np.arange(K); b = (a + 1) % K; F = [np.c_[np.full(K, 3 * K), a, b]]; kind = [np.zeros(K)]
        for l in (0, 1): o = l * K; F += [np.c_[o + a, o + K + a, o + K + b], np.c_[o + a, o + K + b, o + b]]; kind += [np.full(2 * K, l + 1)]
        F += [np.c_[np.full(K, 3 * K + 1), 2 * K + b, 2 * K + a]]; kind += [np.full(K, 0)]; F, kind = np.concatenate(F), np.concatenate(kind); n = 3 * K + 2
        return (F[None] + np.arange(s.N)[:, None, None] * n).reshape(-1, 3), np.tile(kind, s.N), n
    def dust(s, t):
        x = max(t - 2.1, 0); a = 1 - math.exp(-x / .5); p = s.dp + s.dv * x * 1.4 - np.array([0, 0, .03]) * x; p = p - np.array([0, 7., 0]) * (1 - a); e = sm(5.2, 7.4, t); p = p + np.array([0, 9., 0]) * e; q = aa(s.da, s.dw * x * .7); return (rot(q, s.dt * a) + p[:, None]).reshape(-1, 3)

# ---------------------------------------------------------------- 4. material: black glass, ice edges, dark below
def pictures():                                            # stills of his five films, in ice only (no text in them)
    from PIL import Image; out = []
    for n in ('data4', 'jarvis4', 'money2', 'planner3', 'trading4'):
        p = f'{WORK}/mir_{n}.png'
        if not os.path.exists(p): l = np.asarray(Image.open(f'{WORK}/{n}.png').convert('RGB'), float) / 255; l = (l @ [.3, .5, .2])[..., None]; l = np.clip(l * 1.5, 0, 1); Image.fromarray((255 * np.clip(l**[1.5, 1.05, .8], 0, 1)).astype('uint8')).save(p)
        out.append(p)
    return out
def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; b = N['Principled BSDF']; out = N['Material Output']; U = {}
    def val(k): v = N.new('ShaderNodeValue'); U[k] = v.outputs[0]; return v.outputs[0]
    def at(k): a = N.new('ShaderNodeAttribute'); a.attribute_name = k; return a
    def M(op, *x, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, y in enumerate(x):
            if isinstance(y, (int, float)): n.inputs[i].default_value = y
            else: L.new(y, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, c): n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; L.new(f, n.inputs[0]); [L.new(v, n.inputs[i]) if not isinstance(v, tuple) else setattr(n.inputs[i], 'default_value', (*v, 1)) for i, v in ((6, a), (7, c))]; return n.outputs[2]
    fog = val('fog'); time, mtn, pul, lit = val('time'), val('mtn'), val('pulse'), val('lit'); kind, born, rnd = at('kind').outputs['Fac'], at('born').outputs['Fac'], at('rnd').outputs['Fac']; rest = at('rest').outputs['Vector']; geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    edge = M('MINIMUM', kind, 1.0); side = M('SUBTRACT', M('MAXIMUM', kind, 1.0), 1.0); bev = M('SUBTRACT', edge, side)
    def noise(sc, det, rough=.55): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; L.new(rest, n.inputs['Vector']); return n.outputs['Fac']
    n1, n2, n3 = noise(1.3, 3), noise(9, 5, .7), noise(2.6, 2)
    L.new(mix(edge, mix(mtn, (.30, .35, .42), (.0035, .0045, .0065)), mix(side, (.80, .90, 1.0), mix(val('tu'), (.22, .36, .54), (.045, .075, .12)))), b.inputs['Base Color']); L.new(M('ADD', M('MULTIPLY', edge, M('SUBTRACT', 1.0, M('MULTIPLY', side, .35))), M('MULTIPLY', M('SUBTRACT', 1.0, edge), M('MULTIPLY', M('SUBTRACT', 1.0, mtn), .9))), b.inputs['Metallic']); L.new(M('SUBTRACT', 2.7, M('MULTIPLY', mtn, .8)), b.inputs['IOR'])
    smudge = M('MULTIPLY', M('SMOOTHSTEP' if False else 'POWER', n2, 3.0), .35); fr = M('ADD', M('ADD', .012, M('MULTIPLY', smudge, .25)), M('MULTIPLY', mtn, M('ADD', .05, M('MULTIPLY', n2, .20)))); L.new(M('ADD', fr, M('ADD', M('MULTIPLY', bev, .10), M('MULTIPLY', side, .30))), b.inputs['Roughness'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 1.1; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail'].default_value = 3; L.new(rest, wv.inputs['Vector'])   # shell-shaped waves of broken glass
    h = M('ADD', M('MULTIPLY', n1, M('ADD', .0006, M('MULTIPLY', mtn, .13))), M('ADD', M('MULTIPLY', M('MULTIPLY', wv.outputs['Fac'], mtn), .035), M('MULTIPLY', M('MULTIPLY', n2, M('ADD', side, M('MULTIPLY', mtn, .35))), .05)))
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = 1; L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    # light that runs in the glass edges down from the tip; what stays lit is fine
    d = M('SUBTRACT', 0.0, sep.outputs['Z']); w = M('SUBTRACT', d, pul); head = M('EXPONENT', M('MULTIPLY', M('MULTIPLY', w, w), -1.4)); tail = M('MULTIPLY', M('LESS_THAN', w, 0.0), M('EXPONENT', M('MULTIPLY', w, .55))); ridge = at('ridge').outputs['Fac']
    em = M('MULTIPLY', M('MULTIPLY', M('ADD', head, M('ADD', M('MULTIPLY', tail, .22), M('MULTIPLY', M('LESS_THAN', w, 0.0), .045))), M('MULTIPLY', edge, ridge)), lit); e = b.inputs['Emission Color']; e.default_value = (.62, .84, 1, 1); L.new(em, b.inputs['Emission Strength'])
    hide = M('MULTIPLY', edge, M('LESS_THAN', time, born)); fz = N.new('ShaderNodeMapRange'); fz.interpolation_type = 'SMOOTHERSTEP'; fz.inputs[1].default_value = -1.8; fz.inputs[2].default_value = -17 if cw else -9.6; fz.inputs[3].default_value = 0; fz.inputs[4].default_value = .9997; L.new(sep.outputs['Z'], fz.inputs[0])
    far = N.new('ShaderNodeMapRange'); far.interpolation_type = 'SMOOTHSTEP'; [setattr(far.inputs[i], 'default_value', v) for i, v in ((1, 9), (2, 27), (3, 0), (4, .92))]; L.new(sep.outputs['Y'], far.inputs[0]); hide = M('MAXIMUM', hide, M('MULTIPLY', far.outputs[0], val('deep')))
    dark = M('MAXIMUM', hide, M('MULTIPLY', fz.outputs[0], fog)); bl = N.new('ShaderNodeEmission'); bl.inputs[1].default_value = 0; ms = N.new('ShaderNodeMixShader'); L.new(dark, ms.inputs[0]); L.new(b.outputs[0], ms.inputs[1]); L.new(bl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0]); return m, U

def build(w, h, spp, wide=False):
    global cam, S, obj, keys, dob, dkeys, U, L_, pics, glow, cw
    cw = wide; sc = cy.scene(w, h, spp, bounces=3); sc.cycles.sample_clamp_direct = 30; sc.render.threads_mode = 'AUTO'; S = World(); F, kind, n = S.faces(); m, U = material('black glass')
    def two(name, v, f, mat):
        o = cy.mesh(name, v, f, mat); o.shape_key_add(name='a'); k = o.shape_key_add(name='b'); k.value = 0; k.keyframe_insert('value', frame=0); k.value = 1; k.keyframe_insert('value', frame=1)
        for fc in cy._curves(o.data.shape_keys): 
            for q in fc.keyframe_points: q.interpolation = 'LINEAR'
        return o, [x.data for x in o.data.shape_keys.key_blocks]
    obj, keys = two('glass', S.verts(0), F, m); me = obj.data
    def attr(name, data, dom='POINT', ty='FLOAT', f='value'): a = me.attributes.new(name, ty, dom); a.data.foreach_set(f, np.asarray(data, np.float32).ravel())
    attr('kind', kind, 'FACE'); attr('rnd', np.repeat(S.rnd, n)); S.born[S.nb:] = -1; b = np.concatenate([S.born, S.born, S.born, np.zeros((S.N, 2))], 1); attr('born', b)
    lay = np.concatenate([S.A, S.A, S.A, np.zeros((S.N, 2, 2))], 1) + S.p0[:, None, [0, 2]]; attr('rest', np.dstack([lay, np.repeat(S.rnd[:, None] * 9, n, 1)]), ty='FLOAT_VECTOR', f='vector')
    x, y = S.p1[:, 0], S.p1[:, 1] - TOP[1]; rr = np.hypot(x, y); an = np.arctan2(y, x) + .20 * np.sin(rr * .55 + 1) + .09 * np.sin(rr * 1.7) - .19; rg = np.maximum.reduce([np.exp(-((an + c) / w)**2) for c, w in ((1.95, .10), (.42, .10), (2.95, .10))]); attr('ridge', np.repeat(np.maximum(rg, .05), n))
    dob, dkeys = two('dust', S.dust(0), np.arange(3 * S.dn).reshape(-1, 3), cy.metal('dust', (.8, .9, 1), .25)); cam = cy.camera(30, .3)
    if wide: cam.data.shift_x, cam.data.shift_y = -.16 * w / h, .03
    L_ = dict(  # the room: long strips with a reason; [object, watts at the screen, in the slow time, at the summit]
        key=cy.strip((-21, 24, 10), (0, 34, -4), 3.0, 26, 1, (.86, .94, 1)), rim=cy.strip((15, 47, 10), (0, 34, -4), 2.0, 26, 1, (.62, .82, 1)), top=cy.strip((-3, 45, 15), (0, 34, -3), 16, 1.6, 1, (.9, .96, 1)), low=cy.strip((13, 12, 4), (0, 34, -5), 7, 16, 1, (.30, .55, 1)),
        a=cy.strip((-8, 8, 5), (0, 12, 0), .7, 16, 1, (.85, .94, 1)), b=cy.strip((9, 16, -2), (0, 12, 0), .5, 18, 1, (.55, .78, 1)), c=cy.strip((0, 30, 11), (0, 10, 0), 14, .8, 1, (.9, .96, 1)))
    pics = []
    P5 = pictures()
    for i in range(24):                                    # a dome of his pictures behind us: only the mirrors see it
        p = P5[(i * 2 + (i > 11)) % 5]; q = 3.9; az, el = (i % 12 - 5.5) * .47 + (.2 if i > 11 else 0), .52 if i > 11 else -.52; R0 = 17; me2 = cy.mesh('pic', (lambda C, X, Y: np.array([C - X * q - Y * q * 2.17, C + X * q - Y * q * 2.17, C + X * q + Y * q * 2.17, C - X * q + Y * q * 2.17]))(np.array([R0 * math.sin(az) * math.cos(el), 8 - R0 * math.cos(az) * math.cos(el), R0 * math.sin(el)]), np.array([math.cos(az), math.sin(az), 0]), np.array([-math.sin(az) * math.sin(el), math.cos(az) * math.sin(el), math.cos(el)])), [[0, 1, 2, 3]]); uv = me2.data.uv_layers.new(); uv.data.foreach_set('uv', [1, 0, 0, 0, 0, 1, 1, 1]); mt = bpy.data.materials.new('pic'); mt.use_nodes = True; T = mt.node_tree; T.nodes.clear(); im = T.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(p); e = T.nodes.new('ShaderNodeEmission'); o = T.nodes.new('ShaderNodeOutputMaterial'); T.links.new(im.outputs[0], e.inputs[0]); T.links.new(e.outputs[0], o.inputs[0]); me2.data.materials.append(mt); me2.visible_camera = me2.visible_diffuse = me2.visible_shadow = False; pics.append(e.inputs[1])
    q = 26; g = cy.mesh('light behind', [[-q, 0, -q], [q, 0, -q], [q, 0, q], [-q, 0, q]], [[0, 1, 2, 3]]); mt = bpy.data.materials.new('behind'); mt.use_nodes = True; T = mt.node_tree; T.nodes.clear(); tc = T.nodes.new('ShaderNodeTexCoord'); ln = T.nodes.new('ShaderNodeVectorMath'); ln.operation = 'DISTANCE'; ln.inputs[1].default_value = (IMP[0], 0, IMP[1]); T.links.new(tc.outputs['Object'], ln.inputs[0]); dv = T.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; T.links.new(ln.outputs['Value'], dv.inputs[0]); sq = T.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; T.links.new(dv.outputs[0], sq.inputs[0]); sq.inputs[1].default_value = 1.6; ex = T.nodes.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -1; T.links.new(sq.outputs[0], ex.inputs[0]); xp = T.nodes.new('ShaderNodeMath'); xp.operation = 'EXPONENT'; T.links.new(ex.outputs[0], xp.inputs[0]); mu = T.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; T.links.new(xp.outputs[0], mu.inputs[0]); e = T.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.36, .60, 1, 1); T.links.new(mu.outputs[0], e.inputs[1]); o = T.nodes.new('ShaderNodeOutputMaterial'); T.links.new(e.outputs[0], o.inputs[0]); g.data.materials.append(mt); glow = (g, dv.inputs[1], mu.inputs[1])

POS = cy.Path([0, 1.9, 3.2, 4.4, 5.2, 6.4, 7.8, 10.2], [(0, -D, 0), (0, -D, 0), (.30, -5.4, .1), (1.0, 1.9, .3), (1.05, 4.0, .3), (.35, -.4, -5.0), (0, -.2, -6.6), (0, .35, -6.75)])
AT = cy.Path([0, 1.9, 3.2, 4.4, 5.2, 6.4, 7.8, 10.2], [(0, 0, 0), (0, 0, 0), (.1, 9, .1), (-.3, 15, .5), (-.2, 20, .2), (0, 33, -5.2), (0, 34, -6.35), (0, 34, -6.35)])
ROLL = cy.Path([0, 2.0, 3.4, 4.8, 6.2, 10.2], [0, 0, .07, .17, 0, 0]); FOC = cy.Path([0, 2, 2.6, 3.4, 4.4, 5.1, 5.75, 10.2], [D, D, 12.5, 9.5, 6.5, 8, 30, 34]); FST = cy.Path([0, 2.0, 3.2, 4.8, 5.4, 10.2], [.5, .5, .42, .8, 1.4, .30])
def pose(t):
    cy.aim(cam, POS(t), AT(t), ROLL(t), FOC(t)); cam.data.dof.aperture_fstop = max(FST(t), .05)
def still_state(t):                                        # all that does not need motion blur
    U['time'].default_value = t; f = float(sm(5.5, 6.6, t)) * .72; U['mtn'].default_value = f; U['tu'].default_value = float(sm(5.05, 5.5, t)); U['deep'].default_value = 1 - float(sm(5.15, 5.75, t)); U['fog'].default_value = float(sm(6.2, 7.7, t)); U['pulse'].default_value = -1.2 + 12 * (1 - (1 - min((t - 7.7) / 1.5, 1))**2) if t > 7.7 else -9; U['lit'].default_value = 9.0 * float(sm(7.7, 7.85, t))
    sl = float(sm(2.1, 2.7, t)) * (1 - float(sm(5.4, 6.3, t))); fin = float(sm(5.15, 6.0, t)); 
    for k, x, y in (('key', .10, 1), ('rim', .3, 1), ('top', .2, 1), ('low', 0, 1)): L_[k].data.energy = POWER[k] * (x * sl + y * fin * (2.0 + .8 * float(sm(5.2, 5.8, t)) * (1 - float(sm(6.3, 7.6, t))))) + .001
    for k in 'abc': L_[k].data.energy = POWER[k] * sl + .001
    for p in pics: p.default_value = 5.5 * float(sm(2.3, 3.0, t)) * (1 - float(sm(5.2, 5.9, t)))
    g, wid, st = glow; x = max(t - 2.12, 0); g.location = (0, .085 + 90 * x * x / (x + .5), 0); wid.default_value = 3.4 + 1.2 * float(sm(.8, 2.1, t)) + 3 * x; st.default_value = 2.3 * float(sm(.40, .50, t)) * (1.5 - .5 * float(sm(1.2, 1.9, t))) * float(1 - .86 * sm(2.12, 2.34, t)) * float(1 - sm(2.3, 3.5, t)); g.hide_render = st.default_value < 1e-3
POWER = dict(key=9000, rim=5000, top=1500, low=500, a=1500, b=1500, c=1500)
def shoot(t, out, fps=24, shutter=.5):
    still_state(t); h = shutter / fps / 2
    for k, x in zip((0, 1), (t - h, t + h)): keys[k].foreach_set('co', S.verts(x).astype(np.float32).ravel()); dkeys[k].foreach_set('co', S.dust(x).astype(np.float32).ravel())
    obj.data.update(); dob.data.update(); return cy.shoot(pose, t, out, shutter, fps)
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'still':
        w, h, spp = (int(x) for x in a[4:7]) if len(a) > 6 else (1206, 2622, 64); build(w, h, spp, 'wide' in a); print(S.nb, S.N)
        for t in a[3].split(','): o = a[2].replace('%', t); print(t, round(shoot(float(t), o), 1), 's', flush=True)
    else:
        import time; f, w, h, fps, spp = a[2], *(int(x) for x in a[3:7]); i, n = (int(a[7]), int(a[8])) if len(a) > 8 else (0, 1); os.makedirs(f, exist_ok=True); build(w, h, spp); N = round(10.2 * fps)
        for k in range(i, N, n):
            p = f'{f}/{k:04d}.png'
            if os.path.exists(p): continue
            s = shoot(k / fps, p + '.tmp.png', fps); os.replace(p + '.tmp.png', p); print(k, round(s, 1), flush=True)
