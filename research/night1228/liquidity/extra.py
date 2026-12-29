"""stage E (1m entries, 2026), the no-sweep control C0, the noise-area split, correlations, 50K eval odds, luck over all versions. python -X utf8 extra.py e|c|x"""
import json, os, pickle, sys
import numpy as np
import liq as E, grid as R, checks as K
SP = [("2021-25", "2021", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31")]
def save(k, v): json.dump(v, open(os.path.join(E.HERE, f"extra_{k}.json"), "w"), indent=0, default=float)
def line(T): return " | ".join(f"{s}: {T[s]['n']}t {T[s]['wk']}/wk {T[s]['win']}% PF {T[s]['pf']} {T[s]['mo']:+d}$/mo dd {T[s]['dd']}" for s, *_ in SP if s in T)

def stage_e():
    """same pools; sweep, swing and close read on 1-minute bars, 60 minutes to turn"""
    m = E.Mkt("NQ", 1); m.first = 1; out = {}; m5 = E.Mkt("NQ"); a = "2026-01-02"
    S = E.signals(m, wait=60); S5 = [q for q in E.signals(m5) if m5.days[m5.di[q[0]]] >= a]; print(m.days[0], m.days[-1], len(S), "1m signals,", len(S5), "5m signals")
    for t in ("1.5R", "2R", "OPP"): out["1m " + t] = E.table(m, E.run(m, S, t, 2)); out["5m " + t] = E.table(m5, E.run(m5, S5, t, 2)); print("1m", t, line(out["1m " + t])); print("5m", t, line(out["5m " + t]))
    W = E.run(m5, S5, "2R", 2); amb = 0                       # how often a 5m bar holds both stop and target (counted as a stop)
    for w in W:
        if w["why"] == "STOP" and w["tp"]: x = w["x"]; amb += (m5.h[x] >= w["tp"] + .25) if w["s"] == 1 else (m5.l[x] <= w["tp"] - .25)
    out["bars with stop and target both hit"] = [int(amb), len(W)]; print("5m bars holding stop and target:", amb, "of", len(W)); save("e", out)

def stage_c():
    m = E.Mkt("NQ"); out = {}
    def side(k, rg="AS20", night=(480, 660)):
        r, n = m.rng(k, 120 if rg == "AS20" else 0, 360), m.rng(k, *night)
        if r is None or n is None: return 0
        th, tl = n[0] > r[0], n[1] < r[1]; return 0 if th == tl else (1 if tl else -1)
    S = []
    for k in range(m.first, len(m.days)):                       # no sweep needed: first cross of the 00:00 open from 08:30, or the side price is on then
        N = m.rng(k, 360, 870)
        if N is None or not np.isfinite(m.mid[k]): continue
        a, z = m.at(k, 870), m.at(k, 1020)
        if a >= z or a == m.ds[k]: continue
        s = 1 if m.c[a] > m.mid[k] else -1
        S.append((a, s, N[1] - E.TICK if s == 1 else N[0] + E.TICK, "C0"))
    sd = {k: side(k) for k in range(len(m.days))}; ok = lambda f: [q for q in S if f(sd[m.di[q[0]]], q[1])]
    for t in ("2R", "EOD"):
        for nm, f in (("every day, no sweep needed", lambda x, s: True), ("night swept, trade away from the sweep", lambda x, s: x == s), ("night swept, trade INTO the sweep side", lambda x, s: x == -s), ("no one-sided sweep", lambda x, s: x == 0)):
            T = E.table(m, E.run(m, ok(f), t, 1)); out[f"{t} {nm}"] = T; print(f"{t:4s}{nm:42s}", line(T))
    save("c", out)

def evals(pnl, low, a, z, days, first, flat=False, N=2000, H=252, seed=3):
    """Builder 50K from zero: +$3,000, end-of-day trailing floor $2,000 that locks at +$100, open losses count"""
    p = (np.arange(len(days)) >= first) & (days >= a) & (days <= z); x, l = pnl[p].copy(), low[p].copy()
    if flat: n = x != 0; c = x[n].mean(); x[n] -= c; l[n] -= max(c, 0) * 0 + c
    g = np.random.default_rng(seed); i = (g.integers(0, len(x) - 5, (N, H // 5 + 1))[..., None] + np.arange(5)).reshape(N, -1)[:, :H]
    bal, fl, res, day = np.zeros(N), np.full(N, -2000.), np.zeros(N, int), np.zeros(N, int)
    for t in range(H):
        L, P = l[i[:, t]], x[i[:, t]]; live = res == 0; dead = live & (bal + L <= fl); res[dead] = -1; live &= ~dead
        bal[live] += P[live]; fl[live] = np.minimum(100, np.maximum(fl[live], bal[live] - 2000)); w = live & (bal >= 3000); res[w] = 1; day[w] = t + 1
    return dict(pass_=round(100 * (res == 1).mean()), fail=round(100 * (res == -1).mean()), days=int(np.median(day[res == 1])) if (res == 1).any() else None)

def cross():
    m = E.Mkt("NQ"); ix = {d: k for k, d in enumerate(m.days)}; G = pickle.load(open(f"{R.CACHE}/grid.pkl", "rb"))["W"]; F = pickle.load(open(f"{R.CACHE}/bare.pkl", "rb")); LT = pickle.load(open(f"{R.CACHE}/lit.pkl", "rb"))
    sys.path.insert(0, os.path.join(E.ROOT, "tools")); import div_search as S; B = S.D(); NA = []
    for w in S.run_na(dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check"), B=B):
        pts = w["pts"] - 3 * .25 - (.25 if w["exit"] == "STOP" else 0); NA.append(dict(usd=pts * 2 - 1.9, low=min(pts * 2, w["mae"] * 2 - 1.5) - 1.9, k=ix[B.days[w["k"]]], s=w["dir"], t=int(B.t[w["k"], w["j"] + 1]), day=B.days[w["k"]]))
    BK = {"noise-area rule": NA, "live LIT": [w for w in LT["live LIT (check)"] if w["k"] >= m.first], "live LIT, 1m fills in 2026": [w for w in LT["extra line: live LIT with 1-minute fills in 2026"] if w["k"] >= m.first], "LIT without filters": F["F|cisd|limit60|VIX|1"], "A headline (broad sweeps)": G[R.HEAD_A], "B1 with the trend": G["B1 with the daily trend"], "C-base": G[R.BASE_C], "C headline (wider)": G[R.HEAD_C]}
    out = {}; X = {}
    for n, W in BK.items():
        d = np.zeros(len(m.days)); lo = np.zeros(len(m.days))
        for w in W: lo[w["k"]] = min(lo[w["k"]], d[w["k"]] + w["low"]); d[w["k"]] += w["usd"]
        X[n] = (d, np.minimum(lo, d)); T = E.table(m, W); out[n] = dict(table=T); print(f"\n{n}: {line(T)}\n   lost months {T['all']['lose_mo']}")
        for s, a, z in (("2021-25", "2021", "2025-12-31"), ("2026", "2026", "2027"), ("all", "2021", "2027")):
            e, f = evals(*X[n], a, z, m.days, m.first), evals(*X[n], a, z, m.days, m.first, True); out[n]["eval " + s] = [e, f]; print(f"   50K eval {s}: pass {e['pass_']}% fail {e['fail']}% median {e['days']} days | same trades, no edge: pass {f['pass_']}% fail {f['fail']}%")
    q = np.arange(len(m.days)) >= m.first; names = list(BK); C = np.corrcoef([X[n][0][q] for n in names]).round(2); out["corr"] = [names, C.tolist()]; print("\ndaily correlation with the noise-area rule:", dict(zip(names, C[0])))
    sd = {}
    for k in range(m.first, len(m.days)):
        r, n = m.rng(k, 120, 360), m.rng(k, 480, 660)
        if r and n: th, tl = n[0] > r[0], n[1] < r[1]; sd[k] = 0 if th == tl else (1 if tl else -1)
    print("\nnoise-area trades split by the night sweep (with = away from the swept side)"); out["split"] = {}; g = np.random.default_rng(4)
    for nm, f in (("with it", lambda w: sd.get(w["k"], 0) == w["s"]), ("against it", lambda w: sd.get(w["k"], 0) == -w["s"]), ("no one-sided sweep", lambda w: sd.get(w["k"], 0) == 0)):
        W = [w for w in NA if f(w)]; T = E.table(m, W); out["split"][nm] = T; print(f"{nm:20s}", line(T), "avg $", T["all"]["avg"])
    a = np.array([w["usd"] for w in NA if sd.get(w["k"], 0) == w["s"]]); b = np.array([w["usd"] for w in NA if sd.get(w["k"], 0) == -w["s"]]); z = np.r_[a, b]; d0 = a.mean() - b.mean()
    p = np.mean([abs((lambda h: h[:len(a)].mean() - h[len(a):].mean())(g.permutation(z))) >= abs(d0) for _ in range(4000)]); out["split"]["with minus against, $ a trade, p"] = [round(d0, 1), round(float(p), 3)]; print("with minus against:", round(d0, 1), "$ a trade, p", round(float(p), 3))
    A = {**G, **F}; Y = np.array([E.daily(m, W) for W in A.values()]).T; nm = list(A); yz = int(np.searchsorted(m.days, "2026"))
    for s, Q in (("2021-25", Y[m.first:yz]), ("all", Y[m.first:])): t, p, u = K.reality(Q); i = np.argsort(-t)[:3]; out["luck " + s] = dict(versions=len(nm), best=[(nm[j], round(float(t[j]), 2)) for j in i], p=p, luck95=round(u, 2)); print("luck over", len(nm), "versions", s, out["luck " + s])
    save("x", out)
if __name__ == "__main__": {"e": stage_e, "c": stage_c, "x": cross}[sys.argv[1]]()
