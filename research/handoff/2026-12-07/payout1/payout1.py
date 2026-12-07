"""ASC-006: ATLAS first payout at $1,350 (today: the $250 MFFU minimum asap) vs $1,600 ($500 above the $1,100 buffer).
PAPER RESEARCH ONLY: changes nothing live. Re-runs the payodds payout-schedule engine (research/payodds/paysched.py ->
research/payoutmax-2026-12-02) for the ATLAS funded account only, from today's state (+$867, floor -$117: unchanged on the
2026-12-07 15:05 ET board), on the SAME 1,000 block-bootstrap paths per span (paired), and adds what the card needs:
the odds of reaching each first payout, when, how big, and the odds the account dies while waiting.

    PAYOUT1_ROOT=<full checkout> python -X utf8 research/handoff/2026-12-07/payout1/payout1.py [--n 1000]
        -> research/handoff/2026-12-07/payout1/payout1.json   (needs data/ + research/payodds + research/payoutmax-2026-12-02)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("PAYOUT1_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "payodds"))
os.chdir(ROOT)
import paysched as PS  # noqa: E402  (imports week.py: ATLAS start = +$867, floor -$117, earlier best day $634)

np, PMX = PS.np, PS.PMX
OUT = os.path.join(HERE, "payout1.json")
POLS = {"A: $1,350 (today: ask the $250 minimum asap)": "today", "B: $1,600 (ask once $500 sits above the buffer)": "thr500"}
ACCT = PS.ACCTS[0]                       # "ATLAS Builder 25K (now: ...)" = today's ATLAS state from week.py


def run(BY, P, pol):
    """payoutmax.run, plus the first payout's size and the session it lands (owner's cash after the 80% split)."""
    n = len(P)
    first = np.full(n, np.nan)
    first_amt = np.full(n, np.nan)
    dead_before_1st = np.zeros(n, bool)
    cash = np.zeros(n)
    for i, seq in enumerate(P):
        f = PMX.PM(ACCT, pol)
        c, npay = 0.0, 0
        for kk, si in enumerate(seq):
            ev, x = f.step(BY[si])
            if ev in ("paid", "grad"):
                c += x
                npay += 1
                if np.isnan(first[i]):
                    first[i], first_amt[i] = kk + 1, x
            if ev == "lost" and npay == 0:
                dead_before_1st[i] = True
            if f.state != "on":
                break
            if not f.live and npay >= 4:
                break                            # payout 4 taken: close (today's rule, as payoutmax)
        cash[i] = c
    return {"first": first, "first_amt": first_amt, "dead_before_1st": dead_before_1st, "cash": cash}


def summ(r, base=None):
    fr = r["first"]
    got = ~np.isnan(fr)
    row = {"p_first_payout_6m": round(100.0 * got.mean(), 1),
           "p_first_within_10_sessions": round(100.0 * np.mean(got & (fr <= 10)), 1),
           "p_first_within_20_sessions": round(100.0 * np.mean(got & (fr <= 20)), 1),
           "first_sessions_median": float(np.median(fr[got])) if got.any() else None,
           "first_to_owner_median": round(float(np.median(r["first_amt"][got]))) if got.any() else None,
           "p_dies_before_1st": round(100.0 * r["dead_before_1st"].mean(), 1),
           "cash_6m_mean": round(float(r["cash"].mean())), "cash_6m_p10": round(float(np.percentile(r["cash"], 10)))}
    if base is not None:
        d = r["cash"] - base["cash"]
        row["diff_vs_A_mean"] = round(float(d.mean()))
        row["diff_vs_A_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 1)
    return row


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    t0 = time.time()
    S = PMX.SA.data()["S"]
    BY = PMX.BL.by_mix(("ATLAS",))
    out = {"made": time.strftime("%Y-%m-%d %H:%M"), "n": a.n, "sessions": PS.LEN, "account": ACCT,
           "state": PS.W.ATLAS_NOW, "prior_best_day": PS.W.PRIOR_BEST,
           "spans": {"H1": "2026 Jan-Jun", "H2": "2026 Jul-Oct 16", "REF": "2021-25 (bad-case reference)"}, "rows": {}}
    for i, sp in enumerate(PMX.SPANS):
        P = PMX.paths(S, sp, a.n, PS.LEN, seed=20261207 + i)      # the same seeds as paysched.py: same paths
        base = None
        for nm, tim in POLS.items():
            pol = {"k": 1.0, "micro": True, "stop": 4, "timing": tim}
            r = run(BY, P, pol)
            out["rows"].setdefault(nm, {})[sp] = summ(r, base)
            base = base or r
            print(sp, nm[:40], out["rows"][nm][sp], f"[{time.time() - t0:.0f}s]", flush=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("->", OUT)


if __name__ == "__main__":
    main()
