"""MONEY, "Struck". A platinum coin: the camera starts right on the engraving, pulls back as the coin turns once round, and one light crosses the face when it stands."""
from kit import *
DUR = 4.4; N = 2048
def _relief():
    from PIL import ImageDraw, ImageFont
    v = np.linspace(-1, 1, N); x, y = np.meshgrid(v, -v); r = np.hypot(x, y); a = np.arctan2(y, x); px = N / 2
    rim = ss(.905, .925, r) * (1 - ss(.985, 1.0, r)); bead = np.zeros_like(r); nb = 120; ab = (a / (2 * np.pi) * nb) % 1 - .5; db = np.hypot((r - .872), ab * 2 * np.pi * .872 / nb); bead = np.sqrt(np.clip(1 - (db / .0155)**2, 0, 1))
    w = np.zeros_like(r)                          # the engraving: families of waved lines, like the paper they print money on
    for q, (r0, r1, fr_, m, am, n) in enumerate([(.605, .835, 0, 18, .030, 5), (.605, .835, np.pi, 18, .030, 5), (.44, .595, 0, 12, .024, 3), (.44, .595, np.pi, 12, .024, 3)]):
        rr = r + am * np.sin(m * a + fr_ + (r - r0) * 9); f_ = (rr - r0) / (r1 - r0) * n; l = np.exp(-(((f_ % 1) - .5) / (n * .0052 / (r1 - r0)))**2); w = np.maximum(w, l * ss(r0, r0 + .012, r) * (1 - ss(r1 - .012, r1, r)))
    ring = np.exp(-((r - .425) / .0065)**2) + np.exp(-((r - .848) / .005)**2)
    f_ = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf', int(N * .335)); I = Image.new('L', (N, N), 0); ImageDraw.Draw(I).text((N / 2, N / 2), '$', font=f_, fill=255, anchor='mm'); g = np.asarray(I, float) / 255
    def fb(z, s): fq = np.fft.fftfreq(N)[:, None]**2 + np.fft.rfftfreq(N)[None]**2; return np.fft.irfft2(np.fft.rfft2(z) * np.exp(-2 * (np.pi * s)**2 * fq), (N, N))
    s = .55 * fb(g, 2.5) + .45 * fb(g, 9); rays = .5 + .5 * np.cos(a * 180); inner = (1 - ss(.40, .418, r)); field = inner * rays * .055 * ss(.06, .2, r) * (1 - np.clip(fb(g, 5) * 1.6, 0, 1))
    return fb(rim * .85 + bead * .55 + w * .42 + ring * .35 + s * 1.0 + field, 1.0)
REL = cached('relief2', _relief)
def ang(t): k = np.clip((t + .15) / 3.35, 0, 1); k = k * k * k * (10 - 15 * k + 6 * k * k); return -1.5 * math.pi * (1 - k) + math.radians(9 - 4.2 * max(0, t - 2.0))
CK = [(-.1, (.16, 1.36, -1.62), (.06, 1.22, 0), 10), (.7, (.34, 1.32, -2.15), (.04, 1.12, 0), 6), (1.6, (.75, 1.35, -4.6), (0, 1.0, 0), 2), (2.7, (.42, 1.42, -7.6), (0, .94, 0), 0), (3.5, (.12, 1.38, -8.0), (0, .92, 0), 0), (4.5, (0, 1.32, -7.6), (0, .92, 0), 0)]
CP, CT, CR = (Spline([k[0] for k in CK], [k[i] for k in CK]) for i in (1, 2, 3))
def cam(t): return look(CP(t), CT(t), math.radians(CR(t)))
def focus(t, c, D):                               # the lens stays on the metal the camera is looking at
    Z = np.array([math.sin(ang(t)), 0, math.cos(ang(t))]); q = ((np.array([0, 1, 0]) - c[0]) @ Z) / ((c[3] @ Z) if abs(c[3] @ Z) > .05 else math.copysign(.05, c[3] @ Z)); return float(np.clip(q if q > 0 else D - .95, D - .95, D + .3))
FOV = Spline([-.1, 1.2, 2.8, 4.5], [40, 38, 36, 36])
def render(t, W, H, spp, sh):
    c = cam(t); D = float(np.linalg.norm(c[0] - [0, 1, 0])); F = Frame(t, W, H, spp, sh, cam, FOV(t), focus(t, c, D), lerp(.011, .0, float(ss(1.6, 2.8, t)))); F.p.nx = N; F.arr(A=REL)
    F.set('coin', a0=ang(t - sh / 2), a1=ang(t + sh / 2), tilt=0.0, cy=1.0, ice=(.13, .52, 1.0), vio=(.42, .08, 1.0), key=1.15 * float(ss(0, .4, t)), strip=lerp(-1.3, 1.5, float(ss(2.75, 4.15, t))) if t > 2.2 else lerp(1.2, -1.3, t / 2.2), rough=.030, relief=4.2, neon=1.0 * float(ss(.1, .9, t)), sx=1.0); F.trace('coin')
    return F.finish(float(ss(-.06, .26, t) * (1 - ss(DUR - .42, DUR - .03, t))), 1.5, .42)
