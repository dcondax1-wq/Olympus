import json, os, numpy as np, pandas as pd, datetime as dt
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "../../.."))
D = json.load(open(os.path.join(H, "lit_trades_to_1211.json")))
T = pd.DataFrame(D["trades"]); sess = D["sessions"]
T = T.sort_values("entry_t").reset_index(drop=True)
si = {d: i for i, d in enumerate(sess)}
T["si"] = T["day"].map(si)
def span(d):
    if d < "2026-01-01": return "2021-25"
    if d < "2026-07-01": return "H1"
    if d < "2026-10-17": return "JulOct"
    return "slump"
T["span"] = T["day"].map(span)
out = {}
# ---- per-span summary
def summ(x, weeks):
    g = x.pnl[x.pnl > 0].sum(); l = -x.pnl[x.pnl < 0].sum(); eq = x.pnl.cumsum(); dd = (eq - eq.cummax()).min()
    return dict(n=len(x), tpw=round(len(x) / weeks, 2), pf=round(g / l, 2) if l else None, net=round(x.pnl.sum()), avg_r=round(x.r.mean(), 3),
                win=round(100 * (x.r > 0.1).mean(), 1), dd=round(dd) if len(x) else 0)
nsess = pd.Series(sess).map(span).value_counts()
out["summary"] = {s: summ(T[T.span == s], nsess[s] / 5) for s in ["2021-25", "H1", "JulOct", "slump"]}
# ---- rolling 40-session R/week ending at each session
r_by_s = np.zeros(len(sess)); np.add.at(r_by_s, T.si.values, T.r.values)
c = np.concatenate([[0], np.cumsum(r_by_s)])
rw = pd.Series([(c[i + 1] - c[i + 1 - 40]) / 8 if i >= 39 else np.nan for i in range(len(sess))], index=sess)
now40 = rw.iloc[-1]
def pr(series, v): s = series.dropna(); return round(100 * (s <= v).mean(), 1), len(s)
spans_s = pd.Series(sess, index=sess).map(span)
out["r_week40_now"] = round(now40, 2)
out["r_week40_rank_pct"] = {s: pr(rw[spans_s == s], now40) for s in ["2021-25", "H1", "JulOct"]}
out["r_week40_dist"] = {s: {q: round(rw[spans_s == s].dropna().quantile(q / 100), 2) for q in (5, 10, 25, 50, 75, 90)} for s in ["2021-25", "H1", "JulOct"]}
# ---- last-10-trade R sum
r10 = T.r.rolling(10).sum(); now10 = r10.iloc[-1]
out["r10_now"] = round(now10, 2)
out["r10_rank_pct"] = {s: pr(r10[T.span == s], now10) for s in ["2021-25", "H1", "JulOct"]}
# count of 2021-25 10-trade windows <= now (distinct episodes)
w = (r10 <= now10) & (T.span == "2021-25"); ep = int((w & ~w.shift(1, fill_value=False)).sum())
out["r10_episodes_2021_25"] = ep
# ---- drawdown in R from peak
eqr = T.r.cumsum(); ddr = eqr - eqr.cummax(); out["ddR_now"] = round(ddr.iloc[-1], 2)
for s in ["2021-25", "H1", "JulOct"]:
    x = T[T.span == s].r.cumsum(); out.setdefault("max_ddR", {})[s] = round((x - x.cummax()).min(), 2)
# ---- bootstrap
rng = np.random.default_rng(7)
for s in ["H1", "JulOct", "2021-25"]:
    pool = T[T.span == s].r.values
    sims = rng.choice(pool, size=(200000, 10)).sum(1)
    out.setdefault("boot_p10_le_now", {})[s] = round(100 * (sims <= now10).mean(), 2)
    # chance of seeing such a 10-run somewhere in a 10-trade-or-longer forward stretch of 37 trades (H2 count since Jul 1)
    seq = rng.choice(pool, size=(20000, 37)); cs = np.cumsum(seq, 1); r10s = cs[:, 9:] - np.concatenate([np.zeros((20000, 1)), cs[:, :-10]], 1)
    out.setdefault("boot_any10_in_37", {})[s] = round(100 * (r10s.min(1) <= now10).mean(), 1)
# ---- slump trades table + features
vix = pd.read_csv(os.path.join(ROOT, "data/VIX_1d.csv")); vix["d"] = pd.to_datetime(vix.iloc[:, 0], unit="s" if vix.iloc[:, 0].dtype != object else None).dt.strftime("%Y-%m-%d") if vix.iloc[:, 0].dtype != object else vix.iloc[:, 0].str[:10]
vix = vix.set_index("d")["close"]
n1 = pd.read_csv(os.path.join(ROOT, "data/NQ_1d.csv")); n1["d"] = pd.to_datetime(n1["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
n1 = n1.drop_duplicates("d", keep="last").set_index("d")
tr = pd.concat([n1.high - n1.low, (n1.high - n1.close.shift()).abs(), (n1.low - n1.close.shift()).abs()], axis=1).max(1)
atr14 = tr.rolling(14).mean().shift(1); sma20 = n1.close.rolling(20).mean().shift(1); prevc = n1.close.shift(1)
def prior(series, d):
    s = series[series.index < d]; return float(s.iloc[-1]) if len(s) else np.nan
rows = []
for _, t in T.iterrows():
    d = t.day
    tr_up = prior(prevc, d) > prior(sma20, d)
    rows.append(dict(vix=prior(vix, d), stop_atr=t.risk_pts / prior(atr14, d), atr=prior(atr14, d) / prior(prevc, d) * 100,
                     hour=dt.datetime.fromtimestamp(t.entry_t, dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=-5))).hour,
                     with_trend=int((t.dir == 1) == tr_up)))
F = pd.concat([T, pd.DataFrame(rows)], axis=1)
F["win"] = F.r > 0.1
grp = {"H1 all": F[F.span == "H1"], "H1 winners": F[(F.span == "H1") & F.win], "H1 losers": F[(F.span == "H1") & ~F.win],
       "JulOct all": F[F.span == "JulOct"], "slump all": F[F.span == "slump"], "2021-25 all": F[F.span == "2021-25"]}
feat = {}
for k, x in grp.items():
    feat[k] = dict(n=len(x), vix=round(x.vix.median(), 1), stop_pts=round(x.risk_pts.median(), 1), stop_atr=round(x.stop_atr.median(), 3),
                   atr_pct=round(x.atr.median(), 2), with_trend=round(100 * x.with_trend.mean()), long=round(100 * (x.dir == 1).mean()),
                   before_0930=round(100 * (x.hour < 9).mean()), mfe_med=round(x.mfe.median(), 2), mfe_ge1=round(100 * (x.mfe >= 1).mean()),
                   trig_1m=round(100 * (x.trigger == "LIT-1m").mean()), exits=x.exit.value_counts().to_dict())
out["features"] = feat
out["slump_trades"] = F[F.span == "slump"][["day", "dir", "trigger", "exit", "r", "pnl", "risk_pts", "mfe", "mae", "vix", "stop_atr", "hour", "with_trend"]].round(3).to_dict("records")
# ---- market context per span: VIX, daily ATR %
for s, (a, b) in {"H1": ("2026-01-01", "2026-06-30"), "JulOct": ("2026-07-01", "2026-10-16"), "slump": ("2026-10-17", "2026-12-11")}.items():
    v = vix[(vix.index >= a) & (vix.index <= b)]; at = (atr14 / prevc * 100)[(atr14.index >= a) & (atr14.index <= b)]
    out.setdefault("market", {})[s] = dict(vix_med=round(v.median(), 1), atr_pct_med=round(at.median(), 2), sessions=int(nsess.get(s, 0)) if s != "slump" else int(nsess["slump"]),
                                          trades_per_week=out["summary"][s]["tpw"])
# ---- pre-registered pause rules
def run_rule(kind):
    pn = T.pnl.values.copy(); r = T.r.values; mult = np.ones(len(T))
    for i in range(len(T)):
        si_ = T.si.iloc[i]
        if kind in ("P1", "P2"):
            # last 40 sessions before this trade's day
            lo = si_ - 40
            if lo >= 0:
                rr = r[(T.si.values >= lo) & (T.si.values < si_)].sum() / 8
                if rr <= 0: mult[i] = 0.0 if kind == "P1" else 0.5
        elif kind == "P3":
            if i >= 10 and r[i - 10:i].sum() <= -4.19: mult[i] = 0.0
    return mult
res = {}
for kind in ("BASE", "P1", "P2", "P3"):
    m = np.ones(len(T)) if kind == "BASE" else run_rule(kind)
    X = T.assign(pnl=T.pnl * m)
    for s, sel in {"H1": T.span == "H1", "JulDec": T.span.isin(["JulOct", "slump"]), "2021-25": T.span == "2021-25", "slump": T.span == "slump"}.items():
        x = X[sel]; taken = (m[sel.values] > 0).sum()
        wk = (nsess["H1"] if s == "H1" else nsess["JulOct"] + nsess["slump"] if s == "JulDec" else nsess[s]) / 5
        eq = x.pnl.cumsum(); g = x.pnl[x.pnl > 0].sum(); l = -x.pnl[x.pnl < 0].sum()
        res.setdefault(kind, {})[s] = dict(taken=int(taken), tpw=round(taken / wk, 2), net=round(x.pnl.sum()), pf=round(g / l, 2) if l else None,
                                           usd_month=round(x.pnl.sum() / (wk / 4.33)), dd=round((eq - eq.cummax()).min()), sat_out_net=round(T.pnl[sel][m[sel.values] < 1].sum() if (m[sel.values] < 1).any() else 0))
out["rules"] = res
json.dump(out, open(os.path.join(H, "results.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items() if k not in ("slump_trades",)}, indent=1, default=str))
print(pd.DataFrame(out["slump_trades"]).to_string())
