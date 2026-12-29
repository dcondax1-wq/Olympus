"""Stage 6: the two evals from where noise27 has them, normal losing streaks, OD's weight, month table. python -X utf8 today.py"""
import pickle
from multiprocessing import Pool
from accts import *
from run import stats
START = {"Builder 50K eval at +$1,238": ("50K", (1238., 79.)), "Builder 25K #2 eval at +$155": ("25K", (155., -119.))}


def one(a):
    b, acc, pool, e = a
    _, _, D = book(m, trades(BOOKS[b])); pl, st = START[acc]
    r = sim(dayset(m, D, *POOL[pool], edge=e), pl, rebuy=False, start=st)
    return a, (r["passed"], r["failed"], r["days_pass"], r["first_pay"])


def drop(a):
    b, pool, e = a
    _, _, D = book(m, trades(BOOKS[b])); X = dayset(m, D, *POOL[pool], edge=e); P = X[paths(len(X), 10000, 252, 28), 0]
    q = np.concatenate([np.zeros((10000, 1)), P.cumsum(1)], 1); dd = (np.maximum.accumulate(q, 1) - q).max(1)
    mo = P[:, :252].reshape(10000, 12, 21).sum(2)
    return a, dict(dd_mid=round(float(np.median(dd))), dd_1in20=round(float(np.quantile(dd, .95))), over2000=round(float((dd > 2000).mean() * 100)), month_mid=round(float(np.median(mo))),
                   month_lo=round(float(np.quantile(mo, .1))), month_hi=round(float(np.quantile(mo, .9))), month_loss=round(float((mo < 0).mean() * 100)), year_loss=round(float((P.sum(1) < 0).mean() * 100)))


if __name__ == "__main__":
    BK = ("NOISE", "B2", "B3", "N3"); OUT = {}
    with Pool(4) as p:
        A = p.map(one, [(b, a, po, e) for a in START for b in BK for po in ("2021-25", "2025-26") for e in (1., .5, 0.)])
        Q = p.map(drop, [(b, po, e) for b in BK for po in ("2021-25", "2025-26") for e in (1., .5, 0.)])
    print("evals from today: pass% (days), first payout% inside a year; as tested | half | no edge")
    for a in START:
        for b in BK:
            for po in ("2021-25", "2025-26"):
                v = [r for k, r in A if k[:3] == (b, a, po)]; OUT[f"{a}|{b}|{po}"] = v
                print(f"  {a} {b:6s} {po}: " + " | ".join(f"{r[0]:.0f}% ({r[2]}d) pay {r[3]:.0f}%" for r in v))
    print("one year at 1 MNQ, 10,000 paths"); OUT["year"] = {}
    for a, r in Q: OUT["year"]["|".join(map(str, a))] = r; print("  ", a, r)
    json.dump(OUT, open(os.path.join(HERE, "stage6.json"), "w"), indent=1, default=float)
