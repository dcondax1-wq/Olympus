"""WAVE 1211 exits: descriptive MFE / MAE autopsy of every LIT + ATLAS trade (live exits). No test, no rule picked here.
    python -X utf8 research/wave1211/exits/autopsy.py   (after lit_run.py and atlas_run.py) -> ledger_exits.json, autopsy.json
Times: the bar epochs in the sims are naive ET, so utcfromtimestamp gives ET wall time.
"""
import collections
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, "lit_results.json")))
A = json.load(open(os.path.join(HERE, "atlas_results.json")))
NAME = {"EMA": "london_ema", "MD": "macd_sweep", "SR": "ny_level_reclaim"}
KIND = {"TARGET": "target", "STOP": "stop", "BE": "be", "LOCK": "be", "EOD": "time", "FLAT": "time", "CUT_T15": "time",
        "T15": "time", "CUT": "time", "FLAT": "time"}


def et(x):
    return dt.datetime.fromtimestamp(int(x), dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


def kind(k):
    return KIND.get(str(k).upper(), str(k).lower())


rows = []
for i, t in enumerate(L["trades"]["live"]):
    rows.append({"id": f"LIT-{i}", "strat": "LIT", "member": "lit", "entry_t": et(t["entry_t"]), "day": t["day"],
                 "side": "long" if t["dir"] > 0 else "short", "entry": t["entry_px"], "stop": t["stop_px"],
                 "target": t["target_px"], "risk_pts": t["risk"], "tgt_R": round(t["tgt"] / t["risk"], 2), "R": t["R"],
                 "usd": t["usd"], "usd_basis": "lit live size", "mfe_R": t["mfe"], "mae_R": t["mae_R"],
                 "hit_1R_first": bool(t["hit_1R_first"]), "bars_held": t["bars_held"], "bar_min": t["bar_s"] // 60,
                 "exit_kind": kind(t["exit"])})
for m in ("EMA", "MD", "SR"):
    for i, t in enumerate(A["trades"][f"{m} live"]):
        tr = abs(t["target"] - t["entry"]) / t["risk"]
        bm = 1 if m == "MD" else 5
        rows.append({"id": f"ATLAS-{m}-{i}", "strat": "ATLAS", "member": NAME[m], "entry_t": et(t["entry_t"]), "day": t["day"],
                     "side": "long" if t["dir"] > 0 else "short", "entry": t["entry"], "stop": t["stop"], "target": t["target"],
                     "risk_pts": round(t["risk"], 2), "tgt_R": round(tr, 2), "R": t["R"], "usd": t["usd500"],
                     "usd_basis": "$500 risk", "mfe_R": t["mfe_r"], "mae_R": t["mae_R"],
                     "hit_1R_first": bool(t["mfe_r"] >= 1.0 or str(t["exit_kind"]).upper() == "TARGET"),
                     "bars_held": max(1, round((t["exit_t"] - t["entry_t"]) / (60 * bm))), "bar_min": bm,
                     "exit_kind": kind(t["exit_kind"])})
rows = [r for r in rows if r["usd"] is not None]
json.dump(rows, open(os.path.join(HERE, "ledger_exits.json"), "w"), indent=0)


def span(r):
    d = r["day"]
    if d >= "2026-07-01":
        return "Jul-Dec 3 2026"
    if d >= "2026-01-01":
        return "Jan-Jun 2026"
    return "2021-25"


out = {}
for unit in ("LIT", "ATLAS"):
    for sp in ("Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25"):
        T = [r for r in rows if r["strat"] == unit and span(r) == sp]
        if not T:
            continue
        los = [r for r in T if r["usd"] < 0]
        l1 = [r for r in los if r["hit_1R_first"]]
        be = [r for r in T if r["exit_kind"] == "be"]
        tgt = [r for r in T if r["exit_kind"] == "target"]
        o = {"trades": len(T), "net": round(sum(r["usd"] for r in T)), "winners": sum(r["usd"] > 0 for r in T),
             "losers": len(los), "loss_usd": round(sum(r["usd"] for r in los)),
             "full_stop_losers": sum(r["exit_kind"] == "stop" for r in los),
             "losers_hit_1R_first": len(l1), "losers_hit_1R_first_usd": round(sum(r["usd"] for r in l1)),
             "be_exits": len(be), "be_exits_usd": round(sum(r["usd"] for r in be)),
             "be_exits_mfe_ge2": sum(r["mfe_R"] >= 2 for r in be), "targets": len(tgt), "target_usd": round(sum(r["usd"] for r in tgt)),
             "time_exits": sum(r["exit_kind"] == "time" for r in T),
             "time_exits_usd": round(sum(r["usd"] for r in T if r["exit_kind"] == "time"))}
        for f in (0.5, 0.75, 0.9):
            nm = [r for r in T if r["exit_kind"] != "target" and r["tgt_R"] > 0 and r["mfe_R"] >= f * r["tgt_R"]]
            o[f"reached_{int(f * 100)}pct_of_target_no_hit"] = len(nm)
            o[f"reached_{int(f * 100)}pct_of_target_no_hit_usd"] = round(sum(r["usd"] for r in nm))
        win = [r for r in T if r["usd"] > 0]
        o["winners_mae_le_-0.7R"] = sum(r["mae_R"] <= -0.7 for r in win)
        o["median_mfe_R_losers"] = sorted(r["mfe_R"] for r in los)[len(los) // 2] if los else None
        o["median_mae_R_winners"] = sorted(r["mae_R"] for r in win)[len(win) // 2] if win else None
        tg = sorted(r["tgt_R"] for r in T)
        o["median_target_R"] = tg[len(tg) // 2]
        o["banked_8R"] = sum(r["tgt_R"] >= 7.99 for r in T)
        out[f"{unit} {sp}"] = o
# per-year losers that were +1R first (all trades)
yr = collections.defaultdict(lambda: [0, 0.0])
for r in rows:
    if r["usd"] < 0 and r["hit_1R_first"]:
        k = f"{r['strat']} {r['day'][:4]}"
        yr[k][0] += 1
        yr[k][1] += r["usd"]
out["losers_hit_1R_first_by_year"] = {k: [v[0], round(v[1])] for k, v in sorted(yr.items())}
json.dump(out, open(os.path.join(HERE, "autopsy.json"), "w"), indent=1)
for k, v in out.items():
    print(k, json.dumps(v))
