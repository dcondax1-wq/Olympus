"""Why 81.3% here against 77% in foundry s-funded (funded 25K, 2026)? Its own trades and calendar put through this lane's simulator."""
import os, sys
import numpy as np
import sim as S
os.chdir(S.ROOT); sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(S.ROOT, "research/foundry/s-funded"), os.path.join(S.ROOT, "tools/quant"), S.ROOT]
import funded as F
rows, cal = F.atlas_rows(True), F.SP.calendar()
P = S.PLANS["B25"]; kw = dict(start_funded=1, ek=1, eusd=250, fk=1, fusd=250, quit_room=-1e9, one_ticket=1, loose=1)
def run(D, name):
    ptr = np.cumsum([0] + [len(d) for d in D]).astype(np.int64); T = np.array([x for d in D for x in d], float)
    r = np.random.default_rng(26); st = r.integers(0, len(D) - 5 + 1, (50000, 26)); I = (st[:, :, None] + np.arange(5)).reshape(50000, -1)[:, :126].astype(np.int32)
    f = S.summ(S.go("B25", ((ptr, T), 0, None), I, S.policy("B25", **kw)), 126); print(f"{name:62s} first payout {f['first_pay_pct']}%")
for lab, a in (("all years", None), ("2026", "2026-01-01")):
    last = max(x["day"] for x in rows); by = {}
    for x in rows: by.setdefault(x["day"], []).append(x)
    days = [d for d in cal if d <= last and (a is None or d >= a)]
    for costs in (0, 1):                                    # 0: micros = 250 / (stop x $2) as they do; 1: the $1.90 is in the size, as here
        D = [[((x["pts"] * 2 + 1.9 * costs), x["r"] * x["pts"] * 2, min(0, (x["mae_r"] if x["mae_r"] is not None else min(x["r"], F.SP.MAE_DEFAULT)) * x["pts"] * 2)) for x in sorted(by.get(d, []), key=lambda q: q["entry_t"])] for d in days]
        run(D, f"{lab}: their trades, {'cost in the size' if costs else 'their size'} ({len(days)} days to {days[-1]})")
    t, s = S.load(); t = t[t.day >= (a or "2021-01-01")]; dd = [d for d in s if d >= (a or t.day.min()) and d <= t.day.max()]; g = {k: v for k, v in t.groupby("day")}
    D = [[(r.su, r.usd, r.mu) for r in g[d].itertuples()] if d in g else [] for d in dd]
    run(D, f"{lab}: this lane's trades ({len(dd)} days to {dd[-1]})")
    D2 = [x for x, d in zip(D, dd) if d <= "2026-10-13"]; run(D2, f"{lab}: this lane's trades, only to 2026-10-13")
