"""python -X utf8 research/wave26/s-btc/run.py -> results.json (after fetch.py; about a minute on 3 CPUs). PREREG.md has the rules and bars.

Grid: 4-hour bars end at 00, 04, ... UTC; a decision made there is filled one hour later. w[k] = share held from fill k-1 to fill k."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.environ.get("BTC_CACHE") or os.path.join(HERE, "_cache"); SW = os.path.join(HERE, "..", "s-swing")
FEE, NS, PY = float(os.environ.get("BTC_FEE", ".0085")), 2000, 365.25 * 6
START = {"BTC": "2016-04-01", "ETH": "2017-02-01"}; MID = "2021-01-01"
RULES = {"A1": ("Hold only above the 200-day average", [200, 150, 250]), "A2": ("Hold only above the 50-day average", [50, 40, 60]),
         "A3": ("Hold next week if the last 4 weeks were up", [4, 3, 6]), "A4": ("Buy 55-day highs, sell 20-day lows", [(55, 20), (40, 15), (70, 25)]),
         "A5": ("Golden cross, 50 above 200 days", [(50, 200), (40, 160), (60, 240)]), "A6": ("Hold less when it gets wild", [.40, .30, .60]),
         "A7": ("Buy a 20% dip, hold 90 days", [.20, .10, .30]), "F1": ("4-hour: buy 20-day highs, sell 10-day lows", [(120, 60), (90, 45), (150, 75)]),
         "F2": ("4-hour: 50 average above 200", [(50, 200), (40, 160), (60, 240)]), "F3": ("4-hour: Supertrend", [3, 2, 4]), "F4": ("4-hour: above the 200-bar average", [200, 150, 250])}
VAR = [(r, j) for r in RULES for j in range(3)]


def bars(h, hours):
    """h = hourly frame indexed by bar START; result indexed by bar END."""
    g = h.groupby(h.index.floor(f"{hours}h")).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
    g.index = g.index + pd.Timedelta(hours=hours)
    return g


def load(coin):
    d = pd.read_csv(os.path.join(C, coin + "_1h.csv")); d.index = pd.to_datetime(d.time, unit="s"); oc = d[["open", "close"]]
    d["low"] = np.maximum(d.low, oc.min(axis=1) * .5); d["high"] = np.minimum(d.high, oc.max(axis=1) * 2)      # two freak prints in 2017
    return d


def latch(a, b):
    out, on = np.zeros(len(a)), False
    for i in range(len(a)):
        on = (not b[i]) if on else bool(a[i]); out[i] = on
    return out


def supertrend(b, m, n=10):
    h, l, c = (b[x].to_numpy() for x in ("high", "low", "close")); pc = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    up, dn = (h + l) / 2 - m * atr, (h + l) / 2 + m * atr; on, out = 1, np.zeros(len(c)); u, d = up[0], dn[0]
    for i in range(1, len(c)):
        u = max(up[i], u) if c[i - 1] > u else up[i]; d = min(dn[i], d) if c[i - 1] < d else dn[i]
        on = 1 if c[i] > d else 0 if c[i] < u else on; out[i] = on
    return out


def state(rule, j, day, b4):
    """Share wanted, known at each bar end, as a series on that rule's own bars."""
    p = RULES[rule][1][j]; b = b4 if rule[0] == "F" else day; c = b.close; m = lambda n: c.rolling(n).mean()
    if rule in ("A1", "A2", "F4"): s = (c > m(p)).astype(float).to_numpy()
    elif rule == "A5": s = (m(p[0]) > m(p[1])).astype(float).to_numpy()
    elif rule in ("A4", "F1"): s = latch((c >= c.rolling(p[0]).max()).to_numpy(), (c <= c.rolling(p[1]).min()).to_numpy())
    elif rule == "F2": s = (c.ewm(span=p[0], adjust=False).mean() > c.ewm(span=p[1], adjust=False).mean()).astype(float).to_numpy()
    elif rule == "F3": s = supertrend(b, p)
    elif rule == "A7":
        hit, s, left = (c <= c.rolling(90).max() * (1 - p)).to_numpy(), np.zeros(len(c)), 0
        for i in range(len(c)):
            if hit[i] and not left: left = 91
            left = max(left - 1, 0); s[i] = left > 0
    else:
        v = (c > c.shift(7 * p)).astype(float) if rule == "A3" else np.minimum(1, p / (np.log(c).diff().rolling(30).std() * 365 ** .5)).fillna(0)
        v[b.index.weekday != 0] = np.nan                          # a Sunday close is stamped Monday 00:00
        s = v.ffill().fillna(0).to_numpy()
    return pd.Series(s, index=b.index)


def market(coin, late=1):
    h = load(coin); day, b4 = bars(h, 24), bars(h, 4)
    grid = pd.date_range(START[coin], b4.index[-1], freq="4h")
    px = pd.Series(h.close.to_numpy(), index=h.index + pd.Timedelta(hours=1))
    p = px.reindex(grid + pd.Timedelta(hours=late), method="ffill").to_numpy()
    return day, b4, grid, np.r_[0, p[1:] / p[:-1] - 1]


def weights(rule, j, day, b4, grid):
    s = state(rule, j, day, b4).reindex(grid, method="ffill").fillna(0).to_numpy()
    return np.r_[0, s[:-1]]


def growth(w, r, fee=FEE, cash=0.0):
    turn = np.abs(np.diff(w, prepend=0)) if w.ndim == 1 else np.abs(w - np.roll(w, 1, -1))
    return (1 + w * r + (1 - w) * cash) * (1 - fee * turn) - 1


def dd(g):
    e = np.cumsum(np.log1p(g), -1)
    return np.exp((e - np.maximum(np.maximum.accumulate(e, -1), 0)).min(-1)) - 1


def st(g):
    e = np.cumprod(1 + g); y = len(g) / PY; pk = np.maximum.accumulate(np.r_[1, e])[1:]; run = best = 0
    for u in e < pk * (1 - 1e-12): run = run + 1 if u else 0; best = max(best, run)
    return {"x": round(float(e[-1]), 3), "cagr": round(float(e[-1] ** (1 / y) - 1), 4), "dd": round(float(dd(g)), 3), "sharpe": round(float(g.mean() / g.std() * PY ** .5), 3) if g.std() else 0.0, "under_years": round(best / PY, 2)}


def three(g):
    return np.stack([np.log1p(g).sum(-1), g.mean(-1) / g.std(-1), dd(g)])


def shifts(a):
    coin, rule, j = a; day, b4, grid, r = market(coin); w = weights(rule, j, day, b4, grid); n = len(w)
    sh = np.random.default_rng(26).integers(720, n - 720, NS); ww = np.r_[w, w]
    out = [three(growth(w, r)[None])]
    for i in range(0, NS, 100): out.append(three(growth(np.stack([ww[n - s:2 * n - s] for s in sh[i:i + 100]]), r)))
    return np.concatenate(out, 1)


if __name__ == "__main__":
    sys.path.insert(0, SW); import run as sw; sw.COST = FEE                                  # after_tax() of s-swing with this lane's fee
    out = {"fee_side": FEE, "variants": len(VAR), "shifts": NS, "coins": {}}
    with ProcessPoolExecutor(3) as ex: Z = list(ex.map(shifts, [(c, r, j) for c in START for r, j in VAR]))
    nas = pd.read_csv(os.path.join(C, "NASDAQCOM.csv")); nas = pd.Series(pd.to_numeric(nas.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(nas.iloc[:, 0])).dropna().resample("ME").last().pct_change()
    tb = pd.read_csv(os.path.join(C, "DTB3.csv")); tb = pd.Series(pd.to_numeric(tb.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(tb.iloc[:, 0])).dropna()
    for ci, coin in enumerate(START):
        S = np.stack(Z[ci * len(VAR):(ci + 1) * len(VAR)]); nul = S[:, :, 1:]; mu, sd = nul.mean(2, keepdims=True), nul.std(2, keepdims=True); best = ((nul - mu) / sd).max(0)
        day, b4, grid, r = market(coin); r2 = market(coin, 2)[3]; P = {"all": np.ones(len(r), bool), "p1": grid < MID, "p2": grid >= MID}; cash = tb.reindex(grid, method="ffill").to_numpy() / 100 / PY
        hw = np.ones(len(r)); hw[0] = 0; hg = growth(hw, r); yr = grid.year.to_numpy()
        ye = lambda g: {int(y): round(float(np.prod(1 + g[yr == y]) - 1), 3) for y in np.unique(yr)}
        mon = lambda g: pd.Series(np.log1p(g), index=grid).resample("ME").sum()
        roll = lambda g, n: (lambda a, b: round(float(((a[n:] - a[:-n]) > (b[n:] - b[:-n])).mean()), 3))(np.r_[0, np.cumsum(np.log1p(g))], np.r_[0, np.cumsum(np.log1p(hg))])
        o = out["coins"][coin] = {"from": str(grid[0].date()), "to": str(grid[-1].date()), "hold": {**{p: st(hg[m]) for p, m in P.items()}, "years": ye(hg), "after_tax_x": round(sw.after_tax(np.ones(len(r)), r, np.zeros(len(r)), grid), 3),
             "corr_nasdaq": round(float(mon(hg).corr(nas.reindex(mon(hg).index))), 2)}, "rules": {}}
        for v, (rule, j) in enumerate(VAR):
            w = weights(rule, j, day, b4, grid); g = growth(w, r); x = {p: st(g[m]) for p, m in P.items()}
            for i, n in enumerate(("money", "sharpe", "drop")):
                x["p_" + n] = round(float((1 + (nul[v, i] >= S[v, i, 0]).sum()) / (NS + 1)), 4); x["fw_" + n] = round(float((1 + (best[i] >= (S[v, i, 0] - mu[v, i, 0]) / sd[v, i, 0]).sum()) / (NS + 1)), 4)
            x.update(years=ye(g), trades_year=round(float((np.diff(w) > 1e-9).sum() / (len(w) / PY)), 1), time_in=round(float((w > 0).mean()), 2), roll={y: roll(g, int(y * PY)) for y in (1, 2, 4)},
                     maker=st(growth(w, r, .0045))["x"], etf=st(growth(w, r, .001))["x"], late=st(growth(w, r2))["x"], tbill=st(growth(w, r, FEE, cash))["x"], after_tax_x=None if rule == "A6" else round(sw.after_tax(w, r, np.zeros(len(r)), grid), 3))
            o["rules"].setdefault(rule, []).append(x)
    V = out["verdict"] = {}
    for rule in RULES:
        q = {c: (out["coins"][c]["hold"], out["coins"][c]["rules"][rule]) for c in START}; sm = lambda a, b: a["dd"] >= b["dd"] * 2 / 3 and a["sharpe"] > b["sharpe"]
        a = {"periods": all(x[0][p]["x"] > h[p]["x"] for h, x in q.values() for p in ("p1", "p2")), "neighbours": all(y["all"]["x"] > h["all"]["x"] for h, x in q.values() for y in x[1:]), "luck": all(x[0]["fw_money"] < .05 for _, x in q.values())}
        b = {"periods": all(sm(x[0][p], h[p]) for h, x in q.values() for p in ("p1", "p2")), "neighbours": all(sm(y["all"], h["all"]) for h, x in q.values() for y in x[1:]), "luck": all(x[0]["fw_drop"] < .05 and x[0]["fw_sharpe"] < .05 for _, x in q.values())}
        V[rule] = {"name": RULES[rule][0], "money": a, "smooth": b, "MONEY": all(a.values()), "SMOOTH": all(b.values())}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for c, o in out["coins"].items():
        h = o["hold"]; print("##", c, o["from"], o["to"], "HOLD", h["all"], h["p1"], h["p2"], h["years"], "tax", h["after_tax_x"], "corr", h["corr_nasdaq"])
        for ru, xs in o["rules"].items():
            for j, x in enumerate(xs):
                f = lambda a: f"{a['x']:8.2f}x dd{a['dd']*100:4.0f} S{a['sharpe']:.2f}"
                print(ru, j, f(x["all"]), "|", f(x["p1"]), "|", f(x["p2"]), "fw", x["fw_money"], x["fw_sharpe"], x["fw_drop"], "p", x["p_money"], x["p_sharpe"], x["p_drop"], *(("t/y", x["trades_year"], "in", x["time_in"], "maker", x["maker"], "etf", x["etf"], "late", x["late"], "tax", x["after_tax_x"], "worst yr", min(x["years"].values()), "roll", x["roll"]) if j == 0 else ()))
    for r, v in V.items(): print(r, v["MONEY"], v["SMOOTH"], v["money"], v["smooth"])
