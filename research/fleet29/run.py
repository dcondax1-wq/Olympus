"""python -X utf8 research/fleet29/run.py  (PREREG.md). Account rules only; trades come unchanged from litcombo29."""
import csv, datetime as D, json, os, sys
from multiprocessing import Pool
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "night1228", "book"))
SZ = (1, 2, 3, 4, 6); N, H = 4000, 252; EDGE = {"as tested": 1., "half": .5, "none": 0.}
PLANS = {"Builder 50K": dict(fee=91.8, mll=2000., goal=3000., dll=1000., cons=0, days=1, buf=2100., first=500., step=0., later=4100., mx=2000., split=.8, npay=4, fcons=.5, most=1, cap=40),
         "Builder 25K": dict(fee=63., mll=1000., goal=1500., dll=600., cons=0, days=1, buf=1100., first=250., step=0., later=2100., mx=1000., split=.8, npay=4, fcons=.5, most=2, cap=20),
         "Rapid 50K": dict(fee=165., mll=2000., goal=3000., dll=0, cons=.3, days=4, buf=2100., first=500., step=500., later=2600., mx=1e9, split=.9, npay=999, fcons=0, most=3, cap=30),
         "Rapid 25K": dict(fee=97.2, mll=1000., goal=1500., dll=500., cons=.3, days=4, buf=1100., first=500., step=250., later=1600., mx=1e9, split=.9, npay=999, fcons=0, most=3, cap=20)}


def sim(E, F, ix, p, se, sf):
    """E, F = day rows (result, worst open point, trades) in the test and once funded. -> payouts per month (N, 12), fees, passed first?, paid ever?, passes"""
    N, H = ix.shape; z = np.zeros; x = z(N); fl = np.full(N, -p["mll"]); fu = z(N, bool); wait = z(N, int); fee = np.full(N, p["fee"]); got = z((N, 12)); pay = z(N, int)
    best = z(N); cyc = z(N); nd = z(N, int); age = z(N, int); since = z(N); first = z(N, int)
    for t in range(H):
        S = np.where(fu, sf, se); R = np.where(fu[:, None], F[:, t] if F.ndim == 3 else F[ix[:, t]], E[:, t] if E.ndim == 3 else E[ix[:, t]]); P, L, C = R[:, 0] * S, R[:, 1] * S, R[:, 2]
        if p["dll"]: h = L <= -p["dll"]; P = np.where(h, -p["dll"], P); L = np.where(h, -p["dll"], L)
        on = wait == 0; wait = np.maximum(0, wait - 1); dead = on & (x + L <= fl); c = np.where(on & ~dead, P, 0.); x = x + c; ok = on & ~dead; tr = ok & (C > 0)
        best = np.where(ok, np.maximum(best, c), best); cyc = cyc + c; nd = nd + tr; age = np.where(fu & ok & ((age > 0) | tr), age + 1, age); since = since + c
        fl = np.where(ok, np.minimum(100., np.maximum(fl, x - p["mll"])), fl)
        ask = fu & ok & (x >= np.where(pay == 0, p["buf"] + p["first"], p["later"])) & (age >= 3) & (nd >= 2) & ((pay == 0) | (since >= p["step"]))
        if p["fcons"]: ask &= best <= p["fcons"] * np.maximum(cyc, 1e-9)
        a = np.where(ask, np.minimum(p["mx"], x - p["buf"]), 0.); x = x - a; got[:, min(11, t // 21)] += a * p["split"]; pay = pay + ask
        for v in (best, cyc, since): v[ask] = 0
        nd[ask] = 0
        ps = ok & ~fu & (x >= p["goal"]) & (nd >= p["days"]) & ((best <= p["cons"] * x) if p["cons"] else True)
        end = dead | (ask & (pay >= p["npay"])); first = np.where((first == 0) & ps, 1, np.where((first == 0) & dead, 2, first))
        if t < H - 1: fee = fee + end * p["fee"]
        new = ps | end; fu = np.where(ps, True, np.where(end, False, fu)); wait = np.where(new, 1, wait); fl = np.where(new, -p["mll"], fl)
        for v in (x, best, cyc, since): v[new] = 0
        for v in (nd, age, pay): v[new] = 0
    return got, fee, first == 1


def job(a):
    k, pl, pool, e, se, sf = a; E, F, ix = DATA[k, pool, e]; g, f, ok = sim(E, F, ix, PLANS[pl], se, sf)
    return a, float(g.sum(1).mean() - f.mean()) / 12, float(ok.mean()), float((g.sum(1) > 0).mean())


def many(k, pool, e, K, n=2000):
    """K sets as good as book k that have nothing to do with each other: K separate draws of days, added up; worst open point = root of the squares"""
    E, F, _ = DATA[k, pool, e]; ixs = [W_paths(len(E), n, H, 100 + i) for i in range(K)]; o = []
    for X in (E, F): Y = [X[i] for i in ixs]; P = sum(y[..., 0] for y in Y); L = -np.sqrt(sum(y[..., 1] ** 2 for y in Y)); o.append(np.stack([P, np.minimum(np.minimum(P, 0), L), sum(y[..., 2] for y in Y)], -1))
    return o[0], o[1], ixs[0]


def job2(a): K, pl, se, sf = a; E, F, ix = WIDE[K]; g, f, ok = sim(E, F, ix, PLANS[pl], se, sf); return a, float(g.sum(1).mean() - f.mean()) / 12


def show(g, f): net = g.sum(1) - f; mon = g - f[:, None] / 12; return dict(mo=round(net.mean() / 12), middle=round(float(np.median(net)) / 12), best10=round(float(np.quantile(net, .9)) / 12), months10k=round(100 * float((mon >= 10000).mean()), 1), losing_years=round(100 * float((net < 0).mean())), fees_year=round(f.mean()), paid=round(100 * float((g.sum(1) > 0).mean())))


if __name__ == "__main__":
    src = open(os.path.join(HERE, "..", "litcombo29", "run.py")).read().split("\nout = {}")[0]; W = {"__file__": os.path.join(HERE, "..", "litcombo29", "run.py")}
    exec(compile(src, "litcombo29", "exec"), W); m, dayset, NY = W["m"], W["dayset"], W["NY"]
    from acct import paths
    W_paths = paths
    T1 = []                                                          # long calendar; minutes = 21 days after a decision; jobs before Oct 2023 = first Friday; CPI before Oct 2023 is not on file
    at = lambda d, h: D.datetime.strptime(f"{d} {h}", "%Y-%m-%d %H:%M").replace(tzinfo=NY).timestamp()
    for x in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "news", "events.csv"))):
        if x["event"].startswith(("FOMC rate", "FOMC press", "Non-Farm", "CPI")): T1.append(at(x["date"], x["time_et"]))
        if x["event"].startswith("FOMC rate"): T1.append(at((D.date.fromisoformat(x["date"]) + D.timedelta(21)).isoformat(), "14:00"))
    for y in (2021, 2022, 2023):
        for mo in range(1, 13):
            d = D.date(y, mo, 1); d += D.timedelta((4 - d.weekday()) % 7)
            if d < D.date(2023, 10, 1): T1.append(at(d.isoformat(), "08:30"))
    T1 = np.array(sorted(set(T1))); clear = lambda t: not ((T1 > t["a"] - 120) & (T1 < t["z"] + 120)).any(); BOOK = {"C": W["LINES"]["C"], "C+L": W["LINES"]["C+L"], "B+L": W["LINES"]["B+L"]}; DATA = {}; OUT = {}
    for k, tr in BOOK.items():
        keep = [t for t in tr if clear(t)]; da, db = W["account"](tr)[2], W["account"](keep)[2]; print(k, "trades", len(tr), "left out of funded Rapids for news", len(tr) - len(keep), "news times", len(T1))
        for pool in ("2021-25", "2025-26"):
            ix = paths(len(dayset(m, da, *W["POOL"][pool])), N, H, 29)
            for e, v in EDGE.items(): DATA[k, pool, e] = (dayset(m, da, *W["POOL"][pool], edge=v), dayset(m, db, *W["POOL"][pool], edge=v), ix)
    # check: the old simulator and this one agree on a Builder 50K at 1 micro
    from acct import sim as old
    X = DATA["C", "2025-26", "as tested"][0]; a = old(X, "50K", N=N, rebuy=True, ix=DATA["C", "2025-26", "as tested"][2]); g, f, ok = sim(X, X, DATA["C", "2025-26", "as tested"][2], PLANS["Builder 50K"], 1, 1)
    print("check Builder 50K, 1 micro: old", a["passed"], a["net_mo"], "| new", round(100 * ok.mean(), 1), round((g.sum(1).mean() - f.mean()) / 12, 1))
    if abs(a["net_mo"] - (g.sum(1).mean() - f.mean()) / 12) > 8: raise SystemExit("CHECK FAILS, nothing read")
    J = [(k, pl, "2021-25", "half", a, b) for k in BOOK for pl in PLANS for a in SZ for b in SZ]
    with Pool(4) as q: R = q.map(job, J, chunksize=5)
    for k in BOOK:
        pick = {pl: max((r for r in R if r[0][0] == k and r[0][1] == pl), key=lambda r: r[1]) for pl in PLANS}; OUT[k] = {"picked": {pl: dict(size=r[0][4:], half_2021_25=round(r[1])) for pl, r in pick.items()}}; print("\n==", k, OUT[k]["picked"])
        order = [pl for pl in sorted(PLANS, key=lambda q: -pick[q][1]) for _ in range(PLANS[pl]["most"])]; best5 = order[:5]
        fleets = {"today's five": ["Builder 50K", "Builder 25K", "Builder 25K", "Rapid 25K", "Rapid 25K"], "strongest five": best5}; print("strongest five", best5); OUT[k]["strongest"] = best5
        for pool in ("2021-25", "2025-26"):
            for e in EDGE:
                E, F, ix = DATA[k, pool, e]; one = {pl: sim(E, F, ix, PLANS[pl], *pick[pl][0][4:]) for pl in PLANS}; small = {pl: sim(E, F, ix, PLANS[pl], 1, 1) for pl in PLANS}
                for pl in PLANS: OUT[k][f"{pl}|{pool}|{e}"] = dict(passed=round(100 * one[pl][2].mean()), **show(*one[pl][:2]))
                for n, L in fleets.items():
                    r = show(sum(one[p][0] for p in L), sum(one[p][1] for p in L)); OUT[k][f"{n}|{pool}|{e}"] = r; s = show(sum(small[p][0] for p in L), sum(small[p][1] for p in L)); OUT[k][f"{n} at 1 micro|{pool}|{e}"] = s; print(f"  {n:15s} {pool} {e:9s}", r, "| at 1 micro", s["mo"])
        for pl in PLANS: print("   ", pl, {f"{p} {e}": (OUT[k][f"{pl}|{p}|{e}"]["passed"], OUT[k][f"{pl}|{p}|{e}"]["mo"]) for p in ("2021-25", "2025-26") for e in EDGE})
        tk = W["account"](BOOK[k])[0]; OUT[k]["own money"] = {}
        for p in ("2021-25", "2026"):
            s = W["stats"](tk, *W["SPAN"][p])
            for e, v in (("as tested", 1), ("half", .5)): mic = 10000 / max(1, s["mo"] * v); OUT[k]["own money"][f"{p} {e}"] = dict(micros=round(mic, 1), drop_at_least=round(mic * s["drop"]))
        print("   own money for $10,000 a month", OUT[k]["own money"])
    print("\n== how many unrelated sets like C+L"); WIDE = {K: many("C+L", "2021-25", "half", K) for K in (1, 2, 4, 8)}; five = ["Builder 50K", "Rapid 50K", "Rapid 50K", "Rapid 50K", "Builder 25K"]; OUT["sets"] = {}
    with Pool(4) as q: R = q.map(job2, [(K, pl, a, b) for K in WIDE for pl in set(five) for a in (1, 2, 3) for b in (1, 2, 3, 4)], chunksize=3)
    for K in WIDE:
        pk = {pl: max((x for x in R if x[0][0] == K and x[0][1] == pl), key=lambda x: x[1])[0][2:] for pl in set(five)}
        for pool in ("2021-25", "2025-26"):
            for e in ("as tested", "half"):
                E, F, ix = many("C+L", pool, e, K); one = {pl: sim(E, F, ix, PLANS[pl], *pk[pl]) for pl in pk}; OUT["sets"][f"{K}|{pool}|{e}"] = v = show(sum(one[p][0] for p in five), sum(one[p][1] for p in five)); print(f"  {K} sets {pool} {e:9s}", v)
        print("     sizes", pk)
    json.dump(OUT, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
