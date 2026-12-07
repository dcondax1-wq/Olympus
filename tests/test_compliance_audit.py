"""PROP-RULE COMPLIANCE LEDGER (day-ascA 2026-12-07, ASC-013): tools/compliance_audit.py on fixture days + the published ledger.
    python -X utf8 -m tests.test_compliance_audit
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import compliance_audit as C  # noqa: E402

check = AK.check
T = 1793000000


def tr(day, i, side, usd, ak="z50k", q=2, t=None, dur=600):
    t = t if t is not None else T + i * 86400
    return {"id": f"live.{ak}.{day}.{i}", "day": day, "t": t, "xt": t + dur, "side": side, "src": "live", "usd": usd, "q": q, "ak": ak, "acct": "zlarior", "bot": "LIT"}


def main():
    # opposite-side overlap -> violation
    days, s = C.audit([tr("2026-10-27", 0, "LONG", 100, ak="z50k", t=T), tr("2026-10-27", 1, "SHORT", -50, ak="z25k2", t=T + 100)])
    check("an opposite-side overlap is a violation row", days["2026-10-27"]["violations"] == 1 and any("opposite-side overlap" in f for f in days["2026-10-27"]["flags"]), days)
    # no overlap -> none
    days, s = C.audit([tr("2026-10-27", 0, "LONG", 100, t=T), tr("2026-10-27", 1, "SHORT", -50, t=T + 5000)])
    check("sequential opposite trades are not a hedge", days["2026-10-27"]["violations"] == 0)
    # best day 48% of the funded cycle -> near miss (limit 50%)
    days, s = C.audit([tr("2026-11-02", 0, "LONG", 480, ak="atlas25f"), tr("2026-11-03", 1, "LONG", 260, ak="atlas25f"), tr("2026-11-04", 2, "LONG", 260, ak="atlas25f")])
    a = days["2026-11-04"]["accounts"]["atlas25f"]
    check("best day 48% of the cycle is a near miss, not a hold", a["best_day_pct_of_profit"] == 48 and any(f.startswith("near miss: best day is 48%") for f in a["flags"]) and not any(f.startswith("payout hold") for f in a["flags"]), a)
    days, s = C.audit([tr("2026-11-02", 0, "LONG", 900, ak="atlas25f"), tr("2026-11-03", 1, "LONG", 100, ak="atlas25f")])
    check("best day over 50% is a payout hold (not a violation)", s["payout_hold_days"] >= 1 and s["violations"] == 0)
    # daily loss near miss + pause
    days, s = C.audit([tr("2026-11-02", 0, "LONG", -750, ak="z50k")])
    check("75% of the $1,000 soft daily loss is a near miss", days["2026-11-02"]["accounts"]["z50k"]["dll_used_pct"] == 75 and s["near_misses"] >= 1)
    days, s = C.audit([tr("2026-11-02", 0, "LONG", -1100, ak="z50k")])
    check("a day at the daily loss is a pause, not a fail", any(f.startswith("pause") for f in days["2026-11-02"]["accounts"]["z50k"]["flags"]) and s["violations"] == 0)
    # trailing drawdown: a floor breach on closed trades, a near miss at 25% room
    days, s = C.audit([tr("2026-11-02", 0, "LONG", -750, ak="z25k2", q=1), tr("2026-11-03", 1, "LONG", -100, ak="z25k2", q=1)])
    check("room 15% of the max loss is a near miss", any(f.startswith("near miss: only $") for f in days["2026-11-03"]["accounts"]["z25k2"]["flags"]), days["2026-11-03"]["accounts"]["z25k2"])
    days, s = C.audit([tr("2026-11-02", 0, "LONG", -1000, ak="z25k2", q=1)])
    check("closed profit at the trailing floor is a violation", s["violations"] >= 1)
    # micros
    days, s = C.audit([tr("2026-11-02", 0, "LONG", 10, ak="z25k2", q=21)])
    check("over the max micros is a violation", any("over the max micros" in f for f in days["2026-11-02"]["accounts"]["z25k2"]["flags"]))
    # unknown account + hidden lanes
    days, s = C.audit([tr("2026-11-02", 0, "LONG", 10, ak="mystery"), dict(tr("2026-11-02", 1, "LONG", 99, ak="x"), acct="blitz", bot="BLITZ")])
    check("an account with no rules in the table is 'not measured'; BLITZ is never read", s["not_measured"] == ["mystery"] and "x" not in days["2026-11-02"]["accounts"])
    pub = json.load(open(os.path.join(C.OUT, "summary.json"), encoding="utf-8"))
    allp = "".join(open(os.path.join(C.OUT, f), encoding="utf-8").read() for f in os.listdir(C.OUT))
    check("published ledger: summary + a file per real day, honest limits line, no account ids / BLITZ", pub["days"] == len([f for f in os.listdir(C.OUT) if f != "summary.json"]) and "not measured" in pub["limits"]
          and not re.search(r"MFFU[A-Z]{2,}\d{3,}|blitz", allp, re.I))
    AK.finish()


if __name__ == "__main__":
    main()
