"""s-fills: re-check the two owner-approved ATLAS size cards at realistic slippage (lane s-fills, 12-23). Paper research only.

    python -X utf8 research/foundry/s-fills/cards.py [--n 2000] [--levels 1/1,3/3,6/6,8/1] [--ssize-full]

Cards:
  atlas-funded-room-02  research/foundry/s-size/run.py: ATLAS funded 25K from $0 (F25), A20 (20% of room) vs LIVE (40%)
  rapid-atlas-075       research/atlassize/run.py: Rapid EOD 25K (R25, LIT + ATLAS), ATLAS lane x0.75 vs x1.0
Both engines are IMPORTED (their files and published results are not touched); only their trade inputs are rebuilt here:
  * the 16 same-bar ATLAS doubles are dropped (keep the first member in EMA > MACD > S/R order = the one live routes;
    fixed at the source in research/anatomy/trades_atlas.json 12-23). atlassize's late-2026 twin rows flagged
    one_position_skip (2, live held another position) are dropped too.
  * the holiday half-days (2023-04-07, 2025-01-09, 2026-04-03): both engines' session lists already hold them (checked).
  * slippage, ATLAS only: a level "E/X" = entry E ticks past the 5m open, every non-target exit X ticks past its level; the
    backtest is 1/1. Per micro per trade: $0.50 x ((E - 1) + (X - 1 unless the exit is a resting target)). LIT enters with
    limit orders: left at its backtest cost. The open-loss (MAE) used by s-size's floor check also moves by the entry ticks.
Same seeds and same paths as each card's own run, so the 1/1 level = each engine on the deduplicated trades.
Writes cards.json (+ rerun/s-size_results.json with --ssize-full = the whole s-size grid on the deduplicated trades, 1/1).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.dont_write_bytecode = True
TICK = 0.5                     # $ per tick per micro (MNQ: 0.25 pt x $2)
HALF_DAYS = ("2023-04-07", "2025-01-09", "2026-04-03")
DEFAULT_LEVELS = "1/1,3/3,6/6,8/1"      # 8/1 = lane lead's measured live case (12-23: entry 8 ticks past the open, exits as backtest)


def _mod(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


SS = _mod("sfills_ssize", os.path.join(ROOT, "research", "foundry", "s-size", "run.py"))
AS = _mod("sfills_atlassize", os.path.join(ROOT, "research", "atlassize", "run.py"))
FL, ES = AS.FL, AS.ES
from kit import mc  # noqa: E402  (on the path via the engines)
from kit.stats import block_indices  # noqa: E402


def slip(exit_kind, ent, ex):
    """extra $ cost per micro of one ATLAS trade at entry `ent` / exit `ex` ticks a side (backtest = 1 / 1)."""
    tgt = str(exit_kind).upper() in ("TARGET", "TGT")
    return TICK * ((ent - 1) + (0 if tgt else (ex - 1)))


def parse_levels(s):
    return [tuple(int(v) for v in x.split("/")) for x in s.split(",")]


def lv(e, x):
    return f"{e}/{x}"


# ================================================================== s-size engine inputs
def ss_load(ent=1, ex=1, dedup=True):
    t, sess, _ = SS.load(True)
    if dedup:
        a = t.bot == "atlas"
        dup = a & t.duplicated(subset=["bot", "entry_t"], keep="first")
        t = t[~dup].copy()
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]           # medw = SS.load's formula, on the deduped trades
    medw = {b: float((h1[h1.bot == b].usd / h1[h1.bot == b].su)[lambda r: r > 0.3].median()) for b in ("lit", "atlas")}
    if (ent, ex) != (1, 1):
        a = (t.bot == "atlas").values
        s = np.array([slip(k, ent, ex) for k in t.exit])
        s = np.where(a, s, 0.0)
        e = np.where(a, TICK * (ent - 1), 0.0)
        t = t.copy()
        t["usd"] = t.usd.values - s
        t["mu"] = np.minimum(t.mu.values - e, np.minimum(t.usd.values, 0.0))
    return t, sorted(set(sess) | set(HALF_DAYS)), medw


def ss_split(args):
    split, n, ent, ex, variants, accs = args
    t, sess, medw = ss_load(ent, ex)
    a, z = SS.SPLITS[split]
    days, ss = SS.day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(SS.SEED)                                 # = SS.run_split: IE then IS, same paths
    IE = [block_indices(SS.H_EVAL, len(ss), rng, 5) for _ in range(n)]
    IS = [block_indices(SS.H_SLOT, len(ss), rng, 5) for _ in range(n)]
    cells, mons, walks, diff = {}, {}, {}, {}
    for v in variants:
        for key in accs:
            c, m, _ = SS.mc_account(days, IE, IS, key, v)
            cells[f"{v}|{key}"], mons[(v, key)] = c, m
            walks[f"{v}|{key}"] = SS.walk(days, ss, key, v)
    for v in variants:
        if v != "LIVE":
            for key in accs:
                diff[f"{v}|{key}"] = SS.pdiff(mons[(v, key)], mons[("LIVE", key)])
    n_atlas = int(((t.bot == "atlas") & (t.day >= a) & (t.day <= z)).sum())
    return (split, lv(ent, ex)), {"sessions": len(ss), "atlas_trades": n_atlas, "cells": cells, "walk": walks, "diff": diff}


# ================================================================== atlassize engine inputs
def as_load(ent=1, ex=1, dedup=True):
    """fleet.load (atlasmore), rebuilt with each ATLAS row's exit kind so the slippage can be applied, and the doubles dropped.
    The golden ATLAS rows are tools/win_loss_anatomy's 1,288-row build in the same order (checked: day, stop, $ per micro);
    they are matched in order to research/anatomy/trades_atlas.json (now 1,272 rows): a golden row with no match is a double."""
    t, s = mc.load_golden_inputs()
    t = t[["bot", "day", "risk_pts", "usd_1mnq", "qty_base"]].copy()
    t["src"], t["exit"], t["entry_t"] = "golden", "", 0
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json"), encoding="utf-8"))
    A = [dict(zip(R["cols"], r)) for r in R["rows"]]
    keep, j, dropped = [], 0, []
    for i, r in zip(t.index[t.bot == "atlas"], t[t.bot == "atlas"].itertuples()):
        x = A[j] if j < len(A) else None
        if x is not None and x["day"] == r.day and abs(float(x["risk_pts"]) - r.risk_pts) < 1e-6 and \
                abs(float(x["r"]) * float(x["risk_pts"]) * 2.0 - r.usd_1mnq) < 0.1:
            t.at[i, "exit"], t.at[i, "entry_t"] = x["exit"], int(x["entry_t"])
            keep.append(i)
            j += 1
        else:
            dropped.append(i)
    assert j == len(A), (j, len(A))
    if dedup:
        t = t.drop(index=dropped)
    else:
        t.loc[dropped, "exit"] = "STOP"          # (not used: the doubles are always dropped in this lane)
    from engine.lit import qty_for
    d = json.load(open(os.path.join(FL.HERE, "twins_1215.json"), encoding="utf-8"))
    rows = []
    for x in d["lit"]:
        if x["day"] > "2026-10-14":
            rows.append({"bot": "lit", "day": x["day"], "risk_pts": float(x["risk"]), "usd_1mnq": float(x["pts"]) * FL.PV - FL.COMM,
                         "qty_base": min(40, qty_for(float(x["risk"]))), "src": "twin", "exit": "", "entry_t": 0})
    skipped = 0
    for x in d["atlas"]:
        if dedup and x.get("one_position_skip"):
            skipped += 1
            continue
        rows.append({"bot": "atlas", "day": x["day"], "risk_pts": float(x["risk"]), "usd_1mnq": float(x["r"]) * float(x["risk"]) * FL.PV,
                     "qty_base": min(20, qty_for(float(x["risk"]))), "src": "twin", "exit": x["exit"], "entry_t": int(x["entry_t"])})
    t = pd.concat([t, pd.DataFrame(rows)], ignore_index=True)
    t["day"] = pd.to_datetime(t["day"])
    sess = list(pd.to_datetime(s)) + [pd.Timestamp(x) for x in d["sessions"] if x > FL.BOOK_END] + [pd.Timestamp(x) for x in HALF_DAYS]
    sess = sorted(set(x for x in sess if not (pd.Timestamp(FL.ATLAS_GAP[0]) <= x <= pd.Timestamp(FL.ATLAS_GAP[1]))))
    t = t[~((t.day >= FL.ATLAS_GAP[0]) & (t.day <= FL.ATLAS_GAP[1]))].copy()
    t["su"] = t.risk_pts * FL.PV + FL.COMM
    t["R"] = t.usd_1mnq / t.su
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    medw = {b: float(h1[(h1.bot == b) & (h1.R > 0.3)].R.median()) for b in ("lit", "atlas")}
    if (ent, ex) != (1, 1):
        a = (t.bot == "atlas").values
        sl = np.where(a, np.array([slip(k, ent, ex) for k in t.exit]), 0.0)
        t["usd_1mnq"] = t.usd_1mnq.values - sl
        t["R"] = t.usd_1mnq / t.su
    info = {"golden_doubles_dropped": len(dropped) if dedup else 0, "twin_one_position_skips_dropped": skipped}
    return t, sess, medw, info




def as_split(args):
    split, n, ent, ex = args
    t, sess, medw, info = as_load(ent, ex)
    a, z = AS.SPLITS[split]
    days, ss = AS.day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(AS.SEED)                                 # = AS.run_cell: IE then IS, same paths
    IE = [block_indices(AS.H_EVAL, len(ss), rng, 5) for _ in range(n)]
    IS = [block_indices(AS.H_SLOT, len(ss), rng, 5) for _ in range(n)]
    cells, nets = {}, {}
    for acc in AS.ACCS:                     # every account x factor, so the card's own 6-comparison Holm can be recomputed
        for f in AS.FACTORS:
            ev = []
            for ix in IE:
                s = AS.Slot(acc, f)
                for k, i in enumerate(ix):
                    s.step(k + 1, days[i])
                    if s.first:
                        break
                ev.append(s.first or ("open", AS.H_EVAL))
            sl = []
            for ix in IS:
                s = AS.Slot(acc, f)
                for k, i in enumerate(ix):
                    s.step(k + 1, days[i])
                sl.append(s)
            pas = [k for o, k in ev if o == "pass"]
            fl = [k for o, k in ev if o == "fail"]
            net = np.array([s.paid - s.fees for s in sl])
            bought = np.array([s.bought for s in sl])
            c = {"pass60": round(100 * len(pas) / n, 1), "med_days": float(np.median(pas)) if pas else None,
                 "fail60": round(100 * len(fl) / n, 1), "deaths_6mo": round(float(np.mean([s.deaths for s in sl])), 2),
                 "net_month": round(float(net.mean()) / 6.0), "usd_per_eval": round(float(net.sum() / bought.sum())),
                 "walk": AS.walk(days, ss, acc, f) if acc == "R25" else None}
            cells[f"{acc}|{f}"] = c
            nets[(acc, f)] = net
    comps = [(acc, f) for acc in AS.ACCS for f in AS.FACTORS if f != AS.ACCS[acc]["ref"]]
    ps = [float(ES.pval(nets[(acc, f)] - nets[(acc, AS.ACCS[acc]["ref"])])) for acc, f in comps]
    holm = dict(zip([f"{acc}|{f}" for acc, f in comps], AS.holm(ps)))
    cells = dict(cells, **{"0.75": cells["R25|0.75"], "1.0": cells["R25|1.0"]})
    nets = {0.75: nets[("R25", 0.75)], 1.0: nets[("R25", 1.0)]}
    d = nets[0.75] - nets[1.0]
    n_atlas = int(((t.bot == "atlas") & (t.day >= pd.Timestamp(a)) & (t.day <= pd.Timestamp(z))).sum())
    return (split, lv(ent, ex)), {"sessions": len(ss), "atlas_trades": n_atlas, "info": info, "cells": cells,
                                  "gain_month": round(float(d.mean()) / 6.0), "p": round(float(ES.pval(d)), 6),
                                  "p_holm": round(float(holm["R25|0.75"]), 6)}


# ================================================================== verdicts
SS_HOLM_M = 31       # s-size's Holm family (31 tests); p x 31 = Bonferroni, an upper bound on its Holm p


def verdict_ssize(S, levels):
    out = {}
    for e, x in levels:
        L = lv(e, x)
        rows = {}
        for sp in SS.SPLITS:
            r = S[(sp, L)]
            c, b = r["cells"]["A20|F25"], r["cells"]["LIVE|F25"]
            rows[sp] = {"usd_month_new": c["usd_month"], "usd_month_live": b["usd_month"],
                        "lost_new": c["funded_lost_per_slot"], "lost_live": b["funded_lost_per_slot"],
                        "first_pay_new": c["first_payout_pct"], "first_pay_live": b["first_payout_pct"],
                        "walk_month_new": r["walk"]["A20|F25"]["usd_month"], "walk_month_live": r["walk"]["LIVE|F25"]["usd_month"],
                        "walk_pf_new": r["walk"]["A20|F25"]["pf"], "walk_pf_live": r["walk"]["LIVE|F25"]["pf"],
                        "diff": r["diff"]["A20|F25"]["diff"], "p": r["diff"]["A20|F25"]["p"], "atlas_trades": r["atlas_trades"]}
        up = all(v["diff"] > 0 for v in rows.values())
        safe = all(v["lost_new"] <= v["lost_live"] + 0.02 for v in rows.values())
        p = max(v["p"] for v in rows.values())
        out[L] = {"splits": rows, "higher_all_3": up, "safe": safe, "p_max": p, "p_bonf31": min(1.0, p * SS_HOLM_M),
                  "card_holds": bool(up and safe and p * SS_HOLM_M < 0.05),
                  "walk_higher_all_3": all(v["walk_month_new"] >= v["walk_month_live"] for v in rows.values())}
    return out


def verdict_rapid(A, levels):
    out = {}
    for e, x in levels:
        L = lv(e, x)
        rows = {}
        for sp in AS.SPLITS:
            r = A[(sp, L)]
            c, b = r["cells"]["0.75"], r["cells"]["1.0"]
            rows[sp] = {"usd_month_new": c["net_month"], "usd_month_live": b["net_month"], "gain": r["gain_month"], "p": r["p"],
                        "p_holm": r["p_holm"],
                        "pass_new": c["pass60"], "pass_live": b["pass60"], "fail_new": c["fail60"], "fail_live": b["fail60"],
                        "deaths_new": c["deaths_6mo"], "deaths_live": b["deaths_6mo"],
                        "walk_month_new": c["walk"]["usd_month"], "walk_month_live": b["walk"]["usd_month"],
                        "walk_net_new": c["walk"]["net_traded"], "walk_net_live": b["walk"]["net_traded"],
                        "atlas_trades": r["atlas_trades"]}
        J = AS.JUDGE
        better = {sp: rows[sp]["gain"] > 0 and rows[sp]["p_holm"] < 0.05 for sp in J}      # the card's own rule (Holm, 6)
        deaths_ok = all(rows[sp]["fail_new"] - rows[sp]["fail_live"] <= 5.0 for sp in J)
        out[L] = {"splits": rows, "better": better, "deaths_ok": deaths_ok,
                  "deaths_not_higher": all(rows[sp]["deaths_new"] <= rows[sp]["deaths_live"] for sp in J),
                  "card_holds": bool(all(better.values()) and deaths_ok)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--levels", default=DEFAULT_LEVELS, help="entry/exit ticks a side, comma list; backtest = 1/1")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--ssize-full", action="store_true", help="also the whole s-size grid on the deduplicated trades (1/1)")
    ap.add_argument("--out", default=os.path.join(HERE, "cards.json"))
    a = ap.parse_args(argv)
    levels = parse_levels(a.levels)
    if (1, 1) not in levels:
        levels = [(1, 1)] + levels                       # the baseline always sits next to every level
    t0 = time.time()
    ss_jobs = [(sp, a.n, e, x, ["LIVE", "A20"], ["F25"]) for e, x in levels for sp in SS.SPLITS]
    as_jobs = [(sp, a.n, e, x) for e, x in levels for sp in AS.SPLITS]
    with Pool(a.workers) as p:
        fa = p.map_async(as_split, as_jobs, chunksize=1)
        fs = p.map_async(ss_split, ss_jobs, chunksize=1)
        ff = p.map_async(ss_split, [(sp, a.n, 1, 1, SS.VARIANTS, list(SS.ACCS)) for sp in SS.SPLITS], chunksize=1) if a.ssize_full else None
        S, A = dict(fs.get()), dict(fa.get())
        F = dict(ff.get()) if ff else None
    _, _, _, info = as_load(1, 1)
    out = {"made": "2026-12-23", "lane": "s-fills", "n": a.n, "levels": [lv(e, x) for e, x in levels],
           "tick_usd_per_micro": TICK, "atlassize_inputs": info,
           "ssize_atlas_doubles_dropped": int(SS.load(True)[0].pipe(lambda t: ((t.bot == "atlas") & t.duplicated(["bot", "entry_t"])).sum())),
           "atlas_funded_room_02": verdict_ssize(S, levels), "rapid_atlas_075": verdict_rapid(A, levels),
           "raw": {"ssize": {f"{k[0]}|{k[1]}": v for k, v in S.items()}, "atlassize": {f"{k[0]}|{k[1]}": v for k, v in A.items()}}}
    out["secs"] = round(time.time() - t0)
    json.dump(out, open(a.out, "w"), indent=1, default=float)
    if F:
        os.makedirs(os.path.join(HERE, "rerun"), exist_ok=True)
        json.dump({"made": "2026-12-23", "n": a.n, "note": "s-size grid (no fleet / January) on the deduplicated ATLAS trades, 1/1 ticks",
                   "results": {k[0]: v for k, v in F.items()}}, open(os.path.join(HERE, "rerun", "s-size_results.json"), "w"),
                  indent=1, default=float)
    for L in out["levels"]:
        v, r = out["atlas_funded_room_02"][L], out["rapid_atlas_075"][L]
        print(L, "A20 holds:", v["card_holds"], {sp: (x["usd_month_new"], x["usd_month_live"], x["lost_new"], x["lost_live"]) for sp, x in v["splits"].items()})
        print(L, "R075 holds:", r["card_holds"], {sp: (x["usd_month_new"], x["usd_month_live"], x["fail_new"], x["fail_live"]) for sp, x in r["splits"].items()})
    print("secs", out["secs"])


if __name__ == "__main__":
    main()
