"""m-futures step 1: 500 ms snapshots -> per-minute table (PREREG.md "Building the minute table"). Output stays in the temp folder.
usage: python build.py <raw dir> <out dir> [--only IF,RB] [--days 25]"""
import argparse, glob, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd, pyarrow.parquet as pq

IDX = ["IF", "IH", "IC", "IM"]
CZCE = {"CF", "FG", "MA", "SA", "SR", "TA", "UR"}
SKIP = {"T", "TL"}

def sessions(k):
    """(code, list of minutes of the day). 0 = night, 1 = morning, 2 = afternoon."""
    if k in IDX:
        return {1: np.arange(570, 690), 2: np.arange(780, 900)}
    return {1: np.r_[np.arange(540, 615), np.arange(630, 690)], 2: np.arange(810, 900)}

def build(a):
    f, out, ndays = a
    k = os.path.basename(f)[:-8]
    t = pq.read_table(f, columns=["time", "current", "volume", "money", "a1_p", "a1_v", "b1_p", "b1_v"]).to_pandas()
    t = t[(t.a1_p > 0) & (t.b1_p > 0) & (t.current > 0) & (t.a1_p > t.b1_p)].sort_values("time", kind="stable").reset_index(drop=True)
    date = t.time.dt.normalize(); sec = (t.time - date).dt.total_seconds().to_numpy()
    dayrows = (sec >= 9 * 3600) & (sec < 15 * 3600 + 60)
    dd = np.sort(date[dayrows].unique())
    key = (date + pd.to_timedelta((sec >= 20 * 3600).astype(int), unit="D")).to_numpy()
    pos = np.searchsorted(dd, key)
    ok = pos < len(dd)
    # session + minute slot
    S = sessions(k)
    mn = sec / 60.0
    if k not in IDX:                                  # night: from 21:00, length = the longest regularly seen
        nm = np.where(mn >= 1200, mn - 1260, mn + 180)     # minutes after 21:00
        isn = (mn >= 1260) | (mn < 180)
        if isn.any():
            last = pd.Series(nm[isn & ok]).groupby(pos[isn & ok]).max()
            ln = int(round(last.median() / 30.0) * 30)
            S[0] = np.arange(0, ln)
    sess = np.full(len(t), -1); slot = np.full(len(t), -1)
    for code, mins in S.items():
        x = nm if code == 0 else mn
        # contiguous blocks; the closing tick (up to 5 s late) goes to the last minute of the block
        br = np.flatnonzero(np.diff(mins) > 1); starts = np.r_[0, br + 1]; ends = np.r_[br, len(mins) - 1]
        for s, e in zip(starts, ends):
            m = (x >= mins[s]) & (x < mins[e] + 1 + 5 / 60) & (isn if code == 0 else True)
            sess[m] = code; slot[m] = s + np.minimum(x[m].astype(int) - mins[s], e - s)
    keep = ok & (sess >= 0)
    # flows use the previous kept snapshot of the same session
    t = t[keep].reset_index(drop=True); pos, sess, slot = pos[keep], sess[keep], slot[keep]
    p, V, M = t.current.to_numpy(), t.volume.to_numpy(), t.money.to_numpy()
    ap, av, bp, bv = (t[c].to_numpy() for c in ("a1_p", "a1_v", "b1_p", "b1_v"))
    # flow only between two snapshots of the same session: the vendor has no data after midnight on Saturdays, and without this
    # the missing volume would land in Monday's first snapshot as one fake burst
    same = np.r_[False, (pos[1:] == pos[:-1]) & (sess[1:] == sess[:-1])]
    dv = np.r_[0, np.diff(V)]; dm = np.r_[0, np.diff(M)]
    g = same & (dv > 0) & (dm > 0)
    mult = float(round(np.median((dm / np.maximum(dv, 1) / p)[g])))
    up = np.unique(np.round(p, 4)); tick = float(np.round(np.min(np.diff(up)), 4))
    dv = np.where(g, dv, 0.0)
    avg = np.where(g, dm / np.maximum(dv, 1) / mult, p)
    pa, pb = np.r_[ap[0], ap[:-1]], np.r_[bp[0], bp[:-1]]
    if k in CZCE:
        mid0 = (pa + pb) / 2; share = np.where(p > mid0, 1.0, np.where(p < mid0, 0.0, 0.5)); px = p
    else:
        share = np.clip((avg - pb) / (pa - pb), 0, 1); px = avg
    d = dv * (2 * share - 1)
    # OFI (Cont-Kukanov-Stoikov), within a segment only
    seg0 = same
    qa, qb = np.r_[0, av[:-1]], np.r_[0, bv[:-1]]
    ofi = (bp >= pb) * bv - (bp <= pb) * qb - (ap <= pa) * av + (ap >= pa) * qa
    ofi = np.where(seg0, ofi, 0.0)
    imb = (bv - av) / (bv + av)
    nd = len(dd) if ndays is None else min(ndays, len(dd))
    # large snapshots: threshold = 99th pct of the 5 previous trading days
    thr = np.full(len(dd), np.inf)
    nz = [dv[(pos == i) & (dv > 0)] for i in range(len(dd))]
    for i in range(3, len(dd)):
        h = np.concatenate(nz[max(0, i - 5):i])
        if len(h): thr[i] = np.percentile(h, 99)
    big = np.where(dv >= thr[pos], d, 0.0)
    # grid
    rows = []; base = {}
    for i in range(nd):
        for code in (0, 1, 2):
            if code in S and ((pos == i) & (sess == code)).any():
                base[(i, code)] = len(rows)
                rows += [(i, code, j) for j in range(len(S[code]))]
    G = np.array(rows, dtype=np.int32); n = len(G)
    lut = np.full((len(dd), 3), -1); 
    for (i, c), b in base.items(): lut[i, c] = b
    r = lut[pos, sess]; q = r >= 0; r = r + slot
    r, w = r[q], np.flatnonzero(q)
    first = np.r_[True, r[1:] != r[:-1]]; lastm = np.r_[r[1:] != r[:-1], True]
    assert (np.diff(r) >= 0).all(), k
    ur = r[first]; has = np.zeros(n, bool); has[ur] = True
    A = {x: np.full(n, np.nan) for x in "o h l c fb fa lb la spr imb1".split()}
    st = np.flatnonzero(first)
    A["o"][ur] = p[w][first]; A["c"][ur] = p[w][lastm]
    A["h"][ur] = np.maximum.reduceat(p[w], st); A["l"][ur] = np.minimum.reduceat(p[w], st)
    A["fb"][ur] = bp[w][first]; A["fa"][ur] = ap[w][first]; A["lb"][ur] = bp[w][lastm]; A["la"][ur] = ap[w][lastm]
    cnt = np.bincount(r, minlength=n)
    bc = lambda x: np.bincount(r, weights=x[w], minlength=n)
    with np.errstate(all="ignore"):
        A["spr"] = bc(ap - bp) / cnt; A["imb1"] = bc(imb) / cnt
    A["vol"] = bc(dv); A["d"] = bc(d); A["ofi"] = bc(ofi); A["big"] = bc(big); A["pv"] = bc(dv * px)
    A["amax"] = np.zeros(n); A["bmax"] = np.zeros(n)
    A["amax"][ur] = np.maximum.reduceat(av[w], st); A["bmax"][ur] = np.maximum.reduceat(bv[w], st)
    # volume at price, day session only
    kk = np.round(px / tick).astype(np.int64)
    m = (dv[w] > 0) & (sess[w] > 0)
    fr, fk = r[m], kk[w][m]; code = fr.astype(np.int64) * (1 << 24) + (fk - fk.min())
    uc, inv = np.unique(code, return_inverse=True)
    buy, sell = (dv * share)[w][m], (dv * (1 - share))[w][m]
    fp = dict(fr=(uc >> 24).astype(np.int32), fk=(uc & ((1 << 24) - 1)) + fk.min(), fa=np.bincount(inv, weights=buy), fb=np.bincount(inv, weights=sell))
    np.savez(os.path.join(out, k + ".npz"), G=G, has=has, tick=tick, mult=mult, dates=np.array([str(x)[:10] for x in dd]), **{"x_" + a: b for a, b in A.items()},
             **{"fp_" + a: b for a, b in fp.items()})
    f_ = A["d"][A["vol"] > 0] / A["vol"][A["vol"] > 0]; mv = (A["c"] - A["o"])[A["vol"] > 0]; z = np.isfinite(mv)
    return f"{k} days {nd} min {n} filled {has.mean():.3f} tick {tick:g} mult {mult:g} night {len(S.get(0, []))} spread_bp {np.nanmean(A['spr'] / A['c']) * 1e4:.2f} flow~same-minute move r {np.corrcoef(f_[z], mv[z])[0, 1]:+.2f}"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("raw"); ap.add_argument("out"); ap.add_argument("--only"); ap.add_argument("--days", type=int)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    fs = [f for f in sorted(glob.glob(os.path.join(a.raw, "*.parquet"))) if os.path.basename(f)[:-8] not in SKIP]
    if a.only: fs = [f for f in fs if os.path.basename(f)[:-8] in a.only.split(",")]
    with Pool(3) as P:
        for s in P.imap_unordered(build, [(f, a.out, a.days) for f in fs]): print(s, flush=True)
