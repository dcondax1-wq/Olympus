"""Own rebuild of b-stops: sweeps of real levels, round hundreds and arbitrary prices.  python -X utf8 check_b_stops.py
Control here = a grid of non-round prices, a different one from the lane's. Compared inside side x hour x volatility cells; ranges by trade day."""
import os, json, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); D = R+"/data/"
d = pd.read_csv(D+"NQ_5m.csv").drop_duplicates("time").sort_values("time"); t = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
d["e"] = (t.dt.hour*60+t.dt.minute-1080) % 1440; d["day"] = (t+pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"); d = d[d.e < 1380].reset_index(drop=True)
o, h, l, c, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")); n = len(d); e = d.e.to_numpy(); T = d.time.to_numpy()
days, first, di = np.unique(d.day, return_index=True, return_inverse=True); last = np.r_[first[1:], n]; end = last[di]
gap = np.zeros(n)
for r in json.load(open(D+"NQ_rolls.json"))["rolls"]: gap[T < r["switch_t"]] += r["gap"]
sw = sorted(r["switch_t"] for r in json.load(open(D+"NQ_rolls.json"))["rolls"]); con = np.searchsorted(sw, T, side="right")
tr = np.maximum(h-l, np.maximum(abs(h-np.r_[c[0], c[:-1]]), abs(l-np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).rolling(14).mean().shift(1).to_numpy()
rg = pd.Series([h[a:b].max()-l[a:b].min() for a, b in zip(first, last)]).rolling(14).mean().shift(1).to_numpy(); adr = rg[di]
med = d.assign(v=v).groupby("e").v.transform(lambda s: s.rolling(20, min_periods=10).median().shift(1)).to_numpy(); vr = np.log(v/med); seam = (d.day >= "2026-10-17") & (d.day < "2026-11-16"); vr[seam.to_numpy()] = np.nan
from numpy.lib.stride_tricks import sliding_window_view as sv
pad = lambda x, k: np.concatenate([x, np.full(k, np.nan)])
def outcome(i, s, P):
    """i bars, s +1 up / -1 down, P level"""
    K = 156; x = np.minimum(i[:, None]+np.arange(K), n-1); bad = i[:, None]+np.arange(K) >= end[i][:, None]; S = s[:, None]
    H = np.where(S > 0, h[x], -l[x]); L = np.where(S > 0, l[x], -h[x]); C = c[x]*S; H[bad] = -1e18; L[bad] = 1e18; C[bad] = 1e18; q = P*s
    far = (H[:, :12].max(1)-q)/atr[i]; back = (C[:, :6] <= q[:, None]).any(1); c0 = C[:, 0][:, None]; b = .1*adr[i][:, None]
    U, W = H[:, 1:] >= c0+b, L[:, 1:] <= c0-b; fu = np.where(U.any(1), U.argmax(1), 999); fw = np.where(W.any(1), W.argmax(1), 999)
    go = np.where(fu < fw, 1., np.where(fw < fu, 0., np.nan)); C2 = np.where(bad, np.nan, c[x]*S); usd = (C2[:, 12]-o[np.minimum(i+1, n-1)]*s)*2-2.9
    return pd.DataFrame(dict(i=i, s=s, far=np.minimum(far, 10), back=back*1., go=go, vol=vr[i], with_usd=usd, fade_usd=-usd-5.8, day=di[i], con=con[i], y=T[i] >= 1767225600))
ok = (e <= 1315) & np.isfinite(adr) & np.isfinite(atr) & (np.arange(n)-first[di] >= 12)
RM = {s: pd.Series(h if s > 0 else -l).rolling(12).max().shift(1).to_numpy() for s in (1, -1)}
def grid(off, step=100):
    out = []
    for s in (1, -1):
        X = (h if s > 0 else -l)-.25; F = np.maximum(RM[s], o*s); g = gap*s; a = F-g; b = X-g; f0 = off if s > 0 else (-off) % step
        k = np.floor((a-f0)/step+1e-9)+1
        for m in range(4):
            p = f0+(k+m)*step; z = ok & (p <= b+1e-9) & (p > a-1e-9+(p == a)*0); i = np.flatnonzero(z & (p > RM[s]-g-.25+1e-9)); out.append(outcome(i, np.full(len(i), s), (p[i]+g[i])*s))
    return pd.concat(out)
G = {f: grid(f) for f in range(0, 100, 5)}
print("ending: farther in 60 min (ATR) / back in 30 min / log volume; 2021-25 and 2026")
for y in (False, True):
    z = pd.DataFrame({f: g[g.y == y][["far", "back", "vol", "go", "with_usd", "fade_usd"]].mean() for f, g in G.items()}).T
    print(["2021-25", "2026"][y], "00:", z.loc[0].round(3).to_dict(), "| others mean", z.drop(0).mean().round(3).to_dict(), "| rank of 00 of 20: far", int((z.far > z.far[0]).sum()+1), "back (low)", int((z.back < z.back[0]).sum()+1), "vol", int((z.vol > z.vol[0]).sum()+1))
rng = np.random.default_rng(4); va = atr/adr; ed = np.nanquantile(va, [.25, .5, .75]); hb = np.digitize(e, [480, 660, 930, 990, 1200])
def diff(A, B, m, nb=500):
    A, B = A[A[m].notna()], B[B[m].notna()]; ca, cb = ((q.s > 0).to_numpy()*24+hb[q.i]*4+np.digitize(va[q.i], ed) for q in (A, B)); nd = len(days)
    a1, a0, b1, b0 = (np.zeros((nd, 48)) for _ in range(4)); np.add.at(a1, (A.day, ca), A[m]); np.add.at(a0, (A.day, ca), 1); np.add.at(b1, (B.day, cb), B[m]); np.add.at(b0, (B.day, cb), 1)
    use = np.flatnonzero(a0.sum(1)+b0.sum(1)); W = np.vstack([np.ones(len(use)), rng.multinomial(len(use), np.ones(len(use))/len(use), nb)])
    x1, x0, y1, y0 = (W@k[use] for k in (a1, a0, b1, b0)); good = (x0 > 0) & (y0 > 0); w = np.where(good, x0, 0); f = (w*(x1/np.maximum(x0, 1)-y1/np.maximum(y0, 1))).sum(1)/w.sum(1)
    p = 2*min((f[1:] <= 0).mean(), (f[1:] >= 0).mean()); return f"{f[0]:+.3f} [{np.percentile(f[1:],2.5):+.3f} {np.percentile(f[1:],97.5):+.3f}] p {max(p, 1/nb):.3f}"
ctl = pd.concat([G[f] for f in (15, 35, 40, 60, 65, 85)])
print("round hundred minus other prices"); [print("  ", ["2021-25", "2026"][y], m, diff(G[0][G[0].y == y], ctl[ctl.y == y], m)) for y in (False, True) for m in ("far", "back", "vol", "go", "with_usd")]
g0 = G[0].groupby("con")[["far", "back", "vol"]].mean()-ctl.groupby("con")[["far", "back", "vol"]].mean(); print("   contract stretches where 00 is farther / back less / more volume:", int((g0.far > 0).sum()), int((g0.back < 0).sum()), int((g0.vol > 0).sum()), "of", len(g0))
def named():
    out = {k: [] for k in ("PD", "ON", "AS", "LO")}
    for k in range(1, len(days)):
        a, b = first[k], last[k]; E = e[a:b]; p = lambda m: a+int(np.searchsorted(E, m))
        for ty, x, y, z in (("PD", first[k-1], last[k-1], a), ("ON", a, p(930), p(930)), ("AS", p(120), p(360), p(360)), ("LO", p(480), p(660), p(660))):
            if y-x < 3 or z >= b: continue
            for s in (1, -1):
                P = h[x:y].max() if s > 0 else -l[x:y].min(); H = (h if s > 0 else -l)[z:b]; q = np.flatnonzero(H >= P+.25)
                if len(q):
                    i = z+q[0]
                    if ok[i] and o[i]*s <= P and RM[s][i] < P+.25: out[ty].append((i, s, P))
    return {k: outcome(np.array([x[0] for x in w]), np.array([x[1] for x in w]), np.array([x[2]*x[1] for x in w])) for k, w in out.items()}
N = named(); allN = pd.concat(N.values()).drop_duplicates(["i", "s"])
for y in (False, True):
    q, r = allN[allN.y == y], ctl[ctl.y == y]; print(["2021-25", "2026"][y], "first sweeps of named levels n", len(q), "| back", round(q.back.mean(), 3), "other prices", round(r.back.mean(), 3), "| goes on", round(q.go.mean(), 3), "other", round(r.go.mean(), 3), "| $ go with", round(q.with_usd.mean(), 2), "fade at once", round(q.fade_usd.mean(), 2))
    for m in ("back", "go", "vol", "with_usd"): print("    named minus other", m, diff(q, r, m))
    print("    prior day volume", diff(N["PD"][N["PD"].y == y], r, "vol"), "| Asia back", diff(N["AS"][N["AS"].y == y], r, "back"))
print("heavy volume only (log volume above the 2021-25 upper third of named sweeps): back in 30 min, named minus other")
cut = allN[~allN.y].vol.quantile(2/3)
for y in (False, True): print("  ", ["2021-25", "2026"][y], diff(allN[(allN.y == y) & (allN.vol > cut)], ctl[(ctl.y == y) & (ctl.vol > cut)], "back"))
