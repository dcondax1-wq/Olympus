"""The account model against two others: s-prop's day-by-day Acct (62 hand tests) and noise27's accts.py. python -X utf8 acct_check.py"""
import importlib.util, pickle
from acct import *
from run import IDS
m = Mkt(); R = pickle.load(open(os.path.join(HERE, "cache.pkl"), "rb"))
_, _, D = book(m, R["NOISE"]); X = dayset(m, D, *SPAN["all"])
# 1) noise27: Builder 50K eval from +$1,238, floor +$79 (its published: pass 73, no edge 34, median 72 days)
for e in (1., 0.): r = sim(X, "50K", rebuy=False, start=(1238., 79.) , edge=None) if False else sim(dayset(m, D, *SPAN["all"], edge=e), "50K", rebuy=False, start=(1238., 79.)); print("noise27 50K start, edge", e, r["passed"], "days", r["days_pass"])
# 2) path by path against mffu_sim.Acct
sp = importlib.util.spec_from_file_location("mf", os.path.join(ROOT, "research/foundry/s-prop/mffu_sim.py")); M = importlib.util.module_from_spec(sp); sys.modules["mf"] = M; sp.loader.exec_module(M)
B3 = [t for r in ("O5", "IBX", "OD") for t in R[r]]; _, _, D = book(m, B3); X = dayset(m, D, *SPAN["all"])
for plan, (ev, fu, _) in (("50K", M.CHAINS["B50"]), ("25K", M.CHAINS["B25"])):
    N = 1500; ix = paths(len(X), N, 252, 5); ps = fp = 0; own = 0.
    for i in range(N):
        it = ((lambda a: [(a[0], a[1])] if a[2] else [])(X[j]) for j in ix[i])
        o = M.run_chain(iter(list(it) + [[]] * 400), ev, fu, eval_days=252, fund_days=252 - 0)
        ps += o["passed"]; fp += o["first_pay_day"] is not None and o["first_pay_day"] <= 252; own += o["owner_usd"]
    r = sim(X, plan, ix=ix, rebuy=False)
    print(plan, "Acct: pass", round(100 * ps / N, 1), "first payout", round(100 * fp / N, 1), "| ours: pass", r["passed"], "first payout", r["first_pay"])
