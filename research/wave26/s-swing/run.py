"""python -X utf8 research/wave26/s-swing/run.py  -> results.json, results.md tables (about a minute). PREREG.md has the bars."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *

NS, H2 = 2000, pd.Timestamp("1999-01-01")
MK = {"COMP": lambda: frame("NASDAQCOM", "NASDAQXCMP"), "NDX": lambda: frame("NASDAQ100", "NASDAQXNDX"),
      "SPX": lambda: frame("SP500"), "NIK": lambda: frame("NIKKEI225", rf=False, since="1970-01-01")}
D = {k: f() for k, f in MK.items()}
START_OF = {"COMP": START, "NIK": START, "NDX": "1987-06-01", "SPX": "2018-05-01"}
DEC = [("1972-79", "1972", "1979"), ("1980s", "1980", "1989"), ("1990s", "1990", "1999"), ("2000s", "2000", "2009"), ("2010s", "2010", "2019"), ("2020-26", "2020", "2026")]


def stat(g, h, rf, yrs):
    a, b = g - rf, h - rf
    return (np.log1p(g).sum(-1) - np.log1p(h).sum(-1)) / yrs, a.mean(-1) / a.std(-1) * 252 ** .5 - b.mean() / b.std() * 252 ** .5


def one(a):
    rule, j = a
    d = D["COMP"]; k = d.index >= START
    r, rf, ix = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k]
    w = weights(rule, j, d)[k]
    yrs = (ix[-1] - ix[0]).days / 365.25
    sh = np.random.default_rng(26).integers(252, len(r) - 252, NS)
    S = np.empty((2, NS + 1))
    S[:, 0] = [float(np.squeeze(x)) for x in stat(growth(w, r, rf), r, rf, yrs)]
    ww = np.r_[w, w]; n = len(w)
    for i in range(0, NS, 100):
        W = np.stack([ww[n - s:2 * n - s] for s in sh[i:i + 100]])
        S[:, i + 1:i + 101] = stat(growth(W, r, rf), r, rf, yrs)
    return S


def block(w, d, a=None, b=None, cost=COST):
    k = np.ones(len(d), bool)
    if a is not None: k &= d.index >= a
    if b is not None: k &= d.index <= b
    r, rf, ix = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k]
    s = curve_stats(growth(w[k], r, rf, cost), rf, ix)
    s["in"] = float((w[k] > 0).mean()); s["trades_year"] = float((np.diff(w[k], prepend=0) > 1e-9).sum() / ((ix[-1] - ix[0]).days / 365.25))
    return {a: round(b, 4) for a, b in s.items()}


def rolling(g, h, n):
    a, b = np.r_[0, np.cumsum(np.log1p(g))], np.r_[0, np.cumsum(np.log1p(h))]
    return round(float(((a[n:] - a[:-n]) > (b[n:] - b[:-n])).mean()), 3)


def boot(g, h, yrs, n=1000, L=60):
    x = np.log1p(g) - np.log1p(h); T = len(x); rg = np.random.default_rng(7)
    cs = np.r_[0, np.cumsum(np.r_[x, x[:L]])]
    st = rg.integers(0, T, (n, T // L))
    m = (cs[st + L] - cs[st]).sum(1) / (T // L * L) * T / yrs
    return [round(float(v), 4) for v in np.percentile(m, [5, 50, 95])] + [round(float((m > 0).mean()), 3)]


def after_tax(w, r, rf, ix, st=.24, lt=.15):
    """Whole-position in/out rules. Gains taxed at the year end, losses carried forward, everything sold on the last day."""
    e, val, base, day, carry, S, L, I = 1.0, 0.0, 0.0, None, 0.0, 0.0, 0.0, 0.0
    cash = 1.0
    for i in range(len(r)):
        pw = w[i - 1] if i else 0.0
        if w[i] != pw:
            if val:
                g = val - base
                if (ix[i - 1] - day).days > 365: L += g
                else: S += g
                cash += val * (1 - COST); val = 0.0
            if w[i]:
                e = cash; val = base = e * w[i]; cash = e - val * (1 + COST); day = ix[i - 1] if i else ix[0]
        c0 = cash * (rf[i] + (BORROW / 252 if cash < 0 else 0)); I += c0; cash += c0; val *= 1 + r[i]
        if i == len(r) - 1 or ix[i + 1].year != ix[i].year:
            if i == len(r) - 1 and val:
                g = val - base
                if (ix[i] - day).days > 365: L += g
                else: S += g
                cash += val; val = 0.0
            net = S + L + carry
            tax = max(I, 0) * st
            if net < 0: carry = net
            else:
                s2 = S + min(carry, 0); l2 = L
                if s2 < 0: l2 += s2; s2 = 0
                if l2 < 0: s2 += l2; l2 = 0
                tax += s2 * st + l2 * lt; carry = 0.0
            if cash >= tax or not val: cash -= tax
            else:                                              # invested: sell a slice, its small gain is ignored
                q = (tax - cash) / val if cash > 0 else tax / val
                val *= 1 - q; base *= 1 - q; cash = max(cash, 0) if w[i] <= 1 and cash < 0 else (0.0 if cash > 0 else cash)
            S = L = I = 0.0
    return cash


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        S = np.stack(list(ex.map(one, VARIANTS)))                                   # variant, stat, shift
    mu, sd = S[:, :, 1:].mean(2, keepdims=True), S[:, :, 1:].std(2, keepdims=True)
    Z = (S - mu) / sd; best = Z[:, :, 1:].max(0)
    out = {"asof": str(D["COMP"].index[-1].date()), "variants": len(VARIANTS), "shifts": NS, "hold": {}, "rules": {}}
    P = {"all": (START, None), "h1": (START, "1998-12-31"), "h2": (H2, None)}
    for m, d in D.items():
        one_w = np.ones(len(d))
        out["hold"][m] = {"all": block(one_w, d, START_OF[m])}
        if m in ("COMP", "NIK"): out["hold"][m].update({p: block(one_w, d, *ab) for p, ab in P.items()})
        if m == "COMP": out["hold"][m]["dec"] = {n: block(one_w, d, a + ("-06-01" if a == "1972" else "-01-01"), b + "-12-31") for n, a, b in DEC}
    FP = [("2021-25", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31")]
    fut = lambda sym, cash, *a, **kw: (lambda p, w: {"all": fut_stats(p, w), **{n: fut_stats(p[x:y]) for n, x, y in FP if len(p[x:y])}})(*futures(sym, cash, *a, **kw))
    out["hold"]["NQ"], out["hold"]["ES"] = fut("NQ", D["NDX"]), fut("ES", D["SPX"])
    d = D["COMP"]; k = d.index >= START; r, rf, ix = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k]; yrs = (ix[-1] - ix[0]).days / 365.25
    div = frame("NASDAQCOM", "NASDAQXCMP", div_before=.02)
    out["hold"]["COMP"]["after_tax_x"] = round(after_tax(np.ones(len(r)), r, rf, ix), 1)
    out["hold"]["COMP"]["div2"] = block(np.ones(len(d)), div, START)
    for v, (rule, j) in enumerate(VARIANTS):
        w = weights(rule, j, d); g = growth(w[k], r, rf); pub = f"{RULES[rule][1] + 1}-01-01"
        x = {p: block(w, d, *ab) for p, ab in P.items()}
        x["pub"], x["pub_hold"] = block(w, d, max(pub, START)), block(np.ones(len(d)), d, max(pub, START))
        x["p_money"], x["p_sharpe"] = [round(float((1 + (S[v, s, 1:] >= S[v, s, 0]).sum()) / (NS + 1)), 4) for s in (0, 1)]
        x["fw_money"], x["fw_sharpe"] = [round(float((1 + (best[s] >= Z[v, s, 0]).sum()) / (NS + 1)), 4) for s in (0, 1)]
        x["roll10"], x["roll5"], x["boot"] = rolling(g, r, 2520), rolling(g, r, 1260), boot(g, r, yrs)
        x["NIK"] = {p: block(weights(rule, j, D["NIK"]), D["NIK"], *ab) for p, ab in P.items()}
        x["NDX"], x["SPX"] = [block(weights(rule, j, D[m]), D[m], START_OF[m]) for m in ("NDX", "SPX")]
        x["NQ"], x["ES"] = fut("NQ", D["NDX"], rule, j), fut("ES", D["SPX"], rule, j)
        if j == 0:
            x["dec"] = {n: block(w, d, a + ("-06-01" if a == "1972" else "-01-01"), b + "-12-31") for n, a, b in DEC}
            x["cost25"] = block(w, d, START, cost=.0025); x["same_close"] = None if rule in CAL else block(weights(rule, 0, d, 0), d, START)
            x["div2"] = block(w, div, START)
            x["after_tax_x"] = None if rule in ("V1", "L1") else round(after_tax(w[k], r, rf, ix), 1)
        out["rules"].setdefault(rule, []).append(x)
    H = out["hold"]; V = {}
    for rule, xs in out["rules"].items():
        x = xs[0]
        nq = all(x["NQ"][p]["net"] > H["NQ"][p]["net"] for p, _, _ in FP)
        money = {"halves": all(x[p]["cagr"] > H["COMP"][p]["cagr"] for p in ("h1", "h2")), "after_pub": x["pub"]["cagr"] > x["pub_hold"]["cagr"], "nq": nq,
                 "neighbours": all(y["all"]["cagr"] > H["COMP"]["all"]["cagr"] for y in xs[1:]), "luck": x["fw_money"] < .05}
        sm = lambda a, b: a["dd"] >= b["dd"] * 2 / 3 and a["sharpe"] > b["sharpe"]
        smooth = {"halves": all(sm(x[p], H["COMP"][p]) for p in ("h1", "h2")), "after_pub": sm(x["pub"], x["pub_hold"]),
                  "neighbours": all(sm(y["all"], H["COMP"]["all"]) for y in xs[1:]), "luck": x["fw_sharpe"] < .05}
        V[rule] = {"name": RULES[rule][0], "money": money, "smooth": smooth, "MONEY": all(money.values()), "SMOOTH": all(smooth.values())}
    out["verdict"] = V
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    h = H["COMP"]; f = lambda a: f"{a['cagr']*100:5.1f}% dd{a['dd']*100:4.0f} S{a['sharpe']:.2f}"
    print("HOLD", f(h["all"]), "|", f(h["h1"]), "|", f(h["h2"]), "x", h["all"]["x"], "NIK", f(H["NIK"]["all"]), "NQ", H["NQ"], "ES", H["ES"], "tax", h["after_tax_x"])
    for ru, xs in out["rules"].items():
        for j, x in enumerate(xs):
            print(ru, j, f(x["all"]), "|", f(x["h1"]), "|", f(x["h2"]), "| pub", f(x["pub"]), "vs", f(x["pub_hold"]), "| in %.2f t/y %.1f" % (x["all"]["in"], x["all"]["trades_year"]),
                  "p", x["p_money"], x["fw_money"], x["p_sharpe"], x["fw_sharpe"], "r10", x["roll10"], "NIK", f(x["NIK"]["all"]), "NQ", [x["NQ"][q]["net"] for q in ("2021-25", "2026H1", "2026H2")], x["NQ"]["all"]["dd"],
                  "ES", x["ES"]["all"]["net"], ("c25 %.3f same %s tax %s" % (x["cost25"]["cagr"], x["same_close"] and x["same_close"]["cagr"], x["after_tax_x"])) if j == 0 else "")
    for ru, v in V.items(): print(ru, v)
