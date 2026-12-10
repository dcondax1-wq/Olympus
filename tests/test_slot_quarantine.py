"""night-pcfix (2026-12-10): a NinjaTrader account that never answers is quarantined for the day (engine/slot_quarantine.py).

    python -X utf8 -m tests.test_slot_quarantine          (~2 s, offline: engine/ninjatrader._FakeNT on Sim accounts)

Dec 9: the Rapid 50K slot #3 was never bought but is armed; NinjaTrader took its order files and never answered ("entry not
filled within 5s (state None)" at 09:31 and 15:36) while it answered the other accounts.
a. Two lanes of the phantom account (ATLAS + LIT, two adapters, one account) each send an entry; NinjaTrader answers the real
   account but never the phantom: the 1st miss = nothing, the 2nd = QUARANTINED, ONE loud line (phone alert + order problem for
   the status post), a 3rd lane's entry and an add are REFUSED with the remove-the-slot text, status() shows it.
b. Never another account: the answering account still trades; the phantom's exit / flatten path is not refused.
c. Reset by rule: the next trading day starts clean; a restart (empty registry) starts clean; LE_SLOT_QUARANTINE=0 = never.
d. Never on NinjaTrader itself: no other account answered within 30 min (NinjaTrader closed / frozen) = 2+ misses, no quarantine;
   an account that answered earlier today (alive, a lag) = never quarantined.
   (a-d run with LE_SLOT_QUARANTINE=block, the opt-in blocking mode.)
e. red team 2026-12-10: the DEFAULT is ALERT ONLY (a new PC service observes and reports first): the same Dec 9 replay = the
   same ONE loud line (NO ANSWER, 'entries still go out'), but the 3rd entry is SENT, the entry gate is open, status() shows
   the line under "no_answer" and "quarantined" stays empty.
f. block mode: the account answers again after the quarantine (its connection came back) = lifted at once, never re-flagged
   that day; an OLD answer (file time before the quarantine) lifts nothing.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import slot_quarantine as SQ  # noqa: E402
from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT  # noqa: E402

RES = []
REAL, PHANTOM = "Sim101", "Sim103"


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


class PhantomNT(_FakeNT):
    """NinjaTrader that takes every order file but never creates / reports an order of the phantom account. Its files carry
    the test's clock as their time (the adapter reads an answer's time from the file, as on the PC)."""
    clock = None

    def _do(self, line):
        if line.startswith(f"PLACE;{PHANTOM};"):
            return
        return super()._do(line)

    def _write(self, name, text):
        super()._write(name, text)
        if self.clock is not None:
            t = self.clock()
            os.utime(os.path.join(self.out, name), (t, t))


class World:
    def __init__(self, tmp, t0):
        self.tmp = tmp
        self.folder = os.path.join(tmp, "NinjaTrader 8")
        self.now = [t0]
        self.fake = PhantomNT(self.folder)
        self.fake.clock = lambda: self.now[0]
        self.alerts = []
        self.n = 0

    def adapter(self, account, name):
        self.n += 1
        cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": self.folder, "nt_account": account,
               "params": {"max_micros": 40, "flat_mod": 955}, "nt_session_from": 120, "nt_max_entries_day": 999,
               "nt_pending_timeout_s": 5, "nt_state_path": os.path.join(self.tmp, f"s_{name}.json"),
               "nt_audit_log": os.path.join(self.tmp, f"a_{name}.log"), "nt_instrument": "MNQ 12-26"}
        ad = NinjaTraderAdapter(cfg, clock=lambda: self.now[0])
        ad._alert_fn = lambda text, *a, **k: self.alerts.append((account, text))
        ad._sleep = lambda s: (self.fake.process(), self.now.__setitem__(0, self.now[0] + s))
        return ad

    def entry(self, ad, side="buy", px=25020.0):
        self.now[0] += 60
        T = int(self.now[0])
        d = 1 if side == "buy" else -1
        return ad.send({"sym": "NQ", "side": side, "qty": 2, "stop": px - d * 30, "target": px + d * 60, "entry": px, "entry_t": T})

    def ticks(self, ads, k=3, step=5):
        for _ in range(k):
            self.now[0] += step
            for ad in ads:
                ad.tick()
            self.fake.process()


def et(y, m, d, hh, mm) -> float:
    return dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp()


def main() -> int:
    tmp = []
    keep = os.environ.pop("LE_SLOT_QUARANTINE", None)
    try:
        os.environ["LE_SLOT_QUARANTINE"] = "block"             # a-d: the opt-in blocking mode
        # a. ------------------------------------------------------------------------------------------------ the Dec 9 replay
        SQ.reset()
        d = tempfile.mkdtemp(prefix="le_sq_"); tmp.append(d)
        w = World(d, et(2026, 12, 9, 9, 25))
        real = w.adapter(REAL, "real")
        atlas_p, lit_p, blitz_p = w.adapter(PHANTOM, "p_atlas"), w.adapter(PHANTOM, "p_lit"), w.adapter(PHANTOM, "p_blitz")
        r0 = w.entry(real)
        w.ticks([real])
        check("a0 the real account's entry fills and NinjaTrader answers it", r0.get("ok") and real.legs and real.legs[0]["status"] == "protected",
              (r0, real.legs[:1]))
        r1 = w.entry(atlas_p, "sell")
        w.ticks([real, atlas_p], k=3)
        snap = SQ.snapshot().get(PHANTOM.lower()) or {}
        check("a1 09:31 the phantom's ATLAS entry: no answer = miss 1, NOT quarantined yet", atlas_p.legs and snap.get("n") == 1
              and not snap.get("q") and not SQ.quarantined(PHANTOM, "2026-12-09"), (r1, snap))
        n_alerts = len(w.alerts)
        r2 = w.entry(lit_p, "sell")
        w.ticks([real, atlas_p, lit_p], k=3)
        q = SQ.quarantined(PHANTOM, "2026-12-09")
        check("a2 the 2nd miss (another lane, same account) = QUARANTINED", lit_p.legs and bool(q) and "QUARANTINED" in q, (r2, SQ.snapshot()))
        loud = [t for a, t in w.alerts[n_alerts:] if "QUARANTINED" in t]
        check("a3 ONE loud phone line with what to do (remove the slot / check the Name)", len(loud) == 1
              and "remove its slot" in loud[0] and "--off --slot" in loud[0], w.alerts[n_alerts:])
        check("a4 the order problem (PC status post 'op') says QUARANTINED", "QUARANTINED" in str((lit_p.order_problem or {}).get("text")),
              lit_p.order_problem)
        r3 = w.entry(blitz_p, "sell")
        check("a5 a 3rd lane's new entry on the phantom: REFUSED with the quarantine text, nothing written",
              r3.get("ok") is False and "QUARANTINED" in str(r3.get("error")) and not blitz_p.legs, r3)
        g = atlas_p._gate("entry")
        check("a6 an add / any entry gate on the phantom account is refused too", g and "QUARANTINED" in g["error"], g)
        check("a7 status() shows it (the dashboard / Live page)", "QUARANTINED" in str(blitz_p.status().get("quarantined")))
        w.ticks([real, atlas_p, lit_p, blitz_p], k=2)
        check("a8 still exactly one QUARANTINED alert after more ticks", sum("QUARANTINED" in t for _a, t in w.alerts) == 1, w.alerts)

        # b. ------------------------------------------------------------------------------------------------ only that account
        check("b1 the answering account is never quarantined; its gate is open", not SQ.quarantined(REAL, "2026-12-09")
              and real._gate("entry") is None, real._gate("entry"))
        check("b2 the phantom's modify / exit gates are not the entry gate (stops and exits untouched)", atlas_p._gate("modify") is None,
              atlas_p._gate("modify"))
        rx = atlas_p.send({"sym": "NQ", "side": "exit", "qty": 2, "reason": "TIME", "entry_t": int(w.now[0])})
        check("b3 an exit on the quarantined account is never refused by the quarantine", "QUARANTINED" not in str(rx), rx)

        # c. ------------------------------------------------------------------------------------------------ reset by rule
        check("c1 the next trading day starts clean", SQ.quarantined(PHANTOM, "2026-12-10") is None)
        w.now[0] = et(2026, 12, 10, 9, 0)
        check("c2 ... the adapter's own gate is open again on Dec 10", blitz_p._gate("entry") is None, blitz_p._gate("entry"))
        SQ.reset()
        check("c3 a restart (empty registry) starts clean", SQ.quarantined(PHANTOM, "2026-12-09") is None and SQ.snapshot() == {})
        SQ.note_answer(REAL, 1000.0, "D")
        SQ.note_miss(PHANTOM, 1001.0, "D", env={"LE_SLOT_QUARANTINE": "0"})
        SQ.note_miss(PHANTOM, 1002.0, "D", env={"LE_SLOT_QUARANTINE": "0"})
        check("c4 LE_SLOT_QUARANTINE=0 = never", SQ.quarantined(PHANTOM, "D") is None and SQ.snapshot() == {})

        # d. ------------------------------------------------------------------------------------------------ never on NinjaTrader itself
        SQ.reset()
        SQ.note_answer(REAL, 1000.0, "D")                       # the other account's last answer: 2 h before the misses
        r = [SQ.note_miss(PHANTOM, 1000.0 + 7200 + i, "D") for i in range(3)]
        check("d1 NinjaTrader answered nobody in the last 30 min (closed / frozen): 3 misses, no quarantine", r == [None] * 3
              and SQ.quarantined(PHANTOM, "D") is None, SQ.snapshot())
        SQ.reset()
        SQ.note_answer(REAL, 5000.0, "D")
        SQ.note_answer(PHANTOM, 4000.0, "D")                    # the account answered earlier today: alive
        r = [SQ.note_miss(PHANTOM, 5100.0 + i, "D") for i in range(3)]
        check("d2 an account that answered earlier today (a lag, not a phantom) is never quarantined", r == [None] * 3
              and SQ.quarantined(PHANTOM, "D") is None, SQ.snapshot())
        SQ.reset()
        SQ.note_answer(REAL, 5000.0, "D")
        SQ.note_answer(PHANTOM, 4000.0, "D-1")                  # yesterday's answer does not make it alive today
        r = [SQ.note_miss(PHANTOM, 5100.0 + i, "D") for i in range(2)]
        check("d3 ... but yesterday's answer does not count for today", r[0] is None and bool(r[1]), r)
        SQ.reset()

        # e. ------------------------------------------------------------------------------------------------ default = alert only
        os.environ.pop("LE_SLOT_QUARANTINE", None)
        check("e0 the default mode is alert only", SQ.mode() == "alert" and SQ.mode({"LE_SLOT_QUARANTINE": "1"}) == "alert"
              and SQ.mode({"LE_SLOT_QUARANTINE": "block"}) == "block" and SQ.mode({"LE_SLOT_QUARANTINE": "0"}) == "off")
        d = tempfile.mkdtemp(prefix="le_sq_"); tmp.append(d)
        w = World(d, et(2026, 12, 9, 9, 25))
        real = w.adapter(REAL, "real")
        atlas_p, lit_p, blitz_p = w.adapter(PHANTOM, "p_atlas"), w.adapter(PHANTOM, "p_lit"), w.adapter(PHANTOM, "p_blitz")
        w.entry(real)
        w.ticks([real])
        w.entry(atlas_p, "sell")
        w.ticks([real, atlas_p], k=3)
        n_alerts = len(w.alerts)
        w.entry(lit_p, "sell")
        w.ticks([real, atlas_p, lit_p], k=3)
        loud = [t for a, t in w.alerts[n_alerts:] if "NO ANSWER" in t]
        check("e1 the 2nd miss = ONE loud line that says entries still go out (alert only) + what to do", len(loud) == 1
              and "still go out" in loud[0] and "--off --slot" in loud[0] and not any("QUARANTINED" in t for _a, t in w.alerts),
              w.alerts[n_alerts:])
        check("e2 ... and nothing is quarantined", SQ.quarantined(PHANTOM, "2026-12-09") is None, SQ.snapshot())
        r3 = w.entry(blitz_p, "sell")
        check("e3 a 3rd lane's entry on that account is SENT as before (never refused by the alert; the phantom just never fills)",
              "REFUSED" not in str(r3.get("error")) and len(blitz_p.legs) == 1, r3)
        check("e4 the entry gate stays open", atlas_p._gate("entry") is None, atlas_p._gate("entry"))
        st = blitz_p.status()
        check("e5 status(): the line under no_answer, quarantined empty", "NO ANSWER" in str(st.get("no_answer"))
              and st.get("quarantined") is None, (st.get("no_answer"), st.get("quarantined")))
        w.ticks([real, atlas_p, lit_p, blitz_p], k=3)
        check("e6 still exactly one NO ANSWER alert", sum("NO ANSWER" in t for _a, t in w.alerts) == 1, w.alerts)
        SQ.reset()

        # f. ------------------------------------------------------------------------------------------------ block: lifted on an answer
        env = {"LE_SLOT_QUARANTINE": "block"}
        os.environ["LE_SLOT_QUARANTINE"] = "block"
        SQ.note_answer(REAL, 5000.0, "D")
        SQ.note_miss(PHANTOM, 5010.0, "D", env=env)
        q = SQ.note_miss(PHANTOM, 5020.0, "D", env=env)
        check("f0 block mode: 2 misses = QUARANTINED", bool(q) and SQ.quarantined(PHANTOM, "D", env=env) == q, SQ.snapshot())
        SQ.note_answer(PHANTOM, 4000.0, "D")                    # an old file (written before the quarantine) proves nothing new
        check("f1 an answer older than the quarantine lifts nothing", SQ.quarantined(PHANTOM, "D", env=env) == q, SQ.snapshot())
        SQ.note_answer(PHANTOM, 5600.0, "D")                    # NinjaTrader writes an order state for it again
        check("f2 a fresh answer lifts it at once", SQ.quarantined(PHANTOM, "D", env=env) is None and SQ.flagged(PHANTOM, "D") is None,
              SQ.snapshot())
        r = [SQ.note_miss(PHANTOM, 5700.0 + i, "D", env=env) for i in range(3)]
        check("f3 ... and never re-flagged that day (it answered today)", r == [None] * 3 and SQ.quarantined(PHANTOM, "D", env=env) is None,
              (r, SQ.snapshot()))
        check("f4 block text only in block mode; quarantined() is None in alert mode", SQ.quarantined(PHANTOM, "D", env={}) is None)
        SQ.reset()
    finally:
        SQ.reset()
        if keep is not None:
            os.environ["LE_SLOT_QUARANTINE"] = keep
        for x in tmp:
            shutil.rmtree(x, ignore_errors=True)
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
