"""Addendum 3: random twins on later days. python placebo.py S1|S2|S3 -> placebo_<X>.json"""
from lane import *
who = sys.argv[1]; M = Mkt(); R = M.R; rng = np.random.default_rng(21); NW = 4000
K = [int(k) for k, a, l in zip(R.k, R.adr, R["loc"]) if a == a and l == l]; W = [w for k in K if (w := getattr(M, who.lower())(k))]; n = len(W); nd = len(M.B.days)
def two(k, j, w):                                   # both sides of the same trade: [(net, gross), (net, gross)]
    td = None if w["tgt"] is None else abs(w["tgt"] - w["entry"]); e = M.B.O[k, j + 1]; r = []
    for d in (1, -1):
        x = M.walk(k, j, d, e - d * w["risk"], None if td is None else e + d * td); r.append((pnl(x), x["pts"] * PV) if x else (0., 0.))
    return r
J = sorted({w["j"] for w in W}); c = collections.Counter(w["j"] for w in W); pj = np.array([c[j] for j in J], float); pj /= pj.sum()
later = np.full((n, 20, 2, 2), np.nan); same = np.zeros((n, 2, 2)); rt = np.zeros((n, len(J), 2, 2)); room = np.zeros(n, int)
for i, w in enumerate(W):
    same[i] = two(w["k"], w["j"], w); room[i] = min(20, nd - 1 - w["k"])
    for s in range(room[i]): later[i, s] = two(w["k"] + s + 1, w["j"], w)
    for b, j in enumerate(J): rt[i, b] = two(w["k"], j, w)
ok = room > 0; I = np.arange(n); real = np.array([pnl(w) for w in W]); rg = np.array([w["pts"] * PV for w in W]); y = np.array([w["day"] for w in W])
def world(kind):
    s = rng.integers(0, 2, n)
    if kind == "moved 1-20 days later, random side": v = later[I, (rng.random(n) * np.maximum(room, 1)).astype(int), s]; return np.where(ok[:, None], v, 0.)
    if kind == "same day and time, random side": return same[I, s]
    return rt[I, rng.choice(len(J), n, p=pj), s]
out = dict(trades=n, no_later_day=int((~ok).sum()))
for kind in ("moved 1-20 days later, random side", "same day and time, random side", "same day, random time and side"):
    X = np.stack([world(kind) for _ in range(NW)]); o = {}
    for nm, a, z in SPANS:
        if nm not in ("2021-25", "26H1", "26H2", "all"): continue
        m = (y >= a) & (y <= z) & ok; t = X[:, m, 0].sum(1); g = X[:, m, 1].sum(1); o[nm] = dict(real=round(real[m].sum()), random_mean=round(t.mean()), p=round(float((1 + (t >= real[m].sum()).sum()) / (NW + 1)), 4), real_before_costs=round(rg[m].sum()), random_before_costs=round(g.mean()), random_before_costs_a_trade=round(g.mean() / m.sum(), 2))
    out[kind] = o
json.dump(out, open(os.path.join(HERE, f"placebo_{who}.json"), "w"), indent=1); print(who, n, out["no_later_day"])
for k, v in out.items():
    if isinstance(v, dict): print(" ", k); [print("    ", a, b) for a, b in v.items()]
