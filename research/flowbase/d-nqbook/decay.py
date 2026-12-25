"""After the fact (not in PREREG): the first second in milliseconds, the overnight twin, sweeps, halves. python decay.py <outdir> <stats.json>"""
from common import *
from scipy.stats import rankdata
rng = np.random.default_rng(1225); d = sys.argv[1]; st = {}
def out(k, v): st[k] = v; print(k, json.dumps(v, default=float))
k = load(d, "ticks", np.dtype([("t","<i8")]+[(c,"<i4") for c in "bid ask bs as_ d10b d10a".split()]+[("ofi","<i8"),("net","<i8")]))
tt = k["t"]; mid = (k["bid"] + k["ask"]) / 8.; MS = 1_000_000
s = np.arange(RTH0 + 60 * S, RTH1 - 61 * S, 100 * MS) + rng.integers(0, 100 * MS, len(np.arange(RTH0 + 60 * S, RTH1 - 61 * S, 100 * MS)))
at = lambda x: np.searchsorted(tt, x, "right") - 1
i = at(s); c = k[i]; m0 = mid[i]; H_ = [1, 5, 10, 50, 100, 250, 500, 1000, 2000, 5000, 60000]; fm = {h: mid[at(s + h * MS)] - m0 for h in H_}
def past(f, ms): return k[f][i] - k[f][at(s - ms * MS)]
sg = {"queue imbalance": (c["bs"] - c["as_"]) / (c["bs"] + c["as_"]), "10-level depth imbalance": (c["d10b"] - c["d10a"]) / (c["d10b"] + c["d10a"]), "order flow imbalance 100ms": past("ofi", 100), "signed trades 100ms": past("net", 100), "signed trades 1s": past("net", 1000)}
r = {}; b = (s - RTH0) // (300 * S)
for nm, x in sg.items():
    x = np.asarray(x, float); a = np.abs(x); cut = np.quantile(a, .9); on = (a >= cut) & (x != 0); r[nm] = dict(share=round(float(on.mean()), 3))
    for h in H_:
        y = np.sign(x) * fm[h]; u = [y[on & (b == q_)].mean() for q_ in np.unique(b[on])]
        r[nm][h] = dict(move_pts=round(float(y[on].mean()), 3), se=round(float(np.std(u) / np.sqrt(len(u))), 3), ic=round(float(np.corrcoef(rankdata(x), rankdata(fm[h]))[0, 1]), 3))
    print(nm, r[nm]["share"], [(h, r[nm][h]["move_pts"], r[nm][h]["se"], r[nm][h]["ic"]) for h in H_])
st["ms_decay"] = r; out("half_spread_now", round(float(((c["ask"] - c["bid"]) / 8.).mean()), 3)); out("mid_abs_move", {h: round(float(np.abs(fm[h]).mean()), 3) for h in H_})
# twin windows for the 1-second signals: overnight + London, first and second half of the US day
g = load(d, "grid", G); n = len(g); bid, ask = g["bid"] / 4., g["ask"] / 4.; md = np.where((g["bid"] > 0) & (ask > bid), (bid + ask) / 2, np.nan)
cs = lambda x: np.concatenate([[0], np.cumsum(x, dtype=float)])
def roll(x, w): q_ = cs(x); j = np.arange(1, n + 1); return q_[j] - q_[np.maximum(j - w, 0)]
def fwd(a, z): o = np.full(n, np.nan); o[:n - z] = a[z:]; return o
net = (g["buy"] - g["sell"]).astype(float)
sig = {"2 depth imbalance 10 levels": (g["d10b"] - g["d10a"]) / np.maximum(g["d10b"] + g["d10a"], 1), "3 order flow imbalance 10s": roll(g["ofi"], 10), "6 signed trades 60s": roll(net, 60), "10 iceberg refills 60s": roll(g["refb"] - g["refa"], 60)}
W = {"overnight 18:30-9:30": (OPEN + 1800 * S, RTH0), "US morning 9:30-12:45": (RTH0, RTH0 + 11700 * S), "US afternoon 12:45-16:00": (RTH0 + 11700 * S, RTH1)}; tw = {}
for nm, x in sig.items():
    x = np.asarray(x, float); a = pd.Series(np.abs(x)).rolling(1800, min_periods=600).quantile(.9).shift(1).values; tw[nm] = {}
    for w, (a0, a1) in W.items():
        for h in (5, 60, 300):
            y = np.sign(x) * (fwd(md, 1 + h) - fwd(md, 1)); on = (g["t"] > a0) & (g["t"] + (1 + h) * S <= a1) & (np.abs(x) >= a) & (x != 0) & np.isfinite(y); bb = g["t"][on] // (300 * S); u, j = np.unique(bb, return_inverse=True); q_ = np.bincount(j, y[on]); z = np.bincount(j); m = q_.sum() / z.sum()
            tw[nm][f"{w} {h}s"] = [round(float(m), 2), round(float(np.sqrt(((q_ - m * z) ** 2).sum()) / z.sum()), 2)]
    print(nm, tw[nm])
st["twin_mean_se"] = tw
# sweeps of the last 15 minutes' high / low: 5 quiet minutes before the next on the same side
t = load(d, "trades", T); p = pd.DataFrame(dict(sec=t["t"] // S, hi=np.maximum(t["p0"], t["p1"]), lo=np.minimum(t["p0"], t["p1"]))).groupby("sec").agg(hi=("hi", "max"), lo=("lo", "min")).reindex(range(OPEN // S, OPEN // S + 82801))
hh = p.hi.rolling(900, min_periods=1).max().shift(1).values; ll = p.lo.rolling(900, min_periods=1).min().shift(1).values; ev = []; o0 = OPEN // S; r0 = RTH0 // S - o0; r1 = RTH1 // S - o0
for sd in (1, -1):
    lastj = -999
    for j in range(r0, r1 - 300):
        lv = hh[j] if sd > 0 else ll[j]; x = p.hi.values[j] if sd > 0 else p.lo.values[j]
        if sd * (x - lv) >= 1:
            if j - lastj >= 300: ev.append((j, sd, lv))
            lastj = j
R_ = []; sv = {1: g["sbuy"], -1: g["ssell"]}; av = {1: g["buy"], -1: g["sell"]}
for j, sd, lv in ev:
    # grid row q holds second o0+q (its end is t = o0+q+1)
    f = lambda a: (sv[sd][j:j + a].sum(), av[sd][j:j + a].sum()); over = (np.nanmax(sd * (np.where(sd > 0, p.hi.values, p.lo.values)[j:j + 300] - lv))) / 4.
    R_.append((*f(5), *f(60), over, sd * (md[j + 60] - lv / 4.), sd * (md[j + 300] - lv / 4.), sv[sd][j - 60:j].sum()))
R_ = np.array(R_, float)
out("sweeps_15min", dict(n=len(R_), stop_contracts_60s_before=q(R_[:, 7], (50, 90)), stops_5s=q(R_[:, 0], (50, 90)), stop_share_5s=round(R_[:, 0].sum() / R_[:, 1].sum(), 3), stops_60s=q(R_[:, 2], (50, 90)), stop_share_60s=round(R_[:, 2].sum() / R_[:, 3].sum(), 3), overshoot_5min_pts=q(R_[:, 4], (10, 25, 50, 75, 90)), back_inside_60s=round(float((R_[:, 5] < 0).mean()), 2), back_inside_300s=round(float((R_[:, 6] < 0).mean()), 2)))
# stops: fill beyond the last trade without the single biggest order; and by order size
x = t[(t["stop"] == 1) & (t["t"] > RTH0) & (t["t"] <= RTH1)]; sl = x["side"] * ((x["p0"] + x["p1"]) / 2 - x["prevpx"]) / 4.
out("stop_slip_by_size", {a: dict(n=int(m.sum()), mean=round(float(sl[m].mean()), 3), p95=round(float(np.percentile(sl[m], 95)), 2), worst=float(sl[m].max())) for a, m in (("1", x["vol"] == 1), ("2-4", (x["vol"] > 1) & (x["vol"] < 5)), ("5-19", (x["vol"] > 4) & (x["vol"] < 20)), ("20+", x["vol"] > 19))})
json.dump(st, open(sys.argv[2], "w"), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))
