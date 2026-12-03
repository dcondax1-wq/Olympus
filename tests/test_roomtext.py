"""f1-roomtext (2026-12-03): every room / balance DISPLAY of an extra account follows NinjaTrader's truth, as the sizing does.
2026-12-02 the 25K #2 read $375 of room (real ~$1,000): the lane's own closes miss the ATLAS combo trades on the same account.
  a. engine/rapid.status: balance = the eval anchor's balance (NinjaTrader's day close) + this account's closes after as_of;
     no anchor = plan start + closes, as before
  b. accounts.eval_view(..., nt=): a fresh NinjaTrader row caps the shown room at min(ledger room, real equity - floor)
     (broker_balance.cap_state's rule); a stale / missing row = as before
  c. multi_account summary: the extra account's eval block carries "nt" (cash, equity, age) from its fresh accounts.csv row
Display only: no sizing path is touched.
    python -X utf8 -m tests.test_roomtext
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   -> {info!r}"[:500]))


def rapid_tests():
    from engine import rapid as R
    tmp = tempfile.mkdtemp(prefix="roomtext_")
    try:
        bp = os.path.join(tmp, "rapid.json")
        json.dump({"account": "RT25", "plan": "rapideod25k", "stage": "eval", "eval_start": "2026-11-20"}, open(bp, "w"))
        # the lane's own closes: +$100 on 11-24, +$50 on 11-26 (the ATLAS lane's / hand trades are not in them)
        json.dump({"account": "RT25", "closes": [["2026-11-24", 0, 100.0], ["2026-11-26", 0, 50.0]]},
                  open(os.path.join(tmp, "live_state_acctr.json"), "w"))
        st = R.status(p=bp, state_path=tmp)
        check("a. no anchor: plan start + the closes ($25,150), as before", st.get("balance") == 25150.0, st)
        # NinjaTrader's real close on 11-25 was $25,369 (ATLAS's lane made +$269 on top of LIT's +$100)
        json.dump({"accounts": {"RT25": {"as_of": "2026-11-25", "balance": 25369.0, "floor": 24369.0}}},
                  open(os.path.join(tmp, "eval_anchor.json"), "w"))
        st = R.status(p=bp, state_path=tmp)
        check("a. eval anchor: $25,369 + the closes after 11-25 (+$50) = $25,419", st.get("balance") == 25419.0, st)
        check("a. ... and the text says that balance", "$25,419" in str(st.get("text")), st.get("text"))
        os.remove(os.path.join(tmp, "eval_anchor.json"))
        json.dump({"v": 1, "accounts": {"RT25": {"eval_start": "2026-11-20",
                                                 "anchor": {"as_of": "2026-11-25", "balance": 25369.0, "floor": 24369.0}}}},
                  open(os.path.join(tmp, "broker_balance.json"), "w"))
        st = R.status(p=bp, state_path=tmp)
        check("a. the bot's own day-close anchor (broker_balance.json) counts too", st.get("balance") == 25419.0, st)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def eval_view_tests():
    from engine import accounts as A
    plan = {"start": 25000.0, "target": 1500.0, "mll": 1000.0, "lock": 25100.0, "dll": 600.0, "sessions": 10}
    anchor = {"as_of": "2026-12-01", "balance": 25543.0, "floor": 24543.0}
    days = {"2026-12-02": -168.0}          # the LIT lane's own close today; ATLAS's +$339 on the same account is not in it
    base = A.eval_view(days, "2026-11-18", "2026-12-02", plan=plan, anchor=anchor)
    check("b. without a NinjaTrader row: the ledger room, as before", abs(base["room"] - 832.0) < 0.01, base)
    v = A.eval_view(days, "2026-11-18", "2026-12-02", plan=plan, anchor=anchor, nt={"cash": 25714.0, "equity": 25714.0, "age_s": 20})
    check("b. a fresh row: room = min(ledger $832, real $25,714 - floor $24,543 = $1,171) = $832", abs(v["room"] - 832.0) < 0.01
          and abs((v.get("nt") or {}).get("real_room", 0) - 1171.0) < 0.01, v)
    v = A.eval_view(days, "2026-11-18", "2026-12-02", plan=plan, anchor=anchor, nt={"cash": 24900.0, "equity": 24800.0, "age_s": 20})
    check("b. a fresh row below the ledger: the real room ($257) is shown", abs(v["room"] - 257.0) < 0.01, v)
    v = A.eval_view(days, "2026-11-18", "2026-12-02", plan=plan, anchor=anchor, nt={"cash": 24900.0, "equity": 24800.0, "age_s": 900})
    check("b. a stale row (15 min): ignored, the ledger room", abs(v["room"] - 832.0) < 0.01, v)


def summary_tests():
    from engine import multi_account as MA
    row = {"cash": 25714.0, "netliq": 25714.0, "unrealized": 0.0, "age_s": 12, "fresh": True}
    fake = SimpleNamespace(row=lambda name, rules=None, now=None, funded=False: row if name == "MFFUEVB-2" else None)
    acc = SimpleNamespace(mode="two_week", rules={"start": 25000.0}, _broker=lambda: fake, _broker_name=lambda: "MFFUEVB-2")
    nt = MA.Account.nt_now(acc)
    check("c. the extra account's fresh NinjaTrader row -> eval.nt {cash, equity, age_s}",
          nt == {"cash": 25714.0, "equity": 25714.0, "age_s": 12}, nt)
    acc2 = SimpleNamespace(mode="two_week", rules={"start": 25000.0}, _broker=lambda: None, _broker_name=lambda: "MFFUEVB-2")
    check("c. no broker reader (switch off / paper): None", MA.Account.nt_now(acc2) is None)


def main() -> int:
    for fn in (rapid_tests, eval_view_tests, summary_tests):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(f"{fn.__name__} raised", False, f"{e.__class__.__name__}: {e}")
    n, ok = len(RES), sum(RES)
    print(f"\nroomtext: {ok}/{n} {'ALL PASS' if ok == n else 'FAILED'}")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
