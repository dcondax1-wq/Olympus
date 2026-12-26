"""Second, independent count of the registered book in plain pandas (no numba, none of core's pick / matrix / account code)."""
import json, os
import numpy as np, pandas as pd
from core import Mkt, dayflat, HERE

m = Mkt("NQ"); T = dayflat(pd.read_pickle(os.path.join(HERE, "cache/trades_NQ.pkl")), m); T = T[~T.rule.str.startswith("mined/")].copy(); T["day"] = m.days[T.di]
D = T.pivot_table(index="day", columns="rule", values="usd", aggfunc="sum").reindex(m.days).fillna(0.0)
exact, picks, book = 0.0, {}, []
for mo in pd.period_range("2023-01", "2026-12", freq="M"):
    a, z = mo.start_time, mo.end_time; past = T[T.day < a]; g = past.groupby("rule").usd
    s = pd.DataFrame({"n": g.size(), "win": g.apply(lambda x: x[x > 0].sum()), "loss": g.apply(lambda x: -x[x < 0].sum())}); H = D[D.index < a]
    s["t"] = H.mean() / H.std(ddof=0) * len(H) ** .5; s = s[(s.n >= 40) & (s.win > s.loss) & (s.win >= 1.05 * s.loss)].sort_values("t", ascending=False); C = H[s.index].corr(); p = []
    for r in s.index:
        if len(p) < 8 and all(C.loc[r, q] < .30 for q in p):
            p.append(r)
    picks[str(mo)] = p; x = T[(T.day >= a) & (T.day <= z) & T.rule.isin(p)]; exact += x.usd.sum(); book.append(x.assign(t=x.rule.map(s.t)))
# the account, trade by trade from a flat list
open_, net, n = [], 0.0, 0
for r in pd.concat(book).sort_values(["ib", "t"], ascending=[True, False]).itertuples():
    q = min(int(250 / (r.risk * 2) + 1e-9), 20); open_ = [o for o in open_ if o[0] > r.ib]
    if q < 1 or any(o[1] != r.side for o in open_) or len(open_) >= 2 or sum(o[2] for o in open_) + q > 20:
        continue
    open_.append((r.jx, r.side, q)); net += (r.pts * 2 - 1.9) * q; n += 1
R = json.load(open(os.path.join(HERE, "results.json"))); b = R["books"]["MAIN"]
print("picks equal:", all(sorted(picks[k]) == sorted(R["picks"]["MAIN"][k]) for k in picks), "| exact", round(exact), b["exact"][-1]["net"], "| account", round(net), n, "vs", b["account"][-1]["net"], b["account"][-1]["trades"])
assert abs(exact - b["exact"][-1]["net"]) < 2 and abs(net - b["account"][-1]["net"]) < 2 and n == b["account"][-1]["trades"]
