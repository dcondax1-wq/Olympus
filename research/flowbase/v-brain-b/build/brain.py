"""The brain: real gyri (BodyParts3D, CC BY 4.0) in our figure's head, each part given to one of the 12 regions.
A region sits where a person does the same job: timing = cerebellum, memory = hippocampus side, risk = orbitofrontal, acting = motor strip."""
import sys, json, numpy as np
from scipy import sparse
from scipy.spatial import cKDTree
W, M = sys.argv[1], sys.argv[2]
REG = ['tape', 'book', 'levels', 'options', 'clock', 'cross', 'fills', 'risk', 'mind', 'news', 'data', 'memory']
RULE = [('postcentral', 'tape'), ('superior parietal', 'book'), ('occipital lobe', 'levels'), ('supramarginal', 'options'), ('angular gyrus', 'options'), ('cerebellum', 'clock'), ('superior temporal', 'cross'),
        ('precentral', 'fills'), ('inferior frontal', 'risk'), ('orbital gyrus', 'risk'), ('superior frontal', 'mind'), ('middle frontal', 'mind'), ('middle temporal', 'news'), ('inferior temporal', 'news'),
        ('parahippocampal', 'memory'), ('fusiform', 'memory'), ('cingulate', 'memory'), ('midbrain', 'data'), ('pons', 'data'), ('medulla', 'data')]
cat = json.load(open(f'{M}/detail/organs-catalog.json')); P = np.fromfile(f'{W}/organs.pos', 'f4').reshape(-1, 3).astype(float); q = np.fromfile(f'{W}/organs.part', 'u4'); I = np.fromfile(f'{W}/organs.idx', 'u4').reshape(-1, 3)
reg = -np.ones(len(cat), int)
for i, c in enumerate(cat):
    l = c['label'].lower()
    if c['group'] not in ('brain', 'cerebellum', 'brainstem') or 'peduncle' in l or 'tentorium' in l: continue
    for k, r in RULE:
        if k in l: reg[i] = REG.index(r); break
keep = reg[q] >= 0; keep &= P[:, 1] > 1.545; T = I[keep[I].all(1)]
# weld, drop doubles
u, inv = np.unique(np.round(P[T.ravel()], 6), axis=0, return_inverse=True); inv = inv.ravel(); T2 = inv.reshape(-1, 3); r = np.zeros(len(u), int); r[inv] = reg[q[T.ravel()]]
T2 = T2[(T2[:, 0] != T2[:, 1]) & (T2[:, 1] != T2[:, 2]) & (T2[:, 0] != T2[:, 2])]
us, iv = np.unique(T2, return_inverse=True); u, r, T2 = u[us], r[us], iv.reshape(-1, 3)
e = np.vstack([T2[:, [0, 1]], T2[:, [1, 2]], T2[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(u),) * 2).tocsr(); A.data[:] = 1
A = sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
for _ in range(2): u = u + .5 * (A @ u - u); u = u - .52 * (A @ u - u)
def normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
# how deep a point lies in a fold: distance to a tight smooth hull (closing by directions seen from the centre)
c = u.mean(0); d = u - c; rad = np.linalg.norm(d, axis=1); dirs = d / rad[:, None]; tr = cKDTree(dirs); near = tr.query_ball_point(dirs, .16); hull = np.array([np.percentile(rad[n], 97) for n in near]); depth = np.clip((hull - rad) / .016, 0, 1)
# soft borders: blend weight toward the border, so the light of a region fades into the next
cnt = np.zeros((len(u), 12)); cnt[np.arange(len(u)), r] = 1
for _ in range(10): cnt = .5 * cnt + .5 * (A @ cnt)
edge = cnt[np.arange(len(u)), r]
# into our head: match eye centres, 1.10 larger, head bowed as the figure bows it
b = np.load(f'{W}/body.npz'); jn = list(b['jn']); eye = (b['eyeL'].mean(0) + b['eyeR'].mean(0)) / 2; ang = np.radians(9 - 1.5 - 3); R = np.array([[1, 0, 0], [0, np.cos(ang), -np.sin(ang)], [0, np.sin(ang), np.cos(ang)]])
E0 = np.array([-.0007, 1.5962, .0507]); s = np.array([1.04, .955, .97]); tf = lambda p: (np.asarray(p) - E0) * s @ R.T + eye + np.array([0, .003, -.004])
V = tf(u); N = normals(V, T2)
np.savez(f'{W}/brain.npz', V=V, T=T2, N=N, reg=r, depth=depth, edge=edge, stem=tf([[-.0007, 1.548, -.036]])[0], jn=['x'], jh=np.zeros((1, 3)))
print('verts', len(V), 'tris', len(T2), 'per region', dict(zip(REG, np.bincount(r, minlength=12).tolist())), V.min(0).round(3), V.max(0).round(3), 'stem', tf([[-.0007, 1.548, -.036]])[0].round(3))
h = b['V'][b['V'][:, 1] > 1.62]; t = cKDTree(h); dd, ii = t.query(V[V[:, 1] > 1.66]); nn = b['N'][b['V'][:, 1] > 1.62][ii]; ins = ((h[ii] - V[V[:, 1] > 1.66]) * nn).sum(1); print('min depth under the skin mm', (np.percentile(ins, [0, 1, 5, 50]) * 1000).round(1))
