"""Drive-T product fit + LIT/ATLAS combination (2026-12-07). Paper / research only.

MFFU rules from evaluator.py (copy of strat/portfolio/evaluator.py, rules checked 2026-12-02). Owner's prices:
Builder 50K $91.80, Builder 25K $63, Rapid EOD 25K $97.20, Rapid EOD 50K $165. Rapid funded = Tier-1 news ban
(flat 2 min before FOMC 14:00 / minutes): the Rapid lists exit those days at 13:55. Builder is news-unrestricted.
Sizes: fixed 1 / 2 / 3 micros (room_f large so size = the fixed count; the evaluator still skips a trade whose full
stop would not fit the room). Eval: day-block bootstrap (5-day blocks, 2,000 paths, 90 sessions) on the 2021-26 pool
and the 2026 pool, plus a real-history rolling start on every session. Lifecycle: 12 months, eval -> funded -> re-buy.
python productfit.py  (~3-6 min) -> productfit_out.json
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drivelib as d  # noqa: E402
import evaluator as ev  # noqa: E402

PRICE = {"b25": 63.0, "b50": 91.80, "r25": 97.20, "r50": 165.0}
SPEC = {"b25": "builder_25k", "b50": "builder_50k", "r25": "rapid_25k", "r50": "rapid_50k"}
RULES = {"base": dict(thr=0.15, k=0.6), "s3": dict(thr=0.15, k=0.6, skip="ab", retr=0.35, be=1.0, pyr=True)}


def fomc_days():
    out = {}
    for r in csv.DictReader(open(os.path.join(d.ROOT, "data", "news", "events.csv"))):
        if r["impact"] == "high" and r["time_et"].startswith("14:") and "FOMC" in r["event"]:
            out[r["date"]] = 1350
    return out


def to_trades(tr, micros):
    t = ev.make_trades([x["t_in"] for x in tr], [x["t_out"] for x in tr], [x["side"] for x in tr], [x["usd"] for x in tr],
                       [x["stop_pts"] for x in tr], [x["mae_usd"] for x in tr],
                       risk=np.array([micros * x["stop_pts"] * 2.0 + 1e-6 for x in tr]), name="drive")
    return t


def spec_of(plan):
    import copy
    s = copy.deepcopy(ev.ACCTS[SPEC[plan]]); s["price"] = PRICE[plan]
    return s


def pools(t):
    cal, days = ev.build_days(t)
    dts = pd.to_datetime(np.array(cal) * 86400, unit="s")
    m26 = np.asarray(dts >= pd.Timestamp("2026-01-01"))
    return {"all": days, "2026": [days[i] for i in np.where(m26)[0]]}, cal, days


def main():
    out = {"fit": [], "combo": {}}
    early = fomc_days()
    P = dict(room_f=99.0)
    for strat, rules in RULES.items():
        tr_b = d.drive(rules); tr_r = d.drive(dict(rules, early=early))
        for plan in ("b25", "b50", "r25", "r50"):
            for q in (1, 2, 3):
                tr = tr_r if plan.startswith("r") else tr_b
                t = to_trades(tr, q)
                pl, cal, days = pools(t)
                spec = spec_of(plan)
                row = dict(strat=strat, plan=plan, micros=q)
                for pn, dl in pl.items():
                    e = ev.mc_eval(spec, dl, n_paths=2000, horizon=90, P=P)
                    lc = ev.mc_lifecycle(spec, dl, n_paths=600, horizon=252, P=P)
                    row[pn] = dict(pass_pct=e["pass_pct"], fail_pct=e["fail_pct"], days_med=e["days_med"],
                                   cost_per_pass=e["cost_per_pass"], net_month=lc["net_month"], p10=lc["net_month_p10"],
                                   p_payout=lc["p_any_payout"], blown_yr=lc["blown_per_year"], p_loss=lc["p_loss"])
                rs = ev.rolling_eval_split(spec, cal, days, P=P, horizon=90)
                row["rolling"] = rs
                out["fit"].append(row)
                a, b = row["all"], row["2026"]
                print(f"{strat:4s} {plan} {q}mic | all: pass {a['pass_pct']:5.1f} fail {a['fail_pct']:5.1f} med {a['days_med']} "
                      f"$/mo {a['net_month']:6.0f} p10 {a['p10']:6.0f} | 2026: pass {b['pass_pct']:5.1f} fail {b['fail_pct']:5.1f} "
                      f"med {b['days_med']} $/mo {b['net_month']:6.0f} | roll {json.dumps({k: round(v.get('pass_pct', 0)) for k, v in rs.items()})}", flush=True)
    # ---- LIT / ATLAS combination (owner-level, separate accounts)
    lit = ev.load_trades(os.path.join(HERE, "live", "trades_lit.csv"), risk=500, name="LIT")
    atl = ev.load_trades(os.path.join(HERE, "live", "trades_atlas.csv"), risk=250, name="ATLAS")
    for strat, rules in RULES.items():
        tr = d.drive(rules)
        ov = dict(n=len(tr), any=0, same=0, opp=0, opp_usd=0.0, sameday=0)
        others = [(lit, "LIT"), (atl, "ATLAS")]
        lit_days = set(map(int, lit.day)) | set(map(int, atl.day))
        keep = []
        for x in tr:
            hit = None
            for b, _ in others:
                m = (b.t_in < x["t_out"]) & (b.t_out > x["t_in"])
                if m.any():
                    hit = np.sign(b.side[m]).tolist() if hit is None else hit + np.sign(b.side[m]).tolist()
            dday = int(ev.session_day(np.array([x["t_out"]]))[0])
            ov["sameday"] += dday in lit_days
            if hit:
                ov["any"] += 1
                if any(s != x["side"] for s in hit):
                    ov["opp"] += 1; ov["opp_usd"] += x["usd"]; continue
                ov["same"] += 1
            keep.append(x)
        # daily $ series: LIT at $500 risk, ATLAS at $250, Drive 1 micro (separate account)
        def daily(t, risk):
            q = np.maximum(1, np.floor(risk / (t.stop * 2.0)))
            return pd.Series(q * t.pnl1).groupby(t.day).sum()
        L = daily(lit, 500); A = daily(atl, 250)
        Dd = pd.Series([x["usd"] for x in keep]).groupby(ev.session_day(np.array([x["t_out"] for x in keep]))).sum()
        df = pd.concat([L, A, Dd], axis=1, keys=["LIT", "ATLAS", "DRIVE"]).fillna(0.0).sort_index()
        res = {}
        for nm, lo, hi in (("2021-25", "2021-01-01", "2026-01-01"), ("2026", "2026-01-01", "2027-01-01"), ("all", "2021-01-01", "2027-01-01")):
            dts = pd.to_datetime(df.index * 86400, unit="s")
            sub = df[(dts >= lo) & (dts < hi)]
            r = {}
            for cols in (["LIT", "ATLAS"], ["LIT", "ATLAS", "DRIVE"], ["DRIVE"]):
                s = sub[cols].sum(1); eq = s.cumsum(); dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq.values])[1:]).min())
                months = max(1.0, (sub.index.max() - sub.index.min()) / 30.44)
                r["+".join(cols)] = dict(net=float(s.sum()), mo=float(s.sum() / months), dd=dd, worst_day=float(s.min()))
            both = sub[(sub.DRIVE != 0) & ((sub.LIT != 0) | (sub.ATLAS != 0))]
            r["corr_drive_vs_litatlas_days_both_trade"] = float(np.corrcoef(both.DRIVE, both.LIT + both.ATLAS)[0, 1]) if len(both) > 5 else None
            r["corr_all_days"] = float(np.corrcoef(sub.DRIVE, sub.LIT + sub.ATLAS)[0, 1])
            res[nm] = r
        ov["opp_usd"] = round(ov["opp_usd"], 0)
        out["combo"][strat] = dict(overlap=ov, books=res)
        print(strat, "overlap", ov)
        for k, v in res.items():
            print("  ", k, json.dumps({a: (round(b["mo"]), round(b["dd"]), round(b["worst_day"])) if isinstance(b, dict) else round(b or 0, 3) for a, b in v.items()}))
    json.dump(out, open(os.path.join(HERE, "productfit_out.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
