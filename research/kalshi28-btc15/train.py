"""python train.py DIR  -> DIR/pred.npz (model chance for every row from 2026 on), DIR/model.txt; frozen: windows before 2026 train, Jan - Aug 2026 stop"""
import sys, numpy as np, lightgbm as lgb, datetime as dt
from scipy.special import ndtr, logit
D = sys.argv[1] + "/"; F = np.load(D + "feat.npz"); W = np.load(D + "win.npz"); X, w, m = F["X"], F["w"], F["m"]; y = W["y"][w].astype(np.float32); c = W["close"][w]
U = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp(); base = logit(np.clip(ndtr(F["z"]), .005, .995)); good = np.isfinite(X).all(1)
tr, va = good & (c < U(2026, 1, 1)), good & (c >= U(2026, 1, 1)) & (c < U(2026, 9, 1)); P = dict(objective="binary", learning_rate=.04, num_leaves=31, min_data_in_leaf=4000, feature_fraction=.7, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, num_threads=3, verbose=-1, seed=28)
dtr = lgb.Dataset(X[tr], y[tr], init_score=base[tr]); dva = lgb.Dataset(X[va], y[va], init_score=base[va], reference=dtr)
b = lgb.train(P, dtr, 800, valid_sets=[dva], callbacks=[lgb.early_stopping(40), lgb.log_evaluation(50)]); b.save_model(D + "model.txt"); sel = good & (c >= U(2026, 1, 1)); p = 1 / (1 + np.exp(-(base[sel] + b.predict(X[sel], raw_score=True))))
np.savez(D + "pred.npz", p=p.astype(np.float32), base=ndtr(F["z"][sel]).astype(np.float32), close=c[sel], m=m[sel], y=y[sel], X=X[sel]); ll = lambda q, t: -np.mean(np.where(t > 0, np.log(np.clip(q, 1e-4, 1)), np.log(np.clip(1 - q, 1e-4, 1))))
v = c[sel] < U(2026, 9, 1); print("Jan-Aug 2026: log loss base %.5f model %.5f | Brier base %.5f model %.5f | rounds %d" % (ll(ndtr(F["z"][va]), y[va]), ll(p[v], y[sel][v]), np.mean((ndtr(F["z"][va]) - y[va]) ** 2), np.mean((p[v] - y[sel][v]) ** 2), b.best_iteration))
from build import NAMES
print(sorted(zip((b.feature_importance("gain") / b.feature_importance("gain").sum()).round(3), NAMES), reverse=True)[:12])
