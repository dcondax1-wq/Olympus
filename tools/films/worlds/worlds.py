"""WORLDS: the last picture of each intro film, kept alive for ever (Home version B, renaissance/home-b.html).
Every function takes f = 0..1 (one trip round the loop) and only uses things that come back to where they were: whole turns, sines, or a
light that enters and leaves the frame. So the last frame runs into the first one and there is no seam to hide.
  worlds.py <name> sheet W H spp out.png f...        a contact sheet
  worlds.py <name> seg W H N spp f0 f1 out.mkv       frames f0..f1-1 of an N-frame loop (loop.sh runs it in 4 pieces)
  worlds.py <name> still W H spp out.png             frame 0, extra clean
The summit needs the pink version of the opening film's renderer: ASCENT=<folder of night-1225-film tools/films/ascent, after setup.sh>."""
import importlib, math, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); L = 8.0; TAU = 2 * math.pi
def S(f, n=1, ph=0.0): return math.sin(TAU * n * f + ph)
def intro(n): sys.path.insert(0, os.path.join(HERE, '..', 'intros')); return importlib.import_module(n)
def still_cam(c): return lambda _t: c
GRAIN = .005

def trading(f, W, H, spp, sh):
    m = intro('trading'); T = 4.0; p, t0 = np.array([12.0 - 2.4, 135.0, -112.0]), np.array([0, 0, -3.0]); c = lambda q: m.look(p + [1.6 * S(q), 0, 0], t0 + [.25 * S(q), 0, 0]); hs = sh / L
    F = m.Frame(T, W, H, spp, sh, lambda t: c(f + (t - T) / L), 57, 175.0); F.seed = int(f * 9973) + 1
    since = (1 - m.ALONG) * (m.NB - 1); on = m.ss(-1.2, .8, since); rise = m.ss(-7, 5, since); rise = rise + .10 * np.sin(np.clip((since - 5) / 9, 0, 1) * math.pi)
    height = .55 + .16 * m.N1 + .22 * m.JIT + rise * (1.95 * np.exp(-(m.DIST / 2.1)**2) + .55 * np.exp(-(m.DIST / 7.5)**2)); lit = np.exp(-(m.DIST / .62)**2) * on; fresh = np.exp(-np.clip(since, 0, 99) / 7)
    sweep = np.exp(-((m.ALONG - m.lerp(-.22, 1.22, min(1, f / .74))) / .055)**2); beat = .5 - .5 * math.cos(TAU * 2 * f)                   # one glint runs the session, then rests; the last bar breathes twice
    under = (m.gz < np.interp(m.gx, m._fx, m._fz)) & (np.abs(m.gx) < m.NB / 2); fill = m.blur(under * np.exp(-m.DIST / 26.0) * on, 1.0)
    B = lit * (.20 + .75 * fresh * (.8 + .5 * beat) + 1.1 * sweep) * 3.0; D = m.blur(B, 2.4) * 3.4 + fill * (1 + 1.2 * sweep)
    F.p.nx, F.p.nz = m.NX, m.NZ; F.arr(A=height, B=B, D=D)
    F.set('pins', cell=float(height.max()) + .02, haze=np.array([.00012, .00030, .0011]) * .5, dens=.0030, ice=(.05, .40, 1.0), vio=(.26, .16, 1.0), head=m.head(4.0), headp=0.0, env=.10, floorl=.03, swp=.45 + .08 * S(f))
    F.trace('pins'); return F.finish(1.0, 1.6, .46, grain=GRAIN)

def data(f, W, H, spp, sh):
    m = intro('data'); T = 4.0; hs = sh / L / 2; cp, ct = m.CP(T), m.CT(T); c = lambda q: m.look(cp + [.9 * S(q), .16 * S(q, 1, 1.2), 0], ct + [.15 * S(q), 0, 0])
    def pos(q): P = m.TG.copy(); w = m.row * .16; P[:, 1] = P[:, 1] * (1 + .055 * np.sin(TAU * q + w) * 1.0) + .018 * np.sin(TAU * 2 * q + w * 1.7 + m.u * 19); return P
    P0, P1 = pos(f - hs), pos(f + hs); F = m.Frame(T, W, H, spp, sh, lambda t: c(f + (t - T) / L), m.FOV(T), 16.0, .040); F.seed = int(f * 9973) + 1; k0 = c(f)[0]
    hz = m.TG[:, 1] / 3.7; col = m.lerp(m.VIO * .55 + m.ICE * .25, m.ICE * 1.1 + .12, m.ss(.10, .62, hz)[:, None]) + (m.ss(.55, 1.05, hz)**2)[:, None] * np.array([.9, 1.0, 1.1]); z = m.TG[:, 2]
    sw = np.exp(-((z - m.lerp(-m.WZ * .66, m.WZ * .68, min(1, f / .8))) / 1.3)**2); d = np.linalg.norm(P0 - k0, axis=1); fog = np.exp(-(d / 30.)**2)
    e = m.LU**2 * .84 * fog * (1 + 2.0 * sw) * m.ss(.5, 2.2, d) * (.55 + .75 * m.ss(.03, .5, hz)); far = np.maximum(1, d / 13.)**.5
    F.dots(P0, m.SZ * .95 * far, col * (e * 3.0 / far)[:, None], P1, steps=24); return F.finish(1.0, 1.6, .27, grain=GRAIN)

def jarvis(f, W, H, spp, sh):
    m = intro('jarvis'); T = 3.9; c = lambda q: m.look(np.array([.32 * S(q), .10 * S(q, 1, 1.57), -15.8]), np.array([0, -1.12, 0]))         # the core sits a little above the middle: the words go under it
    F = m.Frame(T, W, H, spp, sh, lambda t: c(f + (t - T) / L), 40, 15.5); F.seed = int(f * 9973) + 1; F.p.time = T + 1.7 * S(f); wake = 1.0; core = 1.12 + .10 * S(f, 2)
    def mats(q): return np.array([m.axis([0, 1, 0] if i % 2 else [1, 0, 0], .05 * S(q, 1, i * 1.05)) for i in range(6)])
    F.set('gyro', ma=mats(f - sh / L / 2), mb=mats(f + sh / L / 2), rr=[2.42, 2.08, 1.78, 1.42, 1.14, .90], lit=[.57 + .10 * S(f, 1, i * 1.05) for i in range(6)], ice=(.10, .50, 1.0), vio=(.34, .10, 1.0), corep=core * .62, env=.85 * .42, sweep=TAU * f, orad=.58, envr=1.2 + .22 * S(f)); F.trace('gyro')
    n = 900; q = np.random.default_rng(4); A, R, Y, Z = q.uniform(0, 6.283, n), 2.0 + q.gamma(2.2, 1.1, n), q.normal(0, 2.6, n), q.uniform(.3, 1, n)
    def pos(g): return np.stack([np.cos(A + .16 * Z * np.sin(TAU * g + A)) * R, Y + .22 * np.sin(TAU * g + A * 5), np.sin(A + .16 * Z * np.sin(TAU * g + A)) * R], 1)
    P = pos(f - sh / L / 2); F.dots(P, .010, np.outer(Z / (1 + (P**2).sum(1) * .10) * (.8 + .4 * np.sin(TAU * f + A * 9)), [.8, 1.8, 4.2]) * (.25 + core) * .55, pos(f + sh / L / 2))
    x, y, z = F.project(np.zeros((1, 3)), F.cm); return F.finish(1.0, 1.6, .34, .07, (float(x[0]), float(y[0])), grain=GRAIN)

def planner(f, W, H, spp, sh):
    m = intro('planner'); T = 4.1; a = m.cam(T); c = lambda q: m.look(a[0], a[0] + a[3] + a[1] * 0.0); F = m.Frame(T, W, H, spp, sh, lambda t: c(f + (t - T) / L), m.FOV(T), 1.0, 0.0); F.seed = int(f * 9973) + 1
    se = math.radians(m.limb(T) + m.SUN(T) + .10 * S(f)); sun = np.array([0, math.sin(se), math.cos(se)]); F.p.nx = m.NOISE.shape[0]; F.arr(A=m.NOISE)
    F.set('dawn', sun=sun, sunp=1.35 * (1 + .05 * S(f, 2)), rot=.62 + .030 * T + .010 * S(f), city=1.0, scat=(.20, .42, 1.0), ext=(.62, .52, .30), hh=.0075, stars=.4); F.trace('dawn')
    r = m.RC(T); lb = math.radians(m.limb(T)); n = 24; az = np.radians((np.arange(n) - 11.5) * .80); D = math.sqrt(r * r - 1)
    for j in range(n):                                                                                                                       # one soft light walks through the day, hour by hour
        big = 1.0 if j % 6 else 1.9; e = lb + np.radians(.32 + np.linspace(0, .95 * big, 40)); hot = math.exp(-((j - m.lerp(-4, 28, min(1, f / .85))) / 1.4)**2)
        P = np.array([0, r, 0]) + D * .9 * np.stack([np.cos(e) * math.sin(az[j]), np.sin(e), np.cos(e) * math.cos(az[j])], 1); F.dots(P, D * .00056, np.outer(np.ones(40), [.75, 1.5, 2.6]) * (.95 + 1.5 * hot))
    x, y, z = F.project(np.array([[0, r, 0]]) + sun * 5, F.cm); return F.finish(1.0, 1.6, .46, .03, (float(x[0]), float(y[0])), grain=GRAIN)

def money(f, W, H, spp, sh):
    m = intro('money'); T = 4.0; c = lambda q: m.look(np.array([.16 * S(q), 1.34, -7.85]), np.array([0, .56, 0]))                            # the coin sits a little above the middle: the words go under it
    k = c(f); ang = lambda q: math.radians(1.0 + 5.0 * S(q, 1, .6)); F = m.Frame(T, W, H, spp, sh, lambda t: c(f + (t - T) / L), 36, float(np.linalg.norm(k[0] - [0, 1, 0]))); F.seed = int(f * 9973) + 1; F.p.nx = m.N; F.arr(A=m.REL); F.p.time = T + .8 * S(f)
    F.set('coin', a0=ang(f - sh / L / 2), a1=ang(f + sh / L / 2), tilt=0.0, cy=1.0, ice=(.13, .52, 1.0), vio=(.42, .08, 1.0), key=1.15, strip=m.lerp(-1.7, 1.7, min(1, f / .78)), rough=.030, relief=4.2, neon=1.0, sx=1.0); F.trace('coin'); return F.finish(1.0, 1.5, .42, grain=GRAIN)

def agency(f, W, H, spp, sh):                     # the street of ../intros/street.py (h-agency lane); its rain already comes round every LOOP seconds
    sys.path.insert(0, os.environ.get('STREET') or os.path.join(HERE, '..', 'intros')); m = importlib.import_module('street'); return m.render(m.DUR + f * m.LOOP, W, H, spp, sh)

_A = {}
def _ascent():
    if not _A:                                    # the film's own summit code; only the clock inside it is replaced by one that comes round
        d = os.environ['ASCENT']; sys.path.insert(0, d); s = open(os.path.join(d, 'film.py')).read()
        def sub(a, b):
            nonlocal s
            assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
        sub('(t * v * 2.0 + i * 2) % (2 * math.pi)', '((1 if v > 0 else -1) * TURN[0] * 2 * math.pi * 2 + 1.35 + i * 2) % (2 * math.pi)')
        sub("w.nt, w.ntn = d['n'].ctypes.data, 1024; w.time = t", "w.nt, w.ntn = d['n'].ctypes.data, 1024; w.time = t + 1.9 * math.sin(2 * math.pi * TURN[0])")
        sub("def pos(tt): q = (Y + 2.5 + tt * .55 * F) % 9 - 2.5; return core + np.stack([np.cos(A + tt * .35 * F) * Rr, q - 1.0, np.sin(A + tt * .35 * F) * Rr], 1)",
            "def pos(tt): g = (A * 7.7 + TURN[0] + (tt - t) / 8) % 1; q = Y - 2.2 * F + 4.4 * F * g; return core + np.stack([np.cos(A + 2.4 * g * F) * Rr, q - 1.0, np.sin(A + 2.4 * g * F) * Rr], 1)")
        sub("np.outer(F * ss(.1, 1.2, u) *", "np.outer(1.5 * np.sin(np.pi * ((A * 7.7 + TURN[0]) % 1)) * F * ss(.1, 1.2, u) *")
        sub("def drift(tt): a = (ph + tt * .26 * sp_) % 1;", "def drift(tt): a = (ph + 2 * (TURN[0] + (tt - t) / 8)) % 1; tt = a * 4;")
        import types; F = types.ModuleType('film'); F.__file__ = os.path.join(d, 'film.py'); F.TURN = [0.0]; sys.modules['film'] = F; exec(compile(s, F.__file__, 'exec'), F.__dict__); _A['F'] = F; _A['L'] = importlib.import_module('looks')
        F.title = lambda t, W, H: np.zeros((H, W, 4), np.float32)
        c0 = F.cam_mount; tc = F.T_OUT + 4.35
        def cam(t):                               # the film's last camera, breathing: a few centimetres left and right
            p, r, u, fw = c0(tc); top = F.mount_data()['core' if False else 'top']; f = F.TURN[0] + (t - tc) / 8; return F.look(p + r * .16 * math.sin(2 * math.pi * f), p + fw * 17.6, 0)
        F.cam_mount = cam; F.fade_ = lambda t: 1.0; _A['t'] = tc
    return _A['F'], _A['L'], _A['t']
def today(f, W, H, spp, sh):
    F, K, t = _ascent(); F.TURN[0] = f; lg = F.render(t, W, H, spp, sh, log=True); return K.grade(lg, 'synth', t)

if __name__ == '__main__':
    fn = globals()[sys.argv[1]]; k = sys.argv[2]; a = sys.argv[3:]
    if k == 'sheet':
        import time
        W, H, spp = map(int, a[:3]); I = []
        for x in a[4:]: q = time.time(); I.append(Image.fromarray((fn(float(x), W, H, spp, .5 / 30) >> 8).astype(np.uint8))); print(sys.argv[1], x, round(time.time() - q, 2), 's', flush=True)
        o = Image.new('RGB', (W * len(I), H)); [o.paste(m, (i * W, 0)) for i, m in enumerate(I)]; o.save(a[3])
    elif k == 'still': W, H, spp = map(int, a[:3]); o = fn(0.0, W, H, spp, 1e-4); Image.fromarray(np.clip(o / 257 + np.random.default_rng(1).uniform(0, 1, o.shape), 0, 255).astype(np.uint8)).save(a[3])
    else:
        W, H, N, spp, x, y = map(int, a[:6]); fps = N / L
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', a[6]], stdin=subprocess.PIPE)
        for i in range(x, y): p.stdin.write(fn(i / N, W, H, spp, .5 / fps).tobytes())
        p.stdin.close(); sys.exit(p.wait())
