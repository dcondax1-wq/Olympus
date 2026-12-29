"""MFFU Builder accounts, vectorised (docs/ACCOUNT_RULES.md). A day = (result, worst open point, trades). Research on paper only."""
import numpy as np
from engine import *

PLAN = {"50K": dict(mll=2000., goal=3000., dll=1000., buf=2100., first=500., later=4100., mx=2000., fee=91.80),
        "25K": dict(mll=1000., goal=1500., dll=600., buf=1100., first=250., later=2100., mx=1000., fee=63.00)}
LOCK, SPLIT, NPAY = 100., .8, 4


def dayset(m, days, a, z, edge=1.0, start="2021-12-01"):
    """every cash day in the span as rows (pnl, low, n); edge = share of the average trade that is kept"""
    ks = [int(d) for d in m.day[m.rt] if max(a, dn(start)) <= d <= z]
    X = np.array([days.get(d, (0., 0., 0)) for d in ks], float)
    n = X[:, 2].sum()
    if edge != 1.0 and n:
        cut = (1 - edge) * X[:, 0].sum() / n * X[:, 2]
        X[:, 0] -= cut
        X[:, 1] = np.minimum(np.minimum(X[:, 1] - cut / 2, X[:, 0]), 0)
    return X


def paths(nd, N, H, seed, block=5):
    r = np.random.default_rng(seed)
    st = r.integers(0, nd - block + 1, (N, H // block + 1))
    return (st[:, :, None] + np.arange(block)).reshape(N, -1)[:, :H]


def sim(X, plan, N=10000, H=252, seed=28, rebuy=True, ix=None, start=None, funded=False):
    """one account slot, one year. start=(profit, floor) for a cross-check with noise27."""
    p = PLAN[plan]
    ix = paths(len(X), N, H, seed) if ix is None else ix
    N, H = ix.shape
    P, L, C = X[ix, 0], X[ix, 1], X[ix, 2]
    hit = L <= -p["dll"]                                            # MFFU's soft daily loss: flat for the day there
    P, L = np.where(hit, -p["dll"], P), np.where(hit, -p["dll"], L)
    x = np.full(N, start[0] if start else 0.); fl = np.full(N, start[1] if start else -p["mll"])
    st = np.full(N, 2 if funded else 0)                             # 0 eval, 1 waiting for the funded account, 2 funded, 3 finished (no rebuy)
    fee = np.full(N, 0. if funded else p["fee"]); got = np.zeros(N); buys = np.ones(N)
    gen = np.zeros(N, int)
    pay = np.zeros(N, int); best = np.zeros(N); cyc = np.zeros(N); nd = np.zeros(N, int); age = np.zeros(N, int)
    res = np.zeros(N, int); tpass = np.full(N, -1); tpay = np.full(N, -1); tfail = np.full(N, -1); anypay = np.full(N, -1)
    fundlost = np.zeros(N, bool); npay = np.zeros(N, int)
    for t in range(H):
        g = st == 1; live = (st == 0) | (st == 2)
        dead = live & (x + L[:, t] <= fl)
        c = np.where(live & ~dead, P[:, t], 0.)
        x += c
        fu = (st == 2) & ~dead
        cyc = np.where(fu, cyc + c, cyc); best = np.where(fu, np.maximum(best, c), best)
        tr = fu & (C[:, t] > 0); nd += tr; age = np.where(fu & ((age > 0) | tr), age + 1, age)
        fl = np.where(live & ~dead, np.minimum(LOCK, np.maximum(fl, x - p["mll"])), fl)
        # payout
        need = np.where(pay == 0, p["buf"] + p["first"], p["later"])
        ask = fu & (x >= need) & (nd >= 2) & (age >= 3) & (best <= .5 * np.maximum(cyc, 1e-9))
        amt = np.where(ask, np.minimum(p["mx"], x - p["buf"]), 0.)
        x -= amt; got += amt * SPLIT; pay += ask; npay += ask
        best = np.where(ask, 0., best); cyc = np.where(ask, 0., cyc); nd = np.where(ask, 0, nd)
        tpay = np.where(ask & (gen == 0) & (tpay < 0), t, tpay); anypay = np.where(ask & (anypay < 0), t, anypay)
        done = ask & (pay >= NPAY)
        # eval passed
        ok = (st == 0) & ~dead & (x >= p["goal"])
        f0 = gen == 0
        res = np.where(ok & f0, 1, res); tpass = np.where(ok & f0, t, tpass)
        res = np.where(dead & (st == 0) & f0, 2, res); tfail = np.where(dead & f0, t, tfail)
        fundlost |= dead & (st == 2) & f0
        end = dead | done
        # state changes
        st = np.where(g, 2, st)
        for q, ns in ((ok, 1), (end, 0 if rebuy else 3)):
            st = np.where(q, ns, st)
            x = np.where(q, 0., x); fl = np.where(q, -p["mll"], fl); pay = np.where(q, 0, pay)
            best = np.where(q, 0., best); cyc = np.where(q, 0., cyc); nd = np.where(q, 0, nd); age = np.where(q, 0, age)
        if rebuy:
            gen += end; fee += np.where(end & (t < H - 1), p["fee"], 0.); buys += end & (t < H - 1)
        else:
            gen += end
    net = got - fee
    med = lambda v: int(np.median(v[v >= 0]) + 1) if (v >= 0).any() else None
    return dict(passed=round(100 * float((res == 1).mean()), 1), failed=round(100 * float((res == 2).mean()), 1), days_pass=med(tpass), first_pay=round(100 * float((tpay >= 0).mean()), 1),
                days_pay=med(tpay), any_pay=round(100 * float((anypay >= 0).mean()), 1), funded_lost=round(100 * float(fundlost.mean()), 1), buys=round(float(buys.mean()), 2),
                fee_mo=round(float(fee.mean()) / (H / 21), 1), got_mo=round(float(got.mean()) / (H / 21), 1), net_mo=round(float(net.mean()) / (H / 21), 1),
                net_mid=round(float(np.median(net)) / (H / 21), 1), losing_years=round(100 * float((net < 0).mean())))
