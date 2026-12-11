"""Descriptive only (not a rule): after a MACD loser is stopped, how often does price then run +1R / +2R in the trade's
direction (from the ORIGINAL entry) within 60 / 120 min, same session? Writes after_stop.json."""
import csv, json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import numpy as np
import lit_run as LR
NY = ZoneInfo("America/New_York")
M = LR.E.ctx()["M"]
L = list(csv.DictReader(open(os.path.join(HERE, "ledger.csv"), encoding="utf-8")))
res = {}
for sp, a, b in (("12mo", "2025-12-01", "2026-12-31"), ("2021-25", "2021-11-01", "2025-12-31")):
    F = [f for f in L if a <= f["day"] <= b and float(f["usd"]) <= 0 and f["exit_raw"] == "stop"]
    c = {"stopped": len(F)}
    for W in (60, 120):
        for R in (1, 2):
            n = 0
            for f in F:
                t = int(dt.datetime.strptime(f["entry_t"], "%Y-%m-%d %H:%M").replace(tzinfo=NY).timestamp()) + 60 * int(f["minutes_held"])
                i = int(np.searchsorted(M.t, t // 300 * 300)); d = int(f["side"]); e = float(f["entry"]); r = float(f["risk_pts"])
                k = M.day_of[i]; j = i + W // 5
                seg = range(i, min(j, M.n))
                seg = [q for q in seg if M.day_of[q] == k]
                if not seg:
                    continue
                best = (M.h[seg].max() - e) if d > 0 else (e - M.l[seg].min())
                n += best >= R * r
            c[f"+{R}R_in_{W}m"] = round(100 * n / max(1, len(F)), 1)
    res[sp] = c
json.dump(res, open(os.path.join(HERE, "after_stop.json"), "w"), indent=1)
print(res)
