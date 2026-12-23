"""s-atlas-sr: ATLAS S/R member alone vs full ATLAS on the ATLAS Builder 25K funded account (PREREG.md 1bf8ea83). Research only.

    python -X utf8 research/foundry/s-atlas-sr/run.py      -> results.json (+ prints)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-atlas-native"))
sys.dont_write_bytecode = True
import native as N  # noqa: E402

PATHS = int(os.environ.get("PATHS", "4000"))
POOLS = {"all days": (None, None), "2026 days": ("2026-01-01", None), "2021-25 days": (None, "2025-12-31"),
         "2026 H1 days": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec days": ("2026-07-01", None)}


def streams():
    B = N.Bars("NQ")
    ent = N.load_entries("NQ_1.0")
    T = {m: N.run_set(B, ent, m, "T", 2.0) for m in N.MEMBERS}
    return {"SR": sorted(T["SR"], key=lambda r: r["entry_t"]), "ATLAS": N.one_position(T["EMA"] + T["MD"] + T["SR"])}


def funded_job(args):
    name, pool, rows, paths = args
    SP = N.load_sprop()
    M = SP.M
    cal = SP.calendar()
    a, z = POOLS[pool]
    days, D = SP.day_lists(rows, cal, 250.0, 20, SP.MAE_DEFAULT)
    D = [SP.strip(L) for (d, L) in zip(days, D) if (a is None or d >= a) and (z is None or d <= z)]
    rng = np.random.default_rng(SP.SEED)
    s = M.B25_FUND
    res = {"first": 0, "first_days": [], "blown_first": 0, "blown6": 0, "payouts": [], "owner": [], "cons_block_days": 0,
           "elig_days": 0, "first_share": [], "share_gt30_at_1350": 0, "n1350": 0}
    for _ in range(paths):
        f = M.Acct(s)
        own = 0.0
        npay = 0
        seen1350 = False
        for t, i in enumerate(SP.boot_idx(len(D), SP.FUND_DAYS, rng), 1):
            f.day(D[i])
            if f.blown:
                res["blown6"] += 1
                if npay == 0:
                    res["blown_first"] += 1
                break
            # consistency bookkeeping (Builder: best day <= 50% of the cycle profit at a request)
            cyc = f.bal - f.cycle_start
            money_ok = (f.bal - s.buffer >= s.first_min) if not f.payouts else (f.bal >= s.later_at)
            if f.started and f.days >= s.wait_days + 1 and f.cycle_traded >= s.cycle_days and money_ok and cyc > 0:
                res["elig_days"] += 1
                if f.best_day > s.cycle_cons * cyc + 1e-9:
                    res["cons_block_days"] += 1
            if not f.payouts and not seen1350 and f.bal >= s.buffer + s.first_min:
                seen1350 = True
                res["n1350"] += 1
                sh = f.best_day / cyc if cyc > 0 else 1.0
                res["first_share"].append(sh)
                res["share_gt30_at_1350"] += sh > 0.30
            amt = f.payout()
            if amt:
                npay += 1
                own += amt * s.split
                if npay == 1:
                    res["first"] += 1
                    res["first_days"].append(t)
            if f.done:
                break
        res["payouts"].append(npay)
        res["owner"].append(own)
    fs = np.array(res["first_share"]) if res["first_share"] else np.array([np.nan])
    out = {"first_payout": round(res["first"] / paths, 3),
           "days_to_first_med": float(np.median(res["first_days"])) if res["first_days"] else None,
           "blown_before_payout": round(res["blown_first"] / paths, 3),
           "blown_in_6mo": round(res["blown6"] / paths, 3),
           "payouts_per_6mo": round(float(np.mean(res["payouts"])), 2),
           "owner_usd_month": round(float(np.mean(res["owner"])) / 6.0, 0),
           "days_in_pool": len(D),
           "cons50_blocked_share_of_eligible_days": round(res["cons_block_days"] / max(1, res["elig_days"]), 3),
           "at_1350_best_day_share_median": round(float(np.nanmedian(fs)), 3),
           "at_1350_share_over_50": round(float(np.nanmean(fs > 0.50)), 3),
           "at_1350_share_over_30": round(float(np.nanmean(fs > 0.30)), 3)}
    return name, pool, out


def main():
    from tools.quant import harness as H
    S = streams()
    nat = json.load(open(os.path.join(ROOT, "research", "foundry", "s-atlas-native", "results.json")))["strategies"]
    res = {"prereg": "1bf8ea83", "paths": PATHS, "periods": {k: N.periods(v) for k, v in S.items()},
           "cg1_from_s_atlas_native": {"SR": {k: nat["SR-T"][k] for k in ("cg1", "cg1_failed", "placebo", "es", "neighbours",
                                                                          "month_share_max")},
                                       "ATLAS": {k: nat["TEMPLATE"][k] for k in ("cg1", "cg1_failed", "placebo", "es", "neighbours",
                                                                                 "month_share_max")}}}
    cal = [d.strftime("%Y-%m-%d") for d in pd.to_datetime(H.day_table("NQ").index)]
    cal = [d for d in cal if N.START <= d <= N.END]
    for k, v in S.items():
        dly = pd.Series({d: 0.0 for d in cal})
        for x in v:
            if x["day"] in dly.index:
                dly[x["day"]] += x["usd250"]
        res.setdefault("dsr", {})[k] = {"n1": H.deflated_sharpe(dly.to_numpy(), 1), "n9": H.deflated_sharpe(dly.to_numpy(), 9)}
        res.setdefault("corr", {})[k] = dly
    res["daily_corr_sr_atlas"] = round(float(res["corr"]["SR"].corr(res["corr"]["ATLAS"])), 3)
    del res["corr"]
    SP = N.load_sprop()
    jobs = [(k, p, [{"day": t["day"], "entry_t": t["entry_t"], "r": t["usd"] / (t["risk_pts"] * 2.0), "mae_r": None,
                     "pts": t["risk_pts"], "exit_m": SP.et_min(t["exit_t"])} for t in v], PATHS)
            for k, v in S.items() for p in POOLS]
    evj = []
    for k, v in S.items():
        rows = jobs[[j[0] for j in jobs].index(k)][2]
        evj += [((k, "all"), rows, SP.calendar(), None, PATHS, SP.MAE_DEFAULT),
                ((k, "2026"), rows, SP.calendar(), "2026-01-01", PATHS, SP.MAE_DEFAULT)]
    with ProcessPoolExecutor(4) as ex:
        for k, p, o in ex.map(funded_job, jobs):
            res.setdefault("funded25", {}).setdefault(k, {})[p] = o
            print(k, p, o, flush=True)
        for (k, p), o in ex.map(N.mffu_job, evj):
            res.setdefault("evals", {}).setdefault(k, {})[p] = {a: o[a] for a in ("B50", "B25", "R25")}
    p = res["periods"]
    res["live_rule"] = [p["SR"][i]["net"] > p["ATLAS"][i]["net"] for i in range(3)]
    F = res["funded25"]
    res["account_rule"] = {pl: (F["SR"][pl]["first_payout"] > F["ATLAS"][pl]["first_payout"],
                                F["SR"][pl]["owner_usd_month"] > F["ATLAS"][pl]["owner_usd_month"]) for pl in POOLS}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("live rule", res["live_rule"], "account rule", res["account_rule"], "corr", res["daily_corr_sr_atlas"])


if __name__ == "__main__":
    main()
