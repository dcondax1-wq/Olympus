"""python -X utf8 research/wave26/s-swing/attack.py -> attack.json (PREREG addendum D; seconds)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *
from run import after_tax
d = frame("NASDAQCOM", "NASDAQXCMP"); k = d.index >= START
r, rf, ix = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k]; yrs = (ix[-1] - ix[0]).days / 365.25; out = {}
nk = frame("NIKKEI225", rf=False, since=START); mon = ix.month.to_numpy(); lh = np.log1p(r).sum()
gap = lambda w, R=r, F=rf: float((np.log1p(growth(w, R, F)).sum() - np.log1p(R).sum()))
sh = np.random.default_rng(26).integers(252, len(r) - 252, 2000); obs, null = [], []
A = ix < "1999-01-01"; out["months"] = {}
for m in range(1, 13):
    w = (mon != m).astype(float); obs.append(gap(w) / yrs); ww = np.r_[w, w]; n = len(w)
    null.append(np.concatenate([(np.log1p(growth(np.stack([ww[n - s:2 * n - s] for s in sh[i:i + 100]]), r, rf)).sum(1) - lh) / yrs for i in range(0, 2000, 100)]))
    inm = [float(np.prod(1 + r[(mon == m) & (ix.year == y)]) - 1) for y in range(1973, 2027)]
    out["months"][m] = {"skip_gap_year": round(obs[-1], 4), "1972-98": round(gap(w[A], r[A], rf[A]) / 26.6, 4), "1999-26": round(gap(w[~A], r[~A], rf[~A]) / 28, 4),
                        "NIK": round(gap((nk.index.month != m).astype(float), nk.r.to_numpy(), nk.rf.to_numpy()) / yrs, 4), "avg_month": round(float(np.mean(inm)), 4), "up": round(float(np.mean(np.array(inm) > 0)), 2)}
obs, null = np.array(obs), np.array(null); sd = null.std(1, keepdims=True); mu = null.mean(1, keepdims=True)
z, zn = (obs - mu[:, 0]) / sd[:, 0], ((null - mu) / sd).max(0)
out["september_p"] = {"alone": round(float((1 + (null[8] >= obs[8]).sum()) / 2001), 4), "best_of_12": round(float((1 + (zn >= z[8]).sum()) / 2001), 4), "best_month_to_skip": int(z.argmax()) + 1}
sept = {y: float(np.prod(1 + r[(mon == 9) & (ix.year == y)]) - 1) for y in range(1973, 2027)}; worst = sorted(sept.items(), key=lambda a: a[1])
out["september_worst"] = [(y, round(v, 3)) for y, v in worst[:5]]
keep = ~((mon == 9) & np.isin(ix.year, [y for y, _ in worst[:3]])); w = (mon != 9).astype(float)
out["september_without_3_worst"] = round(gap(w[keep], r[keep], rf[keep]) / yrs, 4)
on = (weights("L1", 0, d)[k] > 0).astype(float); fund = 2 * r - rf - (BORROW + .01) / 252
out["fund2x"] = {}
for n, m in (("1972-26", np.ones(len(r), bool)), ("1972-98", A), ("1999-26", ~A), ("2007-26", ix >= "2007-01-01")):
    one = np.ones(m.sum()); e = curve_stats(growth(on[m], fund[m], rf[m]), rf[m], ix[m])
    out["fund2x"][n] = {"rule_before_tax": round(10000 * e["x"]), "rule_after_tax": round(10000 * after_tax(on[m], fund[m], rf[m], ix[m])), "hold_after_tax": round(10000 * after_tax(one, r[m], rf[m], ix[m])),
                        "hold_2x_fund_after_tax": round(10000 * after_tax(one, fund[m], rf[m], ix[m])), "dd": round(e["dd"], 3)}
nq = float(pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv")).close.iloc[-1]) * 2
x = np.log1p(r - rf); cs = np.r_[0, np.cumsum(x)]; out["one_mnq"] = {}                       # futures earn the index minus T-bills
for y in (1, 3):
    L = 252 * y; lo = pd.Series(cs[::-1]).rolling(L + 1).min().to_numpy()[::-1][:len(cs) - L]; loss = nq * (np.exp(lo - cs[:len(lo)]) - 1)
    out["one_mnq"][f"{y}y"] = {str(q): round(float((loss <= -q).mean()), 3) for q in (10000, 20000, 30000, 40000)}
json.dump(out, open(os.path.join(HERE, "attack.json"), "w"), indent=1)
for a, b in out.items(): print("##", a); [print("  ", p, q) for p, q in b.items()] if isinstance(b, dict) else print("  ", b)
