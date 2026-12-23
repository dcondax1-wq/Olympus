"""s-regime-fwd: adversarial red team of RG-MAIN (research/foundry/s-regime, PREREG 17e7c779). Rules NOT changed.
RESEARCH ONLY: never touches engine/, live_model*.json, server.py, sizing, arming; no orders.

    python -X utf8 research/foundry/s-regime-fwd/redteam.py        # -> redteam.json (+ printout), ~3 min

Imports s-regime's own regime.py (members, classifier, routing) and s-prop's own mffu_sim.py / run.py (payout sim): no copies.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FOUNDRY, rel))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


RG = _load("rt_regime", "s-regime/regime.py")
sys.path.insert(0, os.path.join(FOUNDRY, "s-prop"))
SP = _load("rt_sprop_run", "s-prop/run.py")
M = SP.M
RISK = 250.0
PER = H.PERIODS
SEED = 23


# ------------------------------------------------------------------------------------------------ trades with the stop size
def pts_of(mid, sym):
    """per-contract stop points for each member trade, in the same row order as RG.member_trades (for integer sizing)."""
    if mid in RG.FILES:
        lane, fnq, fes = RG.FILES[mid]
        f = fnq if sym == "NQ" else fes
        if f is None:
            return None
        t = pd.read_csv(os.path.join(FOUNDRY, lane, f))
        t = t[t["r"].notna()]
        t = t[pd.to_datetime(t["day"]) <= pd.Timestamp(H.END)]
        return t["risk_pts"].astype(float).to_numpy() if "risk_pts" in t else None
    return None


_orig_eq = RG.B.eq_risk
_PTS = {}


def _eq_keep(tr, sym, mid):
    out = _orig_eq(tr, sym, mid)
    if len(tr):
        keep = pd.to_datetime(tr["day"]) <= pd.Timestamp(H.END)
        _PTS[(mid, sym)] = tr.loc[keep.to_numpy(), "risk_pts"].astype(float).to_numpy()
    return out


RG.B.eq_risk = _eq_keep


def all_trades(sym, mem):
    out = []
    for m in mem:
        try:
            t = RG.member_trades(m, sym)
        except Exception:                          # same as regime.py: an ES run failing drops that member's ES only
            t = None
        if t is None or len(t) == 0:
            continue
        t = t.copy()
        p = pts_of(m, sym) if m in RG.FILES else _PTS.get((m, sym))
        t["pts"] = p if p is not None and len(p) == len(t) else np.nan
        out.append(t)
    a = pd.concat(out, ignore_index=True)
    return a


def fix_t(a):
    """BUG FOUND: s-regime's from_file turns entry_et into epoch with //10**9 on a microsecond-resolution datetime, so C6s/C7s/C8s
    entry_t / exit_t are epoch seconds / 1000. Sums are unaffected; trade ORDER (max DD, overlap, in-day order) is not."""
    a = a.copy()
    bad = a["entry_t"] < 10**9
    a.loc[bad, "entry_t"] *= 1000
    a.loc[bad, "exit_t"] *= 1000
    return a.sort_values("entry_t").reset_index(drop=True), sorted(a.loc[bad, "member"].unique())


# ------------------------------------------------------------------------------------------------ stats
def pf(x):
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 2) if l_ > 0 else None


def dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def per(t, col="usd"):
    rows = []
    for nm, a, b in PER:
        x = t[(t["day"] >= pd.Timestamp(a)) & (t["day"] <= pd.Timestamp(b))].sort_values("entry_t")[col].to_numpy(float)
        rows.append({"period": nm, "trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": round(dd(x), 0),
                     "win": round(100 * float((x > 0).mean()), 1) if len(x) else None})
    return rows


def nets(t, col="usd"):
    return [r["net"] for r in per(t, col)]


def overlap(t):
    ev = sorted([(x, 1) for x in t["entry_t"]] + [(x, -1) for x in t["exit_t"]], key=lambda z: (z[0], z[1]))
    cur = mx = 0
    for _, s in ev:
        cur += s
        mx = max(mx, cur)
    return mx


def daily(t, start="2021-10-18", end=H.END):
    return H.daily(t, sym="NQ", start=start, end=end)


# ------------------------------------------------------------------------------------------------ checks
def lookahead(ALL, fam, vnq, cls):
    """(a) GEX / VXN / day-table stamps; (b) lag every input one more session; (c) lag only trades entered before the RTH open
    (overnight entries where a D-1 evening GEX might not be out yet); (d) GEX sign-flip exposure to SqueezeMetrics revisions."""
    out = {}
    g = H.context_1d("GEX")["gex"].astype(float)
    v = H.context_1d("VXN")["close"].astype(float)
    days = cls.index
    # a stamp check: for every classified day the GEX / VXN row used is dated strictly before D
    gi = np.searchsorted(g.index.values, days.values.astype("datetime64[ns]"), side="left") - 1
    used = g.index.values[np.clip(gi, 0, None)]
    out["gex_row_before_D_every_day"] = bool((used < days.values.astype("datetime64[ns]")).all())
    vi = np.searchsorted(v.index.values, days.values.astype("datetime64[ns]"), side="left") - 1
    out["vxn_row_before_D_every_day"] = bool((v.index.values[np.clip(vi, 0, None)] < days.values.astype("datetime64[ns]")).all())
    gap = (days.values.astype("datetime64[D]") - used.astype("datetime64[D]")).astype(int)
    out["gex_age_days"] = {"median": float(np.median(gap)), "max": int(gap.max())}
    # entry clock of routed trades
    T = RG.route(ALL, fam, cls)
    et = pd.to_datetime(T["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    mod = et.dt.hour * 60 + et.dt.minute
    pre = (mod < 9 * 60 + 30) | (mod >= 18 * 60)
    eve = mod >= 18 * 60
    out["main_trades_entered_before_0930"] = int(pre.sum())
    out["main_trades_entered_18_to_24_prior_evening"] = int(eve.sum())
    out["main_pre0930_net_by_period"] = nets(T[pre.to_numpy()])
    out["main_pre0930_by_member"] = T[pre.to_numpy()].groupby("member").size().to_dict()
    # b: classify D with the class of D-1 (every input one session older)
    lag = cls.shift(1).fillna("A")
    out["lag_all_inputs_1_session"] = nets(RG.route(ALL, fam, lag))
    # c: trades entered before 09:30 ET use the lagged class, RTH entries keep the real class
    et_all = pd.to_datetime(ALL["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    mod_all = (et_all.dt.hour * 60 + et_all.dt.minute).to_numpy()
    pre_all = (mod_all < 570) | (mod_all >= 1080)
    want = ALL["member"].map(fam).map({"TREND": "T", "REVERSION": "R"}).to_numpy()
    c_now = ALL["day"].map(cls).fillna("A").to_numpy()
    c_lag = ALL["day"].map(lag).fillna("A").to_numpy()
    c_use = np.where(pre_all, c_lag, c_now)
    out["lag_only_pre0930_entries"] = nets(ALL[c_use == want])
    # d: GEX near zero (a revision could flip the gamma vote): days with |GEX| < 1e9 and how their class would move
    f = vnq.copy()
    gx = RG.ctx_before("GEX", "gex", f.index.to_series())[0]
    near = np.abs(gx) < 1e9
    flip = f.copy()
    flip.loc[near, "gamma"] = -flip.loc[near, "gamma"]
    flip["S"] = flip[["gamma", "compress", "slope", "stretch"]].sum(axis=1, min_count=4)
    cf = RG.classify(flip, "score2")
    out["gex_days_abs_below_1e9"] = int(np.nansum(near))
    out["gex_negative_days"] = int(np.nansum(gx < 0))
    out["gamma_flipped_on_near_zero_days"] = nets(RG.route(ALL, fam, cf))
    return out


def double_count(ALL, T):
    d = {}
    d["dup_member_entry"] = int(ALL.duplicated(["member", "entry_t"]).sum())
    d["dup_member_entry_exit_r"] = int(ALL.duplicated(["member", "entry_t", "exit_t", "r"]).sum())
    x = T.groupby(["entry_t"]).agg(n=("member", "size"), mem=("member", lambda s: "+".join(sorted(s)))).query("n > 1")
    d["main_same_entry_bar_pairs"] = int(len(x))
    d["main_same_entry_bar_members"] = x["mem"].value_counts().head(8).to_dict()
    # same day, both members trade: daily-P&L correlation of member pairs inside MAIN
    p = T.pivot_table(index="day", columns="member", values="usd", aggfunc="sum")
    both = {}
    cols = list(p.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            a, b = p[cols[i]], p[cols[j]]
            m = a.notna() & b.notna()
            if m.sum() >= 15:
                both[f"{cols[i]}~{cols[j]}"] = {"days_both": int(m.sum()), "corr": round(float(np.corrcoef(a[m], b[m])[0, 1]), 2)}
    d["pairs_corr_ge_0_5"] = {k: v for k, v in sorted(both.items(), key=lambda kv: -kv[1]["corr"]) if v["corr"] >= 0.5}
    d["max_open_at_once_fixed_times"] = overlap(T)
    day_n = T.groupby("day").size()
    d["max_trades_one_day"] = int(day_n.max())
    d["days_with_3plus_trades"] = int((day_n >= 3).sum())
    return d


def costs(T, sym="NQ"):
    """$250-risk sizing is continuous (r x $250). Real micros are whole numbers: q = floor(250 / (stop pts x $/pt)), min 1, max 20
    (25K) / 40 (50K). Re-price each trade at whole micros (cost per micro already inside r, so r x q x pts x $/pt is exact)."""
    pv = 2.0 if sym == "NQ" else 5.0
    t = T[T["pts"].notna()].copy()
    out = {"trades_with_stop_size": int(len(t)), "trades_without": int(T["pts"].isna().sum()),
           "without_by_member": T[T["pts"].isna()].groupby("member").size().to_dict()}
    for cap, nm in ((20, "25K_cap20"), (40, "50K_cap40")):
        q_raw = RISK / (t["pts"] * pv)
        q = np.clip(np.floor(q_raw), 1, cap)
        t["usd_int"] = t["r"] * q * t["pts"] * pv
        out[nm] = {"nets_int": nets(t, "usd_int"), "nets_cont_same_trades": nets(t),
                   "trades_needing_gt_cap": int((q_raw > cap).sum()), "trades_needing_lt_1": int((q_raw < 1).sum())}
    out["stop_pts_quantiles"] = {k: round(float(t["pts"].quantile(q)), 1) for k, q in (("p05", .05), ("p50", .5), ("p95", .95))}
    # cost double-check: one cheap member re-priced from its raw columns (WVB file: usd vs pts x qty x $2 - $1.90 x qty)
    w = pd.read_csv(os.path.join(FOUNDRY, "s-volbreak", "trades_WVB_NQ.csv"))
    gross = w["pts"] * w["qty"] * 2.0
    out["WVB_cost_per_micro_rt_median"] = round(float(((gross - w["usd"]) / w["qty"]).median()), 2)
    out["r_abs_max"] = round(float(T["r"].abs().max()), 2)
    out["r_below_minus_1_5"] = int((T["r"] < -1.5).sum())
    return out


def tails(T, fam, cls):
    """the biggest trades: tight-stop wins sized up by equal risk, and TREND-day stacking (many correlated trend members)."""
    o = {"top10_trades": T.nlargest(10, "usd")[["day", "member", "r", "usd", "pts"]].assign(day=lambda x: x["day"].astype(str))
         .round(2).to_dict("records")}
    for nm, a, b in PER:
        x = T[(T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))]
        o.setdefault("drop_top3_trades_each_period", []).append(
            {"period": nm, "net": round(float(x["usd"].sum()), 0), "top3": round(float(x["usd"].nlargest(3).sum()), 0),
             "net_without_top3": round(float(x["usd"].sum() - x["usd"].nlargest(3).sum()), 0)})
    ib = T[T["member"] == "auction-IBW"]
    o["IBW_stop_pts_median"] = round(float(ib["pts"].median()), 1)
    o["IBW_trades_r_ge_10"] = int((ib["r"] >= 10).sum())
    o["IBW_net_from_r_ge_10"] = round(float(ib.loc[ib["r"] >= 10, "usd"].sum()), 0)
    o["IBW_net_rest"] = round(float(ib.loc[ib["r"] < 10, "usd"].sum()), 0)
    td = T[T["day"].map(cls) == "T"]
    n = td.groupby("day").size()
    o["trend_days_traded"] = int(len(n))
    o["trend_day_trades_mean_max"] = [round(float(n.mean()), 1), int(n.max())]
    o["trend_day_net_total"] = round(float(td["usd"].sum()), 0)
    o["trend_day_net_by_day"] = {str(k.date()): round(float(v), 0) for k, v in td.groupby("day")["usd"].sum().items()}
    o["trend_day_risk_max_usd"] = int(n.max()) * RISK
    return o


def concentration(T, mem):
    c = {"drop_member": {}, "per_year": {}, "per_year_by_member": {}}
    for m in mem:
        c["drop_member"][m] = nets(T[T["member"] != m])
    dly = T.groupby("day")["usd"].sum()
    top5 = dly.nlargest(5)
    c["top5_days_all"] = {str(k.date()): round(float(v), 0) for k, v in top5.items()}
    c["drop_top5_days_all"] = nets(T[~T["day"].isin(top5.index)])
    c["drop_top5_days_each_period"] = []
    for nm, a, b in PER:
        x = T[(T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))]
        d5 = x.groupby("day")["usd"].sum().nlargest(5)
        c["drop_top5_days_each_period"].append({"period": nm, "net": round(float(x["usd"].sum()), 0),
                                                "top5_sum": round(float(d5.sum()), 0),
                                                "net_without_top5": round(float(x[~x["day"].isin(d5.index)]["usd"].sum()), 0)})
    # drop top member of each period (the "one member carries it" test)
    c["drop_top_member_each_period"] = []
    for nm, a, b in PER:
        x = T[(T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))]
        bm = x.groupby("member")["usd"].sum()
        top = bm.idxmax()
        c["drop_top_member_each_period"].append({"period": nm, "top": top, "top_net": round(float(bm.max()), 0),
                                                 "net_without": round(float(x[x["member"] != top]["usd"].sum()), 0)})
    y = T["day"].dt.year
    for yr in sorted(y.unique()):
        x = T[y == yr].sort_values("entry_t")["usd"].to_numpy(float)
        c["per_year"][int(yr)] = {"trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": round(dd(x), 0),
                                  "win": round(100 * float((x > 0).mean()), 1)}
        c["per_year_by_member"][int(yr)] = T[y == yr].groupby("member")["usd"].sum().round(0).to_dict()
    mon = T.groupby(T["day"].dt.to_period("M"))["usd"].sum()
    c["losing_months"] = int((mon < 0).sum())
    c["months"] = int(len(mon))
    c["worst_month"] = {str(mon.idxmin()): round(float(mon.min()), 0)}
    return c


def es_h1(ALL_ES, fam, ves):
    cls = RG.classify(ves, "score2")
    T = RG.route(ALL_ES, fam, cls)
    h = T[(T["day"] >= pd.Timestamp("2026-01-01")) & (T["day"] <= pd.Timestamp("2026-06-30"))]
    out = {"net": round(float(h["usd"].sum()), 0), "trades": int(len(h)), "pf": pf(h["usd"].to_numpy()),
           "by_member": h.groupby("member")["usd"].agg(["size", "sum"]).round(0).sort_values("sum").to_dict("index"),
           "by_family": h.groupby(h["member"].map(fam))["usd"].sum().round(0).to_dict(),
           "class_days_H1": cls[(cls.index >= "2026-01-01") & (cls.index <= "2026-06-30")].value_counts().to_dict()}
    dly = h.groupby("day")["usd"].sum()
    out["worst_days"] = {str(k.date()): round(float(v), 0) for k, v in dly.nsmallest(6).items()}
    out["worst_day_members"] = {str(k.date()): h[h["day"] == k].groupby("member")["usd"].sum().round(0).to_dict()
                                for k in dly.nsmallest(3).index}
    # same days on NQ: did the two markets agree on the class?
    out["es_by_month"] = h.groupby(h["day"].dt.to_period("M"))["usd"].sum().round(0).astype(float).rename(str).to_dict()
    out["members_es_vs_nq_note"] = "see by_member: ES runs exist only for members whose lane produced ES trades"
    out["members_with_es"] = sorted(set(ALL_ES["member"]))
    return out, T


def bootstrap(dly, horizon=63, n=20000, blocks=(5, 10, 20), seed=SEED):
    """stationary block bootstrap of the daily $ (zero days kept): odds the next `horizon` sessions sum < 0."""
    x = dly.to_numpy(float)
    rng = np.random.default_rng(seed)
    out = {}
    for B in blocks:
        N = len(x)
        tot = np.empty(n)
        for k in range(n):
            i = rng.integers(N)
            s = 0.0
            for _ in range(horizon):
                s += x[i]
                i = rng.integers(N) if rng.random() < 1.0 / B else (i + 1) % N
            tot[k] = s
        out[f"block{B}"] = {"p_net_below_0": round(float((tot < 0).mean()), 3), "median": round(float(np.median(tot)), 0),
                            "p05": round(float(np.percentile(tot, 5)), 0), "p95": round(float(np.percentile(tot, 95)), 0),
                            "p_below_minus_2000": round(float((tot < -2000).mean()), 3)}
    return out


def mffu(T, cal, paths=4000):
    """s-prop's own sim_cell (its sizing: $250 on 25K accounts, $500 on the 50K; P&L = r x risk; MAE = min(r, -0.5) as s-prop's
    default because the member files carry no MAE; sensitivity min(r, -1.0)). Pools: whole history and 2026 only."""
    rows = [{"day": str(r.day.date()), "entry_t": int(r.entry_t), "r": float(r.r), "mae_r": None, "pts": None,
             "exit_m": SP.et_min(r.exit_t)} for r in T.itertuples()]
    res = {}
    for pool, start in (("ALL_2021_26", None), ("RECENT_2026", "2026-01-01")):
        for mae in (-0.5, -1.0):
            _, r = SP.sim_cell(("RG-MAIN", rows, cal, start, paths, mae))
            res[f"{pool}_mae{abs(mae)}"] = r
    return res


def dd_committed(T, bad):
    """max DD per period in s-regime's committed trade order (the buggy entry_t puts C6s/C7s/C8s first)."""
    o = T["entry_t"].where(~T["member"].isin(bad), T["entry_t"] // 1000)
    out = []
    for _, a, b in PER:
        m = ((T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))).to_numpy()
        out.append(round(dd(T.loc[m, "usd"].to_numpy(float)[np.argsort(o[m].to_numpy(), kind="stable")]), 0))
    return out


def main():
    t0 = time.time()
    mem, _ = RG.pick()
    fam = {m: v["family"] for m, v in mem.items()}
    ALL, bad = fix_t(all_trades("NQ", mem))
    ALL_ES, _ = fix_t(all_trades("ES", mem))
    print(f"trades NQ {len(ALL)} ES {len(ALL_ES)}; entry_t bug members {bad} ({time.time() - t0:.0f}s)", flush=True)
    fnq = RG.features("NQ")
    th = RG.thresholds(fnq)
    vnq = RG.votes(fnq, th, "NQ")
    ves = RG.votes(RG.features("ES"), th, "ES")
    cls = RG.classify(vnq, "score2")
    T = RG.route(ALL, fam, cls)
    R = {"rerun": {"periods_fixed_order": per(T), "nets": nets(T), "trades": int(len(T)),
                   "max_dd_committed_order": dd_committed(T, bad),
                   "entry_t_bug_members": bad}}
    print("rerun", R["rerun"]["nets"], flush=True)
    R["lookahead"] = lookahead(ALL, fam, vnq, cls)
    print("lookahead", {k: R["lookahead"][k] for k in ("lag_all_inputs_1_session", "lag_only_pre0930_entries",
                                                       "gamma_flipped_on_near_zero_days")}, flush=True)
    R["seam"] = {"after_2026_10_16_net": round(float(T[T["day"] > pd.Timestamp("2026-10-16")]["usd"].sum()), 0),
                 "after_seam_by_member": T[T["day"] > pd.Timestamp("2026-10-16")].groupby("member")["usd"].sum().round(0).to_dict(),
                 "class_after_seam": cls[cls.index > "2026-10-16"].value_counts().to_dict(),
                 "NR_mean_before_after": [round(float(fnq.loc["2026-07-01":"2026-10-16", "NR"].mean()), 3),
                                          round(float(fnq.loc["2026-10-17":, "NR"].mean()), 3)],
                 "volume_member_after_seam": "s-volume-W5 (TREND) z-scores volume: MNQ volume is 5.5x NQ after the seam"}
    R["double_count"] = double_count(ALL, T)
    R["costs"] = costs(T)
    R["tails"] = tails(T, fam, cls)
    R["concentration"] = concentration(T, sorted(fam))
    print("per_year", {k: v["net"] for k, v in R["concentration"]["per_year"].items()}, flush=True)
    R["es_2026_h1"], _ = es_h1(ALL_ES, fam, ves)
    print("ES H1", R["es_2026_h1"]["net"], R["es_2026_h1"]["by_family"], flush=True)
    dall = daily(T)
    d26 = daily(T, start="2026-01-01")
    R["bootstrap_3mo"] = {"pool_2021_26": bootstrap(dall), "pool_2026": bootstrap(d26),
                          "pool_2021_26_without_IBW": bootstrap(daily(T[T["member"] != "auction-IBW"]))}
    print("boot", {k: v["block5"]["p_net_below_0"] for k, v in R["bootstrap_3mo"].items()}, f"({time.time() - t0:.0f}s)", flush=True)
    cal = SP.calendar()
    cal = [d for d in cal if d <= H.END]
    R["mffu"] = mffu(T, cal)
    for k, v in R["mffu"].items():
        print("mffu", k, {a: (x["p_first_payout"], x["days_to_first_payout_med"], x["p_blown_first"], x["owner_usd_month"])
                          for a, x in v.items()}, flush=True)
    R["asof"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    json.dump(R, open(os.path.join(HERE, "redteam.json"), "w"), indent=1, default=str)
    T.assign(day=T["day"].dt.date).to_csv(os.path.join(HERE, "main_trades_fixed.csv"), index=False)
    print(f"done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
