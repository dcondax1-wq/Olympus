"""Part B/C follow-up for the only member pick that beat live on all three spans (MACD + VIX band 15-30):
random-skip placebo (drop the same number of MACD trades at random), VIX-edge sensitivity (post-hoc, descriptive),
ATLAS book $/month and Builder 25K eval (evaluator copy from ../orb). Plus the ORB final in the same evaluator.
python3 run_c.py -> results_c.json (paper only)"""
import json, os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "orb"))
import orblib as O
import evaluator as ev
import run_b as B

R = B.R; days = B.days
out = {}
MD = [t for t in R["trades"]["MD live"] if t["usd500"] is not None]
vix_of = lambda t: float(B.vix[B.vix.index < B.et(t["entry_t"]).strftime("%Y-%m-%d")].iloc[-1])
for t in MD:
    t["vix"] = vix_of(t)
keep = [t for t in MD if 15 <= t["vix"] <= 30]
drop = [t for t in MD if not (15 <= t["vix"] <= 30)]
out["md_dropped"] = {"n": len(drop), "below15": sum(t["vix"] < 15 for t in drop), "above30": sum(t["vix"] > 30 for t in drop),
                     "usd_below15": round(sum(t["usd500"] for t in drop if t["vix"] < 15)),
                     "usd_above30": round(sum(t["usd500"] for t in drop if t["vix"] > 30))}
chk = set(B.chk)
cn = lambda T: sum(t["usd500"] for t in T if t["day"] in chk)
real = cn(keep)
rng = np.random.default_rng(5)
pl = []
for _ in range(5000):
    idx = rng.choice(len(MD), size=len(keep), replace=False)
    pl.append(cn([MD[i] for i in idx]))
out["md_b5_random_skip_placebo"] = {"check_net_real": round(real), "p": round((1 + sum(x >= real for x in pl)) / 5001, 4),
                                    "placebo_median": round(float(np.median(pl)))}
# sensitivity (post-hoc, descriptive only)
sens = {}
for lo in (13, 14, 15, 16, 17):
    for hi in (25, 30, 35, 99):
        T = [t for t in MD if lo <= t["vix"] <= hi]
        s = O.full_stats(T, days)
        sens[f"{lo}-{hi}"] = {k: s[k]["per_month"] for k in ("pick", "julnov", "h2125")}
out["md_vix_edges_posthoc"] = sens
# ATLAS book ($500 usd500, members as live) with MD filtered
ALL = {m: [t for t in R["trades"][f"{m} live"] if t["usd500"] is not None] for m in ("EMA", "MD", "SR")}
live_book = ALL["EMA"] + ALL["MD"] + ALL["SR"]
new_book = ALL["EMA"] + keep + ALL["SR"]
out["atlas_book_live"] = O.full_stats(live_book, days)
out["atlas_book_md_vix"] = O.full_stats(new_book, days)
# Builder 25K eval (evaluator, ATLAS at $250 risk, room_f 0.4, 10-session two-week window and 60 sessions)
atl = pd.read_csv(os.path.join(HERE, "..", "orb", "live", "trades_atlas.csv"))
drop_t = {t["entry_t"] for t in drop}
md_t = {t["entry_t"] for t in MD}
out["atlas_csv_rows"] = len(atl); out["atlas_csv_md_matched"] = int(atl.t_in.isin(md_t).sum())
def ev_run(df, name):
    t = ev.make_trades(df.t_in.values, df.t_out.values, np.where(df.side.astype(str) == "long", 1.0, -1.0), df.pnl_usd.values, df.stop_pts.values, df.mae_usd.values,
                       risk=250.0, name=name)
    cal, dl = ev.build_days(t)
    dts = pd.to_datetime(np.array(cal) * 86400, unit="s")
    res = {}
    spec = dict(ev.ACCTS["builder_25k"]); spec["price"] = 63.0
    for pn, lo, hi in (("2021-25", "2021-01-01", "2026-01-01"), ("Jan-Jun 2026", "2026-01-01", "2026-07-01"), ("Jul-Nov 2026", "2026-07-01", "2026-12-01")):
        m = np.where((dts >= lo) & (dts < hi))[0]
        sub = [dl[i] for i in m]
        e10 = ev.mc_eval(spec, sub, n_paths=2000, horizon=10, P=dict(room_f=0.4))
        e60 = ev.mc_eval(spec, sub, n_paths=2000, horizon=60, P=dict(room_f=0.4))
        res[pn] = {"pass10": e10["pass_pct"], "fail10": e10["fail_pct"], "pass60": e60["pass_pct"], "fail60": e60["fail_pct"],
                   "days_med60": e60["days_med"]}
    return res
out["b25_atlas_live"] = ev_run(atl, "ATLAS")
out["b25_atlas_md_vix"] = ev_run(atl[~atl.t_in.isin(drop_t)], "ATLAS_mdvix")
# ORB final in the same evaluator (1 trade/day, its own account, $250 risk on a 25K)
orb = pd.read_csv(os.path.join(HERE, "trades_final_orb.csv"))
D = B.D
def t_out(r):
    b = D[r.day]; i = int(r.i)
    return int(b["t"][-1]) + 300
odf = pd.DataFrame({"t_in": orb.t, "t_out": [t_out(r) for r in orb.itertuples()], "side": np.where(orb.side > 0, "long", "short"),
                    "pnl_usd": orb.usd1, "stop_pts": orb.risk, "mae_usd": -orb.risk * 2.0})
out["b25_orb_final"] = ev_run(odf, "ORB")
json.dump(out, open(os.path.join(HERE, "results_c.json"), "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
