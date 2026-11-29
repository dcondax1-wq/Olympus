"""Dec 10 roll audit gaps (team-rollcheck 2026-11-28). Each check FAILS today = a gap; none touch live code.

    python -X utf8 -m tests.test_rollcheck_gaps

G1. contract_expiry() reads only 'MNQ ##-##'; inst_key() (same file) also reads 'MNQ DEC26'. A pinned / chart name in the display
    style would turn the roll guard (pin check + chart check) OFF silently.
G2. guards._broker_net(): a position left on the OLD contract (MNQ 12-26) after the roll (Thu 12-10) is invisible to the
    reconcile (only today's front month counts) -> bot thinks flat, account holds a micro with no stop.
G3. (regression, passes today) torn state + old-contract position stays unresolved: no file for the new contract is no proof.
    FLAT; an old-contract position (MNQ 12-26 LONG on 12-10) is not looked at -> 'entries allowed again' with a position held.
"""
from __future__ import annotations

import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.ninjatrader import ET, contract_expiry  # noqa: E402
from engine import guards  # noqa: E402
from tests.test_lit_add_safety import World  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)) if info and not ok else ''}")
    RES.append(bool(ok))


def main():
    check("G1. contract_expiry('MNQ DEC26') == (26, 12) like inst_key", contract_expiry("MNQ DEC26") == (26, 12), contract_expiry("MNQ DEC26"))
    w = World()
    w.now[0] = dt.datetime(2026, 12, 10, 10, 0, 3, tzinfo=ET).timestamp()
    ad = w.make("g.json")
    check("order contract on 12-10 is MNQ 03-27", ad._instruments()["micro"] == "MNQ 03-27")
    w.fake.pos[("Sim101", "MNQ 12-26")] = [1, 25000.0]          # one micro left on the old contract
    w.fake._write_pos("Sim101", "MNQ 12-26")
    net, held = guards._broker_net(ad)
    check("G2. _broker_net sees the micro left on MNQ 12-26 after the roll", net == 1 and held, (net, held))
    ad.state_problem = {"since": w.now[0] - 600}
    check("G3. torn state + old-contract position: NOT resolved (entries stay off)", ad._state_problem_resolved() is False)
    from engine.ninjatrader import contract_expiry as _ce     # red team #50: every spelling, the placeholder still None
    got = [_ce(x) for x in ("MNQ 12-26", "MNQ DEC26", "MNQ Dec26 Globex", "MNQ 12-26 Globex", "MNQ 1226", "MNQ ##-##", "")]
    check("G4. rt: contract_expiry reads every NinjaTrader spelling", got == [(26, 12)] * 5 + [None, None], got)
    n = sum(RES)
    print(f"\nroll gaps: {n}/{len(RES)} pass ({len(RES) - n} gaps)")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
