import json, os, sys, datetime as dt
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from engine.analytics import PLANS, simulate_eval
ET = ZoneInfo("America/New_York"); J = lambda p: json.load(open(os.path.join(ROOT, p)))
rng = np.random.default_rng(1128)

def bars(f):
    d = pd.read_csv(os.path.join(ROOT, "data", f)); t = d["time"].to_numpy()
    idx = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    return dict(t=t, o=d.open.to_numpy(), h=d.high.to_numpy(), l=d.low.to_numpy(), c=d.close.to_numpy(), date=np.array([x.date() for x in idx]), sm=np.array([x.hour*60+x.minute for x in idx]), dt=idx)
NQ, ES = bars("NQ_5m.csv"), bars("ES_5m.csv")

def sessions(B):
    """RTH days: date -> (idx of 09:30..15:55 bars)."""
    out = {}
    for i, (d, m) in enumerate(zip(B["date"], B["sm"])):
        if 570 <= m < 960: out.setdefault(d, []).append(i)
    return out
RN, RE = sessions(NQ), sessions(ES)
days = sorted(RN)
cl = {d: NQ["c"][RN[d][-1]] for d in days}
clE = {d: ES["c"][RE[d][-1]] for d in days if d in RE}
hi = {d: NQ["h"][RN[d]].max() for d in days}; lo = {d: NQ["l"][RN[d]].min() for d in days}
prev = {days[i]: days[i-1] for i in range(1, len(days))}
ma20 = {}
for i in range(20, len(days)): ma20[days[i]] = np.mean([cl[x] for x in days[i-20:i]])  # mean of the 20 PRIOR closes... trend uses prior close vs MA of 20 closes ending prior day
def trend_ma(d):
    p = prev.get(d)
    if p is None or days.index(p) < 20: return None
    i = days.index(p); return np.mean([cl[x] for x in days[i-19:i+1]])

tix = {t: i for i, t in enumerate(NQ["t"])}
def idx_at(et):  # last 5m bar index with time <= et
    return int(np.searchsorted(NQ["t"], et, side="right") - 1)
def open18(d):
    p = dt.datetime.combine(d, dt.time(18, 0), tzinfo=ET) - dt.timedelta(days=1)
    j = int(np.searchsorted(NQ["t"], int(p.timestamp()))); return j
def session_day(entry_t):
    x = pd.Timestamp(entry_t, unit="s", tz="UTC").tz_convert(ET)
    return (x + pd.Timedelta(hours=6)).date() if x.hour >= 18 else x.date()

_cache = {}
def bias(kind, d, entry_t):
    k = (kind, d, entry_t)
    if k in _cache: return _cache[k]
    r = 0; p = prev.get(d)
    try:
        if p is None: r = 0
        elif kind == "A":
            m = trend_ma(d); r = 0 if m is None else int(np.sign(cl[p] - m))
        elif kind == "B":
            j0, j1 = open18(d), idx_at(entry_t) 
            r = int(np.sign(NQ["c"][j1] - NQ["o"][j0])) if j1 > j0 else 0
        elif kind == "C":
            j0, j1 = open18(d), idx_at(entry_t)
            if j1 <= j0: r = 0
            else:
                hs = NQ["h"][j0:j1+1] > hi[p]; ls = NQ["l"][j0:j1+1] < lo[p]
                a, b = hs.argmax() if hs.any() else None, ls.argmax() if ls.any() else None
                r = 0 if (a is None) == (b is None) else (-1 if a is not None else 1)
                if a is not None and b is not None: r = 0
        elif kind == "D":
            if p in clE and prev.get(p) in clE:
                q = prev[p]; r = int(np.sign((cl[p]/cl[q]) - (clE[p]/clE[q])))
    except Exception: r = 0
    _cache[k] = r; return r

def load():
    L = []
    for t in J("research/lab/backtest_live.json")["trades"]: L.append(dict(s="LIT", day=t["day"], t=t["entry_t"], dir=1 if t["side"] == "LONG" else -1, pnl=t["pnl"]))
    for t in J("research/strats_refresh/lit.json")["trades"]: L.append(dict(s="LIT", day=t["day"], t=t["entry_t"], dir=1 if t["side"] == "LONG" else -1, pnl=t["pnl"]))
    a = J("research/anatomy/trades_atlas.json"); c = a["cols"]
    for r in a["rows"]: x = dict(zip(c, r)); L.append(dict(s="ATLAS", day=x["day"], t=x["entry_t"], dir=x["dir"], pnl=x["usd"]))
    for t in J("research/strats_refresh/atlas.json")["trades"]: L.append(dict(s="ATLAS", day=t["day"], t=t["entry_t"], dir=t["dir"], pnl=t["usd"]))
    b = J("research/runs/blitz_2026_backtest.json"); c = b["trade_cols"]
    for r in b["trades"]: x = dict(zip(c, r)); L.append(dict(s="BLITZ", day=x["day"], t=x["entry_t"], dir=x["dir"], pnl=x["pnl"]))
    rc = J("research/strats_refresh/blitz.json")["cols"]
    for r in J("research/strats_refresh/blitz.json")["trades"]: x = dict(zip(rc, r)); L.append(dict(s="BLITZ", day=x["day"], t=x["entry_t"], dir=x["dir"], pnl=x["pnl"]))
    seen = set(); out = []
    for x in sorted(L, key=lambda z: (z["s"], z["t"])):
        k = (x["s"], x["t"], x["dir"])
        if k in seen: continue
        seen.add(k); out.append(x)
    return out
TR = load()
for x in TR:
    d = session_day(x["t"])
    for k in "ABCD": x["b" + k] = bias(k, d, x["t"])
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-11-30"), "2021-25": ("2021-01-01", "2025-12-31"), "ALL": ("2000-01-01", "2030-01-01")}

def stats(T, a, z, strat):
    TT = [t for t in T if a <= t["day"] <= z and t["m"] != 0]
    ss = [d for d in days if a <= str(d) <= z]; nwk = max(len(ss) / 5, 1)
    p = np.array([t["pnl"] * t["m"] for t in TT] or [0.0]); gl = -p[p < 0].sum()
    eq = np.cumsum(p); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    byd = {}
    for t in TT: byd[t["day"]] = byd.get(t["day"], 0) + t["pnl"] * t["m"]
    dp = [byd.get(str(d), 0.0) for d in ss]; lows = [min(v, 0.0) for v in dp]
    P = F = 0; plan = PLANS["builder_50k"]
    for i in range(0, max(len(dp) - 20, 1), 3):
        r = simulate_eval(dp[i:i+60], plan, lows[i:i+60])["result"]; P += r == "PASS"; F += r == "FAIL"
    return dict(n=len(TT), tpw=round(len(TT) / nwk, 2), pf=round(float(p[p > 0].sum() / gl), 2) if gl else None, net=round(float(p.sum())),
                per_month=round(float(p.sum()) / (len(ss) / 21), 1), dd=round(dd), pass_pct=round(100 * P / (P + F), 1) if P + F else None, fail_pct=round(100 * F / (P + F), 1) if P + F else None)

def delta_p(base, new, n=4000):
    d = np.array([(b["m"] and 0) or 0 for b in base], float)
    d = np.array([n_["pnl"] * (n_["m"] - 1) for n_ in new], float)
    if not len(d) or not d.any(): return 1.0
    obs = d.mean(); sf = np.array([(rng.choice([-1, 1], len(d)) * d).mean() for _ in range(n)])
    return float((sf >= obs).mean())

res = {"design": "research/biasfilter/DESIGN.md", "variants": []}
for s in ("LIT", "ATLAS", "BLITZ"):
    T0 = [dict(t, m=1.0) for t in TR if t["s"] == s]
    base = {k: stats(T0, *v, s) for k, v in SPANS.items()}
    res[s + "_base"] = base
    for k in "ABCD":
        for mode in ("skip", "size"):
            T = []
            for t in T0:
                w = t["b" + k] * t["dir"]  # +1 with, -1 counter, 0 neutral
                m = 1.0 if w >= 0 else (0.0 if mode == "skip" else 0.5)
                if mode == "size" and w > 0: m = 1.5
                T.append(dict(t, m=m))
            st = {kk: stats(T, *v, s) for kk, v in SPANS.items()}
            p = delta_p(T0, T)
            ok = all(st[x]["net"] > base[x]["net"] for x in ("H1", "H2", "2021-25"))
            res["variants"].append(dict(s=s, bias=k, mode=mode, stats=st, p=p, beats_all_splits=ok, with_n=sum(1 for t in T0 if t["b"+k]*t["dir"] > 0), counter_n=sum(1 for t in T0 if t["b"+k]*t["dir"] < 0), neutral_n=sum(1 for t in T0 if t["b"+k] == 0)))
# Holm over 24
V = sorted(res["variants"], key=lambda v: v["p"]); m = len(V); run = 0
for i, v in enumerate(V):
    run = max(run, min(1.0, (m - i) * v["p"])); v["p_holm"] = round(run, 3)
for v in res["variants"]: v["card"] = bool(v["beats_all_splits"] and v["p_holm"] < 0.05 and (v["s"] != "LIT" or 2 <= v["stats"]["2026" if False else "H1"]["tpw"] <= 4))
res["cards"] = [(v["s"], v["bias"], v["mode"]) for v in res["variants"] if v["card"]]
json.dump(res, open(os.path.join(ROOT, "research/biasfilter/results.json"), "w"), indent=1, default=float)
print(len(TR), {s: sum(1 for t in TR if t["s"] == s) for s in ("LIT", "ATLAS", "BLITZ")})
for s in ("LIT", "ATLAS", "BLITZ"):
    b = res[s + "_base"]; print(s, "BASE", {k: (b[k]["net"], b[k]["pf"], b[k]["tpw"]) for k in b})
for v in res["variants"]:
    S = v["stats"]; b = res[v["s"] + "_base"]
    print(v["s"], v["bias"], v["mode"], "dNet H1/H2/2125/ALL", *[S[x]["net"] - b[x]["net"] for x in ("H1", "H2", "2021-25", "ALL")], "p", round(v["p"], 3), "holm", v["p_holm"], "w/c/n", v["with_n"], v["counter_n"], v["neutral_n"], "OK" if v["beats_all_splits"] else "")
