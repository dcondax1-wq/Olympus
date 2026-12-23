"""s-live-cg1: the LIVE bots (LIT, ATLAS) under CG-1 and the s-funded MFFU sim, next to tonight's 4 CG-1 passes (PREREG.md).
Research only: engine / live_model*.json / second_model.json read only, nothing armed.

    python -X utf8 research/foundry/s-live-cg1/run.py [--paths 4000] [--placebo 200]   -> results.json
Needs runs/ (atlas_runs.py, lit_runs.py). cg1() = night-1223-s-gatecheck rescore.py (git archive, not re-written);
MFFU = night-1223-s-funded funded.py; the 4 passes' trade loaders = s-gate-rescore/rescore_w4.py (imported).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
RUNS = os.path.join(HERE, "runs")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-gate-rescore"))
sys.dont_write_bytecode = True
import rescore_w4 as RW  # noqa: E402  (fetch / extract / load_mod / pass loaders / daily_of; its TMP is our TMP)
from tools.quant import harness as H  # noqa: E402

ET = ZoneInfo("America/New_York")
PER = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-22")]   # FRESH = Oct17-Dec22
DEC17 = ("FRESH Oct17-Dec17 (cut)", "2026-10-17", "2026-12-17")
ATLAS_GAP = ("2026-10-14", "2026-10-25")            # d-risk run.py
START, END = "2021-10-18", "2026-12-22"
RISK = 250.0
PASSES = {"COMBO-A": "s-combo book A", "s-ibext-main": "IB break with the gap, no news (IBX)",
          "PB-IB_EXT-tod-1200-1400": "IB break midday 12-14 (PBIB)", "PB-OPEN_DRIVE_A-vixchg-flat": "Opening drive flat VIX (PBOD)"}
SHORT = {"COMBO-A": "COMBOA", "s-ibext-main": "IBX", "PB-IB_EXT-tod-1200-1400": "PBIB", "PB-OPEN_DRIVE_A-vixchg-flat": "PBOD"}


# ------------------------------------------------------------------------------------------------ trade lists
def q_of(risk_pts, pv=2.0, risk=RISK):
    return np.maximum(1, np.floor(risk / (np.asarray(risk_pts, float) * pv))).astype(int)


def live_trades():
    t = pd.read_csv(os.path.join(ROOT, "research", "discretion", "d-risk", "trades.csv.gz"))
    t = t[~((t.bot == "atlas") & (t.day >= ATLAS_GAP[0]) & (t.day <= ATLAS_GAP[1]))].copy()
    t["q"] = q_of(t.risk_pts)
    t["usd250"] = t.usd * t.q
    return {"LIT": t[t.bot == "lit"].sort_values("entry_t").reset_index(drop=True),
            "ATLAS": t[t.bot == "atlas"].sort_values("entry_t").reset_index(drop=True)}


def signals(bot, tr):
    """placebo signals: live entry time / side / stop / target (PREREG 2)"""
    if bot == "LIT":
        R = {int(x["entry_t"]): x for x in json.load(open(os.path.join(ROOT, "research/discretion/d-risk/regen_lit.json")))["lit"]}
        rows = [{"time": int(e), "side": int(R[int(e)]["dir"]), "stop": float(R[int(e)]["stop"]),
                 "target": float(R[int(e)]["target"]) if R[int(e)].get("target") else np.nan, "exit_time": int(x)}
                for e, x in zip(tr.entry_t, tr.exit_t)]
        return pd.DataFrame(rows), len(rows)
    from tools import atlas_fills as AF
    U = {int(u["entry_t"]): u for u in AF.units()}
    A = {int(x["entry_t"]): x for x in json.load(open(os.path.join(ROOT, "research/discretion/d-risk/regen_atlas.json")))["atlas"]}
    rows, miss = [], 0
    for e, x, d in zip(tr.entry_t, tr.exit_t, tr.dir):
        e = int(e)
        if e in U:
            u = U[e]
            tg = float(u["tgt"]) if u.get("tgt") not in (None, "") and np.isfinite(float(u["tgt"])) else np.nan
            rows.append({"time": e, "side": int(d), "stop_pts": float(u["risk"]), "target_pts": tg, "exit_time": int(x)})
        elif e in A:
            a = A[e]
            ent = float(a["entry"])
            rows.append({"time": e, "side": int(d), "stop_pts": abs(ent - float(a["stop"])),
                         "target_pts": abs(float(a["target"]) - ent) if a.get("target") else np.nan, "exit_time": int(x)})
        else:
            miss += 1
    return pd.DataFrame(rows), len(rows)


def one_position(rows):
    rows = sorted(rows, key=lambda t: t["entry_t"])
    busy, out = 0, []
    for t in rows:
        if t["entry_t"] < busy:
            continue
        out.append(t)
        busy = t["exit_t"]
    return out


def atlas_run(name, pv):
    d = json.load(open(os.path.join(RUNS, f"atlas_{name}.json")))
    rows = one_position([t for m in ("EMA", "MD", "SR") for t in d[m] if t.get("r") is not None and t["risk_pts"] > 0])
    df = pd.DataFrame(rows)
    df["usd"] = df.pts * pv - 1.90
    df["q"] = q_of(df.risk_pts, pv)
    df["usd250"] = df.usd * df.q
    return df


def lit_run(name, pv):
    d = json.load(open(os.path.join(RUNS, f"lit_{name}.json")))
    df = pd.DataFrame(d["trades"])
    df["q"] = q_of(df.risk, pv)
    df["usd250"] = df.usd_micro * df.q
    return df, d


# ------------------------------------------------------------------------------------------------ stats
def pstats(df, name, a, z, col="usd250"):
    x = df[(df.day >= a) & (df.day <= z)].sort_values("entry_t")
    v = x[col].to_numpy(float)
    days = (pd.Timestamp(z) - pd.Timestamp(max(a, START))).days + 1
    cum = np.cumsum(v)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum])) if len(v) else 0.0
    w, l = v[v > 0].sum(), -v[v < 0].sum()
    return {"name": name, "span": f"{a}..{z}", "trades": int(len(v)), "per_week": round(len(v) / (days / 7), 2),
            "pf": round(float(w / l), 2) if l > 0 else None, "net": round(float(v.sum()), 0),
            "usd_month": round(float(v.sum()) / (days / 30.44), 0), "max_dd": round(dd, 0),
            "win_pct": round(100 * float((v > 0).mean()), 1) if len(v) else None}


def daily_series(df, cal, col="usd250"):
    s = df.groupby("day")[col].sum()
    return pd.Series([float(s.get(d, 0.0)) for d in cal], index=cal)


def month_share(df, col="usd250"):
    x = df[(df.day >= START) & (df.day <= END)]
    tot = float(x[col].sum())
    if tot <= 0:
        return None, tot
    m = x.groupby(x.day.str[:7])[col].sum()
    return round(float(m.max()) / tot, 4), tot


# ------------------------------------------------------------------------------------------------ MFFU
def mffu_job(args):
    name, rows, paths = args
    F = RW.load_mod("sfunded", os.path.join(RW.TMP, "research/foundry/s-funded/funded.py"),
                    os.path.join(RW.TMP, "research/foundry/s-funded/sprop"))
    F.SP.ROOT = ROOT
    cal = F.SP.calendar()
    out = {}
    for pool, start in (("all", None), ("2026", "2026-01-01")):
        for acc in ("B50", "B25", "R25", "F25"):
            ev, fu, risk = F.ACCTS[acc]
            D = F.day_lists(rows, cal, risk, (ev or fu).micros, start)
            rng = np.random.default_rng(F.SEED)
            o = [F.run_chain((D[i] for i in F.SP.boot_idx(len(D), F.EVAL_DAYS + F.FUND_DAYS + 2, rng)), ev, fu, "P0")
                 for _ in range(paths)]
            pd_ = [x["pass_day"] for x in o if x["passed"] and x["pass_day"]]
            fp = [x["first_pay_day"] for x in o if x["first_pay_day"] is not None]
            out[f"{acc}_{pool}"] = {
                "eval_pass": None if ev is None else round(float(np.mean([x["passed"] for x in o])), 3),
                "eval_blown": None if ev is None else round(float(np.mean([x["blown_first"] and not x["passed"] for x in o])), 3),
                "eval_days_med": float(np.median(pd_)) if pd_ else None,
                "first_payout": round(len(fp) / paths, 3), "first_payout_days_med": float(np.median(fp)) if fp else None,
                "blown_before_payout": round(float(np.mean([x["blown_first"] for x in o])), 3),
                "owner_usd_month": round(float(np.mean([x["owner_usd"] for x in o])) / 6.0, 0)}
        # funded 25K from TODAY's state, January's 18 sessions (funded.now_cell logic, P0)
        D = F.day_lists(rows, cal, 250.0, 20, start)
        rng = np.random.default_rng(F.SEED)
        r1 = r2 = bl = 0
        own = []
        for _ in range(paths):
            a = F.mk(F.M.B25_FUND, "P0", bal=F.NOW["bal"])
            a.peak, a.floor, a.best_day = F.NOW["peak"], F.NOW["floor"], F.NOW["best"]
            a.started, a.days, a.traded_days, a.cycle_traded, a.cycle_start = True, 30, 20, 20, 0.0
            got = 0.0
            for i in F.SP.boot_idx(len(D), F.JAN_N, rng):
                a.day(D[i])
                if a.blown:
                    bl += 1
                    break
                got += a.payout()
            r1 += len(a.payouts) >= 1
            r2 += len(a.payouts) >= 2
            own.append(got * 0.8)
        out[f"NOW_{pool}"] = {"first_payout_jan": round(r1 / paths, 3), "second_payout_jan": round(r2 / paths, 3),
                              "blown_jan": round(bl / paths, 3), "owner_jan": round(float(np.mean(own)), 0)}
    return name, out


def sim_rows(df, usd_col="usd", risk_col="risk_pts"):
    et = pd.to_datetime(df["exit_t"], unit="s", utc=True).dt.tz_convert(ET)
    return [{"day": d, "entry_t": int(e), "r": float(u) / (float(rp) * 2.0), "mae_r": None, "mfe_r": None, "pts": float(rp),
             "exit_m": int(m)} for d, e, u, rp, m in zip(df["day"], df["entry_t"], df[usd_col], df[risk_col], et.dt.hour * 60 + et.dt.minute)]


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    ap.add_argument("--placebo", type=int, default=200)
    a = ap.parse_args()
    refs = {b: RW.fetch(b) for b in (RW.GATECHECK, RW.FUNDED, RW.PLAYBOOK, "night-1223-s-ibext", "night-1223-s-combo")}
    RW.extract(RW.GATECHECK, "research/foundry/s-gatecheck", RW.TMP)
    RW.extract(RW.FUNDED, "research/foundry/s-funded", RW.TMP)
    RW.extract(RW.PLAYBOOK, "research/discretion/d-playbook", RW.TMP)
    for lane, fn in (("s-ibext", "trades_main.csv"), ("s-combo", "book_trades.csv")):
        os.makedirs(os.path.join(RW.TMP, "lanes", lane), exist_ok=True)
        open(os.path.join(RW.TMP, "lanes", lane, fn), "w", encoding="utf-8").write(
            RW.git("show", f"origin/night-1223-{lane}:research/foundry/{lane}/{fn}"))
    G = RW.load_mod("gatecheck_rescore", os.path.join(RW.TMP, "research/foundry/s-gatecheck/rescore.py"))
    F = RW.load_mod("sfunded0", os.path.join(RW.TMP, "research/foundry/s-funded/funded.py"),
                    os.path.join(RW.TMP, "research/foundry/s-funded/sprop"))
    F.SP.ROOT = ROOT
    cal = [d for d in F.SP.calendar() if START <= d <= END]

    LT = live_trades()
    es_runs = {"LIT": lit_run("ES", 5.0)[0], "ATLAS": atlas_run("ES_1.0", 5.0)}
    nb_runs = {"LIT": {"stop x0.8": lit_run("n08", 2.0)[0], "stop x1.25": lit_run("n125", 2.0)[0]},
               "ATLAS": {"stop x0.8": atlas_run("NQ_0.8", 2.0), "stop x1.25": atlas_run("NQ_1.25", 2.0)}}
    base_check = {"LIT": lit_run("base", 2.0)[0], "ATLAS": atlas_run("NQ_1.0", 2.0)}
    res = {"made": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "refs": refs, "bots": {}}
    for bot, tr in LT.items():
        s = {"id": f"LIVE-{bot}", "name": f"live {bot}", "lane": "s-live-cg1",
             "periods": [pstats(tr, n, x, z) for n, x, z in PER], "dec17_cut": pstats(tr, *DEC17)}
        sig, nsig = signals(bot, tr)
        pl = {}
        for tag, cols in (("primary", [c for c in sig.columns if c != "exit_time"]), ("with_live_exit_time", list(sig.columns))):
            pl[tag] = {m: H.placebo(sig[cols], "NQ", a.placebo, m, sim_kw={"eod_mod": 955}) for m in ("direction", "time")}
            print(bot, tag, pl[tag], flush=True)
        s["placebo_p_side"], s["placebo_p_time"] = pl["primary"]["direction"]["p"], pl["primary"]["time"]["p"]
        dly = daily_series(tr, cal)
        s["dsr_detail"] = H.deflated_sharpe(dly.to_numpy(), 1)
        e = es_runs[bot]
        s["es"] = {"net_all": round(float(e.usd250.sum()), 0), "trades": int(len(e)), "span": f"{e.day.min()}..{e.day.max()}",
                   "periods": [pstats(e, n, x, z) for n, x, z in PER[1:]] + [pstats(e, "2025 Apr-Dec", "2025-04-14", "2025-12-31")]}
        s["neighbours"] = [{"name": k, "net_2021_25": pstats(v, *PER[0])["net"], "periods": [pstats(v, n, x, z) for n, x, z in PER]}
                           for k, v in nb_runs[bot].items()]
        s["month_share_max"], s["total_net"] = month_share(tr)
        r = G.cg1(s)
        s["cg1"] = {k: {"ok": ok, "why": w} for k, (ok, w) in r.items()}
        s["cg1_failed"] = [k for k, (ok, _) in r.items() if not ok]
        s["placebo_all"] = pl
        s["placebo_signals"] = nsig
        bc = base_check[bot]
        s["route_check"] = {"neighbour_route_at_live_setting": [pstats(bc, n, x, z) for n, x, z in PER],
                            "note": "the route the neighbours use, at the live stop range, vs the live trades above"}
        s["harness_vs_live_net"] = {"harness_actual_primary": pl["primary"]["direction"]["actual"],
                                    "live_net_all": round(float(tr[(tr.day >= START)].usd250.sum()), 0)}
        res["bots"][bot] = s
        print(bot, "CG-1 failed:", s["cg1_failed"], {k: v["why"] for k, v in s["cg1"].items()}, flush=True)

    # ------------------------------------------------------------------ MFFU: 2 live bots + 4 passes + 2 pairings
    streams = {"LIT": sim_rows(LT["LIT"]), "ATLAS": sim_rows(LT["ATLAS"])}
    for pid in PASSES:
        if pid.startswith("PB-"):
            streams[SHORT[pid]] = RW.playbook_rows(pid)
        elif pid == "s-ibext-main":
            streams["IBX"] = RW.ibext_rows("s-ibext")
        else:
            streams["COMBOA"] = RW.combo_rows("s-combo")
    streams["ATLAS+IBX"] = sorted(streams["ATLAS"] + streams["IBX"], key=lambda x: x["entry_t"])
    streams["LIT+IBX"] = sorted(streams["LIT"] + streams["IBX"], key=lambda x: x["entry_t"])
    with ProcessPoolExecutor(4) as ex:
        mf = dict(ex.map(mffu_job, [(k, v, a.paths) for k, v in streams.items()]))
    res["mffu"] = mf
    dl = {k: RW.daily_of(v) for k, v in streams.items() if "+" not in k}
    cm = pd.DataFrame(dl).fillna(0.0)
    cm = cm[cm.index <= "2026-12-17"]
    res["corr_days"] = {f"{x} | {y}": round(float(cm[x].corr(cm[y])), 3) for i, x in enumerate(cm) for y in list(cm)[i + 1:]}
    gr = json.load(open(os.path.join(ROOT, "research/foundry/s-gate-rescore/rescore.json")))
    res["passes"] = {SHORT[r["id"]]: {"name": PASSES[r["id"]], "failed": r["failed"], "periods": r["periods"],
                                     "rules": r["rules"], "mffu_s_gate_rescore": r.get("mffu")}
                     for r in gr["rows"] if r["id"] in PASSES}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    for k, v in mf.items():
        print(k, json.dumps(v))
    print(res["corr_days"])


if __name__ == "__main__":
    main()
