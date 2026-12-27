"""The Agency page's hero on a tablet or a computer: the same street (street.py), seen by a wide camera and lit a little brighter, because
a computer screen sits in a bright room.   python3 street_wide.py test|still|loop|glow <assets folder> [work folder]
The phone's pictures (street_hero.py) are not touched. HOMES = windows upstairs that are always lit; the 30 windows of street.WINS stay
dark until he decides on a lead, as on the phone. Pictures: hs-agency-wide.webp / .mp4 / hs-agency-wide-glow.webp (W0 x H0)."""
import json, subprocess, sys
from multiprocessing import Pool
from kit import *
import street as S
W0, H0, FPS = 1920, 1000, 30
CP, CT, FV = np.array([.9, 5.6, -7.5]), np.array([-5.6, 1.9, 24.0]), 36.0
def _near():                                      # two more buildings a side, nearer than the phone's camera ever stood: they close the picture at its edges
    out = []
    for s, z, w, fl, r in ((-1, 9.7, 3.0, 2, .31), (-1, 3.4, 3.2, 1, .77), (1, 15.6, 3.1, 1, .55), (1, 8.9, 3.3, 2, .13)):
        th = math.atan(S.slope(z)); ex, ez = S.mid(z) + s * math.cos(th) * (S.HALF + 2.6), z - s * math.sin(th) * (S.HALF + 2.6); q = th - s * S.TWIST * .5; nx, nz = -s * math.cos(q), s * math.sin(q)
        out.append([ex - nx * 4, S.HILL * z * z, ez - nz * 4, nz, -nx, w, 4.6 + 2.75 * fl + .5, 4.0, 0, r, 0, 1.0, *[0] * 6])
    return np.array(out)
SHOPS = np.concatenate([S.SHOPS, _near()])
HOMES = [(i, k) for i in range(len(SHOPS)) for k in range(6) if (i, k) not in S.WINS and np.random.default_rng(i * 6 + k + 5).random() < .30]
HOMES += [(S.N + 3, 4), (S.N + 3, 3), (S.N + 2, 1), (S.N, 1), (S.N, 2)]; OPEN = {S.N + 3: .8}                     # one shop near the camera never closes
WINS = [(S.N + 3, 1) if q == (0, 2) else q for q in S.WINS]      # that one stands behind a building from here
WARM = np.array([1.0, .33, .27])
def cam(t): return look(CP, CT)
def render(t, W, spp, on=None, rain=True):
    H = round(W * H0 / W0); A = SHOPS.copy(); sh = .5 / 60
    for i, k in HOMES: A[i, 12 + k] = .55 + .45 * np.random.default_rng(i * 9 + k).random()
    for i, v in OPEN.items(): A[i, 8] = v
    if on is not None:
        for (i, k), v in zip(WINS, on): A[i, 8 if k < 0 else 12 + k] = v
    F = Frame(t, W, H, spp, sh, cam, FV, 34.0, .012); D = [[*p[:3], 0, 0, 13.0, *S.ICE, .012] for p in S.LAMPS]
    for s in A:
        if s[8] > .002: nx, nz = -s[4], s[3]; D.append([s[0] + nx * (s[7] + .1), s[1] + 1.9, s[2] + nz * (s[7] + .1), nx, nz, 7.5 * s[8] * s[5] / 2.8, *WARM, .0007])
    F.p.nx, F.p.nz = len(A), len(S.LAMPS); F.arr(A=A, B=S.LAMPS, D=np.array(D)); K = dict(KW); ph = ((t - S.DUR) / S.LOOP) % 1.0
    F.set('street', **{k: (v(ph) if callable(v) else v) for k, v in K.items()}); F.trace('street')
    if rain: S.drizzle(F, t, sh)
    return F.finish(1.0, 1.9, .5, vig=.18)
KW = dict(ice=(.30, .55, 1.0), warm=WARM, haze=np.array([.0022, .0062, .0200]), dens=.0125, amb=.050, moon=.110, hill=S.HILL, bend=S.B1, bend2=S.B2, half=S.HALF, nl=len(S.LAMPS), glass=1.6,
          lamp=4.4, mist=.085, up=2.0, cone=5.0, streak=7.0, wet=.20, cap=5.0, phase=lambda p: p)
def png(a): return Image.fromarray((a >> 8).astype(np.uint8))
def add(q, b):                                    # what window i adds, as the colour 'screen' needs, cut to where it can be seen
    i, a = q; s = np.clip((a.astype(float) - b) / np.maximum(65535.0 - b, 900), 0, 1) * 255; s = np.stack([blur(s[..., k], .8) for k in range(3)], 2)
    s *= np.clip((s.max(2) - 2.5) / 5, 0, 1)[..., None]; w = blur((s.max(2) > 9).astype(float)[::4, ::4], 2) > .06; y, x = np.nonzero(w)
    if not len(y): return i, 0, 0, np.zeros((4, 4, 3), np.uint8)                  # behind another building from here
    y0, y1, x0, x1 = max(0, int(y.min()) * 4 - 8), min(s.shape[0], int(y.max()) * 4 + 12), max(0, int(x.min()) * 4 - 8), min(s.shape[1], int(x.max()) * 4 + 12); s = s[y0:y1, x0:x1]; h, v = s.shape[:2]
    e = np.minimum(np.minimum(np.arange(h), np.arange(h)[::-1])[:, None], np.minimum(np.arange(v), np.arange(v)[::-1])[None]); return i, x0, y0, np.uint8(np.clip(s * np.clip(e / 14, 0, 1)[..., None] + .5, 0, 255))
def frame(i): return render(S.DUR + i / FPS, VW, 14).tobytes()
def one(i): a = np.zeros(len(S.WINS)); a[i] = 1; return i, render(S.DUR, VW, 24, a, False)
VW = 1600; VH = round(VW * H0 / W0) // 2 * 2
if __name__ == '__main__':
    what, D = sys.argv[1], sys.argv[2]; os.makedirs(D, exist_ok=True)
    if what == 'test':
        png(render(S.DUR, 1200, 12)).save(D + '/w0.png'); png(render(S.DUR, 1200, 12, np.ones(len(S.WINS)))).save(D + '/w1.png')
    if what == 'still': png(render(S.DUR, 2400, 40)).save(D + '/hs-agency-wide.webp', quality=84, method=6)
    if what == 'loop':
        M = sys.argv[3] + '/wide.mkv'; h = round(VW * H0 / W0)
        p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb48le -s {VW}x{h} -r {FPS} -i - -vf crop={VW}:{VH}:0:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le -c:v libx264 -profile:v high10 -preset veryfast -crf 8 {M}'.split(), stdin=subprocess.PIPE)
        with Pool(4) as P:
            for b in P.imap(frame, range(int(S.LOOP * FPS)), 2): p.stdin.write(b)
        p.stdin.close(); p.wait()
        subprocess.run(f'ffmpeg -v error -y -i {M} -c:v libx264 -preset slow -profile:v high -pix_fmt yuv420p -crf 25 -maxrate 6M -bufsize 8M -g 240 -bf 2 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart {D}/hs-agency-wide.mp4'.split(), check=True)
    if what == 'glow':                            # the same cut as street_hero.py, on the wide picture (VW wide), kept at 3/4 size
        import street_hero as G
        G.BASE = render(S.DUR, VW, 24, np.zeros(len(S.WINS)), False).astype(float)
        with Pool(4) as P: r = P.map(one, range(len(S.WINS)), 1)
        J, at, x, y, h, Wd = {}, [], 0, 0, 0, VW + 8
        for q in sorted((add(q, G.BASE) for q in r), key=lambda q: -q[3].shape[0]):
            a = q[3]
            if x + a.shape[1] > Wd: x, y, h = 0, y + h + 4, 0
            at.append((q, x, y)); x += (a.shape[1] + 7) // 4 * 4; h = max(h, (a.shape[0] + 3) // 4 * 4)
        A = np.zeros((y + h, Wd, 3), np.uint8)
        for q, x, y in at: a = q[3]; A[y:y + a.shape[0], x:x + a.shape[1]] = a; J[q[0]] = [x, y, a.shape[1], a.shape[0], q[1], q[2]]
        Image.fromarray(A).resize((Wd * 3 // 4, A.shape[0] * 3 // 4), Image.LANCZOS).save(D + '/hs-agency-wide-glow.webp', quality=82, method=6)
        print(A.shape, json.dumps([J[i] for i in sorted(J)]).replace(' ', ''))
