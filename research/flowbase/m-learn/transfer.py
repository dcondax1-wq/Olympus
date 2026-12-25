"""The carry-over test. python transfer.py <scratch> crypto  -> walk-forward on crypto 5m bars, picks the primary, freezes the models (frozen.json + frozen_T_*.txt)
                          python transfer.py <scratch> nq      -> THE ONE LOOK at the NQ sessions (refuses to run twice)"""
import sys, os, json, hashlib, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from feats import klines, price_flow, rsum
from wf import fit_L, fit_T, years, ystart
from stats import nw, zr, auc, holm
HERE = os.path.dirname(os.path.abspath(__file__)); KS = (1, 3, 12)
KW = dict(W=[1, 3, 12, 48], hs=[1, 12, 48], hl=(12, 288))

def crypto(S, coin):
    d, miss = klines(S, coin); t = d.index.to_numpy(); s = (-t[0]) % 5; n = (len(t) - s) // 5; f = lambda k: d[k].to_numpy()[s:s + 5 * n].reshape(n, 5)
    o, h, l, c, v, b = f("o")[:, 0], f("h").max(1), f("l").min(1), f("c")[:, -1], f("usd").sum(1), f("buy").sum(1); P, F, _, sg = price_flow(o, h, l, c, v, b, None, **KW)
    X = pd.DataFrame({**{f"P_{k}": x for k, x in P.items()}, **{f"F_{k}": x for k, x in F.items()}}).astype("f4"); X["t"] = t[s:s + 5 * n:5] + 5; X["sg"] = sg; X["coin"] = coin[:3]
    for k in KS: y = np.full(n, np.nan); y[:-1 - k] = np.log(o[1 + k:] / o[1:-k]); X[f"y{k}"] = y
    bad = rsum(miss[s:s + 5 * n].reshape(n, 5).sum(1).astype(float), 48) > 0; return X[~bad & (np.arange(n) > 600) & X.y12.notna().to_numpy()]

def score(m, X):  return m(X.to_numpy("f4"))
def sets(X): return {"PF": [c for c in X if c[:2] in ("P_", "F_")], "P": [c for c in X if c[:2] == "P_"]}

def run_crypto(S):
    D = pd.concat([crypto(S, c) for c in ("BTCUSDT", "ETHUSDT")], ignore_index=True); t = D.t.to_numpy(); yr = years(t); eth = (D.coin == "ETH").to_numpy(); ST = sets(D); res, fz = {}, {}
    end = int(np.datetime64("2026-07-20", "m").astype("int64"))
    for k in KS:
        y = D[f"y{k}"].to_numpy(); yz = np.full(len(D), np.nan)
        for Y in range(2021, 2027):
            for e in (0, 1): m = (yr == Y) & (eth == e); yz[m] = zr((y / D.sg.to_numpy())[m])
        for nm, C in ST.items():
            X = D[C].to_numpy("f4")
            for M, fit in (("L", fit_L), ("T", lambda a, b: fit_T(a, b, 4))):
                pr = np.full(len(D), np.nan); a = []
                for Y in range(2021, 2027):
                    q = np.where((t < ystart(Y) - 2 * 1440 - 61) & (y != 0))[0]; te = np.where(yr == Y)[0]; s = fit(X[q], (y[q] > 0).astype(int))(X[te])
                    for e in (0, 1): m = eth[te] == e; pr[te[m]] = zr(s[m]) * yz[te[m]]; a.append(auc(s[m], y[te[m]]))
                ok = np.isfinite(pr); d = pd.Series(pr[ok]).groupby(t[ok] // 1440).mean(); m_, tt, p = nw(d); key = f"{M}_{nm}_{k * 5}"
                res[key] = dict(ic=round(float(np.nanmean(pr)), 4), t=round(tt, 2), p=p, auc=round(float(np.mean(a)), 4), years={str(Y): round(float(np.nanmean(pr[yr == Y])), 4) for Y in range(2021, 2027)}); print(key, res[key], flush=True)
                q = np.where((t < end) & (y != 0))[0]
                if M == "L": f = fit(X[q], (y[q] > 0).astype(int)); x0 = np.zeros((1, len(C)), "f4"); b0 = f(x0)[0]; fz[key] = dict(cols=C, w=[float(v) for v in (np.array([(np.log(f(np.eye(len(C), dtype="f4")[i:i + 1])[0] / (1 - f(np.eye(len(C), dtype="f4")[i:i + 1])[0])) - np.log(b0 / (1 - b0))) for i in range(len(C))]))], b=float(np.log(b0 / (1 - b0))))
                else:
                    import lightgbm as lgb
                    p_ = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=2000, feature_fraction=0.7, bagging_fraction=0.7, bagging_freq=1, lambda_l2=10, verbose=-1, num_threads=4, seed=0, deterministic=True, max_bin=127)
                    lgb.train(p_, lgb.Dataset(X[q], (y[q] > 0).astype(int)), 300).save_model(f"{S}/frozen_{key}.txt"); fz[key] = dict(cols=C, sha256=hashlib.sha256(open(f"{S}/frozen_{key}.txt", "rb").read()).hexdigest())
    prim = max((k for k in res if "_PF_" in k), key=lambda k: res[k]["t"]); json.dump(dict(primary=prim, trained_to="2026-07-20", crypto_walk_forward=res, models=fz), open(f"{HERE}/frozen.json", "w"), indent=1); print("PRIMARY", prim)

def run_nq(S, out=None):
    out = out or f"{HERE}/nq_look.json"
    if os.path.exists(out): sys.exit("the one NQ look was already taken")
    fz = json.load(open(f"{HERE}/frozen.json")); b = pd.read_pickle(f"{S}/nq.pkl"); b = b[b.day <= "2026-11-26"].sort_values("t").reset_index(drop=True); o, h, l, c = (b[k].to_numpy(float) for k in "ohlc"); t = b.t.to_numpy()
    n = len(b); i = np.arange(n); et = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York"); mm = (et.dt.hour * 60 + et.dt.minute).to_numpy(); ses = (et + pd.Timedelta(hours=6)).dt.date.astype(str).to_numpy()
    seg = np.where(ses < "2026-09-11", 0, np.where(ses > "2026-09-14", 1, -1)); parts = []; sg = np.full(n, np.nan); warm = np.zeros(n, bool)      # amendment 1
    for q in (0, 1):
        m = np.where(seg == q)[0]; P, F, _, s_ = price_flow(o[m], h[m], l[m], c[m], b.vol.to_numpy(float)[m], b.buy.to_numpy(float)[m], None, **KW); sg[m] = s_; warm[m[300:]] = True
        parts.append(pd.DataFrame({**{f"P_{k}": x for k, x in P.items()}, **{f"F_{k}": x for k, x in F.items()}}, index=m))
    X = pd.concat(parts).reindex(i).astype("f4"); big = np.abs(np.log(o[1:] / c[:-1])) > 8 * np.nan_to_num(sg[:-1], nan=1); print("bars", n, "gaps over 8 sigma left in:", [str(et[j + 1])[:16] for j in np.where(big & (seg[1:] >= 0))[0]])
    import lightgbm as lgb; R = {"bars": n, "sessions": int(len(set(ses[warm]))), "excluded": ["2026-09-11", "2026-09-14"], "primary": fz["primary"], "tests": {}}; S0 = {}
    for key, m in fz["models"].items():
        M, st, mins = key.split("_"); k = int(mins) // 5; Z = np.nan_to_num(X[m["cols"]].to_numpy(float))
        if M == "L": s = 1 / (1 + np.exp(-(np.clip(Z, -5, 5) @ np.array(m["w"]) + m["b"])))
        else:
            tx = open(f"{S}/frozen_{key}.txt", "rb").read(); assert hashlib.sha256(tx).hexdigest() == m["sha256"]; s = lgb.Booster(model_str=tx.decode()).predict(X[m["cols"]].to_numpy("f4"))
        ok = warm & (i + 1 + k < n) & (seg[np.minimum(i + 1 + k, n - 1)] == seg); j = np.where(ok)[0]; j = j[t[np.minimum(j + 1 + k, n - 1)] - t[j] == 300 * (1 + k)]; y = o[j + 1 + k] - o[j + 1]; yn = y / (o[j] * sg[j])
        def one(q):
            pr = zr(s[j[q]]) * zr(yn[q]); d = pd.Series(pr).groupby(ses[j[q]]).mean(); mu, tt, p = nw(d, 2); se = d.std() / np.sqrt(len(d)); return dict(n=int(q.sum()), sessions=len(d), ic=round(float(pr.mean()), 4), t=round(tt, 2), p=p, auc=round(auc(s[j[q]], y[q]), 4), smallest_ic_80pct_power=round(float(2.49 * se), 4))
        al = np.ones(len(j), bool); rth = (mm[j] >= 565) & (mm[j] + 5 * k <= 950); r = one(al); r["day_session"] = one(rth); a = np.abs(s[j] - 0.5); th = pd.Series(a).rolling(1380, min_periods=1380).quantile(0.9).shift(1).to_numpy(); last = -1; g, sd = [], []
        for x in np.where(a > th)[0]:
            if t[j[x]] >= last: g.append((1 if s[j[x]] > 0.5 else -1) * y[x]); sd.append(ses[j[x]]); last = t[j[x]] + 300 * k
        g = np.array(g); r["top10"] = dict(trades=len(g), gross_pts=round(float(g.mean()), 2), net_usd_per_micro=round(float(2 * g.mean() - 2.90), 2), p=nw(pd.Series(2 * g - 2.90).groupby(np.array(sd)).sum(), 2)[2]); R["tests"][key] = r; print(key, r, flush=True)
    ks = list(R["tests"]); 
    for kk, a in zip(ks, holm(np.array([R["tests"][q]["p"] for q in ks]))): R["tests"][kk]["holm"] = float(a)
    R["pass"] = bool(R["tests"][fz["primary"]]["p"] < 0.05); json.dump(R, open(out, "w"), indent=1); print("PRIMARY", fz["primary"], R["tests"][fz["primary"]], "PASS" if R["pass"] else "FAIL")

if __name__ == "__main__": (run_crypto if sys.argv[2] == "crypto" else run_nq)(sys.argv[1])
