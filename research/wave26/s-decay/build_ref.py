"""detect.json (+ the 2026 trades) -> pulse_ref.json, what tools/strategy_pulse.py reads. Run after detect.py, honest.py and restart.py."""
import json, os
import numpy as np
import core as C
SP = C.SP
START = "2026-01-01"


def main():
    D = json.load(open(os.path.join(C.HERE, "detect.json")))
    pick = "CUSUM_WIN"
    a, b = D["detectors"][f"{pick}|10"], D["detectors"][f"{pick}|20"]
    HN = json.load(open(os.path.join(C.HERE, "honest.json")))
    RS = json.load(open(os.path.join(C.HERE, "restart.json")))
    X = C.xteam()
    t, _, _ = X.R.load(True)
    t = t[(t.bot == "atlas") & (t.day >= START)]
    rows = [{"day": r.day, "entry_t": int(r.entry_t), "exit_t": int(r.exit_t), "r": round((r.usd - C.SLIP) / r.su, 3)} for r in t.itertuples()]
    # the table has a hole Oct 14-25: filled from the nightly replay (research/strats_refresh/atlas.json), same rules
    f = json.load(open(os.path.join(C.ROOT, "research", "strats_refresh", "atlas.json")))
    lo, hi = X.R.ATLAS_GAP
    rows += [{"day": x["day"], "entry_t": int(x["entry_t"]), "exit_t": int(x["exit_t"]), "r": round(SP.net_r(x["r"], abs(x["entry"] - x["stop"])), 3)}
             for x in f["trades"] if lo <= x["day"] <= hi]
    rows = SP.one_at_a_time(rows)
    ref = {"v": 1, "made_by": "research/wave26/s-decay/build_ref.py", "model": D["model"],
           "alarm": {"detector": pick, "red": a["line"], "amber": b["line"], "median_days": a["DEAD_ch"]["median_days"], "in63": a["DEAD_ch"]["in63"], "false_h1": a["GOOD_H1"], "false_h2": a["GOOD_H2"],
                     "do": "do not buy a new eval or replace a lost account. Keep the accounts you have as they are."},
           "slow": {"model": HN["model50"], "detector": pick, "red": HN[f"50|{pick}"]["line"], "median_days": HN[f"50|{pick}"]["median_dead"], "in126": HN[f"50|{pick}"]["dead_126"],
                    "false_126": HN[f"50|{pick}"]["false_126"]},
           "restart": {"red": RS["line"], "median_days": RS["like Jul-Dec 2026"]["median_days"], "wrong126": RS["dead"]["in126"]},
           "history": {"from": START, "to": max(t.day), "rows": [[x["day"], x["entry_t"], x["exit_t"], x["r"]] for x in rows]}}
    with open(os.path.join(C.HERE, "pulse_ref.json"), "w") as fh:
        fh.write(json.dumps(ref, separators=(",", ":")).replace('"history"', '\n"history"') + "\n")
    print(len(rows), ref["alarm"])


if __name__ == "__main__":
    main()
