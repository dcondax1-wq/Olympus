"""Order flow ROUND 4 (night-1215-ofnew 2026-12-15): ONE PC-only test, pre-registered in research/night-1215/ofnew/DESIGN4.md.
C1 LIT: skip when round 1's VPIN rank (engine/of_new.features raw "vp_rank") < 0.40. Graded with engine/of_new.grade on entries
outside of_new.SAMPLE. FROZEN by sha256 in engine/of_new_night.py. READ-ONLY + PAPER: never trades.
"""
from __future__ import annotations

from . import of_new as O

C1_RANK = 0.40
V = 1


def evaluate(rows: list) -> dict:
    """rows = engine/of_new.score output (each with 'f' incl. raw 'vp_rank')."""
    use = []
    for x in rows:
        if x["strat"] != "LIT" or O.SAMPLE[0] <= x["day"] <= O.SAMPLE[1]:
            continue
        rk = (x["f"].get("raw") or {}).get("vp_rank")
        use.append({**x, "f": {"C1": None if rk is None else bool(rk >= C1_RANK)}})
    return {"C1": O.grade(use, "C1")}
