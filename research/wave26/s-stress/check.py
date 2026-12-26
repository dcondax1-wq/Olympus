"""s-stress, after the run: rebuild x-team's own numbers on the same paths, who dies and how, what followed a bad week, cash-only six months. Writes check.json"""
import sys, collections, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import *
out = {}
def fleet(idx, al):
    F = [X.Account(m, False) for m in X.NAMES]; how = {}
    for k, i in enumerate(idx):
        for x in F: x.begin(k, 0)
        for tr, (go, top3) in zip(D[i], al[k]):
            if not go: continue
            risk, rr = INFO[tr[8]][:2]; act = [x for x in F if not (x.lost or x.done) and (x.e or x.f)]
            for x in (F if not top3 else sorted(act, key=lambda x: -((x.e or x.f).bal + (x.e or x.f).dp - (x.e or x.f).floor))[:3]): x.book(tr, x.want(tr, risk, rr))
        for x in F:
            x.end()
            if x.lost and x.name not in how: how[x.name] = ("floor" if (x.e or x.f).bal <= (x.e or x.f).floor + 1e-6 else "too little room", k + 1)
    return F, how
def cash(a):
    sp, ru = a; lo, hi = X.R.SPLITS[sp]; pool = [i for i, d in enumerate(SS) if lo <= d <= hi]; rng = np.random.default_rng(X.SEED); r = []
    for _ in range(2000):
        idx = [pool[j] for j in X.R.block_indices(126, len(pool), rng, 5)]; F, _h = fleet(idx, allowed(ru, idx, [k // 5 for k in range(126)]))
        r.append(sum(x.cash for x in F) - sum(X.PRICE[x.name] for x in F if x.lost))
    return sp, ru, round(float(np.mean(r))), round(float(np.std(r) / 2000 ** .5))
if __name__ == "__main__":
    with Pool(3) as p:
        for sp, ru, v, se in p.imap(cash, [(sp, ru) for sp in X.R.SPLITS for ru in RULES]): out.setdefault("cash126", {}).setdefault(ru, {})[sp] = [v, se]
    old = json.load(open(os.path.join(ROOT, "research/quant/x-team/results.json")))["results"]; out["x_team_A"] = {sp: old[f"{sp}|A|126"]["net"] for sp in X.R.SPLITS}
    print(json.dumps(out["cash126"], indent=0), out["x_team_A"])
    S = json.load(open(os.path.join(HERE, "results.json")))["score_all"]; worst = sorted(S, key=lambda d: S[d])[:20]; W = weeks(); by = {}
    for g in ("worst", "normal 2021-25", "normal 2026"):
        c = collections.Counter(); n = 0
        for w, ix in W.items():
            d = SS[ix[0]]
            if (d in worst) != (g == "worst") or (g != "worst" and (d >= "2026") != g.endswith("2026")): continue
            n += 1; F, how = fleet(ix, allowed("A", ix)); c.update((m, h[0]) for m, h in how.items())
        by[g] = {"weeks": n, **{f"{m}: {h}": v for (m, h), v in sorted(c.items())}}
    out["first_week_deaths"] = by; print(json.dumps(by, indent=0))
    # what came after: R of the next 15 sessions
    R1 = [sum(tr[2] / tr[1] for tr in d) for d in D]; nx = {}
    for nm, f in (("worst 20", lambda d: d in worst), ("the rest", lambda d: d not in worst)):
        v = [sum(R1[ix[-1] + 1:ix[-1] + 16]) for ix in W.values() if f(SS[ix[0]]) and ix[-1] + 16 <= len(SS)]; nx[nm] = {"n": len(v), "avg_R": round(float(np.mean(v)), 2), "se": round(float(np.std(v) / len(v) ** .5), 2), "up_%": round(100 * float(np.mean(np.array(v) > 0)))}
    out["next_15_sessions"] = nx; print(nx); print(collections.Counter(d[:4] for d in worst))
    json.dump(out, open(os.path.join(HERE, "check.json"), "w"), indent=1)
