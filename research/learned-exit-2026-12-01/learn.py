"""Learned exit: shared parts (DESIGN.md next to this file). PAPER RESEARCH ONLY, numpy only.

- MarketFeats: per 5m bar features of the NQ1! 5m continuous series (data/NQ_5m.csv via engine.lit.Market), known at the
  bar's close (no look-ahead).
- Policy: the hook the research simulators call at each decision point. mode "record" stores a row (features + the price of
  leaving now); mode "apply" looks the row's walk-forward probability up and says exit / hold.
- GBT (depth 3) and LOGIT (L2) models; walk_forward() trains on trades before each month and predicts that month.
"""
from __future__ import annotations

import collections
import datetime as dt

import numpy as np

FEATS = ["open_r", "mfe_r", "bars", "tgt_atr", "ema_slope", "ema_side", "mom3", "vwap_side", "tod", "atr_reg", "sess",
         "lon", "ny", "be"]
ATLAS_EXTRA = ["m_ema", "m_md", "m_sr"]
THRESH = (0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80)
MIN_TRADES = 150


def ema(x, n):
    a = 2.0 / (n + 1.0)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


class MarketFeats:
    """Market-side features per 5m bar j (bar open time t[j], close time t[j] + 300)."""

    def __init__(self, M):
        t = np.asarray(M.t, np.int64)
        h, l, c = (np.asarray(a, float) for a in (M.h, M.l, M.c))
        v = np.asarray(M.v, float)
        atr = np.asarray(M.atr, float)
        e20 = ema(c, 20)
        self.t, self.c, self.atr = t, c, atr
        lag = lambda a, k: np.r_[np.full(k, np.nan), a[:-k]]  # noqa: E731
        self.slope = (e20 - lag(e20, 3)) / atr
        self.side = (c - e20) / atr
        self.mom = (c - lag(c, 3)) / atr
        di = np.asarray(M.day_of)
        tp = (h + l + c) / 3.0
        pv, vv = np.zeros(len(c)), np.zeros(len(c))
        starts = np.r_[0, np.flatnonzero(di[1:] != di[:-1]) + 1]
        ends = np.r_[starts[1:], len(c)]
        for s, e in zip(starts, ends):
            pv[s:e] = np.cumsum(tp[s:e] * v[s:e])
            vv[s:e] = np.cumsum(v[s:e])
        vwap = np.where(vv > 0, pv / np.maximum(vv, 1e-9), c)
        self.vwap = (c - vwap) / atr
        cs = np.r_[0.0, np.cumsum(atr)]
        n = 1380
        idx = np.arange(len(c))
        lo = np.maximum(0, idx - n)
        cnt = idx - lo
        prior = np.where(cnt > 0, (cs[idx] - cs[lo]) / np.maximum(cnt, 1), atr)
        self.reg = atr / prior
        self.mod = (np.asarray(M.mod, int) + 5) % 1440  # minutes ET at the bar CLOSE

    def j_of_close(self, tc):
        """5m bar index whose close time is tc, or None (gap)."""
        j = int(np.searchsorted(self.t, tc - 300))
        if j < len(self.t) and self.t[j] == tc - 300:
            return j
        return None

    def row(self, tc, d, open_r, mfe_r, bars, tgt_pts, be):
        j = self.j_of_close(tc)
        if j is None:
            return None
        a = self.atr[j]
        mod = int(self.mod[j])
        lon = 1.0 if 120 <= mod < 480 else 0.0
        ny = 1.0 if 480 <= mod < 1080 else 0.0
        sess = 2.0 if ny else 1.0 if lon else 0.0
        return [open_r, mfe_r, bars, tgt_pts / a, d * self.slope[j], d * self.side[j], d * self.mom[j], d * self.vwap[j],
                float(mod), self.reg[j], sess, lon, ny, 1.0 if be else 0.0]


class Policy:
    """mode 'record': store rows; mode 'apply': exit when the stored probability > thr. Keys: (trade key, decision index)."""

    def __init__(self, MF, extra=None):
        self.MF = MF
        self.mode = "record"
        self.rows = {}          # (tkey, k) -> dict(x, now_pts, tc)
        self.prob = {}          # (tkey, k) -> p
        self.thr = 0.5
        self.extra = extra or []
        self.fired = []

    def at(self, tkey, k, tc, d, open_r, mfe_r, bars, tgt_pts, be, now_pts):
        if self.mode == "off":
            return False
        if self.mode == "record":
            x = self.MF.row(tc, d, open_r, mfe_r, bars, tgt_pts, be)
            if x is not None and all(np.isfinite(x)):
                ex = self.extra(tkey) if callable(self.extra) else list(self.extra)
                self.rows[(tkey, k)] = {"x": x + list(ex), "now_pts": float(now_pts), "tc": int(tc)}
            return False
        p = self.prob.get((tkey, k))
        if p is not None and p > self.thr:
            self.fired.append((tkey, k))
            return True
        return False


# ======================================================================================= models
class Logit:
    def __init__(self, lam=1.0, iters=60):
        self.lam, self.iters = lam, iters

    def fit(self, X, y, w):
        self.mu = (X * w[:, None]).sum(0) / w.sum()
        sd = np.sqrt(((X - self.mu) ** 2 * w[:, None]).sum(0) / w.sum())
        self.sd = np.where(sd > 1e-9, sd, 1.0)
        Z = np.c_[np.ones(len(X)), (X - self.mu) / self.sd]
        b = np.zeros(Z.shape[1])
        W = w / w.sum() * len(w)
        reg = np.full(Z.shape[1], self.lam)
        reg[0] = 0.0
        for _ in range(self.iters):  # Newton / IRLS
            p = 1.0 / (1.0 + np.exp(-np.clip(Z @ b, -30, 30)))
            g = Z.T @ (W * (p - y)) + reg * b
            Hm = (Z * (W * p * (1 - p))[:, None]).T @ Z + np.diag(reg) + 1e-9 * np.eye(len(b))
            step = np.linalg.solve(Hm, g)
            b -= step
            if np.abs(step).max() < 1e-7:
                break
        self.b = b
        return self

    def predict(self, X):
        Z = np.c_[np.ones(len(X)), (X - self.mu) / self.sd]
        return 1.0 / (1.0 + np.exp(-np.clip(Z @ self.b, -30, 30)))


class GBT:
    """Gradient-boosted trees, logistic loss, depth 3, histogram splits (quantile bins from the training rows)."""

    def __init__(self, n_trees=100, lr=0.05, depth=3, min_leaf=20.0, bins=32, lam=1.0):
        self.n_trees, self.lr, self.depth, self.min_leaf, self.bins, self.lam = n_trees, lr, depth, min_leaf, bins, lam

    def _bin(self, X):
        B = np.empty(X.shape, np.int16)
        for f in range(X.shape[1]):
            B[:, f] = np.searchsorted(self.edges[f], X[:, f], side="right")
        return B

    def fit(self, X, y, w):
        W = w / w.sum() * len(w)  # weights in row units so min_leaf is in rows
        self.edges = []
        for f in range(X.shape[1]):
            q = np.unique(np.quantile(X[:, f], np.linspace(0, 1, self.bins + 1)[1:-1]))
            self.edges.append(q)
        B = self._bin(X)
        p0 = float(np.clip((W * y).sum() / W.sum(), 1e-4, 1 - 1e-4))
        self.f0 = np.log(p0 / (1 - p0))
        F = np.full(len(y), self.f0)
        self.trees = []
        self.use = collections.Counter()
        nb = self.bins + 1
        for _ in range(self.n_trees):
            p = 1.0 / (1.0 + np.exp(-F))
            g = W * (p - y)
            hs = W * p * (1 - p)
            tree = self._grow(B, g, hs, W, np.arange(len(y)), 0, nb)
            self.trees.append(tree)
            F += self.lr * self._pred_tree(tree, B)
        return self

    def _leaf(self, g, hs):
        return {"v": float(-g.sum() / (hs.sum() + self.lam))}

    def _grow(self, B, g, hs, W, idx, dep, nb):
        if dep >= self.depth or W[idx].sum() < 2 * self.min_leaf:
            return self._leaf(g[idx], hs[idx])
        G, Hh = g[idx].sum(), hs[idx].sum()
        parent = G * G / (Hh + self.lam)
        best = (0.0, None, None)
        for f in range(B.shape[1]):
            bf = B[idx, f]
            gs = np.bincount(bf, g[idx], nb)
            hh = np.bincount(bf, hs[idx], nb)
            ww = np.bincount(bf, W[idx], nb)
            gl, hl, wl = np.cumsum(gs)[:-1], np.cumsum(hh)[:-1], np.cumsum(ww)[:-1]
            gr, hr, wr = G - gl, Hh - hl, W[idx].sum() - wl
            ok = (wl >= self.min_leaf) & (wr >= self.min_leaf)
            if not ok.any():
                continue
            gain = np.where(ok, gl ** 2 / (hl + self.lam) + gr ** 2 / (hr + self.lam) - parent, -np.inf)
            b = int(np.argmax(gain))
            if gain[b] > best[0]:
                best = (float(gain[b]), f, b)
        if best[1] is None:
            return self._leaf(g[idx], hs[idx])
        f, b = best[1], best[2]
        self.use[f] += 1
        m = B[idx, f] <= b
        return {"f": f, "b": b, "l": self._grow(B, g, hs, W, idx[m], dep + 1, nb),
                "r": self._grow(B, g, hs, W, idx[~m], dep + 1, nb)}

    def _pred_tree(self, tree, B):
        out = np.empty(len(B))
        stack = [(tree, np.arange(len(B)))]
        while stack:
            nd, idx = stack.pop()
            if "v" in nd:
                out[idx] = nd["v"]
                continue
            m = B[idx, nd["f"]] <= nd["b"]
            stack.append((nd["l"], idx[m]))
            stack.append((nd["r"], idx[~m]))
        return out

    def predict(self, X):
        B = self._bin(X)
        F = np.full(len(X), self.f0)
        for tr in self.trees:
            F += self.lr * self._pred_tree(tr, B)
        return 1.0 / (1.0 + np.exp(-F))


MODELS = {"GBT": lambda: GBT(), "LOGIT": lambda: Logit()}


def month_of(day):
    return str(day)[:7]


def build_xy(rows, trades):
    """rows: {(tkey, k): {...}}; trades: {tkey: {"day", "final_rc", "risk", "now_cost"}} (live results, costed).
    Returns arrays (keys list, X, y, w, month, tkey list)."""
    keys = sorted(k for k in rows if k[0] in trades)
    n_per = collections.Counter(k[0] for k in keys)
    X = np.array([rows[k]["x"] for k in keys], float)
    y = np.empty(len(keys))
    w = np.empty(len(keys))
    mon = []
    for i, k in enumerate(keys):
        t = trades[k[0]]
        now_rc = (rows[k]["now_pts"] - t["now_cost"]) / t["risk"]
        y[i] = 1.0 if t["final_rc"] < now_rc - 1e-12 else 0.0
        w[i] = 1.0 / n_per[k[0]]
        mon.append(month_of(t["day"]))
    return keys, X, y, w, np.array(mon), [k[0] for k in keys]


def walk_forward(keys, X, y, w, mon, tk, trade_day, model, shuffle=False, seed=7, log=None):
    """For every month M with rows: train on rows of trades whose day < first day of M (>= MIN_TRADES trades), predict M.
    trade_day: {tkey: day}. Returns {key: p}, {month: last model}."""
    out, last = {}, {}
    months = sorted(set(mon))
    tdays = np.array([str(trade_day[t]) for t in tk])
    rng = np.random.default_rng(seed)
    for M in months:
        first = M + "-01"
        tr = tdays < first
        ntr = len(set(np.array(tk, dtype=object)[tr])) if tr.any() else 0
        if ntr < MIN_TRADES:
            continue
        yy = y[tr].copy()
        if shuffle:
            yy = rng.permutation(yy)
        mdl = MODELS[model]().fit(X[tr], yy, w[tr])
        te = mon == M
        p = mdl.predict(X[te])
        for kk, pp in zip(np.array(keys, dtype=object)[te], p):
            out[tuple(kk)] = float(pp)
        last["model"] = mdl
        last["month"] = M
        if log:
            log(f"  {model}{' shuffled' if shuffle else ''} {M}: train {ntr} trades / {int(tr.sum())} rows, "
                f"test {int(te.sum())} rows, mean p {p.mean():.2f}")
    return out, last


def explain(mdl, names):
    if isinstance(mdl, GBT):
        tot = sum(mdl.use.values()) or 1
        return {names[f]: round(c / tot, 3) for f, c in mdl.use.most_common()}
    return {"intercept": round(float(mdl.b[0]), 3)} | {names[i]: round(float(b), 3) for i, b in enumerate(mdl.b[1:])}


def sessions_months(days):
    return len(set(month_of(d) for d in days))


def today():
    return dt.date.today().isoformat()
