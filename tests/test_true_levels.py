"""tools/quant/true_levels.py + the roll-aware parity of tools/refresh_backtests.py (lane day-1220-quant-levels).

    python -X utf8 -m tests.test_true_levels
Checks: offsets per mode; the band patch is bit-identical with zero offsets and restores itself; LIT with zero offsets = the
plain lit_final run trade for trade (the live path untouched); the stored research/lab/backtest_live.json is reproduced
byte-identical at its own anchor (prices minus the uniform roll offset); price-text shifting leaves $ amounts alone.
"""
from __future__ import annotations

import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.quant import true_levels as TL  # noqa: E402

FAILS = []


def ok(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def zero(R):
    return [{**r, "gap": 0.0} for r in R]


def test_offsets():
    R = TL.rolls()
    last = R[-1]
    t_after, t_before = int(last["switch_t"]) + 3600, int(last["switch_t"]) - 3600
    ok(TL.offset_fn("true", R)(t_after) == 0.0, "true offset after the newest switch = 0")
    ok(abs(TL.offset_fn("true", R)(t_before) - float(last["gap"])) < 1e-9, "true offset just before the newest switch = its gap")
    ok(abs(TL.offset_fn(("anchor", len(R) - 1), R)(1640000000) - float(last["gap"])) < 1e-9, "anchor n-1 in 2021 = the newest gap only")
    ok(TL.offset_fn("adjusted", R)(1640000000) == 0.0, "adjusted = no offset")
    full = sum(float(r["gap"]) for r in R if int(r["switch_t"]) > 1640000000)
    ok(abs(TL.offset_fn("true", R)(1640000000) - full) < 1e-9, "true offset in 2021 = the gaps of every later roll")
    ts = [1640000000, int(R[5]["switch_t"]) - 1, int(R[5]["switch_t"]), t_after]
    v = TL.offsets(ts, "true", R)
    ok(all(abs(v[i] - TL.offset_fn("true", R)(t)) < 1e-9 for i, t in enumerate(ts)), "offsets() = offset_fn() at and around a switch")
    ok(TL.n_rolls_before(int(last["switch_t"]) - 1, R) == len(R) - 1, "n_rolls_before counts switched rolls")
    try:
        TL.offset_fn("nonsense", R)
        ok(False, "a bad mode raises")
    except ValueError:
        ok(True, "a bad mode raises")
    y = TL.year_table(R)
    ok(y[2022]["band_too_wide_pct"] > 20 and y[2026]["band_too_wide_pct"] < 5, "2022 band >20% too wide, 2026 <5%")


def test_band_patch():
    from engine import lit
    from engine.data import load
    b = load("NQ", "5m")
    M = lit.Market(bars=b.slice(len(b) - 40000, len(b)))
    before = copy.deepcopy([(x.get("vix_move"), x.get("vxn_move")) for x in M.ctx])
    with TL.lit_band(M, "true", zero(TL.rolls())):
        same = [(x.get("vix_move"), x.get("vxn_move")) for x in M.ctx] == before
    ok(same, "zero offsets: vix_move / vxn_move bit-identical")
    with TL.lit_band(M, "true"):
        moved = sum(1 for x, (a, _) in zip(M.ctx, before) if a is not None and x["vix_move"] < a)
    ok(moved > 0, f"true band shrinks old sessions' band ({moved} sessions)")
    ok([(x.get("vix_move"), x.get("vxn_move")) for x in M.ctx] == before, "band restored after the block")


def test_ema_band():
    import numpy as np
    d = {"t": np.array([1640000000, 1640086400]), "sfirst": np.array([0, 1]), "vix": np.array([20.0, 25.0]),
         "open18": np.array([16000.0, 16100.0])}
    d["vmove"] = d["vix"] / 100 / np.sqrt(252) * d["open18"]
    v0 = d["vmove"].copy()
    with TL.ema_band(d, "true", zero(TL.rolls())):
        ok(bool((d["vmove"] == v0).all()), "EMA band: zero offsets bit-identical")
    with TL.ema_band(d, "true"):
        ok(bool((d["vmove"] < v0).all()), "EMA band: true open makes the 2021 band smaller")
    ok(bool((d["vmove"] == v0).all()), "EMA band restored")


def test_lit_zero_offsets_identical():
    from tools import lit_final as F
    P, _ = TL.lit_params()
    M, _C = F.market(P["ref"], P["extra_boxes"])
    sess = TL.lit_sessions(M, "2025-06-01")
    plain = sorted(F.run(P, sess), key=lambda t: t["entry_t"])
    z, _ = TL.run_lit("true", first="2025-06-01", R=zero(TL.rolls()))
    canon = lambda T: json.dumps(T, sort_keys=True, default=str)
    ok(canon(plain) == canon(z), f"LIT with zero offsets = plain lit_final run ({len(plain)} trades byte-identical)")
    a, _ = TL.run_lit("adjusted", first="2025-06-01")
    ok(canon(plain) == canon(a), "mode adjusted = plain run")


def test_refresh_parity():
    from tools import refresh_backtests as RB
    r = {"entry": 30000.25, "stop": 30010.0, "pnl": 579.48, "r": 3.8,
         "report": {"plan": "Stop 30,862.00, 1 tick beyond (76.25 pts) -> 1 micros, $152 at risk; $+1,234.50 won", "why": ["extreme 31,138.50"]}}
    o = RB.rebase_row(r, 276.75)
    ok(o["entry"] == 29723.5 and o["stop"] == 29733.25 and o["pnl"] == 579.48 and o["r"] == 3.8, "rebase_row: prices shifted, R / $ kept")
    ok(o["report"]["plan"] == "Stop 30,585.25, 1 tick beyond (76.25 pts) -> 1 micros, $152 at risk; $+1,234.50 won", "report prices shifted, $ amounts kept")
    ok(o["report"]["why"] == ["extreme 30,861.75"], "report lists shifted")
    ok(RB.rebase_row(r, 0.0) is r, "zero offset: row untouched")
    mode, off, known = RB.lit_anchor({"built": "2026-10-25 15:38"})
    ok(mode == ("anchor", len(TL.rolls()) - 1) and abs(off - float(TL.rolls()[-1]["gap"])) < 1e-9, f"legacy stored file: anchor {known}, offset {off}")
    mode, off, _ = RB.lit_anchor({"built": "2027-01-01 00:00", "vix_band": "true", "rolls_known": len(TL.rolls())})
    ok(mode == "true" and off == 0.0, "true-band stored file at today's anchor: offset 0")
    o = RB.lit()
    ok(o["ok"] and o["parity"]["rerun_to_stored_end"] == o["parity"]["stored"],
       f"stored LIT replay byte-identical at its anchor ({o['parity']})")


if __name__ == "__main__":
    test_offsets()
    test_ema_band()
    test_band_patch()
    test_lit_zero_offsets_identical()
    test_refresh_parity()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)
