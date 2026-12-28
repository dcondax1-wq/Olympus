"""python drift.py DIR  -> DIR/push2.npz (the big exam: trained before Jun 2025): expected move to the settlement in units of the volatility left (follow-up A). Needs feat.npz (build.py), win.npz, spot.npz"""
import sys, numpy as np, lightgbm as lgb, datetime as dt
from build import NAMES, grid
D = sys.argv[1] + "/"; F = np.load(D + "feat.npz"); W = np.load(D + "win.npz"); X, w, m = F["X"], F["w"], F["m"]; c = W["close"][w]; U = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp(); T = m - 40 / 60
z = np.load(D + "spot.npz")["t"]; t0 = int(z[0] // 900 * 900); n = int((z[-1] - t0) // 60 + 1); hs, ls, _, _, ws = grid("spot.npz", t0, n); C = (c - t0) // 60
sig = np.exp(X[:, NAMES.index("s1440")]) * np.exp(X[:, NAMES.index("s60_1440")]); s15 = sig                     # last hour's volatility per minute
y = np.clip((np.log(ws[C - 1]) - ls[C - m - 1]) / (sig * np.sqrt(T)), -5, 5).astype(np.float32); keep = [i for i, k in enumerate(NAMES)]
good = np.isfinite(X).all(1) & np.isfinite(y); tr, va, te = good & (c < U(2025, 6, 1)), good & (c >= U(2025, 6, 1)) & (c < U(2025, 12, 1)), good & (c >= U(2025, 12, 1))
P = dict(objective="l2", learning_rate=.03, num_leaves=15, min_data_in_leaf=8000, feature_fraction=.6, bagging_fraction=.6, bagging_freq=1, lambda_l2=50, num_threads=3, verbose=-1, seed=28); a = lgb.Dataset(X[tr], y[tr]); b = lgb.train(P, a, 600, valid_sets=[lgb.Dataset(X[va], y[va], reference=a)], callbacks=[lgb.early_stopping(40, verbose=False)])
p = b.predict(X[te]); b.save_model(D + "push2.txt"); np.savez(D + "push2.npz", push=p.astype(np.float32), close=c[te], m=m[te]); v = c[te] < U(2027, 1, 1); r = np.corrcoef(p[v], y[te][v])[0, 1]
print("rounds", b.best_iteration, "| Dec 2025 - Dec 2026 correlation push / real move %.4f" % r, "| size of the push (1 sd) %.3f" % p.std()); g = b.feature_importance("gain"); print(sorted(zip((g / g.sum()).round(3), NAMES), reverse=True)[:8])
for q in (.02, .05, .1, .2): k = v & (abs(p) >= q); print("  push over", q, "share %.2f" % (k.sum() / v.sum()), "real move that way %.3f" % (np.sign(p[k]) * y[te][k]).mean())
