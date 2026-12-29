"""Information, decides nothing: what the passed rules' OLD-YEAR days (today's size, 1 MNQ a signal) pay through MFFU accounts. python -X utf8 accounts.py OUT_FOLDER
Days with their worst open point come from the sealed exam's own per-trade code; the account rules from research/night1228/book/acct.py (owner's real prices, first payout at the minimum, 4 payouts, 80%)."""
import importlib.util, json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import load, exam, numpy as np
from rules import PV, FEE


def days(tr):
    m = exam.R.m; D = {}
    for t in sorted(tr, key=lambda t: t["t_in"]):
        if t["day"] not in exam.DAYS[1]: continue
        a, z = m.tix[t["t_in"]], m.tix[t["t_out"]]; g = exam.R.scale(t["day"]); p = exam.usd(t, "NQ", g); w = ((m.L[a:z].min() - t["ref"]) if t["side"] > 0 else (t["ref"] - m.H[a:z].max())) if z > a else 0.0
        c, lo, n = D.get(t["day"], (0., 0., 0)); lo = min(lo, c + min(p, (w / g - 1) * PV["NQ"] - FEE)); c += p; D[t["day"]] = (c, min(lo, c), n + 1)
    return np.array([D.get(d, (0., 0., 0)) for d in exam.DAYS[0]], float)


def keep(X, e):
    """the share e of the average trade is kept, as acct.dayset does it"""
    X = X.copy(); cut = (1 - e) * X[:, 0].sum() / X[:, 2].sum() * X[:, 2]; X[:, 0] -= cut; X[:, 1] = np.minimum(np.minimum(X[:, 1] - cut / 2, X[:, 0]), 0); return X


if __name__ == "__main__":
    root = os.path.join(sys.argv[1], "root"); exam.setup(root, "NQ", last=load.LAST) if hasattr(load, "LAST") else exam.setup(root, "NQ")
    B = os.path.join(HERE, "..", "night1228", "book"); src = open(os.path.join(B, "acct.py"), encoding="utf8").read().replace("from engine import *", ""); A = {"np": np}; exec(compile(src, "acct.py", "exec"), A); OUT = {}
    for r in (() if "have" in sys.argv else ("BOOK_C", "BOOK_B", "IBX", "BOOK_A")):
        X = days(exam.TR[r])
        for plan in ("50K", "25K"):
            for e in (1., .5, 0.):
                Y = keep(X, e); a, b = A["sim"](Y, plan, rebuy=False), A["sim"](Y, plan, rebuy=True); q = OUT[f"{r}|{plan}|{e}"] = {**a, **{k: b[k] for k in ("fee_mo", "got_mo", "net_mo", "net_mid", "losing_years", "buys", "any_pay")}}
                print(f"{r:7s} {plan} edge kept {e:.0%}: eval pass {q['passed']}% in {q['days_pass']} days, first payout within a year {q['first_pay']}%, $ a month after fees {q['net_mo']:+.0f} (middle year {q['net_mid']:+.0f}), losing years {q['losing_years']}%", flush=True)
    # accounts already bought, from a given (profit, floor): no new fee. START comes from the private folder, never from this file
    st = os.path.join(sys.argv[1], "private", "start.json")
    for nm, plan, x0, f0, fund in (json.load(open(st)) if os.path.exists(st) else []):
        for r in ("BOOK_C", "BOOK_B"):
            X = days(exam.TR[r])
            for e in (1., .5, 0.):
                q = OUT[f"{nm}|{r}|{e}"] = A["sim"](keep(X, e), plan, rebuy=False, start=(float(x0), float(f0)), funded=bool(fund)); print(f"{nm} {r} edge kept {e:.0%}: eval pass {q['passed']}% ({q['days_pass']} days), first payout {q['first_pay']}% ({q['days_pay']} days), collected on average ${q['got_mo'] * 12:.0f} in the year", flush=True)
    json.dump(OUT, open(os.path.join(sys.argv[1], "private", "accounts_have.json" if "have" in sys.argv else "accounts.json"), "w"), indent=1, default=float)
