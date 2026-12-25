"""DATA, "Order". A storm of light points; every one finds its place, and the storm becomes a landscape: one thread per real NQ session,
its height is how much traded at that hour (shape only)."""
from kit import *
import csv
DUR = 4.4; NS, NP = 120, 760
def _vol():
    import datetime as D, zoneinfo
    z = zoneinfo.ZoneInfo('America/New_York'); days = {}
    for r in csv.reader(open(os.path.join(HERE, '../../../data/NQ_5m.csv')).read().splitlines()[-52000:]):
        q = D.datetime.fromtimestamp(int(r[0]), z); m = q.hour * 60 + q.minute - 150; d = q.date()
        if 0 <= m < 870: days.setdefault(d, np.full(174, np.nan))[m // 5] = float(r[5])
    V = np.array([v for v in days.values() if np.isfinite(v).sum() > 168][-NS:]); V = np.array([np.interp(np.arange(174), np.nonzero(np.isfinite(v))[0], v[np.isfinite(v)]) for v in V])
    V = V**.62; k = np.exp(-np.linspace(-2, 2, 9)**2); k /= k.sum(); V = np.array([np.convolve(np.pad(v, 4, 'edge'), k, 'valid') for v in V]); V -= np.percentile(V, 2); return np.clip(V / np.percentile(V, 99.7), 0, 1.25)
VOL = cached('vol2', _vol); NS = len(VOL)
g = np.random.default_rng(21); N = NS * NP
row = np.repeat(np.arange(NS), NP); u = np.tile((np.arange(NP) + .5) / NP, NS); x_ = u * 173; i0 = np.minimum(x_.astype(int), 172); fr = x_ - i0; vv = VOL[row, i0] * (1 - fr) + VOL[row, i0 + 1] * fr
WX, WZ = 15.0, 30.0; TG = np.stack([(u - .5) * WX, vv * 3.7, (row / (NS - 1) - .5) * WZ], 1)
R0 = 1.2 + 7.5 * g.random(N)**.62; A0 = g.uniform(0, 2 * np.pi, N); Y0 = g.normal(0, 1, N) * (.35 + .30 * R0); PH = g.uniform(0, 6.283, (N, 3)); arm = np.round(A0 / (2 * np.pi / 3)) * (2 * np.pi / 3); A0 = arm + (A0 - arm) * .55 + R0 * .42
DL = .75 + .95 * (row / (NS - 1)) + .30 * g.random(N); DUR1 = 1.05 + .25 * g.random(N); SZ = g.uniform(.0085, .0145, N); LU = g.uniform(.45, 1.0, N)
def pos(t):
    an = A0 + t * 3.1 / (.55 + R0 * .30) + .35; r = R0 * (1 - .10 * math.sin(t * .9)); P = np.stack([np.cos(an) * r, 1.7 + Y0 * .62 + .35 * np.sin(PH[:, 0] + t * 1.5 + R0), np.sin(an) * r], 1) + .20 * np.sin(PH + t * np.array([1.7, 1.3, 1.9]))
    k = ss5(0, 1, (t - DL) / DUR1); return P + (TG - P) * k[:, None] + np.stack([0 * k, np.sin(np.pi * k) * .9, 0 * k], 1), k
CK = [(-.1, (.6, 2.1, -4.4), (0, 1.8, 1.5), 9), (.7, (2.6, 2.3, -6.8), (0, 1.7, 0), 5), (1.6, (3.6, 4.4, -13.5), (0, 1.3, -2), 1), (2.6, (1.5, 5.3, -20.6), (0, .8, -5), -1), (3.5, (-.6, 4.5, -21.6), (0, .7, -5), 0), (4.5, (-1.5, 3.9, -20.4), (0, .75, -4), 0)]
CP, CT, CR = (Spline([k[0] for k in CK], [k[i] for k in CK]) for i in (1, 2, 3))
def cam(t): return look(CP(t), CT(t), math.radians(CR(t)))
FOV = Spline([-.1, 1, 2.4, 4.5], [70, 64, 52, 50])
def render(t, W, H, spp, sh):
    c = cam(t); P0, k = pos(t - sh / 2); P1, _ = pos(t + sh / 2); foc = lerp(5.5, 16.0, float(ss5(.5, 2.3, t))); F = Frame(t, W, H, spp, sh, cam, FOV(t), foc, lerp(.032, .040, float(ss(.6, 2.4, t))))
    h = np.clip(P0[:, 1] / 3.7, 0, 1); hz = TG[:, 1] / 3.7; storm = np.where((PH[:, 1] < 2.0)[:, None], ICE * 1.0 + .10, np.array([.26, .10, 1.0])); land = lerp(VIO * .55 + ICE * .25, ICE * 1.1 + .12, ss(.10, .62, hz)[:, None]) + (ss(.55, 1.05, hz)**2)[:, None] * np.array([.9, 1.0, 1.1])
    col = lerp(storm, land, k[:, None]); z = TG[:, 2]; sw = np.exp(-((z - lerp(-WZ * .6, WZ * .62, float(ss(2.75, 4.2, t)))) / 1.3)**2) * k * float(ss(2.7, 2.95, t))      # a reading light crosses the finished field
    d = np.linalg.norm(P0 - c[0], axis=1); fog = np.exp(-(d / 30.)**2); arrive = np.exp(-((t - DL - DUR1) / .16)**2) * 1.0
    e = LU**2 * (.52 + .32 * k) * fog * (1 + 2.2 * sw + arrive) * ss(.5, 2.2, d); e = e * lerp(1, .55 + .75 * ss(.03, .5, hz), k); far = np.maximum(1, d / 13.) ** .5
    F.dots(P0, SZ * lerp(.80, .95, k) * far, col * (e * 3.0 / far)[:, None], P1, steps=24)
    b = float((1 - ss(.9, 2.0, t)) * ss(.0, .5, t))                                                      # the storm's heart
    if b > 0: F.dots(np.array([[0, 1.7, 0]]), [.55], np.array([[.9, .9, 2.4]]) * b * .10)
    sc = F.project(np.array([[0, 1.7, 0.]]), F.cm); return F.finish(float(ss(-.06, .26, t) * (1 - ss(DUR - .42, DUR - .03, t))), 1.6, .27, .08 * b, (float(sc[0][0]), float(sc[1][0])))
