"""e7 2026-12-02: the NinjaTrader adapter's retired legs (history: exit_fill_px, exit_kind, stop_moved) survive a restart.

Before: history lived in memory only, so a restart between a broker fill and the lane's booking (account B's moved-stop
booking, engine/hand_truth.closed_leg, of_lane / blitz_lane) lost exit_fill_px and the booking fell back to a guessed price.
Now _save writes the last HIST_KEEP retired legs of TODAY's trading day and _apply_state restores them; an earlier trading
day's history is not carried.

    python -X utf8 -m tests.test_nt_history_persist     # seconds, temp folders only, nothing sent to a broker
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

from engine import ninjatrader as NT  # noqa: E402
from tests import test_atlas_stopmoved as SM  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:400]}"), flush=True)
    if not ok:
        FAILS.append(name)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_nthist_")
    try:
        now = [SM.ET0 + 5]
        ad, fake = SM.adapter(tmp, now)
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        lg = ad.legs[0] if ad.legs else {}
        check("a LONG 2 MNQ bracket goes in", r.get("ok") and lg.get("status") == "protected", r)
        fake.orders[lg["stop_id"]]["stop"] = SM.ENTRY           # the owner drags the stop to breakeven; it fills there
        fake.move(SM.ENTRY)
        SM.tick(ad, fake, now)
        h = ad.history[-1] if ad.history else {}
        check("retired 'stop filled' with exit_fill_px in memory", h.get("exit_fill_px") == SM.ENTRY, h)
        st = json.load(open(ad.state_path, encoding="utf-8"))
        check("the state file holds the retired leg (exit_fill_px, stop_moved)",
              any(x.get("exit_fill_px") == SM.ENTRY and x.get("stop_moved") for x in st.get("history") or []), st.get("history"))
        ad2 = NT.NinjaTraderAdapter(dict(ad._test_cfg), clock=lambda: now[0])
        h2 = next((x for x in ad2.history if int(x.get("entry_t") or 0) == SM.ET0), {})
        check("restart: the retired leg is back (exit_fill_px, exit_kind, stop_moved, closed) and NOT an open leg",
              h2.get("exit_fill_px") == SM.ENTRY and h2.get("exit_kind") == "STOP" and h2.get("stop_moved") is True
              and h2.get("closed") == "stop filled" and not ad2.legs, (h2, ad2.legs))
        from engine import hand_truth as HT
        try:
            got = HT.closed_leg(ad2, SM.ET0, now[0])
        except Exception as e:
            got = repr(e)
        check("hand_truth.closed_leg finds the exit fill after the restart", "27257.5" in json.dumps(got, default=str), got)
        # bounded: many retired legs -> only HIST_KEEP saved
        for i in range(40):
            ad2.history.append({"entry_t": SM.ET0 + i, "closed": "x", "closed_at": int(now[0])})
        ad2._save()
        st = json.load(open(ad2.state_path, encoding="utf-8"))
        check(f"bounded: at most {NT.NinjaTraderAdapter.HIST_KEEP} retired legs saved",
              len(st.get("history") or []) <= NT.NinjaTraderAdapter.HIST_KEEP, len(st.get("history") or []))
        # an earlier trading day's history is not carried
        later = [now[0] + 86400]
        ad3 = NT.NinjaTraderAdapter(dict(ad._test_cfg), clock=lambda: later[0])
        check("next trading day: yesterday's retired legs are not restored", not list(ad3.history), list(ad3.history)[:2])
        # a corrupt history entry never breaks the restore
        st = json.load(open(ad2.state_path, encoding="utf-8"))
        st["history"] = ["junk", 5, {"entry_t": 1, "closed": "y", "closed_at": int(now[0])}]
        json.dump(st, open(ad2.state_path, "w", encoding="utf-8"))
        ad4 = NT.NinjaTraderAdapter(dict(ad._test_cfg), clock=lambda: now[0])
        check("junk history rows are skipped, dict rows kept", [x.get("closed") for x in ad4.history] == ["y"], list(ad4.history))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nnt history persist: {'ALL PASS' if not FAILS else 'FAILED: ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
