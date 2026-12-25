"""JARVIS's home screen, the hero (docs/HOME_WAVE_1225.md): the film's last picture goes on living. A seamless loop, every frame traced
twice with the same rings: at rest (top half) and fully lit (bottom half). The page mixes the two, so a voice moves REAL light over the metal.
  python3 jarvis_loop.py sheet out.png t...   |   seg fps spp f0 f1 out.mkv   |   (jarvis_loop.sh does the lot)"""
import subprocess, sys
from kit import *
import jarvis as J
T, W, H, HT, TOP = 10.0, 1080, 1456, 1600, 142       # seconds; the picture; the traced height and where the crop starts (centre at 45 %)
END = 4.25; TAU = 2 * math.pi / T
AMP = [.26, .44, .52, .66, .80, 1.0]; DIR = [1, -1, 1, -1, 1, -1]
def open_(t, i): q = .10 * i; return float(ss5(.1 + q, 3.3 + q, t) * (1 - ss5(7.0 - q, 9.9 - q * .5, t)))       # 0 = locked (the film's last picture), 1 = open; the inner rings follow the outer ones
def mats(t):                                          # open, each ring leans and the lean walks once round the core: a gyroscope, never a jump
    M = []
    for i in range(6): al = math.atan2(J.AX[i][1], J.AX[i][0]) + DIR[i] * TAU * t; M.append(J.axis([0, 0, 1], .05 * (-1)**i * (END + 3 * math.sin(TAU * t))) @ J.axis([math.cos(al), math.sin(al), 0], AMP[i] * open_(t, i)))
    return np.array(M)
def cam(t): return look((.16 * math.sin(TAU * t), .10 * math.sin(TAU * t), -18.1), (0, 0, 0))
FOVH = 2 * math.degrees(math.atan(math.tan(math.radians(20)) * 1080 / 2348))       # the film's width on the phone
FOV = 2 * math.degrees(math.atan(math.tan(math.radians(FOVH) / 2) * HT / W))
g = np.random.default_rng(4); n = 900; A, R, Y, S = g.uniform(0, 6.283, n), 2.0 + g.gamma(2.2, 1.1, n), g.normal(0, 2.6, n), g.uniform(.3, 1, n); K = g.integers(1, 3, n)
def dust(t): a = A + END * .22 * S + .30 * S * math.sin(TAU * t); return np.stack([np.cos(a) * R, Y + .12 * np.sin(K * TAU * t + A * 5), np.sin(a) * R], 1)
def one(t, k, spp, sh, w, h):
    F = Frame(t, w, h, spp, sh, cam, FOV, 18.0, 0.0); lit = lerp(.15, 1.05, k); core = lerp(.30, 1.22, k)
    F.set('gyro', ma=mats(t - sh / 2), mb=mats(t + sh / 2), rr=[2.42, 2.08, 1.78, 1.42, 1.14, .90], lit=[lit] * 6, ice=(.10, .50, 1.0), vio=(.34, .10, 1.0), corep=core * .62, env=.44, sweep=END * 1.9 + 2 * TAU * t, orad=.58, envr=1.42 + .5 * math.sin(TAU * t), loop=T); F.trace('gyro')
    P = dust(t - sh / 2); F.dots(P, .010, np.outer(S / (1 + (P**2).sum(1) * .10), [.8, 1.8, 4.2]) * (.25 + core) * .5, dust(t + sh / 2))
    return F.finish(1.0, 1.6, .34, .04 + .03 * k, (w / 2, h / 2), .10, .004)
def frame(t, spp, sh, s=1.0):
    w, h, y, c = int(W * s), int(HT * s), int(TOP * s), int(H * s); return np.concatenate([one(t, k, spp, sh, w, h)[y:y + c] for k in (0, 1)])
if __name__ == '__main__':
    a = sys.argv[2:]
    if sys.argv[1] == 'sheet': Image.fromarray(np.concatenate([(frame(float(t), 14, .5 / 60, .4) >> 8).astype(np.uint8) for t in a[1:]], 1)).save(a[0])
    else:
        fps, spp, x, y = map(int, a[:4]); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{2*H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', a[4]], stdin=subprocess.PIPE)
        for i in range(x, y): p.stdin.write(frame(i / fps, spp, .5 / fps).tobytes())
        p.stdin.close(); sys.exit(p.wait())
