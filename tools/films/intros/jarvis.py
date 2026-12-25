"""JARVIS, "Alignment". Six machined rings turn on their own axes round a sleeping core; one after another they lock, and the eye opens."""
from kit import *
DUR = 4.5
g = np.random.default_rng(12)
AX = [unit(v) for v in ([.25, 1, 0], [1, .30, 0], [.6, -1, 0], [-1, .55, 0], [.15, 1, 0], [1, -.2, 0])]; AMP = [2.6, -3.5, 3.9, -4.6, 5.3, -6.1]; LOCK = [2.05, 2.25, 2.45, 2.65, 2.85, 3.05]; ROLL = [.5, -.8, 1.1, -.9, 1.6, -2.0]
def axis(a, th): x, y, z = a; c, s = math.cos(th), math.sin(th); C1 = 1 - c; return np.array([[c + x * x * C1, x * y * C1 - z * s, x * z * C1 + y * s], [y * x * C1 + z * s, c + y * y * C1, y * z * C1 - x * s], [z * x * C1 - y * s, z * y * C1 + x * s, c + z * z * C1]])
def mats(t):
    M = []
    for i in range(6): q = max(0.0, 1 - max(t, -1) / LOCK[i]); M.append(axis([0, 0, 1], ROLL[i] * q**1.6 + .05 * (-1)**i * t) @ axis(AX[i], AMP[i] * q**2.3))
    return np.array(M)
CK = [(-.1, (2.9, .9, -4.0), (.9, .2, 0), 12), (.8, (2.7, 1.2, -5.6), (.35, .15, 0), 7), (1.8, (1.7, 1.0, -9.4), (.05, .05, 0), 2), (2.9, (.45, .3, -14.6), (0, 0, 0), 0), (3.7, (.05, .05, -15.9), (0, 0, 0), 0), (4.6, (0, 0, -15.2), (0, 0, 0), 0)]
CP, CT, CR = (Spline([k[0] for k in CK], [k[i] for k in CK]) for i in (1, 2, 3))
def cam(t): return look(CP(t), CT(t), math.radians(CR(t)))
FOV = Spline([-.1, 1.4, 3, 4.6], [48, 44, 40, 40])
def render(t, W, H, spp, sh):
    c = cam(t); D = float(np.linalg.norm(c[0])); F = Frame(t, W, H, spp, sh, cam, FOV(t), max(1.5, D - lerp(1.6, .3, float(ss(.3, 2.5, t)))), lerp(.045, .0, float(ss(1.5, 3.0, t))))
    wake = float(ss5(2.55, 3.45, t)); lock = np.array([math.exp(-max(0, t - l) * 3.2) * (t > l - .06) * float(ss(l - .06, l + .04, t)) for l in LOCK]); lit = [.05 + .10 * float(ss(.2, 1.2, t)) + .42 * float(ss(l - .12, l + .35, t)) + .55 * k for l, k in zip(LOCK, lock)]
    core = .10 + .22 * float(ss(.1, 1.0, t)) + .80 * wake + .30 * math.exp(-((t - 3.2) / .22)**2)
    F.set('gyro', ma=mats(t - sh / 2), mb=mats(t + sh / 2), rr=[2.42, 2.08, 1.78, 1.42, 1.14, .90], lit=lit, ice=(.10, .50, 1.0), vio=(.34, .10, 1.0), corep=core * .62, env=.85 * float(ss(0, .5, t)) * lerp(1, .42, float(ss(1.9, 3.0, t))), sweep=t * 1.9, orad=.58, envr=-.7 + .50 * t); F.trace('gyro')
    n = 900; q = np.random.default_rng(4); A, R, Y, S = q.uniform(0, 6.283, n), 2.0 + q.gamma(2.2, 1.1, n), q.normal(0, 2.6, n), q.uniform(.3, 1, n)
    def pos(tt): return np.stack([np.cos(A + tt * .22 * S) * R, Y + .15 * np.sin(tt * S + A * 5), np.sin(A + tt * .22 * S) * R], 1)
    P = pos(t - sh / 2); F.dots(P, .010, np.outer(S / (1 + (P**2).sum(1) * .10), [.8, 1.8, 4.2]) * (.25 + core) * .55, pos(t + sh / 2))
    x, y, z = F.project(np.zeros((1, 3)), F.cm); return F.finish(float(ss(-.06, .26, t) * (1 - ss(DUR - .42, DUR - .03, t))), 1.6, .34, .04 + .03 * wake, (float(x[0]), float(y[0])))
