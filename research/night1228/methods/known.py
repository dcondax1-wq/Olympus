"""Part A: published rules, textbook settings, one version each, through every gate. python -X utf8 known.py -> known.json"""
import json, math, os
import numpy as np, pandas as pd
import core as K, score as SC
B = K.days("NQ"); ND = len(B.days); meta = json.load(open(os.path.join(K.HERE, "sims_meta.json"))); rng = np.random.default_rng(3)
trd = np.array([np.nan] + [max(B.H[k].max(), B.dc[k - 1]) - min(B.L[k].min(), B.dc[k - 1]) for k in range(1, ND)]); ATR = np.array([trd[k - 14:k].mean() if k >= 15 else np.nan for k in range(ND)])


def put(T, k, j, d, sd, out=77):
    if not np.isfinite(sd) or sd <= 0: return
    e = B.O[k, j + 1]; t = K.walk(B, k, j, d, e - d * sd, out=out)
    if t: t["opp"] = K.usd(K.walk(B, k, j, -d, e + d * sd, out=out)); T.append(t)


def noise():
    T = []; P = dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check"); K.S._D["d"] = B
    def cv(w): return dict(k=w["k"], j=w["j"], d=w["dir"], risk=w["risk"] - .25, pts=w["pts"] + .5, why="STOP" if w["exit"] == "STOP" else "TIME", mae=w["mae"], jx=w["exit_j"], e=w["entry"] - w["dir"] * .25)
    for w in K.S.run_na(P, B=B):
        t = cv(w); d = -w["dir"]; o = K.S.walk(B, w["k"], w["j"], d, w["entry"] - d * w["risk"], "trail", trail=K.S.na_trail(B, 1.0, 14, d), upd="check"); t["opp"] = K.usd(cv(o)); T.append(t)
    return T


def orb5():
    T = []
    for k in range(ND):
        d = np.sign(B.C[k, 0] - B.O[k, 0])
        if d: put(T, k, 0, int(d), 0.10 * ATR[k])
    return T


def orb(nb):
    T = []
    for k in range(ND):
        hi, lo = B.H[k, :nb].max(), B.L[k, :nb].min()
        for j in range(nb, 65):                                        # first 5m close outside the range, signal bar closes by 15:00
            d = 1 if B.C[k, j] > hi else -1 if B.C[k, j] < lo else 0
            if d: e = B.O[k, j + 1]; put(T, k, j, d, (e - lo if d == 1 else hi - e) + .25); break
    return T


def gao():
    T = []
    for k in range(1, ND):
        d = np.sign(B.C[k, 5] - B.PC[k])
        if d: put(T, k, 71, int(d), ATR[k])
    return T


# ---- rules held over days: marked at each 15:55 open (night rule: next 09:30 open), 4 ticks in, 1 out
PX = B.O[:, 77]; C = B.dc
def held(pos_days, night=False):
    """list of (entry day, exit day) -> trades + marked daily $; the mirror is a short over the same days."""
    T, D = [], np.zeros(ND)
    for a, z in pos_days:
        if z >= ND or a >= z: continue
        if night: pts = B.O[z, 0] - PX[a]; D[z] += pts * 2
        else: pts = PX[z] - PX[a]; D[a + 1:z + 1] += np.diff(PX[a:z + 1]) * 2
        c = (4 + 1) * .25 * 2 + 1.9; D[z] -= c; T.append(dict(k=z, a=a, d=1, risk=ATR[a] if np.isfinite(ATR[a]) else 250., pts=pts, why="TIME", usd=pts * 2 - c, opp=-pts * 2 - c))
    return T, D


def p_days(T, night=False, n=2000):
    o = K.mask(B, "2021-10-01", "2025-12-31"); X = [t for t in T if o[t["k"]]]; act = sum(t["usd"] for t in X); L = np.array([t["k"] - t["a"] for t in X]); lim = int(np.flatnonzero(o)[-1]); b = 0
    for _ in range(n):
        a = rng.integers(0, lim - L); s = ((B.O[a + L, 0] if night else PX[a + L]) - PX[a]).sum() * 2 - len(L) * 4.4; b += s >= act
    return (b + 1) / (n + 1)


def rsi2():
    d = np.diff(C, prepend=C[0]); u = pd.Series(np.maximum(d, 0)).ewm(alpha=.5).mean(); w = pd.Series(np.maximum(-d, 0)).ewm(alpha=.5).mean(); r = (100 * u / (u + w).clip(lower=1e-9)).to_numpy()
    s200, s5 = pd.Series(C).rolling(200).mean().to_numpy(), pd.Series(C).rolling(5).mean().to_numpy(); P = []; k = 200
    while k < ND:
        if r[k] < 10 and C[k] > s200[k]:
            z = k + 1
            while z < ND - 1 and C[z] <= s5[z]: z += 1
            P.append((k, z)); k = z
        else: k += 1
    return P


def ibs():
    H, L = B.H.max(1), B.L.min(1); i = (C - L) / np.maximum(H - L, .25); return [(k, k + 1) for k in range(ND - 1) if i[k] < .2]


def tom():
    m = np.array([d[:7] for d in B.days]); f = [k for k in range(1, ND) if m[k] != m[k - 1]]; return [(k - 2, k + 2) for k in f if k >= 2 and k + 2 < ND]


def row(nm, T, D=None, pdv=None, wk=None):
    v = np.array([t["usd"] if "usd" in t else K.usd(t) for t in T]); R = v / (np.array([t["risk"] for t in T]) * 2)
    DR = K.daily(B, T, R) if D is None else D / 500.; m = SC.mill(B, DR, T, R, meta); s = SC.standard(B, T, v, 1, D, pdv)
    x = {"rule": nm, "tab": K.table(B, T, v), "mill": m, "std": s}; a = x["tab"]
    print(f"{nm:34s} {a['all']['n']:5d}t {a['all']['wk']:4.1f}/wk 21-25 ${a['2021-25']['net']:7,d} PF {a['2021-25']['pf']:4.2f} | 26 ${a['2026']['net']:7,d} PF {a['2026']['pf']:4.2f} | mill p {m['p']:.4f} Sh {m['sharpe']:5.2f} G1{int(m['G1'])} G2{int(m['G2'])} G3{int(m['G3'])} | house {int(s['house'])} | STD t {s['t']:5.2f} 26 {s['net26']:6d} p {s['p_twin']:.3f} wo10 {s['wo10']:7d} -> {'PASS' if s['pass'] else 'no'}")
    return x


if __name__ == "__main__":
    out = [row("Noise area (Zarattini 2024)", noise()), row("5-min opening range (Zarattini 2023)", orb5()), row("15-min opening range", orb(3)), row("30-min opening range", orb(6)), row("Gao first half hour -> last", gao())]
    for nm, P, ni in (("RSI(2) < 10 above 200-day", rsi2(), False), ("IBS < 0.2, next close", ibs(), False), ("Overnight drift", [(k, k + 1) for k in range(ND - 1)], True), ("Turn of the month", tom(), False), ("Just owning NQ (one day at a time)", [(k, k + 1) for k in range(ND - 1)], False)):
        T, D = held(P, ni); out.append(row(nm, T, D, p_days(T, ni) if len(T) < 1000 else None))
    T, D = held([(0, ND - 1)]); o = K.mask(B, "2021-10-01", "2025-12-31"); print("own and hold, no daily cost: daily t 2021-25", round(K.tval(D[o]), 2), "Sharpe", round(D.mean() / D.std() * 252 ** .5, 2), "net", round(D.sum()))
    json.dump(out, open(os.path.join(K.HERE, "known.json"), "w"), indent=0, default=float)
