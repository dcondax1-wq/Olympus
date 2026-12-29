"""Hand-worked account cases for research/fleet29/run.py (MFFU Rapid EOD 50K and Builder 50K). python -X utf8 -m tests.test_fleet29"""
import importlib.util, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sp = importlib.util.spec_from_file_location("fleet29", os.path.join(ROOT, "research", "fleet29", "run.py")); f = importlib.util.module_from_spec(sp); sp.loader.exec_module(f)
bad = []


def go(plan, days, H, size=(1, 1)):
    X = np.array(days, float); g, fee, ok = f.sim(X, X, np.arange(H)[None, :] % len(X), f.PLANS[plan], *size); return round(float(g.sum()), 2), round(float(fee[0]), 2), bool(ok[0])


def ok(name, got, want): print("ok " if got == want else "BAD", name, got, "" if got == want else f"want {want}"); bad.append(name) if got != want else None


up = [(600, 0, 1)]
ok("Rapid: $600 a day passes on day 5, not on day 4", (go("Rapid 50K", up, 4)[2], go("Rapid 50K", up, 5)[2]), (False, True))
ok("Rapid: first payout $900 x 90%, then $1,200 x 90%", go("Rapid 50K", up, 13), (1890.0, 165.0, True))
ok("Rapid: one $2,000 day of $6,500 blocks the pass (30% rule), $7,000 passes", (go("Rapid 50K", [(2000, 0, 1)] + [(500, 0, 1)] * 10, 10)[2], go("Rapid 50K", [(2000, 0, 1)] + [(500, 0, 1)] * 10, 11)[2]), (False, True))
ok("Rapid: a $2,100 dip loses the account, a new one costs $165 each", go("Rapid 50K", [(-2100, -2100, 1)], 4), (0.0, 495.0, False))
ok("Builder: a day stops at -$1,000, the second one loses the account", go("Builder 50K", [(500, -1500, 1)], 3), (0.0, 183.6, False))
ok("Builder: one request is $2,000 at most, 80% lands", go("Builder 50K", [(1500, 0, 1)], 7)[0], 1600.0)
ok("size 2 doubles the day", go("Rapid 50K", [(300, 0, 1)], 5, (2, 1))[2], True)
print(f"test_fleet29: {7 - len(bad)}/7"); sys.exit(bool(bad))
