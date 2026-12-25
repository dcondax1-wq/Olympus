"""Own rebuild of m-futures' book-imbalance result from the raw snapshots.  python -I check_m_futures.py <folder with CODE.parquet>"""
import sys, os, glob, numpy as np, pandas as pd, pyarrow.parquet as pq
from multiprocessing import Pool
IDX = ("IF", "IM", "IC", "IH")
def one(f):
    k = os.path.basename(f)[:-8]
    t = pq.read_table(f, columns=["time", "a1_p", "a1_v", "b1_p", "b1_v"]).to_pandas(); t = t[(t.a1_p > t.b1_p) & (t.b1_p > 0)].sort_values("time", kind="stable")
    s = (t.time.dt.hour*3600+t.time.dt.minute*60+t.time.dt.second).to_numpy(); L = [(34200, 41400), (46800, 54000)] if k in IDX else [(32400, 36900), (37800, 41400), (48600, 54000)]
    seg = np.full(len(t), -1)
    for i, (a, b) in enumerate(L): seg[(s >= a) & (s < b)] = i
    t = t[seg >= 0]; s = s[seg >= 0]; seg = seg[seg >= 0]           # day session only: a simpler, separate cut from the lane's
    m = pd.DataFrame(dict(day=t.time.dt.normalize().to_numpy(), seg=seg, mn=s//60, mid=(t.a1_p+t.b1_p).to_numpy()/2, sp=(t.a1_p-t.b1_p).to_numpy(), im=((t.b1_v-t.a1_v)/(t.b1_v+t.a1_v)).to_numpy()))
    g = m.groupby(["day", "seg", "mn"]).agg(o=("mid", "first"), c=("mid", "last"), sp0=("sp", "first"), sp1=("sp", "last"), im=("im", "mean")).reset_index()
    D = g.day.unique(); q = g.groupby("day").im.agg(["sum", "count", lambda x: (x*x).sum()]).to_numpy(); sd = {}
    for i in range(5, len(D)): z = q[i-5:i].sum(0); sd[D[i]] = np.sqrt(z[2]/z[1]-(z[0]/z[1])**2)
    g["z"] = g.im/g.day.map(sd).astype(float); R = []
    for h in (1, 5):
        for late in (0, 1):
            e, x = g.shift(-1-late), g.shift(-h-late); ok = (x.day == g.day) & (x.seg == g.seg) & (x.mn == g.mn+h+late) & (e.mn == g.mn+1+late) & (g.z.abs() >= 2)
            d = np.sign(g.z)[ok]; b = 1e4*(x.c-e.o)[ok]/e.o[ok]*d; w = b-1e4*(e.sp0+x.sp1)[ok]/2/e.o[ok]
            R.append(pd.DataFrame(dict(k=k, h=h, late=late, day=g.day[ok], b=b, w=w)))
    return pd.concat(R)
if __name__ == "__main__":
    F = [f for f in sorted(glob.glob(sys.argv[1]+"/*.parquet")) if os.path.getsize(f) > 1e6]
    with Pool(4) as p: A = pd.concat(p.map(one, F))
    A["grp"] = np.where(A.k.isin(IDX), "index", "commodity")
    for (g, h, l), x in A.groupby(["grp", "h", "late"]):
        y = x.b-x.b.mean(); s = y.groupby(x.day).sum(); se = np.sqrt((s**2).sum())/len(x); dm = x.groupby("day").b.mean()
        print(g, "hold", h, "min", "late" if l else "on time", "n", len(x), "bp", round(x.b.mean(), 3), "t by day", round(x.b.mean()/se, 1), "t of day means", round(dm.mean()/dm.std()*len(dm)**.5, 1), "| after spread, no fee", round(x.w.mean(), 2), "| by contract", x.groupby("k").b.mean().round(2).to_dict() if not l and h == 1 else "")
