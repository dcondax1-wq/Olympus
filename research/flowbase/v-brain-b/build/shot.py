"""Quick look at a mesh: python shot.py in.npz out.png  (three views, painter's order)"""
import sys, numpy as np
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); V, T = d['V'], d['T']; N = d['N']
views = [(0, 6, None), (35, 4, None), (90, 0, None), (0, 0, 'head'), (0, 0, 'hand')]; im = Image.new('RGB', (420 * 5, 900)); dr = ImageDraw.Draw(im)
for i, (yaw, pit, foc) in enumerate(views):
    a, p = np.radians([yaw, pit]); R = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    c, s = (np.array([0, .9, 0]), 460) if not foc else ((np.array([0, 1.66, 0]), 1500) if foc == 'head' else (d['jh'][list(d['jn']).index('finger3-1.R')], 1500))
    P = (V - c) @ R.T; M = N @ R.T; x = P[:, 0] * s + 210; y = 450 - P[:, 1] * s; z = P[:, 2]
    f = T[np.argsort(z[T].mean(1))]; n = M[f].mean(1); f = f[n[:, 2] > 0]; n = n[n[:, 2] > 0]
    ok = (np.abs(x[f].mean(1) - 210) < 205) & (np.abs(y[f].mean(1) - 450) < 445); f, n = f[ok], n[ok]
    l = np.clip(n @ np.array([-.5, .6, .62]), 0, 1) * 200 + 30
    for t, c_ in zip(f, l): dr.polygon([(x[k] + i * 420, y[k]) for k in t], fill=(int(c_),) * 3)
im.save(sys.argv[2])
