"""quick clay picture of a mesh, to judge the sculpt.  python clay.py head.npz out.png [closed]"""
import sys, numpy as np
from PIL import Image
D = np.load(sys.argv[1]); key = 'c' if len(sys.argv) > 3 else 'v'; r = np.random.default_rng(1)
def samp(v, f, n):
    t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; N = np.cross(b - a, c - a); A = np.linalg.norm(N, axis=1); vn = np.zeros_like(v)
    for j in range(3): np.add.at(vn, t[:, j], N)
    vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12; i = r.choice(len(t), n, p=A / A.sum()); u = r.random((n, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1)
    return (v[t[i]] * w[:, :, None]).sum(1), (vn[t[i]] * w[:, :, None]).sum(1)
P, N = samp(D[key], D['f'], 3000000); e = [samp(D['e' + s], D['ef' + s], 60000) for s in 'lr']
H = float(D['H']); c = np.array([0, float(D['top']) - H * .62, P[:, 2].mean() * 0 + D['el'][:, 2].mean() - H * .3]); W, S = 520, 700; im = []
for yaw in (0, .6, 1.5708):
    pic = np.zeros((S, W)); z = np.full((S, W), -1e9); R = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    for (p, n), al in [((P, N), .85)] + [(x, 1.2) for x in e]:
        q = (p - c) @ R.T; m = n @ R.T; x = (q[:, 0] / H * 360 + W / 2).astype(int); y = (S * .42 - q[:, 1] / H * 360).astype(int); ok = (x >= 0) & (x < W) & (y >= 0) & (y < S) & (m[:, 2] > 0); x, y, zz = x[ok], y[ok], q[ok, 2]; m = m[ok]
        l = np.array([-.5, .55, .67]); s = al * (np.clip(m @ l, 0, 1) * .85 + .1 + .25 * (1 - m[:, 2]) ** 2); o = np.argsort(zz, kind='stable'); x, y, zz, s = x[o], y[o], zz[o], s[o]
        new = np.full((S, W), -1e9); ns = np.zeros((S, W)); new[y, x] = zz; ns[y, x] = s; t = new > z; z[t] = new[t]; pic[t] = ns[t]
    im.append(pic)
Image.fromarray((np.clip(np.concatenate(im, 1), 0, 1) ** .6 * 255).astype('uint8')).save(sys.argv[2])
