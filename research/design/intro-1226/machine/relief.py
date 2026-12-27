"""The summit bridge: one proud peak cut in steel. A tree of ridges; every face is the plane falling away from its nearest ridge,
so ridges and gullies are true sharp cuts. relief() -> x, top (outline), inn (outline moved in by the bevel), V (y of the grid), Z (height), U (grain across the ridge)"""
import os, numpy as np
from scipy import ndimage as N
def fract(p, q, rng, amp, depth):                          # a broken line between two points
    P = [np.array(p, float), np.array(q, float)]
    for k in range(depth):
        o = [P[0]]
        for a, b in zip(P[:-1], P[1:]): d = b - a; o += [a + d * rng.uniform(.36, .64) + np.array([-d[1], d[0]]) * rng.normal(0, amp), b]
        P = o
    return np.array(P)
def relief(nx=1700, ny=1700, half=9.5, tip=4.6, base=-13.5, b=.13, seed=11, cache='/tmp/m/relief.npz'):
    if os.path.exists(cache): d = np.load(cache); return [d[k] for k in ('x', 'top', 'inn', 'V', 'Z', 'U')]
    rng = np.random.default_rng(seed); x = np.linspace(-half, half, nx); dx = x[1] - x[0]; T = np.array([0., tip]); segs = []
    L = [T, (-.62, 3.55), (-1.05, 3.12), (-2.05, 1.55), (-2.55, 1.30), (-3.9, -.45), (-4.5, -.62), (-6.2, -2.5), (-7.6, -3.1), (-10, -4.9)]
    R = [T, (.45, 3.95), (1.15, 2.72), (1.75, 2.42), (2.7, .72), (3.45, .42), (4.4, -1.0), (5.6, -1.6), (7.4, -3.3), (10, -4.4)]
    def rough(K, s): return np.concatenate([fract(K[i], K[i + 1], rng, .075, 4)[(i > 0):] for i in range(len(K) - 1)])
    left, right = rough(L, -1), rough(R, 1); o = np.concatenate([left[::-1], right[1:]]); o = o[np.argsort(o[:, 0])]; top = np.interp(x, o[:, 0], o[:, 1]); top = N.gaussian_filter1d(top, 1.1)
    k = int(b / dx); inn = np.min([np.roll(top, j) - np.sqrt(max(b * b - (j * dx) ** 2, 0)) for j in range(-k, k + 1)], 0)
    def add(P, z0, z1):                                     # line -> pieces with a height at both ends
        z = np.linspace(z0, z1, len(P)); [segs.append((*P[i], *P[i + 1], z[i], z[i + 1])) for i in range(len(P) - 1)]
    def spur(p, ang, ln, z, lev):
        q = p + ln * np.array([np.sin(ang), -np.cos(ang)]); P = fract(p, q, rng, .10, 3 if lev < 3 else 2); add(P, z, z - ln * .055); n = len(P)
        if lev >= 3: return
        side = rng.choice([-1, 1]); f = .16
        while f < .92:
            i = min(int(f * (n - 1)), n - 2); w = f * (n - 1) - i; c = P[i] * (1 - w) + P[i + 1] * w; side = -side
            spur(c, np.clip(ang + side * rng.uniform(.5, .85), -1.35, 1.35), ln * rng.uniform(.30, .50) * (1.1 - .3 * f), z - ln * .055 * f - .03, lev + 1); f += rng.uniform(.13, .24)
    add(left, 0, -.35); add(right, 0, -.35)
    spur(T, .10, 7.2, .10, 1); spur(T + (-.0, -.02), -.42, 5.4, .02, 1)
    for i in np.linspace(9, len(left) - 30, 9).astype(int): spur(left[i], rng.uniform(-.30, .12), rng.uniform(3.6, 5.8), -.02, 2)
    for i in np.linspace(12, len(right) - 30, 9).astype(int): spur(right[i], rng.uniform(-.12, .30), rng.uniform(3.6, 5.8), -.02, 2)
    for c in np.linspace(-8.5, 8.5, 8): spur(np.array([c + rng.normal(0, .3), -5.2 + rng.normal(0, .8)]), rng.uniform(-.3, .3), 5.5, -.42, 2)
    print(len(segs), 'pieces'); v = np.linspace(0, 1, ny)[:, None]; V = (base + (inn - base) * v); X = np.broadcast_to(x, V.shape); Z = np.full(V.shape, -9.); U = np.zeros(V.shape); sl = .40
    for x0, y0, x1, y1, a, c in segs:
        m = 1.6; i0, i1 = np.searchsorted(x, [min(x0, x1) - m, max(x0, x1) + m])
        if i1 <= i0: continue
        W = V[:, i0:i1]; j = np.where((W.max(1) > min(y0, y1) - m) & (W.min(1) < max(y0, y1) + m))[0]
        if not len(j): continue
        s = np.s_[j[0]:j[-1] + 1, i0:i1]; px, py = X[s] - x0, V[s] - y0; ex, ey = x1 - x0, y1 - y0; l2 = ex * ex + ey * ey; t = np.clip((px * ex + py * ey) / l2, 0, 1)
        z = a + (c - a) * t - sl * np.hypot(px - t * ex, py - t * ey); g = z > Z[s]; Z[s] = np.where(g, z, Z[s]); U[s] = np.where(g, (px * ex + py * ey) / np.sqrt(l2), U[s])
    Z = np.maximum(Z, -.75); fade = np.clip((V + 13) / 6, 0, 1); Z = Z * fade - .5 * (1 - fade) + .22; e = np.clip((inn - V) / .07, 0, 1); Z = Z * e - .04 * (1 - e)
    np.savez(cache, x=x, top=top, inn=inn, V=V, Z=Z, U=U); return x, top, inn, V, Z, U
if __name__ == '__main__':
    x, top, inn, V, Z, U = relief(); from PIL import Image
    ys = np.linspace(-10, 6, 1500); gx = x[::1]; F = np.stack([np.interp(ys, V[:, i], Z[:, i], right=np.nan) for i in range(len(x))], 1)
    gyy, gxx = np.gradient(F, ys, x); n = np.stack([-gxx, -gyy, np.ones_like(F)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    l = np.nan_to_num(np.clip(n @ np.array([-.75, .35, .4]), 0, 1)) ** 1.5; Image.fromarray((l / l.max() * 255)[::-1].astype('u1')).resize((900, 800)).save('/tmp/m/relief.png'); print(Z.min(), Z.max(), top.max())
