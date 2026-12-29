"""Stage 1: the 16 rules, the shortlist, the walk, the books. python -X utf8 run.py"""
import json, pickle, itertools
from engine import *

IDS = ["NOISE"] + list(RULES)


def price(m, tr, c=MID):
    return [dict(t, usd=cost(m, t, c)) for t in tr]


def span_sum(tr, n):
    a, z = SPAN[n]
    return sum(t["usd"] for t in tr if a <= t["d"] <= z)


def series(m, tr):
    return daily(m, tr)


def sharpe(v):
    return float(v.mean() / v.std() * 252 ** .5) if v.std() > 0 else 0.0


def walk_pick(V, dd, keep, a, z, cap=0.30, nmax=3):
    """order `keep` by daily Sharpe in [a, z], add while the daily correlation with every member is under the cap"""
    q = (dd >= a) & (dd <= z)
    order = sorted(keep, key=lambda r: -sharpe(V[r][q]))
    got = []
    for r in order:
        if all(np.corrcoef(V[r][q], V[g][q])[0, 1] < cap for g in got):
            got.append(r)
        if len(got) == nmax:
            break
    return got


if __name__ == "__main__":
    m = Mkt()
    R = {r: run_rule(m, r) for r in IDS}
    pickle.dump(R, open(os.path.join(HERE, "cache.pkl"), "wb"))
    P = {r: price(m, R[r]) for r in IDS}
    out = {"rules": {}, "worst": {}}
    f = lambda s, n: f"{s[n]['net']:+7,.0f}/{s[n]['pf'] or 0:4.2f}" if n in s else "      -     "
    print(f"{'rule':6s} {'/wk':>5s} {'win':>3s} " + " ".join(f"{n:>12s}" for n in ("2022", "2023", "2024", "2025", "2021-25", "2026H1", "2026H2", "2026")) + "     dd   worst fills 21-25 / 26  med stop$")
    for r in IDS:
        s = stats(m, P[r])
        w = stats(m, price(m, R[r], WORST))
        out["rules"][r], out["worst"][r] = s, w
        print(f"{r:6s} {s['all']['wk']:5.2f} {s['all']['win']:3.0f} " + " ".join(f(s, n) for n in ("2022", "2023", "2024", "2025", "2021-25", "2026H1", "2026H2", "2026")) +
              f" {s['all']['dd']:6,.0f}  {w['2021-25']['net']:+7,.0f} / {w['2026']['net']:+7,.0f}   {np.median([t['risk'] * 2 for t in R[r]]):.0f}")
    V = {}
    for r in IDS:
        dd, V[r] = daily(m, P[r])
    a, z = SPAN["2021-25"]
    q = (dd >= a) & (dd <= z)
    both = [r for r in IDS if span_sum(P[r], "2021-25") > 0 and span_sum(P[r], "2026") > 0]
    old = [r for r in IDS if span_sum(P[r], "2021-25") > 0]
    print("\npositive in both:", both, "\npositive in 2021-25:", old)
    print("sharpe 2021-25:", {r: round(sharpe(V[r][q]), 2) for r in sorted(both, key=lambda r: -sharpe(V[r][q]))})
    C = np.corrcoef([V[r][q] for r in both])
    print("daily correlation 2021-25\n       " + " ".join(f"{r:>6s}" for r in both))
    for i, r in enumerate(both):
        print(f"{r:6s} " + " ".join(f"{C[i, j]:6.2f}" for j in range(len(both))))
    pick, clean = walk_pick(V, dd, both, a, z), walk_pick(V, dd, old, a, z)
    print("\nBOOK:", pick, "  2021-25-only pick:", clean)
    out.update(both=both, old=old, pick=pick, clean=clean, corr={r: dict(zip(both, map(float, C[i]))) for i, r in enumerate(both)})
    books = {f"B{i}": pick[:i] for i in range(1, len(pick) + 1)}
    books["CLEAN"] = clean
    books["ALL_BOTH"] = both
    for n, mem in books.items():
        tr = [t for r in mem for t in R[r]]
        for c, cn in ((MID, "middle"), (WORST, "worst")):
            tk, sk, days = book(m, tr, c)
            s = stats(m, tk)
            out.setdefault("books", {})[f"{n}_{cn}"] = dict(members=mem, skipped=sk, stats=s)
            print(f"\n{n} {cn} {mem} skipped {sk}")
            for p in ("2022", "2023", "2024", "2025", "2021-25", "2026H1", "2026H2", "2026", "all"):
                v = s[p]
                print(f"   {p:8s} {v['n']:5d}t {v['wk']:5.2f}/wk days {v['days_traded']:3d}% win {v['win']}% PF {v['pf']} {v['net']:+8,.0f}$ {v['mo']:+6,.0f}/mo median month {v['median_month']:+5,d} losing {v['losing_months']} worst month {v['worst_month']:+,d} dd {v['dd']:,}")
    json.dump(out, open(os.path.join(HERE, "stage1.json"), "w"), indent=1, default=float)
