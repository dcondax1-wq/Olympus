# Purple galaxy nebula: domain-warped fBm clouds + dust lanes + stars on midnight #090812.
import numpy as np, sys
from PIL import Image, ImageFilter
OUT = sys.argv[1]; W, H = int(sys.argv[2]), int(sys.argv[3]); SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 5
def vnoise(h, w, cy, cx, seed, offy=0.0, offx=0.0):
    r = np.random.default_rng(seed); g = r.random((cy+3, cx+3))
    ys = np.linspace(0, cy, h, endpoint=False)[:, None] + offy; xs = np.linspace(0, cx, w, endpoint=False)[None, :] + offx
    ys = np.clip(ys, 0, cy+0.999); xs = np.clip(xs, 0, cx+0.999)
    yi = ys.astype(int); xi = xs.astype(int); fy = ys-yi; fx = xs-xi
    fy = fy*fy*(3-2*fy); fx = fx*fx*(3-2*fx)
    a = g[yi, xi]; b = g[yi, xi+1]; c = g[yi+1, xi]; d = g[yi+1, xi+1]
    return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy
def fbm(h, w, base, octs, seed, warp=None):
    out = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(octs):
        cy, cx = int(base[0]*2**o), int(base[1]*2**o)
        if warp is not None:
            n = vnoise_w(h, w, cy, cx, seed+o, warp)
        else:
            n = vnoise(h, w, cy, cx, seed+o)
        out += n*amp; tot += amp; amp *= 0.52
    return out/tot
def vnoise_w(h, w, cy, cx, seed, warp):
    r = np.random.default_rng(seed); g = r.random((cy+3, cx+3))
    ys = np.linspace(0, cy, h, endpoint=False)[:, None] + warp[0]*cy*0.18
    xs = np.linspace(0, cx, w, endpoint=False)[None, :] + warp[1]*cx*0.18
    ys = np.clip(ys, 0, cy+0.999); xs = np.clip(xs, 0, cx+0.999)
    yi = ys.astype(int); xi = xs.astype(int); fy = ys-yi; fx = xs-xi
    fy = fy*fy*(3-2*fy); fx = fx*fx*(3-2*fx)
    a = g[yi, xi]; b = g[yi, xi+1]; c = g[yi+1, xi]; d = g[yi+1, xi+1]
    return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy
asp = W/H
wy = fbm(H, W, (2, max(2, int(2*asp))), 4, SEED+100) - 0.5
wx = fbm(H, W, (2, max(2, int(2*asp))), 4, SEED+200) - 0.5
cloud = fbm(H, W, (3, max(3, int(3*asp))), 8, SEED, (wy*2.4, wx*2.4))
cloud = np.asarray(Image.fromarray((cloud*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W/700))).astype(float)/255
dust = fbm(H, W, (4, max(4, int(4*asp))), 6, SEED+300, (wx*1.5, wy*1.5))
# a diagonal band (galactic plane) so it reads like the reference's sweeping stream
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
band = np.exp(-((yy - 0.5 - (xx-0.5)*0.12 + (wy*0.35))**2)/0.05)
c = np.clip((cloud-0.36)*2.6, 0, 1)**1.5 * (0.15 + 0.85*band)
lane = np.clip((dust-0.5)*3.0, 0, 1)
c = c * (1 - 0.75*lane)
bright = np.clip((cloud-0.62)*4, 0, 1)**2 * band
# colors
bg = np.array([9, 8, 18])/255
deep = np.array([0.22, 0.10, 0.45]); vio = np.array([0.56, 0.38, 0.92]); hi = np.array([0.86, 0.80, 1.0])
rgb = bg + c[..., None]*deep*1.25 + (c**2)[..., None]*vio*0.55 + bright[..., None]*hi*0.35
# stars
rng = np.random.default_rng(SEED+9)
n = int(W*H/650)
ys = rng.integers(0, H, n); xs = rng.integers(0, W, n); mag = rng.random(n)**9
star = np.zeros((H, W)); star[ys, xs] = 0.25 + mag*1.4
starimg = Image.fromarray((np.clip(star, 0, 1)*255).astype(np.uint8))
halo = np.asarray(starimg.filter(ImageFilter.GaussianBlur(1.6))).astype(float)/255
star = np.clip(star + halo*1.8, 0, 1.2)
rgb = rgb + star[..., None]*np.array([0.92, 0.9, 1.0])
# soft vignette
v = 1 - 0.55*(((xx-0.5)*1.2)**2 + ((yy-0.5)*1.4)**2)
rgb = bg + (rgb-bg)*np.clip(v, 0.25, 1)[..., None]
Image.fromarray((np.clip(rgb, 0, 1)*255).astype(np.uint8)).save(OUT, quality=88)
print('ok')
