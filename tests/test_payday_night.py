"""Money bookkeeping that went stale (night-payday 2026-12-15). Offline: a saved-shape status post, fake boards; never the network,
never a live file, no Monte Carlo run (the forecast's own math is test_payout_minfirst's; here only what feeds it).

  a. the nightly job: tools/learn_night.py plans step "payday" = payday_plan.py --asof live --only plan, then nqdash_export.py
     (business/payday.json + nq/news_week.json refresh every night); --skip payday drops it
  b. payday_plan.live_state: the board's rows -> the seats' inputs (Zlarior room / $ to pass / session count, the 25K #2's session
     count, ATLAS funded from $0 (a $25,xxx balance turned back into profit), the Rapid EOD 25K #2 seat "R2" only when the PC has it)
  c. payday_plan.apply_live: TODAY / START move to the run day, R2 joins KEYS once, the note names the source; nqdash_export copies R2
  d. the board from a TRIMMED post (no "accounts", no "life"): every real account from "nt" + "mf" + "pr" by lane name with balance,
     room, $ to pass (Rapid EOD 25K #2 included, the Rapid no longer PLAN ONLY); the NinjaTrader account number never shows
  e. truth_check: the trimmed post's eval lanes get their room / $ to pass from "pr" (the truth table showed "-")
  f. a PC account accounts.json lacks (Rapid EOD 25K #2) gets its MFFU plan from its lane name; no rapid3 row (owner 12-07: not bought)

    python -X utf8 -m tests.test_payday_night
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "money"))
os.environ["LE_PR_NO_NET"] = "1"

RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


T = 1797304897.0                                    # 2026-12-14 22:21 ET
POST = {"v": 1, "kind": "le-live", "t": T, "trimmed": True,
        "pc": {"running": True, "adapter": "ninjatrader"},
        "board": {"t": T, "data_t": T,
                  "lit": {"id": "lit", "name": "Zlarior", "plan": "MFFU Builder 50K", "balance": 51564.94, "floor": 50079.1, "room": 1485.84,
                          "to_target": 1435.06, "status": "eval"},
                  "atlas": {"id": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K", "balance": 635.32, "room": 752.36, "status": "funded"}},
        "nt": {"t": T + 1, "a": [["9016", "mffu50k_eval", "F", 0, 51565, 0, None], ["9018", "atlas", "F", 0, 635, 0, None],
                                 ["9019", "b25k_2", "F", 0, 25454, 0, None], ["9020", "rapid", "F", 0, 25256, 0, None],
                                 ["9023", "rapid2", "F", 0, 24892, 0, None], ["9017", None, "F", 0, None, 0, None]]},
        "mf": {"t": T, "a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K"}, {"id": "b25k_2", "nm": "Zlarior 25K #2"},
                             {"id": "rapid", "nm": "Rapid EOD 25K"}, {"id": "rapid2", "nm": "Rapid EOD 25K #2"},
                             {"id": "atlas", "nm": "ATLAS 25K funded"}]},
        "pr": {"v": 1, "a": [{"nm": "ATLAS 25K funded", "s": "funded", "rm": 752, "nx": 715},
                             {"nm": "Zlarior 50K", "s": "eval", "rm": 1486, "ps": 1435},
                             {"nm": "Zlarior 25K #2", "s": "eval", "rm": 573, "ps": 1046},
                             {"nm": "Rapid EOD 25K", "s": "eval", "rm": 870, "ps": 1244},
                             {"nm": "Rapid EOD 25K #2", "s": "eval", "rm": 872, "ps": 1608}]}}


def a_learn_night():
    from tools import learn_night as LN
    ns = lambda **k: argparse.Namespace(**{"skip": "", "no_pull": True, "wait": None, "full": False, "fetch": False, "dry_run": True, **k})  # noqa: E731
    P = dict(LN.plan(ns()))
    cmds = P.get("payday") or []
    check("a. learn_night plans step payday: payday_plan --asof live --only plan, then nqdash_export",
          [c[0] for c in cmds] == ["tools/money/payday_plan.py", "tools/nqdash_export.py"] and cmds[0][1:] == ["--asof", "live", "--only", "plan"], cmds)
    check("a. it runs before the site's data cards (nqsite) and has its own time limit; --skip payday drops it",
          list(P).index("payday") < list(P).index("nqsite") and LN.LIMIT_S.get("payday", 0) >= 300 and "payday" in LN.STEPS
          and "payday" not in dict(LN.plan(ns(skip="payday"))), list(P))


def b_live_state():
    import payday_plan as PD
    board = {"accounts": [
        {"key": "zlarior", "balance": 51565.0, "room": 1486.0, "to_pass": 1435.0, "stage": "eval", "src": "PC live", "age_s": 400},
        {"key": "atlas", "balance": 25635.32, "room": 752.0, "stage": "funded", "src": "PC live"},
        {"key": "fresh25", "balance": 25454.0, "room": 573.0, "to_pass": 1046.0, "stage": "eval", "src": "PC live"},
        {"key": "rapid1", "balance": 25256.0, "stage": "eval", "src": "PC live"},
        {"key": "rapid2", "balance": 24892.0, "stage": "eval", "src": "PC live"}]}
    k = PD.sessions_between("2026-11-20", "2026-12-07")
    check("b. sessions Nov 20 -> Dec 7 = 10 (Thanksgiving skipped) = the hand-typed 12-07 board (Zlarior session 34, 25K #2 12)", k == 10, k)
    st = PD.live_state(board, "2026-12-07")
    check("b. Zlarior from the board: room $1,486, $1,435 to pass, session 34", st.get("zl") == {"room": 1486.0, "to_go": 1435.0, "session": 34}, st.get("zl"))
    check("b. the 25K #2 session count 12; ATLAS funded from $0: $25,635.32 -> $635.32 profit", st["n25_s0"] == 12
          and abs(st["a25"]["bal"] - 635.32) < 0.01 and st["a25"]["cyc"] == [st["a25"]["bal"]], st)
    check("b. Rapid EOD 25K #2 on the PC -> its own seat; nothing missing", st["r2"] is True and not st.get("missing"), st)
    st2 = PD.live_state({"accounts": [{"key": "atlas", "balance": 400.0}]}, "2026-12-16")
    check("b. a board without Zlarior / the Rapid #2: Zlarior reported missing (old start kept), no R2 seat",
          st2.get("missing") == ["Zlarior 50K"] and not st2["r2"] and "zl" not in st2, st2)
    check("b. start_day: before 16:00 ET = today, after = the next weekday (Fri night -> Mon)",
          PD.start_day(1797260400) == "2026-12-14" and PD.start_day(T) == "2026-12-15" and PD.start_day(1797030000) == "2026-12-14",
          (PD.start_day(1797260400), PD.start_day(T), PD.start_day(1797030000)))


def c_apply_live():
    import payday_plan as PD
    keep = (PD.TODAY, PD.START, PD.ZL, PD.N25_S0, PD.A25_STATE, PD.KEYS, dict(PD.BASE))
    try:
        st = PD.live_state({"accounts": [{"key": "zlarior", "balance": 51565.0, "room": 1486.0, "to_pass": 1435.0, "src": "PC live"},
                                         {"key": "atlas", "balance": 635.0, "src": "PC live"},
                                         {"key": "rapid2", "balance": 24892.0, "stage": "eval", "src": "PC live"}]}, "2026-12-15")
        note = PD.apply_live(st, "2026-12-15")
        PD.apply_live(st, "2026-12-15")
        check("c. apply_live: TODAY = START = the run day, Zlarior / ATLAS seats from the board, R2 in KEYS once",
              PD.TODAY == PD.START == "2026-12-15" and PD.ZL["room"] == 1486.0 and PD.A25_STATE["bal"] == 635.0
              and PD.KEYS.count("R2") == 1 and PD.BASE.get("R2") is PD.r25_seat and PD.SPLIT["R2"] == 0.9, (PD.KEYS, PD.ZL))
        check("c. the note says live board + date + every balance used + the honest caveat",
              note.startswith("Live board of 2026-12-15") and "Rapid EOD 25K #2 $24,892" in note and "ATLAS 25K $635 (funded, from $0)" in note and "run a little late" in note, note)
    finally:
        PD.TODAY, PD.START, PD.ZL, PD.N25_S0, PD.A25_STATE, PD.KEYS = keep[:6]
        PD.BASE.clear()
        PD.BASE.update(keep[6])
    from tools import nqdash_export as NX
    doc = NX.build({"date": "2026-12-15", "n": 1000, "rows": {"H2": {"accounts": {"R2": {"name": "Rapid EOD 25K #2 (eval)", "first_pay_med": "2027-03-01", "x": 1},
                                                                                   "Z50": {"name": "Zlarior 50K (eval)"}}}}})
    check("c. nqdash_export copies the R2 row (and only the kept fields) to business/payday.json, dated by the run",
          doc["date"] == "2026-12-15" and doc["rows"]["H2"]["accounts"]["R2"] == {"name": "Rapid EOD 25K #2 (eval)", "first_pay_med": "2027-03-01"}, doc)


def d_board():
    from tools import board as BRD
    from engine import board_events as B
    plan = B.plan().get("accounts")
    tr = BRD.trimmed_accounts(POST, plan)
    check("d. the trimmed post's nt + mf + pr -> every real account by plan key (no unmapped NinjaTrader row)",
          sorted(tr) == ["atlas", "fresh25", "rapid1", "rapid2", "zlarior"], sorted(tr))
    r2 = tr.get("rapid2") or {}
    check("d. Rapid EOD 25K #2: $24,892, room $872, $1,608 to pass, eval, its lane name",
          r2.get("balance") == 24892 and r2.get("room") == 872 and r2.get("to_pass") == 1608 and r2.get("stage") == "eval"
          and r2.get("name") == "Rapid EOD 25K #2", r2)
    check("d. ATLAS from nt is funded (no eval floor / to pass)", tr["atlas"]["stage"] == "funded" and tr["atlas"]["to_pass"] is None, tr["atlas"])
    check("d. the NinjaTrader account numbers never leave", "9016" not in json.dumps(tr) and "9023" not in json.dumps(tr), tr)
    b = BRD.gather(lite=POST, hb={"present": False, "reason": "test"}, now=T + 300)
    rows = {r["key"]: r for r in b.get("accounts") or []}
    check("d. board: the 25K #2, Rapid EOD 25K and Rapid EOD 25K #2 carry the PC's numbers (not PLAN ONLY)",
          all(rows.get(k) and not rows[k].get("plan_only") and rows[k].get("balance") is not None for k in ("fresh25", "rapid1", "rapid2"))
          and rows["rapid1"]["balance"] == 25256 and rows["fresh25"]["to_pass"] == 1046,
          {k: (v.get("balance"), v.get("src"), v.get("plan_only")) for k, v in rows.items()})
    txt = "\n".join(BRD.lines(b, now=T + 300))
    check("d. `board.py read` lists all five by lane name", all(n in txt for n in ("Zlarior 25K #2", "Rapid EOD 25K #2", "$24,892", "$25,256")), txt[:800])
    check("d. the cards still win for Zlarior (cents from the card, not nt's whole $)", rows["zlarior"]["balance"] == 51564.94, rows["zlarior"])


def e_truth():
    from tools import truth_check as TC
    tr = TC.truth_of(POST, T + 300)
    check("e. truth_check: the 25K #2 / Rapid / Rapid #2 get room + $ to pass from pr",
          (tr["z25k2"]["room"], tr["z25k2"]["to_target"]) == (573, 1046) and (tr["rapid"]["room"], tr["rapid"]["to_target"]) == (870, 1244)
          and (tr["rapid2"]["room"], tr["rapid2"]["to_target"]) == (872, 1608), {k: (v.get("room"), v.get("to_target")) for k, v in tr.items()})
    check("e. the cards' own numbers are untouched (Zlarior room $1,485.84)", tr["z50k"]["room"] == 1485.84, tr["z50k"])


def f_accounts():
    from tools import board as BRD
    check("f. a PC account accounts.json lacks gets its MFFU plan from the lane name (the Board applies MFFU's start / target)",
          BRD.plan_of("Rapid EOD 25K #2") == "MFFU Rapid EOD 25K" and BRD.plan_of("Zlarior 50K") == "MFFU Builder 50K"
          and BRD.plan_of("ATLAS 25K funded") == "MFFU Builder 25K (funded)" and BRD.plan_of("Sim101") is None)
    with open(os.path.join(ROOT, "tools", "web_public", "business", "accounts.json"), encoding="utf-8") as fh:
        A = {a["key"]: a for a in json.load(fh)["accounts"]}
    check("f. no rapid3 row in accounts.json (owner 2026-12-07: not bought)", "rapid3" not in A, list(A))


def main() -> int:
    for f in (a_learn_night, b_live_state, c_apply_live, d_board, e_truth, f_accounts):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} raised", False, f"{e.__class__.__name__}: {e}")
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
