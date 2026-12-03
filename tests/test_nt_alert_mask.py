"""e7 2026-12-02 (lead): the adapter's phone alerts printed the full NinjaTrader account Name (the pending-entry alert "is the
account name '<Name>' ... right?", the kill / entry-cap / flat-time alerts). Every alert now leaves the adapter masked like the
rest (engine/notify.mask_ids: ...last4). The local log keeps the full Name (the PC only).

    python -X utf8 -m tests.test_nt_alert_mask     # seconds, temp folders only, nothing sent to a broker
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tests import test_atlas_stopmoved as SM  # noqa: E402

FAILS = []
FAKE_ID = "MFFUEVTEST000099990"          # not a real account: the shape of one


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:400]}"), flush=True)
    if not ok:
        FAILS.append(name)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_ntmask_")
    try:
        now = [SM.ET0 + 5]
        ad, fake = SM.adapter(tmp, now)
        got = []
        ad._alert_fn = lambda t: got.append(t)
        fake.hold_market = True                             # the entry is taken but never filled
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        check("entry sent, fill not reported (pending)", ad.legs and ad.legs[0]["status"] == "pending", r)
        ad.account = FAKE_ID                                # the Name the pending alert prints (shape of a real MFFU Name)
        now[0] += ad.pending_timeout + 5
        ad.tick()
        txt = " | ".join(got)
        check("the pending-entry alert went out", "not confirmed" in txt, got)
        check("... with the account masked (...9990), never the full Name", FAKE_ID not in txt and "...9990" in txt, txt)
        got.clear()
        ad._risk(f"KILL ({FAKE_ID}) could not reach NinjaTrader", alert=True)
        check("every adapter alert is masked (kill text)", got and FAKE_ID not in got[0] and "...9990" in got[0], got)
        # D2 red team: the Name in another letter case, and a sub-account push label without an "account" key
        ad.sim = False
        got.clear()
        ad._risk(f"flatten {FAKE_ID.lower()} now", alert=True)
        check("D2: the Name in lower case is masked too", got and FAKE_ID.lower() not in got[0] and "9990" in got[0], got)
        ad.push_as = {"suffix": ":acctb"}
        lab = ad._push_account()
        check("D2: push_as without an 'account' key: the push label is ...last4, never the full Name",
              FAKE_ID not in lab and lab.endswith("9990"), lab)
        ad.push_as = {"account": "ATLAS 25K", "suffix": ":acctb"}
        check("D2: push_as with its label: unchanged", ad._push_account() == "ATLAS 25K", ad._push_account())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nnt alert mask: {'ALL PASS' if not FAILS else 'FAILED: ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
