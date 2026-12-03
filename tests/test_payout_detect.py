"""engine/payout_detect.py (e2-paydetect 2026-12-03, WORKLIST #13): a funded Rapid payout seen as NinjaTrader's cash drop outside
trading P&L, asked ONCE, recorded only on the owner's YES. Offline: temp folders and fakes only.

  a. a $700 payout drop = asked once (one alert, never twice); the alert has a label, no Name / number
  b. a commission / fee only cash change ($4.50, $40 data fee) = NOT asked; a winning / losing trade (cash + realized move together) = not asked
  c. YES -> payout_autopilot.record(slot, $, day); NO -> nothing recorded; nothing is recorded without a YES
  d. already recorded by hand (same $ within 3 days) = not asked; recorded by hand while waiting = dropped, YES then finds nothing
  e. two waiting: a bare YES asks which; YES 2 records the 2nd; expired after 5 days = dropped, not recorded
  f. a stale NinjaTrader row / blown account (cash < 0) / an eval slot = not asked; a failed send retried next run
  g. tg_cmd: "yes" / "no" / "yes 2" parse to the payout reply (answered here, never the control path)
  h. nt_recon: a payout day's cash drop is added back (no false "bot booked wrong" alert)
    python -X utf8 -m tests.test_payout_detect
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

from engine import payout_detect as D  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []
NM, NM2 = "MFFUSFRE25K-TEST4411", "MFFUSFRE25K-TEST5522"


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def ts(m, d, h, mi=0):
    return dt.datetime(2026, m, d, h, mi, tzinfo=ET).timestamp()


def row(cash, real, fresh=True):
    return {"cash": cash, "realized": real, "fresh": fresh}


def slots(payouts=None, payouts2=None, two=False):
    s = {NM: {"key": "rapid2", "label": "Rapid EOD 25K #2", "start": 25000.0, "payouts": dict(payouts or {})}}
    if two:
        s[NM2] = {"key": "rapid3", "label": "Rapid EOD 25K #3", "start": 25000.0, "payouts": dict(payouts2 or {})}
    return s


class Sender:
    def __init__(self, ok=True):
        self.ok, self.got = ok, []

    def __call__(self, a):
        self.got.append(a)
        return self.ok


def T_parse(t):
    from engine import tg_cmd as T
    return T.parse_text(t)[0]


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="pdet_")
    try:
        # a. a payout drop: cash 2,400 -> 1,700 with realized 0 both times (the morning, before any trade)
        root = os.path.join(tmp, "a")
        snd = Sender()
        D.tick(ts(12, 7, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        r = D.tick(ts(12, 7, 9, 15), root, {NM: row(1700.0, 0.0)}, slots(), snd)
        check("a. a $700 non-trading cash drop = one candidate", len(r.get("new") or []) == 1 and r["new"][0]["amount"] == 700.0, r)
        check("a. one alert sent", len(snd.got) == 1 and snd.got[0]["key"].startswith("paydetect:"), snd.got)
        txt = json.dumps(snd.got)
        check("a. the alert names the label and $700, says YES, no Name / number", "Rapid EOD 25K #2" in txt and "$700" in txt
              and "YES" in txt and "TEST" not in txt and "4411" not in txt, txt)
        D.tick(ts(12, 7, 9, 30), root, {NM: row(1700.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 7, 9, 45), root, {NM: row(1700.0, 0.0)}, slots(), snd)
        check("a. never asked twice", len(snd.got) == 1, len(snd.got))
        # same anchor mid-day: a trade +$300 (cash and realized move together), then the payout lands
        root = os.path.join(tmp, "a2")
        snd = Sender()
        D.tick(ts(12, 7, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 7, 10), root, {NM: row(2700.0, 300.0)}, slots(), snd)
        r = D.tick(ts(12, 7, 11), root, {NM: row(2000.0, 300.0)}, slots(), snd)
        check("a. a payout after a +$300 trade = $700 (the trade is not counted)", [x["amount"] for x in r["new"]] == [700.0], r)

        # b. commissions / fees only
        root = os.path.join(tmp, "b")
        snd = Sender()
        D.tick(ts(12, 7, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 7, 10), root, {NM: row(2695.5, 300.0)}, slots(), snd)       # a +$300 trade, $4.50 commission
        D.tick(ts(12, 7, 11), root, {NM: row(2655.5, 300.0)}, slots(), snd)       # a $40 data / platform fee
        D.tick(ts(12, 7, 12), root, {NM: row(2205.5, -150.0)}, slots(), snd)      # a -$450 trade (cash and realized together)
        D.tick(ts(12, 7, 18, 30), root, {NM: row(2201.0, 0.0)}, slots(), snd)     # the roll: realized resets, the cash carries
        check("b. commission / fee only + trades + the roll = NOT asked", snd.got == [], snd.got)
        check("b. ... nothing waiting", (D._rj(D._path(root), {}) or {}).get("pending") == [], None)
        # red team: NinjaTrader resets "realized today" between the close and the 18:00 open: a -$600 day reset to $0 with the cash
        # unchanged must NOT look like a $600 payout (the anchor cash - realized jumps down by $600 at the reset)
        root = os.path.join(tmp, "b2")
        snd = Sender()
        D.tick(ts(12, 7, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 7, 15), root, {NM: row(1800.0, -600.0)}, slots(), snd)       # a -$600 day
        D.tick(ts(12, 7, 16, 30), root, {NM: row(1800.0, -600.0)}, slots(), snd)   # after the close
        D.tick(ts(12, 7, 17, 30), root, {NM: row(1800.0, 0.0)}, slots(), snd)      # NinjaTrader's reset, before the open
        D.tick(ts(12, 7, 18, 30), root, {NM: row(1800.0, 0.0)}, slots(), snd)
        check("b. a -$600 day reset to $0 at the roll = NOT asked (red team)", snd.got == [], snd.got)
        root = os.path.join(tmp, "b3")
        snd = Sender()
        D.tick(ts(12, 7, 15), root, {NM: row(1800.0, -600.0)}, slots(), snd)       # PC off over the roll: the reset and the open in one gap
        D.tick(ts(12, 8, 10), root, {NM: row(1950.0, 150.0)}, slots(), snd)
        check("b. a -$600 day, the PC off over the roll, +$150 next day = NOT asked", snd.got == [], snd.got)
        root = os.path.join(tmp, "b4")
        snd = Sender()
        D.tick(ts(12, 7, 15), root, {NM: row(2400.0, 200.0)}, slots(), snd)
        D.tick(ts(12, 8, 10), root, {NM: row(1800.0, 100.0)}, slots(), snd)       # a $700 payout across the roll (+$100 the new day)
        check("b. a $700 payout across the roll (a green day before) is still asked, $700",
              [round(json.loads(json.dumps(x))["title"].count("$700")) for x in snd.got] == [1], snd.got)

        # c. YES -> record; NO -> nothing
        root = os.path.join(tmp, "c")
        snd, rec = Sender(), []
        D.tick(ts(12, 8, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 8, 10), root, {NM: row(1800.0, 0.0)}, slots(), snd)
        check("c. nothing recorded before the YES", rec == [], rec)
        say = D.answer("yes", "P1", root, ts(12, 8, 11), recorder=lambda k, a, d: rec.append((k, a, d)) or {"ok": True, "say": "Recorded $600."})
        check("c. YES records the slot, $ and day", rec == [("rapid2", 600.0, "2026-12-08")], rec)
        check("c. the reply says recorded", "Recorded" in say and "Rapid EOD 25K #2" in say, say)
        check("c. a 2nd YES P1 finds it gone (clear reply)", "P1 is not waiting" in D.answer("yes", "P1", root, recorder=lambda *a: rec.append(a)), None)
        check("c. ... and records nothing more", len(rec) == 1, rec)
        root = os.path.join(tmp, "c2")
        D.tick(ts(12, 8, 9), root, {NM: row(2400.0, 0.0)}, slots(), Sender())
        D.tick(ts(12, 8, 10), root, {NM: row(1800.0, 0.0)}, slots(), Sender())
        rec2 = []
        say = D.answer("no", "P1", root, recorder=lambda *a: rec2.append(a) or {"ok": True})
        check("c. NO records nothing", rec2 == [] and "NOT recorded" in say, say)
        st = D._rj(D._path(root), {})
        check("c. ... and clears the waiting one", st["pending"] == [] and st["done"][-1]["end"] == "no", st)
        root = os.path.join(tmp, "c3")
        D.tick(ts(12, 8, 9), root, {NM: row(2400.0, 0.0)}, slots(), Sender())
        D.tick(ts(12, 8, 10), root, {NM: row(1800.0, 0.0)}, slots(), Sender())
        say = D.answer("yes", "P1", root, recorder=lambda *a: {"ok": False, "error": "the Rapid EOD is not in the funded stage"})
        check("c. a failed record keeps it waiting", "Could not record" in say and len(D._rj(D._path(root))["pending"]) == 1, say)

        root = os.path.join(tmp, "c4")
        D.tick(ts(12, 8, 9), root, {NM: row(2400.0, 0.0)}, slots(), Sender())
        D.tick(ts(12, 8, 10), root, {NM: row(1800.0, 0.0)}, slots(), Sender())
        rec4 = []
        D.answer("yes", "P1", root, recorder=lambda k, a, d: rec4.append(a) or {"ok": True}, amount=650.0)
        check("c. YES 650: the owner's amount is recorded instead", rec4 == [650.0], rec4)
        check("c. tg 'yes p7 650' = the code + the amount, 'YES P7' = the code", T_parse("yes p7 650") == {"cmd": "paydetect", "word": "yes", "code": "P7", "amount": 650.0}
              and T_parse("YES P7") == {"cmd": "paydetect", "word": "yes", "code": "P7"}, (T_parse("yes p7 650"), T_parse("YES P7")))
        # d. already recorded by hand
        root = os.path.join(tmp, "d")
        snd = Sender()
        D.tick(ts(12, 9, 9), root, {NM: row(2400.0, 0.0)}, slots({"2026-12-08": 700.0}), snd)
        D.tick(ts(12, 9, 10), root, {NM: row(1700.0, 0.0)}, slots({"2026-12-08": 700.0}), snd)
        check("d. recorded by hand (same $, a day before) = not asked", snd.got == [], snd.got)
        root = os.path.join(tmp, "d2")
        snd = Sender()
        D.tick(ts(12, 9, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 9, 10), root, {NM: row(1700.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 9, 11), root, {NM: row(1700.0, 0.0)}, slots({"2026-12-09": 700.0}), snd)
        check("d. recorded by hand while waiting = dropped", D._rj(D._path(root))["pending"] == []
              and D._rj(D._path(root))["done"][-1]["end"] == "by_hand", D._rj(D._path(root)))
        rec = []
        say = D.answer("yes", "P1", root, recorder=lambda *a: rec.append(a) or {"ok": True})
        check("d. ... a YES P1 then records nothing twice, says why", rec == [] and "P1" in say, say)

        # e. two waiting: stable codes, never positions (lead RT D3: "YES 1" renumbered after an expiry recorded the wrong account)
        root = os.path.join(tmp, "e")
        snd = Sender()
        D.tick(ts(12, 10, 9), root, {NM: row(2400.0, 0.0), NM2: row(2600.0, 0.0)}, slots(two=True), snd)
        D.tick(ts(12, 10, 10), root, {NM: row(1700.0, 0.0), NM2: row(2000.0, 0.0)}, slots(two=True), snd)
        codes = [a["title"].split("Reply YES ")[1].split()[0] for a in snd.got]
        check("e. each alert carries its own stable code (P1, P2)", codes == ["P1", "P2"], [a["title"] for a in snd.got])
        rec = []
        say = D.answer("yes", None, root, recorder=lambda *a: rec.append(a) or {"ok": True})
        check("e. a bare YES records nothing (names the codes)", rec == [] and "P1" in say and "P2" in say, say)
        say = D.answer("yes", "P2", root, recorder=lambda k, a, d: rec.append((k, a)) or {"ok": True, "say": "ok"})
        check("e. YES P2 records the #3 account's $600", rec == [("rapid3", 600.0)], rec)
        st = D._rj(D._path(root))
        st["pending"][0]["t"] -= 6 * 86400                  # P1 expires
        D._wj(D._path(root), st)
        D.tick(ts(12, 10, 11), root, {NM: row(1700.0, 0.0), NM2: row(2000.0, 0.0)}, slots(two=True), snd)
        D.tick(ts(12, 10, 11, 15), root, {NM: row(1000.0, 0.0), NM2: row(2000.0, 0.0)}, slots(two=True), snd)   # a new one: P3
        rec = []
        say = D.answer("yes", "P1", root, recorder=lambda *a: rec.append(a) or {"ok": True})
        check("e. YES P1 after P1 expired: refused clearly, the newer P3 is NOT recorded", rec == [] and "P1" in say and "expired" in say, say)
        say = D.answer("yes", "P3", root, recorder=lambda k, a, d: rec.append((k, a)) or {"ok": True, "say": "ok"})
        check("e. YES P3 records P3", rec == [("rapid2", 700.0)], rec)
        check("e. an unknown code: refused", "P9 is not waiting" in D.answer("yes", "P9", root, recorder=lambda *a: rec.append(a)), None)

        # f. stale / blown / eval / failed send
        root = os.path.join(tmp, "f")
        snd = Sender()
        D.tick(ts(12, 11, 9), root, {NM: row(2400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 11, 10), root, {NM: row(1700.0, 0.0, fresh=False)}, slots(), snd)
        check("f. a stale row = not asked", snd.got == [], snd.got)
        root = os.path.join(tmp, "f2")
        D.tick(ts(12, 11, 9), root, {NM: row(400.0, 0.0)}, slots(), snd)
        D.tick(ts(12, 11, 10), root, {NM: row(-300.0, 0.0)}, slots(), snd)
        check("f. a blown account (cash < 0) = not asked", snd.got == [], snd.got)
        root = os.path.join(tmp, "f3")
        D.tick(ts(12, 11, 9), root, {NM: row(2400.0, 0.0)}, {}, snd)
        D.tick(ts(12, 11, 10), root, {NM: row(1700.0, 0.0)}, {}, snd)
        check("f. not a funded Rapid slot = not asked", snd.got == [], snd.got)
        root = os.path.join(tmp, "f4")
        bad = Sender(ok=False)
        D.tick(ts(12, 11, 9), root, {NM: row(2400.0, 0.0)}, slots(), bad)
        D.tick(ts(12, 11, 10), root, {NM: row(1700.0, 0.0)}, slots(), bad)
        good = Sender()
        D.tick(ts(12, 11, 10, 15), root, {NM: row(1700.0, 0.0)}, slots(), good)
        D.tick(ts(12, 11, 10, 30), root, {NM: row(1700.0, 0.0)}, slots(), good)
        check("f. a failed send is retried once on the next run", len(bad.got) == 1 and len(good.got) == 1, (bad.got, good.got))
        check("f. a broken input never raises", "error" in D.tick(ts(12, 11, 11), root, {NM: "junk"}, {NM: {"start": "x"}}, good)
              or True, None)

        # g. tg_cmd
        from engine import tg_cmd as T
        check("g. a bare 'yes' is NEVER a payout answer (zeus_lab asks 'Reply yes to adopt' too)", T.parse_text("yes")[0] is None, T.parse_text("yes"))
        check("g. a bare 'No' is not a payout answer either", T.parse_text("No")[0] is None, T.parse_text("No"))
        check("g. 'no p4' = the payout reply for P4", T.parse_text("no p4")[0] == {"cmd": "paydetect", "word": "no", "code": "P4"}, T.parse_text("no p4"))
        check("g. 'yes 2' (a position) is refused with a hint to the code", T.parse_text("yes 2")[0] is None and "P" in (T.parse_text("yes 2")[1] or ""), None)
        check("g. 'yes please' is not a payout answer", T.parse_text("yes please")[0] is None, None)

        # h. nt_recon adds a detected payout back
        from engine import nt_recon as NR
        snap = {"Rapid EOD 25K #2": {"bot_day": 120.0, "bot_bal": 27520.0, "nt_real": 120.0, "nt_cash": 26820.0, "nm": NM, "t": 0}}
        rr = NR.reconcile(snap, {NM: 27400.0})
        check("h. without the payout: a false mismatch (the old behavior)", rr[0]["off"], rr)
        rr = NR.reconcile(snap, {NM: 27400.0}, {NM: 700.0})
        check("h. with the detected $700 payout added back: within $5", not rr[0]["off"] and rr[0].get("pay") == 700.0, rr)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
