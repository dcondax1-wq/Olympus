"""Post hoc: is the round-100 effect there between contract rolls, also where the roll gap is only estimated? Needs run.py's pickles ($TMPDIR)."""
import json, os, numpy as np, pandas as pd, core
from run_util import rnd
B = core.Bars("NQ", 5); print("total shift at", {d: float(B.gap[B.ds[np.searchsorted(B.days, d)]]) for d in ("2021-10-20", "2024-01-10", "2026-01-12", "2026-08-10", "2026-12-14")})
E = pd.read_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_E.pkl"); E = E[(E.ty == "R100") & (E.touch == 1)]
R = json.load(open(core.D + "/NQ_rolls.json"))["rolls"]; cut = ["2021-10-01"] + [r["switch_day"] for r in R] + ["2027-01-01"]
O = {}
def row(k, X):
    v = {m: core.compare(X[X.ctl == 0], X[X.ctl == 1], m, 500) for m in ("ov60", "rec30", "vr")}; O[k] = v
    print(k.ljust(24), " | ".join(f"{m} {x['diff']:+.3f} p{x['p']:.3f}" for m, x in v.items() if x), "n", len(X[X.ctl == 0]))
for a, b in zip(cut[:-1], cut[1:]): row(f"{a}..{b}", E[(E.day >= a) & (E.day < b)])
for k, a, b in (("2021-10..2024-06", "2021-10-01", "2024-06-17"), ("2024-06..2025-06", "2024-06-17", "2025-06-16"), ("2025-06..2026-06", "2025-06-16", "2026-06-15"), ("2026-06..2026-12", "2026-06-15", "2027-01-01"), ("2026-01..2026-06", "2026-01-01", "2026-06-15")): row(k, E[(E.day >= a) & (E.day < b)])
json.dump(rnd(O), open("roundcheck.json", "w"), indent=0)
