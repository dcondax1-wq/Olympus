"""s-fillcost, AFTER THE FACT: does one odd fill make the number, and does waiting out the first rush pay at the real cost? -> after.json"""
import copy
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure as M  # noqa: E402
import variants as V  # noqa: E402

E = M.E


def main():
    lab = V.Lab("NQ", "1m")
    S, (X, NY) = M.live(lab.P), M.crowd(lab)
    head = lambda s: float(M.fit(np.array([q["y"] for q in s]), np.array([q["x"] for q in s]), np.array([q["ny"] for q in s]), X, NY)[0])
    loo = [round(head(S[:i] + S[i + 1:]), 1) for i in range(len(S))]
    late = copy.deepcopy(S)
    late[-1]["y"] = min(late[-1]["lane"].values())        # Dec 22 without the account whose order went out late
    res = {"headline": round(head(S), 1), "leave_one_signal_out": [min(loo), max(loo)], "without_the_one_late_order": round(head(late), 1),
           "same_signal_spread_between_accounts_median": round(float(np.median([np.ptp(list(s["lane"].values())) for s in S if len(s["lane"]) > 1])), 1)}
    # market order N minutes later, 2 ticks (a calm market order), against today's 8 ticks
    base = lab.run("BASE", 8)
    res["wait"] = {"today_8_ticks": {n: E.stats(E.book(base), a, z)["month"] for n, a, z in V.PER[1:3]}}
    for m in (1, 2):
        rows = []
        for n, s in enumerate(lab.sig):
            i0, i = lab.P.at(s["entry_t"]), lab.P.at(s["entry_t"] + 60 * m)
            if i < len(lab.P.t) and lab.alive(s, i0, i):
                t = lab.one("BASE", {**s, "entry_t": int(lab.P.t[i])}, 2)
                if t:
                    rows.append({**t, "n": n})
        res["wait"][f"{m}_min_later_2_ticks"] = {n: E.stats(E.book(rows), a, z)["month"] for n, a, z in V.PER[1:3]}
    b = E.book(base)
    x = [t for t in b if t["day"] >= "2026-01-01"]
    res["trades_a_month_2026"] = round(len(x) / 11.7, 1)
    json.dump(res, open(os.path.join(HERE, "after.json"), "w"), indent=1)
    print(json.dumps(res, indent=0))


if __name__ == "__main__":
    main()
