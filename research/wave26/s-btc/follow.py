"""python -X utf8 research/wave26/s-btc/follow.py -> follow.json (PREREG addendum B; under a minute)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import *
from fetch import get, iso
import time
out = {"fees": {}, "etf_era": {}, "hold_less": {}, "others": {}}; T = {}
X = lambda g: float(np.prod(1 + g))
for coin in START:
    day, b4, grid, r = market(coin); hw = np.ones(len(r)); hw[0] = 0; P = {"p1": grid < MID, "p2": grid >= MID, "all": np.ones(len(r), bool)}
    T[coin] = {v: weights(*v, day, b4, grid) for v in VAR}
    for ru in RULES:
        w = T[coin][ru, 0]; row = {}
        for p, m in P.items():
            f = lambda q: X(growth(w, r, q)[m]) - X(growth(hw, r, q)[m]); lo, hi = 0.0, .05
            if f(0) <= 0: row[p] = None; continue
            for _ in range(24): q = (lo + hi) / 2; lo, hi = (q, hi) if f(q) > 0 else (lo, q)
            row[p] = round(lo, 4)
        out["fees"].setdefault(ru, {})[coin] = {"break_even_side": row}
        e = grid >= "2024-01-11"; g = growth(w, r, .001)
        out["etf_era"].setdefault(ru, {})[coin] = {"rule": st(g[e]), "hold": st(growth(hw, r, .001)[e])}
    for ru in ("A2", "A4", "F1", "F2"):
        for p, m in P.items():
            tgt = st(growth(T[coin][ru, 0], r)[m]); lo, hi = 0.0, 1.0
            for _ in range(18): q = (lo + hi) / 2; lo, hi = (q, hi) if dd((q * r)[m]) > tgt["dd"] else (lo, q)
            out["hold_less"].setdefault(ru, {}).setdefault(coin, {})[p] = {"share": round(lo, 2), "hold_less_x": round(X((lo * r)[m]), 2), "rule_x": tgt["x"], "dd": tgt["dd"]}
for fee in (.0045, .001):
    for ru in RULES:
        ok_m = ok_s = nb_m = nb_s = True
        for coin in START:
            grid = market(coin)[2]; r = market(coin)[3]; hw = np.ones(len(r)); hw[0] = 0; h = growth(hw, r, fee); P = [grid < MID, grid >= MID]
            sm = lambda a, b: a["dd"] >= b["dd"] * 2 / 3 and a["sharpe"] > b["sharpe"]
            for m in P: a, b = st(growth(T[coin][ru, 0], r, fee)[m]), st(h[m]); ok_m &= a["x"] > b["x"]; ok_s &= sm(a, b)
            for j in (1, 2): a, b = st(growth(T[coin][ru, j], r, fee)), st(h); nb_m &= a["x"] > b["x"]; nb_s &= sm(a, b)
        out["fees"][ru][f"{fee}"] = {"more_money": [ok_m, nb_m], "smoother": [ok_s, nb_s]}
END = 1798243200
for c in ("LTC", "BCH", "ETC", "ZRX", "XLM"):
    p = os.path.join(C, c + "_1d.csv")
    if not os.path.exists(p):
        rows = {}
        for t in range(1467331200, END, 300 * 86400):
            for x in get(f"https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=86400&start={iso(t)}&end={iso(min(t + 299 * 86400, END))}"): rows[int(x[0])] = x
            time.sleep(.2)
        with open(p, "w") as f:
            f.write("time,open,high,low,close,volume\n")
            for t in sorted(rows):
                if t < END: _, lo, hi, o, cl, v = rows[t]; f.write(f"{t},{o},{hi},{lo},{cl},{v}\n")
    d = pd.read_csv(p); d.index = pd.to_datetime(d.time, unit="s") + pd.Timedelta(days=1); r = d.close.pct_change().fillna(0).to_numpy(); a = 250
    row = {"from": str(d.index[a].date()), "to": str(d.index[-1].date()), "days": len(d), "missing": int((d.time.iloc[-1] - d.time.iloc[0]) // 86400 + 1 - len(d))}
    hw = np.ones(len(r) - a); hw[0] = 0; h = growth(hw, r[a:]); row["hold"] = {"x": round(X(h), 3), "dd": round(float(dd(h)), 3)}
    for ru in ("A1", "A2", "A3", "A4", "A5"):
        w = np.r_[0, 0, state(ru, 0, d, d).to_numpy()[:-2]][a:]; g = growth(w, r[a:]); row[ru] = {"x": round(X(g), 3), "dd": round(float(dd(g)), 3)}
    out["others"][c] = row
json.dump(out, open(os.path.join(HERE, "follow.json"), "w"), indent=1)
for a, b in out.items(): print("##", a); [print("  ", x, y) for x, y in b.items()]
