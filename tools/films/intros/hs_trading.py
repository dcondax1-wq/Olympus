"""The Trading home screen's hero (docs/HOME_WAVE_1225.md, lane h-trading): the film's LAST picture without its baked-in path, so the page can
draw NQ's real last session on it. Same field, same camera (trading.cam at CT), three layers cut to the hero:
  base   the dark glass, one cold strip of light gliding over it (loops: first frame = last frame)
  gaps   the same field with light in every gap (the page shows it only round the real line: a mask, tools/web_public/renaissance/trading-hero.js)
python3 hs_trading.py still OUT  |  loop OUT.mkv fps spp f0 f1      (bash hs_trading.sh makes the files)"""
import subprocess, sys
from trading import *
from kit import *
W, H, Y0, CH, CT, LOOP = 1206, 2622, 270, 1860, 4.0, 8.0          # a 402 x 874 phone at 3x; the hero = rows Y0 .. Y0 + CH
C0 = cam(CT)
def field(t, spp, gaps=0.0, w=W, h=H, grain=.006):
    u = 2 * math.pi * t / LOOP
    swell = .10 * np.sin(gx * .085 + gz * .060 - u) + .06 * np.sin(gx * -.05 + gz * .11 - 2 * u + 1.3)      # the glass breathes, whole turns per loop
    height = .55 + .16 * N1 + .22 * JIT + swell
    F = Frame(t, w, h, spp, 1e-4, lambda _: C0, 57, float(np.linalg.norm(C0[0])), 0.0)
    F.p.nx, F.p.nz = NX, NZ; z = np.zeros(gx.shape); F.arr(A=height, B=z, D=z + gaps)
    k = (t / LOOP) % 1; env = 0.0 if gaps else .12 + .34 * float(np.sin(math.pi * k)**2)
    F.set('pins', cell=float(height.max()) + .02, haze=np.array([.00006, .00015, .00055]) * (not gaps), dens=.0030, ice=(.05, .40, 1.0), vio=(.26, .16, 1.0), head=np.array([0, 50., 400.]), headp=0.0, env=env, floorl=0.0 if gaps else .05, swp=lerp(-1.0, .55, k))
    F.trace('pins'); return F.finish(1.0, 1.6, .30 if gaps else .46, grain=0.0 if gaps else grain, vig=0.0 if gaps else .32)
def cut(a, y=Y0, ch=CH):                                              # the far edge of the field melts away under the price
    a = a[y:y + ch].astype(np.float32); return (a * ss(.13, .40, np.arange(ch) / ch)[:, None, None]).astype(np.uint16)
if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for n, g in (('base', 0), ('gaps', 3.0)): Image.fromarray((cut(field(0.0, 48, g)) >> 8).astype(np.uint8)).save(f'{sys.argv[2]}/hs-trading-{n}.png')
        import json; p, r, u, f_ = C0; print(json.dumps(dict(p=list(map(float, p)), r=list(map(float, r)), u=list(map(float, u)), f=list(map(float, f_)), focal=H / 3 / 2 / math.tan(math.radians(28.5)), cy=(H / 2 - Y0) / 3)))
    elif sys.argv[1] == 'sheet':
        ims = [cut(field(t, 6)) for t in np.linspace(0, LOOP, 9)[:8]]; Image.fromarray((np.concatenate([i[::3, ::3] for i in ims], 1) >> 8).astype(np.uint8)).save(sys.argv[2])
    else:
        fps, spp, a, b = map(int, sys.argv[3:7]); w2, h2 = 1080, 2348; y = round(Y0 * w2 / W); ch = round(CH * w2 / W) // 2 * 2
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{w2}x{ch}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '6', '-threads', '1', sys.argv[2]], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(cut(field(i / fps, spp, w=w2, h=h2), y, ch).tobytes())
        p.stdin.close(); sys.exit(p.wait())
