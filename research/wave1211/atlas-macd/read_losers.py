"""The 20 biggest MACD losers of the 12 months (2025-12-01..2026-12-03), bar by bar in R (no raw prices).
Run after run_autopsy.py:  python -X utf8 research/wave1211/atlas-macd/read_losers.py  -> losers20.json"""
import csv, json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
import numpy as np
from engine import lit
from tools import second_md as SM
NY = ZoneInfo("America/New_York")
L = list(csv.DictReader(open(os.path.join(HERE, "ledger.csv"), encoding="utf-8")))
L = [f for f in L if f["day"] >= "2025-12-01" and float(f["usd"]) <= 0]
L.sort(key=lambda f: float(f["usd"]))
L = L[:20]
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import lit_run as LR
M = LR.E.ctx()["M"]
out = []
for f in L:
    t = int(dt.datetime.strptime(f["entry_t"], "%Y-%m-%d %H:%M").replace(tzinfo=NY).timestamp())
    i = int(np.searchsorted(M.t, t // 300 * 300))
    e, r, d = float(f["entry"]), float(f["risk_pts"]), int(f["side"])
    seq = []
    for k in range(i - 6, min(i + 12, M.n)):
        seq.append([round((M.h[k] - e) * d / r if d > 0 else (M.l[k] - e) * d / r, 2),
                    round((M.l[k] - e) * d / r if d > 0 else (M.h[k] - e) * d / r, 2), round((M.c[k] - e) * d / r, 2)])
    keep = ("id", "side", "usd", "risk_pts", "stop_vs_atr", "sweep_to_signal_bars", "adx14_5m", "room_to_next_level_R", "next_level",
            "htf_trend_1h", "htf_trend_1d", "ema50_1h_dist_x", "div_str", "overshoot_atr", "mfe_R", "minutes_held", "exit_raw",
            "cause", "path", "session", "vix")
    out.append({k: f[k] for k in keep} | {"bars_R_fav_adv_close_from_-6": seq})
json.dump(out, open(os.path.join(HERE, "losers20.json"), "w"), indent=1)
for o in out:
    print(o["id"], o["side"], o["usd"], "stopATR", o["stop_vs_atr"], "late", o["sweep_to_signal_bars"], "adx", o["adx14_5m"], "room", o["room_to_next_level_R"], o["next_level"],
          "tr1h/1d", o["htf_trend_1h"], o["htf_trend_1d"], "e50x", o["ema50_1h_dist_x"], "div", o["div_str"], "mfe", o["mfe_R"], o["minutes_held"], "min", o["exit_raw"], o["cause"], o["path"])
    print("   after entry (close R):", [b[2] for b in o["bars_R_fav_adv_close_from_-6"][6:]])
