"""A close that NinjaTrader never confirms raises ONE alert once it has blocked another lane for 10 min (find-bot 2026-12-02).

    python -X utf8 -m tests.test_stale_closing_alert        (~1 s, no NinjaTrader, fake adapters)

The one-position / no-hedge guards (engine/rapid._open_leg: RapidAtlas, ComboAtlas, lit25, the Rapid's BLITZ, the extra
accounts' hedge check) fail closed on a partner lane's leg still 'closing'. When that partner stops ticking (its account
has a problem, NinjaTrader frozen) the leg never resolves and entries stay blocked all day, silently. Now: once a closing
leg has been seen by a guard for 10+ min, the partner adapter raises ONE alert for that leg ("close not confirmed for N
min: entries blocked - check NinjaTrader"); a working (protected / pending) leg never alerts; a second leg alerts again.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import rapid as RP  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


class Ad:
    account = "Sim101"

    def __init__(self, legs):
        self.legs, self.alerts = legs, []

    def _risk(self, text, alert=False):
        if alert:
            self.alerts.append(text)


def main() -> int:
    t = [1_800_000_000.0]
    keep = getattr(RP, "_STALE_CLOCK", None)
    RP._STALE_CLOCK = lambda: t[0]
    try:
        ad = Ad([{"status": "closing", "dir": 1, "side": "BUY", "entry_id": "LEX1E", "instrument": "MNQ 12-26"}])
        check("a closing leg blocks (as before)", RP._open_leg(ad, 1) is not None)    # the guards ask for the leg's side
        t[0] += 300
        RP._open_leg(ad, 1)
        check("5 min: no alert yet", not ad.alerts, ad.alerts)
        t[0] += 360
        RP._open_leg(ad, 1)
        check("11 min: ONE alert naming the wait and what to check", len(ad.alerts) == 1 and "not confirmed" in ad.alerts[0]
              and "NinjaTrader" in ad.alerts[0], ad.alerts)
        t[0] += 1800
        RP._open_leg(ad, None)
        check("later checks: still one alert for that leg", len(ad.alerts) == 1, ad.alerts)
        ad.legs.append({"status": "closing", "dir": -1, "side": "SELL", "entry_id": "LEX2E", "instrument": "MNQ 12-26"})
        RP._open_leg(ad, -1)
        t[0] += 700
        RP._open_leg(ad, -1)
        check("another closing leg: its own alert", len(ad.alerts) == 2, ad.alerts)
        ad2 = Ad([{"status": "protected", "dir": 1, "side": "BUY", "entry_id": "LEX3E", "instrument": "MNQ 12-26"}])
        RP._open_leg(ad2, 1)
        t[0] += 3600
        RP._open_leg(ad2, 1)
        check("a protected (working) leg never alerts", not ad2.alerts, ad2.alerts)
    finally:
        if keep is not None:
            RP._STALE_CLOCK = keep
    bad = [n for n, ok in RESULTS if not ok]
    print(f"stale closing alert: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
