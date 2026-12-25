"""PERSONAL, "The week". Seven glass columns on black water, today the nearest. A wave of light runs through them, one day after the
other, and the camera steps back until the whole week stands there. No fade at the end: the last picture IS the top of the page.
Page picture (hs-personal-*): layer('base') = the glass with its pilot lights, layer('lit') = only the light of seven full days."""
from kit import *
DUR = 4.5; N = 7
F0, HOR = 500 / 402, 232 / 402                    # focal length and the horizon's height, in picture widths
S = 1 - .34 * np.arange(N) / 6; PZ = 5 / S; PX = ((46 + 51.6 * np.arange(N)) / 402 - .5) / F0 * PZ; HC, RAD, EYE = 2.42, .205, 1.04
PILOT, THREAD = 0.0, 1.0
def end_shift(W, H): return (H / W / 2 - HOR) / F0   # keeps every upright upright: the lens slides, the camera does not tilt
CK = [(-.1, (-1.18, .30, 3.98), (-1.50, .44, 5), 7), (.55, (-1.34, .62, 3.72), (-1.47, .72, 5), 5), (1.15, (-1.75, 1.02, 2.75), (-1.12, 1.02, 5.3), 5), (2.0, (-1.0, .84, 1.20), (-.42, .95, 5.9), 2), (2.9, (-.18, 1.02, .18), (-.06, 1.0, 6), 0), (3.7, (0, EYE, 0), (0, EYE, 6), 0), (4.6, (0, EYE, 0), (0, EYE, 6), 0)]
CP, CT, CR = (Spline([k[0] for k in CK], [k[i] for k in CK]) for i in (1, 2, 3)); ASP = [2348 / 1080]
def cam(t):
    k = float(ss5(2.9, 3.7, t)); p = CP(t) * (1 - k) + np.array([0, EYE, 0]) * k; g = CT(t) * (1 - k) + np.array([0, EYE, 6.]) * k
    a, r, u, fw = look(p, g, math.radians(CR(t)) * (1 - k)); return a, r, u, fw - u * end_shift(1, ASP[0]) * float(ss5(1.4, 3.7, t))
def wave(t):                                      # each day fills, stands, and hands its light on
    i = np.arange(N); a = ss5(0, 1, (t - .25 - .24 * i) / .75); b = ss5(0, 1, (t - 1.75 - .20 * i) / .95); return PILOT + (.97 - PILOT) * a * (1 - b)
def scene(t, W, H, spp, sh, lev, amp, env=1.0, gls=1.0, haze=1.0, swp=0.0, ph=(0, 0, 0), c=None, rip=1.0, only=THREAD):
    ASP[0] = H / W; F = Frame(t, W, H, spp, sh, c or cam, 45, 5.05, .016 * float(ss(2.6, 3.8, t))); F.seed = 7 if c else F.seed; F.p.tanx = .5 / F0; F.p.tany = .5 / F0 * H / W
    F.set('week', px=PX, pz=PZ, lev=lev, amp=amp, rad=RAD, hc=HC, env=env, swp=swp, gls=gls, ph=ph[:2], phk=ph[2], rip=rip, haze=haze, only=only); F.trace('week'); return F
def render(t, W, H, spp, sh):
    F = scene(t, W, H, spp, sh, wave(t), np.ones(N) * .92, swp=.10 * (1 - float(ss5(0, 4.0, t))), ph=(t * .9 - DUR * .9, 0, 0)); return F.finish(float(ss(-.06, .30, t)), 1.45, .40 - .13 * float(np.mean(wave(t))), vig=.10)   # full glasses bloom a third less: the space between them stays black
def layer(kind, W, H, spp, u=0.0):                # u = 0..1 round the loop; u = 0 is the film's last picture
    end = lambda t: cam(DUR); L = 7.2; s = 2 * math.pi * u; k = float(ss(.70, 1, u))
    if kind == 'base': F = scene(DUR + u, W, H, spp, 0, np.ones(N) * PILOT, np.ones(N) * .92, swp=.014 * math.sin(s), ph=(u * L, (u - 1) * L, k), c=end)
    else: F = scene(DUR, W, H, spp, 0, np.ones(N) * .985, np.ones(N) * .92, env=0, gls=0, haze=0, only=0, c=end)
    return F.finish(1.0, 1.45, .40 if kind == 'base' else .27, vig=.10 if kind == 'base' else 0, grain=.008 if kind == 'base' else 0)
if __name__ == '__main__':                        # python3 week.py loop W H fps spp sec out.mkv f0 f1   |   python3 week.py still W H spp folder
    a = sys.argv[2:]
    if sys.argv[1] == 'still':
        W, H, P = map(int, a[:3]); top = round(W * 1.592)
        for k in ('base', 'lit'): Image.fromarray((layer(k, W, H, P)[:H if k == 'base' else top] >> 8).astype(np.uint8)).save(f'{a[3]}/{k}.png')
        L = np.asarray(Image.open(f'{a[3]}/lit.png'), float) / 255; L = np.clip(L - .035, 0, 1) / .965; m = L.max(2, keepdims=True); c = L / np.maximum(m, 1e-3)
        Image.fromarray((np.concatenate([c, m], 2) * 255 + .5).astype(np.uint8)).save(f'{a[3]}/lit_a.png')          # light as colour + alpha: laid over the glass it adds up like light does
    else:
        import subprocess
        W, H, fps, P = map(int, a[:4]); n = int(float(a[4]) * fps); top = H
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{top}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', '8', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', a[5]], stdin=subprocess.PIPE)
        for i in range(int(a[6]), int(a[7])): p.stdin.write(layer('base', W, H, P, i / n)[:top].tobytes())
        p.stdin.close(); sys.exit(p.wait())
