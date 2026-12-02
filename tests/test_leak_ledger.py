"""tools/leak_ledger.py (find-leak-ledger 2026-12-02): every live-vs-backtest $ in one bucket, totals, top 5, the phone card.
Fake source files only (tmp dir), no network, nothing written outside tmp.

    python -X utf8 -m tests.test_leak_ledger
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import leak_ledger as LL  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


def w(tmp, name, obj):
    p = os.path.join(tmp, name)
    with open(p, "w", encoding="utf-8") as fh:
        if isinstance(obj, list):
            fh.write("".join(json.dumps(x) + "\n" for x in obj))
        else:
            json.dump(obj, fh)
    return p


def fixture(tmp):
    livegap = {"bars_to": "2026-11-20", "rows": [
        {"account": "z50k", "day": "2026-10-27", "twin_trades": 1, "live_trades": 0, "diffs": [
            {"kind": "MISSED", "usd": 689.5, "when": "Tue Oct 27 06:12", "bot": "LIT",
             "detail": "MISSED: every MFFU order went to an account Name without the 'R': NinjaTrader refused (fixed)"}]},
        {"account": "z50k", "day": "2026-11-10", "twin_trades": 1, "live_trades": 0, "diffs": [   # the audit owns this day
            {"kind": "MISSED", "usd": 347.7, "when": "Tue Nov 10 03:33", "bot": "LIT", "detail": "MISSED: PC BOT OFF"}]}]}
    missed = {"from": "2026-11-01", "rows": [
        {"account": "Zlarior 50K", "day": "2026-11-03", "when": "Tue Nov 03 15:39", "lane": "LIT", "twin_usd": 54.14,
         "live_usd": 0.0, "cause": "not armed (re-set up by hand)", "evidence": "re-armed 20:51"},
        {"account": "Zlarior 50K", "day": "2026-11-10", "when": "Tue Nov 10 03:33", "lane": "LIT", "twin_usd": -347.56,
         "live_usd": 0.0, "cause": "PC bot off"},
        {"account": "ATLAS 25K (eval Nov 6-17, funded from Nov 18)", "day": "2026-11-27", "when": "Fri Nov 27 10:10", "lane": "ATLAS",
         "twin_usd": 302.26, "live_usd": 0.0, "cause": "BUG: STARTUP DISARMED all day: a torn NinjaTrader state file"},
        {"account": "Zlarior 25K #2 (ATLAS combo)", "day": "2026-11-27", "when": "Fri Nov 27 10:10", "lane": "ATLAS combo",
         "twin_usd": 302.26, "live_usd": 0.0, "cause": "BUG: STARTUP DISARMED all day (the same torn-state hold)"},
        {"account": "Zlarior 50K (ATLAS combo)", "day": "2026-11-30", "when": "Mon Nov 30 11:25", "lane": "ATLAS combo",
         "twin_usd": -140.4, "live_usd": 0.0, "cause": "one position by rule (the account's twin held a trade too)"},
        {"account": "ATLAS 25K", "day": "2026-11-18", "when": "Wed Nov 18 04:50", "lane": "ATLAS", "twin_usd": -116.55,
         "live_usd": -112.8, "cause": "live = the lane's twin"}]}
    evidence = {"rows": [{"day": "2026-12-02", "when": "02:30", "acct": "atlas25", "lane": "ATLAS", "qty": 2, "twin_usd": 676.2,
                          "live_usd": -1.0, "bucket": "hand intervention", "evidence": "stop dragged to breakeven"}],
                "entry_fills": {"rows": [{"day": "2026-12-02", "when": "02:30", "acct": "atlas25", "lane": "ATLAS", "qty": 2,
                                          "ticks": 2.0, "src": "PC fill check"}]}}
    forensics = {"fills": [{"day": "2026-11-18", "bot": "ATLAS", "qty": 2, "ticks_vs_model": 15.0, "latency_s": 3, "ticks_vs_open": 16.0}]}
    nt_days = [{"day": "2026-12-03", "acct": "z50k", "nt_usd": 500.0, "bot_usd": 900.0, "diff": -400.0},
               {"day": "2026-12-03", "acct": "z25k2", "nt_usd": 301.0, "bot_usd": 300.0, "diff": 1.0}]
    return {"livegap": w(tmp, "daily.json", livegap), "missed": w(tmp, "rows.json", missed), "evidence": w(tmp, "evidence.json", evidence),
            "forensics": w(tmp, "forensics.json", forensics), "nt_days": w(tmp, "nt_days.jsonl", nt_days)}


def main():
    tmp = tempfile.mkdtemp()
    try:
        rows, s = LL.build(fixture(tmp))
        by = lambda b: [r for r in rows if r["bucket"] == b]                                         # noqa: E731
        check("platform error: the Oct 27 refused orders (livegap, before the audit window) = a +$689.50 windfall (twin lost)",
              any(r["day"] == "2026-10-27" and r["usd"] == 689.5 for r in by("platform error")), by("platform error"))
        check("platform error: the Nov 27 torn state on 2 accounts = -$604.52",
              round(sum(r["usd"] for r in by("platform error") if r["day"] == "2026-11-27"), 2) == -604.52)
        check("not armed: Nov 3 -$54.14", [r["usd"] for r in by("not armed")] == [-54.14])
        check("the audit owns its window: Nov 10 counted once (+$347.56 missed entry, not livegap's 347.70 too)",
              [r["usd"] for r in by("missed entry")] == [347.56], by("missed entry"))
        check("one position by rule: listed at $0, never a leak", [r["usd"] for r in by("by rule")] == [0.0])
        hand = by("hand intervention")
        check("12-02 hand move: gap -$677.20 split: entry slippage -$2.00 + hand intervention -$675.20 (no double count)",
              [r["usd"] for r in hand] == [-675.2] and any(r["usd"] == -2.0 for r in by("entry slippage")), (hand, by("entry slippage")))
        late = by("late entry")
        ex = [r for r in by("exit slippage") if r["day"] == "2026-11-18"]
        check("Nov 18: 15 ticks x 2 micros late entry -$15, the rest of the +$3.75 gap is exit slippage +$18.75",
              [r["usd"] for r in late] == [-15.0] and [r["usd"] for r in ex] == [18.75], (late, ex))
        oth = by("other")
        check("--live day: NinjaTrader $400 under the bot's book with no evidence row -> 'other'; a $1 difference is ignored",
              [r["usd"] for r in oth] == [-400.0] and oth[0]["acct"] == "z50k", oth)
        check("totals: leaked + windfall = net, every bucket a known one",
              abs(s["leaked"] + s["windfall"] - s["net"]) < 0.01 and set(s["buckets"]) <= set(LL.BUCKETS), s)
        check("top 5: the biggest leak first (hand 12-02 -$675.20), the torn state one event over 2 accounts",
              s["top5"][0]["usd"] == -675.2 and any(e["day"] == "2026-11-27" and len(e["accounts"]) == 2 and e["usd"] == -604.52
                                                    for e in s["top5"]), s["top5"])
        check("weeks: Monday keys", "2026-11-30" in s["weeks"] and "2026-11-23" in s["weeks"], list(s["weeks"]))
        card = LL.phone_card(rows, "2026-12-02")
        check("phone card: this week's leak (12-02 hand -$677.20 + the 12-03 unexplained -$400) and the biggest named, in dollars",
              card["week"] == "2026-11-30" and card["line"].startswith("This week the bots leaked $1,077")
              and "hand intervention 12-02" in card["line"] and card["week_leaked"] == -1077.2, card["line"])
        txt = json.dumps(card)
        check("phone card: small and private (no account numbers, < 2 KB)", len(txt) < 2048 and not any(c.isdigit() and len(c) > 5
              for c in txt.replace(",", " ").split()), len(txt))
        lite = {"t": 1796238000, "nt": {"a": [["0000", "atlas", "F", 0, 883, -1, None], ["0001", "mffu50k_eval", "L", 3, 1, 9, None]]},
                "at": {"a": [{"id": "atlas", "tr": [[1796196600, 1796203800, 1, 2, 27257.5, 27236.25, 27427.5, "TARGET", 676.2, 7.96]]}]}}
        snap = LL.live_snapshot(lite)
        check("--live: NinjaTrader realized -$1 vs the bot's TARGET +$676.20 -> diff -$677.20; an open account is skipped",
              len(snap) == 1 and snap[0]["acct"] == "atlas25" and snap[0]["diff"] == -677.2, snap)
        check("acct_key: names of every source", [LL.acct_key(x) for x in ("Zlarior 50K (ATLAS combo)", "ATLAS funded 25K",
              "Zlarior 25K #2", "Rapid EOD 25K (LIT lane)", "z25k2")] == ["z50k", "atlas25", "z25k2", "rapid25k", "z25k2"])
        src = open(os.path.join(ROOT, "tools", "leak_ledger.py"), encoding="utf-8").read()
        check("read only: no order / control / live_model write in the tool",
              "command.json" not in src and "live_model" not in src.replace("live_model*.json", "") and ".send(" not in src)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
