"""m-learn's money claims (05, 06) with own features and trees, one minute-kline source: cost as NQ's 2021-26 average share, and as each year's own share.
python -X utf8 check_m_learn_trees.py <kline folder> <horizon min> <folder with lightgbm>"""
import sys; sys.path.append(sys.argv[3]); H = int(sys.argv[2])
import io, contextlib, numpy as np, lightgbm as lgb, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): import check_m_learn as M
D, P, F, Y = M.D, M.P, M.F, M.Y; hr = D.t % 1440/1440*2*np.pi; D["P_s"], D["P_k"] = np.sin(hr), np.cos(hr); P = P+["P_s", "P_k"]; y = D[f"y{H}"].to_numpy(); yr, t = D.yr.to_numpy(), D.t.to_numpy()
SD = {2021: 17.2, 2022: 22.2, 2023: 14.3, 2024: 18.5, 2025: 26.2, 2026: 32.4}; ic = {}
for nm, C in (("price", P), ("price+flow", P+F)):
    X = D[C].to_numpy("f4"); s = np.full(len(D), np.nan)
    for a in range(2021, 2027):
        m = (yr < a) & (t < t[yr == a].min()-1500-H) & (y != 0); b = lgb.train(dict(objective="binary", learning_rate=.06, num_leaves=31, min_data_in_leaf=2000, feature_fraction=.7, lambda_l2=10, verbose=-1, num_threads=2, seed=0, max_bin=63), lgb.Dataset(X[m], (y[m] > 0)*1), 150); s[yr == a] = b.predict(X[yr == a], num_threads=2)-.5
    ic[nm] = M.show(f"trees {H} min {nm}", M.z(pd.Series(s, D.index))*Y[H]); g = b.feature_importance("gain"); print("   most used:", [(C[i], round(float(g[i]/g.sum()), 2)) for i in np.argsort(-g)[:4]])
    for q in (.9, .99):
        J = []
        for e in (False, True):
            i = np.flatnonzero((D.eth == e).to_numpy() & np.isfinite(s)); a = np.abs(s[i]); th = pd.Series(a).rolling(8640, min_periods=8640).quantile(q).shift(1).to_numpy(); last = -1
            for r in i[a > th]:
                if t[r] >= last: J.append(r); last = t[r]+H
        J = np.array(J); g = np.sign(s[J])*y[J]*1e4; s5 = D.s5.to_numpy()[J]*1e4; Q = yr[J]
        for c, k in (("average share", s5*1.45/22.2), ("each year's own share", s5*1.45/np.array([SD[v] for v in Q]))):
            n = pd.Series(g-k); print(f"   strongest {1-q:.0%} n {len(J)} right {(g > 0).mean():.1%} gross {g.mean():+.2f} | cost, {c}: {k.mean():.2f}, net {n.mean():+.2f} t {M.luck(n, D.day.to_numpy()[J]):.1f} |", " ".join(f"{v:+.2f}" for v in n.groupby(Q).mean()))
d = ic["price+flow"]-ic["price"]; print(f"   flow adds {d.mean():+.4f} t by day {M.luck(d, D.day[M.test]):.1f} |", " ".join(f"{v:+.4f}" for v in d.groupby(D.yr[M.test]).mean()))
