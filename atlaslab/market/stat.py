"""Small numpy statistics shared by the market side (no scipy / sklearn on this machine)."""
from __future__ import annotations

import math

import numpy as np

SEED = 7


def norm_sf2(z):
    """Two-sided normal p value."""
    return np.vectorize(lambda x: math.erfc(abs(x) / math.sqrt(2)) if math.isfinite(x) else 1.0)(np.asarray(z, float))


def bh(p):
    """Benjamini-Hochberg adjusted p (false discovery rate)."""
    p = np.asarray(p, float)
    o = np.argsort(p)
    q = p[o] * len(p) / np.arange(1, len(p) + 1)
    out = np.empty(len(p))
    out[o] = np.minimum(1, np.minimum.accumulate(q[::-1])[::-1])
    return out


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    out = np.empty(len(p))
    out[o] = np.minimum(1, np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))))
    return out


def rank(x):
    """Average ranks of the finite values, nan kept."""
    x = np.asarray(x, float)
    out, ok = np.full(len(x), np.nan), np.isfinite(x)
    u, inv, cnt = np.unique(x[ok], return_inverse=True, return_counts=True)
    out[ok] = (np.cumsum(cnt) - (cnt - 1) / 2)[inv]
    return out


def spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 20:
        return float("nan"), int(ok.sum())
    x, y = rank(a[ok]), rank(b[ok])
    if x.std() == 0 or y.std() == 0:
        return float("nan"), int(ok.sum())
    return float(np.corrcoef(x, y)[0, 1]), int(ok.sum())


def boot_ci(x, stat=np.mean, n=2000, seed=SEED):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 5:
        return [None, None]
    r = np.random.default_rng(seed)
    s = stat(x[r.integers(0, len(x), (n, len(x)))], axis=1)
    return [round(float(v), 4) for v in np.percentile(s, [2.5, 97.5])]


def block_perm(n, block, rng):
    """A random order of the sessions that keeps blocks of neighbours together, so clusters of wild days stay clusters."""
    off = int(rng.integers(0, block))
    starts = np.arange(-off, n, block)
    idx = np.concatenate([np.arange(max(0, s), min(n, s + block)) for s in rng.permutation(starts)])
    return idx


def diff_p(x, mask, n=2000, block=10, seed=SEED):
    """Mean of x where mask minus mean elsewhere, with a two-sided block-shuffle p. -> (diff, p, n_in)."""
    x, mask = np.asarray(x, float), np.asarray(mask, bool)
    ok = np.isfinite(x)
    x, mask = x[ok], mask[ok]
    k = int(mask.sum())
    if k < 10 or len(x) - k < 10:
        return None, None, k
    d = x[mask].mean() - x[~mask].mean()
    rng = np.random.default_rng(seed)
    tot, hits = x.sum(), 0
    for _ in range(n):
        s = x[block_perm(len(x), block, rng)][mask].sum()
        hits += abs(s / k - (tot - s) / (len(x) - k)) >= abs(d) - 1e-12
    return float(d), (hits + 1) / (n + 1), k


def r4(x, k=4):
    if x is None:
        return None
    x = float(x)
    return round(x, k) if math.isfinite(x) else None
