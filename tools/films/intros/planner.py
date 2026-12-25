"""PLANNER, "First light". Night over a sleeping planet; the camera drops to the edge, the sun breaks, and the horizon becomes the day:
24 small lights, one per hour, come on along it."""
from kit import *
DUR = 4.6
def _noise():
    L = C.CDLL(os.path.join(ASC, 'liberode.so')); h = np.zeros((1024, 1024), FP); L.noisetex(ptr(h), 1024, 77); return h
NOISE = cached('noise', _noise)
RC = Spline([-.1, 1, 2, 3, 4.7], [1.30, 1.215, 1.120, 1.072, 1.064]); EL = Spline([-.1, .9, 1.9, 3.0, 4.7], [-52, -39, -25.5, -19.6, -18.2]); ROLL = Spline([-.1, 1, 2.2, 3.1, 4.7], [-24, -15, -4, 0, 0]); AZ = Spline([-.1, 1.4, 3.0, 4.7], [-16, -8, 0, 0])
def limb(t): return -math.degrees(math.acos(1 / RC(t)))
def cam(t):
    p = np.array([0, RC(t), 0]); e, a = math.radians(EL(t)), math.radians(AZ(t)); d = np.array([math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a)]); return look(p, p + d, math.radians(ROLL(t)))
SUN = Spline([-.1, 1.0, 1.75, 2.6, 3.6, 4.7], [-8.5, -3.4, -.30, 1.5, 2.9, 3.7])                    # degrees above the edge
FOV = Spline([-.1, 1.2, 2.8, 4.7], [62, 56, 46, 45])
def render(t, W, H, spp, sh):
    F = Frame(t, W, H, spp, sh, cam, FOV(t), 1.0, 0.0); se = math.radians(limb(t) + SUN(t)); sun = np.array([0, math.sin(se), math.cos(se)])
    F.p.nx = NOISE.shape[0]; F.arr(A=NOISE); up = float(ss(1.3, 2.4, t)); F.set('dawn', sun=sun, sunp=1.35, rot=.62 + .030 * t, city=1.0, scat=(.20, .42, 1.0), ext=(.62, .52, .30), hh=.0075, stars=1.0 * (1 - .6 * up)); F.trace('dawn')
    # the hours: 24 lights standing on the horizon
    r = RC(t); lb = math.radians(limb(t)); n = 24; az = np.radians((np.arange(n) - 11.5) * .80); k = ss(0, 1, (t - 2.55 - np.arange(n) * .040) / .32); hot = np.exp(-((t - 2.72 - np.arange(n) * .040) / .10)**2)
    if t > 2.5:
        for j in range(n):
            big = 1.0 if j % 6 else 1.9; m = 40; e = lb + np.radians(.32 + np.linspace(0, .95 * big, m) * float(k[j])); D = math.sqrt(r * r - 1); P = np.array([0, r, 0]) + D * .9 * np.stack([np.cos(e) * math.sin(az[j]), np.sin(e), np.cos(e) * math.cos(az[j])], 1)
            F.dots(P, D * .00056, np.outer(np.ones(m), [.75, 1.5, 2.6]) * float(k[j] * (.95 + 2.2 * hot[j])))
    x, y, z = F.project(np.array([[0, RC(t), 0]]) + sun * 5, F.cm); return F.finish(float(ss(-.06, .26, t) * (1 - ss(DUR - .42, DUR - .03, t))), 1.6, .46, .20 * float(ss(1.55, 2.0, t)) * (1 - .85 * float(ss(2.0, 3.1, t))), (float(x[0]), float(y[0])))
