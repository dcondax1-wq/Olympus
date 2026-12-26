"""Family F (see PREREG.md, Added): which public things known at the decision predict the market's miss?  python study_f.py [final rule ...]"""
from study_ab import *
import study_ab
NAMES = ["constant", "blend minus market", "blend revision", "warmer now than the blend's path", "own miss yesterday", "others' miss yesterday"]


def feats(R):
    M = {(x["s"], x["day"], x["w"]): x["val"] - x["mu"] for x in R}; A = collections.defaultdict(list)
    for (s, d, w), v in M.items(): A[d, w, "HIGH" in s].append((s, v))
    for x in R:
        s = ST[x["stn"]]; x["X"] = None; k = (x["k"], x["day"])
        v = [z for z in s.nb.get(k, ()) if z[0] + 7200 <= x["t"]]
        if not v: continue
        prev = [z for z in v if v[-1][0] - z[0] >= 6 * 3600]; b = v[-1][1]; rev = b - prev[-1][1] if prev else 0
        a = s.ahead(x["k"], x["day"], x["t"]); i = bisect.bisect_right(s.ot, x["t"] - 300) - 1; now = s.o[i][1] if i >= 0 and x["t"] - s.ot[i] < 5400 else None
        r = bisect.bisect_right(s.runs, x["t"] - 7200) - 1; g = 0
        if r >= 0 and now is not None: p = s.tmp[s.runs[r]]; g = now - np.interp(x["t"], [z[0] for z in p], [z[1] for z in p])
        d = str(dt.date.fromisoformat(x["day"]) - dt.timedelta(2 if x["w"] == "evening" else 1)); hi = x["k"] == "x"
        o = [z for q, z in A.get((d, x["w"], hi), []) if q != x["s"]]
        x["X"] = [1., b - x["mu"], rev, float(np.clip(g, -8, 8)), float(np.clip(M.get((x["s"], d, x["w"]), 0), -5, 5)), float(np.mean(o)) if o else 0.]


def main():
    O = table(load()); feats(O); N = table(load(True)) if FINAL else []
    if FINAL: feats(N)
    B = {}; info = {}
    for w in HOURS:
        for k, cut in (("x", FIT_END), ("n", "2026-10-08")):
            tr = [x for x in O if x["w"] == w and x["k"] == k and x["day"] < cut and x["X"]]; X = np.array([x["X"] for x in tr]); y = np.clip([x["val"] - x["mu"] for x in tr], -6, 6)
            b = np.linalg.solve(X.T @ X + np.diag([0, 5, 5, 5, 5, 5.]), X.T @ y); e = y - X @ b; H = np.linalg.inv(X.T @ X); u, ix = np.unique([x["day"] for x in tr], return_inverse=True)
            G = np.stack([np.bincount(ix, X[:, j] * e) for j in range(6)], 1); se = np.sqrt(np.diag(H @ (G.T @ G) @ H)); te = [x for x in O if x["w"] == w and x["k"] == k and x["day"] >= cut and x["X"]]
            yt = np.array([x["val"] - x["mu"] for x in te]); f = np.array([x["X"] for x in te]) @ b
            info[f"{w} {'high' if k == 'x' else 'low'}"] = dict(n=len(tr), weights={n: [round(float(a), 3), round(float(a / s), 1)] for n, a, s in zip(NAMES, b, se)}, r2_fit=round(float(1 - (e ** 2).sum() / (y ** 2).sum()), 4),
                r2_check=round(float(1 - ((yt - f) ** 2).sum() / (yt ** 2).sum()), 4), n_check=len(te))
            for g in (.03, .06):
                n = f"F what it missed {w} {'high' if k == 'x' else 'low'} gap {g*100:.0f}c"; B[n] = []
                for x in (N if FINAL else O):
                    if x["w"] == w and x["k"] == k and x["X"]: B[n] += pick(x["ms"], buckets(x["ms"], x["mu"] + float(np.dot(x["X"], b)), x["sd"]), x["qs"], x["t"], g, "F")
    keep = sys.argv[2:]; B = {k: v for k, v in B.items() if not keep or k in keep}; out = {k: per(v) for k, v in B.items()}
    json.dump(dict(info=info, rules=out), open(f"{HERE}/{'final' if FINAL else 'result'}_f.json", "w"), indent=0); pickle.dump(B, open(f"{W}/bets_f{'_final' if FINAL else ''}.pkl", "wb"))
    for k, v in info.items(): print(k, json.dumps(v))
    for k, v in sorted(out.items()): print(f"{k:38s}", *(f"{a}: n{z['n']} {z.get('roi', 0)*100:+.1f}% {[round(q*100, 1) for q in z.get('ci', [])]}" for a, z in v.items()))


if __name__ == "__main__": main()
