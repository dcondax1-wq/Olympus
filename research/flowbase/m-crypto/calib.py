"""Does the price-twin control give zero for signals that carry no information? Same trades moved to a random other day (same clock minute, side, stop). Also power for NQ."""
import glob, json, os, sys
import numpy as np, pandas as pd
import control as C, lab, stats
OUT = f"{lab.MC}/cal"


def one(p):
    """move every main trade to a random day of the chunk's year, then call the real control on the moved file"""
    os.makedirs(OUT + "/tr", exist_ok=True); X = pd.read_pickle(p); T = X["tr"]; T = T[(T["var"] == "main") & T.sid.isin(["S10", "D04", "D08", "D03", "S05", "D09"])].reset_index(drop=True)
    y = int(T.year[0]); days = lab.L.guard(lab.load_days(T.coin[0], T.sess[0], str((pd.Timestamp(f"{y}-01-01") - pd.Timedelta(days=75)).date()), str((pd.Timestamp(f"{y}-12-31") + pd.Timedelta(days=50)).date()), lab.scale()))
    days = [D for D in days if D.date[:4] == str(y)]; rng = np.random.default_rng(sum(map(ord, os.path.basename(p))))
    keep = []
    for r in T.itertuples():
        D = days[int(rng.integers(0, len(days)))]; w = np.flatnonzero(D.hm == r.hm)
        if not len(w) or w[0] + 1 >= D.n: continue
        g, rr = lab.replay(D, int(w[0]), r, r.side)
        if g != g: continue
        q = T.loc[r.Index].copy(); j = int(w[0]); q["day"], q["row"], q["g"], q["r"] = D.date, j, g, rr
        q["stop"] = D.o[j + 1] - r.side * r.stop_d; keep.append(q)
    f = f"{OUT}/tr/{os.path.basename(p)}"; pd.to_pickle({"tr": pd.DataFrame(keep).infer_objects()}, f)
    mc = C.MC; C.MC = OUT; C.run(f); C.MC = mc


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    fs = [f for f in sorted(glob.glob(f"{lab.MC}/tr/*.pkl")) if "-book" not in f]
    with ProcessPoolExecutor(3) as ex: list(ex.map(one, fs))
    T = pd.concat([pd.read_pickle(p) for p in glob.glob(f"{OUT}/ct/*.pkl")]); T = T[T.twin.notna()]; T["k"] = T.day + T.sess; res = {}
    for s, x in [*T.groupby("sid"), ("ALL", T)]:
        d = x.g - x.twin; res[s] = {"n": len(x), "fake_g": round(x.g.mean(), 3), "twin": round(x.twin.mean(), 3), "adds": round(d.mean(), 3), "t": round(d.mean() / stats.cl_se(d, x.k), 2)}
    json.dump(res, open(f"{lab.HERE}/calib.json", "w"), indent=1, default=float); print(json.dumps(res, indent=0, default=float))
