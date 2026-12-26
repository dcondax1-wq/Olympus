"""s-cap: LIT and the ATLAS account rules, with the captain's own code. $250 a trade, whole micros, costs in.
    python -X utf8 research/wave26/s-cap/lit_check.py"""
import json
import os

import numpy as np
import pandas as pd

import audit as A

R = os.path.join(A.ROOT, "research", "foundry", "s-live-cg1", "runs")
B = A.bars("NQ")
L = pd.DataFrame(json.load(open(os.path.join(R, "lit_base.json")))["trades"])
L = L.assign(t=L["entry_t"], day=pd.to_datetime(L["day"]))
L["usd"] = L["usd_micro"] * np.clip(np.floor(250 / (L["risk"] * 2)), 1, 20)
out = {"lit": {"trades": len(L), "stored_exits": A.periods(L), "month": A.boot_month(L), "by_year": {int(k): round(float(v)) for k, v in L.groupby(L["day"].dt.year)["usd"].sum().items()}}}
for nm, a, z in (("2021-25", "2021", "2026"), ("2026 to Oct 16", "2026", "2026-10-17"), ("since Oct 17", "2026-10-17", "2027")):
    g = L[(L["day"] >= a) & (L["day"] < z)]
    sig = [{"t": int(r.entry_t), "side": int(r.dir), "stop_d": float(r.risk), "target_d": abs(r.target - r.entry)} for r in g.itertuples()]
    big = np.sort(g["usd"])[::-1]
    out["lit"][nm] = {"n": len(g), "net": round(float(big.sum())), "best_8": round(float(big[:8].sum())), "random_entries_5m_plain_exits": A.random_entry_p(B, sig, n=300)}

atl = json.load(open(os.path.join(R, "atlas_NQ_1.0.json")))
rows = sorted((r for v in atl.values() for r in v), key=lambda r: r["entry_t"])
lit = [(int(r.entry_t), int(r.exit_t), int(r.dir)) for r in L.itertuples()]


def book(cap, nolit):
    o, busy, n = [], 0, {}
    for r in rows:
        if r["entry_t"] < busy or n.get(r["day"], 0) >= cap:
            continue
        if nolit and any(a <= r["entry_t"] < z and d != r["dir"] for a, z, d in lit):
            continue
        o.append({"day": pd.Timestamp(r["day"]), "t": r["entry_t"], "usd": (r["pts"] * 2 - 1.9) * min(20, max(1, int(250 // (r["risk_pts"] * 2))))})
        busy, n[r["day"]] = r["exit_t"], n.get(r["day"], 0) + 1
    return A.periods(pd.DataFrame(o))


out["atlas_monthly_depends_on_account_rules"] = {"no daily cap": book(99, False), "max 2 a day": book(2, False), "max 2 a day, never against LIT": book(2, True)}
json.dump(out, open(os.path.join(A.HERE, "lit_check.json"), "w"), indent=1)
print(json.dumps(out))
