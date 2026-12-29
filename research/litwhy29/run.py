"""python -X utf8 research/litwhy29/run.py  (PREREG.md). LIT untouched; made-up minutes only fill the missing years."""
import json, os, sys, collections
from multiprocessing import get_context
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "night1228", "oldyears"))
import exam, exam_b as X
from engine import lit
from scipy.spatial import cKDTree
YS = [("2021-25", "2021-01-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31"), ("2026", "2026-01-01", "2026-12-31")]; NV = 100


def donors():
    B = REAL; t5 = B.t // 300 * 300; s = np.flatnonzero(np.r_[True, np.diff(t5) > 0]); n = np.diff(np.r_[s, B.n]); s = s[n == 5]; ix = s[:, None] + np.arange(5)
    P = np.stack([B.o[ix], B.h[ix], B.l[ix], B.c[ix]], -1); lo = P[..., 2].min(1); R = P[..., 1].max(1) - lo; k = (R >= 2) & (B.day[s] >= 0); P, lo, R, s = P[k], lo[k], R[k], s[k]
    N = ((P - lo[:, None, None]) / R[:, None, None]).astype("float32"); return N, np.c_[N[:, 0, 0], N[:, 4, 3], .15 * np.log(R)], B.day[s]


def cut(seed):
    """one made-up version: every 5-minute bar becomes five minutes that rebuild it"""
    M = X.M; g = np.random.default_rng(seed); pick = NEAR[np.arange(M.n), (g.random(M.n) * NOK).astype(int)]; R = (M.h - M.l)[:, None, None]; Y = M.l[:, None, None] + N[pick] * R; Y = np.round(Y / .25) * .25
    Y[:, 0, 0] = M.o; Y[:, 4, 3] = M.c; Y = np.clip(Y, M.l[:, None, None], M.h[:, None, None]); Y[..., 1] = Y.max(-1); Y[..., 2] = Y.min(-1); Y = Y.reshape(-1, 4)
    t = (M.t[:, None] + 60 * np.arange(5)).ravel(); return lit.XBars(t, Y[:, 0], Y[:, 1], Y[:, 2], Y[:, 3], (M.mod[:, None] + np.arange(5)).ravel(), np.repeat(M.day_of, 5), 60, set(range(len(M.days))))


def one(seed):
    X.B1 = cut(seed); T = X.run(None); return [(t["day"], X.usd(t), t["exit"], float(t["mfe"]), int(t["entry_t"]), t["dir"]) for t in T]


def span(rows, a, z): return [r for r in rows if a <= r[0] <= z]
def steps(rows):
    n = len(rows); one_r = [r for r in rows if r[3] >= 1]; return dict(n=n, avg=round(np.mean([r[1] for r in rows]), 1) if n else 0, reach_1R=round(100 * len(one_r) / max(1, n), 1), then_target=round(100 * sum(r[2] == "TARGET" for r in one_r) / max(1, len(one_r)), 1), avg_after_1R=round(np.mean([r[1] for r in one_r]), 1) if one_r else 0, avg_never=round(np.mean([r[1] for r in rows if r[3] < 1]), 1) if n > len(one_r) else 0)
def ends(rows): c = collections.defaultdict(lambda: [0, 0.]); [c.__setitem__(r[2], [c[r[2]][0] + 1, c[r[2]][1] + r[1]]) for r in rows]; return {k: (v[0], round(v[1])) for k, v in sorted(c.items(), key=lambda q: -q[1][1])}


def twin(a):
    t, later = a; ny = X.dt.datetime.fromtimestamp(t["entry_t"], X.H.ET); risk = (t["entry_px"] - t["stop_px"]) * t["dir"]; tp = (t["target_px"] - t["entry_px"]) * t["dir"]; o = []
    for k in later:
        day = X.dt.date.fromisoformat(X.M.days[k][0]) - X.dt.timedelta(days=1 if ny.hour >= 18 else 0); e = int(X.dt.datetime(day.year, day.month, day.day, ny.hour, ny.minute, tzinfo=X.H.ET).timestamp())
        for d in (1, -1):
            x = X.again(e, k, d, risk, tp)
            if x: o.append((t["day"], X.usd(x), x["exit"], float(x["mfe"])))
    return o


if __name__ == "__main__":
    OUT = {}; X.market(True); REAL = lit.bars_1m(X.M); M = X.M; full = sorted(REAL.full); d26 = [M.days[k][0] for k in full if M.days[k][0] >= "2026-01-01"]; idx = {d: k for k, (d, _, _) in enumerate(M.days)}
    X.B1 = REAL; T = X.run(d26); real = [(t["day"], X.usd(t), t["exit"], float(t["mfe"]), int(t["entry_t"]), t["dir"]) for t in T]; T5 = X.run(d26, "5m"); five = [(t["day"], X.usd(t), t["exit"], float(t["mfe"]), int(t["entry_t"]), t["dir"]) for t in T5]; s = lambda r: sum(q[1] for q in r)
    print("2026, same days: real 1-minute", len(real), round(s(real)), "| 5-minute", len(five), round(s(five))); ks = [idx[d] for d in d26]; at = {k: i for i, k in enumerate(ks)}
    print("\nQ1 how trades end"); [print("  ", n, ends(span(real, a, z))) for n, a, z in YS[1:]]; OUT["Q1"] = {n: ends(span(real, a, z)) for n, a, z in YS[1:]}
    v = sorted((q[1] for q in real), reverse=True); OUT["best"] = {k: round(sum(v[:k])) for k in (5, 10, 20)}; print("   best 5 / 10 / 20 trades make", OUT["best"], "of", round(sum(v)))
    with get_context("fork").Pool(4) as p: W = sum(p.map(twin, [(t, ks[at[idx[t["day"]]] + 1:at[idx[t["day"]]] + 21]) for t in T], chunksize=4), [])
    print("\nQ2 steps, 2026 real minutes"); [print(f"   {n:13s} LIT {steps(span(real, a, z))}\n{'':17s}twins {steps(span(W, a, z))}") for n, a, z in YS[1:]]; OUT["Q2"] = {n: dict(lit=steps(span(real, a, z)), twins=steps(span(W, a, z))) for n, a, z in YS[1:]}
    key = lambda t: (t["day"], t["i"], t["dir"]); A, B = {key(t): X.usd(t) for t in T}, {key(t): X.usd(t) for t in T5}; both = A.keys() & B.keys(); D1, D5 = {k[0] for k in A}, {k[0] for k in B}
    only1, only5 = [A[k] for k in A.keys() - both], [B[k] for k in B.keys() - both]; OUT["Q3"] = dict(both=(len(both), round(sum(A[k] for k in both)), round(sum(B[k] for k in both))), only_1m=(len(only1), round(sum(only1))), only_5m=(len(only5), round(sum(only5))), days_only_1m=(len(D1 - D5), round(sum(v for k, v in A.items() if k[0] in D1 - D5))))
    ex = {key(t): (t["entry_px"], t["risk_pts"], t["entry_t"]) for t in T}; e5 = {key(t): (t["entry_px"], t["risk_pts"], t["entry_t"]) for t in T5}; OUT["Q3"]["same setups, 1m enters better by pts / earlier by min / smaller stop pts"] = [round(float(np.mean(q)), 1) for q in zip(*[((e5[k][0] - ex[k][0]) * k[2], (e5[k][2] - ex[k][2]) / 60, e5[k][1] - ex[k][1]) for k in both])]
    x1 = sorted(only1, reverse=True); OUT["Q3"]["only_1m best 5"] = round(sum(x1[:5])); print("\nQ3 the gap, setup by setup", OUT["Q3"])
    N, F, DD = donors(); R = M.h - M.l; r = np.maximum(R, .25); Q = np.c_[(M.o - M.l) / r, (M.c - M.l) / r, .15 * np.log(np.maximum(r, 2))]; _, NN = cKDTree(F).query(Q, k=60, workers=4); bad = DD[NN] == M.day_of[:, None]; o = np.argsort(bad, axis=1, kind="stable"); NEAR = np.take_along_axis(NN, o, 1)[:, :25]; NOK = np.minimum(25, np.maximum(1, (~bad).sum(1)))
    with get_context("fork").Pool(4) as p: V = p.map(one, range(NV), chunksize=5)
    in26 = set(d26); syn = np.array([s([q for q in v if q[0] in in26]) for v in V]); lo, hi = np.percentile(syn, [5, 95]); a, b = s(real), s(five); usable = bool(lo <= a <= hi and syn.mean() >= (a + b) / 2)
    OUT["Q4 check on 2026"] = dict(real=round(a), five=round(b), made_up_avg=round(syn.mean()), p5=round(lo), p95=round(hi), trades=round(np.mean([sum(q[0] in in26 for q in v) for v in V])), usable=usable); print("\nQ4 check on 2026", OUT["Q4 check on 2026"])
    days = [d for d, _, _ in M.days if "2021-10-18" <= d <= "2025-12-31"]; at = {d: i for i, d in enumerate(days)}; vec = np.zeros(len(days))
    for v in V:
        for q in v:
            if q[0] in at: vec[at[q[0]]] += q[1] / NV
    tot = np.array([s([q for q in v if q[0] in at]) for v in V]); yr = {y: round(sum(vec[i] for d, i in at.items() if d[:4] == y)) for y in ("2021", "2022", "2023", "2024", "2025")}; pm = exam.boot_p(vec); up = sum(yr[y] > 0 for y in ("2022", "2023", "2024", "2025"))
    OUT["Q4 2021-25"] = dict(avg=round(tot.mean()), month=round(tot.mean() / len(days) * 21), p5=round(np.percentile(tot, 5)), p95=round(np.percentile(tot, 95)), versions_up=int((tot > 0).sum()), luck=float(pm), years=yr, trades=round(np.mean([sum(q[0] in at for q in v) for v in V])), reading=("WORKED BEFORE" if vec.sum() > 0 and pm < .05 and up >= 3 else "DID NOT" if vec.sum() <= 0 else "NOT PROVEN") if usable else "HINT ONLY"); print("Q4 2021-25", OUT["Q4 2021-25"])
    old = sum((span(v, "2021-10-18", "2025-12-31") for v in V[:20]), []); n26 = sum(([q for q in v if q[0] in in26] for v in V[:20]), []); print("   steps on made-up minutes 2021-25", steps(old), "\n   the same 2026", steps(n26), "\n   ends 2021-25 per version", {k: (round(x[0] / 20), round(x[1] / 20)) for k, x in ends(old).items()}); OUT["Q2 made-up"] = {"2021-25": steps(old), "2026": steps(n26), "ends 2021-25": {k: (x[0] / 20, x[1] / 20) for k, x in ends(old).items()}}
    qd = collections.defaultdict(list); qm = collections.defaultdict(float); rk = collections.defaultdict(list)
    for (d, a_, z_) in M.days: qd[d[:4] + "Q" + str((int(d[5:7]) + 2) // 3)].append(float(M.h[a_:z_].max() - M.l[a_:z_].min()))
    for d, i in at.items(): qm[d[:4] + "Q" + str((int(d[5:7]) + 2) // 3)] += vec[i]
    for q in real: qm[q[0][:4] + "Q" + str((int(q[0][5:7]) + 2) // 3)] += q[1]
    QS = sorted(qm); rng = [np.mean(qd[k]) for k in QS]; from scipy.stats import spearmanr; c = spearmanr(rng, [qm[k] for k in QS]); OUT["Q5"] = dict(quarters={k: (round(r_), round(qm[k])) for k, r_ in zip(QS, rng)}, link=round(float(c[0]), 2), luck=round(float(c[1]), 3), link_before_2026=round(float(spearmanr(rng[:-4], [qm[k] for k in QS[:-4]])[0]), 2)); print("\nQ5", OUT["Q5"])
    json.dump(OUT, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda q: q.item() if hasattr(q, "item") else str(q))
