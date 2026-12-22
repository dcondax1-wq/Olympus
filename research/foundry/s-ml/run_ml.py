"""s-ml (Strategy Foundry wave 2): walk-forward ML done honestly, exactly as PREREG.md (commit 0b7d6ca3). Paper research only.

    python -X utf8 research/foundry/s-ml/run_ml.py            # everything (ML1-4 + neighbours + ES + placebos, ML5 meta)
    python -X utf8 research/foundry/s-ml/run_ml.py --quick    # 30 placebo draws (smoke)
    python -X utf8 research/foundry/s-ml/run_ml.py ML5        # one model id

Writes results.json (foundry schema), results.md, trades_<id>_NQ.csv / _ES.csv, oos_<id>.csv.gz, run.log lines on stdout.
The ES-NQ spread feature switches itself on when ES history covers 2021-10 (data/ltf/ESNT_1m.csv), as PREREG says.
"""
from __future__ import annotations

import json
import os
import sys
import warnings

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

warnings.filterwarnings("ignore")
RISK = 250.0
FLAT = 955
EMB = 5
THETAS = [0.0, 0.025, 0.05, 0.075, 0.10]
QS = [0, 10, 20, 30, 40]
N_VARIANTS = 15
N_PLACEBO = 30 if "--quick" in sys.argv else 200
MIN_DAYS = 252
DAILY_F = ["r1", "r5", "r20", "on", "onrng", "rng1", "clv1", "vol", "logvix", "dvix", "vxnvix", "gexz", "dix", "ddix",
           "dow0", "dow1", "dow2", "dow3", "dow4"]
HOUR_F = ["h30", "h60", "hopen", "hpos", "hrng", "htod"]


def es_full():
    return bool(H.full_1m_path("ES")) or pd.Timestamp(H.load_bars("ES", "5m")["day"].min()) <= pd.Timestamp("2021-10-20")


# ================================================================================================ features
def ctx():
    vix = H.context_1d("VIX")["close"].rename("vix")
    vxn = H.context_1d("VXN")["close"].rename("vxn")
    g = H.context_1d("GEX")[["gex", "dix"]]
    c = pd.concat([vix, vxn, g], axis=1).sort_index()
    c.index = pd.DatetimeIndex(c.index).tz_localize(None).normalize()
    c["gexz"] = (c["gex"] - c["gex"].rolling(252, min_periods=60).mean().shift(1)) / c["gex"].rolling(252, min_periods=60).std().shift(1)
    c["ddix"] = c["dix"] - c["dix"].rolling(5, min_periods=3).mean()
    c["dvix"] = c["vix"] / c["vix"].shift(1) - 1
    c["vxnvix"] = c["vxn"] - c["vix"]
    c["logvix"] = np.log(c["vix"])
    return c


def daytab(sym):
    b = H.load_bars(sym, "5m")
    r = b[b.rth & (b["mod"] < FLAT + 5)]
    g = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
                             t0=("t", "first"), m0=("mod", "first"))
    g = g[g["m0"] == 570]                                 # a real 09:30 open bar
    e = b[(~b.rth) & (b["mod"] >= 18 * 60) | (~b.rth) & (b["mod"] < 570)].groupby("day").agg(eh=("high", "max"), el=("low", "min"))
    g = g.join(e)
    return g


def daily_features(sym, C):
    g = daytab(sym).copy()
    lr = np.log(g["c"] / g["o"])
    g["sig"] = lr.ewm(span=100, min_periods=20).std().shift(1)
    g["atr"] = (g["h"] - g["l"]).rolling(14).mean().shift(1)
    g["r1"] = lr.shift(1) / g["sig"]
    cc = g["c"]
    g["r5"] = (cc.shift(1) / cc.shift(6) - 1) / (g["sig"] * np.sqrt(5))
    g["r20"] = (cc.shift(1) / cc.shift(21) - 1) / (g["sig"] * np.sqrt(20))
    g["on"] = (g["o"] / cc.shift(1) - 1) / g["sig"]
    g["onrng"] = (g["eh"] - g["el"]) / g["atr"]
    g["rng1"] = (g["h"] - g["l"]).shift(1) / g["atr"]
    g["clv1"] = ((g["c"] - g["l"]) / (g["h"] - g["l"])).shift(1)
    g["vol"] = g["sig"]
    # context: value of the last published day BEFORE D
    cx = C.copy()
    cx.index = cx.index + pd.Timedelta(days=0)
    prev = cx.reindex(cx.index.union(g.index)).ffill().shift(1).reindex(g.index)   # strictly before D
    for k in ("logvix", "dvix", "vxnvix", "gexz", "dix", "ddix"):
        g[k] = prev[k]
    dw = pd.DatetimeIndex(g.index).dayofweek
    for i in range(5):
        g[f"dow{i}"] = (dw == i).astype(float)
    if es_full():
        g["esnq1"] = np.nan                                 # filled by attach_esnq
    return g


def attach_esnq(gn, ge):
    lr_n = np.log(gn["c"] / gn["o"])
    lr_e = np.log(ge["c"] / ge["o"]).reindex(gn.index)
    gn["esnq1"] = (lr_e - lr_n).shift(1)
    return gn


def hourly_features(sym, g):
    b = H.load_bars(sym, "5m")
    rth = b[b.rth & (b["mod"] < FLAT + 5)]
    rows = []
    for day, d in rth.groupby("day"):
        if day not in g.index or d["mod"].iloc[0] != 570:
            continue
        mods = d["mod"].to_numpy()
        O, Hh, L, T = d["open"].to_numpy(), d["high"].to_numpy(), d["low"].to_numpy(), d["t"].to_numpy()
        pos = {m: i for i, m in enumerate(mods)}
        for hh in range(10, 16):
            m = hh * 60
            if m not in pos or (m - 30) not in pos or (m - 60) not in pos:
                continue
            i = pos[m]
            px = O[i]
            hi, lo = Hh[:i].max(), L[:i].min()
            exit_mod = min(m + 60, FLAT)
            rows.append({"day": day, "time": int(T[i]), "exit_time": int(T[0] + (exit_mod - 570) * 60), "px": px,
                         "lr60": np.log(px / O[pos[m - 60]]), "h30r": px / O[pos[m - 30]] - 1, "hopenr": px / O[0] - 1,
                         "hpos": (px - lo) / (hi - lo) if hi > lo else 0.5, "hrng_pts": hi - lo, "htod": (m - 570) / 390})
    h = pd.DataFrame(rows)
    h["sig_h"] = h["lr60"].ewm(span=100, min_periods=20).std().shift(1)
    h["h30"] = h["h30r"] / h["sig_h"]
    h["h60"] = h["lr60"] / h["sig_h"]
    gg = g.reindex(h["day"].values)
    h["hopen"] = h["hopenr"] / gg["sig"].to_numpy()
    h["hrng"] = h["hrng_pts"] / gg["atr"].to_numpy()
    for k in DAILY_F + (["esnq1"] if "esnq1" in g else []):
        h[k] = gg[k].to_numpy()
    return h


# ================================================================================================ events + both-side sims
def sim_both(ev, sym):
    """ev: time, W (barrier points), optional exit_time. Returns ev + usd250_L / usd250_S / y (long points > 0)."""
    out = ev.copy()
    for side, tag in ((1, "L"), (-1, "S")):
        s = pd.DataFrame({"time": ev["time"].astype(np.int64), "side": side, "stop_pts": ev["W"], "target_pts": ev["W"]})
        if "exit_time" in ev:
            s["exit_time"] = ev["exit_time"].astype(np.int64)
        tr = H.simulate(s, sym, eod_mod=FLAT)
        tr = tr.drop_duplicates("entry_t").set_index("entry_t")
        u = tr["usd"] * RISK / (tr["risk_pts"] * H.pv_of(sym))
        out[f"usd_{tag}"] = out["time"].map(u)
        out[f"pts_{tag}"] = out["time"].map(tr["pts"])
    out["y"] = (out["pts_L"] > 0).astype(int)
    return out.dropna(subset=["usd_L", "usd_S"]).reset_index(drop=True)


def daily_events(sym, g):
    e = g.dropna(subset=["sig"]).copy()
    e = pd.DataFrame({"day": e.index, "time": e["t0"].to_numpy(np.int64), "W": (e["sig"] * e["o"]).to_numpy()}, index=e.index)
    e["W"] = (e["W"] / H.tick_of(sym)).round() * H.tick_of(sym)
    ev = sim_both(e.reset_index(drop=True), sym)
    feats = g.reindex(ev["day"].values)
    fcols = DAILY_F + (["esnq1"] if "esnq1" in g else [])
    for k in fcols:
        ev[k] = feats[k].to_numpy()
    return ev, fcols


def hourly_events(sym, g):
    h = hourly_features(sym, g).dropna(subset=["sig_h"])
    h["W"] = ((h["sig_h"] * h["px"]) / H.tick_of(sym)).round() * H.tick_of(sym)
    h = h[h["W"] > 0]
    ev = sim_both(h.reset_index(drop=True), sym)
    fcols = DAILY_F + (["esnq1"] if "esnq1" in g else []) + HOUR_F
    return ev, fcols


# ================================================================================================ models + walk-forward
def make_model(kind, p):
    if kind == "lr":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=p, max_iter=2000))
    if kind == "gb":
        return HistGradientBoostingClassifier(max_depth=p, max_iter=100, learning_rate=0.05, min_samples_leaf=30,
                                              l2_regularization=1.0, random_state=0)
    return HistGradientBoostingRegressor(max_depth=p, max_iter=100, learning_rate=0.05, min_samples_leaf=30,
                                         l2_regularization=1.0, random_state=0)


def _fit_pred(kind, p, Xtr, ytr, Xte):
    if len(np.unique(ytr)) < 2 and kind != "gbr":
        return np.full(len(Xte), 0.5)
    m = make_model(kind, p).fit(Xtr, ytr)
    return m.predict(Xte) if kind == "gbr" else m.predict_proba(Xte)[:, 1]


def inner_oof(kind, p, X, y, dix):
    """purged contiguous 5-fold on the training set (5-trading-day embargo each side): out-of-fold predictions."""
    n = len(X)
    oof = np.full(n, np.nan)
    ud = np.unique(dix)
    blocks = np.array_split(ud, 5)
    for b in blocks:
        lo, hi = b.min(), b.max()
        te = (dix >= lo) & (dix <= hi)
        trm = (dix < lo - EMB) | (dix > hi + EMB)
        if trm.sum() < 50 or te.sum() == 0:
            continue
        oof[te] = _fit_pred(kind, p, X[trm], y[trm], X[te])
    return oof


def pick_theta(p, uL, uS):
    ok = ~np.isnan(p)
    best, bt = None, -np.inf
    for th in THETAS:
        take = ok & (np.abs(p - 0.5) >= th) & (p != 0.5)
        if take.sum() < 20:
            continue
        tot = np.where(p[take] > 0.5, uL[take], uS[take]).sum()
        if tot > bt:
            best, bt = th, tot
    return (best if bt > 0 else None), bt


def walk_forward(ev, fcols, kind, p, es_ev=None):
    """monthly expanding purged walk-forward. Returns OOS rows (NQ) with p, theta, side, take; and ES rows if es_ev given."""
    days = pd.Index(sorted(set(H.load_bars("NQ", "5m")["day"])))
    dpos = {d: i for i, d in enumerate(days)}
    ev = ev.copy()
    ev["dix"] = ev["day"].map(dpos).astype(int)
    ev["mon"] = pd.to_datetime(ev["day"]).dt.to_period("M")
    X, y, dix = ev[fcols].to_numpy(float), ev["y"].to_numpy(int), ev["dix"].to_numpy()
    uL, uS = ev["usd_L"].to_numpy(float), ev["usd_S"].to_numpy(float)
    if es_ev is not None:
        es_ev = es_ev.copy()
        es_ev["mon"] = pd.to_datetime(es_ev["day"]).dt.to_period("M")
    out, out_es, log = [], [], []
    for mon in sorted(ev["mon"].unique()):
        te = (ev["mon"] == mon).to_numpy()
        first = dix[te].min()
        trm = dix <= first - EMB - 1
        if len(np.unique(dix[trm])) < MIN_DAYS:
            continue
        oof = inner_oof(kind, p, X[trm], y[trm], dix[trm])
        th, itot = pick_theta(oof, uL[trm], uS[trm])
        pr = _fit_pred(kind, p, X[trm], y[trm], X[te])
        r = ev.loc[te, ["day", "time"] + (["exit_time"] if "exit_time" in ev else []) + ["W", "y", "usd_L", "usd_S"]].copy()
        r["p"], r["theta"] = pr, (np.nan if th is None else th)
        r["take"] = (th is not None) & (np.abs(pr - 0.5) >= (th or 0)) & (pr != 0.5)
        r["side"] = np.where(pr > 0.5, 1, -1)
        out.append(r)
        log.append({"month": str(mon), "theta": th, "inner_usd": round(float(itot), 0), "n_train": int(trm.sum())})
        if es_ev is not None:
            et = (es_ev["mon"] == mon).to_numpy()
            if et.any():
                pe = _fit_pred(kind, p, X[trm], y[trm], es_ev.loc[et, fcols].to_numpy(float))
                re = es_ev.loc[et, ["day", "time"] + (["exit_time"] if "exit_time" in es_ev else []) + ["W", "y", "usd_L", "usd_S"]].copy()
                re["p"], re["theta"] = pe, (np.nan if th is None else th)
                re["take"] = (th is not None) & (np.abs(pe - 0.5) >= (th or 0)) & (pe != 0.5)
                re["side"] = np.where(pe > 0.5, 1, -1)
                out_es.append(re)
    oos = pd.concat(out, ignore_index=True)
    oes = pd.concat(out_es, ignore_index=True) if out_es else None
    return oos, oes, log


def to_sig(oos):
    t = oos[oos["take"]]
    s = pd.DataFrame({"time": t["time"].astype(np.int64).to_numpy(), "side": t["side"].astype(int).to_numpy(),
                      "stop_pts": t["W"].to_numpy(), "target_pts": t["W"].to_numpy()})
    if "exit_time" in t:
        s["exit_time"] = t["exit_time"].astype(np.int64).to_numpy()
    return s


def trades(sig, sym):
    tr = H.simulate(sig, sym, eod_mod=FLAT)
    if len(tr):
        tr["usd250"] = tr["usd"] * RISK / (tr["risk_pts"] * H.pv_of(sym))
    return tr


# ================================================================================================ scoring
def periods_from(start):
    P = list(H.PERIODS)
    a = max(pd.Timestamp(P[0][1]), pd.Timestamp(start))
    P[0] = (P[0][0], str(a.date()), P[0][2])
    return P


def period_rows(tr, P, sym="NQ", col="usd250"):
    if len(tr) == 0:
        return [{"name": n, "trades": 0, "per_week": 0.0, "pf": None, "net": 0.0, "usd_month": 0.0, "max_dd": 0.0, "win_pct": None}
                for n, _, _ in P], None
    st = H.stats(tr, col=col, periods=P, sym=sym)
    out = []
    for name, _, _ in P:
        r = st.loc[name]
        pf = float(r["PF"]) if pd.notna(r["PF"]) else None
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": None if pf is None or np.isinf(pf) else round(pf, 3),
                    "net": float(r["net$"]), "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": float(r["win%"]) if pd.notna(r["win%"]) else None})
    return out, st


def eval_odds(tr, target, max_loss, soft, start, col="usd250", horizon=None):
    """trend lane's rolling-start eval sim (EOD trailing floor locking at +$100, soft daily stop), $250 risk a trade, costs in;
    rolling starts only from the first OOS day."""
    if len(tr) == 0:
        return None, None
    days = [str(d.date()) for d in sorted(set(H.load_bars("NQ", "5m")["day"])) if pd.Timestamp(start) <= d <= pd.Timestamp(H.END)]
    t = tr.assign(d=pd.to_datetime(tr["day"]).dt.strftime("%Y-%m-%d"))
    by = {k: g.sort_values("entry_t")[col].to_numpy(float) for k, g in t.groupby("d")}
    res = []
    for s in range(len(days)):
        bal, hi, floor, out, n = 0.0, 0.0, -max_loss, None, 0
        for d in days[s:]:
            n += 1
            if horizon and n > horizon:
                out = "timeout"
                break
            dp = 0.0
            for u in by.get(d, ()):
                if np.isnan(u) or dp <= -soft:
                    continue
                bal += u
                dp += u
                if bal <= floor:
                    out = "fail"
                    break
            if out:
                break
            if bal >= target:
                out = "pass"
                break
            hi = max(hi, bal)
            floor = min(max(floor, hi - max_loss), 100.0)
        if out:
            res.append((out, n))
    if not res:
        return None, None
    p = [n for o, n in res if o == "pass"]
    return round(100 * len(p) / len(res), 1), (int(np.median(p)) if p else None)


def evals(tr, start, col="usd250"):
    p50, d50 = eval_odds(tr, 3000.0, 2000.0, 1000.0, start, col)
    p25, d25 = eval_odds(tr, 1500.0, 1000.0, 600.0, start, col)
    p50_40, _ = eval_odds(tr, 3000.0, 2000.0, 1000.0, start, col, horizon=40)
    p25_40, _ = eval_odds(tr, 1500.0, 1000.0, 600.0, start, col, horizon=40)
    return {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25, "p50k_40d": p50_40, "p25k_40d": p25_40}


def month_share(tr, col="usd250"):
    if len(tr) == 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))[col].sum()
    tot = float(m.sum())
    return round(float(m.max() / tot), 3) if tot > 0 else None


def tier(per, ps, pt, dsr, es_net, nb_nets, msh, per_all_pf):
    p_ok = all(p["net"] > 0 and (p["pf"] or 0) >= 1.15 and p["trades"] > 0 for p in per)
    strong = p_ok and ps < 0.05 and pt < 0.05 and (dsr or 0) >= 0.95 and es_net > 0 and all(x > 0 for x in nb_nets) and msh is not None and msh <= 0.4
    watch = all(p["net"] > 0 and p["trades"] > 0 for p in per) and per_all_pf[0] >= 1.10 and per_all_pf[1] >= 1.10 and min(ps, pt) < 0.10 \
        and all(x > 0 for x in nb_nets)
    why = []
    bad = [p["name"] for p in per if not (p["net"] > 0 and (p["pf"] or 0) >= 1.15)]
    if bad:
        why.append("periods fail: " + ", ".join(f"{p['name']} PF {p['pf']} net {p['net']:+.0f}" for p in per if p["name"] in bad))
    if ps >= 0.05:
        why.append(f"placebo side p {ps}")
    if pt >= 0.05:
        why.append(f"placebo time p {pt}")
    if (dsr or 0) < 0.95:
        why.append(f"DSR {dsr}")
    if es_net <= 0:
        why.append(f"ES Apr-Dec 2025 net {es_net:+.0f}")
    if not all(x > 0 for x in nb_nets):
        why.append("a neighbour loses 2021-25: " + " / ".join(f"{x:+.0f}" for x in nb_nets))
    if msh is None or msh > 0.4:
        why.append(f"month share {msh}")
    return ("STRONG" if strong else "WATCH" if watch else "FAIL"), "; ".join(why) or "passes every gauntlet line"


def combined_pf(tr, a, z, col="usd250"):
    if len(tr) == 0:
        return 0.0
    d = pd.to_datetime(tr["day"])
    x = tr.loc[(d >= a) & (d <= z), col].to_numpy(float)
    return H._pf(x) if len(x) else 0.0


# ================================================================================================ ML1-4
MODELS = [("ML1", "Daily direction, logistic (triple barrier 1 sigma, 09:30 -> 15:55)", "D", "lr", 0.1, [0.01, 1.0]),
          ("ML2", "Daily direction, gradient boosting (triple barrier 1 sigma, 09:30 -> 15:55)", "D", "gb", 3, [2, 4]),
          ("ML3", "Hourly direction 10:00-15:00, logistic (triple barrier 1 sigma, 60 min)", "H", "lr", 0.1, [0.01, 1.0]),
          ("ML4", "Hourly direction 10:00-15:00, gradient boosting (triple barrier 1 sigma, 60 min)", "H", "gb", 3, [2, 4])]
SRC = "Lopez de Prado, Advances in Financial Machine Learning (2018): triple barrier ptSl [1,1], EWMA vol span 100, purged K-fold + embargo, walk-forward"


def run_dir(spec, EV):
    sid, name, ek, kind, p, nbrs = spec
    ev, fcols, ev_es = EV[ek]
    print(f"== {sid} {name}  features={len(fcols)}  events={len(ev)}", flush=True)
    oos, oes, log = walk_forward(ev, fcols, kind, p, ev_es)
    oos.to_csv(os.path.join(HERE, f"oos_{sid}.csv.gz"), index=False)
    start = str(pd.Timestamp(oos["day"].min()).date())
    auc = round(float(roc_auc_score(oos["y"], oos["p"])), 4) if oos["y"].nunique() > 1 else None
    hit = round(float(((oos["p"] > 0.5) == (oos["y"] == 1)).mean()), 4)
    sig = to_sig(oos)
    tr = trades(sig, "NQ")
    tr.to_csv(os.path.join(HERE, f"trades_{sid}_NQ.csv"), index=False)
    P = periods_from(start)
    per, st = period_rows(tr, P)
    if len(sig):
        ps = H.placebo(sig, "NQ", N_PLACEBO, "direction", sim_kw={"eod_mod": FLAT})
        pt = H.placebo(sig, "NQ", N_PLACEBO, "time", sim_kw={"eod_mod": FLAT})
        ds = H.deflated_sharpe(H.daily(tr, col="usd250", start=start), N_VARIANTS)
    else:
        ps = pt = {"p": 1.0}
        ds = {"dsr": None}
    nb = []
    for q in nbrs:
        o2, _, _ = walk_forward(ev, fcols, kind, q, None)
        t2 = trades(to_sig(o2), "NQ")
        p2, _ = period_rows(t2, P)
        nb.append({"params": {"C" if kind == "lr" else "max_depth": q}, "net_2021_25": p2[0]["net"], "pf_2021_25": p2[0]["pf"], "periods": p2})
    es = {"net_2021_25": 0.0, "periods": [], "note": "ES 5m only from 2025-04-14: ES 2021-25 = Apr 14 - Dec 31 2025"}
    if oes is not None and len(oes):
        tes = trades(to_sig(oes), "ES")
        tes.to_csv(os.path.join(HERE, f"trades_{sid}_ES.csv"), index=False)
        pes, _ = period_rows(tes, H.PERIODS, sym="ES")
        es.update({"net_2021_25": pes[0]["net"], "periods": pes})
    msh = month_share(tr)
    ev_ = evals(tr, start)
    corr = H.corr_with_current(H.daily(tr, col="usd250", start=start)) if len(tr) else {}
    pf21 = combined_pf(tr, pd.Timestamp(start), pd.Timestamp("2025-12-31"))
    pf26 = combined_pf(tr, pd.Timestamp("2026-01-01"), pd.Timestamp(H.END))
    verdict, why = tier(per, ps["p"], pt["p"], ds.get("dsr"), es["net_2021_25"], [x["net_2021_25"] for x in nb], msh, (pf21, pf26))
    stand = sum(1 for x in log if x["theta"] is None)
    print(f"   AUC {auc} hit {hit}  trades {len(tr)}  stand-aside months {stand}/{len(log)}  verdict {verdict}: {why}", flush=True)
    return {"id": sid, "name": name, "source": SRC, "family": "s-ml", "data": "NQ 5m 2021-10..2026-12 (harness), VIX/VXN, GEX_1d (D-1)",
            "params": {"model": kind, ("C" if kind == "lr" else "max_depth"): p, "barrier_sigma": 1.0, "thetas": THETAS,
                       "embargo_days": EMB, "min_train_days": MIN_DAYS, "features": fcols},
            "neighbours": nb, "variants": 3, "periods": per, "es": es, "placebo_p_side": ps["p"], "placebo_p_time": pt["p"],
            "dsr": ds.get("dsr"), "dsr_detail": ds, "month_share_max": msh, "eval": ev_, "corr_live": corr,
            "oos_start": start, "oos_auc": auc, "oos_hit": hit, "pf_2021_25_all": round(pf21, 3), "pf_2026_all": round(pf26, 3),
            "months": len(log), "stand_aside_months": stand, "theta_log": log, "role": "strategy",
            "prop_note": "fits every MFFU account (intraday, flat 15:55)",
            "all": (st.loc["ALL"].to_dict() if st is not None else {}),
            "verdict": verdict, "why": why, "rerun": "python -X utf8 research/foundry/s-ml/run_ml.py"}


# ================================================================================================ ML5 meta-label ATLAS
def run_meta(C):
    sid, name = "ML5", "Meta-label live ATLAS signals (take / skip), boosting regressor on trade R"
    L = pd.read_csv(os.path.join(ROOT, "research", "wave1211", "ml-meta", "ledger_features.csv.gz"))
    a = L[L["strat"] == "ATLAS"].copy().sort_values("entry_t").reset_index(drop=True)
    first = list(a.columns).index("ema9_5m_side")
    feat = [c for c in a.columns[first:]] + ["risk_pts"]
    for m in ("EMA", "MD", "SR"):
        a[f"mem_{m}"] = (a["member"] == m).astype(float)
        feat.append(f"mem_{m}")
    a["dayts"] = pd.to_datetime(a["day"])
    cx = C.reindex(C.index.union(pd.DatetimeIndex(a["dayts"].unique()))).ffill().shift(1)
    for k in ("gexz", "dix", "ddix"):
        a[k] = cx[k].reindex(a["dayts"]).to_numpy()
        feat.append(k)
    days = pd.Index(sorted(set(H.load_bars("NQ", "5m")["day"])))
    dpos = {d: i for i, d in enumerate(days)}
    a["dix_"] = a["dayts"].map(dpos)
    a["xdix"] = pd.to_datetime(pd.to_datetime(a["exit_t"], unit="s", utc=True).dt.tz_convert(H.ET).dt.date).map(dpos).fillna(a["dix_"])
    a["mon"] = a["dayts"].dt.to_period("M")
    a["usd250"] = a["R"] * RISK
    X, R, dix, xd = a[feat].to_numpy(float), a["R"].to_numpy(float), a["dix_"].to_numpy(), a["xdix"].to_numpy()
    print(f"== {sid} {name}  trades={len(a)}  features={len(feat)}", flush=True)

    def wf(depth):
        rows = []
        for mon in sorted(a["mon"].unique()):
            te = (a["mon"] == mon).to_numpy()
            f0 = dix[te].min()
            trm = xd <= f0 - EMB - 1
            if trm.sum() < 150:
                continue
            oof = inner_oof("gbr", depth, X[trm], R[trm], dix[trm])
            ok = ~np.isnan(oof)
            bq, bt = 0, -np.inf
            for q in QS:
                cut = np.percentile(oof[ok], q) if q > 0 else -np.inf
                tot = R[trm][ok][oof[ok] >= cut].sum()
                if tot > bt:
                    bq, bt = q, tot
            cut = np.percentile(oof[ok], bq) if bq > 0 else -np.inf
            pr = _fit_pred("gbr", depth, X[trm], R[trm], X[te])
            r = a.loc[te, ["id", "day", "entry_t", "member", "R", "usd250"]].copy()
            r["pred"], r["q"], r["take"] = pr, bq, pr >= cut
            rows.append(r)
        return pd.concat(rows, ignore_index=True)

    oos = wf(3)
    oos.to_csv(os.path.join(HERE, f"oos_{sid}.csv.gz"), index=False)
    start = str(pd.Timestamp(oos["day"].min()).date())
    P = periods_from(start)
    P[-1] = (P[-1][0] + " (ATLAS ledger to Dec 2)", P[-1][1], "2026-12-02")
    allb = oos.assign(r=oos["R"])
    kept = allb[allb["take"]]
    per_f, st_f = period_rows(kept, P)
    per_u, _ = period_rows(allb, P)
    ic = round(float(pd.Series(oos["pred"]).corr(pd.Series(oos["R"]), method="spearman")), 4)
    # random-skip placebo: same skips per month
    rng = np.random.default_rng(7)
    act = float(kept["usd250"].sum())
    grp = [(g["usd250"].to_numpy(float), int((~g["take"]).sum())) for _, g in oos.groupby(pd.to_datetime(oos["day"]).dt.to_period("M"))]
    null = np.empty(2000)
    for i in range(2000):
        s = 0.0
        for u, k in grp:
            if k == 0:
                s += u.sum()
            else:
                keep = np.ones(len(u), bool)
                keep[rng.choice(len(u), k, replace=False)] = False
                s += u[keep].sum()
        null[i] = s
    p_skip = round(float((1 + (null >= act).sum()) / 2001), 4)
    nb = []
    for dpt in (2, 4):
        o2 = wf(dpt)
        k2 = o2[o2["take"]].assign(r=o2["R"])
        p2, _ = period_rows(k2, P)
        nb.append({"params": {"max_depth": dpt}, "net_total": round(float(k2["usd250"].sum()), 0),
                   "unfiltered_total": round(float(o2["usd250"].sum()), 0), "net_2021_25": p2[0]["net"], "periods": p2,
                   "skips": int((~o2["take"]).sum())})
    better = [f["net"] > u["net"] and (f["pf"] or 0) > (u["pf"] or 0) for f, u in zip(per_f, per_u)]
    tot_f, tot_u = float(kept["usd250"].sum()), float(allb["usd250"].sum())
    strong = all(better) and p_skip < 0.05
    watch = tot_f > tot_u and sum(f["net"] > u["net"] for f, u in zip(per_f, per_u)) >= 3 and p_skip < 0.10 and all(x["net_total"] > x["unfiltered_total"] for x in nb)
    verdict = "STRONG" if strong else "WATCH" if watch else "FAIL"
    why = (f"filter vs all ATLAS by period net: " + " / ".join(f"{f['net']:+.0f} vs {u['net']:+.0f}" for f, u in zip(per_f, per_u))
           + f"; total {tot_f:+.0f} vs {tot_u:+.0f}; random-skip p {p_skip}; IC {ic}; skips {int((~oos['take']).sum())} of {len(oos)}")
    kept_tr = kept.assign(day=pd.to_datetime(kept["day"]))
    ev_ = evals(kept_tr, start)
    ev_u = evals(allb, start)
    corr = H.corr_with_current(H.daily(kept_tr, col="usd250", start=start))
    print(f"   {verdict}: {why}", flush=True)
    return {"id": sid, "name": name, "source": "Lopez de Prado AFML ch. 3.6 meta-labeling; label = trade R in $ (not win/loss)",
            "family": "s-ml", "data": "ATLAS book atlas_fresh_fixed (research/wave1211/ml-meta ledger, 2022-01..2026-12-02) + GEX_1d (D-1)",
            "params": {"model": "gbr", "max_depth": 3, "qs": QS, "embargo_days": EMB, "min_train_trades": 150, "features": feat},
            "neighbours": nb, "variants": 3, "periods": per_f, "unfiltered_periods": per_u, "es": {"net_2021_25": None, "note": "filter on ATLAS (NQ) only"},
            "placebo_p_side": p_skip, "placebo_p_time": None, "placebo_note": "random-skip placebo (same skips per month, 2,000 draws)",
            "dsr": None, "month_share_max": month_share(kept_tr), "eval": ev_, "eval_unfiltered": ev_u, "corr_live": corr,
            "oos_start": start, "oos_ic": ic, "role": "filter", "prop_note": "fits every MFFU account (ATLAS is intraday)",
            "verdict": verdict, "why": why, "rerun": "python -X utf8 research/foundry/s-ml/run_ml.py ML5"}


# ================================================================================================ main
def main():
    only = [x for x in sys.argv[1:] if x.startswith("ML")]
    C = ctx()
    res = []
    if not only or any(x in only for x in ("ML1", "ML2", "ML3", "ML4")):
        gN = daily_features("NQ", C)
        gE = daily_features("ES", C)
        if "esnq1" in gN:
            gN = attach_esnq(gN, gE)
            gE["esnq1"] = -gN["esnq1"].reindex(gE.index)
            print("ES covers the span: esnq1 feature ON", flush=True)
        else:
            print("ES-NQ spread feature OFF (ES intraday only from 2025-04-14), as PREREG says", flush=True)
        EV = {}
        need = {s[2] for s in MODELS if not only or s[0] in only}
        if "D" in need:
            evn, fc = daily_events("NQ", gN)
            eve, _ = daily_events("ES", gE)
            EV["D"] = (evn, fc, eve)
        if "H" in need:
            evn, fc = hourly_events("NQ", gN)
            eve, _ = hourly_events("ES", gE)
            EV["H"] = (evn, fc, eve)
        for s in MODELS:
            if not only or s[0] in only:
                res.append(run_dir(s, EV))
    if not only or "ML5" in only:
        res.append(run_meta(C))
    fn = "results.json" if not only else f"results_{'_'.join(only)}.json"
    json.dump(res, open(os.path.join(HERE, fn), "w"), indent=1, default=str)
    print("wrote", fn)


if __name__ == "__main__":
    main()
