"""The second brain's real anatomy (owner 2026-12-30: "Needs more. Better quality"): one human brain scan -> a light surface with every fold.

    python3 -I cortex.py <folder with the scan> <out.npz>      (needs nibabel, scikit-image, scipy, fast-simplification; about a minute)

Scan: "Colin 27 Average Brain", templateflow.s3.amazonaws.com/tpl-MNIColin27 (T1w and desc-brain_mask, 1 mm). Copyright (C) 1993-2009 Louis Collins, McConnell Brain
Imaging Centre, Montreal Neurological Institute, McGill University. Permission to use, copy, modify, and distribute for any purpose and without fee is granted, provided
that this notice appears in all copies; provided "as is". Holmes et al. 1998, doi 10.1097/00004728-199803000-00032.
"""
import sys
import numpy as np
D, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, sys.argv[3]) if len(sys.argv) > 3 else None
import nibabel as nib
from scipy import ndimage as nd
from skimage import measure
import fast_simplification as fs

t1 = nib.load(D + '/tpl-MNIColin27_res-1_T1w.nii.gz'); aff = t1.affine; a = np.asarray(t1.dataobj, np.float32); m = np.asarray(nib.load(D + '/tpl-MNIColin27_res-1_desc-brain_mask.nii.gz').dataobj) > 0
print(a.shape, aff.diagonal(), 'inside', np.percentile(a[m], [2, 10, 25, 50, 75, 90, 98]))
a = a / np.percentile(a[m], 90)
soft = nd.gaussian_filter(m.astype(np.float32), .8); v = a * np.clip(soft * 1.6 - .3, 0, 1)          # skull gone, no hard cut
I, J, K = np.indices(a.shape); X, Y, Z = (I + aff[0, 3], J + aff[1, 3], K + aff[2, 3])
# the hollow rooms in the middle are filled: nobody sees them and they would shine through
deep = ((np.abs(X) / 26.) ** 2 + ((Y + 12) / 44.) ** 2 + ((Z - 10) / 24.) ** 2) < 1; v = np.where(deep, np.maximum(v, .95), v)
ISO = float(sys.argv[4]) if len(sys.argv) > 4 else .56
# vessels and loose threads: what a ball of 2.7 mm cannot enter is not brain. The big vessel over the gap between the halves is cut out along the gap
def edt(x): return nd.distance_transform_edt(x)
pad = lambda x: np.pad(x, 16); s1 = pad(nd.gaussian_filter(v, .4) > ISO); lab, n = nd.label(s1); s1 = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
core = edt(s1) > 2.7; lab, n = nd.label(core); core = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1; far = edt(~core); keep = np.clip(2.7 - far, -4, 4)
hull = edt(edt(~s1) <= 13) - 13; hull = hull[16:-16, 16:-16, 16:-16]; keep = keep[16:-16, 16:-16, 16:-16]
top = np.clip((Z - (-6 - .12 * (Y + 60))) / 8, 0, 1) * np.clip((62 - Y + 40) / 40, 0, 1); half = np.clip(4.6 - .30 * np.clip(hull, 0, 40), 1.1, 4.6) * (hull < 34); gap = (np.abs(X - .5) - half * top)
up = 2; g = nd.zoom(v, up, order=3); g = nd.gaussian_filter(g, .9); z1 = lambda x: nd.zoom(x.astype(np.float32), up, order=1)
g = np.minimum(g, ISO + .13 * (z1(keep) + .9)); g = np.minimum(g, ISO + .16 * z1(np.where(top > 0, gap, 4)))
lab, n = nd.label(g > ISO); big = np.argmax(np.bincount(lab.ravel())[1:]) + 1; g = np.where((lab == big) | (g <= ISO), g, ISO - .1)
hole, n = nd.label(g <= ISO); out = np.bincount(hole.ravel()); out[0] = 0; g = np.where((hole > 0) & (hole != np.argmax(out)), ISO + .1, g)                    # closed bubbles inside
V, F, _, _ = measure.marching_cubes(g, ISO); print('surface', len(V), len(F))
solid = (g > ISO)
def at(vol, p): q = np.clip(np.round(p).astype(int), 0, np.array(vol.shape) - 1); return vol[q[:, 0], q[:, 1], q[:, 2]]
gs = nd.gaussian_filter(g, 1.0); G = np.stack(np.gradient(gs), -1)
def normal(p): n = np.stack([nd.map_coordinates(G[..., c], p.T, order=1) for c in range(3)], 1); n = -n; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
# how open each place is to the outside: rays through the scan (this makes the folds dark and the ridges light)
def openness(p, nrm, rays=40, far=44):
    k = np.arange(rays) + .5; ph = np.arccos(1 - 2 * k / rays); th = np.pi * (1 + 5 ** .5) * k; dirs = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); s = np.zeros(len(p), np.float32); w = np.zeros(len(p), np.float32)
    for d in dirs:
        c = nrm @ d; use = np.where(c > .05)[0]; free = np.ones(len(use), bool); o = p[use] + nrm[use] * 1.6
        for t in np.concatenate([np.arange(1, 12, 1.), np.arange(12, far, 2.5)]): free &= ~at(solid, o + d * t)
        s[use] += free * c[use]; w[use] += c[use]
    return s / np.maximum(w, 1e-6)
nr = normal(V); op = openness(V, nr, 26); keep = op > .012; f = keep[F].any(1); F = F[f]; idx = np.unique(F); re = np.full(len(V), -1); re[idx] = np.arange(len(idx)); V = V[idx]; F = re[F]; print('seen from outside', len(V), len(F))
V = V.astype(np.float32)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); import scipy.sparse as sp; A = sp.coo_matrix((np.ones(len(E) * 2, np.float32), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(V),) * 2).tocsr(); A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
for i in range(8): V = V + (.5 if i % 2 == 0 else -.52) * (A @ V - V)          # calm the voxel steps, keep the size
V = V.astype(np.float32); TARGET = int(sys.argv[5]) if len(sys.argv) > 5 else 96000; V2, F2 = fs.simplify(V, F.astype(np.int32), target_reduction=1 - TARGET / len(F), agg=7)
nr = normal(V2); op = openness(V2, nr, 60); wide = nd.gaussian_filter(solid.astype(np.float32), 5.5); ridge = 1 - nd.map_coordinates(wide, V2.T, order=1) * 1.0     # high on a ridge, low in a furrow
fine = nd.map_coordinates(nd.gaussian_filter(solid.astype(np.float32), 2.2), V2.T, order=1)
mm = V2 / up + aff[:3, 3]; print('light surface', len(V2), len(F2), 'mm', mm.min(0), mm.max(0))
np.savez_compressed(OUT, mm=mm.astype(np.float32), n=nr.astype(np.float32), f=F2.astype(np.int32), open=op, ridge=ridge, fine=1 - fine)
