"""Own rebuild of m-crypto from Binance's 1-minute klines (price, volume, taker buys): D08 as written, S10 with the minute's net flow in place of big trades,
and twins of both that never look at buying or selling.  python -X utf8 check_m_crypto.py <folder with BTCUSDT.npy, ETHUSDT.npy>"""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
W = sys.argv[1] if len(sys.argv) > 1 else "."
SH = {"US": 0, "EU": 390, "ASIA": 810}      # minutes added so the session opens at 09:30
def days(coin, sess):
    x = np.load(f"{W}/{coin}.npy"); x = x[np.argsort(x[:, 0], kind="stable")]; x = x[np.r_[True, np.diff(x[:, 0]) > 0]]
    t = pd.to_datetime(x[:, 0], unit="ms", utc=True).tz_convert("America/New_York").tz_localize(None)+pd.Timedelta(minutes=SH[sess])
    m = (t.hour*60+t.minute).to_numpy(); k = (m >= 570) & (m < 960) & (t.dayofweek < 5); x, m = x[k], m[k]; d = t[k].normalize().to_numpy()
    u, i = np.unique(d, return_index=True); return [(str(a)[:10], m[p:q], x[p:q]) for a, p, q in zip(u, i, np.r_[i[1:], len(x)]) if q-p >= 385]
def sim(o, h, l, c, m, i, s, stop, tau, late=0):
    j = i+1+late
    if j >= len(o) or m[j] >= 955: return None
    f = o[j]+s*tau; R = (f-stop)*s
    if R < 4*tau: return None
    tg = f+2*s*R; e = np.flatnonzero(m[j:] >= 955); z = j+e[0] if len(e) else len(o); O, H, L = o[j:z], h[j:z], l[j:z]
    a = (L <= stop) if s > 0 else (H >= stop); b = (H >= tg) if s > 0 else (L <= tg); ka = a.argmax() if a.any() else 10**9; kb = b.argmax() if b.any() else 10**9
    if ka <= kb and ka < 10**9: px = O[ka] if ka > 0 and (O[ka]-stop)*s <= 0 else stop
    elif kb < 10**9: px = tg
    else: px = o[z] if z < len(o) else c[-1]
    g = (px-o[j])*s/R; return g, g-5.8*tau/R
def job(a):
    coin, sess = a; Ds = days(coin, sess); mr = np.array([np.median(x[:, 2]-x[:, 3]) for _, _, x in Ds]); out = []
    for q in range(20, len(Ds)):
        day, m, x = Ds[q]; o, h, l, c, v, b = x[:, 1:].T; d = 2*b-v; tau = np.median(mr[q-20:q])/59; n = len(o); P = Ds[q-5:q]
        vw = np.cumsum((h+l+c)/3*v)/np.maximum(np.cumsum(v), 1e-9); up = np.where((c > o) & (c > vw), 1, np.where((c < o) & (c < vw), -1, 0)); w = (m >= 600) & (m <= 930)
        T = lambda f, p=99: np.percentile(np.concatenate([f(y[:, 1], y[:, 4], y[:, 5], 2*y[:, 6]-y[:, 5]) for _, _, y in P]), p)
        S = {"S10 flow": w & (up*d >= T(lambda O, C, V, D: abs(D))), "S10 price only": w & (up != 0) & (abs(c-o) >= T(lambda O, C, V, D: abs(C-O))),
             "S10 volume only": w & (up != 0) & (v >= T(lambda O, C, V, D: V)), "S10 no size at all": w & (up != 0)}
        S = {k: (y, up) for k, y in S.items()}
        r = np.r_[0, np.diff(c)]; cs, c2, cv, cd = (np.r_[0, np.cumsum(y)] for y in (r, r*r, v, d)); i = np.arange(65, n); sg = np.sqrt(np.maximum((c2[i]-c2[i-60])/60-((cs[i]-cs[i-60])/60)**2, 0))
        r5 = c[i]-c[i-5]; v5 = cv[i+1]-cv[i-4]; base = (cv[i-5]-cv[i-65])/12; sh = (m[i] >= 600) & (m[i] <= 900) & (sg > 0) & (abs(r5) >= 3*5**.5*sg); hv = (base > 0) & (v5 >= 2*base); fl = (cd[i+1]-cd[i-4])/np.maximum(v5, 1e-9)*np.sign(r5)
        full = lambda y: np.r_[np.zeros(65, bool), y]; sd = np.r_[np.zeros(65, int), np.sign(r5).astype(int)]
        S |= {"D08": (full(sh & hv & (fl >= .3)), sd), "D08 no flow line": (full(sh & hv), sd), "D08 flow NOT one-sided": (full(sh & hv & (fl < .3)), sd), "D08 price shock only": (full(sh), sd)}
        for k, (y, s) in S.items():
            for i in np.flatnonzero(y):
                st = l[max(0, i-4):i+1].min()-tau if s[i] > 0 else h[max(0, i-4):i+1].max()+tau; z = sim(o, h, l, c, m, i, s[i], st, tau)
                if z:
                    y1 = sim(o, h, l, c, m, i, s[i], st, tau, 1) or (np.nan, np.nan); out.append((k, coin[:3], sess, day, m[i], s[i], *z, *y1)); break
    return out
if __name__ == "__main__":
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(job, [(c, s) for s in SH for c in ("BTCUSDT", "ETHUSDT")], chunksize=1), []), columns="rule coin sess day m side g r gl rl".split())
    A.to_pickle(W+"/trades.pkl"); y = A.day.str[:4].astype(int); A["era"] = np.where(y <= 2022, "20-22", np.where(y <= 2024, "23-24", "25-26"))
    def t(v, k): z = (v-v.mean()).groupby(k).sum(); return v.mean()/(np.sqrt((z**2).sum())/len(v))
    pf = lambda r: r[r > 0].sum()/-r[r < 0].sum()
    for u in (True, False):
        print("US session" if u else "EU + ASIA")
        for k, x in A[(A.sess == "US") == u].groupby("rule", sort=False):
            key = x.day+x.sess; print(f"  {k:24s} n {len(x):5d} | R before {x.g.mean():+.3f} (t {t(x.g, key):.1f}) after {x.r.mean():+.3f} (t {t(x.r, key):.1f}) PF {pf(x.r):.2f} | 1 min late after {x.rl.mean():+.3f} |", " ".join(f"{e} {z.r.mean():+.3f}" for e, z in x.groupby("era")), "|", " ".join(f"{e} {z.r.mean():+.3f}" for e, z in x.groupby("coin")), "| both coins same day, same side", f"{x.groupby(['day','sess']).side.agg(lambda q: len(q)==2 and abs(q.sum())==2).mean():.0%}")
    def se(v, k): z = (v-v.mean()).groupby(k).sum(); return np.sqrt((z**2).sum())/len(v)
    print("what the flow line adds to a D08 shock (one-sided minus not one-sided), before costs; then D08 by era")
    for nm, x in (("US", A[A.sess == "US"]), ("EU + ASIA", A[A.sess != "US"]), ("all", A)):
        a, b = x[x.rule == "D08"], x[x.rule == "D08 flow NOT one-sided"]; q = pd.concat([a.assign(w=(a.g-a.g.mean())/len(a)), b.assign(w=-(b.g-b.g.mean())/len(b))]); s = np.sqrt((q.groupby(q.day+q.sess).w.sum()**2).sum()); e = a.g.mean()-b.g.mean()
        print(f"  {nm}: {e:+.3f} R, t {e/s:.1f} | D08 after costs", " ".join(f"{k} {v.r.mean():+.3f} (t {t(v.r, v.day+v.sess):.1f})" for k, v in a.groupby("era")))
