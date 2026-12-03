"""engine/payout_card.py (h2-payoutcard 2026-12-02): ATLAS funded payout plan from NinjaTrader's cash, ONE alert, ONE Decide card.
Offline: fakes and temp folders only; it never requests a payout, never touches the PC's real data/.

  a. the plan at today's numbers ($883 NinjaTrader profit): not yet, $467 to $1,350, a forecast day, the 50% best-day hold
  b. eligible: the amount keeps the $1,100 buffer, whole $, max $1,000; the 48 h day; payout 2 needs $250 made since the last
  c. NinjaTrader vs the book: the gap moves the profit and the cycle; no NinjaTrader row = the book, src "bot"
  d. alerts: before the close none; after it ONE (once per payout number); the autopilot's same $ = covered (nothing sent);
     a different $ = one correction; the book ready but NinjaTrader not = ONE "HOLD"; no NinjaTrader = none; #5 / lost = none
  e. tick: writes data/payout_card.json, a failed send is retried, the card once; read_tiny <= 300 bytes, no account ids
  f. the cloud: card_from_feed rebuilds the same card; add_card adds it once (never twice, any status)
  g. pc_report carries "pyc" and runs the tick after a run
    python -X utf8 -m tests.test_payout_card     (~1 s)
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

from engine import payout_card as C  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def ts(y, m, d, h, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp()


AFTER = ts(2026, 12, 2, 16, 20)          # Wednesday after the close
DURING = ts(2026, 12, 2, 11, 0)


def tr(**kw):
    t = {"profit": 883.0, "buffer": 1100.0, "request_min": 250.0, "request_max": 1000.0, "split": 0.8, "payouts_n": 0,
         "first_at_min": True, "ask_amount": 250.0, "cycle_profit": 883.0, "best_day": 300.0, "cycle_days": 4,
         "cycle_days_need": 2, "eligible_from": "2026-11-21", "start": "2026-11-17", "floor": 24401.0, "today": "2026-12-02"}
    t.update(kw)
    return t


def part_a():
    p = C.plan(tr(), 883.0, "2026-12-02")
    check("a1 $883 profit: not eligible, MFFU pays from $1,350", not p["eligible"] and p["eligible_at"] == 1350 and p["amount"] == 0, p)
    check("a2 the why says $467 to go", any("$467 to go" in w for w in p["why"]), p["why"])
    check("a3 forecast: a trading day after today", p["eta_eligible"] and p["eta_eligible"] > "2026-12-02"
          and dt.date.fromisoformat(p["eta_eligible"]).weekday() < 5, p["eta_eligible"])
    p2 = C.plan(tr(best_day=900.0, cycle_profit=1500.0, profit=1500.0), 1500.0, "2026-12-02")
    check("a4 best day 60% of the cycle: held (trade more days)", not p2["eligible"] and any("50%" in w for w in p2["why"]), p2["why"])
    check("a5 the line names NinjaTrader and the $1,350 line", "NinjaTrader" in C.line(p) and "$1,350" in C.line(p), C.line(p))
    p3 = C.plan(tr(eligible_from=None), 883.0, "2026-12-02")
    check("a6 no funded trade yet: says so", any("no funded trade" in w for w in p3["why"]))


def part_b():
    p = C.plan(tr(profit=1563.4, cycle_profit=1563.4), 1563.4, "2026-12-02")
    check("b1 $1,563.40: eligible, request $463 (whole $), $1,100 stays", p["eligible"] and p["amount"] == 463 and p["keep"] >= 1100, p)
    check("b2 80% to you", abs(p["to_you"] - 370.4) < 0.01, p["to_you"])
    check("b3 first-at-min plan: ready", p["ready"])
    p = C.plan(tr(profit=2500.0, cycle_profit=2500.0, best_day=600.0), 2500.0, "2026-12-02")
    check("b4 $2,500: the max $1,000, $1,500 stays", p["amount"] == 1000 and p["keep"] == 1500, p)
    p = C.plan(tr(profit=1600.0, cycle_profit=1600.0, first_at_min=False, ask_amount=1000.0), 1600.0, "2026-12-02")
    check("b5 not first-at-min: eligible $500 but the plan waits for $1,000 at $2,100", p["eligible"] and not p["ready"]
          and p["eta_plan"] is not None and p["ask_goal"] == 2100, p)
    p = C.plan(tr(eligible_from="2026-12-04"), 1600.0, "2026-12-02")
    check("b6 the 48 h rule: not before its day; forecast on/after it", not p["eligible"] and p["eta_eligible"] >= "2026-12-04", p)
    p = C.plan(tr(payouts_n=1, cycle_profit=200.0, profit=1500.0, first_at_min=True), 1500.0, "2026-12-02")
    check("b7 payout 2: $200 made since the last < $250: held", not p["eligible"] and any("since the last" in w for w in p["why"]), p["why"])
    p = C.plan(tr(cycle_days=1), 1600.0, "2026-12-02")
    check("b8 1 of 2 traded days: held", not p["eligible"] and any("1 of 2" in w for w in p["why"]), p["why"])
    p = C.plan(tr(payouts_n=4), 2500.0, "2026-12-02")
    check("b9 4 payouts: never eligible (#5 = live)", not p["eligible"] and p["stop4"] and "Do NOT take #5" in C.line(p))
    p = C.plan(tr(floor=24401.0), -650.0, "2026-12-02")
    check("b10 NinjaTrader under the floor: lost", p["lost"] and not p["eligible"])
    p = C.plan(tr(profit=1500.0, cycle_profit=1500.0), 1500.0, "2026-12-02")
    check("b11 the request days are CME trading days from today", p["days"][0] == "2026-12-02" and len(p["days"]) == 3
          and all(dt.date.fromisoformat(d).weekday() < 5 for d in p["days"]), p["days"])


def part_c():
    p = C.plan(tr(profit=1563.0, cycle_profit=1563.0), 883.0, "2026-12-02")
    check("c1 the book says $1,563, NinjaTrader $883: NinjaTrader wins, gap -$680", p["src"] == "nt" and p["profit"] == 883 and p["gap"] == -680
          and not p["eligible"], p)
    check("c2 the cycle moves with the gap", p["cycle_profit"] == 883.0)
    p = C.plan(tr(profit=1563.0, cycle_profit=1563.0), None, "2026-12-02")
    check("c3 no NinjaTrader row: the book, src bot", p["src"] == "bot" and p["profit"] == 1563 and p["eligible"])
    rows = {"MFFUSIM-X-0001": {"fresh": True, "cash": 883.0, "realized": 0.0, "unrealized": 0.0}}
    check("c4 nt_profit_for: a $0-based funded cash row = $883 profit", C.nt_profit_for("MFFUSIM-X-0001", rows) == 883.0,
          C.nt_profit_for("MFFUSIM-X-0001", rows))
    rows["MFFUSIM-X-0001"]["fresh"] = False
    check("c5 a stale row: None", C.nt_profit_for("MFFUSIM-X-0001", rows) is None)


def part_d():
    from engine import payout_autopilot as PA
    elig = C.plan(tr(profit=1563.0, cycle_profit=1563.0), 1563.0, "2026-12-02")
    check("d1 during the session: no alert", C.alerts(elig, None, DURING) == [])
    a = C.alerts(elig, {"ready": False}, AFTER)
    check("d2 after the close: ONE 'PAYOUT ALLOWED' with the $ and the steps", len(a) == 1 and not a[0]["covered"]
          and "$463" in a[0]["title"] and "Payouts" in a[0]["body"] and "1,100" in a[0]["body"], a)
    check("d3 once per payout number", C.alerts(elig, None, AFTER, {a[0]["key"]: 1}) == [])
    a = C.alerts(elig, {"ready": True, "amount": 460.0}, AFTER)
    check("d4 the autopilot says $460 (within $5): covered, nothing sent", len(a) == 1 and a[0]["covered"], a)
    a = C.alerts(elig, {"ready": True, "amount": 1000.0}, AFTER)
    check("d5 the autopilot says $1,000: ONE correction 'request $463, not $1,000'", len(a) == 1 and not a[0]["covered"]
          and "not $1,000" in a[0]["title"], a)
    hold = C.plan(tr(profit=1563.0, cycle_profit=1563.0), 883.0, "2026-12-02")
    a = C.alerts(hold, {"ready": True, "amount": 463.0}, AFTER)
    check("d6 the book ready, NinjaTrader $680 lower: ONE 'HOLD'", len(a) == 1 and a[0]["title"].startswith("HOLD") and "$883" in a[0]["title"], a)
    check("d7 the HOLD once per payout number", C.alerts(hold, {"ready": True, "amount": 463.0}, AFTER, {a[0]["key"]: 1}) == [])
    book = C.plan(tr(profit=1563.0, cycle_profit=1563.0), None, "2026-12-02")
    check("d8 no NinjaTrader row: no alert (the autopilot owns it)", C.alerts(book, None, AFTER) == [])
    check("d9 4 payouts / lost: no alert", C.alerts(C.plan(tr(payouts_n=4), 2500.0, "2026-12-02"), None, AFTER) == []
          and C.alerts(C.plan(tr(), -700.0, "2026-12-02"), None, AFTER) == [])
    check("d10 the same calendar as the autopilot (Sat: none)", C.alerts(elig, None, ts(2026, 12, 5, 16, 30)) == []
          and PA.after_close(AFTER) == "2026-12-02")


def part_e():
    tmp = tempfile.mkdtemp(prefix="pcard_")
    try:
        elig = C.plan(tr(profit=1563.0, cycle_profit=1563.0), 1563.0, "2026-12-02")
        calls = []
        r = C.tick(now=AFTER, root=tmp, sender=lambda a: calls.append(a) or False, pv=(elig, {"ready": False}))
        st = json.load(open(os.path.join(tmp, "data", C.STATE_NAME), encoding="utf-8"))
        check("e1 a failed send: not marked, tried again next run", len(calls) == 1 and not st["sent"])
        r = C.tick(now=AFTER + 900, root=tmp, sender=lambda a: calls.append(a) or True, pv=(elig, {"ready": False}))
        r2 = C.tick(now=AFTER + 1800, root=tmp, sender=lambda a: calls.append(a) or True, pv=(elig, {"ready": False}))
        check("e2 sent once, then never again", len(calls) == 2 and r["alerts"][0]["sent"] and r2["alerts"] == [], [len(calls), r2])
        st = json.load(open(os.path.join(tmp, "data", C.STATE_NAME), encoding="utf-8"))
        check("e3 the card is kept once under its id", list(st["cards"]) == ["atlas-payout1-20261117"], list(st["cards"]))
        t = C.read_tiny(tmp, now=AFTER + 1800)
        raw = json.dumps(t, separators=(",", ":"))
        check("e4 read_tiny: the pyc block with the card id, <= 300 bytes", t and t["card"] == "atlas-payout1-20261117" and len(raw) <= 300,
              len(raw))
        check("e5 no account id / name in the block", "MFFU" not in raw and "0001" not in raw, raw)
        check("e6 older than 6 h: None", C.read_tiny(tmp, now=AFTER + 7 * 3600) is None)
        bad = C.tick(now=AFTER, root=tmp, pv=("not a plan", None))
        check("e7 a broken plan never raises", isinstance(bad, dict))
        not_yet = C.plan(tr(), 883.0, "2026-12-02")
        tmp2 = os.path.join(tmp, "two")
        C.tick(now=AFTER, root=tmp2, sender=lambda a: True, pv=(not_yet, None))
        st2 = json.load(open(os.path.join(tmp2, "data", C.STATE_NAME), encoding="utf-8"))
        check("e8 not eligible: no card, no alert", not st2["cards"] and not st2["sent"] and (C.read_tiny(tmp2, now=AFTER) or {}).get("card") is None)
        check("e9 rt: building with the book = NinjaTrader is not posted (the ext posts are full)", C.read_tiny(tmp2, now=AFTER) is None,
              str(C.read_tiny(tmp2, now=AFTER)))
        check("e10 rt: a slow forecast is not capped at ~28 trading days", len(C.trading_days("2026-12-02", 60)) == 60)
        from tools import pc_report as _R
        check("e11 rt: pyc / pps / recon are placed in EXT_ORDER before the Kalshi blocks",
              _R.EXT_ORDER.index("pyc") < _R.EXT_ORDER.index("kalshi_rewards") and "pps" in _R.EXT_ORDER and "recon" in _R.EXT_ORDER)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_f():
    tmp = tempfile.mkdtemp(prefix="pcard_dec_")
    try:
        elig = C.plan(tr(profit=1563.0, cycle_profit=1563.0), 1563.0, "2026-12-02")
        feed = {"pyc": C.tiny(elig, card_on=True)}
        c = C.card_from_feed(feed)
        own = C.card(elig)
        check("f1 card_from_feed rebuilds the same card", c and c["id"] == own["id"] and c["question"] == own["question"], c)
        check("f2 the card: question with $, Yes/No/Later, recommend yes (owner's first-payout-small plan)",
              "$463" in c["question"] and c["options"] == ["yes", "no", "later"] and c["recommend"] == "yes")
        check("f3 no card id in the block: no card", C.card_from_feed({"pyc": C.tiny(elig)}) is None and C.card_from_feed({}) is None)
        p = os.path.join(tmp, "decisions.json")
        json.dump({"v": 1, "kind": "olympus-decisions", "items": [{"id": "x", "question": "q", "status": "no"}]}, open(p, "w"))
        r1 = C.add_card(c, p)
        doc = json.load(open(p))
        doc["items"][-1]["status"] = "done"
        json.dump(doc, open(p, "w"))
        r2 = C.add_card(c, p)
        n = sum(1 for i in json.load(open(p))["items"] if i["id"] == c["id"])
        check("f4 added once; never twice (even after it was answered)", r1.get("added") and r2.get("added") is False and n == 1, [r1, r2, n])
        check("f5 not a payout card: refused", not C.add_card({"id": "blitz-graduated", "question": "$1"}, p)["ok"])
        full = C.card(C.plan(tr(profit=2500.0, cycle_profit=2500.0, best_day=600.0), 2500.0, "2026-12-02"))
        check("f6 the full $1,000: 'request payout #1 now, $1,000 ($800 to you)?'", "$1,000 ($800 to you)" in full["question"])
        d = json.load(open(os.path.join(ROOT, "tools", "web_public", "business", "decisions.json"), encoding="utf-8"))
        check("f7 the real Decide file has no payout card yet (the cloud adds it from the post)",
              not any(str(i.get("id", "")).startswith("atlas-payout") for i in d["items"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_g():
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("g1 pc_report gathers pyc and posts it", 'snap["pyc"] = _pyc.read_tiny' in src and 'out["pyc"] = snap["pyc"]' in src)
    check("g2 pc_report runs the tick after a run", "_pyc.tick()" in src)
    me = open(os.path.join(ROOT, "engine", "payout_card.py"), encoding="utf-8").read()
    check("g3 the module never writes control/command.json or arms anything", "command.json" not in me and "arm(" not in me)


def part_h():
    """e2-bestday 2026-12-03: "bd" = NinjaTrader's own best day this cycle (data/nt_recon.json day $, from the cycle start)."""
    tmp = tempfile.mkdtemp(prefix="pcard_bd_")
    try:
        os.makedirs(os.path.join(tmp, "data"))
        rec = {"t": int(AFTER), "hist": [
            {"day": "2026-11-14", "rows": [{"label": "ATLAS funded 25K", "nt_day": 900.0}]},          # before the cycle: out
            {"day": "2026-11-20", "rows": [{"label": "ATLAS funded 25K", "nt_day": 380.0}, {"label": "Zlarior 50K", "nt_day": 2000.0}]},
            {"day": "2026-12-01", "rows": [{"label": "ATLAS funded 25K", "nt_day": 400.0}]},
            {"day": "2026-12-02", "rows": [{"label": "ATLAS funded 25K", "nt_day": -120.0}]}]}
        json.dump(rec, open(os.path.join(tmp, "data", "nt_recon.json"), "w"))
        check("h1 the NinjaTrader best day from the cycle start: $400 (not the 50K's $2,000, not a day before the cycle)",
              C.nt_best_day(tmp, "2026-11-17") == 400.0, C.nt_best_day(tmp, "2026-11-17"))
        check("h2 a later cycle start (after a payout) drops the older days", C.nt_best_day(tmp, "2026-12-02") is None
              or C.nt_best_day(tmp, "2026-12-02") <= 0, C.nt_best_day(tmp, "2026-12-02"))
        check("h3 no recon file: None", C.nt_best_day(os.path.join(tmp, "none"), "2026-11-17") is None)
        p = C.plan(tr(cycle_start="2026-11-17", best_day=514.0), 883.0, "2026-12-02")
        check("h4 the plan keeps the cycle start", p.get("cycle_start") == "2026-11-17", p.get("cycle_start"))
        C.tick(now=AFTER, root=tmp, sender=lambda a: True, pv=(p, None))
        check("h5 lead RT D3: NinjaTrader $400 (only reconciled days) vs the book $514, cycle $883: never shown as 50% OK; the building "
              "card stays off (same verdict as the book: over 50%)", C.read_tiny(tmp, now=AFTER) is None, C.read_tiny(tmp, now=AFTER))
        pe = C.plan(tr(cycle_start="2026-11-17", best_day=514.0, profit=1563.0, cycle_profit=1563.0), 1563.0, "2026-12-02")
        C.tick(now=AFTER, root=tmp, sender=lambda a: True, pv=(pe, None))
        t = C.read_tiny(tmp, now=AFTER)
        check("h5b posted anyway: bd = max(NinjaTrader $400, book $514) = $514 (the conservative side), bdb $514",
              t is not None and t.get("bd") == 514 and t.get("bdb") == 514, t)
        rec["hist"][2]["rows"][0]["nt_day"] = 600.0          # NinjaTrader $600 over 50% of $883, the book $300 under
        json.dump(rec, open(os.path.join(tmp, "data", "nt_recon.json"), "w"))
        p6 = C.plan(tr(cycle_start="2026-11-17", best_day=300.0), 883.0, "2026-12-02")
        C.tick(now=AFTER, root=tmp, sender=lambda a: True, pv=(p6, None))
        t = C.read_tiny(tmp, now=AFTER)
        check("h6 NinjaTrader $600 over 50% while the book's $300 is under: posted although building (it flips the verdict), bd 600",
              t is not None and t.get("bd") == 600 and t.get("bdb") == 300, t)
        raw = json.dumps(t, separators=(",", ":"))
        check("h6b still <= 300 bytes, no account id", len(raw) <= 300 and "MFFU" not in raw, len(raw))
        p8 = C.plan(tr(cycle_start="2026-11-17", best_day=514.0), 883.0, "2026-12-02")
        C.tick(now=AFTER, root=tmp, sender=lambda a: True, pv=(p8, None))
        check("h8 the same 50% verdict (NinjaTrader $600, book $514, both over): the building card stays off the full post",
              C.read_tiny(tmp, now=AFTER) is None, C.read_tiny(tmp, now=AFTER))
        os.remove(os.path.join(tmp, "data", "nt_recon.json"))
        check("h7 no NinjaTrader days: no bd (the building card stays off the post)", C.read_tiny(tmp, now=AFTER) is None, C.read_tiny(tmp, now=AFTER))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    for part in (part_a, part_b, part_c, part_d, part_e, part_f, part_g, part_h):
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
