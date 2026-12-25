"""ridgepath.py: Home's day line as a REAL path round the mountain (home-c). Same scene and camera as homeline.py.
A climb wound round the peak, resting on the snow. Out: ridgepath.json = [x, y, v, w] per step on the cropped 1080 x 1860 picture (v = 1 seen .. 0 behind
rock, from the scene's own heights; w = nearness, 1 at the foot), and hs-home-c-glow.webp = the pink light the path throws on the snow (alpha).
  python3 ridgepath.py turns y0 lift az0 [dbg.png]"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
import homeline as HL, film as F
W, H, CROP, PH = 1080, 2348, 443, 1860
d = F.mount_data(); top = d['top']; h = d['h']; N = h.shape[0]; EXT = F.HEXT
def hm(x, z):
    k = (N - 1) / EXT; X = np.clip((x + EXT * .5) * k, 0, N - 1.01); Z = np.clip((z + EXT * .5) * k, 0, N - 1.01); i, j = X.astype(int), Z.astype(int); u, v = X - i, Z - j
    return (h[j, i] * (1 - u) + h[j, i + 1] * u) * (1 - v) + (h[j + 1, i] * (1 - u) + h[j + 1, i + 1] * u) * v
pos, r, u_, f = [np.asarray(v, float) for v in HL._cam]; ty = math.tan(math.radians(F.lerp(64, 47, F.ss(0, 3, HL.T0 - F.T_OUT))) / 2); tx = ty * W / H
def proj(P): q = P - pos; z = q @ f; return (q @ r / z / tx * .5 + .5) * W, (.5 - q @ u_ / z / ty * .5) * H, z
turns, y0, lift, az0 = map(float, sys.argv[1:5]); M = 900
if abs(hm(top[0], top[2]) - h.max()) > .5: print('axis check', hm(top[0], top[2]), h.max(), top)
s = np.linspace(0, 1, M); th = az0 + s * turns * 2 * math.pi; yy = y0 + (top[1] - .03 - y0) * s**.92
R = np.linspace(.0, 5.5, 1400); rad = np.zeros(M)
for i in range(M):                                   # how far out the snow still reaches this height, on this side
    hh = hm(top[0] + np.sin(th[i]) * R, top[2] - np.cos(th[i]) * R); on = np.nonzero(hh > yy[i])[0]; rad[i] = R[on[-1]] if len(on) else 0
g = np.hanning(121); g /= g.sum(); pad = np.pad(rad, 60, mode='edge'); mx = np.array([pad[i:i + 121].max() for i in range(M)]); rad = np.convolve(np.pad(.6 * mx + .4 * rad, 60, mode='edge'), g, 'valid') * (1 + lift) + lift * .25 * (1 - s)
CAP = float(os.environ.get('CAP', 2.9)); rad = CAP * np.tanh((rad / CAP)**3)**(1 / 3)          # stays on a phone's screen
rad *= F.ss(0, .06, 1 - s) * .9 + .1
P = np.stack([top[0] + np.sin(th) * rad, yy, top[2] - np.cos(th) * rad], 1)
P[:, 1] = np.maximum(P[:, 1], hm(P[:, 0], P[:, 2]) + .03)
X, Y, Z = proj(P); vis = np.ones(M)
for i in range(M):                                   # rock between the eye and the path?
    t = np.linspace(.35, .992, 700)[:, None]; q = pos + (P[i] - pos) * t; vis[i] = float((q[:, 1] - hm(q[:, 0], q[:, 2])).min() > 0)
vis = np.convolve(np.pad(vis, 7, mode='edge'), np.ones(15) / 15, 'valid'); near = Z.min() / Z
json.dump([[round(a, 1), round(b - CROP, 1), round(v, 2), round(n, 3)] for a, b, v, n in list(zip(X, Y, vis, near))[::5]] , open('ridgepath.json', 'w'))
print('x', X.min().round(), X.max().round(), 'y', (Y - CROP).min().round(), (Y - CROP).max().round(), 'foot', X[0].round(), (Y[0] - CROP).round(), 'seen', (vis > .5).mean().round(2), 'near', near.min().round(2))
if len(sys.argv) > 5:
    im = Image.open('/home/user/Olympus/tools/web_public/renaissance/assets/hs-home-c-summit.webp').convert('RGB').resize((1080, 1860)); a = np.asarray(im).copy()
    for i in range(M):
        x, y = int(X[i]), int(Y[i] - CROP)
        if 3 < x < W - 4 and 3 < y < PH - 4: a[y - 2:y + 3, x - 2:x + 3] = (255, 230, 245) if vis[i] > .5 else (60, 120, 200)
    Image.fromarray(a).resize((540, 930)).save(sys.argv[5])

if os.environ.get('GLOW'):                          # the light on the snow: every step of the path is a small lamp
    w2, h2 = 540, 1174; rgb, dep, fm = F.buffers(w2, h2); F.render_mount(HL.T0, w2, h2, 6, .55 / 60, rgb, dep)
    gx, gy = np.meshgrid((np.arange(w2) + .5) / w2 * 2 - 1, 1 - (np.arange(h2) + .5) / h2 * 2); rd = f + gx[..., None] * tx * r + gy[..., None] * ty * u_; rd /= np.linalg.norm(rd, axis=2, keepdims=True)
    Q = pos + rd * dep[..., None]; hit = dep < 40; e = .02
    nn = np.stack([hm(Q[..., 0] - e, Q[..., 2]) - hm(Q[..., 0] + e, Q[..., 2]), np.full(dep.shape, 2 * e), hm(Q[..., 0], Q[..., 2] - e) - hm(Q[..., 0], Q[..., 2] + e)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    E = np.zeros(dep.shape); st = 12; seg = np.linalg.norm(np.gradient(P, axis=0), axis=1)
    for i in range(0, M, st):
        L = P[i] + [0, .05, 0] - Q; d2 = (L * L).sum(2); E += np.maximum(0, (nn * L).sum(2) / np.sqrt(d2) * .8 + .2) / (d2 + .02) * seg[i] * st * (.35 + .65 * (1 - s[i]))
    lum = np.asarray(Image.open('/home/user/Olympus/tools/web_public/renaissance/assets/hs-home-c-summit.webp').convert('L').resize((540, 930)), float) / 255
    c = CROP // 2; E = (E * hit)[c:c + 930]; al = 1 - np.exp(-E * float(os.environ['GLOW']) * (.10 + 1.5 * lum)); al *= .85
    print('glow alpha', al.mean().round(3), np.percentile(al, 99).round(2)); im = np.zeros((930, 540, 4), np.uint8); im[..., :3] = (255, 96, 186); im[..., 3] = (al * 255).astype(np.uint8)
    Image.fromarray(im).filter(ImageFilter.GaussianBlur(.6)).save('glow.png'); b = Image.open(sys.argv[5]).convert('RGBA'); b.alpha_composite(Image.open('glow.png')); b.convert('RGB').save(sys.argv[5])
