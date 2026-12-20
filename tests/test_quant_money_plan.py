"""tools/quant/money_plan.py (lane day-1220-quant-money): parity with the AEGIS fleet engine + plan / slot sanity.
    python -X utf8 -m tests.test_quant_money_plan"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
sys.dont_write_bytecode = True
import money_plan as MP  # noqa: E402

FS = MP.setup()
N = 60


def _pc_fleet():
    """the 12-10 AEGIS start (fleet_sim.start_fleet_pc) rebuilt with money_plan accounts."""
    src = FS.start_fleet_pc(250.0)
    out = {}
    for s, a in src.items():
        b = MP.make_acct(FS, s, (a.kind, a.stage, a.book, 0.5))
        for k in ("bal", "peak", "floor", "s", "dtr", "best", "cyc", "cyc_start"):
            setattr(b, k, getattr(a, k))
        b.spec = (a.kind, a.stage, MP.LIT_ATLAS, 0.5)   # fleet_sim re-buys / passes every slot with both bots
        out[s] = b
    return out


def test_parity_with_aegis():
    """same paths, same 12-10 fleet, no calendar, Rapids re-bought: cash and fees identical to fleet_sim.run_path P0."""
    FS.START["src"] = "pc"
    P = FS.paths("H2", N, 126)
    MP.PLANS["_PAR"] = {s: (k, "eval", MP.LIT_ATLAS, 0.5) for s, k in FS.SLOT_KIND.items()}
    MP.PLANS["_PAR"]["A25"] = ("b25", "funded", ("ATLAS",), 0.5)
    try:
        for seq in P:
            a = FS.run_path(seq, "P0", 250.0, 126, None)
            b = MP.run_path(FS, "_PAR", seq, 126, hol=None, start=_pc_fleet(), rebuy={"r25": True})
            ca = round(sum(c for _, c in a["cash"]), 2)
            cb = round(sum(c for _, c, _ in b["cash"]), 2)
            assert ca == cb, (ca, cb)
            assert round(sum(f for _, f in a["fees"]), 2) == round(sum(f for _, f in b["fees"]), 2)
    finally:
        MP.PLANS.pop("_PAR", None)


def test_fresh_trades_wired():
    D = FS.load()
    S = D["S"]
    assert S[-1] == "2026-12-17", S[-1]
    fresh = [t for i, d in enumerate(S) if d >= "2026-10-19" for t in D["base"][i]]
    lit = [t for t in fresh if t["strat"] == "LIT"]
    atl = [t for t in fresh if t["strat"] == "ATLAS"]
    assert len(lit) >= 10 and len(atl) >= 20, (len(lit), len(atl))
    for t in fresh:                                   # open loss never past the stop + slippage, never above the result
        assert t["w1"] <= 1e-9                       # (LIT exit costs are taken off pts only, as in the stored ledger)
        assert t["w1"] >= -(t["risk"] + 6.0), t


def test_slot_limits_and_spares():
    """B3's spare evals never push funded accounts past MFFU's limits (Builder 50K x1, 25K x2, 5 in all)."""
    P = FS.paths("H1", 40, 126)
    for seq in P:
        r = MP.run_path(FS, "B3", seq, 126)
        assert r["end_funded"] <= 3
    s = MP.summarize(FS, "B3", [MP.run_path(FS, "B3", seq, 126) for seq in P[:20]], 126)
    assert s["sessions"]["jan"][0].startswith("2027-01")
    assert s["sessions"]["dec"][0] == "2026-12-21"


def test_strict_rule_blocks_second_builder():
    """the stricter MFFU reading (one Builder funded per person): the 50K / 25K #2 never go funded while ATLAS's 25K lives."""
    P = FS.paths("H1", 30, 126)
    for seq in P:
        r = MP.run_path(FS, "A", seq, 126, strict=True)
        assert r["end_funded"] <= 1


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
