"""the luck bar alone, importable (same code as real.py, 5-day blocks, seed 28)"""
import pickle
from engine import *
from run import IDS, price
_m = Mkt(); _R = pickle.load(open(os.path.join(HERE, "cache.pkl"), "rb"))
_dd = None; _V = []
for _r in IDS:
    _dd, v = daily(_m, price(_m, _R[_r])); _V.append(v)
M = np.array(_V); qo = _dd <= SPAN["2021-25"][1]; q6 = ~qo
PICK = json.load(open(os.path.join(HERE, "stage1.json")))["pick"]; b3 = sum(M[IDS.index(r)] for r in PICK); bo, b6 = b3[qo].sum(), b3[q6].sum()


def luck(copies, N, seed=28):
    rng = np.random.default_rng(seed + copies); F = []
    for _ in range(N):
        O, S6 = [], []
        for _ in range(copies):
            W = []
            for q in (qo, q6):
                D = M[:, q] - M[:, q].mean(1, keepdims=True); n = D.shape[1]; st = rng.integers(0, n - 5, n // 5 + 1)
                W.append(D[:, (st[:, None] + np.arange(5)).ravel()[:n]])
            O.append(W[0]); S6.append(W[1].sum(1))
        o, s6 = np.vstack(O), np.concatenate(S6); sh = o.mean(1) / o.std(1); got = []
        for r in sorted(np.flatnonzero((o.sum(1) > 0) & (s6 > 0)), key=lambda r: -sh[r]):
            if all(np.corrcoef(o[r], o[g])[0, 1] < .30 for g in got): got.append(r)
            if len(got) == 3: break
        F.append((o[got].sum(), s6[got].sum()) if got else (0., 0.))
    F = np.array(F)
    return dict(n=N, mean_old=float(F[:, 0].mean()), mean_26=float(F[:, 1].mean()), p_old=float((F[:, 0] >= bo).mean()), p_26=float((F[:, 1] >= b6).mean()),
                p_total=float((F.sum(1) >= bo + b6).mean()), p_both=float(((F[:, 0] >= bo) & (F[:, 1] >= b6)).mean()))
