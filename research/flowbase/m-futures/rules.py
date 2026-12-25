"""m-futures Part B: the frozen rules S01-S11 / D01-D12, imported UNCHANGED, on China futures day sessions (PREREG.md Part B).
usage: python rules.py <minute dir> [--smoke] [--late]"""
import os, sys, glob
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "research", "foundry", "orderflow"), os.path.join(ROOT, "research", "discretion", "d-flow"), HERE]
import of_lab as L, dflow as F
from scan import cl, IDX, FEE
NQVOL = 1047.6; H = [1, 5, 15, 30, 60]
RULES = [s for s in L.STRATS if s != "S08"] + list(F.STRATS)
FAM = dict(S01="DIVERGENCE", S02="ABSORPTION", S03="CONFIRM", S04="EXHAUSTION", S05="CONFIRM", S06="OFI", S07="BOOK", S09="BOOK", S10="LARGE", S11="TRAPPED",
           D01="OFI", D02="ABSORPTION", D03="TOXIC", D04="LARGE", D05="CONFIRM", D06="CONFIRM", D07="FADE", D08="CONFIRM", D09="VALUE", D10="CONFIRM", D11="EXHAUSTION", D12="OFI")

def clock(n):
    m = np.r_[570 + np.arange(n - 120), 840 + np.arange(120)]
    return m // 60 * 100 + m % 60, m

def load(f):
    z = np.load(f); G, has = z["G"], z["has"]; tick = float(z["tick"]); A = {a[2:]: z[a] for a in z.files if a.startswith("x_")}
    fr, fk, fa, fb = z["fp_fr"], z["fp_fk"], z["fp_fa"], z["fp_fb"]
    days, meds, used = [], [], []
    for i in range(G[:, 0].max() + 1):
        ix = np.flatnonzero((G[:, 0] == i) & (G[:, 1] > 0))
        if len(ix) < 200 or has[ix].sum() < 200: continue
        raw = A["vol"][ix]; med = float(np.median(raw))
        prev = meds[-5:]; meds.append(med)
        if len(prev) < 3 or np.median(prev) <= 0: continue
        if med < 0.25 * float(np.median(meds[-11:-1])): continue
        sc = NQVOL / float(np.median(prev)); q = 0.25 / tick
        c = pd.Series(A["c"][ix]).ffill().bfill().to_numpy(); g = lambda k: np.where(has[ix], A[k][ix], np.r_[c[0], c[:-1]])
        hm, m = clock(len(ix)); v = raw * sc; vw = np.where(raw > 0, A["pv"][ix] / np.maximum(raw, 1e-9), c) * q
        a, b = np.searchsorted(fr, [ix[0], ix[-1] + 1]); rr = fr[a:b] - ix[0]; cut = np.flatnonzero(np.diff(rr)) + 1
        fp = {int(r[0]): (k, x, y) for r, k, x, y in zip(np.split(rr, cut), np.split(fk[a:b], cut), np.split(fa[a:b] * sc, cut), np.split(fb[a:b] * sc, cut)) if len(r)}
        book = dict(imb=A["imb1"][ix], imb1=np.nan_to_num(A["imb1"][ix]), ofi=A["ofi"][ix], amax=A["amax"][ix], bmax=A["bmax"][ix])
        D = L.Day(str(z["dates"][i]), "NQ", 1, hm, m * 60, g("o") * q, g("h") * q, g("l") * q, c * q, v, A["d"][ix] * sc, vw, A["big"][ix] * sc, book, fp)
        D.buy, D.sell, D.ntr, D.has_big, D.es = (D.vol + D.d) / 2, (D.vol - D.d) / 2, v.copy(), True, None
        D.q = q; D.spr = float(np.nanmean(A["spr"][ix])); D.sess = G[ix, 1]
        D.fm = (A["fb"][ix] + A["fa"][ix]) / 2; D.lm = (A["lb"][ix] + A["la"][ix]) / 2
        days.append(D)
    return days

def one(a):
    f, late = a; k = os.path.basename(f)[:-4]; days = load(f); by = {D.date: D for D in days}
    if k in ("IH", "IC", "IM"):
        for E in load(os.path.join(os.path.dirname(f), "IF.npz")):
            if E.date in by and by[E.date].n == E.n: by[E.date].es = dict(c=E.c, d=E.d, vol=E.vol)
    out = []
    if late:                                                       # entry one minute later: same signal, same stop
        s0 = L.sim
        def shifted(D, i, side, stop, target=("R", 2.0), hold=None): return s0(D, i + 1, side, stop, target, hold)
        L.sim = shifted
    for s in RULES:
        if s == "D12" and k not in ("IH", "IC", "IM"): continue
        T = (L if s[0] == "S" else F).run_strategy(days, s)
        for r in (T.to_dict("records") if len(T) else []):
            D = by[r["day"]]; px = r["entry"] / D.q; i, sd = r["row"] + late, r["side"]
            g = ((r["exit"] - r["entry"]) * sd + 2 * L.TICK) / D.q / px * 1e4
            o = dict(k=k, rule=s, day=r["day"], side=sd, g=g, sp=g - D.spr / px * 1e4, why=r["why"], r_gross=((r["exit"] - r["entry"]) * sd + 2 * L.TICK) / r["risk_pts"])
            for h in H:
                j = i + h; o[f"f{h}"] = sd * (D.lm[j] - D.fm[i + 1]) / D.fm[i + 1] * 1e4 if j < D.n and D.sess[j] == D.sess[i] else np.nan
            out.append(o)
    if late: L.sim = s0
    return k, len(days), pd.DataFrame(out)

if __name__ == "__main__":
    fs = sorted(glob.glob(os.path.join(sys.argv[1], "*.npz")), key=lambda f: -os.path.getsize(f)); late = int("--late" in sys.argv); smoke = "--smoke" in sys.argv
    if smoke: fs = [f for f in fs if os.path.basename(f)[:2] in ("IF", "IM", "RB")]
    with Pool(int(os.environ.get("W", 4))) as P: R = P.map(one, [(f, late) for f in fs], chunksize=1)
    print({k: n for k, n, _ in R}); X = pd.concat([x for *_, x in R]); X["grp"] = np.where(X.k.isin(IDX), "IDX", "COM"); X["di"] = X.day.rank(method="dense").astype(int) - 1
    rows = []
    for (g, s), x in X.groupby(["grp", "rule"]):
        m, t, p, nd = cl(x.g.to_numpy(), x.di.to_numpy()); a, b = x[x.day < "2025-05-01"], x[x.day >= "2025-05-01"]; fee = FEE[g]
        o = dict(group=g, rule=s, family=FAM[s], n=len(x), days=nd, gross_bp=m, t=t, p=p, after_spread_bp=x.sp.mean(), net_bp=x.sp.mean() - fee, pf_gross=x.g[x.g > 0].sum() / -x.g[x.g < 0].sum(), pf_net=(x.sp - fee)[x.sp > fee].sum() / -(x.sp - fee)[x.sp < fee].sum(), win=(x.g > 0).mean(), gross_R=x.r_gross.mean(),
                 h1_gross=a.g.mean(), h2_gross=b.g.mean(), h1_net=a.sp.mean() - fee, h2_net=b.sp.mean() - fee)
        for h in H: o[f"fwd{h}"] = x[f"f{h}"].mean()
        rows.append(o)
    T = pd.DataFrame(rows)
    if not smoke: T.to_csv(os.path.join(HERE, "rules_late.csv" if late else "rules.csv"), index=False, float_format="%.5g")
    pd.set_option("display.width", 250, "display.max_columns", 30); print(T.round(3).to_string(index=False))
