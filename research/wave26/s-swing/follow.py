"""python -X utf8 research/wave26/s-swing/follow.py -> follow.json (seconds). Savings plan (PREREG 3) and addendum B. Nothing here is a pass bar."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *
d = frame("NASDAQCOM", "NASDAQXCMP"); k = d.index >= START
r, rf, ix, c = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k], d.c.to_numpy()[k]
W = {ru: weights(ru, 0, d)[k] for ru in RULES}; G = {ru: growth(w, r, rf) for ru, w in W.items()}
S = lambda g, m=slice(None): curve_stats(g[m], rf[m], ix[m]); out = {}
rd = lambda s: {a: round(b, 4) for a, b in s.items()}

out["publication"] = {}
for ru, (n, y, _) in RULES.items():
    a = ix < f"{y + 1}-01-01"
    gap = lambda m: round(S(G[ru], m)["cagr"] - S(r, m)["cagr"], 4) if m.sum() > 500 else None
    out["publication"][ru] = {"name": n, "year": y, "before": gap(a), "after": gap(~a)}

avg = float(W["L1"].mean()); out["leverage"] = {"avg_size": round(avg, 3), "L1": rd(S(G["L1"])), "constant": rd(S(growth(np.full(len(r), avg), r, rf))), "halves": {}}
for n, m in (("1972-98", ix < "1999-01-01"), ("1999-26", ix >= "1999-01-01"), ("2017-26", ix >= "2017-01-01")):
    out["leverage"]["halves"][n] = {"L1": rd(S(G["L1"], m)), "constant": rd(S(growth(np.full(len(r), avg), r, rf), m)), "hold": rd(S(r, m))}

out["hold_less"] = {}
for ru in ("T1", "T2", "T3", "T4", "T5", "V1"):
    row = {}
    for n, m in (("all", ix >= START), ("1972-98", ix < "1999-01-01"), ("1999-26", ix >= "1999-01-01")):
        me = S(G[ru], m); lo, hi = 0.0, 1.0
        for _ in range(18):                                              # the constant share whose worst drop equals the rule's
            q = (lo + hi) / 2
            lo, hi = (q, hi) if S(growth(np.full(m.sum(), q), r[m], rf[m]), m)["dd"] > me["dd"] else (lo, q)
        row[n] = {"rule": round(me["cagr"], 4), "hold_less": round(S(growth(np.full(m.sum(), lo), r[m], rf[m]), m)["cagr"], 4), "share": round(lo, 2), "dd": round(me["dd"], 3)}
    out["hold_less"][ru] = row

DROPS = [("1973-74", "1973-01-11", "1974-10-03"), ("1987", "1987-08-26", "1987-10-28"), ("1990", "1990-07-16", "1990-10-16"), ("2000-02", "2000-03-10", "2002-10-09"),
         ("2007-09", "2007-10-31", "2009-03-09"), ("2020", "2020-02-19", "2020-03-23"), ("2021-22", "2021-11-19", "2022-12-28")]
lose = lambda g, a, b: round(float(np.prod(1 + g[(ix > a) & (ix <= b)]) - 1), 3)
out["drops"] = {n: {"hold": lose(r, a, b), **{ru: lose(G[ru], a, b) for ru in ("T1", "T2", "T3", "T4", "T5", "V1", "L1")}} for n, a, b in DROPS}

out["power"] = {}
for ru in RULES:
    x = np.log1p(G[ru]) - np.log1p(r); m, s = x.mean() * 252, x.std() * 252 ** .5
    out["power"][ru] = {"gap_year": round(m, 4), "noise_year": round(s, 4), "t": round(m / s * (len(x) / 252) ** .5, 2), "years_for_1pct": round(((1.645 + .842) * s / .01) ** 2)}

lw = np.r_[0, np.cumsum(np.log1p(r))]; lb = np.r_[0, np.cumsum(np.log1p(rf))]
out["hold_windows"] = {y: {"lost": round(float((lw[y * 252:] < lw[:-y * 252]).mean()), 3), "below_tbills": round(float(((lw[y * 252:] - lw[:-y * 252]) < (lb[y * 252:] - lb[:-y * 252])).mean()), 3),
                           "worst": round(float(np.exp((lw[y * 252:] - lw[:-y * 252]).min()) - 1), 3)} for y in (1, 3, 5, 10, 15, 20)}
nq = float(pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv")).close.iloc[-1]); nd = fred("NASDAQ100")
out["one_mnq"] = {"nq": nq, "worth": round(nq * 2), "repeat": {n: round(nq * 2 * float(nd[a:b].iloc[-1] / nd[a:b].iloc[0] - 1)) for n, a, b in DROPS if a > "1987-01-01"}}

# savings plan: $500 on the first session of each month
first = np.r_[True, np.diff(ix.month) != 0]; hi = pd.Series(d.c.to_numpy()).rolling(252).max().to_numpy()[k]; below = c / hi - 1
def save(th, a, b, amt=500.0):
    cash = shares = 0.0; arm = False; cashd = 0
    for i in range(a, b):
        cash *= 1 + rf[i]; shares *= 1 + r[i]
        if first[i]: cash += amt
        if cash > 0 and (th == 0 or arm): shares += cash * (1 - COST); cash = 0.0        # the dip was seen yesterday, bought at today's close
        arm = below[i] <= -th; cashd += cash > amt
    return shares + cash, cashd / (b - a)
n = len(r); out["save"] = {"paid": int(first.sum()) * 500, "all": {}, "win20": {}, "win10": {}}
for th in (0, .05, .10, .20):
    v, q = save(th, 0, n); out["save"]["all"][f"{th:.2f}"] = {"end": round(v), "time_waiting": round(q, 2)}
for y in (10, 20):
    st = np.flatnonzero(first)[::6]; st = st[st + y * 252 < n]
    base = np.array([save(0, s, s + y * 252)[0] for s in st])
    for th in (.05, .10, .20):
        v = np.array([save(th, s, s + y * 252)[0] for s in st]); out["save"][f"win{y}"][f"{th:.2f}"] = {"starts": len(st), "waiting_won": round(float((v > base).mean()), 3), "median_gap": round(float(np.median(v / base - 1)), 4)}
st = np.flatnonzero(first); st = st[st + 252 < n]; lump, parts = [], []
for s in st:
    lump.append(np.exp(lw[s + 253] - lw[s + 1])); t = 0.0
    for j in range(12):
        q = s + 1 + 21 * j; t += np.exp(lb[q] - lb[s + 1]) * np.exp(lw[s + 253] - lw[q]) / 12
    parts.append(t)
lump, parts = np.array(lump), np.array(parts)
out["lump"] = {"starts": len(st), "lump_won": round(float((lump > parts).mean()), 3), "mean_gap": round(float((lump - parts).mean()), 4), "worst_lump": round(float(lump.min() - 1), 3), "worst_parts": round(float(parts.min() - 1), 3)}
json.dump(out, open(os.path.join(HERE, "follow.json"), "w"), indent=1)
for a, b in out.items():
    print("##", a); [print("  ", x, y) for x, y in b.items()]
