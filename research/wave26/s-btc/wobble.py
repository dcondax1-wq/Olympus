"""python -X utf8 research/wave26/s-btc/wobble.py -> wobble.json (PREREG addendum D; seconds)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import *
X = lambda g: float(np.prod(1 + g)); N = range(20, 121, 5); out = {"lengths": list(N), "fees": {}, "start_year": {}, "others": {}}; M = {c: market(c) for c in START}; W = {}
for c, (day, b4, grid, r) in M.items():
    for n in N:
        s = (day.close > day.close.rolling(n).mean()).astype(float).reindex(grid, method="ffill").to_numpy(); W[c, n] = np.r_[0, s[:-1]]
for fee in (.0085, .0045, .001):
    win = {}
    for c, (_, _, grid, r) in M.items():
        hw = np.r_[0, np.ones(len(r) - 1)]; m = grid < MID
        for n in N: win[c, n] = [X(growth(W[c, n], r, fee)[k]) / X(growth(hw, r, fee)[k]) for k in (m, ~m)]
    out["fees"][str(fee)] = {"both_coins_both_periods": sum(all(min(win[c, n]) > 1 for c in M) for n in N), **{c: [sum(win[c, n][i] > 1 for n in N) for i in (0, 1)] for c in M}, "which": [n for n in N if all(min(win[c, n]) > 1 for c in M)]}
for c, (_, _, grid, r) in M.items():
    hw = np.r_[0, np.ones(len(r) - 1)]; g, h = growth(W[c, 50], r, .0045), growth(hw, r, .0045)
    out["start_year"][c] = {y: [round(X(g[grid >= f"{y}-01-01"]), 2), round(X(h[grid >= f"{y}-01-01"]), 2)] for y in range(2018 if c == "ETH" else 2017, 2025)}
for c in ("LTC", "BCH", "ETC", "ZRX", "XLM"):
    d = pd.read_csv(os.path.join(C, c + "_1d.csv")).close; r = d.pct_change().fillna(0).to_numpy()[250:]; h = X(r); v = []
    for n in N: v.append(X(growth(np.r_[0, 0, (d > d.rolling(n).mean()).astype(float).to_numpy()[:-2]][250:], r, .0045)))
    out["others"][c] = {"hold": round(h, 3), "lengths_ahead": sum(x > h for x in v), "middle": round(float(np.median(v)), 3)}
json.dump(out, open(os.path.join(HERE, "wobble.json"), "w"), indent=1)
for a, b in out.items(): print(a, b)
