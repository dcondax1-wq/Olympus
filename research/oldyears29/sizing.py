"""SIZE.md: micros per account for Books B and C. python -X utf8 sizing.py OUT_FOLDER days | grid      (days first: two processes, because the old and the new years load the same rule code from two folders)"""
import csv, datetime as D, json, os, pickle, sys
from multiprocessing import Pool
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); F29 = os.path.join(HERE, "..", "fleet29", "run.py"); SZ = (1, 2, 3, 4, 6, 8, 10); OUT = sys.argv[1]; P = os.path.join(OUT, "private")
src = open(F29, encoding="utf8").read().split('\nif __name__ == "__main__":')[0]; G = {"__file__": F29}; exec(compile(src, F29, "exec"), G); PLANS, sim = G["PLANS"], G["sim"]; N, H = 4000, 252; EDGE = {"full": 1., "half": .5, "none": 0.}


def paths(nd, N, H, seed, block=5): r = np.random.default_rng(seed); st = r.integers(0, nd - block + 1, (N, H // block + 1)); return (st[:, :, None] + np.arange(block)).reshape(N, -1)[:, :H]
from zoneinfo import ZoneInfo
def ts(d, h): return D.datetime.strptime(f"{d} {h}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/New_York")).timestamp()


def old():
    sys.path.insert(0, HERE); import accounts, exam
    exam.setup(os.path.join(OUT, "root"), "NQ"); T = []
    for x in csv.DictReader(open(os.path.join(OUT, "root", "data", "news", "events.csv"))):                    # the old list has dates only: jobs and CPI 08:30, Fed 14:00 and 14:30, its minutes 21 days later
        if x["event"].startswith(("Jobs", "CPI")): T.append(ts(x["date"], "08:30"))
        elif "FOMC" in x["event"] or "Fed" in x["event"]: T += [ts(x["date"], "14:00"), ts(x["date"], "14:30"), ts((D.date.fromisoformat(x["date"]) + D.timedelta(21)).isoformat(), "14:00")]
    T = np.array(sorted(set(T))); m = exam.R.m; o = {}
    for k, r in (("B", "BOOK_B"), ("C", "BOOK_C")): tr = exam.TR[r]; keep = [t for t in tr if not ((T > t["t_in"] - 120) & (T < t["t_out"] + 120)).any()]; o[k] = (accounts.days(tr), accounts.days(keep)); print("old", k, len(tr), "news left out for funded Rapids", len(tr) - len(keep), "| $ a month", round(o[k][0][:, 0].mean() * 21))
    pickle.dump(o, open(os.path.join(P, "days_old.pkl"), "wb"))


def new():
    s = open(F29, encoding="utf8").read(); a = s.index("    src = open(os.path.join(HERE"); b = s.index("    for k, tr in BOOK.items():"); body = "\n".join(l[4:] for l in s[a:b].splitlines()).replace('BOOK = {"C": W["LINES"]["C"], "C+L": W["LINES"]["C+L"], "B+L": W["LINES"]["B+L"]}', 'BOOK = {"C": W["LINES"]["C"], "B": W["LINES"]["B"]}')
    V = dict(G); exec(compile(body, "fleet29 set-up", "exec"), V); W = V["W"]; o = {}
    for k, tr in V["BOOK"].items():
        keep = [t for t in tr if V["clear"](t)]; da, db = W["account"](tr)[2], W["account"](keep)[2]
        for pool in ("2021-25", "2025-26"): o[k, pool] = tuple(V["dayset"](V["m"], x, *W["POOL"][pool]) for x in (da, db)); print("new", k, pool, "| $ a month", round(o[k, pool][0][:, 0].mean() * 21))
    pickle.dump(o, open(os.path.join(P, "days_new.pkl"), "wb"))


def keep(X, e): X = X.copy(); cut = (1 - e) * X[:, 0].sum() / X[:, 2].sum() * X[:, 2]; X[:, 0] -= cut; X[:, 1] = np.minimum(np.minimum(X[:, 1] - cut / 2, X[:, 0]), 0); return X
def one(a): k, pl, pool, e, se, sf = a; E, F, ix = DATA[k, pool, e]; F = F if pl.startswith("Rapid") else E; g, f, ok = sim(E, F, ix, PLANS[pl], se, sf); return a, (g.sum(1), f, ok)


def show(g, f, ok=None):
    net = g - f; paid = g > 0; r = dict(month=round(net.mean() / 12), middle=round(float(np.median(net)) / 12), paid=round(100 * paid.mean()), paid_year=round(float(g[paid].mean())) if paid.any() else 0, best10=round(float(np.quantile(net, .9)) / 12), losing=round(100 * float((net < 0).mean())), fees=round(f.mean()))
    if ok is not None: r["passed"] = round(100 * ok.mean())
    return r


if __name__ == "__main__":
    if sys.argv[2] == "old": old(); sys.exit()
    if sys.argv[2] == "new": new(); sys.exit()
    O, Q = pickle.load(open(os.path.join(P, "days_old.pkl"), "rb")), pickle.load(open(os.path.join(P, "days_new.pkl"), "rb")); DATA = {}
    for k in "BC":
        for pool, (x, y) in (("2016-21", O[k]), ("2021-25", Q[k, "2021-25"]), ("2025-26", Q[k, "2025-26"])):
            ix = paths(len(x), N, H, 29)
            for e, v in EDGE.items(): DATA[k, pool, e] = (keep(x, v), keep(y, v), ix)
    R = {}
    with Pool(4) as q:
        for a, v in q.imap_unordered(one, [(k, pl, "2016-21", "half", a, b) for k in "BC" for pl in PLANS for a in SZ for b in SZ], chunksize=6): R[a] = show(*v)
        pick = {(k, pl): max((a for a in R if a[:2] == (k, pl)), key=lambda a: R[a]["month"])[4:] for k in "BC" for pl in PLANS}
        J = {(k, pl, pool, e, *s) for k in "BC" for pl in PLANS for pool in ("2016-21", "2021-25", "2025-26") for e in EDGE for s in (pick[k, pl], (1, 1))} | {("B", "Builder 50K", pool, e, s, s) for pool in ("2016-21", "2021-25", "2025-26") for e in ("full", "half") for s in SZ}; raw = dict(q.imap_unordered(one, sorted(J), chunksize=2))
    out = {"picked": {f"{k}|{pl}": v for (k, pl), v in pick.items()}, "one": {"|".join(map(str, a)): show(*v) for a, v in raw.items()}, "five": {}}
    for k in "BC":
        L = [pl for pl in sorted(PLANS, key=lambda p: -R[(k, p, "2016-21", "half", *pick[k, p])]["month"]) for _ in range(PLANS[pl]["most"])][:5]
        for pool in ("2016-21", "2021-25", "2025-26"):
            for e in EDGE: v = [raw[k, pl, pool, e, *pick[k, pl]] for pl in L]; out["five"][f"{k}|{pool}|{e}"] = dict(accounts=L, **show(sum(x[0] for x in v), sum(x[1] for x in v)))
    json.dump(out, open(os.path.join(P, "sizing.json"), "w"), indent=1)
    print("picked (test, funded):", out["picked"]); [print(k, v) for k, v in out["five"].items()]
    print("\nBook B, Builder 50K, same size in both phases"); [print(f"  {s:2d} micros", pool, e, out["one"][f"B|Builder 50K|{pool}|{e}|{s}|{s}"]) for pool in ("2016-21", "2025-26") for e in ("full", "half") for s in SZ]
    print("\npicked size, one account"); [print(" ", k, pl, pick[k, pl], pool, e, out["one"][f"{k}|{pl}|{pool}|{e}|{pick[k, pl][0]}|{pick[k, pl][1]}"]) for k in "BC" for pl in PLANS for pool in ("2016-21", "2025-26") for e in EDGE]
