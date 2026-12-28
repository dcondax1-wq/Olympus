"""python exam.py DIR  -> the exam of PREREG.md section 3 (needs pred.npz, check.json.gz; pick quotes from research/kalshi_edge_K4)"""
import sys, os, json, gzip, numpy as np
from scipy.special import logit, expit
from sklearn.linear_model import LogisticRegression
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1] + "/"; P = dict(np.load(D + "pred.npz")); rng = np.random.default_rng(5); idx = {(int(c), int(m)): i for i, (c, m) in enumerate(zip(P["close"], P["m"]))}
from build import NAMES  # noqa
FE = [NAMES.index(k) for k in ("r1", "r5", "r15", "r60", "bs5", "bp5", "bas5", "prev")]


def load(f):
    R, agree = [], []
    for r in json.load(gzip.open(f)):
        q = {int(x[0]): x for x in r["c"]}; c = int(r["close"]); j = idx.get((c, 5))
        if j is not None: agree.append((r["res"] == "yes") == bool(P["y"][j]))
        for m in range(14, 1, -1):
            i, x, nx = idx.get((c, m)), q.get(c - 60 * m), q.get(c - 60 * (m - 1))
            if i is None or not x or x[1] is None or x[2] is None or not (0 < x[1] < x[2] <= 1): continue
            R.append((c, m, x[1], x[2], P["p"][i], P["base"][i], r["res"] == "yes", nx[1] if nx and nx[1] is not None else np.nan, nx[2] if nx and nx[2] is not None else np.nan, *P["X"][i][FE]))
    a = np.array(R, float); print(os.path.basename(f), "windows", len(set(a[:, 0])), "rows", len(a), "| Binance gives Kalshi's result in %.1f%%" % (100 * np.mean(agree))); return a


def ci(v, day, N=4000):                                                       # mean of v with whole days redrawn
    u, d = np.unique(day, return_inverse=True); s, n = np.bincount(d, v, len(u)), np.bincount(d, minlength=len(u)); i = rng.integers(0, len(u), (N, len(u))); b = s[i].sum(1) / np.maximum(n[i].sum(1), 1); return float(np.mean(v)), float(np.percentile(b, 5)), float(np.percentile(b, 95)), float((b <= 0).mean())


def bets(a, p, margin, later=False, slip=0.0):
    bid, ask = a[:, 2], a[:, 3]; yes = p - ask - .07 * ask * (1 - ask); no = (1 - p) - (1 - bid) - .07 * bid * (1 - bid); side = yes >= no; e = np.where(side, yes, no); px = np.where(side, ask, 1 - bid)
    ok = (e > margin) & (px >= .05) & (px <= .95) & (ask - bid <= .03 + 1e-9) & (a[:, 1] <= 13); o = np.flatnonzero(ok); o = o[np.lexsort((-a[o, 1], a[o, 0]))]; o = o[np.unique(a[o, 0], return_index=True)[1]]
    if later: px = np.where(side, a[:, 8], 1 - a[:, 7])
    win = np.where(side, a[:, 6], 1 - a[:, 6]); x = px[o] + slip; g = win[o] - x - .07 * x * (1 - x); k = np.isfinite(g) & (x < 1); mid = (bid + ask) / 2; fair = np.where(side, mid, 1 - mid)[o]; return g[k], a[o, 0][k] // 86400, x[k], win[o][k], fair[k] - x[k] - .07 * x[k] * (1 - x[k])


def main():
    A, B = load(os.path.join(H, "..", "kalshi_edge_K4", "data", "crypto_BTC.json.gz")), load(D + "check.json.gz"); out = {}; mid = lambda a: (a[:, 2] + a[:, 3]) / 2; L = lambda p: logit(np.clip(p, .003, .997)); day = lambda a: a[:, 0] // 86400
    print("\nSKILL (Brier, lower = better; market minus model above 0 = we know more)")
    for n, a in (("pick", A), ("check", B)):
        for lo, hi in ((14, 11), (10, 7), (6, 4), (3, 2), (14, 2)):
            s = (a[:, 1] <= lo) & (a[:, 1] >= hi); t = a[s]; em, ep, eb = (mid(t) - t[:, 6]) ** 2, (t[:, 4] - t[:, 6]) ** 2, (t[:, 5] - t[:, 6]) ** 2; c = ci(em - ep, day(t)); print(f"  {n:5} {lo:2}-{hi:<2} min left: market {em.mean():.4f} model {ep.mean():.4f} simple {eb.mean():.4f} | market - model {1e4*c[0]:+.1f} ({1e4*c[1]:+.1f} to {1e4*c[2]:+.1f}) /10000")
    f = lambda a: np.c_[L(mid(a)), L(a[:, 4]) - L(mid(a))]; fit = lambda a: LogisticRegression(C=1e6, max_iter=500).fit(f(a), a[:, 6]); dA = day(A); u = np.unique(dA); fold = {d: i % 5 for i, d in enumerate(rng.permutation(u))}; fo = np.array([fold[d] for d in dA]); bA = np.zeros(len(A))
    for k in range(5): bA[fo == k] = fit(A[fo != k]).predict_proba(f(A[fo == k]))[:, 1]
    M = fit(A); w = []
    for _ in range(200): pick = rng.choice(u, len(u)); r = np.concatenate([np.flatnonzero(dA == d) for d in pick]); w.append(fit(A[r]).coef_[0][1])
    print("\nBLEND weight of our model beside Kalshi's price: %.3f (90%% %.3f to %.3f)" % (M.coef_[0][1], *np.percentile(w, [5, 95]))); out["weight"] = [float(M.coef_[0][1]), *map(float, np.percentile(w, [5, 95]))]; bB = M.predict_proba(f(B))[:, 1]
    print("\nBETS (cents a contract after fee, one a window)"); out["bets"] = {}
    for src, pa, pb in (("model", A[:, 4], B[:, 4]), ("blend", bA, bB)):
        for mg in (.01, .03, .05):
            row = []
            for n, a, p in (("pick", A, pa), ("check", B, pb)):
                for kw in ({}, {"slip": .005}, {"later": True}):
                    g, d, x, win, pl = bets(a, p, mg, **kw); c = ci(g, d) if len(g) else (0, 0, 0, 1); row.append((len(g), *[100 * v for v in c[:3]], c[3], 100 * pl.mean() if len(g) else 0, float(x.mean()) if len(g) else 0))
            out["bets"][f"{src} {mg}"] = row; print(f"  {src} {100*mg:.0f}c | " + " || ".join(f"{n}: {r[0]} bets {r[1]:+.2f} ({r[2]:+.1f} to {r[3]:+.1f}) p {r[4]:.3f} luck-only {r[5]:+.2f}; +0.5c slip {s[1]:+.2f}; a minute later {t[1]:+.2f}" for n, (r, s, t) in (("PICK", row[:3]), ("CHECK", row[3:]))))
    print("\nWHAT KALSHI LEAVES OUT (cents of result per 1 normal step of the thing; bar p < .002)"); names = ["move 1m", "move 5m", "move 15m", "move 60m", "buyers spot 5m", "buyers perp 5m", "perp-spot 5m", "last window"]; out["left"] = {}
    for m in (10, 5, 2):
        for k, nm in enumerate(names):
            v = []
            for a in (A, B):
                t = a[a[:, 1] == m]; z = t[:, 9 + k]; z = np.clip((z - np.nanmean(z)) / np.nanstd(z), -4, 4); c = ci(z * (t[:, 6] - mid(t)), day(t)); v += [100 * c[0], 2 * min(c[3], 1 - c[3])]
            out["left"][f"{m} {nm}"] = v; print(f"  {m:2} min left {nm:15} pick {v[0]:+.2f} p {v[1]:.3f} | check {v[2]:+.2f} p {v[3]:.3f}")
    json.dump(out, open(os.path.join(H, "results.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
