"""Learned exit v2 (DESIGN.md ADDENDUM v2): expected-R models. Score = -(predicted final R - R of leaving now); the policy
leaves when score > m (m = 0 / 0.10 / 0.25 / 0.50 R). Plus the v1 classifiers at 0.85 / 0.90 / 0.95 (flagged post-v1)."""
from __future__ import annotations

import numpy as np

import learn as LN

MARGINS = (0.0, 0.10, 0.25, 0.50)
HIGH = (0.85, 0.90, 0.95)
DEFAULT = 0.25
CLIP = 10.0


class EVGBT(LN.GBT):
    """Same trees as learn.GBT, squared loss (regression). predict() returns the SCORE = -predicted dR."""

    def fit(self, X, y, w):
        W = w / w.sum() * len(w)
        self.edges = []
        for f in range(X.shape[1]):
            self.edges.append(np.unique(np.quantile(X[:, f], np.linspace(0, 1, self.bins + 1)[1:-1])))
        B = self._bin(X)
        self.f0 = float((W * y).sum() / W.sum())
        F = np.full(len(y), self.f0)
        self.trees = []
        import collections
        self.use = collections.Counter()
        nb = self.bins + 1
        for _ in range(self.n_trees):
            g = W * (F - y)
            tree = self._grow(B, g, W.copy(), W, np.arange(len(y)), 0, nb)
            self.trees.append(tree)
            F += self.lr * self._pred_tree(tree, B)
        return self

    def predict(self, X):
        B = self._bin(X)
        F = np.full(len(X), self.f0)
        for tr in self.trees:
            F += self.lr * self._pred_tree(tr, B)
        return -F


class EVLIN:
    def __init__(self, lam=1.0):
        self.lam = lam

    def fit(self, X, y, w):
        self.mu = (X * w[:, None]).sum(0) / w.sum()
        sd = np.sqrt(((X - self.mu) ** 2 * w[:, None]).sum(0) / w.sum())
        self.sd = np.where(sd > 1e-9, sd, 1.0)
        Z = np.c_[np.ones(len(X)), (X - self.mu) / self.sd]
        W = w / w.sum() * len(w)
        reg = np.full(Z.shape[1], self.lam)
        reg[0] = 0.0
        self.b = np.linalg.solve((Z * W[:, None]).T @ Z + np.diag(reg) + 1e-9 * np.eye(Z.shape[1]), Z.T @ (W * y))
        return self

    def predict(self, X):
        Z = np.c_[np.ones(len(X)), (X - self.mu) / self.sd]
        return -(Z @ self.b)


def dR_of(keys, rows, trades):
    out = np.empty(len(keys))
    for i, k in enumerate(keys):
        t = trades[k[0]]
        now_rc = (rows[k]["now_pts"] - t["now_cost"]) / t["risk"]
        out[i] = np.clip(t["final_rc"] - now_rc, -CLIP, CLIP)
    return out


def sources(keys, X, y, w, mon, tk, tday, rows, trades, say, names):
    LN.MODELS["EVGBT"] = lambda: EVGBT()
    LN.MODELS["EVLIN"] = lambda: EVLIN()
    dR = dR_of(keys, rows, trades)
    say(f"v2 target dR: weighted mean {np.average(dR, weights=w):+.3f} R, median {np.median(dR):+.3f} R")
    src = {}
    for m in ("EVGBT", "EVLIN"):
        src[m], last = LN.walk_forward(keys, X, dR, w, mon, tk, tday, m)
        if last:
            mdl = last["model"]
            src[m + "_explain"] = ({names[f]: round(c / max(1, sum(mdl.use.values())), 3) for f, c in mdl.use.most_common()}
                                   if isinstance(mdl, EVGBT) else
                                   {"intercept(-)": round(float(mdl.b[0]), 3)} | {names[i]: round(float(b), 3) for i, b in enumerate(mdl.b[1:])})
        sc = np.array(list(src[m].values()))
        say(f"{m}: {len(sc)} rows scored; share of rows with predicted dR < 0: {float((sc > 0).mean()):.3f}")
    src["PLACEBO"], _ = LN.walk_forward(keys, X, dR, w, mon, tk, tday, "EVGBT", shuffle=True)
    return src


def options():
    o = [(f"{m} m{mg:.2f}", m, mg) for m in ("EVGBT", "EVLIN") for mg in MARGINS]
    o += [(f"{m} {th:.2f}", m, th) for m in ("GBT", "LOGIT") for th in HIGH]
    return o
