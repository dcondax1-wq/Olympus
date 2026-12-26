"""Family C (see PREREG.md): what is the final max / min, given the max / min so far, the temperature now and the blend's path for the rest of the day.
The weather part is fitted on Mar 1 - Aug 31 weather only (no prices); the mix with the price is a logistic fit.  python study_c.py [final rule ...]"""
from lib import *
from study_ab import per
import study_ab
ST = stations(); FINAL = len(sys.argv) > 1 and sys.argv[1] == "final"; HRS = (12, 14, 16, 18, 20)


def state(s, k, day, t):
    a, b = s.seen(k, day, t), s.ahead(k, day, t)
    if not a or not b: return None
    q = s.blend(k, day, t); g = 1 if k == "x" else -1; M = a[0]
    # everything in "how far beyond the extreme so far" units; positive = the blend's path still goes beyond it
    return M, [1., g * (b[0] - M), g * (a[1] - b[1]), g * ((q[0] if q else b[0]) - M)], round(M)


class Rise:
    """beyond = max(E, X): E = small jump of the official number over the reports (empirical), X = normal around a linear mean (censored fit by EM)"""
    def __init__(s, X, r):
        X, r = np.array(X), np.array(r, float); far = X[:, 1] < -4; e = r[far] if far.sum() > 150 else r[X[:, 1] < -2]
        s.E = np.array([(e <= j).mean() if len(e) else 1. for j in range(0, 6)]); s.E[-1] = 1; c = 1.5; o = r > c
        b, sd = np.linalg.lstsq(X, np.maximum(r, 0), rcond=None)[0], 2.
        for _ in range(150):
            mu = X @ b; a = (c - mu) / sd; F = np.clip(Phi(a), 1e-9, 1); f = np.exp(-a * a / 2) / math.sqrt(2 * math.pi)
            y = np.where(o, r, mu - sd * f / F); v = np.where(o, 0, sd * sd * (1 - a * f / F - (f / F) ** 2)); b = np.linalg.lstsq(X, y, rcond=None)[0]; sd = max(.5, math.sqrt(float(((y - X @ b) ** 2 + v).mean())))
        s.b, s.sd, s.n = b, sd, len(r)

    def cdf(s, x, j):
        """chance that the official extreme ends at most j whole degrees beyond the extreme so far"""
        j = np.asarray(j, float); return np.where(j < 0, 0, s.E[np.clip(j, 0, 5).astype(int)]) * Phi((j + .5 - np.dot(x, s.b)) / s.sd)


def fit():
    fn = f"{W}/rise.pkl"
    if os.path.exists(fn): return pickle.load(open(fn, "rb"))
    D = collections.defaultdict(lambda: ([], []))
    for st, s in ST.items():
        if s.abroad: continue
        for day, hl in s.cli.items():
            if not "2026-03-02" <= day < FIT_END: continue
            for k in "xn":
                y = hl[k == "n"]
                if not isinstance(y, (int, float)): continue
                for h in HRS:
                    z = state(s, k, day, day0(st, day) + h * 3600)
                    if z:
                        r = (y - z[2]) * (1 if k == "x" else -1)
                        if -2 <= r < 40: D[k, h][0].append(z[1]); D[k, h][1].append(max(r, 0))
    M = {q: Rise(*v) for q, v in D.items()}; pickle.dump(M, open(fn, "wb")); return M


def probs(mod, z, v, k):
    c = [(m["hi"] - z[2]) if k == "x" else (z[2] - m["lo"]) for m in v]
    if k == "x": u = mod.cdf(z[1], c); u[-1] = 1; return np.diff(np.r_[0, u])
    u = mod.cdf(z[1], c); u[0] = 1; return -np.diff(np.r_[u, 0])


L = lambda p: np.log(np.clip(p, .004, .996) / (1 - np.clip(p, .004, .996)))


def logit(X, y, l2=1e-3):
    b = np.zeros(X.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-X @ b)); w = np.maximum(p * (1 - p), 1e-6); H = (X * w[:, None]).T @ X + l2 * np.eye(len(b)); b += np.linalg.solve(H, X.T @ (y - p) - l2 * b)
    return b


def rows(ms, M):
    out = []
    for e, v in events(ms).items():
        m = v[0]; s = ST.get(m["stn"])
        if not s or s.abroad: continue
        for h in HRS:
            t = day0(m["stn"], m["day"]) + h * 3600; z = state(s, m["kind"], m["day"], t)
            if not z: continue
            qs = [quote(x, t, 3 * 3600) for x in v]
            if any(q is None for q in qs): continue
            p = np.clip([(q[0] + q[1]) / 2 for q in qs], .003, 1); out.append(dict(ms=v, h=h, k=m["kind"], t=t, qs=qs, mid=p / p.sum(), mod=np.clip(probs(M[m["kind"], h], z, v, m["kind"]), 0, 1), day=m["day"], z=z, y=np.array([x["y"] for x in v], float)))
    return out


def main():
    M = fit(); info = {f"{k}{h}": dict(n=m.n, b=[round(float(x), 2) for x in m.b], sd=round(m.sd, 2), jump=[round(float(x), 3) for x in m.E]) for (k, h), m in M.items()}
    O = rows(load(), M); R = rows(load(True), M) if FINAL else O; B = collections.defaultdict(list); mix = {}
    for k in "xn":
        for h in HRS:
            cut = FIT_END if k == "x" else "2026-10-08"; tr = [r for r in O if r["k"] == k and r["h"] == h and r["day"] < cut]
            if len(tr) < 60: print("few", k, h, len(tr)); continue
            X = np.concatenate([np.c_[np.ones(len(r["mid"])), L(r["mid"]), L(r["mod"])] for r in tr]); y = np.concatenate([r["y"] for r in tr]); b = logit(X, y)
            te = [r for r in O if r["k"] == k and r["h"] == h and r["day"] >= cut]; f = lambda r: 1 / (1 + np.exp(-np.c_[np.ones(len(r["mid"])), L(r["mid"]), L(r["mod"])] @ b)); g = lambda r: f(r) / f(r).sum()
            br = lambda q, rr: round(float(np.concatenate([(q(r) - r["y"]) ** 2 for r in rr]).mean()), 5)
            mix[f"{'high' if k == 'x' else 'low'} {h}h"] = dict(events=len(tr), weights=[round(float(z), 3) for z in b], check_events=len(te), brier_market=br(lambda r: r["mid"], te), brier_model=br(lambda r: r["mod"], te), brier_mix=br(g, te))
            for r in R:
                if r["k"] != k or r["h"] != h: continue
                for gap in (.03, .06): n = f"C late day {'high' if k == 'x' else 'low'} {h}h gap {gap*100:.0f}c"; B[n] += pick(r["ms"], g(r), r["qs"], r["t"], gap, "C")
    keep = sys.argv[2:]; out = {}
    for n, v in B.items():
        if keep and n not in keep: continue
        out[n] = per(v)
    study_ab.FINAL = FINAL
    json.dump(dict(rise=info, mix=mix, rules=out), open(f"{HERE}/{'final' if FINAL else 'result'}_c.json", "w"), indent=0); pickle.dump({n: v for n, v in B.items() if not keep or n in keep}, open(f"{W}/bets_c{'_final' if FINAL else ''}.pkl", "wb"))
    for k, v in info.items(): print(k, v)
    for k, v in mix.items(): print(k, v)
    for k, v in sorted(out.items()): print(f"{k:34s}", *(f"{a}: n{z['n']} {z.get('roi', 0)*100:+.1f}% {[round(q*100, 1) for q in z.get('ci', [])]}" for a, z in v.items()))


if __name__ == "__main__": main()
