"""Lane of-filter: real tick order flow as a filter on LIT + ATLAS (DESIGN.md, frozen before the run). Paper research only."""
import datetime as dt
import gzip
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

S = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad"
REPO = S + "/research-night"
OF = S + "/ofv5/data/pc_days"
OUT = S + "/night-research/verify-of-filter"
sys.path.insert(0, REPO)
from engine.analytics import PLANS, simulate_eval  # noqa: E402

ET = ZoneInfo("America/New_York")
TICK = 0.25
J = lambda p: json.load(open(os.path.join(REPO, p)))
A0, A1, B1 = "2026-09-27", "2026-10-26", "2026-11-26"
USD = {"LIT": 500.0, "ATLAS": 250.0}

# ------------------------------------------------------------------ OF data
DAYS = sorted(d for d in os.listdir(OF) if d[:2] == "20")
_bars, _fp = {}, {}


def day_bars(d):
    if d not in _bars:
        p = f"{OF}/{d}/of/NQ_bars5m.csv.gz"
        if not os.path.exists(p):
            _bars[d] = None
            _fp[d] = None
        else:
            b = pd.read_csv(p)
            f = pd.read_csv(f"{OF}/{d}/of/NQ_fp5m.csv.gz")
            _bars[d], _fp[d] = b, f
    return _bars[d], _fp[d]


ALLB = []
for d in DAYS:
    b, f = day_bars(d)
    if b is None:
        continue
    b = b.copy()
    b["day"] = d
    b["row"] = np.arange(len(b))
    ALLB.append(b)
ALLB = pd.concat(ALLB, ignore_index=True).sort_values("t").reset_index(drop=True)
ALLB["delta"] = ALLB["buy"] - ALLB["sell"]
SESS = [d for d in DAYS if dt.date.fromisoformat(d).weekday() < 5]


def fp_of(row):
    f = _fp[row["day"]]
    g = f[f["bar"] == row["row"]]
    lo = row["l"]
    return {round(lo + k * TICK, 2): (int(bb), int(aa)) for k, bb, aa in zip(g["k"], g["b"], g["a"])}


def et_day(t):
    return dt.datetime.fromtimestamp(t, ET).date().isoformat()


# ------------------------------------------------------------------ trades
def load_trades():
    T = []
    lit = [t for t in J("research/lab/backtest_live.json")["trades"] if t["day"] >= A0] + J("research/strats_refresh/lit.json")["trades"]
    for t in lit:
        d = 1 if t["side"] == "LONG" else -1
        T.append(dict(s="LIT", day=t["day"], t=int(t["entry_t"]), dir=d, r=float(t["r"]), risk_pts=float(t["risk_pts"]),
                      ext=float(t["sweep_ext"]), member="LIT"))
    a = J("research/anatomy/trades_atlas.json")
    c = a["cols"]
    for r in a["rows"]:
        x = dict(zip(c, r))
        if x["day"] < A0:
            continue
        e = int(x["entry_t"])
        k = int(np.searchsorted(ALLB.t.values, e, side="right") - 1)
        ent = float(ALLB.o.values[k]) if k >= 0 and ALLB.t.values[k] == e else float(ALLB.c.values[k])
        stop = ent - x["dir"] * x["risk_pts"]
        T.append(dict(s="ATLAS", day=x["day"], t=e, dir=int(x["dir"]), r=float(x["r"]), risk_pts=float(x["risk_pts"]),
                      ext=stop + x["dir"] * TICK, member=x["member"], approx_stop=True))
    for x in J("research/strats_refresh/atlas.json")["trades"]:
        T.append(dict(s="ATLAS", day=x["day"], t=int(x["entry_t"]), dir=int(x["dir"]), r=float(x["r"]),
                      risk_pts=abs(x["entry"] - x["stop"]), ext=float(x["stop"]) + x["dir"] * TICK, member=x["member"]))
    return sorted(T, key=lambda z: z["t"])


# ------------------------------------------------------------------ features (completed bars strictly before entry)
def features(z):
    d, e = z["dir"], z["t"]
    done = ALLB[(ALLB.t + 300 <= e) & (ALLB.t >= e - 6 * 3600)]
    if len(done) < 13:
        return dict(ok=False)
    ext = z["ext"]
    if d == 1:
        m = done[done.l <= ext + 2 * TICK]
    else:
        m = done[done.h >= ext - 2 * TICK]
    matched = len(m) > 0
    if matched:
        sb = m.iloc[-1]
    else:
        w = done.iloc[-36:]
        sb = w.loc[w.l.idxmin()] if d == 1 else w.loc[w.h.idxmax()]
    si = sb.name
    px_err = float((sb.l if d == 1 else sb.h) - ext)
    fp = fp_of(sb)
    bx = sb.l if d == 1 else sb.h
    zone = {p: v for p, v in fp.items() if abs(p - bx) <= 8 * TICK + 1e-9}
    vz = sum(b + a for b, a in zone.values())
    dz = sum(a - b for b, a in zone.values())
    absorbed = bool(vz > 0 and dz * d < 0 and abs(dz) >= 0.20 * vz)
    after = ALLB.loc[si:done.index[-1]]
    blk = float(after.bth.fillna(0).sum())
    leg = ALLB.loc[si + 1:done.index[-1]] if si < done.index[-1] else ALLB.iloc[0:0]
    leg_delta = float(leg.delta.sum()) if len(leg) else 0.0
    w12 = ALLB.loc[si - 11:si]
    cvd = w12.delta.cumsum().values
    if d == 1:
        new_ext = sb.l <= w12.l.min()
        div = bool(new_ext and len(cvd) == 12 and cvd[-1] > cvd[:-1].min())
    else:
        new_ext = sb.h >= w12.h.max()
        div = bool(new_ext and len(cvd) == 12 and cvd[-1] < cvd[:-1].max())
    # stacked imbalance in sweep direction inside the zone
    ps = sorted(zone)
    run = best = 0
    for p in ps:
        b, a = fp.get(p, (0, 0))
        if d == 1:
            a_up = fp.get(round(p + TICK, 2), (0, 0))[1]
            imb = b >= 5 and b >= 3 * a_up
        else:
            b_dn = fp.get(round(p - TICK, 2), (0, 0))[0]
            imb = a >= 5 and a >= 3 * b_dn
        run = run + 1 if imb else 0
        best = max(best, run)
    return dict(ok=True, matched=matched, px_err=round(px_err, 2), sweep_bar_t=int(sb.t), bars_to_entry=int(done.index[-1] - si),
                vz=int(vz), dz=int(dz), absorbed=absorbed, blk=blk, leg_delta=leg_delta, div=div, stack=int(best),
                sweep_delta=int(sb.delta))


def mult(name, z):
    f, d = z["f"], z["dir"]
    if not f["ok"]:
        return 1.0
    if name == "F1_absorb_skip":
        return 1.0 if f["absorbed"] else 0.0
    if name == "F2_blocks_against_skip":
        return 0.0 if f["blk"] * d < 0 else 1.0
    if name == "F3_absorb_x1.5":
        return 1.5 if f["absorbed"] else 1.0
    if name == "F4_leg_delta_skip":
        return 0.0 if f["leg_delta"] * d < 0 else 1.0
    if name == "F5_cvd_div_keep":
        return 1.0 if f["div"] else 0.0
    if name == "F6_stack_against_skip":
        return 0.0 if f["stack"] >= 3 else 1.0
    raise KeyError(name)


NAMES = ["F1_absorb_skip", "F2_blocks_against_skip", "F3_absorb_x1.5", "F4_leg_delta_skip", "F5_cvd_div_keep", "F6_stack_against_skip"]


def span_sess(a, b):
    return [d for d in SESS if a <= d <= b]


def stats(T, ms, a, b, extra_tick=False):
    idx = [i for i, z in enumerate(T) if a <= z["day"] <= b]
    ss = span_sess(a, b)
    p = []
    for i in idx:
        z = T[i]
        r = z["r"] - (0.5 / z["risk_pts"] if extra_tick else 0.0)
        p.append(r * USD[z["s"]] * ms[i])
    p = np.array(p, float)
    kept = int(sum(1 for i in idx if ms[i] > 0))
    gl = -p[p < 0].sum()
    eq = np.cumsum(p) if len(p) else np.array([0.0])
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(p) else 0.0
    return dict(n=kept, tpw=round(kept / (len(ss) / 5), 2), pf=round(float(p[p > 0].sum() / gl), 2) if gl else None,
                net=round(float(p.sum())), per_month=round(float(p.sum()) / (len(ss) / 21)), dd=round(dd))


def perm_p(T, ms, idx, rng, draws=20000):
    """One-sided: random multipliers (same multiset as ms over idx, shuffled across the same trades) beat the observed delta $."""
    pnl = np.array([T[i]["r"] * USD[T[i]["s"]] for i in idx])
    m = np.array([ms[i] for i in idx])
    obs = float((pnl * (m - 1)).sum())
    if np.all(m == 1):
        return obs, 1.0
    cnt = 0
    for _ in range(draws):
        mm = rng.permutation(m)
        if (pnl * (mm - 1)).sum() >= obs - 1e-9:
            cnt += 1
    return obs, (cnt + 1) / (draws + 1)


def evals(T, ms_by_strat, horizon=20):
    ss = SESS
    dp = {d: 0.0 for d in ss}
    for i, z in enumerate(T):
        m = ms_by_strat[z["s"]][i]
        if z["day"] in dp:
            dp[z["day"]] += z["r"] * USD[z["s"]] * m
    seq = [dp[d] for d in ss]
    P = F = 0
    days = []
    plan = PLANS["builder_50k"]
    for k in range(len(seq)):
        w = (seq[k:] + seq[:k])[:horizon]
        r = simulate_eval(w, plan)
        P += r["result"] == "PASS"
        F += r["result"] == "FAIL"
        if r["result"] == "PASS":
            days.append(r["days"])
    n = len(seq)
    return dict(pass_pct=round(100 * P / n, 1), fail_pct=round(100 * F / n, 1), med_days=float(np.median(days)) if days else None)


def holm(ps):
    o = np.argsort(ps)
    m = len(ps)
    adj = np.empty(m)
    run = 0.0
    for j, i in enumerate(o):
        run = max(run, (m - j) * ps[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def bvc_check():
    """Correlation of the real 5m delta with a BVC proxy built from the same bars (o, c, vol)."""
    b = ALLB.copy()
    dc = (b.c - b.o)
    sig = dc.rolling(100, min_periods=50).std()
    from math import erf, sqrt
    z = (dc / sig).fillna(0).values
    phi = 0.5 * (1 + np.vectorize(erf)(z / sqrt(2)))
    b["bvc"] = b.vol * (2 * phi - 1)
    ok = b.vol > 0
    rho = float(np.corrcoef(b.delta[ok], b.bvc[ok])[0, 1])
    sign = float((np.sign(b.delta[ok]) == np.sign(b.bvc[ok])).mean())
    return b, dict(bars=int(ok.sum()), corr_delta_bvc=round(rho, 3), same_sign_share=round(sign, 3))


def main():
    rng = np.random.default_rng(20261201)
    T = load_trades()
    for z in T:
        z["f"] = features(z)
    bad = [z for z in T if not z["f"]["ok"]]
    out = dict(design="DESIGN.md (frozen 2026-12-01)", of_days=[DAYS[0], DAYS[-1]], of_day_files=len(DAYS), sessions=len(SESS),
               n_trades={s: sum(1 for z in T if z["s"] == s) for s in USD}, no_of_for=[(z["s"], z["day"]) for z in bad],
               match={s: dict(matched=sum(1 for z in T if z["s"] == s and z["f"].get("matched")),
                              med_abs_px_err=float(np.median([abs(z["f"]["px_err"]) for z in T if z["s"] == s and z["f"]["ok"]])))
                      for s in USD})
    out["trades"] = [{k: v for k, v in z.items() if k != "f"} | {"of": z["f"]} for z in T]
    spans = {"A": (A0, A1), "B": ("2026-10-27", B1), "ALL": (A0, B1)}
    res, ps, keys = {}, [], []
    base = {s: [1.0] * len(T) for s in USD}
    for s in USD:
        bms = [1.0 if z["s"] == s else 0.0 for z in T]
        res[f"{s}_baseline"] = {k: stats(T, bms, *v) for k, v in spans.items()} | {
            "ALL_+1tick": stats(T, bms, A0, B1, True)}
        for nm in NAMES:
            ms = [mult(nm, z) if z["s"] == s else 0.0 for z in T]
            row = {k: stats(T, ms, *v) for k, v in spans.items()}
            row["ALL_+1tick"] = stats(T, ms, A0, B1, True)
            for k in spans:
                row[k]["d_net"] = row[k]["net"] - res[f"{s}_baseline"][k]["net"]
                row[k]["d_per_month"] = row[k]["per_month"] - res[f"{s}_baseline"][k]["per_month"]
            row["ALL_+1tick"]["d_net"] = row["ALL_+1tick"]["net"] - res[f"{s}_baseline"]["ALL_+1tick"]["net"]
            idx = [i for i, z in enumerate(T) if z["s"] == s]
            msf = [mult(nm, z) if z["s"] == s else 1.0 for z in T]
            obs, p = perm_p(T, msf, idx, rng)
            row["perm_p"] = round(p, 4)
            row["flagged"] = int(sum(1 for i in idx if msf[i] != 1.0))
            # skipped / upsized trades' own R
            ch = [T[i]["r"] for i in idx if msf[i] != 1.0]
            row["changed_trades_meanR"] = round(float(np.mean(ch)), 3) if ch else None
            # eval with this filter on this strategy, other strategy unchanged
            mb = {"LIT": [1.0] * len(T), "ATLAS": [1.0] * len(T)}
            mb[s] = msf
            row["eval_builder50k_20s"] = evals(T, mb)
            res[f"{s}_{nm}"] = row
            ps.append(p)
            keys.append(f"{s}_{nm}")
    adj = holm(ps)
    for k, a in zip(keys, adj):
        res[k]["holm_p"] = round(a, 4)
    res["eval_baseline"] = evals(T, {"LIT": [1.0] * len(T), "ATLAS": [1.0] * len(T)})
    for k in keys:
        r = res[k]
        r["PASS_lane_bar"] = bool(r["A"]["d_net"] > 0 and r["B"]["d_net"] > 0 and r["holm_p"] < 0.10)
    out["results"] = res
    _, out["bvc_vs_real_delta"] = bvc_check()
    # per-feature descriptive: mean R by absorbed / not, etc.
    desc = {}
    for s in USD:
        Z = [z for z in T if z["s"] == s and z["f"]["ok"]]
        for nm, fn in (("absorbed", lambda f, d: f["absorbed"]), ("blocks_against", lambda f, d: f["blk"] * d < 0),
                       ("leg_delta_against", lambda f, d: f["leg_delta"] * d < 0), ("cvd_div", lambda f, d: f["div"]),
                       ("stack3_against", lambda f, d: f["stack"] >= 3)):
            yes = [z["r"] for z in Z if fn(z["f"], z["dir"])]
            no = [z["r"] for z in Z if not fn(z["f"], z["dir"])]
            desc[f"{s}_{nm}"] = dict(n_yes=len(yes), meanR_yes=round(float(np.mean(yes)), 3) if yes else None,
                                     n_no=len(no), meanR_no=round(float(np.mean(no)), 3) if no else None)
    out["by_feature"] = desc
    json.dump(out, open(f"{OUT}/results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps({k: v for k, v in out.items() if k not in ("trades", "results")}, indent=1, default=str))
    for k, v in res.items():
        if k.startswith("eval"):
            print(k, v)
            continue
        print(k, {kk: (vv if not isinstance(vv, dict) else {x: vv[x] for x in ("n", "tpw", "pf", "net", "per_month", "dd", "d_net") if x in vv})
                  for kk, vv in v.items()})


if __name__ == "__main__":
    main()
