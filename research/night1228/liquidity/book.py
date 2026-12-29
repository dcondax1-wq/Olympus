"""addendum 5 part 4 + luck over every version + the trade lists. python -X utf8 book.py -> book.json, trades_*.csv"""
import csv, json, os, pickle
from multiprocessing import Pool
import numpy as np, pandas as pd
import liq as E, grid as R, checks as K, extra as X, dayread as G
def near(a):
    st, back = G.states(M, vm=a[0]); out = {}
    for en in "RM":
        for wt in (6, 12, 24):
            D = G.dips(M, st, en, True, wt, a[1])
            for how in ("EOD", "2R", "BAND"): out[f"G2|{en}|{how}|2|band {a[0]}|swing {a[1]}|wait {wt}"] = E.daily(M, G.book(M, D, how, 2, back))
    return out
def noise(m):
    S = G.S; B = S.D(); ix = {d: k for k, d in enumerate(m.days)}; out = []
    for w in S.run_na(dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check"), B=B):
        k = ix[B.days[w["k"]]]; a = m.at(k, 930); pts = w["pts"] - .75 - (.25 if w["exit"] == "STOP" else 0)
        out.append(dict(usd=pts * 2 - 1.9, low=min(pts * 2, w["mae"] * 2 - 1.5) - 1.9, k=k, s=w["dir"], i=a + w["j"] + 1, x=a + w["exit_j"]))
    return out
def dl(m, W):
    d, lo = np.zeros(len(m.days)), np.zeros(len(m.days))
    for w in W: lo[w["k"]] = min(lo[w["k"]], d[w["k"]] + w["low"]); d[w["k"]] += w["usd"]
    return d, np.minimum(lo, d)
def tcsv(m, W, name):
    f = lambda t: pd.Timestamp(int(t), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")
    with open(os.path.join(E.HERE, f"trades_{name}.csv"), "w", newline="") as h:
        c = csv.writer(h); c.writerow(["time_in_ET", "time_out_ET", "side", "price_in", "stop", "target", "price_out", "out_by", "usd_1MNQ_after_costs"])
        for w in W:
            if "fill" in w: r = [f(m.B.t[w["i"]]), f(m.B.t[w["x"]]), w["s"], w["fill"], w["stop"], w["tp"] or "", w["px"], w["why"], round(w["usd"], 2)]
            else: r = [f(w["t"]), f(w["tx"]), w["s"], w["px0"] + w["s"], w["stop"], w["tp"], w["px0"] + w["s"] + w["s"] * (w["usd"] + E.COMM) / m.pv, w["why"], round(w["usd"], 2)]
            r[2] = "long" if r[2] == 1 else "short"; r[3:7] = [round(float(v), 2) if v != "" else "" for v in r[3:7]]; c.writerow(r)

if __name__ == "__main__":
    M = m = E.Mkt("NQ"); G.S.D(); [G.fr(m, n) for n in (1, 3)]; st, back = G.states(m); out = {}
    L = pickle.load(open(f"{R.CACHE}/lead.pkl", "rb")); W, u, col = L; NA = noise(m)
    ov = [any(n["k"] == w["k"] and n["s"] == w["s"] and n["i"] <= w["i"] <= n["x"] for n in NA) for w in W]; ag = [any(n["k"] == w["k"] and n["s"] == -w["s"] and n["i"] <= w["x"] and w["i"] <= n["x"] for n in NA) for w in W]
    print("type M signals while the noise-area trade is already on, same side:", round(100 * np.mean(ov)), "%; ever opposite:", sum(ag)); out["overlap"] = [round(float(np.mean(ov)), 2), int(sum(ag))]
    print("   $ when on / when not:", round(sum(w["usd"] for w, o in zip(W, ov) if o)), round(sum(w["usd"] for w, o in zip(W, ov) if not o)))
    n, l = dl(m, NA); a, b = dl(m, W); q = np.arange(len(m.days)) >= m.first
    BK = {"noise-area rule, 1 micro": (n, l), "+ 1 micro on each trend-day dip (type M)": (n + a, l + b), "noise-area rule, 2 micros": (2 * n, 2 * l), "type M alone": (a, b)}
    for nm, (d, lo) in BK.items():
        o = out[nm] = {}
        for s, x, z in X.SP + [("2025", "2025", "2025-12-31"), ("2021-24", "2021", "2024-12-31"), ("all", "2021", "2027")]:
            p = q & (m.days >= x) & (m.days <= z); c = np.cumsum(d[p]); mo = pd.Series(d[p]).groupby([t[:7] for t in m.days[p]]).sum()
            o[s] = dict(mo=round(d[p].mean() * 21), dd=round((c - np.maximum.accumulate(np.r_[0, c])[1:]).min()), lose_mo=f"{int((mo < 0).sum())}/{len(mo)}", t=round(d[p].mean() / d[p].std() * p.sum() ** .5, 2))
        for s, x, z in (("2021-25", "2021", "2025-12-31"), ("2025-26", "2025", "2027"), ("all", "2021", "2027")): o["eval " + s] = [X.evals(d, lo, x, z, m.days, m.first), X.evals(d, lo, x, z, m.days, m.first, True)]
        print("\n" + nm, {k: v for k, v in o.items()})
    # noise rule + the same number of random adds in the same state
    r = []
    for j in range(300):
        d = n.copy(); np.add.at(d, m.di[col[j]], u[j]); c = np.cumsum(d[q]); r.append((d[q].sum(), (c - np.maximum.accumulate(np.r_[0, c])[1:]).min()))
    r = np.array(r); d = (n + a)[q]; c = np.cumsum(d); out["random adds"] = dict(noise=round(n[q].sum()), with_M=round(d.sum()), random_mean=round(r[:, 0].mean()), p=round((1 + int((r[:, 0] >= d.sum()).sum())) / 301, 3), dd_M=round((c - np.maximum.accumulate(np.r_[0, c])[1:]).min()), dd_random=round(r[:, 1].mean())); print("\nrandom adds", out["random adds"])
    with Pool(4) as p: N = {k: v for z in p.map(near, [(v, k) for v in (.75, 1., 1.25) for k in (1, 2, 3)], chunksize=1) for k, v in z.items()}
    A = pickle.load(open(f"{R.CACHE}/grid.pkl", "rb"))["W"]; F = pickle.load(open(f"{R.CACHE}/bare.pkl", "rb")); DR = pickle.load(open(f"{R.CACHE}/dayread.pkl", "rb")); D = {k: E.daily(m, V) for k, V in {**A, **F, **DR}.items()}; D.update(N)
    Y = np.array(list(D.values())).T; nm = list(D); z = int(np.searchsorted(m.days, "2026"))
    for s, Q in (("2021-25", Y[m.first:z]), ("all", Y[m.first:])):
        t, p, uu = K.reality(Q); i = np.argsort(-t)[:4]; j = nm.index("G2|M|EOD|2"); out["luck " + s] = dict(versions=len(nm), best=[(nm[v], round(float(t[v]), 2)) for v in i], p=p, luck95=round(uu, 2), type_M_t=round(float(t[j]), 2)); print("luck", s, out["luck " + s])
    LT = pickle.load(open(f"{R.CACHE}/lit.pkl", "rb"))
    tcsv(m, W, "1_trend_day_dip"); tcsv(m, A[R.BASE_C], "2_night_sweep_ny_turn"); tcsv(m, F["F|cisd|limit60|VIX|1"], "3_lit_without_filters"); tcsv(m, A[R.HEAD_A], "0_broad_sweeps_headline")
    json.dump(out, open(os.path.join(E.HERE, "book.json"), "w"), indent=0, default=float)
