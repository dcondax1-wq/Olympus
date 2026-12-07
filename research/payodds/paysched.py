"""C. Payout schedule over 6 months (126 sessions): minimum ASAP vs wait for the max vs a threshold X.
PAPER RESEARCH ONLY. Reuses research/payoutmax-2026-12-02 (PM = today's live sizing, MFFU Builder funded rules, Rapid EOD funded
rules; stop after payout 4 on a Builder because the 5th moves it live and puts every other sim account to sleep).
1,000 paths of 5-session blocks per span (2026 H1, 2026 H2 = Jul-Oct, 2021-25), every policy on the SAME paths (paired +-).

    python -X utf8 research/payodds/paysched.py [--n 1000]   -> research/payodds/paysched.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import payoutmax as PMX  # noqa: E402
import week as W  # noqa: E402  (sets the ATLAS funded start to tonight's +$867 / floor -$117)

np, U = C.np, PMX.U
OUT = os.path.join(C.HERE, "paysched.json")
LEN = 126


class PS(PMX.PM):
    """adds threshold policies: 'thrX' = Builder: ask once X sits above the buffer (X >= the $250 minimum), take up to $1,000;
    'rthrX' = Rapid: ask once X sits above the buffer, take it all (keep $0)."""

    def _fast_track(self, day):
        tim = self.pol["timing"]
        if not tim.startswith(("thr", "rthr")) or self.live:
            return super()._fast_track(day)
        x = float(tim.split("thr")[1])
        self.P["ask_above"] = x
        tr = U.Funded._fast_track(self, day)
        if tr["status"] != "ready" or not self.rapid:
            return tr
        tr = dict(tr)
        tr["max_request"] = round(tr["above_buffer"], 2)
        return tr


PMX.PM = PS          # payoutmax.run() builds PM(acct, pol)

POLS = {
    "builder": {
        "TODAY: 1st at the $250 minimum asap, then wait for $1,000": "today",
        "minimum ($250) asap every time": "asap",
        "wait for the $1,000 max every time": "max",
        "threshold $500 above the buffer": "thr500",
        "threshold $750 above the buffer": "thr750",
    },
    "rapid": {
        "TODAY: daily, keep $500 above the $1,100 buffer (ask at $1,000 above)": "keep500",
        "minimum ($500) asap, keep $0": "keep0",
        "wait until $1,000 above the buffer, take it all": "wait1000",
        "wait until $2,000 above the buffer, take it all": "rthr2000",
        "weekly, keep $500": "weekly",
    },
}
ACCTS = ("ATLAS Builder 25K (now: +$883)", "Builder 25K fresh (ATLAS)", "Builder 50K fresh (LIT)", "Rapid EOD 25K fresh (LIT + ATLAS $250)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    t0 = time.time()
    S = PMX.SA.data()["S"]
    BYs = {"atlas": PMX.BL.by_mix(("ATLAS",)), "lit": PMX.BL.by_mix(("LIT",)), "shared": PMX.F25.by_shared()[0]}
    res = {"n": a.n, "sessions": LEN, "rows": {}}
    for i, sp in enumerate(PMX.SPANS):
        P = PMX.paths(S, sp, a.n, LEN, seed=20261207 + i)
        for acct in ACCTS:
            A = PMX.ACCOUNTS[acct]
            rapid = A["plan"] == "rapid25"
            BY = BYs[A["by"]]
            base_pol = {"k": 1.0, "micro": (not rapid) and "ATLAS" in acct, "stop": 4}
            base = None
            for nm, tim in POLS["rapid" if rapid else "builder"].items():
                r = PMX.run(BY, P, acct, {**base_pol, "timing": tim})
                c = r["cash"][:, -1]
                fr = r["first"][~np.isnan(r["first"])]
                row = {"cash_6m": round(float(c.mean())), "cash_6m_p10": round(float(np.percentile(c, 10))),
                       "p_dies_before_1st": round(100.0 * float(np.mean(np.isnan(r["first"]) & r["lost_life"])), 1),
                       "p_dead_6m": round(100.0 * float(r["lost_life"].mean()), 1),
                       "p_no_payout_6m": round(100.0 * float(np.mean(np.isnan(r["first"]))), 1),
                       "first_payout_median_sessions": float(np.median(fr)) if len(fr) else None}
                if base is None:
                    base = c
                else:
                    d = c - base
                    row["diff_vs_today"] = round(float(d.mean()))
                    row["diff_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 1)
                res["rows"].setdefault(acct, {}).setdefault(nm, {})[sp] = row
                print(f"{sp} {acct[:28]:28s} {nm[:44]:44s} ${row['cash_6m']:>6} dead<1st {row['p_dies_before_1st']:>5}% "
                      f"diff {row.get('diff_vs_today', 0):>5} ±{row.get('diff_se', 0)} [{time.time() - t0:.0f}s]", flush=True)
        json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
