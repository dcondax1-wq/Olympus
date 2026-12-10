"""engine/nt_recon.py (h2-reconcile 2026-12-02): the nightly NinjaTrader-vs-bot reconciliation. Offline: fakes and temp folders only.

  a. the calendar: snapshot 16:12-17:59 ET (half day: its halt + 2 min), reconcile from 18:05, weekends none
  b. the bot's book from live.json: an account row wins over its board card; Sim / cloud rows out; a $0-based funded book = start + it
  c. reconcile: 12-01 (bot booked the hand closes $0.21 / $0.10, NinjaTrader +$662 / +$333) = gaps named per account; 12-02's
     funded book +$680 over NinjaTrader = a balance gap; within $5 = ok; the cash change since the previous close beats realized
  d. tick: the snapshot taken before the roll, ONE alert after it (only when off), never twice, a failed send retried, PC off at
     18:05 = reconciled on the next run; a missing NinjaTrader row = that account skipped; 30 days kept
  e. the recon block: labels only (no Name / number), <= 300 bytes; pc_report carries it and runs the tick
  f. night-brieftruth: NinjaTrader's ~17:30 realized reset never wipes the day; rows keep the Name (PC-only); day_rows for the brief
    python -X utf8 -m tests.test_nt_recon
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import nt_recon as R  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []
A50, A25, AF, ASIM = "MFFUEVBD50K-TEST1188", "MFFUEVBD25K-TEST2299", "MFFUSFBD25K-TEST7350", "Sim101"


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def ts(y, m, d, h, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp()


def live(d50=0.21, b50=50401.0, d25=0.10, b25=25882.0, df=0.10, bf=319.58):
    """The PC's live.json (the bot's book): board cards + the accounts block (the 25K #2 is an account row only)."""
    return {"board": {"lit": {"broker": A50, "balance": b50, "today_pnl": d50, "source": "PC bot"},
                      "atlas": {"broker": AF, "balance": bf, "today_pnl": df, "source": "PC bot (account B)"},
                      "blitz": {"broker": ASIM, "balance": 25000.0, "today_pnl": 40.0}},
            "accounts": [{"id": "b25k_2", "name": "Zlarior 25K #2", "broker_account": A25, "plan": "MFFU Builder 25K",
                          "eval": {"balance": b25, "start_balance": 25000.0}, "pnl": {"today": d25}},
                         {"id": "paper", "name": "paper twin", "broker_account": "", "source": "cloud", "eval": {"balance": 49900.0}}]}


def nt(c50=51063.0, r50=662.0, c25=25882.0, r25=333.0, cf=880.0, rf=333.0, fresh=True):
    return {A50: {"fresh": fresh, "cash": c50, "realized": r50, "unrealized": 0.0},
            A25: {"fresh": fresh, "cash": c25, "realized": r25, "unrealized": 0.0},
            AF: {"fresh": True, "cash": cf, "realized": rf, "unrealized": 0.0},
            ASIM: {"fresh": True, "cash": 100000.0, "realized": 0.0, "unrealized": 0.0}}


def part_a():
    check("a1 Tue 16:11: nothing; 16:12: snap", R.window(ts(2026, 12, 1, 16, 11)) == (None, None)
          and R.window(ts(2026, 12, 1, 16, 12)) == ("snap", "2026-12-01"))
    check("a2 17:59 snap; 18:00-18:04 nothing (the roll); 18:05 recon", R.window(ts(2026, 12, 1, 17, 59))[0] == "snap"
          and R.window(ts(2026, 12, 1, 18, 2)) == (None, None) and R.window(ts(2026, 12, 1, 18, 5)) == ("recon", "2026-12-01"))
    check("a3 Fri 2026-11-27 half day (13:15 halt): snap from 13:17", R.window(ts(2026, 11, 27, 13, 16))[0] is None
          and R.window(ts(2026, 11, 27, 13, 17))[0] == "snap")
    check("a4 weekend: never", R.window(ts(2026, 12, 5, 16, 30)) == (None, None))
    check("a5 the trading day before Monday 12-07 is Friday 12-04", R.prev_trading_day("2026-12-07") == "2026-12-04")


def part_b():
    b = R.bot_rows(live())
    check("b1 three real accounts (50K card, funded card, 25K #2 row); Sim / cloud out", set(b) == {A50, AF, A25}, list(b))
    check("b2 the funded book $319.58 from $0 = $25,319.58", abs(b[AF]["bal"] - 25319.58) < 0.01 and b[AF]["label"] == "ATLAS funded 25K")
    L = live()
    L["accounts"].append({"name": "Zlarior 50K", "broker_account": A50, "eval": {"balance": 50500.0, "start_balance": 50000.0}, "pnl": {"today": 99.0}})
    b = R.bot_rows(L)
    check("b3 an account row (one book, every lane) wins over the board card", b[A50]["bal"] == 50500.0 and b[A50]["day"] == 99.0, b[A50])
    L2 = live()
    L2["accounts"][0]["name"] = A25
    check("b3b an account named by its NinjaTrader Name is labelled by its size", R.bot_rows(L2)[A25]["label"] == "25K account")
    check("b4 empty / broken live.json: {}", R.bot_rows(None) == {} and R.bot_rows({"board": "x"}) == {})


def part_c():
    s = R.snapshot(live(), nt(), ts(2026, 12, 1, 16, 30))
    rr = {r["label"]: r for r in R.reconcile(s)}
    check("c1 12-01: the 50K booked +$0.21, NinjaTrader +$662: day gap -$662", rr["Zlarior 50K"]["off"]
          and round(rr["Zlarior 50K"]["day_gap"]) == -662, rr["Zlarior 50K"])
    check("c2 12-01: ATLAS funded +$0.10 vs +$333 and the 25K #2 +$0.10 vs +$333: both off", rr["ATLAS funded 25K"]["off"]
          and rr["Zlarior 25K #2"]["off"])
    tot = sum(-r["day_gap"] for r in rr.values())
    check("c3 12-01 total missed by the bot ~= $1,328 (the $1,330 mis-booking)", 1320 <= tot <= 1335, tot)
    a = R.alert_of("2026-12-01", list(rr.values()))
    check("c4 ONE alert names each lane and the $ gap, biggest first", a and a["title"].startswith("Zlarior 50K Dec 1: the bot booked")
          and "-$662" in a["title"] and "(+2 more)" in a["title"] and "ATLAS funded 25K" in a["body"] and "Zlarior 25K #2" in a["body"], a)
    from engine import msg_style as MS
    one = MS.sentence({"kind": "problem", "key": a["key"], "notify_type": "problems", "report": True}, a["title"], a["body"])
    check("c4b rt: the phone's one sentence names the lane and the $ gap (<= 110 chars)",
          "Zlarior 50K" in one and "-$662" in one and len(one) <= 110, one)
    check("c5 no Name / number in the alert", "TEST" not in json.dumps(a) and "7350" not in json.dumps(a))
    s = R.snapshot(live(d50=662.0, b50=51063.0, d25=333.0, df=1013.0, bf=1560.0), nt(r50=662.0, r25=333.0, cf=880.0, rf=333.0),
                   ts(2026, 12, 2, 16, 30))
    rr = {r["label"]: r for r in R.reconcile(s)}
    check("c6 12-02: the funded book +$680 over NinjaTrader (hand stop to breakeven): balance gap +$680, day gap +$680",
          rr["ATLAS funded 25K"]["off"] and round(rr["ATLAS funded 25K"]["bal_gap"]) == 680 and round(rr["ATLAS funded 25K"]["day_gap"]) == 680,
          rr["ATLAS funded 25K"])
    check("c7 the 50K / 25K #2 within $5: ok", not rr["Zlarior 50K"]["off"] and not rr["Zlarior 25K #2"]["off"], rr)
    s = R.snapshot(live(d50=500.0, b50=51063.0), nt(c50=51063.0, r50=504.0), 0)
    r = [x for x in R.reconcile(s, {A50: 50559.0}) if x["label"].startswith("Zlarior 50K")][0]
    check("c8 the cash change since the previous close ($504, commissions in) beats realized", r["src"] == "cash" and r["nt_day"] == 504.0
          and not r["off"], r)
    check("c9 alert_of with nothing off: None", R.alert_of("2026-12-03", [{"label": "x", "off": False, "bal_gap": 1.0}]) is None)
    s = R.snapshot(live(), nt(fresh=False), 0)
    check("c10 a stale NinjaTrader row: that account skipped (never guessed)", "Zlarior 50K" not in s and "ATLAS funded 25K" in s, list(s))


def part_d():
    tmp = tempfile.mkdtemp(prefix="recon_")
    try:
        calls = []
        snd = lambda a: calls.append(a) or True  # noqa: E731
        R.tick(now=ts(2026, 12, 1, 16, 20), root=tmp, sender=snd, inputs=(live(d50=100.0), nt()))
        R.tick(now=ts(2026, 12, 1, 17, 50), root=tmp, sender=snd, inputs=(live(), nt()))
        st = json.load(open(os.path.join(tmp, "data", R.STATE_NAME), encoding="utf-8"))
        check("d1 the latest snapshot before the roll wins", st["snap"]["day"] == "2026-12-01"
              and st["snap"]["rows"]["Zlarior 50K"]["bot_day"] == 0.21 and not calls)
        r = R.tick(now=ts(2026, 12, 1, 18, 1), root=tmp, sender=snd, inputs=(live(d50=1.0, b50=51063.0), nt()))
        check("d2 18:01 (the roll): nothing yet, the snapshot is kept (the re-anchored book never replaces it)", not calls and "rows" not in r)
        r = R.tick(now=ts(2026, 12, 1, 18, 5), root=tmp, sender=snd)
        check("d3 18:05: reconciled, ONE alert", len(calls) == 1 and r.get("sent") and calls[0]["key"] == "recon:2026-12-01", r)
        R.tick(now=ts(2026, 12, 1, 18, 20), root=tmp, sender=snd)
        R.tick(now=ts(2026, 12, 1, 22, 0), root=tmp, sender=snd)
        check("d4 never twice", len(calls) == 1)
        # 12-02: everything matches (the cash change since 12-01's close)
        R.tick(now=ts(2026, 12, 2, 16, 30), root=tmp, sender=snd,
               inputs=(live(d50=100.0, b50=51163.0, d25=0.0, b25=25882.0, df=0.0, bf=880.0), nt(c50=51163.0, r50=100.0, c25=25882.0, r25=0.0, cf=880.0, rf=0.0)))
        r = R.tick(now=ts(2026, 12, 2, 18, 10), root=tmp, sender=snd)
        check("d5 a clean day: reconciled, no alert, cash-change source", len(calls) == 1 and r.get("rows") and not r.get("alert")
              and all(x["src"] == "cash" for x in r["rows"]), r)
        # 12-03: off, the send fails, then the PC is off at 18:05 -> next morning
        bad = lambda a: calls.append(a) or False  # noqa: E731
        R.tick(now=ts(2026, 12, 3, 16, 30), root=tmp, sender=bad, inputs=(live(d50=300.0, b50=51463.0, d25=0.0, df=0.0, bf=880.0), nt(c50=51263.0, r50=100.0, r25=0.0, rf=0.0)))
        r = R.tick(now=ts(2026, 12, 4, 9, 0), root=tmp, sender=bad)
        check("d6 PC off at 18:05: reconciled on the next morning's run; a failed send is not marked", r.get("alert") and r.get("sent") is False
              and len(calls) == 2, r)
        R.tick(now=ts(2026, 12, 4, 9, 15), root=tmp, sender=snd)
        st = json.load(open(os.path.join(tmp, "data", R.STATE_NAME), encoding="utf-8"))
        check("d7 the failed alert is retried once on the next run", len(calls) == 3 and st["hist"][-1]["sent"] is True, len(calls))
        R.tick(now=ts(2026, 12, 4, 9, 30), root=tmp, sender=snd)
        check("d8 ... and not again", len(calls) == 3)
        t = R.read_tiny(tmp, now=ts(2026, 12, 4, 9, 30))
        raw = json.dumps(t, separators=(",", ":"))
        check("e1 recon block: last day 12-03, its mismatch [label, day gap, balance gap], 2 bad days of 3", t["d"] == "2026-12-03"
              and t["off"][0][0] == "Zlarior 50K" and t["off"][0][1] == 200 and t["bad30"] == 2 and t["days"] == 3, t)
        check("e2 no Name / number, <= 300 bytes", "TEST" not in raw and "1188" not in raw and len(raw) <= 300, (len(raw), raw))
        st = json.load(open(os.path.join(tmp, "data", R.STATE_NAME), encoding="utf-8"))
        st["hist"] = [{"day": f"2026-10-{i:02d}", "rows": [], "alert": False, "sent": False} for i in range(1, 32)] + st["hist"]
        st["snap"] = {"day": "2026-12-04", "rows": {}}
        json.dump(st, open(os.path.join(tmp, "data", R.STATE_NAME), "w"))
        R.tick(now=ts(2026, 12, 4, 18, 10), root=tmp, sender=snd)
        st = json.load(open(os.path.join(tmp, "data", R.STATE_NAME), encoding="utf-8"))
        check("d9 30 days kept", len(st["hist"]) == 30 and st["hist"][-1]["day"] == "2026-12-04")
        check("d10 broken inputs never raise", isinstance(R.tick(now=ts(2026, 12, 7, 16, 30), root=tmp, inputs=(None, None)), dict))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_e():
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e3 pc_report gathers + posts recon, runs the tick", 'snap["recon"] = _rec.read_tiny' in src and 'out["recon"] = snap["recon"]' in src
          and "_rec.tick()" in src)
    me = open(os.path.join(ROOT, "engine", "nt_recon.py"), encoding="utf-8").read()
    check("e4 reporting only: never writes control/command.json or a book", "command.json" not in me and "live_state" not in me)


def part_f():
    """night-brieftruth: NinjaTrader's ~17:30 realized reset never wipes the day; the rows keep the Name (PC-only); day_rows."""
    old = {"Zlarior 50K": {"nm": A50, "nt_real": -361.64, "nt_cash": 51538.0, "t": 100, "rt": 100}}
    new = {"Zlarior 50K": {"nm": A50, "nt_real": 0.0, "nt_cash": 51538.0, "t": 200}}
    k = R.keep_realized(new, old)["Zlarior 50K"]
    check("f1 a $0 realized after a non-zero one, cash unchanged = the reset: the earlier realized + its time kept",
          k["nt_real"] == -361.64 and k["rt"] == 100 and k["t"] == 200, k)
    moved = R.keep_realized({"Zlarior 50K": {**new["Zlarior 50K"], "nt_cash": 51600.0}}, old)["Zlarior 50K"]
    check("f2 the cash moved (a real flat-to-$0 day is impossible without it, a new trade is): the new reading stands",
          moved["nt_real"] == 0.0 and moved["rt"] == 200, moved)
    check("f3 no earlier snapshot: unchanged + rt", R.keep_realized(new, None)["Zlarior 50K"]["rt"] == 200)
    rr = R.reconcile({"Zlarior 50K": {**k, "bot_day": -396.19, "bot_bal": 51538.0}})
    check("f4 a reconciled row keeps the Name + NinjaTrader's realized and its time (this PC-only file)",
          rr[0]["nm"] == A50 and rr[0]["nt_real"] == -361.64 and rr[0]["real_t"] == 100 and rr[0]["nt_day"] == -361.64, rr)
    raw = json.dumps(R.tiny({"hist": [{"day": "2026-12-09", "rows": rr}]}))
    check("f5 ... and the status post's recon block still has no Name", "TEST" not in raw and "1188" not in raw, raw)
    tmp = tempfile.mkdtemp(prefix="recon_f_")
    try:
        snd = lambda a: True  # noqa: E731
        R.tick(now=ts(2026, 12, 9, 17, 20), root=tmp, sender=snd, inputs=(live(), nt(r50=-361.64, c50=51538.0)))
        R.tick(now=ts(2026, 12, 9, 17, 40), root=tmp, sender=snd, inputs=(live(), nt(r50=0.0, c50=51538.0, r25=0.0, rf=0.0)))
        pend = R.day_rows("2026-12-09", tmp)
        z = [r for r in pend if r["nm"] == A50]
        check("f6 day_rows before the 18:05 reconcile: the pending snapshot reconciled now, realized kept through the reset",
              z and z[0]["nt_day"] == -361.64 and z[0]["src"] == "realized", pend)
        R.tick(now=ts(2026, 12, 9, 18, 5), root=tmp, sender=snd)
        z = [r for r in R.day_rows("2026-12-09", tmp) if r["nm"] == A50]
        check("f7 after it: the same row from the history", z and z[0]["nt_day"] == -361.64, z)
        check("f8 another day / no file: [] (never another day's numbers)", R.day_rows("2026-12-08", tmp) == []
              and R.day_rows("2026-12-09", os.path.join(tmp, "nope")) == [])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    for part in (part_a, part_b, part_c, part_d, part_e, part_f):
        try:
            part()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{part.__name__} raised {e.__class__.__name__}: {e}", False)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
