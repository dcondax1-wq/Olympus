"""AEGIS risk reservation (research/aegis/fleet/aegis_reserve.py, night-aegis-fleet 2026-12-10): ALLOW / REDUCE / BLOCK with
the binding reason, fail-closed paths, the fleet caps, no hedging, one position per account, release / restart, and the
research module never wired into the bot (no engine import, nothing under engine/ imports it).

    python -X utf8 -m tests.test_aegis_reserve        (also collected by pytest)
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research", "aegis", "fleet"))
import aegis_reserve as AG  # noqa: E402

NOW = 1_765_270_000.0
U1_20 = (20.0 + 0.25) * 2.0 + 1.90          # $42.40: one micro's full stop-out on a 20-point stop (1 tick slip, $1.90)


def clock():
    return NOW


def acct(i, **kw):
    a = {"id": i, "stage": "eval", "balance": 1000.0, "floor": 0.0, "dll": 500.0, "day_pnl": 0.0, "max_micros": 20,
         "asof": NOW, "status": "active"}
    a.update(kw)
    return a


def req(acc, qty=5, sig="S1", d=-1, stop=20.0, strat="ATLAS"):
    return {"signal_id": sig, "strategy": strat, "account": acc, "qty": qty, "stop_pts": stop, "dir": d, "ts": NOW}


def fleet(cfg=None, *accs):
    r = AG.Reserver(cfg, clock=clock)
    for a in accs:
        r.update_account(a)
    return r


def test_risk_unit():
    assert abs(AG.risk1(20.0, AG.DEFAULT_CFG) - U1_20) < 1e-9
    assert abs(AG.risk1(20.0, {**AG.DEFAULT_CFG, "slip_ticks": 2}) - (U1_20 + 0.5)) < 1e-9


def test_allow_plain():
    r = fleet(None, acct("a"))
    d = r.request(req("a", 5))
    assert d.action == AG.ALLOW and d.qty == 5 and abs(d.usd - 5 * U1_20) < 0.01 and d.reservation_id
    assert abs(r.open_usd("a") - round(5 * U1_20, 2)) < 0.01
    assert AG.explain(d).startswith("ALLOW ATLAS on a: 5 micros")


def test_reduce_by_room():
    # room $300, keep $100 -> $200 usable -> 4 micros of $42.40
    r = fleet(None, acct("a", balance=300.0, floor=0.0))
    d = r.request(req("a", 10))
    assert d.action == AG.REDUCE and d.qty == 4, d
    assert "room $300" in d.reasons[-1] and d.limits["room"] == 4


def test_block_by_room():
    r = fleet(None, acct("a", balance=130.0, floor=0.0))      # $30 usable < $42.40
    d = r.request(req("a", 1))
    assert d.action == AG.BLOCK and d.qty == 0 and "does not fit" in d.reasons[-1] and "room" in d.reasons[-1]
    assert r.ledger == []


def test_daily_loss_left():
    r = fleet(None, acct("a", dll=500.0, day_pnl=-400.0))     # $100 left -> 2 micros
    d = r.request(req("a", 5))
    assert d.action == AG.REDUCE and d.qty == 2 and "soft daily loss" in d.reasons[-1]
    r2 = fleet(None, acct("b", dll=500.0, day_pnl=+300.0, balance=5000.0))   # a green day widens the soft day: $800 -> 18
    d2 = r2.request(req("b", 30))
    assert d2.qty == min(18, 20) and d2.action == AG.REDUCE


def test_signal_cap_first_come():
    cfg = {"signal_cap_usd": 300.0}
    r = fleet(cfg, acct("a"), acct("b"), acct("c"))
    d1 = r.request(req("a", 5))          # $212
    d2 = r.request(req("b", 5))          # $88 left -> 2 micros
    d3 = r.request(req("c", 5))          # $3.20 left -> BLOCK
    assert (d1.action, d1.qty) == (AG.ALLOW, 5)
    assert (d2.action, d2.qty) == (AG.REDUCE, 2) and "fleet cap $300" in d2.reasons[-1]
    assert d3.action == AG.BLOCK and "fleet cap $300" in d3.reasons[-1]
    assert r.open_usd() <= 300.0
    d4 = r.request(req("c", 5, sig="S2"))  # a new signal has its own cap
    assert d4.action == AG.ALLOW


def test_fleet_open_cap():
    r = fleet({"fleet_open_cap_usd": 400.0}, acct("a"), acct("b"))
    assert r.request(req("a", 5, sig="S1")).action == AG.ALLOW
    d = r.request(req("b", 5, sig="S2"))
    assert d.action == AG.REDUCE and d.qty == 4 and "all open trades" in d.reasons[-1]


def test_max_accounts_per_signal():
    r = fleet({"max_accounts_per_signal": 2}, acct("a"), acct("b"), acct("c"))
    assert r.request(req("a", 1)).action == AG.ALLOW
    assert r.request(req("b", 1)).action == AG.ALLOW
    d = r.request(req("c", 1))
    assert d.action == AG.BLOCK and "already uses 2 account" in d.reasons[-1]


def test_no_hedge_across_accounts():
    r = fleet(None, acct("a"), acct("b"))
    assert r.request(req("a", 2, sig="L1", d=1, strat="LIT")).action == AG.ALLOW
    d = r.request(req("b", 2, sig="A1", d=-1))
    assert d.action == AG.BLOCK and "no hedging" in d.reasons[-1] and "LIT" in d.reasons[-1]
    assert r.request(req("b", 2, sig="A2", d=1)).action == AG.ALLOW     # same direction is fine


def test_one_position_and_duplicate():
    r = fleet(None, acct("a"))
    d1 = r.request(req("a", 2, sig="S1"))
    assert r.request(req("a", 2, sig="S1")).action == AG.BLOCK            # duplicate request
    d = r.request(req("a", 2, sig="S2", strat="LIT"))
    assert d.action == AG.BLOCK and "one position per account" in d.reasons[-1]
    assert r.release(d1.reservation_id, realized_pnl=-50.0)
    assert r.accounts["a"]["day_pnl"] == -50.0 and r.accounts["a"]["balance"] == 950.0
    assert r.request(req("a", 2, sig="S2", strat="LIT")).action == AG.ALLOW


def test_fail_closed():
    r = fleet(None, acct("a", asof=NOW - 600), acct("p", status="paused"), acct("n", balance=None))
    assert "old" in r.request(req("a")).reasons[-1]
    assert r.request(req("zz")).reasons[-1].startswith("unknown account")
    assert r.request(req("p")).action == AG.BLOCK
    assert r.request(req("n")).action == AG.BLOCK
    r2 = fleet(None, acct("a"))
    assert r2.request(req("a", stop=0)).action == AG.BLOCK
    assert r2.request(req("a", qty=0)).action == AG.BLOCK
    assert r2.request({**req("a"), "dir": 0}).action == AG.BLOCK
    assert r.ledger == [] and r2.ledger == []


def test_half_size_low_room_eval():
    cfg = {"half_below_room_usd": 800.0}
    r = fleet(cfg, acct("e", balance=700.0), acct("f", stage="funded", balance=700.0))
    d = r.request(req("e", 6))
    assert d.qty == 3 and d.action == AG.REDUCE and any("half size" in x for x in d.reasons)
    assert r.request(req("f", 6, sig="S9")).qty == 6                      # funded accounts are not halved


def test_confirm_flat_only_on_fresh_data():
    r = fleet(None, acct("a"), acct("b"))
    r.request(req("a", 1, sig="S1"))
    r.request(req("b", 1, sig="S1"))
    assert r.confirm_flat("a", fresh=False) == 0 and len(r.ledger) == 2
    assert r.confirm_flat("a", fresh=True) == 1 and [x["account"] for x in r.ledger] == ["b"]


def test_restart_keeps_reservations():
    r = fleet({"signal_cap_usd": 500.0}, acct("a"))
    d = r.request(req("a", 3))
    r2 = AG.Reserver.from_json(r.to_json(), clock=clock)
    assert r2.ledger == r.ledger and r2.cfg["signal_cap_usd"] == 500.0
    r2.update_account(acct("a"))
    assert r2.request(req("a", 1, sig="S5")).action == AG.BLOCK           # still one position after the restart
    assert r2.release(d.reservation_id)


def test_allocate_matches_the_sim():
    accs = {"A25": acct("A25", stage="funded", balance=752.0), "Z50": acct("Z50", balance=1486.0), "Z25": acct("Z25", balance=572.0),
            "R1": acct("R1", balance=887.0), "R2": acct("R2", balance=892.0)}
    wants = [("Z50", 5), ("A25", 7), ("Z25", 2), ("R1", 6), ("R2", 6)]
    sig = {"stop_pts": 20.0, "strategy": "ATLAS"}
    pro = AG.allocate(sig, wants, accs, {"signal_cap_usd": 500.0}, mode="prorata")
    tot = 26 * U1_20
    f = 500.0 / tot
    assert pro == {k: int(q * f + 1e-9) for k, q in wants}
    assert sum(q * U1_20 for q in pro.values()) <= 500.0
    pri = AG.allocate(sig, wants, accs, {"max_accounts_per_signal": 2, "home": "A25"}, mode="priority")
    assert {k for k, q in pri.items() if q} == {"A25", "Z50"}               # funded home first, then the most room
    # the same rule as the simulator's policy (research/aegis/fleet/fleet_sim.apply_policy CA / N): pinned by source text
    src = open(os.path.join(ROOT, "research", "aegis", "fleet", "fleet_sim.py"), encoding="utf-8").read()
    assert "int(math.floor(q * f + 1e-9))" in src and 'key=lambda x: (x[0].slot != "A25", -x[0].room())' in src


def test_dec9_ema_fixture():
    """Illustrative fixture (NOT the PC's records): 5 accounts take one ATLAS short. Today's sizes put ~$1,000 at risk at once; a
    $500 signal cap reserves at most $500: first come keeps its size, the next is cut, the rest are blocked (allocate() with
    mode "prorata" is the fairer split, tested above)."""
    accs = [acct("Z50", balance=1565.0, floor=79.0, dll=1000.0, max_micros=40), acct("A25", stage="funded", balance=635.0, floor=-117.0),
            acct("Z25", balance=454.0, floor=-118.0), acct("R1", balance=256.0, floor=-631.0), acct("R2", balance=-108.0, floor=-1000.0)]
    asks = {"Z50": 5, "A25": 7, "Z25": 2, "R1": 6, "R2": 6}
    free = fleet(None, *accs)
    tot0 = sum(free.request(req(k, q)).usd for k, q in asks.items())
    capped = fleet({"signal_cap_usd": 500.0}, *accs)
    ds = [capped.request(req(k, q)) for k, q in asks.items()]
    assert tot0 > 1000.0 and capped.open_usd() <= 500.0
    assert [d.action for d in ds] == [AG.ALLOW, AG.REDUCE, AG.BLOCK, AG.BLOCK, AG.BLOCK], [AG.explain(d) for d in ds]
    assert ds[1].qty == 6 and "fleet cap $500" in ds[1].reasons[-1]


def test_research_only_never_wired():
    src = open(os.path.join(ROOT, "research", "aegis", "fleet", "aegis_reserve.py"), encoding="utf-8").read()
    assert not re.search(r"^\s*(from|import)\s+(engine|server|tools)\b", src, re.M)
    hits = []
    for base in ("engine", "scripts"):
        d = os.path.join(ROOT, base)
        if not os.path.isdir(d):
            continue
        for dp, _, fs in os.walk(d):
            for fn in fs:
                if fn.endswith(".py") and "aegis_reserve" in open(os.path.join(dp, fn), encoding="utf-8", errors="ignore").read():
                    hits.append(os.path.join(dp, fn))
    if os.path.isfile(os.path.join(ROOT, "server.py")) and "aegis_reserve" in open(os.path.join(ROOT, "server.py"), encoding="utf-8").read():
        hits.append("server.py")
    assert hits == [], hits


def test_fleet_json_renders():
    """The site file follows the night brief's envelope exactly and fits the Audit renderer's limits (aegis/researchcore.js):
    lane "fleet", the 12 keys, <= 12 tables, no text the page would cut, no owner ids."""
    import json
    import report as RP
    p = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "fleet.json")
    if not os.path.isfile(p):
        return
    raw = open(p, encoding="utf-8").read()
    env = json.loads(raw)
    assert env["v"] == 1 and env["lane"] == "fleet", (env.get("v"), env.get("lane"))
    assert set(env) == {"v", "lane", "title", "generated", "status", "headline", "verdict", "cards", "tables", "findings", "next",
                        "files"}, sorted(env)
    assert env["status"] in ("done", "partial", "insufficient_data")
    assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", env["generated"])
    assert RP.check_limits(env) == [], RP.check_limits(env)
    assert len(raw.encode()) < 200_000
    assert all(not f.startswith(("/", "http")) and ".." not in f for f in env["files"])
    assert not re.search(r"\b\d{4,}\b(?=\W*(account|acct) ?id)", raw, re.I)


def main():
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    bad = 0
    for k, fn in tests:
        try:
            fn()
            print(f"  ok  {k}")
        except Exception as e:                       # noqa: BLE001
            bad += 1
            print(f"  FAIL {k}: {e!r}")
    print(f"{len(tests) - bad}/{len(tests)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
