"""THE PLANNER'S HOME SCREEN HERO: a whole day over the edge of planner.py's planet, one picture every 7.5 minutes (193, midnight to midnight).
The sun stands on the mark of its hour: under the edge at night, just over it by day. At noon it is the film's last picture. Same planet, same
camera; the hour marks are NOT in it (renaissance/wcdawn.js draws them live, with his blocks).
    python3 dawnday.py sheet W spp out.png 0 6 7 12 18 ...     (hours)
    python3 dawnday.py frames W spp folder [a b]               (16-bit png each)"""
import os, sys, planner as PL
from kit import *
T0 = 4.18                                                      # the film's last full picture, before it fades
RADIUS, PITCH, FOV = PL.RC(T0), PL.EL(T0), PL.FOV(T0)
STEP = .80                                                     # degrees between two hours, as in the film
PIC_W, PIC_H, EDGE_UP = 402, 660, 112                          # the picture in phone points, and how far the planet's edge stands above its foot
if os.environ.get('WIDE'): PIC_H, EDGE_UP = 300, 84            # big screens (planner-wide.css): the same lens across the whole width, less sky, less ground
LIMB = -math.degrees(math.acos(1 / RADIUS))
TANX = math.tan(math.radians(FOV) / 2) * 1080 / 2348
EDGE_V = math.tan(math.radians(LIMB - PITCH))                  # the edge over the film's centre line
def high(h):
    """degrees of the sun over the edge at hour h: up 6:40, highest 13:00 (the film's own height), down 19:20, deep night at 1:00"""
    x = (math.cos((h - 13) / 24 * 2 * math.pi) - C0) / (1 - C0); return 3.55 * x if x > 0 else -13.0 * (1 - math.exp(1.25 * x))
C0 = math.cos((19 + 1 / 3 - 13) / 24 * 2 * math.pi)
def az(h): return math.radians((h - 11.5) * STEP)
def cam(t):
    p = np.array([0, RADIUS, 0]); e = math.radians(PITCH); return look(p, p + np.array([0, math.sin(e), math.cos(e)]))
def render(h, W, spp):
    H = int(round(W * PIC_H / PIC_W / 2)) * 2; F = Frame(h, W, H, spp, 0, cam, FOV, 1.0, seed=1); F.seed = 7       # one seed: the grain must not crawl from hour to hour
    F.p.tanx, F.p.tany = TANX, TANX * H / W; k = EDGE_V + TANX * (PIC_H - 2 * EDGE_UP) / PIC_W                   # shift the lens, do not tilt it: the film's own perspective
    for a in (F.p.f0, F.p.f1):
        u = F.c0[2]
        for i in range(3): a[i] += float(u[i] * k)
    s, a = math.radians(LIMB + high(h)), az(h); sun = np.array([math.cos(s) * math.sin(a), math.sin(s), math.cos(s) * math.cos(a)]); up = float(ss(-1.5, 1.5, high(h)))
    F.p.nx = PL.NOISE.shape[0]; F.arr(A=PL.NOISE); F.set('dawn', sun=sun, sunp=1.35, rot=.62 + .030 * T0 + .012 * (h - 12), city=1.0, scat=(.20, .42, 1.0), ext=(.62, .52, .30), hh=.0075, stars=1.0 - .6 * up); F.trace('dawn')
    d = sun; p, r, u, fw = F.cm; z = d @ fw; x = (d @ r / z / TANX * .5 + .5) * W; y = (.5 - (d @ u / z - k) / F.p.tany * .5) * H
    return F.finish(1.0, 1.22, .42, .03 * up, (float(x), float(y)), vig=0.0, grain=.004)
if __name__ == '__main__':
    W, spp = int(sys.argv[2]), int(sys.argv[3])
    if sys.argv[1] == 'sheet':
        ims = [Image.fromarray((render(float(h), W, spp) >> 8).astype(np.uint8)) for h in sys.argv[5:]]; S = Image.new('RGB', (W * len(ims), ims[0].height))
        for i, m in enumerate(ims): S.paste(m, (i * W, 0))
        S.save(sys.argv[4])
    else:
        import subprocess, time
        a, b = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 193)
        for i in range(a, b):
            q = time.time(); m = render(i / 8, W, spp); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{m.shape[0]}', '-i', '-', f'{sys.argv[4]}/{i:03d}.png'], input=m.tobytes(), check=True); print(i, round(time.time() - q, 1), 's', flush=True)
