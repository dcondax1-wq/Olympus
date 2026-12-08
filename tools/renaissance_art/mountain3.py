# Low-poly crystalline mountain: jittered grid mesh, flat-shaded facets, perspective, glitter + peak star.
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; W, H = int(sys.argv[2]), int(sys.argv[3]); SS = 2
YC = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
FOC = float(sys.argv[5]) if len(sys.argv) > 5 else 1.55
rng = np.random.default_rng(3)
def noise1(t, seed):
    r = np.random.default_rng(seed); g = r.random(64)
    i = np.floor(t).astype(int) % 63; f = t - np.floor(t); f = f*f*(3-2*f)
    return g[i]*(1-f) + g[i+1]*f
def height(x, z):
    out = np.zeros_like(x)
    for (cx, cz, hh, rad, sd) in [(0.0, 0.75, 1.0, 1.0, 1), (-0.72, 1.05, 0.48, 0.75, 2), (0.78, 1.15, 0.42, 0.8, 3), (-1.25, 1.4, 0.3, 0.7, 4), (1.3, 1.5, 0.28, 0.7, 5)]:
        dx, dz = x-cx, (z-cz)*1.25
        r = np.sqrt(dx*dx+dz*dz); th = np.arctan2(dz, dx)
        spur = np.abs(np.sin(th*3.5 + 2.2*noise1(th*3+sd*7, sd)))
        rr = r/(rad*(0.78+0.32*spur))
        out = np.maximum(out, hh*np.clip(1-rr, 0, 1)**1.18)
    return out
NX, NZ = 170, 120
xs = np.linspace(-1.9, 1.9, NX); zs = np.linspace(-1.5, 2.3, NZ)
X, Z = np.meshgrid(xs, zs)
X = X + rng.uniform(-0.45, 0.45, X.shape)*(xs[1]-xs[0]); Z = Z + rng.uniform(-0.45, 0.45, Z.shape)*(zs[1]-zs[0])
Y = height(X, Z) + rng.uniform(-1, 1, X.shape)*0.012*(height(X, Z) > 0.02)
cam = np.array([0.0, 0.42, -2.35]); tgt = np.array([0.0, 0.5, 0.75])
fwd = tgt-cam; fwd /= np.linalg.norm(fwd); right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
f = FOC
def proj(P):
    d = P - cam; zc = d@fwd; xc = d@right; yc = d@up
    return np.stack([W*SS/2 + xc/zc*f*W*SS/2, H*SS*YC - yc/zc*f*W*SS/2], -1), zc
P = np.stack([X, Y, Z], -1)
S, D = proj(P.reshape(-1, 3)); S = S.reshape(NZ, NX, 2); D = D.reshape(NZ, NX)
L = np.array([-0.82, 0.52, -0.30]); L /= np.linalg.norm(L)
tris = []
for j in range(NZ-1):
    for i in range(NX-1):
        a, b, c, d = (j, i), (j, i+1), (j+1, i), (j+1, i+1)
        for t in ((a, b, c), (b, d, c)) if (i+j) % 2 else ((a, b, d), (a, d, c)):
            p = [P[k] for k in t]
            n = np.cross(p[1]-p[0], p[2]-p[0]); nn = np.linalg.norm(n)
            if nn == 0: continue
            n /= nn
            if n[1] < 0: n = -n
            hmax = max(q[1] for q in p)
            pass
            depth = np.mean([D[k] for k in t])
            if min(D[k] for k in t) < 0.5: continue
            tris.append((depth, t, n, np.mean([q[1] for q in p]), np.mean([q[2] for q in p])))
tris.sort(key=lambda r: -r[0])
img = Image.new('RGB', (W*SS, H*SS), (9, 10, 12)); dr = ImageDraw.Draw(img)
V = []
for depth, t, n, hy, hz in tris:
    lam = max(0.0, float(n@L)); spec = lam**18
    hf = min(1.0, max(0.0, hy/0.85))**1.1          # higher = brighter
    zf = np.clip(1.25 - (hz-0.4)*0.42, 0.25, 1.0)   # farther = dimmer
    v = (0.02 + 0.92*lam**1.8 + 0.9*spec) * (0.12 + 0.88*hf**1.1) * zf
    v = min(1.0, v)
    col = (int(9+v*228), int(10+v*232), int(12+v*240))
    dr.polygon([tuple(S[k]) for k in t], fill=col)
    V.append((v, t))
# ground fade: everything near the bottom melts into black
arr = np.asarray(img).astype(float)/255
yy = np.linspace(0, 1, H*SS)[:, None, None]
fade = np.clip((0.97-yy)/0.40, 0, 1)**1.8
bg = np.array([9, 10, 12])/255
arr = bg + (arr-bg)*fade
img = Image.fromarray((arr*255).astype(np.uint8))
# glitter on bright facets
dr = ImageDraw.Draw(img)
for v, t in V:
    if rng.random() < v*0.9:
        k = 1 + int(v*4)
        for _ in range(k):
            w = rng.dirichlet([1, 1, 1]); q = sum(w[m]*S[t[m]] for m in range(3))
            yfrac = q[1]/(H*SS)
            if yfrac > 0.9: continue
            b = int(150 + 105*min(1, v*1.3 + rng.random()*0.3))
            s = rng.choice([1, 1, 1, 2, 2, 3])
            dr.ellipse([q[0]-s/2, q[1]-s/2, q[0]+s/2, q[1]+s/2], fill=(b, b, min(255, b+6)))
# sky dust
for _ in range(int(W*H/900)):
    x, y = rng.random()*W*SS, rng.random()*H*SS*0.75
    b = int(40 + rng.random()**3*170); dr.point((x, y), fill=(b, b, b+4))
img = img.resize((W, H), Image.LANCZOS)
# peak star + bloom
pk, _ = proj(np.array([[0.0, height(np.array([0.0]), np.array([0.75]))[0], 0.75]]))
px, py = pk[0]/SS
arr = np.asarray(img).astype(float)/255
yy, xx = np.mgrid[0:H, 0:W]
dd = np.sqrt((xx-px)**2 + (yy-py)**2)/W
glow = np.exp(-dd*16)*0.55 + np.exp(-dd*70)*0.95 + np.exp(-dd*4.0)*0.10
flare = (np.exp(-np.abs(yy-py)/0.9) * np.exp(-np.abs(xx-px)/(W*0.045)) + np.exp(-np.abs(xx-px)/0.9) * np.exp(-np.abs(yy-py)/(W*0.03)))*0.38
add = (glow+flare)[..., None]*np.array([0.93, 0.96, 1.0])
bl = np.asarray(img.filter(ImageFilter.GaussianBlur(W/220))).astype(float)/255
arr = 1 - (1-arr)*(1-add)*(1-bl*0.35)
rr = np.random.default_rng(9)
for _ in range(int(W*0.5)):
    ang = rr.random()*np.pi*2; dist = abs(rr.normal(0, W*0.10))
    x = px + np.cos(ang)*dist*1.3; y = py + np.sin(ang)*dist*0.8 + W*0.02
    if 0 <= x < W-1 and 0 <= y < H-1:
        b = 0.35 + 0.65*rr.random()**2; s2 = rr.choice([0, 0, 1])
        arr[int(y):int(y)+1+s2, int(x):int(x)+1+s2] = np.maximum(arr[int(y):int(y)+1+s2, int(x):int(x)+1+s2], b)
Image.fromarray((np.clip(arr, 0, 1)*255).astype(np.uint8)).save(OUT, optimize=True)
print('peak', px, py)
