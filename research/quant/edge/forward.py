"""Part 1: forward check. LIT + ATLAS as they run live, by window, + the public live trades against the replay.

    python -X utf8 research/quant/edge/forward.py      # -> research/quant/edge/forward.json (+ trades_all.csv.gz for parts 2-3)
Inputs (made by replay_fresh.py / the LIT rerun, read-only): lit_rows_all.json (tools/lit_final.run on today's bars, live_model.json
"lit"), research/anatomy/trades_atlas.json (the stored ATLAS book to 2026-10-13) + replay_atlas.json (engine/second.run after it).
Live: tools/web_public/trading/trades.json src=live (public file; bot + day + time only are used, no account ids are written).
"""
from __future__ import annotations

import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ET = ZoneInfo("America/New_York")
WINDOWS = {"2021-11..2025-12": ("2021-10-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"),
           "2026 Jul 1-Oct 16": ("2026-07-01", "2026-10-16"), "FRESH Oct 17-Dec 17": ("2026-10-17", "2026-12-17")}
LAST = "2026-12-17"


def _j(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as fh:
        return json.load(fh)


def trades() -> pd.DataFrame:
    L = _j("research/quant/edge/lit_rows_all.json")
    lit = pd.DataFrame({"bot": "LIT", "day": [t["day"] for t in L], "entry_t": [int(t["entry_t"]) for t in L],
                        "dir": [1 if t["side"] == "LONG" else -1 for t in L], "r": [float(t["r"]) for t in L],
                        "usd": [float(t["pnl"]) for t in L], "risk_pts": [float(t["risk_pts"]) for t in L],
                        "entry": [float(t["entry"]) for t in L], "exit": [t["exit"] for t in L], "member": ""})
    A = _j("research/anatomy/trades_atlas.json")
    c = A["cols"]
    a0 = pd.DataFrame([dict(zip(c, r)) for r in A["rows"]])
    R = _j("research/quant/edge/replay_atlas.json")["trades"]
    a1 = pd.DataFrame(R)
    at = pd.concat([
        pd.DataFrame({"bot": "ATLAS", "day": a0["day"], "entry_t": a0["entry_t"].astype(int), "dir": a0["dir"].astype(int),
                      "r": a0["r"].astype(float), "usd": a0["usd"].astype(float), "risk_pts": a0["risk_pts"].astype(float),
                      "entry": np.nan, "exit": a0["exit"], "member": a0["member"]}),
        pd.DataFrame({"bot": "ATLAS", "day": a1["day"], "entry_t": a1["entry_t"].astype(int), "dir": a1["dir"].astype(int),
                      "r": a1["r"].astype(float), "usd": a1["usd"].astype(float),
                      "risk_pts": (a1["stop"].astype(float) - a1["entry"].astype(float)).abs(),
                      "entry": a1["entry"].astype(float), "exit": a1["exit_kind"], "member": a1["member"]})], ignore_index=True)
    T = pd.concat([lit, at], ignore_index=True)
    T = T[T["day"] <= LAST].sort_values(["bot", "entry_t"]).reset_index(drop=True)
    return T


def sessions() -> list:
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"), usecols=["time"])
    days = pd.to_datetime(d["time"], unit="s").dt.strftime("%Y-%m-%d")
    return sorted(x for x in days if pd.Timestamp(x).weekday() < 5)


def max_dd(x):
    e = np.cumsum(np.asarray(x, float))
    return float((np.maximum.accumulate(np.concatenate([[0.0], e]))[1:] - e).max()) if len(e) else 0.0


def stats(t: pd.DataFrame, a: str, b: str) -> dict:
    days = pd.bdate_range(a, min(b, LAST))
    weeks, months = len(days) / 5.0, len(days) / 21.0
    u, r = t["usd"].values, t["r"].values
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    return {"trades": int(len(t)), "per_week": round(len(t) / weeks, 2), "win_pct": round(100 * float((u > 0).mean()), 1) if len(t) else None,
            "pf": round(float(gw / gl), 2) if gl > 0 else None, "net_usd": round(float(u.sum())), "usd_month": round(float(u.sum()) / months),
            "max_dd_usd": round(max_dd(u)), "avg_r": round(float(r.mean()), 3) if len(t) else None, "sum_r": round(float(r.sum()), 2)}


def live_trades() -> pd.DataFrame:
    d = _j("tools/web_public/trading/trades.json")
    rows = [t for t in d["trades"] if t.get("src") == "live"]
    L = pd.DataFrame([{"bot": t["bot"], "day": t["day"], "t": int(t["t"]), "dir": 1 if t["side"] == "LONG" else -1,
                       "r": float(t["r"]), "usd": float(t["usd"]), "k": t.get("k"), "m": t.get("m") or ""} for t in rows])
    # one signal can fill on several accounts: one row per bot + entry minute + side (R averaged; accounts are not written anywhere)
    g = L.groupby(["bot", "day", "t", "dir"], as_index=False).agg(r=("r", "mean"), usd=("usd", "sum"), fills=("r", "size"),
                                                                  k=("k", "first"), m=("m", "first"))
    return g.sort_values("t").reset_index(drop=True), d.get("upto", {})


def match(T: pd.DataFrame, LV: pd.DataFrame, a: str, b: str, tol=1800) -> dict:
    out = {}
    for bot in ("LIT", "ATLAS"):
        rp = T[(T["bot"] == bot) & (T["day"] >= a) & (T["day"] <= b)]
        lv = LV[(LV["bot"] == bot) & (LV["day"] >= a) & (LV["day"] <= b)]
        used, pairs, miss_live = set(), [], []
        for _, x in lv.iterrows():
            c = rp[(rp["day"] == x["day"]) & ((rp["entry_t"] - x["t"]).abs() <= tol)]
            c = c[~c.index.isin(used)]
            if len(c):
                j = (c["entry_t"] - x["t"]).abs().idxmin()
                used.add(j)
                y = rp.loc[j]
                pairs.append({"day": x["day"], "live_min": int(x["t"] // 60 % 1440), "replay_min": int(y["entry_t"] // 60 % 1440),
                              "same_dir": bool(int(y["dir"]) == int(x["dir"])), "r_live": round(float(x["r"]), 3),
                              "r_replay": round(float(y["r"]), 3), "r_gap": round(float(x["r"] - y["r"]), 3),
                              "exit_live": x["k"], "exit_replay": str(y["exit"])})
            else:
                miss_live.append({"day": x["day"], "dir": int(x["dir"]), "r_live": round(float(x["r"]), 3), "exit": x["k"]})
        only_replay = [{"day": r_["day"], "dir": int(r_["dir"]), "r_replay": round(float(r_["r"]), 3), "exit": str(r_["exit"])}
                       for j, r_ in rp.iterrows() if j not in used]
        gaps = [p["r_gap"] for p in pairs if p["same_dir"]]
        out[bot] = {"window": [a, b], "live_signals": int(len(lv)), "replay_trades": int(len(rp)), "matched": len(pairs),
                    "same_dir": sum(p["same_dir"] for p in pairs),
                    "mean_r_gap_live_minus_replay": round(float(np.mean(gaps)), 3) if gaps else None,
                    "median_r_gap": round(float(np.median(gaps)), 3) if gaps else None,
                    "sum_r_live_matched": round(sum(p["r_live"] for p in pairs), 2), "sum_r_replay_matched": round(sum(p["r_replay"] for p in pairs), 2),
                    "sum_r_live_all": round(float(lv["r"].sum()), 2), "sum_r_replay_all": round(float(rp["r"].sum()), 2),
                    "pairs": pairs, "live_not_in_replay": miss_live, "replay_not_in_live": only_replay}
    return out


def main():
    T = trades()
    T.to_csv(os.path.join(HERE, "trades_all.csv.gz"), index=False)
    res = {"built": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "data_to": LAST,
           "size": "LIT: base rule $800 risk up to a 20-pt stop (max 40 micros); ATLAS: fixed $250 a trade. Costs in (1 tick + commission).",
           "windows": {}}
    for bot in ("LIT", "ATLAS"):
        res["windows"][bot] = {w: stats(T[(T["bot"] == bot) & (T["day"] >= a) & (T["day"] <= b)], a, b) for w, (a, b) in WINDOWS.items()}
    LV, upto = live_trades()
    a = "2026-10-17"
    b = min(upto.get("live_lit", LAST), LAST)
    res["live_upto"] = {k: v for k, v in upto.items() if k.startswith("live")}
    res["live_vs_replay"] = match(T, LV, a, max(b, upto.get("live_atlas", b)))
    res["live_windows"] = {bot: stats(LV[LV["bot"] == bot].assign(usd=lambda x: x["r"]), a, b) for bot in ("LIT", "ATLAS")}
    with open(os.path.join(HERE, "forward.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    for bot in ("LIT", "ATLAS"):
        print(bot)
        for w, s in res["windows"][bot].items():
            print(f"  {w:22s} {s}")
        m = res["live_vs_replay"][bot]
        print("  live:", {k: v for k, v in m.items() if not isinstance(v, list)})
        for p in m["pairs"]:
            print("    ", p)
        print("   live only:", m["live_not_in_replay"])
        print("   replay only:", m["replay_not_in_live"])


if __name__ == "__main__":
    main()
