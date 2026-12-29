"""Stage 3: the books on fresh Builder 50K / 25K accounts, then the prop-side rules. python -X utf8 accts.py"""
import pickle
from acct import *

m = Mkt(); R = pickle.load(open(os.path.join(HERE, "cache.pkl"), "rb"))
S1 = json.load(open(os.path.join(HERE, "stage1.json"))); PICK = S1["pick"]
BOOKS = {"B1": PICK[:1], "B2": PICK[:2], "B3": PICK, "NOISE": ["NOISE"], "N3": ["O5", "IBX", "NOISE"], "IBX": ["IBX"], "O5+NOISE": ["O5", "NOISE"], "B3+NOISE": PICK + ["NOISE"]}
POOL = {"2021-25": SPAN["2021-25"], "2025-26": (dn("2025-01-01"), dn("2026-12-31")), "2026": SPAN["2026"], "all": SPAN["all"]}
OUT = {"books": {}}


def show(tag, r): print(f"  {tag:34s} pass {r['passed']:5.1f}% ({r['days_pass'] or 0:3d} d) fail {r['failed']:5.1f}%  1st payout {r['first_pay']:5.1f}% ({r['days_pay'] or 0:3d} d)  $/mo after fees {r['net_mo']:+7.1f} (fees {r['fee_mo']:.0f}, middle year {r['net_mid']:+.0f}, losing years {r['losing_years']}%)")


def trades(mem): return [t for r in mem for t in R[r]]


def full(days, pool, plan, edge=1.0, N=10000):
    X = dayset(m, days, *POOL[pool], edge=edge)
    a, b = sim(X, plan, rebuy=False, N=N), sim(X, plan, rebuy=True, N=N)
    return {**a, **{k: b[k] for k in ("fee_mo", "got_mo", "net_mo", "net_mid", "losing_years", "buys", "any_pay")}}


if __name__ == "__main__":
    for b, mem in BOOKS.items():
        _, _, D = book(m, trades(mem)); print(b, mem)
        for plan in PLAN:
            for pool in POOL:
                for e, en in ((1., "as tested"), (.5, "half the edge"), (0., "no edge")):
                    r = full(D, pool, plan, e); OUT["books"][f"{b}|{plan}|{pool}|{en}"] = r
                    if b in ("B1", "B2", "B3", "NOISE", "N3") and pool in ("2021-25", "2025-26", "2026"): show(f"{plan} {pool} {en}", r)
    print("\n== every real start day, days in their true order (no shuffling), until pass or fail")
    for b, mem in BOOKS.items():
        _, _, D = book(m, trades(mem)); X = dayset(m, D, *SPAN["all"]); ks = [int(d) for d in m.day[m.rt] if d >= dn("2021-12-01")]
        for plan in PLAN:
            for nm, (a, z) in (("2022-25 starts", (dn("2021-12-01"), dn("2025-12-31"))), ("2026 starts", SPAN["2026"])):
                ps = fl = op = 0; dd = []
                for i, d in enumerate(ks):
                    if not a <= d <= z: continue
                    x, f, p = 0., -PLAN[plan]["mll"], PLAN[plan]
                    for j in range(i, len(X)):
                        if x + X[j, 1] <= f: fl += 1; break
                        x += max(X[j, 0], -p["dll"]); f = min(LOCK, max(f, x - p["mll"]))
                        if x >= p["goal"]: ps += 1; dd.append(j - i + 1); break
                    else: op += 1
                n = ps + fl + op; OUT.setdefault("real_starts", {})[f"{b}|{plan}|{nm}"] = dict(n=n, passed=ps / n, failed=fl / n, open=op / n, days=float(np.median(dd)) if dd else None)
                if b in ("B1", "B2", "B3", "NOISE", "N3"): print(f"  {b:6s} {plan} {nm}: pass {ps / n:.0%} fail {fl / n:.0%} still open {op / n:.0%}, median {np.median(dd) if dd else 0:.0f} trading days")
    json.dump(OUT, open(os.path.join(HERE, "stage3.json"), "w"), indent=1, default=float)
