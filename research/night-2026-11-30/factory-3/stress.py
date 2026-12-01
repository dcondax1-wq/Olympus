"""Post-run adversarial checks on the picked variants (no new pick): +1 tick each side costs, per-year net, avg stop size."""
import json, os, sys
from collections import defaultdict
REPO = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
LANE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools", "factory")); sys.path.insert(0, REPO); os.chdir(REPO)
import core as K
import numpy as np
out = {}
for name in ("f3_school_run", "f3_valentini_trend", "f3_raschke_8020", "f3_raschke_anti"):
    card = json.load(open(os.path.join(LANE, "cards", name, "card.json")))
    mod, D = K.load_spec(os.path.join(LANE, "specs", name + ".py"))
    ctxs = K.contexts(D["symbol"], D["tf"])
    res = {}
    for vi, params in enumerate(D["variants"]):
        row = {}
        for label, es, xs in (("base", D["entry_slip_ticks"], 2), ("plus1tick", D["entry_slip_ticks"] + 1, 3)):
            K.STOP_SLIP_TICKS = xs
            r = K.run_variant(mod, {**D, "entry_slip_ticks": es}, params, ctxs, check_lookahead=False)
            T = r["trades"]
            row[label] = {sp: {k: K.stats(T, K.split_dates(ctxs, sp))[k] for k in ("trades", "per_week", "pf", "net", "per_month", "max_dd")}
                          for sp in ("PICK", "CHECK", "REF")}
            if label == "base":
                yr = defaultdict(float)
                for t in T:
                    yr[t["date"][:4]] += t["usd"]
                row["by_year"] = {y: round(v) for y, v in sorted(yr.items())}
                row["avg_risk_pts"] = round(float(np.mean([t["risk_pts"] for t in T])), 1) if T else None
                row["avg_qty"] = round(float(np.mean([t["qty"] for t in T])), 1) if T else None
                row["cost_share_R"] = round(float(np.mean([t["qty"] * (K.COMM + (es + xs) * 0.25 * 2) / 250 for t in T])), 3) if T else None
        K.STOP_SLIP_TICKS = 2
        res[f"v{vi}"] = {"params": params, **row}
    out[name] = {"picked": card["picked"], "variants": res}
    p = res[f"v{card['picked']}"]
    print(name, "picked", card["picked"], "| base", {s: (v["net"], v["pf"]) for s, v in p["base"].items()},
          "| +1tick", {s: (v["net"], v["pf"]) for s, v in p["plus1tick"].items()}, "| years", p["by_year"],
          "| risk pts", p["avg_risk_pts"], "qty", p["avg_qty"], "cost R", p["cost_share_R"])
    for vk, v in res.items():
        print("   ", vk, v["params"], {s: (x["net"], x["pf"], x["per_week"]) for s, x in v["base"].items()})
json.dump(out, open(os.path.join(LANE, "stress.json"), "w"), indent=1)
