"""m-futures Part A: 8 pre-registered signals x 5 horizons x 2 groups. usage: python scan.py <minute dir> [--smoke]"""
import json, os, sys, glob
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__))
IDX = ["IF", "IH", "IC", "IM"]; H = [1, 5, 15, 30, 60]; FEE = {"IDX": 2.53, "COM": 1.0}
FAM = dict(A1="OFI", A2="BOOK", A3="CONFIRM", A4="DIVERGENCE", A5="ABSORPTION", A6="EXHAUSTION", A7="LARGE", A8="CONTROL")

def segs(G):
    """segment id: a new one at a new day or session (night / morning / afternoon). The tea break stays inside the morning."""
    return np.cumsum(np.r_[True, (G[1:, 0] != G[:-1, 0]) | (G[1:, 1] != G[:-1, 1])]) - 1

def roll(x, sg, w):
    s = pd.Series(x).rolling(w).sum().to_numpy().copy()
    s[(np.arange(len(x)) < w - 1)] = np.nan
    j = np.arange(len(x)) - (w - 1); s[(j < 0) | (sg[np.maximum(j, 0)] != sg)] = np.nan
    return s

def zday(x, day):
    """x / its sd over the 5 previous trading days (>= 3)."""
    nd = day.max() + 1; sd = np.full(nd, np.nan)
    ix = [np.flatnonzero(day == i) for i in range(nd)]
    for i in range(3, nd):
        h = x[np.concatenate(ix[max(0, i - 5):i])]; h = h[np.isfinite(h)]
        if len(h) > 100: sd[i] = h.std()
    with np.errstate(all="ignore"): return x / np.where(sd > 0, sd, np.nan)[day]

def extremes(h, l, d, vol, sg, day):
    """new 60-min extremes inside the segment: returns side of the fade for A4 and A6."""
    n = len(h); a4 = np.zeros(n); a6 = np.zeros(n); cvd = np.cumsum(d)
    H60 = np.lib.stride_tricks.sliding_window_view(h, 60); L60 = np.lib.stride_tricks.sliding_window_view(l, 60)
    V = np.r_[0, np.cumsum(vol)]
    i = np.arange(60, n); ok = sg[i - 60] == sg[i]; i = i[ok]
    ph, pl = H60[i - 60], L60[i - 60]                               # minutes i-60..i-1
    jh = i - 1 - np.argmax(ph[:, ::-1], 1); jl = i - 1 - np.argmin(pl[:, ::-1], 1)     # latest bar holding the old extreme
    nh, nl = h[i] > ph.max(1), l[i] < pl.min(1)
    a4[i] = np.where(nh & ~nl & (i - jh >= 15) & (cvd[i] < cvd[jh]), -1, np.where(nl & ~nh & (i - jl >= 15) & (cvd[i] > cvd[jl]), 1, 0))
    v5 = V[i + 1] - V[i - 4]; v60 = (V[i + 1] - V[i - 59]) / 12
    a6[i] = np.where(v5 <= 0.7 * v60, np.where(nh & ~nl, -1, np.where(nl & ~nh, 1, 0)), 0)
    return a4, a6

def one(f):
    k = os.path.basename(f)[:-4]; z = np.load(f); G = z["G"]; day = G[:, 0]; sg = segs(G); A = {a[2:]: z[a].copy() for a in z.files if a.startswith("x_")}
    has = z["has"]; n = len(G)
    c = pd.Series(A["c"]).groupby(day).ffill().to_numpy()
    h = np.where(has, A["h"], c); l = np.where(has, A["l"], c); h = np.where(np.isfinite(h), h, -np.inf); l = np.where(np.isfinite(l), l, np.inf)
    lm = (A["lb"] + A["la"]) / 2; fm = (A["fb"] + A["fa"]) / 2
    r5 = np.full(n, np.nan); r5[5:] = np.where(sg[5:] == sg[:-5], (lm[5:] - lm[:-5]) / lm[:-5] * 1e4, np.nan)
    v5, d5 = roll(A["vol"], sg, 5), roll(A["d"], sg, 5)
    with np.errstate(all="ignore"): f5 = np.where(v5 > 0, d5 / v5, np.nan)
    zo, zb, zf, zl, zr = zday(roll(A["ofi"], sg, 5), day), zday(A["imb1"], day), zday(f5, day), zday(roll(A["big"], sg, 5), day), zday(r5, day)
    big = lambda x: np.where(np.abs(np.nan_to_num(x)) >= 2, np.sign(np.nan_to_num(x)), 0)
    s = {"A1": big(zo), "A2": big(zb), "A7": big(zl), "A8": big(zr)}
    F = big(zf); R = np.sign(np.nan_to_num(r5)); fin = np.isfinite(r5)
    s["A3"] = np.where(fin & (R == F), F, 0); s["A5"] = np.where(fin & (R * F <= 0), -F, 0)
    s["A4"], s["A6"] = extremes(h, l, A["d"], A["vol"], sg, day)
    out = []
    for lag in (0, 1):
        for hz in H:
            i = np.arange(n - hz - lag); e = i + 1 + lag; x = i + hz + lag
            ok = (sg[i] == sg[x]) & has[e] & has[x]
            for a, side in s.items():
                q = i[ok & (side[i] != 0)]
                if a in ("A4", "A6", "A1", "A2", "A3", "A5", "A7", "A8"):
                    q = q[day[q] >= 3]                              # same days for every signal
                sd, en, ex = side[q], q + 1 + lag, q + hz + lag
                g = sd * (lm[ex] - fm[en]) / fm[en] * 1e4
                sp = np.where(sd > 0, A["lb"][ex] - A["fa"][en], A["fb"][en] - A["la"][ex]) / fm[en] * 1e4
                out.append(pd.DataFrame(dict(k=k, a=a, h=hz, lag=lag, day=day[q], g=g, sp=sp)))
    ic = {}
    for nm, v in dict(ofi=zo, book=zb, delta=zf, large=zl, move=zr).items():
        for hz in H:
            i = np.arange(n - hz); ok = (sg[i] == sg[i + hz]) & np.isfinite(v[i]) & has[i + 1] & has[i + hz]
            i = i[ok]; ic[(nm, hz)] = stats.spearmanr(v[i], (lm[i + hz] - fm[i + 1]) / fm[i + 1]).statistic
    return k, z["dates"], pd.concat(out), ic

def cl(x, day):
    """mean, clustered t, p (days)."""
    if len(x) < 30: return (float(np.mean(x)) if len(x) else np.nan), np.nan, np.nan, 0
    m = x.mean(); S = np.bincount(day, weights=x - m); nd = len(np.unique(day)); se = np.sqrt((S ** 2).sum() * nd / (nd - 1)) / len(x)
    t = m / se; return m, t, 2 * stats.t.sf(abs(t), nd - 1), nd

if __name__ == "__main__":
    fs = sorted(glob.glob(os.path.join(sys.argv[1], "*.npz")))
    if "--smoke" in sys.argv: fs = [f for f in fs if os.path.basename(f)[:2] in ("IF", "RB", "MA")]
    with Pool(int(os.environ.get("W", 4))) as P: R = P.map(one, fs, chunksize=1)
    # one calendar for all contracts
    cal = sorted(set(d for r in R for d in r[1])); ci = {d: i for i, d in enumerate(cal)}
    D = []
    for k, dates, x, ic in R:
        x["day"] = np.array([ci[d] for d in dates])[x.day]; D.append(x)
    D = pd.concat(D); D["grp"] = np.where(D.k.isin(IDX), "IDX", "COM"); split = sum(d < "2025-05-01" for d in cal)
    rows = []
    for (grp, a, hz), x in D[D.lag == 0].groupby(["grp", "a", "h"]):
        m, t, p, nd = cl(x.g.to_numpy(), x.day.to_numpy()); y = D[(D.lag == 1) & (D.grp == grp) & (D.a == a) & (D.h == hz)]
        h1, h2 = x[x.day < split], x[x.day >= split]; per = x.groupby("k").g.mean(); fee = FEE[grp]
        rows.append(dict(group=grp, signal=a, family=FAM[a], horizon_min=hz, n=len(x), days=nd, gross_bp=m, t=t, p=p, after_spread_bp=x.sp.mean(), net_bp=x.sp.mean() - fee,
             h1_gross=h1.g.mean(), h1_t=cl(h1.g.to_numpy(), h1.day.to_numpy())[1], h2_gross=h2.g.mean(), h2_t=cl(h2.g.to_numpy(), h2.day.to_numpy())[1],
             h1_net=h1.sp.mean() - fee, h2_net=h2.sp.mean() - fee, late_gross=y.g.mean(), late_net=y.sp.mean() - fee, contracts_right=int((per > 0).sum()), contracts=len(per)))
    T = pd.DataFrame(rows).sort_values(["group", "signal", "horizon_min"])
    I = pd.DataFrame([dict(k=k, sig=s, h=h, ic=v) for k, _, _, ic in R for (s, h), v in ic.items()]); I["grp"] = np.where(I.k.isin(IDX), "IDX", "COM")
    I = I.groupby(["grp", "sig", "h"]).ic.agg(["mean", lambda v: int((v > 0).sum()), "size"]).reset_index(); I.columns = ["group", "signal", "horizon_min", "mean_rank_corr", "contracts_pos", "contracts"]
    if "--smoke" not in sys.argv: T.round(5).to_csv(os.path.join(HERE, "scan.csv"), index=False, float_format="%.5g"); I.to_csv(os.path.join(HERE, "rankcorr.csv"), index=False, float_format="%.4f")
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 200)
    print(T.round(3).drop(columns=["days"]).to_string(index=False)); print(I.pivot_table(index=["group", "signal"], columns="horizon_min", values="mean_rank_corr").round(4))
