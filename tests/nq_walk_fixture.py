"""The 3-Rapid + passed-50K PC post (e6-walk 2026-12-03): the accounts-screen post (tests/test_accounts_screen.post) with the 3rd Rapid
EOD 25K (slot rapid3) added everywhere the PC names an account (accounts[], mf, k7, ar, glance) and the Zlarior 50K PASSED ($53,150,
target reached). Used by tests/test_nq_walk390.py."""
from __future__ import annotations

import copy

from tests.test_accounts_screen import NOW, T, ndjson, post  # noqa: F401


def walk_post(t=T):
    from engine import clock7
    core, exts = post(t=t, lts={"mffu50k_eval": "2026-11-20", "b25k_2": "2026-11-19", "atlas": "2026-11-20", "rapid": "2026-11-17",
                                "rapid2": None, "rapid3": None},
                      on={"lit": True, "atlas": True, "rapid": True, "rapid2": True, "rapid3": True, "x:b25k_2": True},
                      ar={"lit": [1, 0], "atlas": [1, 1], "b25k_2": [1, 1], "rapid": [1, 1], "rapid2": [1, 1], "rapid3": [1, 1]})
    core, exts = copy.deepcopy(core), copy.deepcopy(exts)
    r2 = next(a for a in core["accounts"] if a["id"] == "rapid2")
    r3 = copy.deepcopy(r2)
    r3.update(id="rapid3", name="Rapid EOD 25K #3")
    # the 3rd Rapid sits AT its $1,500 target after one big day: the PC still says "open" (Rapid: best day <= 30% + 4 trading days)
    r3["eval"].update(balance=26520.0, profit=1520.0, to_target=-20.0, room=1000.0, today=60.0, status="open")
    r3["pnl"] = {"today": 60.0}
    core["accounts"].append(r3)
    z = next(a for a in core["accounts"] if a["id"] == "mffu50k_eval")
    z["eval"].update(balance=53150.0, profit=3150.0, to_target=-150.0, status="passed", today=410.0, room=2000.0, floor=51150.0)
    z["pnl"] = {"today": 410.0}
    core["board"]["lit"].update(balance=53150.0, to_target=-150.0, status="passed", today_pnl=410.0, room=2000.0, floor=51150.0)
    mf = exts[0]["x"]["mf"]
    mf["a"].append({"id": "rapid3", "nm": "Rapid EOD 25K #3", "sd": "2026-12-03", "l4": "0011"})
    k7 = clock7.build(mf, {"on": {"lit": True, "atlas": True, "rapid": True, "rapid2": True, "rapid3": True, "x:b25k_2": True}, "last": {}, "lane": {}}, t)
    exts[0]["x"]["k7"] = {"a": [{k: v for k, v in r.items() if v is not None} for r in (k7 or {}).get("a", [])]}
    core["pc"]["glance"] = {"t": t, "bots": [{"id": i, "on": True, "armed": i != "lit", "mode": "LIVE", "room": 1000.0, "mll": 1000.0, "day": 0.0}
                                            for i in ("lit", "atlas", "rapid", "rapid2", "rapid3", "b25k_2")]}
    return core, exts
