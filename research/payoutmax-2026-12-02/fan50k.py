"""WORKLIST #24 (e2-payout50k 2026-12-03): the funded Builder 50K (and the 25K #2) after the pass: FIRST request at MFFU's
minimum ($500 at $2,600 on the 50K, $250 at $1,350 on the 25K), then the max, vs the MAX every time ($2,000 at $4,100 / $1,000 at
$2,100). PAPER RESEARCH ONLY: reuses payoutmax.py (the same engine, rules, paths and seeds) with the two timings "today"
(= first at the minimum, then the max) and "max"; writes fan50k.json. Changes nothing live.

    python -X utf8 research/payoutmax-2026-12-02/fan50k.py [--n 1000]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import payoutmax as PM  # noqa: E402

OUT = os.path.join(HERE, "fan50k.json")
ACCTS = {"50K": "Builder 50K fresh (LIT)", "25K": "Builder 25K fresh (ATLAS)"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    import logging
    logging.getLogger("engine.sizing").setLevel(logging.ERROR)
    t0 = time.time()
    S = PM.SA.data()["S"]
    BYs = {"atlas": PM.BL.by_mix(("ATLAS",)), "lit": PM.BL.by_mix(("LIT",))}
    paths = {sp: PM.paths(S, sp, a.n, PM.LIFE, seed=20261202 + i) for i, sp in enumerate(PM.SPANS)}
    out = {"n": a.n, "spans": PM.U.SPAN, "rows": {}}
    for short, acct in ACCTS.items():
        A = PM.ACCOUNTS[acct]
        base_pol = PM.policies(acct)["TODAY"]                        # timing "today" = 1st at the minimum, then the max
        out["rows"][short] = {}
        for sp in PM.SPANS:
            r_min = PM.run(BYs[A["by"]], paths[sp], acct, base_pol)
            r_max = PM.run(BYs[A["by"]], paths[sp], acct, {**base_pol, "timing": "max"})
            out["rows"][short][sp] = {"first_at_min": PM.summ(r_min), "max_every_time": PM.summ(r_max, r_min)}
            m, x = out["rows"][short][sp]["first_at_min"], out["rows"][short][sp]["max_every_time"]
            print(f"{short} {sp}: min-first d90 ${m['d90']} life ${m['life12m']} 1st@{m['first_payout_med_sessions']} | "
                  f"max d90 ${x['d90']} life ${x['life12m']} 1st@{x['first_payout_med_sessions']} "
                  f"(diff d90 {x['diff_d90']}±{x['diff_d90_se']}, life {x['diff_life12m']}±{x['diff_life12m_se']}) {time.time() - t0:.0f}s",
                  flush=True)
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
