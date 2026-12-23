"""results.json -> RESULT_TABLE.md (every rule x account row; cells = 2026 Jan-Jun / 2026 Jul-Dec / 2021-25)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "results.json")))
R, S = r["results"], ["2026H1", "2026H2", "2021-25"]
NAMES = {"LIVE": "live (today)", "DL1": "daily loss stop 1R", "DL2": "daily loss stop 2R", "MX1": "max 1 trade/day", "MX2": "max 2 trades/day",
         "WIN1": "stop after 1st win", "HALF": "half size after 2 losses", "APLUS": "x1.5 on A+ only", "SCALE": "half off at 1R + BE",
         "TIME": "60-min time stop", "VOL": "VIX-scaled size"}
ACC = {"B50": "Builder 50K combo", "B25": "Builder 25K combo", "R25": "Rapid EOD 25K"}
f = lambda xs: " / ".join(xs)
L = ["| account | rule | trades/wk | PF | net $ (walk) | max DD $ | eval pass % (60 d) | days to pass | blow % (60 d) | days to 1st payout | payout $/month | vs live $/month | beats live? |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for a in ACC:
    for k in NAMES:
        c = [R[s]["cells"][f"{k}|{a}"] for s in S]
        d = [R[s]["diff"].get(f"{k}|{a}", {}).get("diff") for s in S]
        v = r["verdict"].get(f"{k}|{a}")
        L.append(f"| {ACC[a]} | {NAMES[k]} | " + " | ".join([
            f([str(x["walk"]["trades_week"]) for x in c]), f([str(x["walk"]["pf"]) for x in c]),
            f([f"${x['walk']['net_cash']:,}" for x in c]), f([f"${x['walk']['max_dd']:,}" for x in c]),
            f([str(x["pass_pct"]) for x in c]), f([str(x["days_pass"]) for x in c]), f([str(x["blow_pct"]) for x in c]),
            f([str(x["days_first_payout"]) for x in c]), f([f"${x['usd_month']:,}" for x in c]),
            "-" if k == "LIVE" else f([f"{y:+.0f}" for y in d]),
            "-" if k == "LIVE" else ("YES" if v["beats_live"] else "no")]) + " |")
open(os.path.join(HERE, "RESULT_TABLE.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:3]))
