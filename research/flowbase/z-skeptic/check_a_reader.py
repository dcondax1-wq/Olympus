"""Own grading of a-reader. The key only says which day, minute and side-flip a case is; the outcome is recomputed from OTHER files:
data/NQ_1m.csv for NQ, Binance 1-minute klines for crypto.  python -X utf8 check_a_reader.py <key.json> <answers.json> <folder with BTCUSDT.npy>"""
import sys, os, json, hashlib, numpy as np, pandas as pd
R_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); raw = open(sys.argv[1]).read(); K = json.loads(raw); A = json.load(open(sys.argv[2]))
print("key sha256", hashlib.sha256(raw.encode()).hexdigest()[:16], "cases", len(K))
d = pd.read_csv(R_+"/data/NQ_1m.csv").drop_duplicates("time").sort_values("time"); NQ = d[["time", "open", "high", "low", "close"]].to_numpy(float); X = {}
for s in ("BTCUSDT", "ETHUSDT"): x = np.load(f"{sys.argv[3]}/{s}.npy")[:, :5]; x[:, 0] //= 1000; X[s] = x[np.argsort(x[:, 0], kind="stable")]
rows = []
for i, k in sorted(K.items()):
    if k["mkt"] == "NQ": M = NQ; t0 = pd.Timestamp(k["day"], tz="America/New_York")+pd.Timedelta(minutes=k["slot"]); t1 = pd.Timestamp(k["day"], tz="America/New_York")+pd.Timedelta(hours=16)
    else: M = X[k["sym"]]; t0 = pd.Timestamp(k["day"], tz="UTC")+pd.Timedelta(minutes=5*k["slot"]); t1 = pd.Timestamp(k["day"], tz="UTC")+pd.Timedelta(days=1)
    a, z = np.searchsorted(M[:, 0], [t0.timestamp(), t1.timestamp()]); b = M[a-65:a]
    if b[0, 0] != t0.timestamp()-3900 or z-a < 5: rows.append((i, k["mkt"], k["day"], np.nan, np.nan, np.nan, np.nan)); continue
    b = b.reshape(13, 5, 5); h, l, c = b[:, :, 2].max(1), b[:, :, 3].min(1), b[:, 4, 4]; R = 2*np.mean(np.maximum(h[1:], c[:-1])-np.minimum(l[1:], c[:-1])); f = M[a:z]; e = f[0, 1]
    u, w = f[:, 2] >= e+R, f[:, 3] <= e-R; ku, kw = (q.argmax() if q.any() else 9999 for q in (u, w)); g = 0 if ku == kw < 9999 else 1 if ku < kw else -1 if kw < ku else (f[-1, 4]-e)/R
    rows.append((i, k["mkt"], k["day"], R, g*k["m"], (c[-1]-c[-7])/R*k["m"], e))
T = pd.DataFrame(rows, columns="id mkt day R g r6 px".split()).set_index("id"); kg = pd.Series({i: k["g"] for i, k in K.items()}); ky = pd.Series({i: k["y"] for i, k in K.items()}); ok = T.g.notna() & (T.g != 0); T = T[ok]
print("cases I could price myself", len(T), "| same side first as the lane's key", f"{((T.g > 0) == (ky[T.index] == 1)).mean():.1%}", {m: f"{((x.g > 0) == (ky[x.index] == 1)).mean():.1%}" for m, x in T.groupby("mkt")})
T["pack"] = T.index.str[:3]; y = (T.g > 0)*1.
def se(v, k): z = (v-v.mean()).groupby(k).sum(); return np.sqrt((z**2).sum())/len(v)
for arm in A:
    p = pd.Series({i: A[arm][i]["p"]/100 for i in T.index}); v = .25-(p-y)**2; s = np.sign(p-.5); q = s != 0; hit = ((s > 0) == (y > 0))[q]*1.
    n = T.mkt == "NQ"; usd = ((s*T.g*T.R)*2-2.9)[n]; cf = (p-.5).abs()[n]; best = [usd[cf.add(pd.Series(np.random.default_rng(j).random(n.sum())*1e-6, cf.index)).nlargest(60).index].mean() for j in range(300)]
    print(f"{arm:6s} Brier {((p-y)**2).mean():.4f} | better than 50/50 by {v.mean():+.4f}, t by day {v.mean()/se(v, T.day):.1f}, by pack {v.mean()/se(v, T.pack):.1f} | right {hit.mean():.1%} (day range +-{1.96*se(hit, T.day[q]):.1%}, pack +-{1.96*se(hit, T.pack[q]):.1%}) | NQ boldest 60 ${np.mean(best):+.0f} | all NQ calls ${usd[s[n] != 0].mean():+.1f} | lean with last 30 min {np.corrcoef(p, T.r6)[0,1]:+.2f}, outcome {np.corrcoef(y, T.r6)[0,1]:+.2f}")
    if arm != "flow": w = (P0-y)**2-(p-y)**2; print(f"       better than flow by {w.mean():+.4f}, t by day {w.mean()/se(w, T.day):.1f}, by pack {w.mean()/se(w, T.pack):.1f}")
    else: P0 = p
