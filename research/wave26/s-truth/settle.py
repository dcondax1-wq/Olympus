"""After the pre-registered tests (EXPLORATORY, no pick): how many trades settle it, hot spells before 2026, edge per trade by period. -> settle.json"""
import json, math, os
import numpy as np, pandas as pd
import lib as L

W = L.world()
B = L.book(json.load(open(os.path.join(os.environ["ATL_TMP"], "T_true.json"))), W)
S = [s for s in W.sessions if L.SINCE <= s <= L.END]
out = {}
r = lambda a, z, c: np.array([L.rr(u, c) for u in L.sel(B, a, z)])
PERS = {**L.PER, "2026 Jul-Dec": ("2026-07-01", L.END)}
for c in ("C1", "CM"):
    o = out[c] = {}
    for p, z in PERS.items():
        x = r(*z, c)
        o[p] = {"n": len(x), "avg_r": round(float(x.mean()), 3), "sd": round(float(x.std(ddof=1)), 2), "t": round(float(x.mean() / x.std(ddof=1) * len(x) ** .5), 2)}
    a, b = r(*PERS["2021-25"], c), r(*PERS["2026 Jul-Dec"], c)
    o["t_2026_JulDec_vs_2021_25"] = round(float((b.mean() - a.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))), 2)
    sd = float(b.std(ddof=1))
    need = lambda d: math.ceil(((1.645 + 0.842) * sd / d) ** 2)
    o["trades_to_tell_from_zero_80pct"] = {"if as good as 2026 Jul-Dec": need(b.mean()), "if half as good": need(b.mean() / 2), "if a quarter as good": need(b.mean() / 4)}
v = pd.Series(0.0, index=S)
for u in B:
    v[u["day"]] = v.get(u["day"], 0.0) + L.usd(u, "C1")
v = v.sort_index()
roll = v.rolling(126).sum()
nxt = v[::-1].rolling(126).sum()[::-1].shift(-1)
old = roll[roll.index <= "2025-06-30"].dropna()
q = pd.DataFrame({"past": old, "next": nxt.reindex(old.index)}).dropna()
top = q[q.past >= q.past.quantile(0.8)]
out["six_months_2021_25"] = {"best": round(float(old.max())), "best_ended": old.idxmax(), "then_next_six": round(float(q.next[old.idxmax()])), "worst": round(float(old.min())),
                             "top_fifth_past_mean": round(float(top.past.mean())), "top_fifth_next_mean": round(float(top.next.mean())), "all_next_mean": round(float(q.next.mean())),
                             "correlation_past_next": round(float(q.corr().iloc[0, 1]), 2), "note": "overlapping windows, about 7 separate ones: a hint, not proof"}
out["last_126_sessions"] = round(float(roll.iloc[-1]))
x = np.array([L.usd(u, "CM") for u in L.sel(B, *PERS["2021-25"])]); y = np.array([L.usd(u, "C1") for u in L.sel(B, *PERS["2021-25"])])
out["usd_month_per_entry_tick"] = {p: round(float(sum(L.usd(u, "C1") - L.usd(u, "CM") for u in L.sel(B, *z)) / 7 / L.months(*z))) for p, z in PERS.items()}
json.dump(out, open(os.path.join(L.HERE, "settle.json"), "w"), indent=1)
print(json.dumps(out))
