"""The Agency page's own pictures, from the film's last frame on (street.py).   python3 street_hero.py still|loop|glow <assets folder>
still = hs-agency-street.webp (first picture), loop = hs-agency-street.mp4 (LOOP seconds, first frame = the frame after the last),
glow  = hs-agency-glow.webp: the light each of the other 29 windows adds, cut out of real renders, for 'screen' over the loop
(the picture is stored at 3/4 size; the printed list, [x, y, w, h in the sheet, x, y in the 1080 wide picture] at full size, goes into GLOW in agencybot.js)."""
import json, subprocess, sys
from multiprocessing import Pool
from kit import *
import street as S
CUT = 1666 / 2348                                 # the page's hero shows the top of the film's picture
FPS = 30
def pic(t, W, spp, on=None, rain=True): H = round(W * 2348 / 1080); return S.render(t, W, H, spp, .5 / 60, on, rain)[:round(H * CUT)]
def frame(i): return pic(S.DUR + i / FPS, 1080, 24).tobytes()
def one(i): a = np.zeros(len(S.WINS)); a[0] = 1; a[i] = 1; return i, pic(S.DUR, 1080, 24, a, False)
def add(q):                                       # what window i adds, as the colour that 'screen' needs
    i, a = q; b = BASE; s = np.clip((a.astype(float) - b) / np.maximum(65535.0 - b, 900), 0, 1) * 255
    s = np.stack([blur(s[..., k], .7) for k in range(3)], 2); m = s.max(2); s *= np.clip((m - 2.5) / 5, 0, 1)[..., None]; w = blur((m > 9).astype(float)[::4, ::4], 2) > .06
    y, x = np.nonzero(w); y0, y1, x0, x1 = max(0, y.min() * 4 - 8), min(s.shape[0], y.max() * 4 + 12), max(0, x.min() * 4 - 8), min(1080, x.max() * 4 + 12); s = s[y0:y1, x0:x1]
    h, v = s.shape[:2]; e = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(v, 1e9)); e = np.minimum(e, np.minimum(np.arange(v), np.arange(v)[::-1])[None]); return i, x0, y0, np.uint8(np.clip(s * np.clip(e / 14, 0, 1)[..., None] + .5, 0, 255))
if __name__ == '__main__':
    what, D = sys.argv[1], sys.argv[2]; os.makedirs(D, exist_ok=True)
    if what == 'still':
        a = pic(S.DUR, 1206, 48); Image.fromarray((a >> 8).astype(np.uint8)).save(D + '/hs-agency-street.webp', quality=86, method=6)
    if what == 'loop':
        n = int(S.LOOP * FPS); H = round(2348 * CUT); M = sys.argv[3] + '/street_loop.mkv'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'1080x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', M], stdin=subprocess.PIPE)
        with Pool(4) as P:
            for b in P.imap(frame, range(n), 2): p.stdin.write(b)
        p.stdin.close(); p.wait()
        X = '-c:v libx264 -preset slow -profile:v high -pix_fmt yuv420p -b:v 3250k -maxrate 7M -bufsize 7M -g 240 -bf 2 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an'.split()
        for k in ('1', '2'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', M, *X, '-pass', k, '-passlogfile', M + '.p', *(['-f', 'null', '/dev/null'] if k == '1' else ['-movflags', '+faststart', D + '/hs-agency-street.mp4'])], check=True)
    if what == 'glow':
        z = np.zeros(len(S.WINS)); z[0] = 1; BASE = pic(S.DUR, 1080, 24, z, False).astype(float)
        with Pool(4) as P: r = P.map(one, range(1, len(S.WINS)), 1)
        r = [add(q) for q in r]; W = 1080; x = y = h = 0; at = []                # shelves, tallest first
        for q in sorted(r, key=lambda q: -q[3].shape[0]):
            a = q[3]
            if x + a.shape[1] > W: x, y, h = 0, y + h + 2, 0
            at.append((q, x, y)); x += a.shape[1] + 2; h = max(h, a.shape[0])
        A = np.zeros((y + h, W, 3), np.uint8); J = {}
        for q, x, y in at: a = q[3]; A[y:y + a.shape[0], x:x + a.shape[1]] = a; J[q[0]] = [x, y, a.shape[1], a.shape[0], int(q[1]), int(q[2])]
        Image.fromarray(A).resize((W * 3 // 4, A.shape[0] * 3 // 4), Image.LANCZOS).save(D + '/hs-agency-glow.webp', quality=84, method=6)
        print(A.shape, json.dumps([J[i] for i in sorted(J)]).replace(' ', ''))
