"""Is the 'same setup without flow' control of m-crypto fair? Split one setup by labels that mean nothing, by plain price, and by flow; difference before costs.
Also: one minute late, on the same signals.  python -X utf8 check_m_crypto_sib.py <folder with the .npy files and trades.pkl>"""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
import check_m_crypto as C
W = C.W; NS = 12
def job(a):
    coin, sess = a; Ds = C.days(coin, sess); mr = np.array([np.median(x[:, 2]-x[:, 3]) for _, _, x in Ds]); rng = np.random.default_rng(C.SH[sess]+len(coin)+ord(coin[0])); out = []
    for q in range(20, len(Ds)):
        day, m, x = Ds[q]; o, h, l, c, v, b = x[:, 1:].T; d = 2*b-v; tau = np.median(mr[q-20:q])/59; P = [z[2] for z in Ds[q-5:q]]; n = len(o)
        vw = np.cumsum((h+l+c)/3*v)/np.maximum(np.cumsum(v), 1e-9); up = np.where((c > o) & (c > vw), 1, np.where((c < o) & (c < vw), -1, 0)); w = (m >= 600) & (m <= 930) & (up != 0)
        T = lambda f: np.percentile(np.concatenate([f(y) for y in P]), 99); big = v >= T(lambda y: y[:, 5]); fl = up*d >= T(lambda y: abs(2*y[:, 6]-y[:, 5])); mv = abs(c-o) >= T(lambda y: abs(y[:, 4]-y[:, 1]))
        S = [("V: strong flow | heavy volume without it", w & fl, w & big & ~fl), ("V: heavy volume, big move | without big move", w & big & mv, w & big & ~mv)]
        i = np.arange(65, n); r = np.r_[0, np.diff(c)]; cs, c2, cv = (np.r_[0, np.cumsum(y)] for y in (r, r*r, v)); sg = np.sqrt(np.maximum((c2[i]-c2[i-60])/60-((cs[i]-cs[i-60])/60)**2, 0)); r5 = c[i]-c[i-5]
        k = (m[i] >= 600) & (m[i] <= 900) & (sg > 0) & (abs(r5) >= 3*5**.5*sg) & (cv[i+1]-cv[i-4] >= 2*(cv[i-5]-cv[i-65])/12); sh = np.r_[np.zeros(65, bool), k]; sd = np.r_[np.zeros(65, int), np.sign(r5).astype(int)]
        for j in range(NS): z = rng.random(n) < .5; S += [(f"V: coin {j}", w & big & z, w & big & ~z), (f"D08: coin {j}", sh & z, sh & ~z)]
        for name, y1, y0 in S:
            s = sd if name[0] == "D" else up
            for tag, y in ((1, y1), (0, y0)):
                for i in np.flatnonzero(y):
                    st = l[max(0, i-4):i+1].min()-tau if s[i] > 0 else h[max(0, i-4):i+1].max()+tau; t = C.sim(o, h, l, c, m, i, s[i], st, tau)
                    if t: out.append((name, tag, day, t[0])); break
    return out
def diff(x):
    a, b = x[x.tag == 1], x[x.tag == 0]; u = pd.concat([pd.Series((a.g-a.g.mean()).values/len(a), a.day), pd.Series(-(b.g-b.g.mean()).values/len(b), b.day)]).groupby(level=0).sum(); e = a.g.mean()-b.g.mean(); return e, e/np.sqrt((u**2).sum()), len(a), len(b)
if __name__ == "__main__":
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(job, [(c, s) for s in C.SH for c in ("BTCUSDT", "ETHUSDT")], chunksize=1), []), columns="name tag day g".split())
    R = {k: diff(x) for k, x in A.groupby("name")}
    for f in ("V: coin", "D08: coin"): z = np.array([v[:2] for k, v in R.items() if k.startswith(f)]); print(f, NS, "meaningless labels: mean difference", z[:, 0].mean().round(4), "range", z[:, 0].min().round(3), z[:, 0].max().round(3), "| t beyond 2:", int((abs(z[:, 1]) > 2).sum()))
    [print(k, "%+.3f R, t %.1f, trades %d / %d" % v) for k, v in R.items() if "coin" not in k]
    T = pd.read_pickle(W+"/trades.pkl"); T["us"] = np.where(T.sess == "US", "US", "other")
    for (k, u), x in T[T.rule.isin(["D08", "S10 flow", "S10 volume only"])].groupby(["rule", "us"]): print("late:", k, u, f"on time {x.g.mean():+.3f} | late, trades still possible {x.gl.mean():+.3f} | late, missed ones as 0 {x.gl.fillna(0).mean():+.3f} | missed {x.gl.isna().mean():.1%}, they made {x.g[x.gl.isna()].mean():+.2f}")
