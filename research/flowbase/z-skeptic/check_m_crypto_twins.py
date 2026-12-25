"""Is m-crypto's price-twin control fair? The same control on rules that never look at who bought. They have no flow, so 'flow adds' must be zero.
python -X utf8 check_m_crypto_twins.py <folder with BTCUSDT.npy, ETHUSDT.npy and trades.pkl from check_m_crypto.py>"""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
import check_m_crypto as C
W = C.W; RULES = ["D08", "D08 no flow line", "D08 flow NOT one-sided", "D08 price shock only", "S10 flow", "S10 volume only", "S10 price only"]
def job(a):
    coin, sess = a; Ds = [z for z in C.days(coin, sess) if len(z[1]) == 390]; mr = np.array([np.median(x[:, 2]-x[:, 3]) for _, _, x in Ds]); n = len(Ds)
    tau = np.array([np.nan]*20+[np.median(mr[q-20:q])/59 for q in range(20, n)]); P = np.stack([x[:, 1:5] for _, _, x in Ds])/tau[:, None, None]; V = np.stack([x[:, 5] for _, _, x in Ds]); O, H, L, Cl = P.transpose(2, 0, 1)
    lag = lambda k: Cl-np.concatenate([np.repeat(O[:, :1], k, 1), Cl[:, :-k]], 1); hi, lo = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1); F = np.stack([Cl-O, lag(5), lag(30), Cl-O[:, :1], (2*Cl-hi-lo)/np.maximum(hi-lo, 1e-9)], 2)
    Lv = np.stack([np.log((V[q]+1)/(np.median(V[max(0, q-5):q], 0).mean()+1 if q else 1)) for q in range(n)]); m = Ds[0][1]; ix = {z[0]: q for q, z in enumerate(Ds)}; dn = np.array([z[0] for z in Ds], dtype="datetime64[D]").astype(int)
    T = pd.read_pickle(W+"/trades.pkl"); T = T[(T.coin == coin[:3]) & (T.sess == sess) & T.rule.isin(RULES)]; out = []
    for r in T.itertuples():
        q = ix.get(r.day)
        if q is None or q < 21: continue
        i = r.m-570; s = r.side; st = L[q, i-4:i+1].min()-1 if s > 0 else H[q, i-4:i+1].max()+1; dist = (O[q, i+1]-st)*s
        a, b = max(20, np.searchsorted(dn, dn[q]-45)), np.searchsorted(dn, dn[q]+46); u, v = max(0, i-30), min(384, i+30)+1; days = np.r_[a:q, q+1:b]; Q = F[days, u:v].reshape(-1, 5); w = Lv[days, u:v].ravel(); sd = Q.std(0)+1e-9; res = []
        for vol in (0, 1):
            E = np.concatenate([(((sg*Q-s*F[q, i])/sd)**2).sum(1)+vol*((w-Lv[q, i])/w.std())**2*4 for sg in (1, -1)]); g, used = [], set()
            for z in np.argsort(E)[:60]:
                sg = 1 if z < len(w) else -1; z %= len(w); d, k = days[z//(v-u)], u+z % (v-u)
                if d in used: continue
                y = C.sim(O[d], H[d], L[d], Cl[d], m, k, sg, O[d, k+1]-sg*dist, 1.)
                if y: g.append(y[0]); used.add(d)
                if len(g) == 5: break
            res.append(np.mean(g) if g else np.nan)
        out.append((r.rule, sess, r.day, r.g, *res))
    return out
if __name__ == "__main__":
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(job, [(c, s) for s in C.SH for c in ("BTCUSDT", "ETHUSDT")], chunksize=1), []), columns="rule sess day g tw twv".split()).dropna()
    for k in RULES:
        x = A[A.rule == k]; key = x.day+x.sess; o = []
        for nm in ("tw", "twv"):
            d = x.g-x[nm]; z = (d-d.mean()).groupby(key).sum(); u = x.sess == "US"; o.append(f"{d.mean():+.3f} (t {d.mean()/(np.sqrt((z**2).sum())/len(d)):.1f}; US {d[u].mean():+.3f}, other {d[~u].mean():+.3f})")
        print(f"{k:24s} n {len(x)} R before {x.g.mean():+.3f} | adds over the lane's price twins {o[0]} | over twins matched on volume too {o[1]}")
