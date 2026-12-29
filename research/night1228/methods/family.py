"""Part A, kindest case: a whole 1,080-variant family with a planted edge through the mill's own v3 path (Stages A-D of tools/ideamill.hier).
python -X utf8 family.py [reps] -> family.json (4 processes)"""
import json, os, sys, time
import multiprocessing as mp
import numpy as np
import gatesim as GS, ideamill as IM, grammar as G
B, ND, SL = GS.B, GS.ND, GS.SL
CELLS = [("PF1.00", 1.0), ("PF1.20", 1.2), ("PF1.30", 1.3), ("PF1.50", 1.5)]
VAR = [I for I in G.ideas() if I["trigger"] == "or_break" and I["dir"] == "with"]           # the 1,080 shapes of one family


def init():
    global X, IX
    X = {tf: G.context(tf) for tf in G.TFS}; IX = {}
    for tf, mn in (("5m", 5), ("15m", 15), ("1h", 60)):                                    # the bar that CLOSES at each slot
        pos = {int(t): i for i, t in enumerate(X[tf]["time"])}
        IX[tf] = np.array([[pos.get(int(B.t[k, j]) + 300 - mn * 60, -1) for j in SL] for k in range(ND)])


def one(a):
    name, q, tpw, seed = a; rng = np.random.default_rng(seed); d, s, sd = GS.draw(rng, "T", tpw, q); side = np.where(sd == 0, 1, -1)
    sig = {}
    for tf in G.TFS:
        v = np.zeros(X[tf]["n"], np.int8); i = IX[tf][d, s]; g = i >= 0; v[i[g]] = side[g]; sig[tf] = v
    fam = []
    for I in VAR:
        XX = X[I["tf"]]; G._SIG[(I["tf"], "or_break", "with")] = sig[I["tf"]]
        di, r, g = G.run_idea(XX, I); days = XX["udays"][di]; m = (days >= IM.DISC[0]) & (days <= IM.DISC[1])
        if m.sum() < IM.MIN_DISC: continue
        x = IM.daily_series(di, r, XX, IM.DISC); fam.append((IM.boot_p(x), x, di, r, XX, float(r[m].mean())))
    if not fam: return name, tpw, 0, 0, 0, 0, 0
    ps = [f[0] for f in fam]; F = GS.NF + 1
    ok = IM.bh(np.array([v for v in GS.FP.values()] + [IM.simes(ps)]), IM.Q_FDR); A = bool(ok[-1]); nB = nC = nD = 0
    if A:
        sv = float(np.array([IM.sharpe(f[1]) for f in fam]).var())
        for f, o in zip(fam, IM.bh(ps, IM.Q_FDR * ok.sum() / F)):
            if not (o and f[5] > 0): continue
            nB += 1
            if IM.dsr(f[1], len(fam), sv)[0] < IM.DSR_MIN: continue
            nC += 1; H = [IM.span_stats(f[2], f[3], f[4], sp) for sp in IM.HOLD.values()]
            nD += all(h["n"] >= IM.MIN_HOLD and (h["mean_r"] or 0) > 0 and (h["pf"] or 0) >= IM.PF_HOLD for h in H)
    return name, tpw, len(fam), int(A), nB, nC, nD


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 40; t0 = time.time()
    jobs = [(n, GS.solve("T", v), w, 1000 * i + 10 * c + w) for i in range(reps) for c, (n, v) in enumerate(CELLS) for w in (3, 5)]
    out = {}
    with mp.get_context("fork").Pool(4, init) as P:
        for n, w, nf, A, b, c, d in P.imap_unordered(one, jobs, 1): out.setdefault(f"{n} {w}/wk", []).append((nf, A, b > 0, c > 0, d > 0, d))
    R = {k: dict(families=len(v), tested_variants=round(float(np.mean([x[0] for x in v]))), stageA=round(100 * np.mean([x[1] for x in v]), 1), stageB=round(100 * np.mean([x[2] for x in v]), 1),
                 stageC=round(100 * np.mean([x[3] for x in v]), 1), stageD=round(100 * np.mean([x[4] for x in v]), 1)) for k, v in sorted(out.items())}
    json.dump(R, open(os.path.join(GS.K.HERE, "family.json"), "w"), indent=1)
    for k, v in R.items(): print(k, v)
    print(round(time.time() - t0), "s")
