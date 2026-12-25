"""Addendum E: the same setups with the flow condition false. python -X utf8 sibling.py run | show"""
import glob, json, os, sys, warnings
from math import erf
import numpy as np, pandas as pd
import control as C, lab, stats
L, F, MC = lab.L, lab.F, lab.MC; OUT = f"{MC}/sib"; R2 = ("R", 2.0)


def s10(D, prev):
    th = np.percentile(np.abs(np.concatenate([p.net_big for p in prev])), 99.0); tv = np.percentile(np.concatenate([p.vol for p in prev]), 99.0); vw = D.vwap()
    for i in range(D.n):
        if L._win(D, i, 1000, 1530) and D.vol[i] >= tv and abs(D.net_big[i]) < th:
            if D.c[i] > D.o[i] and D.c[i] > vw[i]: yield i, 1, L._ext5(D, i, 1), R2, None
            elif D.c[i] < D.o[i] and D.c[i] < vw[i]: yield i, -1, L._ext5(D, i, -1), R2, None


def d08(D, prev):
    for i, r5, f in F._shocks(D, 3.0):
        s = int(np.sign(r5))
        if f * s < 0.30: yield i, s, F._ext(D, i, s, 5), R2, None


def s05(D, prev):
    cvd = D.cvd()
    for i in range(1, D.n):
        if not L._win(D, i, 1030, 1500): continue
        rg = D.h[i] - D.l[i]
        if D.h[i] > D.h[:i].max() and not cvd[i] > cvd[:i].max() and D.c[i] >= D.h[i] - .25 * rg: yield i, 1, L._ext5(D, i, 1), R2, None
        if D.l[i] < D.l[:i].min() and not cvd[i] < cvd[:i].min() and D.c[i] <= D.l[i] + .25 * rg: yield i, -1, L._ext5(D, i, -1), R2, None


def d09(D, prev):
    """the frozen rule with every minute's delta sign turned round selects exactly the setups whose minute delta is against the trade"""
    X = L.Day(D.date, "NQ", 1, D.hm, D.t, D.o, D.h, D.l, D.c, D.vol, -D.d, D.vwap_px, D.net_big, None, D.fp); yield from F.d09_pocm(X, 0.50)


def _mv30(D): return {i: D.c[i] - D.c[i - 30] if i >= 30 else D.c[i] - D.o[0] for i in range(29, D.n) if F._block_end(D.hm[i])}


def d04(D, prev):
    hb, hs = zip(*[(abs(b), abs(s)) for P in prev for b, s in F._bigsmall(P).values()]); tb, ts = np.percentile(hb, 80), np.percentile(hs, 80)
    tm = np.percentile([abs(v) for P in prev for v in _mv30(P).values()], 80); bs = F._bigsmall(D)
    for i, m in _mv30(D).items():
        b, s = bs[i]
        if F._win(D, i, 1000, 1500) and abs(m) >= tm and m and not ((b >= tb and s <= -ts) or (b <= -tb and s >= ts)): q = int(np.sign(m)); yield i, q, F._ext(D, i, q, 15), R2, None


def d03(D, prev):
    V = float(np.mean([P.vol.sum() for P in prev])) / 50.0; hv, hm = [], []
    for P in prev:
        bk = F._buckets(P, V)
        for j in range(9, len(bk)): hv.append(F._vpin(bk, V, j)); hm.append(abs(P.c[bk[j][0]] - P.o[bk[j - 9][3]]))
    if len(hv) < 20: return
    tv, tm = np.percentile(hv, 90), np.percentile(hm, 90); bk = F._buckets(D, V)
    for j in range(9, len(bk)):
        i = bk[j][0]
        if (j + 1 < len(bk) and bk[j + 1][0] == i) or not F._win(D, i, 1000, 1500): continue
        m = D.c[i] - D.o[bk[j - 9][3]]
        if abs(m) >= tm and m and F._vpin(bk, V, j) < tv: q = int(np.sign(m)); yield i, q, F._ext(D, i, q, 5), R2, None


FN = {"S10": s10, "D08": d08, "S05": s05, "D09": d09, "D04": d04, "D03": d03}


def one(p):
    warnings.filterwarnings("ignore"); f = f"{OUT}/tr/{os.path.basename(p)}"; coin, sess, y = os.path.basename(p)[:-4].split("-"); y = int(y)
    if os.path.exists(f"{OUT}/ct/{os.path.basename(p)}"): return
    os.makedirs(OUT + "/tr", exist_ok=True); days = L.guard(lab.load_days(coin, sess, str((pd.Timestamp(f"{y}-01-01") - pd.Timedelta(days=45)).date()), f"{y}-12-31", lab.scale())); rows = []
    for sid, fn in FN.items():
        for di, D in enumerate(days):
            prev = days[max(0, di - 5):di]
            if D.date[:4] != str(y) or (sid in ("S10", "D04", "D03") and len(prev) < 3): continue
            for i, side, stop, tgt, hold in fn(D, prev):
                t = L.sim(D, i, side, stop, tgt, hold)
                if t is not None: t.update(sid=sid, var="main", coin=coin, sess=sess, year=y, g=lab.gross(t)); rows.append(t); break
    pd.to_pickle({"tr": pd.DataFrame(rows)}, f); C.MC = OUT; C.run(f)


def show():
    rd = lambda d: pd.concat([pd.read_pickle(p) for p in glob.glob(f"{d}/ct/*.pkl")]); A, B = rd(MC), rd(OUT); res = {}
    def diff(a, b, da, db):                                                    # difference of two means, clustered by calendar day
        u = pd.concat([pd.Series((a - a.mean()).to_numpy() / len(a), index=da.to_numpy()), pd.Series(-(b - b.mean()).to_numpy() / len(b), index=db.to_numpy())]).groupby(level=0).sum()
        d = a.mean() - b.mean(); se = float(np.sqrt((u ** 2).sum())); return [round(float(d), 3), round(d - 1.96 * se, 3), round(d + 1.96 * se, 3), round(.5 * (1 - erf(d / se / 2 ** .5)), 4)]
    W = ["| rule | trades: with flow / same setup without | R before: with / without | A: flow adds (95% range), p | B: after price twins (95% range), p | A in US / EU + ASIA | flow adds? |", "|" + "---|" * 7]
    for s in FN:
        a, b = A[(A.sid == s) & A.twin.notna()], B[(B.sid == s) & B.twin.notna()]; q = diff(a.g, b.g, a.day, b.day); w = diff(a.g - a.twin, b.g - b.twin, a.day, b.day); v = {}
        for n, f in (("US", lambda x: x.sess == "US"), ("REP", lambda x: x.sess != "US")): v[n] = diff(a.g[f(a)], b.g[f(b)], a.day[f(a)], b.day[f(b)])
        ok = q[0] > 0 and w[0] > 0 and q[3] < .05 and w[3] < .05; res[s] = {"n": [len(a), len(b)], "g": [a.g.mean(), b.g.mean()], "A": q, "B": w, "A_US": v["US"], "A_REP": v["REP"], "flow_adds": bool(ok)}
        f = lambda z: f"{z[0]:+.3f} ({z[1]:+.3f} to {z[2]:+.3f}), {z[3]:.4f}"
        W.append(f"| {s} | {len(a)} / {len(b)} | {a.g.mean():+.3f} / {b.g.mean():+.3f} | {f(q)} | {f(w)} | {v['US'][0]:+.3f} (p {v['US'][3]:.3f}) / {v['REP'][0]:+.3f} (p {v['REP'][3]:.3f}) | {'yes' if ok else 'not shown'} |")
    json.dump(res, open(f"{lab.HERE}/sibling.json", "w"), indent=1, default=float); open(f"{lab.HERE}/tables_sibling.md", "w").write("\n".join(W) + "\n"); print("\n".join(W))


if __name__ == "__main__":
    if sys.argv[1] == "show": show()
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(2) as ex: list(ex.map(one, sys.argv[2:] or [f for f in sorted(glob.glob(f"{MC}/tr/*.pkl")) if "-book" not in f]))
