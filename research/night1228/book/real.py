"""Stage 2: is it real? luck bar, walk-forward, every trio, twins, best trades out, late, worst fills, ES, settings. python -X utf8 real.py"""
import pickle, itertools
from engine import *
from run import IDS, price, walk_pick, sharpe, span_sum

m = Mkt(); R = pickle.load(open(os.path.join(HERE, "cache.pkl"), "rb"))
P = {r: price(m, R[r]) for r in IDS}
V = {}
for r in IDS: dd, V[r] = daily(m, P[r])
A, Z = SPAN["2021-25"]; A6, Z6 = SPAN["2026"]; AH1, ZH1 = SPAN["2026H1"]; AH2, ZH2 = SPAN["2026H2"]
qo, q6 = (dd >= A) & (dd <= Z), (dd >= A6) & (dd <= Z6)
q61, q62 = (dd >= AH1) & (dd <= ZH1), (dd >= AH2) & (dd <= ZH2)
OUT = {}
S1 = json.load(open(os.path.join(HERE, "stage1.json"))); PICK = S1["pick"]
BOOKS = {"B1": PICK[:1], "B2": PICK[:2], "B3": PICK, "NOISE": ["NOISE"], "N3": ["O5", "IBX", "NOISE"]}
rng = np.random.default_rng(28)

print("== correlation cap, every value (registered 0.30)")
both = S1["both"]
for cap in (.15, .20, .25, .30, .35, .40, .50, .70):
    g = walk_pick(V, dd, both, A, Z, cap); s = sum(V[r] for r in g)
    print(f"  {cap:.2f} {g}  2021-25 {s[qo].sum():+,.0f}  2026 {s[q61].sum():+,.0f} / {s[q62].sum():+,.0f}  corr with NOISE {np.corrcoef(s, V['NOISE'])[0,1]:.2f}")
    OUT.setdefault("cap", {})[cap] = dict(pick=g, old=float(s[qo].sum()), h1=float(s[q61].sum()), h2=float(s[q62].sum()))

print("== every trio of the 16 rules")
tri = [(c, sum(V[r] for r in c)) for c in itertools.combinations(IDS, 3)]
x = np.array([(s[qo].sum(), s[q61].sum(), s[q62].sum()) for _, s in tri]); b3 = sum(V[r] for r in PICK)
print(f"  {len(tri)} trios: money in 2021-25 {np.mean(x[:,0]>0):.0%}, in all three {np.mean((x>0).all(1)):.0%}, median {np.median(x,0).round()}; ours ranks 2021-25 {np.mean(x[:,0]>=b3[qo].sum()):.0%} from the top, 2026 {np.mean(x[:,1]+x[:,2]>=b3[q6].sum()):.0%}")
OUT["trios"] = dict(n=len(tri), pos_old=float(np.mean(x[:, 0] > 0)), pos_all3=float(np.mean((x > 0).all(1))), median=np.median(x, 0).tolist(), rank_old=float(np.mean(x[:, 0] >= b3[qo].sum())), rank_26=float(np.mean(x[:, 1] + x[:, 2] >= b3[q6].sum())))

print("== walk-forward: each half-year traded by the walk on earlier days only")
wf = []; tot = np.zeros(len(dd))
for y in range(2023, 2027):
    for a, z in ((f"{y}-01-01", f"{y}-06-30"), (f"{y}-07-01", f"{y}-12-31")):
        past = dd < dn(a); keep = [r for r in IDS if V[r][past].sum() > 0]
        g = walk_pick(V, dd, keep, 0, dn(a) - 1); q = (dd >= dn(a)) & (dd <= dn(z)); s = sum(V[r] for r in g)
        tot[q] = s[q]; wf.append((a[:7], g, float(s[q].sum()), float(V["NOISE"][q].sum()), float(sum(V[r][q].sum() for r in IDS) * 3 / 16)))
        print(f"  {a[:7]} {g}: {s[q].sum():+,.0f}   (NOISE alone {V['NOISE'][q].sum():+,.0f}, three random rules {wf[-1][4]:+,.0f})")
e = np.cumsum(tot); print(f"  total {tot.sum():+,.0f}, NOISE {sum(w[3] for w in wf):+,.0f}, random three {sum(w[4] for w in wf):+,.0f}; worst drop {(np.maximum.accumulate(np.r_[0,e])-np.r_[0,e]).max():,.0f}")
OUT["walkforward"] = dict(rows=wf, total=float(tot.sum()), noise=sum(w[3] for w in wf), rnd=sum(w[4] for w in wf))

print("== luck bar: rules with their average removed, same walk")
M = np.array([V[r] for r in IDS])


def fake(copies=1):
    rows = []
    for _ in range(copies):
        W = np.zeros_like(M)
        for q in (qo, q6):
            ix = np.flatnonzero(q); D = M[:, ix] - M[:, ix].mean(1, keepdims=True); n = len(ix)
            st = rng.integers(0, n - 5, n // 5 + 1); j = (st[:, None] + np.arange(5)).ravel()[:n]
            W[:, ix] = D[:, j]
        rows.append(W)
    return np.vstack(rows)


def quick(W):
    o, s6 = W[:, qo], W[:, q6].sum(1)
    keep = np.flatnonzero((o.sum(1) > 0) & (s6 > 0)); sh = o.mean(1) / o.std(1); got = []
    for r in sorted(keep, key=lambda r: -sh[r]):
        if all(np.corrcoef(o[r], o[g])[0, 1] < .30 for g in got): got.append(r)
        if len(got) == 3: break
    return (o[got].sum(), s6[got].sum()) if got else (0., 0.)


bo, b6 = b3[qo].sum(), b3[q6].sum()
for nm, cp, N in (("the 16 rules", 1, 2000), ("a shelf of 128 rules (16 x 8; what they were first chosen from)", 8, 400)):
    F = np.array([quick(fake(cp)) for _ in range(N)])
    r = dict(n=N, mean_old=float(F[:, 0].mean()), mean_26=float(F[:, 1].mean()), p_old=float((F[:, 0] >= bo).mean()), p_26=float((F[:, 1] >= b6).mean()), p_both=float(((F[:, 0] >= bo) & (F[:, 1] >= b6)).mean()),
             p_total=float((F.sum(1) >= bo + b6).mean()))
    print(f"  {nm}: pure luck gives {r['mean_old']:+,.0f} / {r['mean_26']:+,.0f} on average; as good as ours in 2021-25 {r['p_old']:.1%}, 2026 {r['p_26']:.1%}, in total {r['p_total']:.1%}, in both {r['p_both']:.1%}")
    OUT.setdefault("luck", {})[nm] = r

print("== random twins (20,000 draws): same day, stop, target and exit time; (a) same time, random side (b) random time 09:45-15:00 and side")
S, B = _days = __import__("engine")._days(m)
N = 20000


def usd(t): return cost(m, t) if t else 0.0


def twins(r, mode):
    """per trade an array of possible results"""
    res = []
    for t in R[r]:
        if r == "NOISE":
            k = B.pos[ds(t["d"])]; js = [int((m.M[t["e"]] - 575) // 5)] if mode == "side" else S.CHECKS[:11]; o = []
            for j in js:
                for d in (1, -1):
                    en = B.O[k, j + 1] + d * T
                    w = S.walk(B, k, j, d, en - d * (t["risk"] + T), "trail", trail=S.na_trail(B, 1.0, 14, d), upd="check")
                    o.append(usd(noise_trade(m, B, w)) if w else 0.0)
        else:
            tgd = None if t["tg"] is None else abs(t["tg"] - t["ref"]); xm = 570 if r == "NIGHT" else FLAT
            es = [t["e"]] if mode == "side" else (range(t["e"], t["e"] + 150, 6) if r == "NIGHT" else range(m.f[t["k"]] + 3, m.f[t["k"]] + 67))
            o = [usd(fill(m, e, d, m.O[e] - d * t["risk"], None if tgd is None else m.O[e] + d * tgd, xm)) for e in es for d in (1, -1)]
        res.append(np.array(o))
    return res


days_of = {r: np.array([t["d"] for t in R[r]]) for r in IDS}
sims = {}
for r in ["O5", "IBX", "OD", "NOISE"]:
    for mode in ("side", "time"):
        tw = twins(r, mode); acc = {p: np.zeros(N) for p in ("2021-25", "2026", "all")}
        for d, o in zip(days_of[r], tw):
            g = o[rng.integers(0, len(o), N)]; acc["2021-25" if d <= Z else "2026"] += g; acc["all"] += g
        sims[r, mode] = acc
        real = {p: span_sum(P[r], p) for p in acc}
        OUT.setdefault("twins", {})[f"{r}_{mode}"] = {p: dict(real=real[p], mean=float(acc[p].mean()), p=float(((acc[p] >= real[p]).sum() + 1) / (N + 1))) for p in acc}
        print(f"  {r:6s} {mode}: " + "  ".join(f"{p} real {real[p]:+,.0f} twins {acc[p].mean():+,.0f} p {OUT['twins'][f'{r}_{mode}'][p]['p']:.4f}" for p in acc))
for b, mem in BOOKS.items():
    if len(mem) < 2: continue
    for mode in ("side", "time"):
        o = {}
        for p in ("2021-25", "2026", "all"):
            a = sum(sims[r, mode][p] for r in mem); re = sum(span_sum(P[r], p) for r in mem); o[p] = dict(real=re, mean=float(a.mean()), p=float(((a >= re).sum() + 1) / (N + 1)))
        OUT["twins"][f"{b}_{mode}"] = o
        print(f"  {b:6s} {mode}: " + "  ".join(f"{p} p {o[p]['p']:.4f}" for p in o))

print("== attacks: 2021-25 / 2026 H1 / 2026 H2 $")
ES = Mkt("ES")
def three(tr): return [round(span_sum(tr, p)) for p in ("2021-25", "2026H1", "2026H2")]
for b, mem in BOOKS.items():
    base = [t for r in mem for t in P[r]]; row = {"as tested": three(base)}
    for q in (5, 10, 20):
        row[f"without best {q}"] = three(sorted(base, key=lambda t: t["usd"])[:-q])
        row[f"without best {q} of each period"] = [round(sum(sorted(t["usd"] for t in base if SPAN[p][0] <= t["d"] <= SPAN[p][1])[:-q])) for p in ("2021-25", "2026H1", "2026H2")]
    row["worst fills"] = three([t for r in mem for t in price(m, R[r], WORST)])
    row["one bar late"] = three([t for r in mem for t in price(m, run_rule(m, r, late=1))])
    row["longs"] = three([t for t in base if t["s"] > 0]); row["shorts"] = three([t for t in base if t["s"] < 0])
    row["ES, 1 MES (from Apr 2025)"] = three([dict(t, usd=cost(ES, t, (2, 1))) for r in mem for t in run_rule(ES, r)])
    row["NQ over the same months as ES"] = [round(sum(t["usd"] for t in base if dn("2025-05-14") <= t["d"] <= Z))] + three(base)[1:]
    OUT.setdefault("attacks", {})[b] = row
    print(f"  {b} {mem}"); [print(f"     {k:32s} {v}") for k, v in row.items()]

print("== settings one step each side: 2021-25 / 2026 H1 / 2026 H2 $")
nv = 0
for r in IDS:
    for kw in (NEAR.get(r) or [dict(vm=.75), dict(vm=1.25), dict(start=(10, 30)), dict(maxn=1), dict(maxn=2), dict(exit="fixed"), dict(lb=21)]):
        try:
            tr = price(m, run_rule(m, r, **kw))
        except KeyError as ex:
            print("  ", r, kw, "not available", ex); continue
        v = three(tr); nv += 1
        OUT.setdefault("near", {}).setdefault(r, []).append([str(kw), v, round(len(tr) / m.full.sum() * 5, 2)])
        if r in ("O5", "IBX", "OD", "NOISE"): print(f"   {r:6s} {str(kw):22s} {v}  {len(tr) / m.full.sum() * 5:.2f}/wk")
print("settings tried", nv); OUT["settings_tried"] = nv
json.dump(OUT, open(os.path.join(HERE, "stage2.json"), "w"), indent=1, default=float)
