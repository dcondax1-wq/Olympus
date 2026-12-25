"""The head and shoulders: nobody real. Base sculpt = the MakeHuman / MPFB2 body mesh and its morph targets (CC0, public domain),
taken from the `anny` package on PyPI (pip download --no-deps anny==0.6.2, unzip). We average every face type and both sexes, then set our own
proportions, cut at the chest, subdivide.   python head.py <path to anny/data/mpfb2> <out.npz>"""
import sys, gzip, numpy as np
R = sys.argv[1]
def target(p, V, w):
    if not w: return
    for l in gzip.open(f'{R}/targets/{p}.target.gz', 'rt'):
        q = l.split()
        if len(q) == 4 and q[0] != '#': V[int(q[0])] += w * np.array([float(x) for x in q[1:]])
V, F, grp, g = [], [], [], ''
for l in open(f'{R}/3dobjs/base.obj'):
    q = l.split()
    if not q: continue
    if q[0] == 'v': V.append([float(x) for x in q[1:4]])
    elif q[0] == 'g': g = q[1]
    elif q[0] == 'f':
        f = [int(x.split('/')[0]) - 1 for x in q[1:]]; F.append((f + [f[2]])[:4] if len(f) == 3 else f); grp.append(g)
V = np.array(V); F = np.array(F); grp = np.array(grp)
SEX = {'female': .56, 'male': .44}
for s, ws in SEX.items():
    for r, wr in {'african': .30, 'asian': .30, 'caucasian': .40}.items(): target(f'macrodetails/{r}-{s}-young', V, ws * wr)
    target(f'macrodetails/universal-{s}-young-averagemuscle-averageweight', V, ws * .8); target(f'macrodetails/universal-{s}-young-averagemuscle-minweight', V, ws * .2)
    target(f'macrodetails/proportions/{s}-young-averagemuscle-averageweight-idealproportions', V, ws)
OWN = {'head/head-oval': .45, 'nose/nose-scale-horiz-decr': .15, 'nose/nose-width3-decr': .25, 'chin/chin-jaw-drop-decr': .15, 'neck/neck-scale-vert-incr': .45,
       'neck/neck-scale-horiz-decr': .3, 'mouth/mouth-lowerlip-volume-incr': .15, 'mouth/mouth-angles-up': .5, 'mouth/mouth-scale-horiz-decr': .25, 'mouth/mouth-upperlip-volume-incr': .2, 'head/head-back-scale-depth-incr': .2}
for s in 'lr': OWN.update({f'eyes/{s}-eye-corner2-up': .15, f'cheek/{s}-cheek-bones-incr': .35, f'cheek/{s}-cheek-volume-decr': .2, f'ears/{s}-ear-scale-decr': .15})
for k, w in OWN.items(): target(k, V, w)
for r, w in {'african': .3, 'asian': .3, 'caucasian': .4}.items():
    for s in ('left', 'right'): target(f'expression/units/{r}/eyebrows-{s}-inner-up', V, w * .30); target(f'expression/units/{r}/eyebrows-{s}-up', V, w * .15)
def closed():
    C = V.copy()
    for r, w in {'african': .3, 'asian': .3, 'caucasian': .4}.items():
        for s in ('left', 'right'): target(f'expression/units/{r}/eye-{s}-closure', C, w)
    return C
C = closed()
def part(name):
    f = F[grp == name] if isinstance(name, str) else F[np.isin(grp, name)]
    u, i = np.unique(f, return_inverse=True); return V[u], C[u], i.reshape(-1, 4), u
def subdiv(P, f):                                                                      # Catmull-Clark; P (n, k): every column goes along
    n = len(P); tri = f[:, 2] == f[:, 3]; fc = np.where(tri[:, None], P[f[:, :3]].mean(1), P[f].mean(1)); e = np.stack([f, np.roll(f, -1, 1)], 2).reshape(-1, 2); fi = np.repeat(np.arange(len(f)), 4)
    k = np.sort(e, 1); u, inv, cnt = np.unique(k, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); fs = np.zeros((len(u), P.shape[1])); np.add.at(fs, inv, fc[fi])
    mid = P[u].mean(1); ep = np.where(cnt[:, None] == 2, (mid * 2 + fs) / 4, mid)
    Fq = np.zeros_like(P); Rm = np.zeros_like(P); nf = np.zeros(n); ne = np.zeros(n); np.add.at(Fq, f.ravel(), fc[np.repeat(np.arange(len(f)), 4)]); np.add.at(nf, f.ravel(), 1)
    for j in (0, 1): np.add.at(Rm, u[:, j], mid); np.add.at(ne, u[:, j], 1)
    vp = (Fq / nf[:, None] + 2 * Rm / ne[:, None] + (nf[:, None] - 3) * P) / nf[:, None]
    b = np.zeros(n); bs = np.zeros_like(P); bd = cnt == 1
    for j in (0, 1): np.add.at(b, u[bd, j], 1); np.add.at(bs, u[bd, j], mid[bd])
    on = b > 0; vp[on] = (bs[on] / b[on, None] + P[on]) / 2
    E = inv.reshape(-1, 4) + n; c = np.arange(len(f)) + n + len(u)
    q = np.concatenate([np.stack([f[:, i], E[:, i], c, E[:, (i - 1) % 4]], 1) for i in range(4)]); return np.concatenate([vp, ep, fc]), q
P, Q, f, ids = part('body')
eye = {s: part(f'helper-{s}-eye') for s in 'lr'}; ec = [eye[s][0].mean(0) for s in 'lr']
print('eyes', ec, 'top', P[:, 1].max(), 'x', P[:, 0].min(), P[:, 0].max())
top = P[:, 1].max(); el = top - np.mean([e[1] for e in ec]); H = el * 2 * 1.0                      # eyes sit half way down a head
keep = (P[f][:, :, 1].min(1) > top - H * 2.05) & (np.abs(P[f][:, :, 0]).max(1) < H * 1.12)
def clean(P, f): u, i = np.unique(f, return_inverse=True); return u, i.reshape(-1, 4)
u, f = clean(P, f[keep]); X = np.concatenate([P[u], Q[u]], 1)
for k in range(3):
    X, f = subdiv(X, f)
    if k == 0: low = (X, f)
out = {'lv': low[0], 'lf': low[1], 'v': X[:, :3], 'c': X[:, 3:], 'f': f, 'H': H, 'top': top}
for s in 'lr':
    a, b, q, _ = eye[s]; Y = a
    for _ in range(2): Y, q = subdiv(Y, q)
    out['e' + s] = Y; out['ef' + s] = q
lash = sorted({x for x in grp if 'eyelash' in x}); print(lash)
for i, n in enumerate(lash): a, b, q, _ = part(n); out[f'lash{i}'] = np.concatenate([a, b], 1); out[f'lashf{i}'] = q
np.savez_compressed(sys.argv[2], **out); print(len(X), len(f), 'H', H, X.min(0), X.max(0))
