"""A. THIS WEEK (Mon Dec 7 - Fri Dec 11 2026) odds, from every real 5-session window of history. PAPER RESEARCH ONLY.

Every account starts from tonight's balances (2026-12-06, board / STATE) and trades 5 real consecutive sessions of history at
today's live sizing, costs in. One window = one possible week; all accounts see the SAME window (they are correlated).
Windows: every start day in 2026 (Jan 2 - Oct 16) and in 2021-11..2025-12, plus the CME roll weeks only (Dec 7-11 is a roll
week: the bot rolls NQ to the March contract this week).

    python -X utf8 research/payodds/week.py   -> research/payodds/week.json
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import payoutmax as PMX  # noqa: E402

np = C.np
OUT = os.path.join(C.HERE, "week.json")

# ---- tonight's state (2026-12-06; profit = balance - start)
ATLAS_NOW = {"bal": 867.0, "floor": -117.0, "peak": 883.0}     # room to floor $984 -> floor = 867 - 984
FIRST_LINE = 1350.0                                          # $1,100 buffer + $250 minimum request
PRIOR_BEST = 634.0                                           # biggest earlier day of this cycle (11-30 ATLAS target, LEDGER)
EVALS = {   # name: key, book, bal, peak, floor, session no, traded days, best day   (target: B50 3,000; B25 1,500; R25 1,500)
    "Zlarior 50K eval": ("B50", "B09 LIT eval, LIT + ATLAS once funded", 1927.0, 2079.0, 79.0, 35, 20, 900.0),
    "Zlarior 25K #2 eval": ("B25", "B01 LIT only", 697.0, 882.0, -118.0, 15, 8, 400.0),
    "Rapid EOD 25K #1": ("R25", "B03 LIT + ATLAS first-come", 386.0, 471.0, -529.0, 10, 6, 304.0),
    "Rapid EOD 25K #2": ("R25", "B03 LIT + ATLAS first-come", 19.0, 19.0, -981.0, 3, 2, 19.0),
}


class NoPay(PMX.PM):
    """ATLAS funded at today's live sizing; payouts are judged here (not taken) so the week's balance path stays whole."""

    def _fast_track(self, day):
        return {"status": "building", "above_buffer": 0.0, "max_request": 0.0, "cycle_days": len(self.cyc)}


ACCT = "ATLAS Builder 25K (now: +$883)"
PMX.ACCOUNTS[ACCT] = {**PMX.ACCOUNTS[ACCT], "start": {**ATLAS_NOW, "cyc": [PRIOR_BEST, 233.0]}}
POL = {"k": 1.0, "timing": "today", "micro": True, "stop": 4}


def atlas_week(BY, win):
    f = NoPay(ACCT, POL)
    p0 = f.bal
    days, req_day, lost = [], None, False
    for j, si in enumerate(win):
        b0 = f.bal
        ev, _ = f.step(BY[si])
        if ev == "lost":
            lost = True
            days.append(f.bal - b0)
            break
        d = f.bal - b0
        days.append(d)
        traded = [x for x in days if abs(x) > 1e-9]
        prof = f.bal
        best = max([PRIOR_BEST] + traded)
        if req_day is None and prof >= FIRST_LINE and best <= 0.5 * prof + 1e-9:
            req_day = j + 1
    wk = sum(days)
    traded = [x for x in days if abs(x) > 1e-9]
    literal = wk >= FIRST_LINE - p0 and len(traded) >= 2 and max(traded) <= 0.5 * wk + 1e-9
    return {"req": req_day is not None, "req_day": req_day, "lost": lost, "net": wk, "literal": bool(literal and not lost),
            "fri_ok": (not lost) and f.bal >= FIRST_LINE, "ntr": len(traded)}


def eval_week(nm, win):
    key, book, bal, peak, floor, s, dtr, best = EVALS[nm]
    sp, e = C.eval_now(key, book, bal, peak, floor, s, dtr, best)
    b0 = e.bal
    for si in win:
        r = C.ev_step(sp, e, si)
        if r == "pass":
            return "pass", e.bal - b0
        if r in ("fail", "stuck"):
            return "fail", e.bal - b0
    return "open", e.bal - b0


def stats(rows):
    n = len(rows)
    out = {"windows": n}
    A = [r["atlas"] for r in rows]
    out["ATLAS payout requestable by Fri (MFFU rule)"] = 100.0 * np.mean([a["req"] for a in A])
    out["ATLAS week literal (>= $483, 2+ days, best <= 50% of week)"] = 100.0 * np.mean([a["literal"] for a in A])
    out["ATLAS blown"] = 100.0 * np.mean([a["lost"] for a in A])
    out["ATLAS week net mean $"] = float(np.mean([a["net"] for a in A]))
    out["ATLAS week net p10 / p50 / p90 $"] = [float(np.percentile([a["net"] for a in A], q)) for q in (10, 50, 90)]
    out["ATLAS no trade all week"] = 100.0 * np.mean([a["ntr"] == 0 for a in A])
    for nm in EVALS:
        o = [r[nm][0] for r in rows]
        out[f"{nm} pass"] = 100.0 * np.mean([x == "pass" for x in o])
        out[f"{nm} fail"] = 100.0 * np.mean([x == "fail" for x in o])
        out[f"{nm} week net mean $"] = float(np.mean([r[nm][1] for r in rows]))
    out["2+ accounts dead same week"] = 100.0 * np.mean([(r["atlas"]["lost"] + sum(r[nm][0] == "fail" for nm in EVALS)) >= 2 for r in rows])
    out["any good news (payout or a pass)"] = 100.0 * np.mean([r["atlas"]["req"] or any(r[nm][0] == "pass" for nm in EVALS) for r in rows])
    return {k: (round(v, 1) if isinstance(v, float) else ([round(x) for x in v] if isinstance(v, list) else v)) for k, v in out.items()}


def main():
    S = C.sessions()
    S2 = PMX.BL.SA.data()["S"]
    assert list(S) == list(S2), "session lists differ"
    BY = PMX.BL.by_mix(("ATLAS",))
    rolls = C.roll_mondays(S)
    res = {"state": {"ATLAS": ATLAS_NOW, "evals": EVALS}, "rows": {}}
    groups = {}
    for span in ("2026", "2021-25"):
        a, z = C.span_ix(S, span)
        groups[span] = list(range(a, z - 4))
        groups[span + " roll weeks"] = [m for m in rolls if a <= m < z - 4]
    groups["all roll weeks 2021-26"] = [m for m in rolls if m + 5 <= len(S)]
    cache = {}
    for g, starts in groups.items():
        rows = []
        for b in starts:
            if b not in cache:
                win = list(range(b, b + 5))
                r = {"atlas": atlas_week(BY, win)}
                for nm in EVALS:
                    r[nm] = eval_week(nm, win)
                cache[b] = r
            rows.append(cache[b])
        res["rows"][g] = stats(rows)
        print(g, json.dumps(res["rows"][g]), flush=True)
    res["roll_week_dates"] = [S[m] for m in rolls]
    json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
