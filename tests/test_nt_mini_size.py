"""e7 2026-12-02 (lead): a hand NQ mini on the bot's account was invisible to the adapter's size / position checks (they read
only the order's own contract, MNQ). An entry or a scale-in add on top of it = the account holds 10 MNQ more than the bot's
sizing allowed (an MFFU max-position breach or a bigger loss than the eval room). Now every NQ-family position on the account
counts (NQ = 10 MNQ, any contract month): an entry is refused while any is open, an add is refused unless the account's
NQ-family position is exactly the bot's own bracket.

    python -X utf8 -m tests.test_nt_mini_size     # seconds, temp folders only, nothing sent to a broker
"""
from __future__ import annotations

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


def hand(fake, acct, inst, q):
    fake.pos[(acct, inst)] = [q, SM.ENTRY]
    fake._write_pos(acct, inst)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_ntmini_")
    try:
        now = [SM.ET0 + 5]
        ad, fake = SM.adapter(tmp, now)
        mini = ad._instruments()["mini"]
        micro = ad._instruments()["micro"]
        hand(fake, ad.account, mini, 1)                      # the owner holds 1 NQ by hand (same side)
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        check("a hand LONG 1 NQ on the account: the bot's LONG 2 MNQ entry is REFUSED (NQ counts as 10 MNQ)",
              not r.get("ok") and "REFUSED" in str(r.get("error")) and not ad.legs, r)
        hand(fake, ad.account, "NQ 03-27", -1)              # another month, other side
        hand(fake, ad.account, mini, 0)
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        check("a hand NQ of another contract month: also refused", not r.get("ok") and not ad.legs, r)
        hand(fake, ad.account, "NQ 03-27", 0)
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        check("all flat: the entry goes as before", r.get("ok") and ad.legs and ad.legs[0]["status"] == "protected", r)
        lg = ad.legs[0]
        r = ad.send({"side": "modify", "stop": SM.ENTRY, "entry_t": SM.ET0})
        check("breakeven move ok", r.get("ok"), r)
        hand(fake, ad.account, mini, 1)                      # the owner adds 1 NQ by hand on top
        r = ad.send({"sym": "NQ", "side": "add", "qty": 2, "stop": SM.ENTRY, "entry_t": SM.ET0, "n": 1, "dir": 1})
        check("a hand NQ appears next to the bot's bracket: the scale-in add is REFUSED",
              not r.get("ok") and "REFUSED" in str(r.get("error")) and not lg.get("adds"), r)
        hand(fake, ad.account, mini, 0)
        r = ad.send({"sym": "NQ", "side": "add", "qty": 2, "stop": SM.ENTRY, "entry_t": SM.ET0, "n": 1, "dir": 1})
        check("the hand NQ is gone: the add goes as before", r.get("ok") or r.get("pending"), r)
        _ = micro
        # D2: a stale non-flat row of an OLD contract month blocks every entry until NinjaTrader clears it: one clear alert
        tmp2 = tempfile.mkdtemp(dir=tmp)
        now2 = [SM.ET0 + 5]
        ad2, fake2 = SM.adapter(tmp2, now2)
        got = []
        ad2._alert_fn = lambda t: got.append(t)
        hand(fake2, ad2.account, "MNQ 09-26", 2)
        r1 = ad2.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        r2 = ad2.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0 + 60})
        old = [t for t in got if "old contract month" in t]
        check("D2: an old-month MNQ 09-26 row blocks the entry, ONE alert naming the fix (close / clear it in NinjaTrader)",
              not r1.get("ok") and not r2.get("ok") and len(old) == 1 and "close" in old[0].lower(), (r1, got))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nnt mini size: {'ALL PASS' if not FAILS else 'FAILED: ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
