import sys, numpy as np
from PIL import Image
D = np.load(sys.argv[1]); v, f, h, n = D['v'], D['f'], D['h'], D['n']; r = np.random.default_rng(1)
a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; A = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = r.choice(len(f), 2500000, p=A / A.sum()); u = r.random((len(i), 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1)
P = (v[f[i]] * w[:, :, None]).sum(1); N = (n[f[i]] * w[:, :, None]).sum(1); H = (h[f[i]] * w).sum(1); W = 520; im = []
for yaw, pit in ((1.5708, 0), (.7, .1), (0, .0), (0, 1.5)):
    R = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]]); R = np.array([[1, 0, 0], [0, np.cos(pit), -np.sin(pit)], [0, np.sin(pit), np.cos(pit)]]) @ R
    q = P @ R.T; m = N @ R.T; x = (q[:, 0] * 220 + W / 2).astype(int); y = (220 - q[:, 1] * 220).astype(int); ok = (x >= 0) & (x < W) & (y >= 0) & (y < W) & (m[:, 2] > 0); x, y, zz, m, hh = x[ok], y[ok], q[ok, 2], m[ok], H[ok]
    s = (np.clip(m @ np.array([-.5, .55, .67]), 0, 1) * .85 + .12) * (.15 + .85 * hh); o = np.argsort(zz, kind='stable'); p = np.zeros((W, W)); p[y[o], x[o]] = s[o]; im.append(p)
Image.fromarray((np.clip(np.concatenate(im, 1), 0, 1) ** .7 * 255).astype('uint8')).save(sys.argv[2])
