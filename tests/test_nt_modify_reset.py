"""e7 2026-12-02 (adversarial pass on the order paths): a stop move (LIT's breakeven CHANGE) while NinjaTrader's reports were
reset (NinjaTrader restarted mid-trade: outgoing\\ wiped, adapter.nt_reset set). NinjaTrader may no longer know the bot's
order id, so the CHANGE can be ignored; the adapter still wrote the new stop on its leg and answered ok -> the bot believed
the trade was at breakeven while the broker stop was the first stop (a full stop-out where breakeven was planned).
Now: the CHANGE still goes (harmless if unknown), the leg keeps its last CONFIRMED stop (stop_req notes the request), the
answer is not ok and the owner is told once to check the stop line in NinjaTrader.

    python -X utf8 -m tests.test_nt_modify_reset     # seconds, temp folders only, nothing sent to a broker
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


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_ntmodreset_")
    try:
        now = [SM.ET0 + 5]
        ad, fake = SM.adapter(tmp, now)
        risks = []
        ad._alert_fn = lambda *a: risks.append(a)
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": SM.STOP, "target": SM.TARGET, "entry": SM.ENTRY, "entry_t": SM.ET0})
        check("bracket in", r.get("ok"), r)
        r = ad.send({"side": "modify", "stop": SM.ENTRY, "entry_t": SM.ET0})
        check("normal: the breakeven move is ok and the leg's stop is the entry", r.get("ok") and ad.legs[0]["stop"] == SM.ENTRY, r)
        # NinjaTrader restarts mid-trade: its order reports are gone
        ad.nt_reset = {"since": now[0], "files": ["x"], "insts": [ad.legs[0]["instrument"]]}
        for f in os.listdir(fake.out):
            if f.startswith("LE"):
                os.remove(os.path.join(fake.out, f))
        new = SM.ENTRY + 5.0
        n0 = len(fake.files)
        r = ad.send({"side": "modify", "stop": new, "entry_t": SM.ET0})
        sent = any("CHANGE" in ln for _, lines in fake.files[n0:] for ln in lines) or any(
            "CHANGE" in open(os.path.join(fake.inc, f)).read() for f in os.listdir(fake.inc))
        check("after a NinjaTrader restart: NOT ok, the leg keeps its last confirmed stop, the request is noted",
              not r.get("ok") and ad.legs[0]["stop"] == SM.ENTRY and ad.legs[0].get("stop_req") == new, (r, ad.legs[0].get("stop")))
        check("... the answer says why (NinjaTrader restarted: check the stop line)", "restart" in str(r.get("error") or "").lower(), r)
        check("... the CHANGE itself still went out (harmless if NinjaTrader lost the id)", sent, fake.files[n0:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nnt modify reset: {'ALL PASS' if not FAILS else 'FAILED: ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
