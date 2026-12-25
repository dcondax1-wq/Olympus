"""Own rebuild of m-learn's main claims from Binance 1-minute klines: linear forecast with / without buy-sell flow, trained on earlier years only, luck by day and by week.
Also: fade of flow, drift after shocks, 5 s ... 60 s late (only +60 s here), the MNQ-like cost.  python -X utf8 check_m_learn.py <folder with BTCUSDT.npy, ETHUSDT.npy>"""
import sys, os, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); W = sys.argv[1]; HS = (1, 5, 15, 60)
def rs(x, n): c = np.cumsum(np.r_[0., x]); r = np.full(len(x), np.nan); r[n-1:] = c[n:]-c[:-n]; return r
def coin(c):
    x = np.load(f"{W}/{c}.npy"); x = x[np.unique(x[:, 0], return_index=True)[1]]; T = (x[:, 0]//60000).astype("i8"); full = np.arange(T[0], T[-1]+1); y = np.full((len(full), 6), np.nan); y[T-T[0]] = x[:, 1:]
    miss = np.isnan(y[:, 3]); cl = pd.Series(y[:, 3]).ffill().to_numpy(); o, h, l = (np.where(miss, cl, y[:, k]) for k in (0, 1, 2)); v, b = (np.nan_to_num(y[:, k]) for k in (4, 5)); L = np.log(cl); r = np.r_[0, np.diff(L)]
    sg = pd.Series(r**2).rolling(1440, 700).mean().to_numpy()**.5; D = {}; im = 2*b-v; i = np.arange(4320, len(full)-65); i = i[(full[i]+1) % 5 == 0]
    for w in (1, 5, 15, 60, 240): D[f"P_r{w}"] = rs(r, w)/sg/w**.5; q = rs(im, w)/np.maximum(rs(v, w), 1e-9); D[f"F_i{w}"] = q/pd.Series(q).rolling(1440, 700).std().to_numpy()
    for w in (5, 60, 240): H, B = pd.Series(h).rolling(w).max().to_numpy(), pd.Series(l).rolling(w).min().to_numpy(); D[f"P_c{w}"] = (2*cl-H-B)/np.maximum(H-B, 1e-12)
    d = pd.DataFrame({k: np.clip(z[i], -5, 5) for k, z in D.items()}); lo = np.log(o)
    for k in HS: d[f"y{k}"] = lo[i+1+k]-lo[i+1]
    d["late"] = lo[i+7]-lo[i+2]; d["sg"] = sg[i]; d["s5"] = pd.Series(rs(r, 5)).rolling(43200, 5000).std().to_numpy()[i]; d["t"] = full[i]+1; d["eth"] = c[0] == "E"; return d.dropna()
D = pd.concat([coin("BTCUSDT"), coin("ETHUSDT")], ignore_index=True); D["yr"] = (D.t.to_numpy()*60).astype("datetime64[s]").astype("datetime64[Y]").astype(int)+1970; D["day"] = D.t//1440; D["wk"] = D.day//7
z = lambda s: D.assign(q=s).groupby(["yr", "eth"]).q.transform(lambda x: (x.rank()-x.rank().mean())/x.rank().std())
Y = {k: z(D[f"y{k}"]/D.sg) for k in HS}; test = D.yr >= 2021
def luck(p, g):
    e = p-p.mean(); u = e.groupby(g).sum(); return p.mean()/((u**2).sum()**.5/len(p))
def show(n, p): p = p[test]; print(n, f"rank corr {p.mean():+.4f} t by day {luck(p, D.day[test]):.1f}, by week {luck(p, D.wk[test]):.1f} |", " ".join(f"{a:+.3f}" for a in p.groupby(D.yr[test]).mean())); return p
P = [c for c in D if c[:2] == "P_"]; F = [c for c in D if c[:2] == "F_"]; keep = {}
for k in HS:
    pr = {}
    for nm, C in (("price", P), ("price+flow", P+F)):
        s = pd.Series(np.nan, D.index); X = D[C].to_numpy(); yy = np.sign(D[f"y{k}"].to_numpy())
        for a in range(2021, 2027): m = (D.yr < a).to_numpy() & (D.t.to_numpy() < D.t[D.yr == a].min()-1500); s[D.yr == a] = X[(D.yr == a).to_numpy()] @ np.linalg.lstsq(X[m], yy[m], rcond=None)[0]
        keep[nm, k] = s; pr[nm] = show(f"{k:2d} min {nm:10s}", z(s)*Y[k])
    e = pr["price+flow"]-pr["price"]; print(f"       flow adds {e.mean():+.4f} t by day {luck(e, D.day[test]):.1f} |", " ".join(f"{a:+.4f}" for a in e.groupby(D.yr[test]).mean()))
f = D.F_i5-(D.F_i5@D.P_r5)/(D.P_r5@D.P_r5)*D.P_r5; p = show("flow beyond price, next 5 min", z(f)*Y[5]); g = p.groupby([D.yr[test], D.day[test]]).mean(); print("   yearly t:", " ".join(f"{a:.1f}" for a in g.groupby(level=0).apply(lambda x: x.mean()/x.std()*len(x)**.5)))
s = keep["price+flow", 5]; cost = 1.45/22.2*D.s5*1e4; a = s.abs()
for q in (.9, .99):
    th = a[test].groupby([D.yr, D.eth]).transform(lambda x: x.quantile(q)); m = a[test] > th; m = m[m].index; g = np.sign(s[m])*D.y5[m]*1e4; L = np.sign(s[m])*D.late[m]*1e4; n = g-cost[m]
    print(f"strongest {1-q:.0%}: n {len(m)} right {(g > 0).mean():.1%} gross {g.mean():+.2f} bp, 60 s late {L.mean():+.2f}, cost {cost[m].mean():.2f}, net {n.mean():+.2f} t {luck(n, D.day[m]):.1f} |", " ".join(f"{b:+.2f}" for b in n.groupby(D.yr[m]).mean()))
et = pd.to_datetime(D.t*60, unit="s", utc=True).dt.tz_convert("America/New_York"); us = (et.dt.dayofweek < 5) & (et.dt.hour*60+et.dt.minute).between(600, 900); r5 = D.P_r5
for nm, w in (("24 h", test), ("US 10-15", test & us)):
    for lo_, hi_ in ((0, 1), (1, 2), (2, 3), (3, 9)):
        m = w & (abs(r5) >= lo_) & (abs(r5) < hi_); print(f"{nm}: last 5 min moved {lo_}-{hi_} sigma, n {m.sum()}: drift WITH it, sigma units:", " ".join(f"{k}m {(np.sign(r5)*D[f'y{k}']/D.sg)[m].mean():+.3f} (t {luck((np.sign(r5)*D[f'y{k}']/D.sg)[m], D.day[m]):.1f})" for k in HS[1:]))
q = pd.read_csv(R+"/data/NQ_5m.csv").drop_duplicates("time"); t = pd.to_datetime(q.time, unit="s", utc=True).dt.tz_convert("America/New_York"); h = t.dt.hour*60+t.dt.minute; mv = q.close-q.open; mv = mv[(h >= 570) & (h < 960)]; print("NQ day session 5-min move, points:", {int(a): (round(b.std(), 1), round(b.abs().mean(), 1)) for a, b in mv.groupby(t.dt.year)}, "(sd, mean size)")
hi, lo_ = q.high.rolling(12).max(), q.low.rolling(12).min(); loc = (2*q.close-hi-lo_)/(hi-lo_).clip(lower=.25); nx = q.open.shift(-2)-q.open.shift(-1); ok = (q.time.shift(-2)-q.time == 600) & (q.time-q.time.shift(11) == 3300); dy = t.dt.strftime("%Y-%m-%d"); per = np.where(dy < "2026-01-01", "2021-25", np.where(dy < "2026-07-23", "2026 to Jul 22", "Jul 23 on"))
for nm, w in (("all hours", ok), ("day session", ok & h.between(570, 950))):
    for a in ("2021-25", "2026 to Jul 22", "Jul 23 on"):
        m = w & (per == a); x = pd.Series(-(loc[m].rank()-loc[m].rank().mean())/loc[m].rank().std()*((nx[m].rank()-nx[m].rank().mean())/nx[m].rank().std())); print(f"NQ, fade the place in the last hour's range, next 5 min, {nm}, {a}: rank corr {x.mean():+.4f} t {luck(x, dy[m]):.1f}")
